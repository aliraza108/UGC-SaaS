export interface ReelItem {
  platform: string;
  post_id: string;
  title: string;
  caption: string;
  views: number;
  likes: number;
  comments: number;
  shares: number;
  saves: number;
  duration_sec: number | null;
  author: string;
  author_url: string;
  author_avatar: string;
  post_url: string;
  cover_url: string;
  thumbnail_url: string;
  posted_at: string;
  transcript: string;
  transcript_source: string;
  followers: number;
  content_type: string;
  video_type: string;
  is_outperformed: boolean;
  viral_score: number;
  performance_label: string;
  views_to_followers_ratio: number | null;
  engagement_score: number;
  // X-specific
  screen_name?: string;
  bio?: string;
  // Facebook-specific
  total_reactions?: number;
  media_type?: string;
  music_name?: string;
  music_author?: string;
}

export interface ScrapeResponse {
  query: string;
  total: number;
  platforms: Record<string, number>;
  outperformed_count: number;
  transcript_count: number;
  errors: Record<string, string> | null;
  results: ReelItem[];
}
