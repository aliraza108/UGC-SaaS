"""
Facebook Popular Reels Scraper using Apify
══════════════════════════════════════════
Actor : alien_force/facebook-search-scraper  (blf62maenLRO8Rsfv)

Mirrors the TikTok scraper pattern exactly:
  • Uses apify-client (no raw requests/polling boilerplate)
  • Same keyword normalisation, dedup, ranking, transcript, JSON save logic
  • Drop-in replacement — just swap the actor ID and field names

Install:
    uv add apify-client requests
    OR
    pip install apify-client requests

NOTE: This actor costs $30/month subscription on Apify.
      If you get 403, visit:
      https://apify.com/alien_force/facebook-search-scraper
      and subscribe / click "Try for free" while logged in.
"""

import json
import re
from datetime import datetime

from apify_client import ApifyClient

# ─── CONFIG ───────────────────────────────────────────────────────────────────
APIFY_API_TOKEN = "apify_api_0g8e4RFrVAVWGDugdUNl7H3rWgf9Cj2BXf19"
ACTOR_ID        = "blf62maenLRO8Rsfv"   # alien_force/facebook-search-scraper

SEARCH_KEYWORDS = [
    "AI generated video",
    "AI video creator",
    "AI content creator",
    "UGC videos",
    "UGC creator",
]

RESULTS_PER_KEYWORD = 10
TOP_N               = 10
# ──────────────────────────────────────────────────────────────────────────────


# ─── Parse item from actor output ─────────────────────────────────────────────
def parse_reel(item: dict) -> dict:
    """
    Confirmed field names from alien_force/facebook-search-scraper output:
      post_id, text, post_url, create_time,
      author_username, author_user_id, author_profile_url,
      like_count, view_count, share_count, comment_count,
      video_list, video_cover_image, durationInSec
    """
    views    = int(item.get("view_count")    or 0)
    likes    = int(item.get("like_count")    or 0)
    comments = int(item.get("comment_count") or 0)
    shares   = int(item.get("share_count")   or 0)

    caption  = (item.get("text") or "").strip()
    title    = (caption[:120] + "...") if len(caption) > 120 else caption

    post_url   = item.get("post_url") or ""
    video_list = item.get("video_list") or []
    video_url  = video_list[0] if video_list else ""
    cover_list = item.get("video_cover_image") or []
    cover_url  = cover_list[0] if cover_list else ""

    author     = item.get("author_username") or item.get("author") or ""
    author_url = item.get("author_profile_url") or ""
    author_id  = item.get("author_user_id") or ""
    post_id    = str(item.get("post_id") or "")

    # durationInSec can be a list or a scalar
    dur_raw  = item.get("durationInSec")
    duration = dur_raw[0] if isinstance(dur_raw, list) and dur_raw else (
               float(dur_raw) if isinstance(dur_raw, (int, float)) else None)

    # create_time is in milliseconds
    ts = item.get("create_time")
    posted_at = ""
    if ts:
        try:
            posted_at = datetime.utcfromtimestamp(int(ts) / 1000).strftime("%Y-%m-%d %H:%M UTC")
        except Exception:
            posted_at = str(ts)

    return {
        "post_id":      post_id,
        "title":        title,
        "caption":      caption,
        "views":        views,
        "likes":        likes,
        "comments":     comments,
        "shares":       shares,
        "duration_sec": round(duration, 1) if duration is not None else None,
        "author":       author,
        "author_id":    author_id,
        "author_url":   author_url,
        "post_url":     post_url,
        "video_url":    video_url,
        "cover_url":    cover_url,
        "posted_at":    posted_at,
        "transcript":   None,
    }


# ─── Transcript extraction (best-effort) ─────────────────────────────────────
def try_get_transcript(post_url: str) -> str | None:
    if not post_url:
        return None
    import requests
    headers = {"User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )}
    try:
        page = requests.get(post_url, timeout=15, headers=headers)
        text = page.text

        # Method 1 — timedtext_url embedded in HTML
        idx = text.find('"timedtext_url":"')
        if idx != -1:
            start  = idx + len('"timedtext_url":"')
            end    = text.find('"', start)
            tt_url = text[start:end].replace("\\u0025", "%").replace("\\/", "/")
            tr = requests.get(tt_url, timeout=10, headers=headers)
            if tr.ok:
                clean = " ".join(re.sub(r"<[^>]+>", " ", tr.text).split())
                if clean.strip():
                    return clean[:3000]

        # Method 2 — subtitles_src pattern
        m = re.search(r'"subtitles_src":"([^"]+)"', text)
        if m:
            sub_url = m.group(1).replace("\\/", "/")
            sr = requests.get(sub_url, timeout=10, headers=headers)
            if sr.ok:
                clean = " ".join(re.sub(r"<[^>]+>", " ", sr.text).split())
                if clean.strip():
                    return clean[:3000]
    except Exception:
        pass
    return None


# ─── MAIN ─────────────────────────────────────────────────────────────────────
def main():
    client = ApifyClient(APIFY_API_TOKEN)

    # ── Auth check ────────────────────────────────────────────────────────────
    try:
        me = client.user("me").get()
        print(f"[OK] Authenticated as: {me.get('username', 'unknown')}")
    except Exception as e:
        raise RuntimeError(
            f"Apify auth failed: {e}\n"
            "Check your token at https://console.apify.com/account/integrations"
        )

    print("=" * 65)
    print("  Facebook Popular Reels Scraper  —  AI / UGC Keywords")
    print("=" * 65)

    all_raw = []

    # ── Run actor for each keyword ─────────────────────────────────────────────
    for keyword in SEARCH_KEYWORDS:
        print(f"\n[->] Keyword: '{keyword}'  limit={RESULTS_PER_KEYWORD}")
        run_input = {
            "cookies":                [],
            "search_type":            "posts",
            "keyword":                keyword,       # single string (not a list)
            "filter_by_recent_posts": False,
            "fetch_reaction_map":     True,
            "since":                  "all_times",
            "only_reels":             True,
            "results_limit":          RESULTS_PER_KEYWORD,
            "min_wait_time_in_sec":   2,
            "max_wait_time_in_sec":   6,
            "proxyConfiguration":     {"useApifyProxy": True},
        }
        try:
            run   = client.actor(ACTOR_ID).call(run_input=run_input)
            items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
            print(f"     Got {len(items)} items")
            all_raw.extend(items)
        except Exception as e:
            print(f"[!] Failed for '{keyword}': {e}")
            if "403" in str(e):
                print("    → Subscribe at: https://apify.com/alien_force/facebook-search-scraper")

    print(f"\n[OK] Total raw items collected: {len(all_raw)}")

    if not all_raw:
        print("[!] No data collected. Exiting.")
        return []

    # ── Parse ─────────────────────────────────────────────────────────────────
    reels = [parse_reel(item) for item in all_raw]

    # ── Deduplicate by post_id / post_url ─────────────────────────────────────
    seen, unique = set(), []
    for r in reels:
        key = r["post_id"] or r["post_url"]
        if key not in seen:
            seen.add(key)
            unique.append(r)
    reels = unique
    print(f"[OK] Unique reels after dedup: {len(reels)}")

    # ── Sort: views DESC → likes DESC → comments DESC ─────────────────────────
    reels.sort(key=lambda r: (r["views"], r["likes"], r["comments"]), reverse=True)
    top = reels[:TOP_N]

    # ── Transcripts ───────────────────────────────────────────────────────────
    print(f"\n[->] Extracting transcripts for top {len(top)} reels ...")
    for i, reel in enumerate(top):
        label = (reel["title"] or reel["post_id"])[:55]
        print(f"     [{i+1}] {label} ...")
        reel["transcript"] = try_get_transcript(reel["post_url"])

    # ── Print results ──────────────────────────────────────────────────────────
    print("\n" + "=" * 65)
    print(f"  TOP {len(top)} MOST POPULAR REELS  (views DESC → likes DESC)")
    print("=" * 65)

    for rank, r in enumerate(top, 1):
        print(f"\n{'─' * 62}")
        print(f"  #{rank}  {r['title'] or '(no caption)'}")
        print(f"{'─' * 62}")
        print(f"  Author      : {r['author']}")
        print(f"  Author URL  : {r['author_url']}")
        print(f"  Posted      : {r['posted_at']}")
        print(f"  Duration    : {r['duration_sec']}s")
        print(f"  Views       : {r['views']:,}")
        print(f"  Likes       : {r['likes']:,}")
        print(f"  Comments    : {r['comments']:,}")
        print(f"  Shares      : {r['shares']:,}")
        print(f"  Post URL    : {r['post_url']}")
        vu = r['video_url']
        print(f"  Video URL   : {vu[:80]}..." if len(vu) > 80 else f"  Video URL   : {vu}")
        cu = r['cover_url']
        print(f"  Cover Image : {cu[:80]}..." if len(cu) > 80 else f"  Cover Image : {cu}")
        print(f"  Transcript  : {r['transcript'][:300]}..." if r['transcript'] else "  Transcript  : (not available)")
        if r["caption"]:
            print(f"\n  Full Caption:\n    {r['caption'][:600]}")

    # ── Save JSON ──────────────────────────────────────────────────────────────
    ts       = datetime.now().strftime("%Y%m%d_%H%M%S")
    top_file = f"facebook_reels_top{TOP_N}_{ts}.json"
    all_file = f"facebook_reels_all_{ts}.json"

    with open(top_file, "w", encoding="utf-8") as f:
        json.dump([{**r, "rank": i + 1} for i, r in enumerate(top)], f, ensure_ascii=False, indent=2)
    print(f"\n[OK] Top {TOP_N} saved → {top_file}")

    with open(all_file, "w", encoding="utf-8") as f:
        json.dump(reels, f, ensure_ascii=False, indent=2)
    print(f"[OK] All {len(reels)} reels saved → {all_file}")

    return top


if __name__ == "__main__":
    main()