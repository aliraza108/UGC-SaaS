"""
Reels Scraper API — Vercel-ready FastAPI app
Scrapes YouTube, TikTok, Facebook, X for viral reels/videos.
Detects "outperformed" content (high views relative to creator followers).
"""

import asyncio
import csv
import json
import os
import re
from datetime import datetime

import requests
from dotenv import load_dotenv
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from apify_client import ApifyClient

load_dotenv()

# ── Config ────────────────────────────────────────────────────────────────────

APIFY_API_TOKEN = os.getenv("APIFY_API_TOKEN", "")
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")

APIFY_ACTOR_TIKTOK = os.getenv("APIFY_ACTOR_TIKTOK", "GdWCkxBtKWOsKjdch")
APIFY_ACTOR_FACEBOOK = os.getenv("APIFY_ACTOR_FACEBOOK_POSTS", "TMBawM4LZpKN15DZX")
APIFY_ACTOR_X = os.getenv("APIFY_ACTOR_X_POSTS", "rBaTEHzveTxZPraGv")

# Viral detection thresholds
OUTPERFORMED_VIEWS_FOLLOWERS_RATIO = 10  # views >= 10x followers
OUTPERFORMED_MIN_VIEWS = 10000  # minimum views to qualify
LOW_FOLLOWER_THRESHOLD = 50000  # "low followers" ceiling

# ── FastAPI App ───────────────────────────────────────────────────────────────

app = FastAPI(title="Viral Reels Scraper API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def safe_int(val, default=0):
    try:
        return int(val or default)
    except Exception:
        return default


def _classify_video_type(text: str) -> str:
    t = (text or "").lower()
    rules = [
        ("ugc", ["ugc", "user generated", "my honest", "my experience"]),
        ("product_demo", ["demo", "demonstration", "showing", "how it works"]),
        ("tutorial", ["how to", "tutorial", "step by step", "guide"]),
        ("review", ["review", "rating", "pros and cons"]),
        ("unboxing", ["unboxing", "unbox"]),
        ("before_after", ["before and after", "before/after", "transformation"]),
        ("talking_head", ["talking", "speaking", "story time", "i'm going to"]),
        ("podcast_clip", ["podcast", "episode", "host", "guest"]),
        ("meme", ["meme", "funny", "lol", "joke"]),
    ]
    for label, keys in rules:
        if any(k in t for k in keys):
            return label
    return "general"


def _infer_content_type(item: dict) -> str:
    if item.get("duration_sec"):
        return "video"
    media_type = (item.get("media_type") or "").lower()
    if "video" in media_type or "reel" in media_type:
        return "video"
    if item.get("platform") in ("YouTube", "TikTok"):
        return "video"
    return "post"


def _detect_viral_status(item: dict) -> dict:
    """
    Detect if content outperformed relative to creator size.
    Returns viral_status dict with: is_outperformed, viral_score, performance_label
    """
    views = safe_int(item.get("views"))
    likes = safe_int(item.get("likes"))
    comments = safe_int(item.get("comments"))
    shares = safe_int(item.get("shares"))
    followers = safe_int(item.get("followers"))

    # Engagement score (normalized)
    engagement = views + (likes * 5) + (comments * 10) + (shares * 15)

    result = {
        "is_outperformed": False,
        "viral_score": 0,
        "performance_label": "normal",
        "views_to_followers_ratio": None,
        "engagement_score": engagement,
    }

    if followers > 0:
        ratio = views / followers if followers > 0 else 0
        result["views_to_followers_ratio"] = round(ratio, 2)

        if (
            views >= OUTPERFORMED_MIN_VIEWS
            and followers <= LOW_FOLLOWER_THRESHOLD
            and ratio >= OUTPERFORMED_VIEWS_FOLLOWERS_RATIO
        ):
            result["is_outperformed"] = True
            result["performance_label"] = "outperformed"
            result["viral_score"] = min(100, int(ratio * 2))
        elif ratio >= OUTPERFORMED_VIEWS_FOLLOWERS_RATIO / 2:
            result["performance_label"] = "above_average"
            result["viral_score"] = min(60, int(ratio))
    elif views >= OUTPERFORMED_MIN_VIEWS * 5:
        # No follower data but very high views — likely viral
        result["performance_label"] = "high_reach"
        result["viral_score"] = min(80, views // 10000)

    return result


def _normalize_item(item: dict) -> dict:
    """Normalize and enrich a single item."""
    if not item.get("author_avatar"):
        item["author_avatar"] = item.get("author_pic") or ""
    if "comments" not in item and "replies" in item:
        item["comments"] = item.get("replies")
    item.setdefault("shares", 0)
    item.setdefault("views", 0)
    item.setdefault("likes", 0)
    item.setdefault("saves", 0)
    item.setdefault("followers", 0)

    # Content classification
    item["content_type"] = item.get("content_type") or _infer_content_type(item)
    item["video_type"] = item.get("video_type") or _classify_video_type(
        " ".join(filter(None, [
            str(item.get("title") or ""),
            str(item.get("caption") or ""),
            str(item.get("transcript") or ""),
        ]))
    )

    # Transcript from caption if not available
    if not (item.get("transcript") or "").strip():
        caption = (item.get("caption") or "").strip()
        if caption:
            item["transcript"] = caption[:2000]
            item["transcript_source"] = "caption"
        else:
            item["transcript"] = ""
            item["transcript_source"] = "none"
    else:
        item["transcript_source"] = "extracted"

    # Viral detection
    viral = _detect_viral_status(item)
    item.update(viral)

    # Thumbnail fallback
    if not item.get("thumbnail_url"):
        item["thumbnail_url"] = item.get("cover_url") or ""

    return item


# ── Platform Scrapers ─────────────────────────────────────────────────────────

def scrape_youtube(query: str, max_results: int) -> list:
    """Scrape YouTube Shorts via YouTube Data API v3."""
    if not YOUTUBE_API_KEY:
        print("[SKIP] YouTube: no API key")
        return []

    try:
        import isodate
    except ImportError:
        print("[SKIP] YouTube: isodate not installed")
        return []

    try:
        search_resp = requests.get(
            "https://www.googleapis.com/youtube/v3/search",
            params={
                "part": "snippet",
                "q": query,
                "type": "video",
                "videoDuration": "short",
                "maxResults": max_results,
                "key": YOUTUBE_API_KEY,
            },
            timeout=15,
        )
        search_data = search_resp.json()

        if "error" in search_data:
            print(f"[ERR] YouTube API: {search_data['error'].get('message', '')}")
            return []

        video_ids = [item["id"]["videoId"] for item in search_data.get("items", [])]
        if not video_ids:
            return []

        # Get video details + stats
        details_resp = requests.get(
            "https://www.googleapis.com/youtube/v3/videos",
            params={
                "part": "contentDetails,statistics,snippet",
                "id": ",".join(video_ids),
                "key": YOUTUBE_API_KEY,
            },
            timeout=15,
        )
        details_data = details_resp.json()

        shorts = []
        for v in details_data.get("items", []):
            duration_sec = isodate.parse_duration(
                v["contentDetails"]["duration"]
            ).total_seconds()
            if duration_sec > 180:  # skip long videos
                continue

            snippet = v["snippet"]
            stats = v.get("statistics", {})

            # Try getting transcript
            transcript = ""
            try:
                from youtube_transcript_api import YouTubeTranscriptApi
                try:
                    t = YouTubeTranscriptApi.get_transcript(v["id"], languages=["en"])
                    transcript = " ".join([e["text"] for e in t])
                except Exception:
                    try:
                        t = YouTubeTranscriptApi.get_transcript(v["id"])
                        transcript = " ".join([e["text"] for e in t])
                    except Exception:
                        pass
            except ImportError:
                pass

            shorts.append({
                "platform": "YouTube",
                "post_id": v["id"],
                "title": snippet["title"],
                "caption": snippet.get("description", ""),
                "views": safe_int(stats.get("viewCount")),
                "likes": safe_int(stats.get("likeCount")),
                "comments": safe_int(stats.get("commentCount")),
                "shares": 0,
                "saves": 0,
                "duration_sec": int(duration_sec),
                "author": snippet.get("channelTitle", ""),
                "author_url": f"https://www.youtube.com/channel/{snippet.get('channelId', '')}",
                "author_avatar": "",
                "post_url": f"https://www.youtube.com/watch?v={v['id']}",
                "cover_url": snippet.get("thumbnails", {}).get("high", {}).get("url", ""),
                "posted_at": snippet.get("publishedAt", ""),
                "transcript": transcript,
                "followers": 0,
            })

        return shorts
    except Exception as e:
        print(f"[ERR] YouTube: {e}")
        return []


def scrape_tiktok(query: str, max_results: int) -> list:
    """Scrape TikTok videos via Apify."""
    if not APIFY_API_TOKEN:
        print("[SKIP] TikTok: no Apify token")
        return []

    try:
        client = ApifyClient(APIFY_API_TOKEN)
        run_input = {
            "searchQueries": [query],
            "resultsPerPage": max_results,
            "searchSection": "",
            "searchSorting": "0",
            "searchDatePosted": "0",
            "profileScrapeSections": ["videos"],
            "profileSorting": "latest",
            "excludePinnedPosts": False,
            "maxProfilesPerQuery": 10,
            "scrapeRelatedVideos": False,
            "shouldDownloadVideos": False,
            "shouldDownloadCovers": False,
            "shouldDownloadSlideshowImages": False,
            "shouldDownloadAvatars": False,
            "shouldDownloadMusicCovers": False,
            "downloadSubtitlesOptions": "NEVER_DOWNLOAD_SUBTITLES",
            "commentsPerPost": 0,
            "maxRepliesPerComment": 0,
            "proxyCountryCode": "None",
        }

        run = client.actor(APIFY_ACTOR_TIKTOK).call(run_input=run_input)
        items = list(client.dataset(run["defaultDatasetId"]).iterate_items())

        videos = []
        seen = set()
        for item in items:
            # Handle both flat and nested authorMeta
            author_meta = item.get("authorMeta", {}) if isinstance(item.get("authorMeta"), dict) else {}
            author = author_meta.get("name") or author_meta.get("nickName") or item.get("authorMeta.name", "")
            author_avatar = author_meta.get("avatar") or item.get("authorMeta.avatar", "")
            followers = safe_int(author_meta.get("fans") or author_meta.get("followers", 0))

            stats_v2 = item.get("statsV2", {}) if isinstance(item.get("statsV2"), dict) else {}
            views = safe_int(item.get("playCount") or stats_v2.get("playCount"))
            likes = safe_int(item.get("diggCount") or stats_v2.get("diggCount"))
            comments = safe_int(item.get("commentCount") or stats_v2.get("commentCount"))
            shares = safe_int(item.get("shareCount") or stats_v2.get("shareCount"))
            saves = safe_int(item.get("collectCount", 0))

            video_meta = item.get("videoMeta", {}) if isinstance(item.get("videoMeta"), dict) else {}
            duration = video_meta.get("duration") or item.get("videoMeta.duration")

            music_meta = item.get("musicMeta", {}) if isinstance(item.get("musicMeta"), dict) else {}
            caption = (item.get("text") or "").strip()
            title = (caption[:100] + "...") if len(caption) > 100 else caption

            post_url = item.get("webVideoUrl") or item.get("videoUrl") or ""
            post_id = str(item.get("id") or "")

            posted_at = item.get("createTimeISO") or ""
            if not posted_at:
                ts = item.get("createTime")
                if ts:
                    try:
                        posted_at = datetime.utcfromtimestamp(int(ts)).strftime("%Y-%m-%dT%H:%M:%SZ")
                    except Exception:
                        posted_at = str(ts)

            key = post_id or post_url
            if key in seen:
                continue
            seen.add(key)

            videos.append({
                "platform": "TikTok",
                "post_id": post_id,
                "title": title,
                "caption": caption,
                "views": views,
                "likes": likes,
                "comments": comments,
                "shares": shares,
                "saves": saves,
                "duration_sec": duration,
                "author": author,
                "author_url": f"https://www.tiktok.com/@{author}" if author else "",
                "author_avatar": author_avatar,
                "post_url": post_url,
                "cover_url": author_avatar,
                "posted_at": posted_at,
                "music_name": music_meta.get("musicName", ""),
                "music_author": music_meta.get("musicAuthor", ""),
                "transcript": "",
                "followers": followers,
            })

        return videos
    except Exception as e:
        print(f"[ERR] TikTok: {e}")
        return []


def scrape_facebook(query: str, max_results: int) -> list:
    """Scrape Facebook posts via Apify."""
    if not APIFY_API_TOKEN:
        print("[SKIP] Facebook: no Apify token")
        return []

    try:
        client = ApifyClient(APIFY_API_TOKEN)
        run_input = {
            "query": query,
            "resultsCount": max_results,
            "searchType": "top",
        }

        run = client.actor(APIFY_ACTOR_FACEBOOK).call(run_input=run_input)
        items = list(client.dataset(run["defaultDatasetId"]).iterate_items())

        posts = []
        seen = set()
        for item in items:
            author_obj = item.get("author") or {}
            reactions = item.get("reactions") or {}

            caption = (item.get("postText") or "").strip()
            title = (caption[:100] + "...") if len(caption) > 100 else caption
            post_id = str(item.get("postId") or "")

            ts = item.get("timestamp")
            posted_at = ""
            if ts:
                try:
                    posted_at = datetime.utcfromtimestamp(int(ts) / 1000).strftime("%Y-%m-%dT%H:%M:%SZ")
                except Exception:
                    posted_at = str(ts)

            attachments = item.get("attachments") or []

            key = post_id or (item.get("url") or "")
            if key in seen:
                continue
            seen.add(key)

            posts.append({
                "platform": "Facebook",
                "post_id": post_id,
                "title": title,
                "caption": caption,
                "views": 0,
                "likes": safe_int(reactions.get("like")),
                "comments": safe_int(item.get("commentsCount")),
                "shares": safe_int(item.get("sharesCount")),
                "saves": 0,
                "total_reactions": safe_int(item.get("reactionsCount")),
                "duration_sec": None,
                "author": author_obj.get("name", ""),
                "author_url": author_obj.get("profileUrl", ""),
                "author_avatar": author_obj.get("profilePicture", ""),
                "post_url": item.get("url") or "",
                "cover_url": "",
                "posted_at": posted_at,
                "transcript": "",
                "followers": 0,
                "media_type": attachments[0].get("type", "") if attachments else "",
            })

        return posts
    except Exception as e:
        print(f"[ERR] Facebook: {e}")
        return []


def scrape_x(query: str, max_results: int) -> list:
    """Scrape X/Twitter posts via Apify."""
    if not APIFY_API_TOKEN:
        print("[SKIP] X: no Apify token")
        return []

    try:
        client = ApifyClient(APIFY_API_TOKEN)
        run_input = {
            "query": query,
            "resultsCount": max_results,
            "searchType": "top",
        }

        run = client.actor(APIFY_ACTOR_X).call(run_input=run_input)
        items = list(client.dataset(run["defaultDatasetId"]).iterate_items())

        posts = []
        seen = set()
        for item in items:
            author_obj = item.get("author") or {}
            caption = (item.get("postText") or "").strip()
            title = (caption[:100] + "...") if len(caption) > 100 else caption
            post_id = str(item.get("postId") or "")

            screen_name = author_obj.get("screenName", "")
            followers = safe_int(author_obj.get("followersCount"))

            views = safe_int(
                item.get("viewCount")
                or item.get("views")
                or (item.get("public_metrics") or {}).get("impression_count")
                or 0
            )

            ts = item.get("timestamp")
            posted_at = ""
            if ts:
                try:
                    posted_at = datetime.utcfromtimestamp(int(ts) / 1000).strftime("%Y-%m-%dT%H:%M:%SZ")
                except Exception:
                    posted_at = str(ts)

            media_list = item.get("media") or []
            cover_url = media_list[0].get("mediaUrlHttps", "") if media_list else ""
            media_type = media_list[0].get("type", "") if media_list else ""

            key = post_id or (item.get("postUrl") or "")
            if key in seen:
                continue
            seen.add(key)

            posts.append({
                "platform": "X",
                "post_id": post_id,
                "title": title,
                "caption": caption,
                "views": views,
                "likes": safe_int(item.get("favouriteCount")),
                "comments": safe_int(item.get("replyCount")),
                "shares": safe_int(item.get("quoteCount")),
                "saves": 0,
                "duration_sec": None,
                "author": author_obj.get("name", ""),
                "screen_name": screen_name,
                "author_url": f"https://x.com/{screen_name}" if screen_name else "",
                "author_avatar": "",
                "post_url": item.get("postUrl") or "",
                "cover_url": cover_url,
                "posted_at": posted_at,
                "transcript": "",
                "followers": followers,
                "following": safe_int(author_obj.get("friendsCount")),
                "bio": author_obj.get("description", ""),
                "media_type": media_type,
            })

        return posts
    except Exception as e:
        print(f"[ERR] X: {e}")
        return []


# ── API Endpoints ─────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return {"status": "ok", "service": "Viral Reels Scraper API", "version": "1.0.0"}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/scrape")
async def scrape(
    query: str = Query(..., description="Search query"),
    max_results: int = Query(10, ge=1, le=50, description="Max results per platform"),
    platforms: str = Query("youtube,tiktok,x", description="Comma-separated platforms: youtube,tiktok,facebook,x"),
):
    """
    Scrape multiple platforms for viral reels/videos.
    Returns results with viral/outperformed detection.
    """
    enabled = set(p.strip().lower() for p in platforms.split(","))
    all_items = []
    errors = {}

    loop = asyncio.get_event_loop()

    # Run scrapers concurrently
    tasks = {}
    if "youtube" in enabled:
        tasks["YouTube"] = loop.run_in_executor(None, scrape_youtube, query, max_results)
    if "tiktok" in enabled:
        tasks["TikTok"] = loop.run_in_executor(None, scrape_tiktok, query, max_results)
    if "facebook" in enabled:
        tasks["Facebook"] = loop.run_in_executor(None, scrape_facebook, query, max_results)
    if "x" in enabled:
        tasks["X"] = loop.run_in_executor(None, scrape_x, query, max_results)

    for platform, task in tasks.items():
        try:
            results = await task
            all_items.extend(results)
            print(f"[OK] {platform}: {len(results)} items")
        except Exception as e:
            errors[platform] = str(e)
            print(f"[ERR] {platform}: {e}")

    if not all_items and errors:
        raise HTTPException(
            status_code=502,
            detail=f"All scrapers failed: {errors}",
        )

    # Normalize and detect viral status
    for item in all_items:
        _normalize_item(item)

    # Sort by engagement score descending
    all_items.sort(key=lambda x: x.get("engagement_score", 0), reverse=True)

    # Platform counts
    counts = {}
    for v in all_items:
        p = v.get("platform", "Unknown")
        counts[p] = counts.get(p, 0) + 1

    outperformed_count = sum(1 for v in all_items if v.get("is_outperformed"))
    transcript_count = sum(1 for v in all_items if (v.get("transcript") or "").strip())

    return {
        "query": query,
        "total": len(all_items),
        "platforms": counts,
        "outperformed_count": outperformed_count,
        "transcript_count": transcript_count,
        "errors": errors if errors else None,
        "results": all_items,
    }
