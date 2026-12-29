#!/usr/bin/env python3
"""YouTube research helper: search, inspect, retrieve captions, and export research packs."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, urlparse
from urllib.request import Request, urlopen


API_BASE = "https://www.googleapis.com/youtube/v3"


class AgentError(Exception):
    """Expected user-facing error."""


def extract_video_id(value: str) -> str:
    """Extract a YouTube video ID from a URL or accept a bare ID."""
    value = value.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", value):
        return value

    parsed = urlparse(value if "://" in value else "https://" + value)
    host = (parsed.hostname or "").lower()
    if host.endswith("youtu.be"):
        candidate = parsed.path.strip("/").split("/")[0]
    elif host.endswith("youtube.com") or host.endswith("youtube-nocookie.com"):
        if parsed.path == "/watch":
            candidate = parse_qs(parsed.query).get("v", [""])[0]
        else:
            parts = [part for part in parsed.path.split("/") if part]
            candidate = parts[1] if len(parts) >= 2 and parts[0] in {
                "shorts", "embed", "live", "v"
            } else ""
    else:
        candidate = ""

    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", candidate or ""):
        raise AgentError("Could not find a valid 11-character YouTube video ID in that URL.")
    return candidate


def parse_duration(value: str) -> str:
    """Convert an ISO-8601 YouTube duration such as PT1H2M3S to HH:MM:SS."""
    match = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", value or "")
    if not match:
        return value or "Unknown"
    hours, minutes, seconds = (int(part or 0) for part in match.groups())
    total = hours * 3600 + minutes * 60 + seconds
    return str(timedelta(seconds=total))


def api_get(resource: str, params: dict) -> dict:
    key = os.getenv("YOUTUBE_API_KEY")
    if not key:
        raise AgentError(
            "YOUTUBE_API_KEY is not set. Enable YouTube Data API v3 in Google Cloud "
            "and set the key as an environment variable."
        )
    from urllib.parse import urlencode

    query = dict(params)
    query["key"] = key
    url = f"{API_BASE}/{resource}?{urlencode(query)}"
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "youtube-research-agent/1.0"})
    try:
        with urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1200]
        raise AgentError(f"YouTube API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise AgentError(f"Could not connect to YouTube API: {exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise AgentError("YouTube API returned invalid JSON.") from exc


def get_video(video_id: str) -> dict:
    payload = api_get("videos", {
        "part": "snippet,contentDetails,statistics",
        "id": video_id,
    })
    items = payload.get("items", [])
    if not items:
        raise AgentError("No accessible public video was returned for that ID.")
    item = items[0]
    snippet = item.get("snippet", {})
    details = item.get("contentDetails", {})
    stats = item.get("statistics", {})
    return {
        "video_id": video_id,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "title": snippet.get("title"),
        "channel": snippet.get("channelTitle"),
        "channel_id": snippet.get("channelId"),
        "published_at": snippet.get("publishedAt"),
        "description": snippet.get("description"),
        "duration": parse_duration(details.get("duration", "")),
        "duration_iso8601": details.get("duration"),
        "tags": snippet.get("tags", []),
        "category_id": snippet.get("categoryId"),
        "default_language": snippet.get("defaultLanguage") or snippet.get("defaultAudioLanguage"),
        "statistics": {
            key: stats.get(key) for key in ("viewCount", "likeCount", "commentCount") if key in stats
        },
    }


def search_videos(query: str, limit: int = 10, language: str | None = None,
                  order: str = "relevance", region: str | None = None) -> list[dict]:
    limit = max(1, min(limit, 50))
    params = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "maxResults": limit,
        "order": order,
    }
    if language:
        params["relevanceLanguage"] = language
    if region:
        params["regionCode"] = region.upper()
    payload = api_get("search", params)
    ids = [
        item.get("id", {}).get("videoId")
        for item in payload.get("items", [])
        if item.get("id", {}).get("videoId")
    ]
    if not ids:
        return []
    # One videos.list request enriches the search results with duration and statistics.
    details = api_get("videos", {
        "part": "snippet,contentDetails,statistics",
        "id": ",".join(ids[:50]),
    })
    by_id = {item.get("id"): item for item in details.get("items", [])}
    results = []
    for video_id in ids:
        item = by_id.get(video_id)
        if not item:
            continue
        snippet = item.get("snippet", {})
        content = item.get("contentDetails", {})
        stats = item.get("statistics", {})
        results.append({
            "video_id": video_id,
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "title": snippet.get("title"),
            "channel": snippet.get("channelTitle"),
            "published_at": snippet.get("publishedAt"),
            "description": snippet.get("description"),
            "duration": parse_duration(content.get("duration", "")),
            "view_count": stats.get("viewCount"),
            "like_count": stats.get("likeCount"),
        })
    return results


def get_transcript(video_id: str, languages: list[str]) -> dict:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError as exc:
        raise AgentError(
            "Transcript dependency is missing. Run: pip install -r requirements.txt"
        ) from exc

    try:
        fetched = YouTubeTranscriptApi().fetch(video_id, languages=languages)
    except Exception as exc:  # library exposes several version-specific exception classes
        raise AgentError(
            "Transcript retrieval failed. Captions may be disabled, unavailable in the "
            "requested languages, restricted, or temporarily blocked. "
            f"Details: {type(exc).__name__}: {exc}"
        ) from exc

    raw = fetched.to_raw_data()
    return {
        "language": getattr(fetched, "language", None),
        "language_code": getattr(fetched, "language_code", None),
        "is_generated": getattr(fetched, "is_generated", None),
        "segments": [
            {
                "start": round(float(item.get("start", 0)), 3),
                "duration": round(float(item.get("duration", 0)), 3),
                "text": item.get("text", ""),
            }
            for item in raw
        ],
        "text": " ".join(item.get("text", "").strip() for item in raw).strip(),
    }


def make_research_pack(video_url: str, languages: list[str]) -> dict:
    video_id = extract_video_id(video_url)
    metadata = get_video(video_id)
    transcript = get_transcript(video_id, languages)
    return {
        "source": "YouTube",
        "retrieved_by": "youtube_agent.py",
        "metadata": metadata,
        "transcript": transcript,
        "analysis_guidance": (
            "Use the transcript as the primary source. Cite timestamps from segment start "
            "times. Treat suggested chapters as AI-generated, not creator-provided. "
            "Separate speaker claims from independently verified facts."
        ),
    }


def emit(data: object, output: str | None = None) -> None:
    rendered = json.dumps(data, ensure_ascii=False, indent=2)
    if output:
        with open(output, "w", encoding="utf-8") as handle:
            handle.write(rendered + "\n")
        print(f"Saved JSON to {output}", file=sys.stderr)
    else:
        print(rendered)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Search YouTube, inspect public videos, retrieve available captions, and create research packs."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    search = sub.add_parser("search", help="Search public YouTube videos (requires API key).")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=10)
    search.add_argument("--language", help="Two-letter relevance language, e.g. en or hi.")
    search.add_argument("--region", help="Two-letter region code, e.g. IN.")
    search.add_argument("--order", choices=["relevance", "date", "rating", "viewCount", "title"], default="relevance")
    search.add_argument("--output")

    inspect = sub.add_parser("inspect", help="Fetch public video metadata (requires API key).")
    inspect.add_argument("url")
    inspect.add_argument("--output")

    transcript = sub.add_parser("transcript", help="Fetch available captions (no Data API key required).")
    transcript.add_argument("url")
    transcript.add_argument("--languages", nargs="+", default=["en"])
    transcript.add_argument("--output")

    pack = sub.add_parser("research-pack", help="Combine public metadata and captions into JSON.")
    pack.add_argument("url")
    pack.add_argument("--languages", nargs="+", default=["en"])
    pack.add_argument("--output")

    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        if args.command == "search":
            result = search_videos(args.query, args.limit, args.language, args.order, args.region)
        elif args.command == "inspect":
            result = get_video(extract_video_id(args.url))
        elif args.command == "transcript":
            video_id = extract_video_id(args.url)
            result = {
                "video_id": video_id,
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "transcript": get_transcript(video_id, args.languages),
            }
        else:
            result = make_research_pack(args.url, args.languages)
        emit(result, args.output)
        return 0
    except AgentError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
