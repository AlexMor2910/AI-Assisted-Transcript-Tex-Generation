import argparse
import json
import yt_dlp
from datetime import datetime, timedelta, timezone
from pathlib import Path
from youtube_transcript_api import YouTubeTranscriptApi
ROOT = Path(__file__).resolve().parent


def channel_url(value):
    value = value.strip()
    if value.startswith(('https://', 'http://')):
        url = value.rstrip('/')
        if url.split('/')[-1] in ('videos', 'shorts', 'streams', 'featured'):
            url = url.rsplit('/', 1)[0]
        return url + '/videos'
    return 'https://www.youtube.com/@' + value.lstrip('@') + '/videos'


def timestamp(seconds):
    if seconds is None:
        return None
    ms = round(float(seconds) * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{s:02}.{ms:03}'


def interval(start, end):
    return {'start_seconds': round(start, 3), 'end_seconds': round(end, 3), 'start_time': timestamp(start), 'end_time': timestamp(end)}


def upload_datetime(info):
    if info.get('timestamp') is not None:
        return datetime.fromtimestamp(info['timestamp'], timezone.utc), 'timestamp'
    if info.get('upload_date'):
        return datetime.strptime(info['upload_date'], '%Y%m%d').replace(tzinfo=timezone.utc), 'date'
    return None, None


def get_transcript(api, video_id, languages, translate_to):
    try:
        tracks = api.list(video_id)
        available = list(tracks)
        if not available:
            raise ValueError('No caption tracks')
        try:
            track = tracks.find_transcript(languages)
        except Exception:
            track = next((t for t in available if not t.is_generated), available[0])
        source_language = track.language_code
        generated = track.is_generated
        if translate_to and track.language_code != translate_to:
            if not track.is_translatable:
                raise ValueError(f'Caption track cannot be translated to {translate_to}')
            track = track.translate(translate_to)
        fetched = track.fetch()
        segments = [{**interval(s.start, s.start + s.duration), 'text': s.text} for s in fetched.snippets]
        return {'status': 'ok' if segments else 'empty', 'language': track.language_code, 'source_language': source_language, 'is_generated': generated, 'is_translated': source_language != track.language_code, 'segments': segments, 'error': None}
    except Exception as exc:
        return {'status': 'unavailable', 'language': None, 'source_language': None, 'is_generated': None, 'is_translated': None, 'segments': [], 'error': f'{type(exc).__name__}: {exc}'}


def save_json(data, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(path)


def scan_channel(url, config, now, cutoff, api):
    options = {'quiet': True, 'skip_download': True, 'socket_timeout': 30, 'noplaylist': True, "ignore_no_formats_error": True}
    if config.get('cookies_from_browser'):
        options['cookiesfrombrowser'] = (config['cookies_from_browser'],)
    listing_options = {**options, 'noplaylist': False, 'extract_flat': 'in_playlist', 'playlistend': config['max_videos_to_scan']}
    result = {'channel_name': None, 'channel_url': url, 'status': 'ok', 'errors': [], 'videos': []}
    seen = set()
    for tab in config.get('tabs', ['videos']):
        try:
            with yt_dlp.YoutubeDL(listing_options) as ydl:
                listing = ydl.extract_info(url.rsplit('/', 1)[0] + '/' + tab, download=False)
                if not listing:
                    raise ValueError('No channel information returned')
                entries = list(listing.get('entries') or [])
                result['channel_name'] = listing.get('channel') or listing.get('uploader') or result['channel_name']
            if len(entries) >= config['max_videos_to_scan']:
                result['errors'].append(f'{tab}: scan limit reached; older uploads may not have been checked.')
        except Exception as exc:
            result['errors'].append(f'{tab}: {exc}')
            continue
        with yt_dlp.YoutubeDL(options) as ydl:
            for entry in entries:
                if not entry or not entry.get('id') or entry['id'] in seen:
                    continue
                video_id = entry['id']
                seen.add(video_id)
                try:
                    info = ydl.extract_info(f'https://www.youtube.com/watch?v={video_id}', download=False)
                    if not info:
                        raise ValueError('No video metadata returned')
                    if info.get('live_status') in ('is_live', 'is_upcoming', 'post_live'):
                        continue
                    uploaded, precision = upload_datetime(info)
                    if uploaded is None:
                        raise ValueError('Upload date missing')
                    if precision == 'date':
                        if not cutoff.date() <= uploaded.date() <= now.date():
                            continue
                    elif not cutoff <= uploaded <= now:
                        continue
                    name = info.get('channel') or info.get('uploader') or result['channel_name'] or url
                    result['channel_name'] = name
                    duration = info.get('duration')
                    chapters = [{'title': c.get('title'), **interval(c['start_time'], c['end_time'])} for c in (info.get('chapters') or []) if c.get('start_time') is not None and c.get('end_time') is not None]
                    print(f'  Transcript: {info.get("title")}', flush=True)
                    transcript = get_transcript(api, video_id, config['languages'], config.get('translate_to'))
                    result['videos'].append({'channel_name': name, 'title': info.get('title'), 'id': video_id, 'url': info.get('webpage_url') or f'https://www.youtube.com/watch?v={video_id}', 'upload_date': info.get('upload_date') and datetime.strptime(info['upload_date'], '%Y%m%d').date().isoformat() or uploaded.date().isoformat(), 'upload_datetime': uploaded.isoformat() if precision == 'timestamp' else None, 'duration_seconds': duration, 'duration': timestamp(duration), 'chapters': chapters, 'transcript': transcript})
                except Exception as exc:
                    result['errors'].append(f'{video_id}: {exc}')
    result['videos'].sort(key=lambda v: (v['upload_date'], v['upload_datetime'] or ''), reverse=True)
    if result['errors']:
        result['status'] = 'partial' if result['videos'] else 'incomplete'
    return result


def main():
    parser = argparse.ArgumentParser(description='Export recent YouTube uploads and timestamped captions.')
    parser.add_argument('--config', type=Path, default=ROOT / 'channels.json')
    parser.add_argument('--days', type=int)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    config = {'days': 7, 'max_videos_to_scan': 30, 'languages': ['en', 'es', 'es-MX', 'es-ES'], **json.loads(args.config.read_text(encoding='utf-8'))}
    days = args.days if args.days is not None else config['days']
    if days < 1 or config['max_videos_to_scan'] < 1:
        parser.error('days and max_videos_to_scan must be positive')
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)
    output = args.output or ROOT / 'output' / f'videos_{now:%d%m%y}.json'
    data = {'window_start_utc': cutoff.isoformat(), 'window_end_utc': now.isoformat(), 'channels': {}}
    api = YouTubeTranscriptApi()
    for item in config['channels']:
        value = item[0] if isinstance(item, list) else item
        url = channel_url(value)
        key = url.rsplit('/', 2)[-2].lstrip('@')
        if key in data['channels']:
            continue
        print(f'Processing {key}', flush=True)
        data['channels'][key] = scan_channel(url, config, now, cutoff, api)
        save_json(data, output)
    save_json(data, output)
    print(f'Saved: {output}')


if __name__ == '__main__':
    main()
