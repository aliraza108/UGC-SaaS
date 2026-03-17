"""
Main Scraper
Imports raw scraper functions, merges YouTube + TikTok + Facebook + X results,
sorts by engagement, saves to a timestamped CSV.
"""
import csv
import asyncio
from datetime import datetime
import os
import re
import shutil
import subprocess
import tempfile
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import FileResponse
from agents import (
    set_default_openai_api, set_tracing_disabled,
    AsyncOpenAI, set_default_openai_client,
)
load_dotenv()

# SDK config (must come before importing scraper modules)
api_key = os.getenv("GEMINI_API_KEY")
client = AsyncOpenAI(
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    api_key=api_key,
)
set_default_openai_api("chat_completions")
set_default_openai_client(client=client)
set_tracing_disabled(True)

# Import the RAW functions (not the @function_tool wrapped objects)
import importlib
import inspect
import json as _json


def _get_raw_fn(module_path: str, fn_name: str):
    """
    Import a module and return the raw callable for fn_name.
    If the attribute is a FunctionTool, try known unwrap attributes.
    Falls back to on_invoke_tool (async, takes ctx + json_str).
    """
    mod = importlib.import_module(module_path)
    obj = getattr(mod, fn_name)

    if inspect.isfunction(obj) or inspect.iscoroutinefunction(obj):
        return obj, "direct"

    for attr in ("_fn", "fn", "func", "__wrapped__", "on_invoke"):
        candidate = getattr(obj, attr, None)
        if candidate and (inspect.isfunction(candidate) or inspect.iscoroutinefunction(candidate)):
            return candidate, attr

    oit = getattr(obj, "on_invoke_tool", None)
    if oit:
        return oit, "on_invoke_tool"

    raise RuntimeError(f"Cannot unwrap {fn_name} from {module_path}: {type(obj)}, attrs={dir(obj)}")


# Unwrap YouTube + TikTok (function tools)
_yt_fn, _yt_mode = _get_raw_fn("youtube", "youtube_scrap")
_tt_fn, _tt_mode = _get_raw_fn("tiktok", "TikTok_search")
print(f"[init] youtube_scrap unwrapped via: {_yt_mode}")
print(f"[init] TikTok_search unwrapped via: {_tt_mode}")

# Direct imports for Facebook posts + X posts (plain functions)
_fb_fn, _fb_mode = _get_raw_fn("facebook", "Facebook_search")
_x_fn, _x_mode = _get_raw_fn("twitter", "X_search")
print(f"[init] Facebook_search unwrapped via: {_fb_mode}")
print(f"[init] X_search unwrapped via: {_x_mode}")


# Callers
async def _call_youtube(query: str, max_results: int) -> list:
    if _yt_mode == "on_invoke_tool":
        raw = await _yt_fn(None, _json.dumps({"QUERY": query, "MAX_RESULTS": max_results}))
        return raw if isinstance(raw, list) else []
    if inspect.iscoroutinefunction(_yt_fn):
        return await _yt_fn(query, max_results)
    return _yt_fn(query, max_results)


def _call_tiktok(query: str, max_results: int) -> list:
    if _tt_mode == "on_invoke_tool":
        import asyncio as _aio
        raw = _aio.run(_tt_fn(None, _json.dumps({"search_keywords": query, "results_per_keyword": max_results})))
        return raw if isinstance(raw, list) else []
    if inspect.iscoroutinefunction(_tt_fn):
        return asyncio.run(_tt_fn(query, max_results))
    return _tt_fn(query, max_results)


def _call_facebook(query: str, max_results: int) -> list:
    if _fb_mode == "on_invoke_tool":
        import asyncio as _aio
        raw = _aio.run(_fb_fn(None, _json.dumps({
            "search_keywords": query,
            "results_per_keyword": max_results,
            "save_files": False,
        })))
        return raw if isinstance(raw, list) else []
    if inspect.iscoroutinefunction(_fb_fn):
        return asyncio.run(_fb_fn(search_keywords=query, results_per_keyword=max_results, save_files=False))
    return _fb_fn(search_keywords=query, results_per_keyword=max_results, save_files=False)


def _call_x(query: str, max_results: int) -> list:
    if _x_mode == "on_invoke_tool":
        import asyncio as _aio
        raw = _aio.run(_x_fn(None, _json.dumps({
            "search_keywords": query,
            "results_per_keyword": max_results,
            "save_files": False,
        })))
        return raw if isinstance(raw, list) else []
    if inspect.iscoroutinefunction(_x_fn):
        return asyncio.run(_x_fn(search_keywords=query, results_per_keyword=max_results, save_files=False))
    return _x_fn(search_keywords=query, results_per_keyword=max_results, save_files=False)


# CSV unified schema
CSV_COLUMNS = [
    "platform", "content_type", "video_type",
    "transcript_available", "transcript_generated",
    "post_id", "title", "caption",
    "views", "likes", "comments", "shares", "saves",
    "duration_sec", "author", "author_url", "author_avatar",
    "post_url", "cover_url", "posted_at",
    "music_name", "music_author", "frame_path", "thumbnail_path", "transcript",
    # Facebook / X extra fields
    "rank", "total_reactions", "loves", "hahas", "wows", "sads", "angrys",
    "replies", "quotes", "engagement_score",
    "conversation_id", "screen_name",
    "followers", "following", "bio",
    "media_type", "media_id", "media_ids", "all_media_ids",
    "author_id", "author_pic",
]

TEMP_DIR = "temp_media"


def _has_tool(tool_name: str) -> bool:
    return shutil.which(tool_name) is not None


def _preflight_checks() -> None:
    print("\n[PRECHECK] Tool availability:")
    tools = {
        "yt-dlp": _has_tool("yt-dlp"),
        "ffmpeg": _has_tool("ffmpeg"),
        "whisper (CLI)": _has_tool("whisper"),
    }
    for name, ok in tools.items():
        print(f"  - {name}: {'OK' if ok else 'MISSING'}")

    print("\n[PRECHECK] Python packages:")
    try:
        import whisper as _whisper  # openai-whisper
        _ = _whisper.__version__ if hasattr(_whisper, "__version__") else "present"
        print("  - openai-whisper: OK")
    except Exception:
        print("  - openai-whisper: MISSING")

    model_name = os.getenv("WHISPER_MODEL", "base")
    print(f"\n[PRECHECK] Whisper model: {model_name}")
    print("  - Tip: set WHISPER_MODEL=tiny|base|small|medium|large")
    print("")


def _download_video(url: str, out_path: str) -> bool:
    if not url or not _has_tool("yt-dlp"):
        return False
    try:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        subprocess.run(
            ["yt-dlp", "-f", "mp4", "-o", out_path, url, "--quiet", "--no-warnings"],
            check=True,
            timeout=120,
        )
        return os.path.exists(out_path)
    except Exception:
        return False


def _download_image(url: str, path: str) -> bool:
    if not url:
        return False
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        r = requests.get(url, timeout=20)
        if not r.ok:
            return False
        with open(path, "wb") as f:
            f.write(r.content)
        return os.path.exists(path)
    except Exception:
        return False


def _extract_frame_from_file(video_path: str, frame_path: str, seconds: int = 5) -> bool:
    if not video_path or not os.path.exists(video_path) or not _has_tool("ffmpeg"):
        return False
    try:
        os.makedirs(os.path.dirname(frame_path), exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-ss", str(seconds), "-i", video_path,
                "-frames:v", "1", "-q:v", "2", "-y", frame_path, "-loglevel", "quiet",
            ],
            check=True,
            timeout=45,
        )
        return os.path.exists(frame_path)
    except Exception:
        return False


def _extract_frame_from_url(url: str, frame_path: str, seconds: int = 5) -> bool:
    if not url or not _has_tool("ffmpeg"):
        return False
    try:
        os.makedirs(os.path.dirname(frame_path), exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-ss", str(seconds), "-i", url,
                "-frames:v", "1", "-q:v", "2", "-y", frame_path, "-loglevel", "quiet",
            ],
            check=True,
            timeout=45,
        )
        return os.path.exists(frame_path)
    except Exception:
        return False


def _safe_slug(text: str) -> str:
    text = re.sub(r"\s+", "_", text.strip())
    text = re.sub(r"[^a-zA-Z0-9_-]+", "", text)
    return text[:40] or "keyword"


def _ensure_frame(item: dict, keyword: str) -> None:
    if item.get("frame_path") and os.path.exists(item["frame_path"]):
        return
    post_url = item.get("post_url") or ""
    cover_url = item.get("cover_url") or ""
    if not post_url and not cover_url:
        return
    post_id = item.get("post_id") or "video"
    safe_kw = _safe_slug(keyword)
    frames_dir = os.path.join("frames", safe_kw)
    frame_path = os.path.join(frames_dir, f"{post_id}_5s.jpg")
    # Prefer local download for reliable frame extraction
    if post_url and _has_tool("yt-dlp") and _has_tool("ffmpeg"):
        with tempfile.TemporaryDirectory() as tmp:
            video_path = os.path.join(tmp, f"{post_id}.mp4")
            if _download_video(post_url, video_path):
                if _extract_frame_from_file(video_path, frame_path, seconds=5):
                    item["frame_path"] = frame_path
                    return
    # Fallback to streaming frame extraction
    if _extract_frame_from_url(post_url, frame_path, seconds=5):
        item["frame_path"] = frame_path
        return
    # Fallback to thumbnail if video frame fails
    frame_path = os.path.join(frames_dir, f"{post_id}_thumb.jpg")
    if _download_image(cover_url, frame_path):
        item["frame_path"] = frame_path


def _generate_transcript_with_whisper(url: str, post_id: str) -> str | None:
    if not url or not _has_tool("yt-dlp"):
        return None
    model_name = os.getenv("WHISPER_MODEL", "base")
    with tempfile.TemporaryDirectory() as tmp:
        audio_path = os.path.join(tmp, f"{post_id}.mp3")
        try:
            subprocess.run(
                ["yt-dlp", "-x", "--audio-format", "mp3", "-o", audio_path, url, "--quiet", "--no-warnings"],
                check=True,
                timeout=180,
            )
            if not os.path.exists(audio_path):
                return None

            # Prefer the openai-whisper (free) Python package if installed.
            try:
                import whisper as _whisper  # openai-whisper
                model = _whisper.load_model(model_name)
                result = model.transcribe(audio_path, fp16=False, language="en")
                text = (result or {}).get("text", "").strip()
                return text or None
            except Exception:
                pass

            # Fallback to CLI if available.
            if _has_tool("whisper"):
                subprocess.run(
                    [
                        "whisper", audio_path,
                        "--model", model_name,
                        "--language", "en",
                        "--fp16", "False",
                        "--output_format", "txt",
                        "--output_dir", tmp,
                    ],
                    check=True,
                    timeout=300,
                )
                txt_path = os.path.join(tmp, f"{post_id}.txt")
                if os.path.exists(txt_path):
                    with open(txt_path, "r", encoding="utf-8") as f:
                        return f.read().strip()
        except Exception:
            return None
    return None


def _is_video_item(item: dict) -> bool:
    return _infer_content_type(item) == "video"


def _fallback_transcript_text(item: dict) -> str:
    text = (item.get("caption") or "").strip() or (item.get("title") or "").strip()
    text = re.sub(r"\s+", " ", text)
    return text[:1000]


def _ensure_transcript(item: dict) -> None:
    transcript = (item.get("transcript") or "").strip()
    if transcript:
        item["transcript_available"] = "yes"
        item["transcript_generated"] = "no"
        return

    # For text-based posts (Facebook / X), the caption IS the transcript
    if not _is_video_item(item):
        fallback = _fallback_transcript_text(item)
        if fallback:
            item["transcript"] = fallback
            item["transcript_available"] = "yes"
            item["transcript_generated"] = "caption"
        else:
            item["transcript_available"] = "no"
            item["transcript_generated"] = "no"
        return

    # For videos: try whisper first, then caption fallback
    url = item.get("post_url") or ""
    post_id = item.get("post_id") or "video"
    generated = _generate_transcript_with_whisper(url, post_id)
    if generated:
        item["transcript"] = generated
        item["transcript_available"] = "yes"
        item["transcript_generated"] = "whisper"
    else:
        fallback = _fallback_transcript_text(item)
        if fallback:
            item["transcript"] = fallback
            item["transcript_available"] = "yes"
            item["transcript_generated"] = "caption_fallback"
        else:
            item["transcript_available"] = "no"
            item["transcript_generated"] = "no"


def _classify_video_type(text: str) -> str:
    t = (text or "").lower()
    rules = [
        ("ugc", ["ugc", "user generated", "my honest", "my experience"]),
        ("product_demo", ["demo", "demonstration", "showing", "how it works"]),
        ("tutorial", ["how to", "tutorial", "step by step", "guide"]),
        ("review", ["review", "rating", "pros and cons"]),
        ("unboxing", ["unboxing", "unbox"]),
        ("before_after", ["before and after", "before/after", "transformation"]),
        ("text_on_screen", ["text on screen", "caption says", "read this"]),
        ("talking_head", ["talking", "speaking", "story time", "i'm going to"]),
        ("podcast_clip", ["podcast", "episode", "host", "guest"]),
        ("gaming", ["gameplay", "gaming", "stream", "fps", "valorant", "fortnite"]),
        ("dance", ["dance", "choreo", "choreography"]),
        ("meme", ["meme", "funny", "lol", "joke"]),
    ]
    for label, keys in rules:
        if any(k in t for k in keys):
            return label
    return "general"


def _strip_disallowed_fields(item: dict) -> None:
    item.pop("hook", None)


def _infer_content_type(item: dict) -> str:
    if item.get("duration_sec"):
        return "video"
    media_type = (item.get("media_type") or "").lower()
    if "video" in media_type or "reel" in media_type:
        return "video"
    if item.get("platform") in ("YouTube", "TikTok"):
        return "video"
    return "post"


def _normalize_item(item: dict) -> dict:
    if not item.get("author_avatar"):
        item["author_avatar"] = item.get("author_pic") or ""
    if "comments" not in item and "replies" in item:
        item["comments"] = item.get("replies")
    if "shares" not in item:
        item["shares"] = item.get("shares") or 0
    if "views" not in item:
        item["views"] = item.get("views") or 0
    if "likes" not in item:
        item["likes"] = item.get("likes") or 0
    if "transcript_available" not in item:
        item["transcript_available"] = "yes" if item.get("transcript") else "no"
    if "transcript_generated" not in item:
        item["transcript_generated"] = "no"
    if "content_type" not in item:
        item["content_type"] = _infer_content_type(item)
    if "video_type" not in item:
        item["video_type"] = _classify_video_type(
            " ".join([
                str(item.get("title") or ""),
                str(item.get("caption") or ""),
                str(item.get("transcript") or ""),
            ])
        )
    return item


def _sort_score(item: dict) -> int:
    views = int(item.get("views") or 0)
    total_reactions = int(item.get("total_reactions") or 0)
    likes = int(item.get("likes") or 0)
    comments = int(item.get("comments") or 0)
    shares = int(item.get("shares") or 0)
    return max(views, total_reactions, likes) + comments + shares


def _ensure_thumbnail(item: dict, keyword: str) -> None:
    """Download cover_url / thumbnail to disk so it's always available."""
    cover_url = item.get("cover_url") or ""
    if not cover_url:
        return
    # Already downloaded?
    existing = item.get("thumbnail_path") or ""
    if existing and os.path.exists(existing):
        return
    post_id = item.get("post_id") or "thumb"
    safe_kw = _safe_slug(keyword)
    thumbs_dir = os.path.join("frames", safe_kw)
    thumb_path = os.path.join(thumbs_dir, f"{post_id}_thumb.jpg")
    if os.path.exists(thumb_path):
        item["thumbnail_path"] = thumb_path
        return
    if _download_image(cover_url, thumb_path):
        item["thumbnail_path"] = thumb_path
        print(f"     [THUMB] {post_id} -> {thumb_path}")


def _enrich_all_items(items: list, query: str) -> list:
    """
    Single-pass enrichment: frame extraction, thumbnail download,
    transcript generation, normalization.  Mutates items in-place.
    """
    total = len(items)
    for i, v in enumerate(items, 1):
        label = (v.get("title") or v.get("post_id") or "?")[:50]
        platform = v.get("platform", "?")
        print(f"\n[ENRICH {i}/{total}] [{platform}] {label}")

        # 1) Frame extraction (video -> 5s frame)
        _ensure_frame(v, query)
        if v.get("frame_path"):
            print(f"     [FRAME] {v['frame_path']}")

        # 2) Thumbnail download (cover image)
        _ensure_thumbnail(v, query)
        if v.get("thumbnail_path"):
            print(f"     [THUMB] {v['thumbnail_path']}")

        # 3) Transcript (whisper / API / fallback)
        _ensure_transcript(v)
        t_status = v.get("transcript_available", "no")
        t_gen = v.get("transcript_generated", "no")
        t_len = len(v.get("transcript") or "")
        print(f"     [TRANSCRIPT] available={t_status} generated={t_gen} len={t_len}")

        # 4) Normalize fields
        _normalize_item(v)
        _strip_disallowed_fields(v)

    return items


def save_to_csv(items: list, query: str) -> str:
    safe_q = query.replace(" ", "_")[:30]
    os.makedirs("data", exist_ok=True)
    filename = os.path.join("data", f"results_{safe_q}.csv")

    with open(filename, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for v in items:
            writer.writerow({col: v.get(col, "") for col in CSV_COLUMNS})

    print(f"\n[SAVED] {len(items)} rows -> {filename}")
    return filename


def save_to_json(items: list, query: str) -> str:
    safe_q = query.replace(" ", "_")[:30]
    os.makedirs("data", exist_ok=True)
    filename = os.path.join("data", f"results_{safe_q}.json")

    with open(filename, "w", encoding="utf-8") as f:
        import json
        json.dump(items, f, ensure_ascii=False, indent=2)
    print(f"[SAVED] JSON -> {filename}")
    return filename
async def _run_async(query: str, max_results: int) -> list:
    all_items = []

    print("-> Fetching YouTube Shorts...")
    try:
        yt = await _call_youtube(query, max_results)
        all_items.extend(yt)
        print(f"   OK YouTube: {len(yt)} videos")
    except Exception as e:
        print(f"   ERR YouTube: {e}")

    print("-> Fetching TikTok videos...")
    try:
        loop = asyncio.get_event_loop()
        tt = await loop.run_in_executor(None, _call_tiktok, query, max_results)
        all_items.extend(tt)
        print(f"   OK TikTok: {len(tt)} videos")
    except Exception as e:
        print(f"   ERR TikTok: {e}")

    print("-> Fetching Facebook posts...")
    try:
        loop = asyncio.get_event_loop()
        fb = await loop.run_in_executor(None, _call_facebook, query, max_results)
        all_items.extend(fb)
        print(f"   OK Facebook: {len(fb)} posts")
    except Exception as e:
        print(f"   ERR Facebook: {e}")

    print("-> Fetching X posts...")
    try:
        loop = asyncio.get_event_loop()
        xp = await loop.run_in_executor(None, _call_x, query, max_results)
        all_items.extend(xp)
        print(f"   OK X: {len(xp)} posts")
    except Exception as e:
        print(f"   ERR X: {e}")

    return all_items


def run_scraper(query: str, max_results: int = 10) -> str | None:
    print(f"\n{'='*70}")
    print(f"  Query: '{query}'   Max per platform: {max_results}")
    print(f"{'='*70}\n")

    all_items = asyncio.run(_run_async(query, max_results))

    if not all_items:
        print("[!] No items collected - check API keys / network.")
        return None

    # Platform summary
    counts: dict = {}
    for v in all_items:
        p = v.get("platform", "Unknown")
        counts[p] = counts.get(p, 0) + 1
    print("\n[STATS] Total: {} items | {}".format(
        len(all_items),
        "  ".join(f"{p}: {n}" for p, n in counts.items())
    ))

    # Single-pass enrichment: frames + thumbnails + transcripts + normalize
    all_items.sort(key=lambda v: int(v.get("views") or 0), reverse=True)
    _enrich_all_items(all_items, query)

    csv_file_views = save_to_csv(all_items, query)
    save_to_json(all_items, query)

    # Top 5 preview
    print("\n[TOP] 5 by engagement score:")
    for i, v in enumerate(all_items[:5], 1):
        title = str(v.get("title", ""))[:55]
        score = _sort_score(v)
        print(f"   #{i} [{v.get('platform','?')}] {title} - score {score:,}")

    return csv_file_views


# ── FastAPI app ──────────────────────────────────────────────────────────────

app = FastAPI(title="Reels Scraper API", version="0.1.0")

from fastapi.staticfiles import StaticFiles


def _add_urls_to_items(items: list, query: str) -> None:
    """Add API-accessible URLs for frame_path and thumbnail_path."""
    for item in items:
        fp = item.get("frame_path") or ""
        if fp and os.path.exists(fp):
            # frames/keyword/postid_5s.jpg -> /frames/keyword/postid_5s.jpg
            item["frame_url"] = "/" + fp.replace("\\", "/")
        else:
            item["frame_url"] = None

        tp = item.get("thumbnail_path") or ""
        if tp and os.path.exists(tp):
            item["thumbnail_url"] = "/" + tp.replace("\\", "/")
        else:
            # Fall back to the original cover_url (remote)
            item["thumbnail_url"] = item.get("cover_url") or None


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/preflight")
async def preflight():
    """Check tool/package availability."""
    _preflight_checks()
    return {"status": "preflight complete"}


@app.get("/scrape")
async def scrape(
    query: str = Query(..., description="Search query"),
    max_results: int = Query(10, ge=1, le=100, description="Max results per platform"),
):
    """
    Scrape YouTube, TikTok, Facebook, and X for the given query.

    For every item this endpoint:
      - Extracts a video frame at the 5th second (frame_url)
      - Downloads the thumbnail / cover image (thumbnail_url)
      - Generates or fetches the transcript (transcript field)

    Returns all data inline AND saves CSV + JSON files to disk.
    """
    print(f"\n{'='*70}")
    print(f"  Query: '{query}'   Max per platform: {max_results}")
    print(f"{'='*70}\n")

    # 1) Scrape all platforms
    all_items = await _run_async(query, max_results)

    if not all_items:
        raise HTTPException(status_code=404, detail="No items collected - check API keys / network.")

    # Platform summary
    counts: dict = {}
    for v in all_items:
        p = v.get("platform", "Unknown")
        counts[p] = counts.get(p, 0) + 1
    print("\n[STATS] Total: {} items | {}".format(
        len(all_items),
        "  ".join(f"{p}: {n}" for p, n in counts.items())
    ))

    # 2) Sort by views
    all_items.sort(key=lambda v: int(v.get("views") or 0), reverse=True)

    # 3) Single-pass enrichment: frames + thumbnails + transcripts + normalize
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, _enrich_all_items, all_items, query)

    # 4) Save CSV + JSON
    csv_file = await loop.run_in_executor(None, save_to_csv, all_items, query)
    json_file = await loop.run_in_executor(None, save_to_json, all_items, query)

    # 5) Add API-accessible URLs for frames & thumbnails
    _add_urls_to_items(all_items, query)

    # 6) Build per-item summary stats
    transcript_count = sum(1 for v in all_items if (v.get("transcript") or "").strip())
    frame_count = sum(1 for v in all_items if v.get("frame_url"))
    thumbnail_count = sum(1 for v in all_items if v.get("thumbnail_url"))

    return {
        "query": query,
        "total": len(all_items),
        "platforms": counts,
        "enrichment": {
            "transcripts": transcript_count,
            "frames": frame_count,
            "thumbnails": thumbnail_count,
        },
        "csv_download": f"/download/csv?query={query}",
        "json_download": f"/download/json?query={query}",
        "csv_file": csv_file,
        "json_file": json_file,
        "results": all_items,
    }


@app.get("/download/csv")
async def download_csv(
    query: str = Query(..., description="Query used during scrape"),
):
    """Download a previously saved CSV file."""
    safe_q = query.replace(" ", "_")[:30]
    path = os.path.join("data", f"results_{safe_q}.csv")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="CSV not found. Run /scrape first.")
    return FileResponse(path, media_type="text/csv", filename=os.path.basename(path))


@app.get("/download/json")
async def download_json(
    query: str = Query(..., description="Query used during scrape"),
):
    """Download a previously saved JSON file."""
    safe_q = query.replace(" ", "_")[:30]
    path = os.path.join("data", f"results_{safe_q}.json")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="JSON not found. Run /scrape first.")
    return FileResponse(path, media_type="application/json", filename=os.path.basename(path))


@app.get("/download/frame")
async def download_frame(
    path: str = Query(..., description="Frame path from scrape results, e.g. frames/keyword/postid_5s.jpg"),
):
    """Download a specific frame or thumbnail image."""
    # Prevent path traversal
    safe = os.path.normpath(path)
    if ".." in safe or not safe.startswith("frames"):
        raise HTTPException(status_code=400, detail="Invalid frame path.")
    if not os.path.exists(safe):
        raise HTTPException(status_code=404, detail="Frame not found.")
    return FileResponse(safe, media_type="image/jpeg", filename=os.path.basename(safe))


# Static file mount MUST come after all @app.get routes
os.makedirs("frames", exist_ok=True)
app.mount("/frames", StaticFiles(directory="frames"), name="frames")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
