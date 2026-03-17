export function formatNumber(n: number): string {
  if (n >= 1_000_000) return (n / 1_000_000).toFixed(1).replace(/\.0$/, "") + "M";
  if (n >= 1_000) return (n / 1_000).toFixed(1).replace(/\.0$/, "") + "K";
  return n.toLocaleString();
}

export function formatDuration(seconds: number | null): string {
  if (!seconds) return "--";
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export function timeAgo(dateStr: string): string {
  if (!dateStr) return "";
  try {
    const date = new Date(dateStr);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffDays < 1) return "today";
    if (diffDays === 1) return "1d ago";
    if (diffDays < 7) return `${diffDays}d ago`;
    if (diffDays < 30) return `${Math.floor(diffDays / 7)}w ago`;
    if (diffDays < 365) return `${Math.floor(diffDays / 30)}mo ago`;
    return `${Math.floor(diffDays / 365)}y ago`;
  } catch {
    return "";
  }
}

export function getPlatformColor(platform: string): string {
  switch (platform) {
    case "YouTube": return "text-youtube";
    case "TikTok": return "text-tiktok";
    case "Facebook": return "text-facebook";
    case "X": return "text-x";
    default: return "text-muted";
  }
}

export function getPlatformBg(platform: string): string {
  switch (platform) {
    case "YouTube": return "bg-youtube/15 text-youtube";
    case "TikTok": return "bg-tiktok/15 text-tiktok";
    case "Facebook": return "bg-facebook/15 text-facebook";
    case "X": return "bg-white/10 text-white";
    default: return "bg-muted/15 text-muted";
  }
}
