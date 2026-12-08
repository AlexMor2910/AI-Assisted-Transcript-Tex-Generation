import argparse
import csv
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent

FIELDS = ['channel_handle', 'channel_name', 'title', 'id', 'url', 'upload_date', 'upload_datetime', 'duration_seconds', 'duration', 'chapters', 'transcript', 'transcript_language', 'transcript_status', 'transcript_error']

CHANNELS = ["ROBOTITUS"]


def normalize_channel(value):
    value = str(value or '').strip().rstrip('/')
    if value.startswith(('https://', 'http://')):
        parts = urlsplit(value).path.strip('/').split('/')
        if parts[-1] in ('videos', 'shorts', 'streams', 'featured'):
            parts.pop()
        value = parts[-1] if parts else ''
    return value.lstrip('@').casefold()


def format_divisions(divisions, text_key):
    return '\n'.join(f"[{item.get('start_time') or ''} - {item.get('end_time') or ''}] {item.get(text_key) or ''}" for item in divisions)


def video_row(handle, channel, video):
    transcript = video.get('transcript') or {}
    return {
        **{key: video.get(key) for key in FIELDS},
        'channel_handle': handle,
        'channel_name': video.get('channel_name') or channel.get('channel_name') or handle,
        'chapters': format_divisions(video.get('chapters') or [], 'title'),
        'transcript': format_divisions(transcript.get('segments') or [], 'text'),
        'transcript_language': transcript.get('language'),
        'transcript_status': transcript.get('status'),
        'transcript_error': transcript.get('error'),
    }


def export_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def get_source_date(path):
    date_string = path.stem.removeprefix('videos_')

    for date_format in ('%Y-%m-%d', '%d%m%y'):
        try:
            return datetime.strptime(date_string, date_format)
        except ValueError:
            continue

    return None


def main():
    parser = argparse.ArgumentParser(description='Filter weekly YouTube JSON and export one CSV per selected channel.')
    parser.add_argument('--input', type=Path, help='Weekly JSON file; defaults to latest dated file in output/')
    parser.add_argument('--channels', nargs='+', help='Override CHANNELS in this script')
    parser.add_argument('--output', type=Path, default=ROOT / 'csv_output')
    parser.add_argument('--combined', action='store_true', help='Also write a combined CSV')
    args = parser.parse_args()

    selected = {normalize_channel(name) for name in (args.channels or CHANNELS)} - {''}

    if not selected:
        parser.error('Edit CHANNELS or supply --channels followed by channel handles.')

    candidates = sorted((p for p in (ROOT / 'output').glob('videos_*.json') if get_source_date(p) is not None), key=get_source_date)

    source = args.input or (candidates[-1] if candidates else None)

    if source is None:
        parser.error('No weekly JSON found in output/. Supply --input.')

    data = json.loads(source.read_text(encoding='utf-8-sig'))

    if not isinstance(data.get('channels'), dict):
        parser.error('Expected the weekly_extractor.py JSON format with a channels object.')

    source_date = get_source_date(source)

    if source_date is None:
        parser.error('Could not extract a valid date from the source filename.')

    date_string = source_date.strftime('%d%m%y')

    destination = args.output
    combined_filename = f'all_selected_channels_{date_string}.csv'

    matched, combined, filenames = set(), [], {combined_filename.casefold()}

    for handle, channel in data['channels'].items():
        aliases = {normalize_channel(value) for value in (handle, channel.get('channel_name'), channel.get('channel_url'))}

        if not selected & aliases:
            continue

        matched.update(selected & aliases)

        rows = [video_row(handle, channel, video) for video in channel.get('videos', [])]

        safe_name = re.sub(r'[^\w.-]', '_', handle).strip('.') or 'channel'

        filename = f'{safe_name}_{date_string}.csv'

        index = 2

        while filename.casefold() in filenames:
            filename = f'{safe_name}_{index}_{date_string}.csv'
            index += 1

        filenames.add(filename.casefold())

        export_csv(destination / filename, rows)

        combined.extend(rows)

        print(f'{handle}: {len(rows)} videos -> {destination / filename}')

        if channel.get('status') not in (None, 'ok'):
            print(f"  Warning: source channel status is {channel['status']}")

    if args.combined and matched:
        export_csv(destination / combined_filename, combined)

    if selected - matched:
        print('Channels not found in source: ' + ', '.join(sorted(selected - matched)))

    print(f'Source: {source}\nTotal exported videos: {len(combined)}')


if __name__ == '__main__':
    main()