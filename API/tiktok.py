"""
TikTok Popular Videos Scraper using Apify
Uses correct flat field mapping based on actual API response format.
Returns structured data list — does NOT save files (main.py handles that).
"""

import re
import json
from datetime import datetime
import os
from dotenv import load_dotenv
from apify_client import ApifyClient
from agents import function_tool
load_dotenv()

# ─── CONFIG ───────────────────────────────────────────────────────────────────
APIFY_API_TOKEN = os.getenv("APIFY_API_TOKEN", "")
ACTOR_ID        = os.getenv("APIFY_ACTOR_TIKTOK", "GdWCkxBtKWOsKjdch")
# ──────────────────────────────────────────────────────────────────────────────


@function_tool()
def TikTok_search(
    search_keywords,
    results_per_keyword: int = 10,
):
    """
    Scrape TikTok videos by keyword, rank by play count, return top results.

    Parameters
    ----------
    search_keywords : str | list[str]
    results_per_keyword : int

    Returns
    -------
    list[dict]  – ranked video dicts with platform="TikTok"
    """

    if isinstance(search_keywords, str):
        keywords = [search_keywords]
    elif isinstance(search_keywords, (list, tuple)):
        keywords = list(search_keywords)
    else:
        raise TypeError("search_keywords must be str or list[str]")

    client = ApifyClient(APIFY_API_TOKEN)

    try:
        me = client.user("me").get()
        print(f"[OK] Authenticated as: {me.get('username', 'unknown')}")
    except Exception as e:
        raise RuntimeError(f"Apify auth failed: {e}")

    def run_search(keyword: str, limit: int) -> list:
        print(f"\n[->] TikTok keyword: '{keyword}'  limit={limit}")
        run_input = {
            "searchQueries":            [keyword],
            "resultsPerPage":           limit,
            "searchSection":            "",
            "searchSorting":            "0",
            "searchDatePosted":         "0",
            "profileScrapeSections":    ["videos"],
            "profileSorting":           "latest",
            "excludePinnedPosts":       False,
            "maxFollowersPerProfile":   0,
            "maxFollowingPerProfile":   0,
            "maxProfilesPerQuery":      10,
            "scrapeRelatedVideos":      False,
            "shouldDownloadVideos":     False,
            "shouldDownloadCovers":     False,
            "shouldDownloadSlideshowImages": False,
            "shouldDownloadAvatars":    False,
            "shouldDownloadMusicCovers": False,
            "downloadSubtitlesOptions": "NEVER_DOWNLOAD_SUBTITLES",
            "commentsPerPost":          0,
            "maxRepliesPerComment":     0,
            "proxyCountryCode":         "None",
        }
        try:
            run   = client.actor(ACTOR_ID).call(run_input=run_input)
            items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
            print(f"     Got {len(items)} items")
            return items
        except Exception as e:
            print(f"[!] Actor failed for '{keyword}': {e}")
            return []

    def safe_int(val, default=0):
        try:
            return int(val or default)
        except Exception:
            return default

    def parse_item(item: dict) -> dict:
        """
        Parse flat-field format from actual API response:
          authorMeta.name, authorMeta.avatar
          diggCount, shareCount, playCount, commentCount, collectCount
          videoMeta.duration
          musicMeta.musicName, musicMeta.musicAuthor
          createTimeISO, webVideoUrl, text
        """
        # Author
        author      = item.get("authorMeta.name") or item.get("authorMeta", {}).get("name", "") if isinstance(item.get("authorMeta"), dict) else item.get("authorMeta.name", "")
        author_avatar = item.get("authorMeta.avatar") or ""

        # Handle both flat and nested authorMeta
        if isinstance(item.get("authorMeta"), dict):
            author_meta = item["authorMeta"]
            author      = author_meta.get("name") or author_meta.get("nickName") or author
            author_avatar = author_meta.get("avatar") or author_meta.get("covers", [None])[0] or author_avatar

        # Stats — flat fields from actual response
        views    = safe_int(item.get("playCount")    or item.get("statsV2", {}).get("playCount") if isinstance(item.get("statsV2"), dict) else item.get("playCount"))
        likes    = safe_int(item.get("diggCount")    or item.get("statsV2", {}).get("diggCount") if isinstance(item.get("statsV2"), dict) else item.get("diggCount"))
        comments = safe_int(item.get("commentCount") or item.get("statsV2", {}).get("commentCount") if isinstance(item.get("statsV2"), dict) else item.get("commentCount"))
        shares   = safe_int(item.get("shareCount")   or item.get("statsV2", {}).get("shareCount") if isinstance(item.get("statsV2"), dict) else item.get("shareCount"))
        saves    = safe_int(item.get("collectCount", 0))

        # Duration
        duration = item.get("videoMeta.duration") or (item.get("videoMeta", {}).get("duration") if isinstance(item.get("videoMeta"), dict) else None)

        # Music
        music_name   = item.get("musicMeta.musicName")   or (item.get("musicMeta", {}).get("musicName")   if isinstance(item.get("musicMeta"), dict) else "")
        music_author = item.get("musicMeta.musicAuthor") or (item.get("musicMeta", {}).get("musicAuthor") if isinstance(item.get("musicMeta"), dict) else "")

        # Caption / title
        caption = (item.get("text") or "").strip()
        title   = (caption[:100] + "...") if len(caption) > 100 else caption

        # URLs
        post_url  = item.get("webVideoUrl") or item.get("videoUrl") or ""
        cover_url = item.get("authorMeta.avatar") or author_avatar

        # Date
        posted_at = item.get("createTimeISO") or ""
        if not posted_at:
            ts = item.get("createTime")
            if ts:
                try:
                    posted_at = datetime.utcfromtimestamp(int(ts)).strftime("%Y-%m-%dT%H:%M:%SZ")
                except Exception:
                    posted_at = str(ts)

        # Post ID
        post_id = str(item.get("id") or "")

        return {
            "platform":      "TikTok",
            "post_id":       post_id,
            "title":         title,
            "caption":       caption,
            "views":         views,
            "likes":         likes,
            "comments":      comments,
            "shares":        shares,
            "saves":         saves,
            "duration_sec":  duration,
            "author":        author,
            "author_url":    f"https://www.tiktok.com/@{author}" if author else "",
            "author_avatar": author_avatar,
            "post_url":      post_url,
            "cover_url":     cover_url,
            "posted_at":     posted_at,
            "music_name":    music_name,
            "music_author":  music_author,
            "transcript":    None,
            "frame_path":    "",
        }

    def try_get_transcript(post_url: str) -> str | None:
        import requests as req
        headers = {"User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )}
        if post_url:
            try:
                page = req.get(post_url, timeout=15, headers=headers)
                text = page.text
                m = re.search(r'"subtitleInfos":\[.*?"UrlExpire":"([^"]+)"', text)
                if m:
                    r = req.get(m.group(1), timeout=10, headers=headers)
                    if r.ok:
                        clean = re.sub(r"<[^>]+>", " ", r.text)
                        clean = " ".join(clean.split())
                        if clean.strip():
                            return clean[:3000]
            except Exception:
                pass
        return None

    # ─── MAIN ─────────────────────────────────────────────────────────────────
    print("=" * 65)
    print(f"  TikTok Scraper  —  Keywords: {', '.join(keywords)}")
    print("=" * 65)

    all_raw: list = []
    for kw in keywords:
        all_raw.extend(run_search(kw, results_per_keyword))

    print(f"\n[OK] Total raw items collected: {len(all_raw)}")

    if not all_raw:
        print("[!] No data returned.")
        return []

    videos = [parse_item(item) for item in all_raw]

    # Deduplicate
    seen, unique = set(), []
    for v in videos:
        key = v["post_id"] or v["post_url"]
        if key not in seen:
            seen.add(key)
            unique.append(v)
    videos = unique

    # Sort by views
    videos.sort(key=lambda v: (v["views"], v["likes"], v["comments"]), reverse=True)
    top = videos[:results_per_keyword]

    # Transcripts
    print(f"\n[->] Extracting transcripts for top {len(top)} videos ...")
    for i, vid in enumerate(top):
        label = (vid["title"] or vid["post_id"])[:55]
        print(f"     [{i+1}] {label} ...")
        vid["transcript"] = try_get_transcript(vid["post_url"])

    print(f"\n[OK] Returning {len(top)} TikTok videos")
    return top
