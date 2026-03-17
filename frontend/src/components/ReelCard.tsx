"use client";

import { ReelItem } from "@/lib/types";
import { formatNumber, formatDuration, timeAgo, getPlatformBg } from "@/lib/utils";

interface ReelCardProps {
  item: ReelItem;
  rank: number;
  onSelect: (item: ReelItem) => void;
}

function PlatformIcon({ platform }: { platform: string }) {
  switch (platform) {
    case "YouTube":
      return (
        <svg className="w-3 h-3" viewBox="0 0 24 24" fill="currentColor">
          <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z" />
        </svg>
      );
    case "TikTok":
      return (
        <svg className="w-3 h-3" viewBox="0 0 24 24" fill="currentColor">
          <path d="M12.525.02c1.31-.02 2.61-.01 3.91-.02.08 1.53.63 3.09 1.75 4.17 1.12 1.11 2.7 1.62 4.24 1.79v4.03c-1.44-.05-2.89-.35-4.2-.97-.57-.26-1.1-.59-1.62-.93-.01 2.92.01 5.84-.02 8.75-.08 1.4-.54 2.79-1.35 3.94-1.31 1.92-3.58 3.17-5.91 3.21-1.43.08-2.86-.31-4.08-1.03-2.02-1.19-3.44-3.37-3.65-5.71-.02-.5-.03-1-.01-1.49.18-1.9 1.12-3.72 2.58-4.96 1.66-1.44 3.98-2.13 6.15-1.72.02 1.48-.04 2.96-.04 4.44-.99-.32-2.15-.23-3.02.37-.63.41-1.11 1.04-1.36 1.75-.21.51-.15 1.07-.14 1.61.24 1.64 1.82 3.02 3.5 2.87 1.12-.01 2.19-.66 2.77-1.61.19-.33.4-.67.41-1.06.1-1.79.06-3.57.07-5.36.01-4.03-.01-8.05.02-12.07z" />
        </svg>
      );
    case "Facebook":
      return (
        <svg className="w-3 h-3" viewBox="0 0 24 24" fill="currentColor">
          <path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z" />
        </svg>
      );
    case "X":
      return (
        <svg className="w-3 h-3" viewBox="0 0 24 24" fill="currentColor">
          <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
        </svg>
      );
    default:
      return null;
  }
}

export default function ReelCard({ item, rank, onSelect }: ReelCardProps) {
  const hasRatio = item.views_to_followers_ratio !== null && item.views_to_followers_ratio > 0;

  return (
    <div
      onClick={() => onSelect(item)}
      className={`group relative bg-card border rounded-2xl overflow-hidden cursor-pointer transition-all duration-300 hover:border-border-light hover:bg-card-hover hover:-translate-y-1 hover:shadow-2xl hover:shadow-black/20 ${
        item.is_outperformed ? "border-success/20 glow-success" : "border-border"
      }`}
    >
      {/* Rank badge */}
      <div className="absolute top-2.5 left-2.5 z-10 w-6 h-6 rounded-lg bg-black/60 backdrop-blur-md flex items-center justify-center text-[10px] font-bold text-white/80">
        {rank}
      </div>

      {/* Outperformed badge */}
      {item.is_outperformed && (
        <div className="absolute top-2.5 right-2.5 z-10 px-2 py-0.5 rounded-lg bg-success/20 backdrop-blur-md text-success text-[9px] font-bold uppercase tracking-wider flex items-center gap-1">
          <svg className="w-2.5 h-2.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M4.5 10.5L12 3m0 0l7.5 7.5M12 3v18" />
          </svg>
          Viral
        </div>
      )}

      {/* Thumbnail */}
      <div className="relative aspect-[9/11] bg-surface overflow-hidden">
        {(item.thumbnail_url || item.cover_url) ? (
          <img
            src={item.thumbnail_url || item.cover_url}
            alt={item.title}
            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-700 ease-out"
            onError={(e) => {
              (e.target as HTMLImageElement).style.display = "none";
            }}
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center text-muted/20">
            <svg className="w-12 h-12" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={0.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
            </svg>
          </div>
        )}

        {/* Bottom gradient */}
        <div className="absolute inset-x-0 bottom-0 h-24 bg-gradient-to-t from-card via-card/80 to-transparent" />

        {/* Duration + Platform overlay */}
        <div className="absolute bottom-2 left-2.5 right-2.5 flex items-end justify-between">
          <div className={`px-2 py-0.5 rounded-md text-[9px] font-semibold flex items-center gap-1 backdrop-blur-md ${getPlatformBg(item.platform)}`}>
            <PlatformIcon platform={item.platform} />
            {item.platform}
          </div>
          {item.duration_sec && (
            <span className="px-1.5 py-0.5 rounded-md bg-black/60 backdrop-blur-md text-white/90 text-[10px] font-mono">
              {formatDuration(item.duration_sec)}
            </span>
          )}
        </div>
      </div>

      {/* Content */}
      <div className="p-3.5 space-y-2.5">
        {/* Title */}
        <h3 className="text-[13px] font-semibold text-foreground line-clamp-2 leading-snug group-hover:text-accent-light transition-colors">
          {item.title || "(no title)"}
        </h3>

        {/* Author row */}
        <div className="flex items-center gap-2">
          {item.author_avatar ? (
            <img
              src={item.author_avatar}
              alt={item.author}
              className="w-5 h-5 rounded-full bg-border object-cover"
              onError={(e) => {
                (e.target as HTMLImageElement).style.display = "none";
              }}
            />
          ) : (
            <div className="w-5 h-5 rounded-full bg-surface-elevated flex items-center justify-center text-[8px] text-muted font-bold">
              {(item.author || "?")[0]?.toUpperCase()}
            </div>
          )}
          <span className="text-xs text-muted truncate flex-1">
            {item.author || item.screen_name || "Unknown"}
          </span>
          {item.followers > 0 && (
            <span className="text-[10px] text-muted/50 whitespace-nowrap font-medium">
              {formatNumber(item.followers)}
            </span>
          )}
        </div>

        {/* Stats row */}
        <div className="grid grid-cols-4 gap-0.5">
          {[
            { val: item.views, label: "Views" },
            { val: item.likes, label: "Likes" },
            { val: item.comments, label: "Cmts" },
            { val: item.shares, label: "Shares" },
          ].map(({ val, label }) => (
            <div key={label} className="text-center py-1.5 rounded-lg bg-surface/60">
              <p className="text-[11px] font-bold text-foreground">{formatNumber(val)}</p>
              <p className="text-[8px] text-muted uppercase tracking-wider">{label}</p>
            </div>
          ))}
        </div>

        {/* Bottom row */}
        <div className="flex items-center justify-between pt-0.5">
          <div className="flex items-center gap-1.5">
            {item.performance_label !== "normal" && (
              <span
                className={`text-[9px] font-bold px-2 py-0.5 rounded-full uppercase tracking-wider ${
                  item.performance_label === "outperformed"
                    ? "bg-success/10 text-success"
                    : item.performance_label === "above_average"
                    ? "bg-warning/10 text-warning"
                    : "bg-accent/10 text-accent"
                }`}
              >
                {item.performance_label.replace("_", " ")}
              </span>
            )}
            {hasRatio && (
              <span className="text-[10px] text-muted/60 font-mono">
                {item.views_to_followers_ratio}x
              </span>
            )}
          </div>
          <div className="flex items-center gap-2">
            {item.transcript && (
              <svg className="w-3 h-3 text-accent/40" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M7.5 8.25h9m-9 3H12m-9.75 1.51c0 1.6 1.123 2.994 2.707 3.227 1.129.166 2.27.293 3.423.379.35.026.67.21.865.501L12 21l2.755-4.133a1.14 1.14 0 01.865-.501 48.172 48.172 0 003.423-.379c1.584-.233 2.707-1.626 2.707-3.228V6.741c0-1.602-1.123-2.995-2.707-3.228A48.394 48.394 0 0012 3c-2.392 0-4.744.175-7.043.513C3.373 3.746 2.25 5.14 2.25 6.741v6.018z" />
              </svg>
            )}
            {item.posted_at && (
              <span className="text-[10px] text-muted/40">{timeAgo(item.posted_at)}</span>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
