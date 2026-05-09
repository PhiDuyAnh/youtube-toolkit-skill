#!/usr/bin/env python3
"""
youtube_search.py — Search YouTube and emit structured JSON on stdout.

Designed to be invoked by an AI agent via a bash command. Output is a single
JSON object on stdout. Diagnostics go to stderr. Non-zero exit on failure.

Usage:
    youtube_search.py "QUERY" [--max-results N]
                              [--min-duration SECONDS]
                              [--max-duration SECONDS]
                              [--upload-date {day,week,month,year}]

Stdout shape:
    {
      "summary": "Found 3 result(s) for \"...\":\n\n1. Title\n   URL: ...\n   ...",
      "query": "...",
      "total_before_filter": N,
      "results": [
        {
          "url": "https://www.youtube.com/watch?v=...",
          "title": "...",
          "duration": 123,             // seconds, or null
          "duration_str": "2:03",       // M:SS or H:MM:SS, "?:??" if unknown
          "views": 12345,               // or null
          "upload_date": "2024-01-15",  // or "" if unknown
          "channel": "...",
          "thumbnail": "..."
        }
      ]
    }

`summary` is a pre-formatted prose block — read it for the user-facing answer,
fall back to `results[]` when a follow-up needs a specific field.

Exit codes:
    0  success (results list may be empty)
    1  search/extraction error (network, blocked, malformed query)
    2  yt-dlp not installed in this Python environment
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from typing import Any

try:
    from yt_dlp import YoutubeDL
    from yt_dlp.utils import DownloadError, ExtractorError
except ImportError as e:
    sys.stderr.write(
        "yt-dlp is not installed in this Python environment.\n"
        "Install with: pip install -r requirements.txt\n"
        f"Detail: {e}\n"
    )
    sys.exit(2)


def format_duration(seconds: float | int | None) -> str:
    if seconds is None or seconds < 0:
        return "?:??"
    s = int(seconds)
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def reformat_date(raw: str | None) -> str:
    if not raw or len(raw) != 8:
        return raw or ""
    return f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}"


def cutoff_yyyymmdd(window: str) -> str:
    days = {"day": 1, "week": 7, "month": 30, "year": 365}[window]
    cutoff = datetime.now(timezone.utc).date() - timedelta(days=days)
    return cutoff.strftime("%Y%m%d")


def map_video(raw: dict) -> dict:
    vid = raw.get("id") or ""
    url = raw.get("webpage_url") or (
        f"https://www.youtube.com/watch?v={vid}" if vid else ""
    )
    thumb = raw.get("thumbnail") or (
        f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg" if vid else ""
    )

    duration = raw.get("duration")
    if not isinstance(duration, (int, float)) or duration < 0:
        duration = None

    views = raw.get("view_count")
    if not isinstance(views, int):
        views = None

    return {
        "url": url,
        "title": raw.get("title") or "(no title)",
        "duration": duration,
        "duration_str": format_duration(duration),
        "views": views,
        "upload_date": reformat_date(raw.get("upload_date")),
        "channel": raw.get("channel") or raw.get("uploader") or "",
        "thumbnail": thumb,
    }


def build_summary(results: list[dict], query: str) -> str:
    if not results:
        return f'No results found for "{query}".'
    blocks = []
    for i, v in enumerate(results, start=1):
        views = f"{v['views']:,}" if v["views"] is not None else "?"
        blocks.append(
            "\n".join([
                f"{i}. {v['title']}",
                f"   URL:      {v['url']}",
                f"   Duration: {v['duration_str']}   Views: {views}",
                f"   Channel:  {v['channel'] or '?'}   Uploaded: {v['upload_date'] or '?'}",
            ])
        )
    return "\n\n".join(blocks)


def search(query: str, max_results: int) -> list[dict]:
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "default_search": f"ytsearch{max_results}",
        "ignoreerrors": True,
        "noprogress": True,
    }
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(query, download=False)
    if not info:
        return []
    entries = info.get("entries") or []
    return [e for e in entries if e]


def main() -> int:
    p = argparse.ArgumentParser(
        prog="youtube_search.py",
        description="Search YouTube and return structured JSON.",
    )
    p.add_argument("query", help="YouTube search query")
    p.add_argument(
        "--max-results",
        type=int,
        default=5,
        help="Number of results, clamped to [1, 20] (default: 5)",
    )
    p.add_argument(
        "--min-duration",
        type=int,
        help="Drop results shorter than this (seconds)",
    )
    p.add_argument(
        "--max-duration",
        type=int,
        help="Drop results longer than this (seconds)",
    )
    p.add_argument(
        "--upload-date",
        choices=["day", "week", "month", "year"],
        help="Drop results uploaded before this window",
    )
    args = p.parse_args()

    max_results = max(1, min(20, args.max_results))

    try:
        raw_videos = search(args.query, max_results)
    except (DownloadError, ExtractorError) as e:
        sys.stderr.write(f"yt-dlp error: {e}\n")
        return 1
    except Exception as e:
        sys.stderr.write(f"unexpected error: {type(e).__name__}: {e}\n")
        return 1

    videos = [map_video(v) for v in raw_videos]

    filtered = videos
    if args.min_duration is not None:
        filtered = [
            v for v in filtered
            if v["duration"] is not None and v["duration"] >= args.min_duration
        ]
    if args.max_duration is not None:
        filtered = [
            v for v in filtered
            if v["duration"] is not None and v["duration"] <= args.max_duration
        ]
    if args.upload_date:
        cutoff = cutoff_yyyymmdd(args.upload_date)
        filtered = [
            v for v in filtered
            if v["upload_date"] and v["upload_date"].replace("-", "") >= cutoff
        ]

    if not filtered:
        if videos:
            summary = (
                f'Found {len(videos)} result(s) for "{args.query}" but none passed '
                f"the filters (min_duration={args.min_duration if args.min_duration is not None else '—'}, "
                f"max_duration={args.max_duration if args.max_duration is not None else '—'}, "
                f"upload_date={args.upload_date or '—'})."
            )
        else:
            summary = f'No results found for "{args.query}".'
    else:
        header = f'Found {len(filtered)} result(s) for "{args.query}"'
        if len(filtered) < len(videos):
            header += f" ({len(videos)} before filters)"
        summary = f"{header}:\n\n{build_summary(filtered, args.query)}"

    json.dump(
        {
            "summary": summary,
            "query": args.query,
            "total_before_filter": len(videos),
            "results": filtered,
        },
        sys.stdout,
        ensure_ascii=False,
        indent=2,
    )
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
