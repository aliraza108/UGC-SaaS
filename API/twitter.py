"""
X (Twitter) Posts Scraper using Apify
Actor: scraper_one~x-posts-search (rBaTEHzveTxZPraGv)

Ranking  : likes  →  views  →  replies  →  quotes
Saves to : x_posts_results.json  +  x_posts_results.csv
"""

import csv
import json
from datetime import datetime
import os
from dotenv import load_dotenv
from apify_client import ApifyClient
load_dotenv()

# ─── CONFIG ───────────────────────────────────────────────────────────────────
APIFY_API_TOKEN = os.getenv("APIFY_API_TOKEN", "")
ACTOR_ID        = os.getenv("APIFY_ACTOR_X_POSTS", "rBaTEHzveTxZPraGv")

OUTPUT_JSON = "x_posts_results.json"
OUTPUT_CSV  = "x_posts_results.csv"
# ──────────────────────────────────────────────────────────────────────────────


def safe_int(val, default=0):
    try:
        return int(val or default)
    except Exception:
        return default


def parse_item(item: dict) -> dict:
    """
    Parse one raw API item.
    Known fields: postUrl, postId, postText, timestamp, conversationId,
                  media[], author{}, replyCount, quoteCount, favouriteCount,
                  viewCount / views  (may or may not be present)
    """
    author_obj  = item.get("author") or {}
    author_name = author_obj.get("name", "")
    screen_name = author_obj.get("screenName", "")
    followers   = safe_int(author_obj.get("followersCount"))
    following   = safe_int(author_obj.get("friendsCount"))
    bio         = author_obj.get("description", "")

    likes   = safe_int(item.get("favouriteCount"))
    replies = safe_int(item.get("replyCount"))
    quotes  = safe_int(item.get("quoteCount"))

    # Views — X sometimes returns viewCount / views / public_metrics
    views = safe_int(
        item.get("viewCount")
        or item.get("views")
        or (item.get("public_metrics") or {}).get("impression_count")
        or 0
    )

    # Engagement score (used only for tie-breaking display)
    engagement_score = (views // 100) + (likes * 10) + (replies * 5) + (quotes * 3)

    # Timestamp
    ts = item.get("timestamp")
    posted_at = ""
    if ts:
        try:
            posted_at = datetime.utcfromtimestamp(int(ts) / 1000).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
        except Exception:
            posted_at = str(ts)

    # Media
    media_list = item.get("media") or []
    media_type = media_list[0].get("type", "")           if media_list else ""
    cover_url  = media_list[0].get("mediaUrlHttps", "")  if media_list else ""
    media_ids  = [m.get("id", "") for m in media_list]

    # Caption / title
    caption = (item.get("postText") or "").strip()
    title   = (caption[:100] + "...") if len(caption) > 100 else caption

    return {
        "rank":             0,               # filled after sorting
        "platform":         "X",
        "post_id":          str(item.get("postId") or ""),
        "conversation_id":  str(item.get("conversationId") or ""),
        "title":            title,
        "caption":          caption,
        "post_url":         item.get("postUrl") or "",
        # ── Engagement ────────────────────────────────────────────────────────
        "views":            views,
        "likes":            likes,
        "replies":          replies,
        "quotes":           quotes,
        "engagement_score": engagement_score,
        # ── Author ────────────────────────────────────────────────────────────
        "author":           author_name,
        "screen_name":      screen_name,
        "author_url":       f"https://x.com/{screen_name}" if screen_name else "",
        "followers":        followers,
        "following":        following,
        "bio":              bio,
        # ── Media ─────────────────────────────────────────────────────────────
        "media_type":       media_type,
        "cover_url":        cover_url,
        "media_ids":        "|".join(media_ids),   # CSV-safe
        # ── Time ──────────────────────────────────────────────────────────────
        "posted_at":        posted_at,
    }


# ─── SAVE HELPERS ─────────────────────────────────────────────────────────────

def save_json(posts: list, path: str):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)
    print(f"[SAVED] JSON → {path}  ({len(posts)} posts)")


def save_csv(posts: list, path: str):
    if not posts:
        return
    # Columns ordered for readability: rank + engagement first
    cols = [
        "rank", "likes", "views", "replies", "quotes", "engagement_score",
        "author", "screen_name", "followers",
        "title", "posted_at", "media_type",
        "post_url", "cover_url", "author_url",
        "bio", "caption", "post_id", "conversation_id",
        "following", "media_ids", "platform",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(posts)
    print(f"[SAVED] CSV  → {path}  ({len(posts)} posts)")


def print_top(posts: list, n: int = 10):
    print(f"\n{'─'*65}")
    print(f"  TOP {min(n, len(posts))} POSTS  (ranked by likes → views → replies)")
    print(f"{'─'*65}")
    for p in posts[:n]:
        views_str = f"👁 {p['views']:,}  " if p["views"] else ""
        print(
            f"\n  #{p['rank']:>2}  ❤ {p['likes']:,}  {views_str}"
            f"💬 {p['replies']:,}  🔁 {p['quotes']:,}"
        )
        print(f"       @{p['screen_name']} · {p['followers']:,} followers")
        print(f"       {p['title']}")
        print(f"       {p['post_url']}")
    print(f"\n{'─'*65}\n")


# ─── MAIN ─────────────────────────────────────────────────────────────────────

def X_search(
    search_keywords,
    results_per_keyword: int = 30,
    search_type: str = "top",    # "top" | "latest"
    time_window=None,            # integer days, e.g. 7  — or None
    save_files: bool = True,
):
    """
    Scrape X posts, rank by likes + views, save JSON & CSV.

    Returns list[dict] sorted by rank ascending (rank 1 = best post).
    """
    if isinstance(search_keywords, str):
        keywords = [search_keywords]
    else:
        keywords = list(search_keywords)

    client = ApifyClient(APIFY_API_TOKEN)

    try:
        me = client.user("me").get()
        print(f"[OK] Authenticated as: {me.get('username', 'unknown')}")
    except Exception as e:
        raise RuntimeError(f"Apify auth failed: {e}")

    def run_search(keyword: str, limit: int) -> list:
        print(f"\n[->] Searching: '{keyword}'  limit={limit}  type={search_type}")
        run_input = {
            "query":        keyword,
            "resultsCount": limit,
            "searchType":   search_type,
        }
        if time_window is not None:
            run_input["timeWindow"] = int(time_window)
        try:
            run   = client.actor(ACTOR_ID).call(run_input=run_input)
            items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
            print(f"     ✓ {len(items)} items returned")
            return items
        except Exception as e:
            print(f"[!] Actor failed for '{keyword}': {e}")
            return []

    # ── Collect ───────────────────────────────────────────────────────────────
    print("=" * 65)
    print(f"  X Scraper  —  Keywords: {', '.join(keywords)}")
    print("=" * 65)

    all_raw = []
    for kw in keywords:
        all_raw.extend(run_search(kw, results_per_keyword))

    print(f"\n[OK] Total raw items collected: {len(all_raw)}")

    if not all_raw:
        print("[!] No data returned.")
        return []

    # ── Parse & deduplicate ───────────────────────────────────────────────────
    posts = [parse_item(item) for item in all_raw]

    seen, unique = set(), []
    for p in posts:
        key = p["post_id"] or p["post_url"]
        if key not in seen:
            seen.add(key)
            unique.append(p)
    posts = unique

    # ── RANK ─────────────────────────────────────────────────────────────────
    # Primary   : likes          (most reliable engagement signal)
    # Secondary : views          (impressions, if returned by API)
    # Tertiary  : replies
    # Quaternary: quotes
    posts.sort(
        key=lambda p: (p["likes"], p["views"], p["replies"], p["quotes"]),
        reverse=True,
    )

    posts = posts[:results_per_keyword]
    for i, p in enumerate(posts, 1):
        p["rank"] = i

    # ── Print & Save ──────────────────────────────────────────────────────────
    print_top(posts, n=10)

    if save_files:
        save_json(posts, OUTPUT_JSON)
        save_csv(posts,  OUTPUT_CSV)

    if posts:
        top = posts[0]
        views_label = f"  👁 {top['views']:,} views" if top["views"] else ""
        print(f"[DONE] {len(posts)} posts saved — "
              f"#1 post: ❤ {top['likes']:,} likes{views_label}")

    return posts


# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    X_search(
        search_keywords=["UGC ads", "content creator"],
        results_per_keyword=30,
        search_type="top",
        save_files=True,
    )
