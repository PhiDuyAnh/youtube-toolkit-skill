#!/usr/bin/env python3
"""
video_extract.py — Pass a YouTube URL to a Gemini model for analysis.

Designed to be invoked by an AI agent via a bash command. The Gemini response
is emitted as a single JSON object on stdout. Diagnostics go to stderr.

Usage:
    video_extract.py URL [--prompt TEXT] [--model MODEL]

Stdout shape:
    {
      "summary": "<gemini's markdown analysis>",
      "url": "...",
      "model": "gemini-3.1-flash-lite",
      "prompt": "<exact prompt sent to gemini>",
      "usage": {
        "prompt_tokens": 12345,
        "candidates_tokens": 678,
        "total_tokens": 13023
      }
    }

Exit codes:
    0  success
    1  Gemini API error (blocked, quota, network, malformed video)
    2  google-genai not installed in this Python environment
    3  no GEMINI_API_KEY / GOOGLE_API_KEY set in environment
    4  argument is not a recognizable YouTube URL
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

try:
    from google import genai
    from google.genai import types
except ImportError as e:
    sys.stderr.write(
        "google-genai is not installed in this Python environment.\n"
        "Install with: pip install -r requirements.txt\n"
        f"Detail: {e}\n"
    )
    sys.exit(2)


DEFAULT_MODEL = "gemini-3.1-flash-lite"

DEFAULT_PROMPT = """Extract the complete content of this YouTube video. Include:
1. Video title, channel name, and duration
2. A brief summary (2-3 sentences)
3. Full transcript with timestamps
4. Descriptions of any code, terminal commands, diagrams, slides, or UI shown on screen

Format as markdown."""

YOUTUBE_REGEX = re.compile(
    r"(?:(?:www\.|m\.)?youtube\.com/(?:watch\?.*v=|shorts/|live/|embed/|v/)"
    r"|youtu\.be/)([a-zA-Z0-9_-]{11})"
)


def is_youtube_url(url: str) -> bool:
    return bool(YOUTUBE_REGEX.search(url))


def resolve_api_key() -> str | None:
    return os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")


def extract_usage(response) -> dict:
    meta = getattr(response, "usage_metadata", None)
    if meta is None:
        return {}
    return {
        "prompt_tokens": getattr(meta, "prompt_token_count", None),
        "candidates_tokens": getattr(meta, "candidates_token_count", None),
        "total_tokens": getattr(meta, "total_token_count", None),
    }


def main() -> int:
    p = argparse.ArgumentParser(
        prog="video_extract.py",
        description="Pass a YouTube URL to a Gemini model and return its analysis.",
    )
    p.add_argument("url", help="YouTube video URL")
    p.add_argument(
        "--prompt",
        default=DEFAULT_PROMPT,
        help="Prompt sent to Gemini alongside the video (default: structured "
        "transcript + summary extraction prompt)",
    )
    p.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Gemini model id (default: {DEFAULT_MODEL})",
    )
    args = p.parse_args()

    if not is_youtube_url(args.url):
        sys.stderr.write(f"not a recognizable YouTube URL: {args.url}\n")
        return 4

    api_key = resolve_api_key()
    if not api_key:
        sys.stderr.write(
            "no API key set: export GEMINI_API_KEY or GOOGLE_API_KEY\n"
        )
        return 3

    client = genai.Client(api_key=api_key)

    contents = types.Content(
        parts=[
            types.Part(file_data=types.FileData(file_uri=args.url)),
            types.Part(text=args.prompt),
        ]
    )

    try:
        response = client.models.generate_content(
            model=args.model,
            contents=contents,
        )
    except Exception as e:
        sys.stderr.write(f"Gemini API error: {type(e).__name__}: {e}\n")
        return 1

    text = getattr(response, "text", None) or ""
    if not text:
        sys.stderr.write(
            "Gemini returned an empty response — the video may be blocked, "
            "private, or otherwise unavailable.\n"
        )
        return 1

    json.dump(
        {
            "summary": text,
            "url": args.url,
            "model": args.model,
            "prompt": args.prompt,
            "usage": extract_usage(response),
        },
        sys.stdout,
        ensure_ascii=False,
        indent=2,
    )
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
