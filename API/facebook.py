"""
Facebook Posts Scraper using Apify
Actor: scraper_one~facebook-posts-search (TMBawM4LZpKN15DZX)

Ranking  : reactionsCount  ->  commentsCount  ->  sharesCount
Saves to : fb_posts_results.json  +  fb_posts_results.csv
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
ACTOR_ID        = os.getenv("APIFY_ACTOR_FACEBOOK_POSTS", "TMBawM4LZpKN15DZX")

OUTPUT_JSON = "fb_posts_results.json"
OUTPUT_CSV  = "fb_posts_results.csv"
# ──────────────────────────────────────────────────────────────────────────────


def safe_int(val, default=0):
    try:
        return int(val or default)
    except Exception:
        return default


def parse_item(item: dict) -> dict:
    """
    Maps fields from Facebook API response:
    {
      url, postId, postText, timestamp,
      reactions{like, love, haha, wow, sad, angry},
      reactionsCount, commentsCount, sharesCount,
      author{id, name, profilePicture, profileUrl},
      attachments[{type, id}]
    }
    """
    author_obj  = item.get("author") or {}
    author_name = author_obj.get("name", "")
    author_url  = author_obj.get("profileUrl", "")
    author_pic  = author_obj.get("profilePicture", "")
    author_id   = author_obj.get("id", "")

    # Reactions breakdown
    reactions   = item.get("reactions") or {}
    likes       = safe_int(reactions.get("like"))
    loves       = safe_int(reactions.get("love"))
    hahas       = safe_int(reactions.get("haha"))
    wows        = safe_int(reactions.get("wow"))
    sads        = safe_int(reactions.get("sad"))
    angrys      = safe_int(reactions.get("angry"))
    total_react = safe_int(
        item.get("reactionsCount")
        or (sum(reactions.values()) if reactions else 0)
    )
    comments    = safe_int(item.get("commentsCount"))
    shares      = safe_int(item.get("sharesCount"))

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

    # Attachments
    attachments   = item.get("attachments") or []
    media_type    = attachments[0].get("type", "") if attachments else ""
    media_id      = attachments[0].get("id", "")   if attachments else ""
    all_media_ids = "|".join(a.get("id", "") for a in attachments)

    # Caption / title
    caption = (item.get("postText") or "").strip()
    title   = (caption[:100] + "...") if len(caption) > 100 else caption

    return {
        "rank":            0,
        "platform":        "Facebook",
        "post_id":         str(item.get("postId") or ""),
        "title":           title,
        "caption":         caption,
        "post_url":        item.get("url") or "",
        # Engagement
        "total_reactions": total_react,
        "likes":           likes,
        "loves":           loves,
        "hahas":           hahas,
        "wows":            wows,
        "sads":            sads,
        "angrys":          angrys,
        "comments":        comments,
        "shares":          shares,
        # Author
        "author":          author_name,
        "author_id":       author_id,
        "author_url":      author_url,
        "author_pic":      author_pic,
        # Media
        "media_type":      media_type,
        "media_id":        media_id,
        "all_media_ids":   all_media_ids,
        # Time
        "posted_at":       posted_at,
    }


# ─── SAVE HELPERS ─────────────────────────────────────────────────────────────

def save_json(posts: list, path: str):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)
    print(f"[SAVED] JSON -> {path}  ({len(posts)} posts)")


def save_csv(posts: list, path: str):
    if not posts:
        return
    cols = [
        "rank", "total_reactions", "likes", "loves", "hahas", "wows",
        "sads", "angrys", "comments", "shares",
        "author", "author_id", "author_url",
        "title", "posted_at", "media_type",
        "post_url", "author_pic",
        "caption", "post_id", "media_id", "all_media_ids", "platform",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(posts)
    print(f"[SAVED] CSV  -> {path}  ({len(posts)} posts)")


def print_top(posts: list, n: int = 10):
    print(f"\n{'─'*65}")
    print(f"  TOP {min(n, len(posts))} POSTS  (ranked by reactions -> comments -> shares)")
    print(f"{'─'*65}")
    for p in posts[:n]:
        print(
            f"\n  #{p['rank']:>2}  "
            f"REACT {p['total_reactions']:,}  "
            f"COMMENTS {p['comments']:,}  "
            f"SHARES {p['shares']:,}"
        )
        print(f"       {p['author']}")
        print(f"       {p['title']}")
        print(f"       {p['post_url']}")
    print(f"\n{'─'*65}\n")


# ─── MAIN ─────────────────────────────────────────────────────────────────────

def Facebook_search(
    search_keywords,
    results_per_keyword: int = 30,
    search_type: str = "top",   # "top" | "latest" | "videos" | "reels"
    location=None,              # e.g. "New York" or None
    start_date=None,            # e.g. "2025-01-01" or None
    end_date=None,              # e.g. "2025-12-31" or None
    save_files: bool = True,
):
    """
    Scrape Facebook posts by keyword, rank by reactions + comments, save files.

    Returns list[dict] sorted by rank ascending (rank 1 = most engaged post).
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
        # Only include optional fields if they have actual values
        if location:   run_input["location"]  = location
        if start_date: run_input["startDate"] = start_date
        if end_date:   run_input["endDate"]   = end_date
        try:
            run   = client.actor(ACTOR_ID).call(run_input=run_input)
            items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
            print(f"     OK {len(items)} items returned")
            return items
        except Exception as e:
            print(f"[!] Actor failed for '{keyword}': {e}")
            return []

    # ── Collect ───────────────────────────────────────────────────────────────
    print("=" * 65)
    print(f"  Facebook Scraper  --  Keywords: {', '.join(keywords)}")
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
    # Primary   : total_reactions
    # Secondary : comments
    # Tertiary  : shares
    posts.sort(
        key=lambda p: (p["total_reactions"], p["comments"], p["shares"]),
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
        print(f"[DONE] {len(posts)} posts saved -- "
              f"#1 post: {top['total_reactions']:,} reactions  "
              f"{top['comments']:,} comments")

    return posts


# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    Facebook_search(
        search_keywords=["UGC ads",],
        results_per_keyword=30,
        search_type="top",
        save_files=True,
    )
