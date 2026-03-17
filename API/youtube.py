"""
YouTube Shorts Scraper
- Gets video frame at 5th second
- Extracts transcripts using multiple methods
- Returns structured data list — does NOT save files (main.py handles that)

Requirements:
    pip install requests isodate yt-dlp Pillow beautifulsoup4 lxml
"""
from agents import function_tool

import requests
import isodate
import subprocess
import json
import os
import re
import time
from dotenv import load_dotenv
load_dotenv()


@function_tool(name_override='youtube_scrap')
async def youtube_scrap(QUERY, MAX_RESULTS=10):
    API_KEY   = os.getenv("YOUTUBE_API_KEY", "")
    TOP_N     = MAX_RESULTS
    FRAMES_DIR = "shorts_frames"
    TEMP_DIR   = "temp_videos"

    os.makedirs(FRAMES_DIR, exist_ok=True)
    os.makedirs(TEMP_DIR, exist_ok=True)

    # ── Frame extraction ───────────────────────────────────────────────────────

    def extract_5th_second_frame(video_id):
        url        = f"https://www.youtube.com/watch?v={video_id}"
        video_path = os.path.join(TEMP_DIR, f"{video_id}.mp4")
        frame_path = os.path.join(FRAMES_DIR, f"{video_id}_5s.jpg")

        if os.path.exists(frame_path):
            return frame_path

        try:
            subprocess.run([
                'yt-dlp', '-f', 'worst', '-o', video_path,
                '--quiet', '--no-warnings', url
            ], check=True, timeout=60)

            subprocess.run([
                'ffmpeg', '-ss', '00:00:05', '-i', video_path,
                '-frames:v', '1', '-q:v', '2', '-y', frame_path, '-loglevel', 'quiet'
            ], check=True, timeout=30)

            if os.path.exists(video_path):
                os.remove(video_path)

            return frame_path if os.path.exists(frame_path) else None

        except Exception as e:
            print(f"      ✗ Frame error: {str(e)[:50]}")
            return None

    # ── Transcript methods ─────────────────────────────────────────────────────

    def get_transcript_youtube_api(video_id):
        try:
            from youtube_transcript_api import YouTubeTranscriptApi
            for attempt in [
                lambda: YouTubeTranscriptApi.get_transcript(video_id, languages=['en']),
                lambda: YouTubeTranscriptApi.get_transcript(video_id, languages=['a.en']),
                lambda: YouTubeTranscriptApi.get_transcript(video_id),
            ]:
                try:
                    transcript = attempt()
                    return ' '.join([e['text'] for e in transcript]), "YouTube API"
                except:
                    continue
        except:
            pass
        return None, None

    def get_transcript_ytdlp(video_id):
        url = f"https://www.youtube.com/watch?v={video_id}"
        try:
            subprocess.run([
                'yt-dlp', '--skip-download', '--write-auto-sub', '--write-sub',
                '--sub-lang', 'en', '--sub-format', 'srt', '--convert-subs', 'srt',
                '-o', f'temp_{video_id}', '--quiet', url
            ], capture_output=True, text=True, timeout=30)

            srt_files = [f for f in os.listdir('.') if f.startswith(f'temp_{video_id}') and f.endswith('.srt')]

            if srt_files:
                with open(srt_files[0], 'r', encoding='utf-8') as f:
                    content = f.read()
                lines = content.split('\n')
                text_lines = []
                for line in lines:
                    line = line.strip()
                    if line and not line.isdigit() and '-->' not in line:
                        line = re.sub(r'<[^>]+>', '', line)
                        text_lines.append(line)
                transcript = re.sub(r'\s+', ' ', ' '.join(text_lines)).strip()
                for f in srt_files:
                    os.remove(f)
                if len(transcript) > 20:
                    return transcript, "yt-dlp subtitles"
        except Exception:
            pass
        return None, None

    def get_transcript_web_scrape(video_id):
        url = f"https://www.youtube.com/watch?v={video_id}"
        try:
            result = subprocess.run([
                'yt-dlp', '--skip-download', '--dump-json', url
            ], capture_output=True, text=True, timeout=30)

            if result.returncode == 0:
                data = json.loads(result.stdout)
                auto_captions = data.get('automatic_captions', {})
                subtitles     = data.get('subtitles', {})
                caption_data  = None
                for lang in ['en', 'en-US', 'en-GB']:
                    if lang in auto_captions:
                        caption_data = auto_captions[lang]
                        break
                    if lang in subtitles:
                        caption_data = subtitles[lang]
                        break
                if caption_data:
                    for fmt in caption_data:
                        if 'json3' in fmt.get('ext', ''):
                            response     = requests.get(fmt['url'], timeout=10)
                            caption_json = response.json()
                            text_parts   = []
                            for event in caption_json.get('events', []):
                                if 'segs' in event:
                                    for seg in event['segs']:
                                        if 'utf8' in seg:
                                            text_parts.append(seg['utf8'])
                            transcript = re.sub(r'\s+', ' ', ' '.join(text_parts)).strip()
                            if len(transcript) > 20:
                                return transcript, "Web scrape"
        except Exception:
            pass
        return None, None

    def get_transcript_all_methods(video_id):
        for name, fn in [
            ("API",    get_transcript_youtube_api),
            ("yt-dlp", get_transcript_ytdlp),
            ("Scrape", get_transcript_web_scrape),
        ]:
            transcript, source = fn(video_id)
            if transcript and len(transcript) > 20:
                return transcript, source
        return "", "No transcript found"

    # ── Dependency check ───────────────────────────────────────────────────────

    def check_dependencies():
        deps = {}
        try:
            result = subprocess.run(['yt-dlp', '--version'], capture_output=True, text=True)
            deps['yt-dlp'] = result.stdout.strip()
        except:
            deps['yt-dlp'] = None
        try:
            result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True)
            deps['ffmpeg'] = result.stdout.split('\n')[0]
        except:
            deps['ffmpeg'] = None
        return deps

    # ── MAIN ───────────────────────────────────────────────────────────────────

    print("=" * 80)
    print("YOUTUBE SHORTS SCRAPER")
    print("=" * 80)

    deps = check_dependencies()
    print(f"   yt-dlp: {'✓' if deps['yt-dlp'] else '✗ NOT FOUND'}")
    print(f"   ffmpeg: {'✓' if deps['ffmpeg'] else '✗ NOT FOUND (frame extraction disabled)'}")

    # Search
    print(f"\n🔍 Searching for shorts about '{QUERY}'...")
    search_response = requests.get(
        "https://www.googleapis.com/youtube/v3/search",
        params={
            "part": "snippet", "q": QUERY, "type": "video",
            "videoDuration": "short", "maxResults": MAX_RESULTS, "key": API_KEY
        }
    )
    search_data = search_response.json()

    if "error" in search_data:
        print(f"❌ API Error: {search_data['error'].get('message', 'Unknown')}")
        return []

    video_ids = [item["id"]["videoId"] for item in search_data.get("items", [])]
    print(f"✓ Found {len(video_ids)} potential shorts")

    # Get video details
    videos_response = requests.get(
        "https://www.googleapis.com/youtube/v3/videos",
        params={
            "part": "contentDetails,statistics,snippet",
            "id": ",".join(video_ids), "key": API_KEY
        }
    )
    videos_data = videos_response.json()

    # Filter shorts ≤ 60s
    shorts = []
    for v in videos_data.get("items", []):
        duration_sec = isodate.parse_duration(v["contentDetails"]["duration"]).total_seconds()
        if duration_sec <= 60:
            snippet = v["snippet"]
            shorts.append({
                "platform":      "YouTube",
                "post_id":       v["id"],
                "title":         snippet["title"],
                "caption":       snippet.get("description", ""),
                "views":         int(v["statistics"].get("viewCount", 0)),
                "likes":         int(v["statistics"].get("likeCount", 0)),
                "comments":      int(v["statistics"].get("commentCount", 0)),
                "shares":        0,
                "saves":         0,
                "duration_sec":  int(duration_sec),
                "author":        snippet.get("channelTitle", ""),
                "author_url":    f"https://www.youtube.com/channel/{snippet.get('channelId', '')}",
                "author_avatar": "",
                "post_url":      f"https://www.youtube.com/watch?v={v['id']}",
                "cover_url":     snippet.get("thumbnails", {}).get("high", {}).get("url", ""),
                "posted_at":     snippet.get("publishedAt", ""),
                "music_name":    "",
                "music_author":  "",
                "frame_path":    "",
                "transcript":    "",
            })

    print(f"✓ Found {len(shorts)} shorts")

    # Sort and take top N
    shorts.sort(key=lambda x: (x["views"], x["likes"]), reverse=True)
    top_shorts = shorts[:TOP_N]

    # Process each short
    print(f"\n📸 Processing top {len(top_shorts)} shorts...")
    for i, s in enumerate(top_shorts, 1):
        print(f"\n[{i}/{len(top_shorts)}] {s['title'][:60]}")
        print(f"    Views: {s['views']:,} | Likes: {s['likes']:,} | Duration: {s['duration_sec']}s")

        # Frame
        if deps['ffmpeg']:
            frame_path = extract_5th_second_frame(s['post_id'])
            if frame_path:
                s['frame_path'] = frame_path
                print(f"    📸 Frame saved: {frame_path}")
        
        # Transcript
        transcript, method = get_transcript_all_methods(s['post_id'])
        s['transcript'] = transcript
        if transcript:
            print(f"    📝 Transcript ({method}): {len(transcript)} chars")
        else:
            print(f"    📝 No transcript found")

        time.sleep(0.5)

    print(f"\n[OK] Returning {len(top_shorts)} YouTube shorts")
    return top_shorts
