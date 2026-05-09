# video-extract

Hand a YouTube URL to a Gemini multimodal model and return its analysis as markdown. The model fetches the video itself — no `yt-dlp` or `ffmpeg` required.

This is a sub-component of the `youtube-toolkit` skill. Paths in this README are relative to **this folder** (`youtube-toolkit/video-extract/`).

## Setup

Scripts use a venv at `./.venv` with `google-genai` installed. If the venv is missing, create it from `requirements.txt`:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**Python command:** Always invoke scripts with the venv's interpreter:

```
.venv/bin/python scripts/<script>.py [args]
```

**API key:** export `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) before invoking. The script will exit with code 3 if neither is set.

## Scripts

| Script | Purpose | Key args |
|---|---|---|
| `video_extract.py URL` | Send a YouTube URL to Gemini and return its analysis | `--prompt TEXT`, `--model MODEL` |

## Output

`video_extract.py` writes a single JSON object to **stdout**:

```json
{
  "summary": "# Video Title\n\n**Channel:** ...\n**Duration:** ...\n\n## Summary\n...\n\n## Transcript\n[00:00] ...",
  "url": "https://www.youtube.com/watch?v=...",
  "model": "gemini-3.1-flash-lite",
  "prompt": "Extract the complete content of this YouTube video. Include: ...",
  "usage": {
    "prompt_tokens": 123456,
    "candidates_tokens": 789,
    "total_tokens": 124245
  }
}
```

`summary` is the model's full markdown response — read it for the user-facing answer. `prompt` echoes back what was sent (useful when relying on the default). `usage` is omitted/null if the SDK didn't return token counts.

Diagnostics go to **stderr**. Exit codes:

- `0` — success
- `1` — Gemini API error (blocked content, quota, network, malformed video)
- `2` — `google-genai` not installed in the venv
- `3` — no `GEMINI_API_KEY` / `GOOGLE_API_KEY` in environment
- `4` — argument is not a recognizable YouTube URL

## Defaults

- **Model:** `gemini-3.1-flash-lite` — cheap, fast, multimodal. Override with `--model gemini-3-pro` (or whatever) for higher-fidelity analysis on long or dense videos.
- **Prompt:** structured extraction (title/channel/duration → 2-3 sentence summary → full timestamped transcript → on-screen content descriptions, in markdown). Override with `--prompt "..."` for narrower asks (e.g., `"Summarize this video in three bullets."`).

## Usage Patterns

### Default extraction (full transcript + summary)
```bash
.venv/bin/python scripts/video_extract.py "https://www.youtube.com/watch?v=..."
```

### Custom prompt (just a summary)
```bash
.venv/bin/python scripts/video_extract.py \
  "https://youtu.be/..." \
  --prompt "Summarize this video in three short bullets. No transcript."
```

### Higher-fidelity model for a dense video
```bash
.venv/bin/python scripts/video_extract.py \
  "https://www.youtube.com/watch?v=..." \
  --model gemini-3-pro
```

## Notes

- **Long videos** burn input tokens fast — Gemini bills the entire video as input. A 1-hour video can be 100k+ tokens. Pair `--model gemini-3.1-flash-lite` with long videos and reserve `gemini-3-pro` for short, dense content.
- **Empty response** (exit 1 with stderr message) usually means the video is private, age-restricted, region-blocked, or otherwise unavailable to the Gemini fetcher. Try a different URL or ask the user to verify the video is publicly accessible.
- **The script does not extract frames or thumbnails.** This sub-component is purely Gemini-side analysis.
- **Quoting prompts:** when invoking from a shell, double-quote the `--prompt` value so newlines/special chars survive. The default prompt is fine without `--prompt` at all.
