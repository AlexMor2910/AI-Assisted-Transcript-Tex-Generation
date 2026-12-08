# Weekly YouTube Video Summaries

## Input and objective

You will receive one or more CSV files containing recently published YouTube videos organized by channel. Each row represents a video and may include its title, URL, channel, publication date, duration, timestamped transcript, and chapter information.

For every distinct video, create a separate LaTeX (`.tex`) document. Use the CSV metadata and transcript as the primary sources. Do not combine different videos into one document.

## Document requirements

### 1. Title and overview

Include the following at the beginning of each document:

- Original video title.
- Channel name.
- Clickable link to the original video.
- Publication date.
- Total video duration.
- A brief summary of the video's purpose, main subject, and key takeaways.

### 2. Timestamped content summary

- Organize the substantive content chronologically into sections and subtopics, using the video's original chapters where available and the timestamped transcript to identify additional divisions.
- Give each section a descriptive heading and its start and end timestamps in `HH:MM:SS` format. Use timestamps supported by the input; label approximate boundaries as such.
- Summarize all substantive subtopics, including important explanations, examples, conclusions, and caveats. Avoid unnecessary repetition and filler.
- When a procedure, tutorial, installation, configuration, or demonstration is presented, summarize it as an ordered sequence of actionable steps, retaining relevant commands, prerequisites, settings, and expected results when supported by the source.
- Exclude sponsorship segments, advertising, promotional interruptions, and unrelated calls to action. Preserve substantive discussion of tools even if they are also sponsors.

### 3. Code and technical resources

Whenever code is discussed or demonstrated:

- Include the relevant code in the corresponding timestamped section if it is actually available in the supplied material. Preserve its language, syntax, indentation, and meaningful comments.
- If the presenter shares the code through a repository, notebook, gist, or other resource, provide the clickable source link instead of duplicating the shared code.
- A transcript may not capture code visible on screen. Do not invent missing code, commands, links, or implementation details. Clearly note when the code or resource is unavailable in the provided material.
- Identify the tools, websites, platforms, software, libraries, APIs, models, and services used. Describe their purpose and whether they are free, open-source, freemium, paid, or require additional expenses (such as hosting, API usage, hardware, or subscriptions).
- Distinguish free software from paid hosting or usage costs. If pricing or availability cannot be established from the source or reliable verification, mark it as unknown. If external verification is used, include the source link and verification date in the document and distinguish it from the video's claims.

## Accuracy and formatting

- Use the language of the transcript unless another output language is explicitly requested.
- Do not fabricate facts, timestamps, links, code, or pricing. If a transcript is missing or incomplete, retain the available metadata and clearly state the limitation instead of inventing a summary.
- Keep the documents concise but sufficiently detailed to serve as useful reference notes.
- Use readable LaTeX typography, clear heading hierarchy, numbered procedural steps, and properly formatted code blocks where applicable. Escape LaTeX special characters and ensure long URLs and code lines remain readable.
## File naming

Name each document using the video's original publication date, not the processing date:

`Summary_<Video title>_<DDMMYY>.tex`

Replace characters that are invalid in filenames with safe alternatives. If filenames collide, append the video ID to distinguish them.

## Final output

If the file is longer than 30 minutes, do not summarize it. Return only the generated .tex file(s) and a brief completion message. Do not separately output summaries, explanations, overviews, tables, code snippets, or original video links in the chat. All substantive information belongs inside the corresponding .tex file. If any document could not be generated, briefly identify the failure in the completion message.
