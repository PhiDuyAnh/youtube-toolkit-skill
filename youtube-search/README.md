# youtube-search

Search YouTube via `yt-dlp` and return structured JSON.

This is a sub-component of the `youtube-toolkit` skill. Paths in this README are relative to **this folder** (`youtube-toolkit/youtube-search/`).

## Setup

Scripts use a venv at `./.venv` with `yt-dlp` installed. If the venv is missing, create it from `requirements.txt`:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**Python command:** Always invoke scripts with the venv's interpreter:

```
.venv/bin/python scripts/<script>.py [args]
```

ffmpeg is **not** required — the script only fetches metadata, no media bytes are processed.

## Scripts

| Script | Purpose | Key args |
|---|---|---|
| `youtube_search.py "QUERY"` | Search YouTube and return structured results as JSON | `--max-results N`, `--min-duration S`, `--max-duration S`, `--upload-date {day,week,month,year}` |

## Output

`youtube_search.py` writes a single JSON object to **stdout**:

```json
{
  "summary": "Found 1 result(s) for \"rust async tutorial\":\n\n1. Async Rust in 30 Minutes\n   URL:      https://www.youtube.com/watch?v=...\n   Duration: 30:34   Views: 124,501\n   Channel:  Some Channel   Uploaded: 2024-08-12",
  "query": "rust async tutorial",
  "total_before_filter": 5,
  "results": [
    {
      "url": "https://www.youtube.com/watch?v=...",
      "title": "Async Rust in 30 Minutes",
      "duration": 1834,
      "duration_str": "30:34",
      "views": 124501,
      "upload_date": "2024-08-12",
      "channel": "Some Channel",
      "thumbnail": "https://i.ytimg.com/vi/.../maxresdefault.jpg"
    }
  ]
}
```

`summary` is a pre-formatted prose block — read it for the user-facing answer, fall back to `results[]` when a follow-up needs a specific field. `duration` is in seconds (or `null`). `upload_date` is `YYYY-MM-DD` (or `""`). `total_before_filter` is the count returned by yt-dlp **before** any `--min-duration` / `--max-duration` / `--upload-date` filter is applied — useful for understanding why a filtered result set is empty.

Diagnostics go to **stderr**. Exit codes:

- `0` — success (results may be empty)
- `1` — yt-dlp search error (network, blocked, malformed query)
- `2` — yt-dlp not installed in the venv

## Usage Patterns

### Basic search
```bash
.venv/bin/python scripts/youtube_search.py "rust async tutorial"
```

### Recent results only
```bash
.venv/bin/python scripts/youtube_search.py "claude api updates" --upload-date month --max-results 10
```

### Long-form videos only
```bash
.venv/bin/python scripts/youtube_search.py "linear algebra lecture" --min-duration 1800
```

## Notes

- `--max-results` is clamped to `[1, 20]`. yt-dlp may return fewer than requested if YouTube has fewer matches.
- Filters are applied **client-side** after the search, so a high `--min-duration` combined with a low `--max-results` can produce empty results even when relevant long videos exist on YouTube.
- yt-dlp gets stale fast when YouTube changes their HTML. If searches start failing with extractor errors, run `.venv/bin/pip install -U yt-dlp`.
