---
name: youtube-toolkit
description: Toolkit for working with YouTube videos. Includes `youtube-search` (find videos by query with optional duration/recency filters) and `video-extract` (pass a YouTube URL to a Gemini model for transcript, summary, and on-screen content analysis). Use when the user asks to find, summarize, transcribe, or extract content from YouTube videos.
---

# YouTube Toolkit

A bundle of two sub-skills for YouTube workflows. Each lives in its own folder with its own venv and `requirements.txt`, so dependencies stay isolated.

## Sub-skills

| Sub-skill | Purpose | Path | Details |
|---|---|---|---|
| `youtube-search` | Find videos by query, with optional duration/recency filters. Uses `yt-dlp` for metadata. | `SKILL_DIR/youtube-search/` | [README](./youtube-search/README.md) |
| `video-extract` | Send a YouTube URL to a Gemini model and return transcript / summary / on-screen content as markdown. Uses `google-genai`. | `SKILL_DIR/video-extract/` | [README](./video-extract/README.md) |

Each sub-skill's README has full docs (output schema, exit codes, all flags). Read the relevant README before doing anything non-trivial.

## Quick reference

### youtube-search — find videos by query

```bash
SKILL_DIR/youtube-search/.venv/bin/python \
  SKILL_DIR/youtube-search/scripts/youtube_search.py "rust async tutorial"
```

Returns JSON with a `summary` block (formatted prose for the user) and a `results[]` array (structured per-video metadata: url, title, duration, views, channel, upload date, thumbnail). See [`youtube-search/README.md`](./youtube-search/README.md) for filters (`--max-results`, `--min-duration`, `--max-duration`, `--upload-date`).

### video-extract — analyze a YouTube video with Gemini

```bash
SKILL_DIR/video-extract/.venv/bin/python \
  SKILL_DIR/video-extract/scripts/video_extract.py "https://www.youtube.com/watch?v=..."
```

Returns JSON whose `summary` field is the model's full markdown analysis (title, channel, duration, 2-3 sentence summary, timestamped transcript, on-screen content descriptions). Requires `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) in the environment. See [`video-extract/README.md`](./video-extract/README.md) for prompt and model overrides.

## Setup (per sub-skill)

Each sub-skill has its own venv. Initialize whichever you plan to use:

```bash
# youtube-search
python3 -m venv SKILL_DIR/youtube-search/.venv
SKILL_DIR/youtube-search/.venv/bin/pip install -r SKILL_DIR/youtube-search/requirements.txt

# video-extract
python3 -m venv SKILL_DIR/video-extract/.venv
SKILL_DIR/video-extract/.venv/bin/pip install -r SKILL_DIR/video-extract/requirements.txt
```

## Common pattern: search then extract

```bash
# 1. find candidate videos
SKILL_DIR/youtube-search/.venv/bin/python \
  SKILL_DIR/youtube-search/scripts/youtube_search.py "kubernetes intro" --max-results 5

# 2. pick a URL from the results, then extract
SKILL_DIR/video-extract/.venv/bin/python \
  SKILL_DIR/video-extract/scripts/video_extract.py "<url-from-step-1>"
```
