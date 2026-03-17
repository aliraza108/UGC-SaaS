"use client";

import { ReelItem } from "@/lib/types";
import { formatNumber, formatDuration, timeAgo } from "@/lib/utils";
import { useEffect, useState } from "react";

interface DetailModalProps {
  item: ReelItem | null;
  onClose: () => void;
}

export default function DetailModal({ item, onClose }: DetailModalProps) {
  const [showTranscript, setShowTranscript] = useState(false);

  useEffect(() => {
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    if (item) {
      document.body.style.overflow = "hidden";
      document.addEventListener("keydown", handleEsc);
    }
    return () => {
      document.body.style.overflow = "";
      document.removeEventListener("keydown", handleEsc);
    };
  }, [onClose, item]);

  useEffect(() => {
    setShowTranscript(false);
  }, [item]);

  if (!item) return null;

  const hasRatio =
    item.views_to_followers_ratio !== null && item.views_to_followers_ratio > 0;

  return (
    <div
      className="fixed inset-0 z-[60] flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div className="absolute inset-0 bg-black/80 backdrop-blur-md" />

      <div
        className="relative bg-card border border-border rounded-2xl w-full max-w-2xl max-h-[90vh] overflow-y-auto shadow-2xl shadow-black/60 animate-fade-in"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Close button */}
        <button
          onClick={onClose}
          className="absolute top-3 right-3 z-10 w-8 h-8 rounded-xl bg-black/50 backdrop-blur-md flex items-center justify-center text-white/60 hover:text-white transition-colors"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>

        {/* Thumbnail */}
        {(item.thumbnail_url || item.cover_url) && (
          <div className="relative aspect-video bg-surface overflow-hidden rounded-t-2xl">
            <img
              src={item.thumbnail_url || item.cover_url}
              alt={item.title}
              className="w-full h-full object-cover"
              onError={(e) => {
                (e.target as HTMLImageElement).style.display = "none";
              }}
            />
            <div className="absolute inset-0 bg-gradient-to-t from-card via-transparent to-transparent" />
            {item.duration_sec && (
              <div className="absolute bottom-3 right-3 px-2 py-1 rounded-lg bg-black/60 backdrop-blur-md text-white text-xs font-mono">
                {formatDuration(item.duration_sec)}
              </div>
            )}
          </div>
        )}

        <div className="p-6 space-y-5">
          {/* Badges */}
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-[11px] font-semibold px-2.5 py-1 rounded-lg bg-accent/10 text-accent border border-accent/10">
              {item.platform}
            </span>
            <span className="text-[11px] text-muted px-2.5 py-1 rounded-lg bg-surface border border-border">
              {item.video_type.replace("_", " ")}
            </span>
            {item.content_type && (
              <span className="text-[11px] text-muted px-2.5 py-1 rounded-lg bg-surface border border-border">
                {item.content_type}
              </span>
            )}
            {item.is_outperformed && (
              <span className="text-[11px] font-bold px-2.5 py-1 rounded-lg bg-success/10 text-success flex items-center gap-1 border border-success/15">
                <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M4.5 10.5L12 3m0 0l7.5 7.5M12 3v18" />
                </svg>
                VIRAL
              </span>
            )}
          </div>

          {/* Title */}
          <h2 className="text-lg font-bold text-foreground leading-snug">
            {item.title || "(no title)"}
          </h2>

          {/* Author */}
          <div className="flex items-center gap-3 pb-5 border-b border-border">
            {item.author_avatar ? (
              <img
                src={item.author_avatar}
                alt={item.author}
                className="w-10 h-10 rounded-full bg-border object-cover ring-2 ring-border"
                onError={(e) => {
                  (e.target as HTMLImageElement).style.display = "none";
                }}
              />
            ) : (
              <div className="w-10 h-10 rounded-full bg-surface-elevated flex items-center justify-center text-sm text-muted font-bold ring-2 ring-border">
                {(item.author || "?")[0]?.toUpperCase()}
              </div>
            )}
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-foreground truncate">
                {item.author || item.screen_name || "Unknown"}
              </p>
              <div className="flex items-center gap-3 text-xs text-muted">
                {item.followers > 0 && (
                  <span>{formatNumber(item.followers)} followers</span>
                )}
                {item.posted_at && <span>{timeAgo(item.posted_at)}</span>}
              </div>
            </div>
            {item.post_url && (
              <a
                href={item.post_url}
                target="_blank"
                rel="noopener noreferrer"
                className="px-4 py-2 rounded-xl bg-accent hover:bg-accent-light text-white text-xs font-semibold transition-colors flex items-center gap-1.5 flex-shrink-0 shadow-lg shadow-accent/20"
              >
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M13.5 6H5.25A2.25 2.25 0 003 8.25v10.5A2.25 2.25 0 005.25 21h10.5A2.25 2.25 0 0018 18.75V10.5m-10.5 6L21 3m0 0h-5.25M21 3v5.25" />
                </svg>
                View Original
              </a>
            )}
          </div>

          {/* Stats grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {[
              { value: item.views, label: "Views" },
              { value: item.likes, label: "Likes" },
              { value: item.comments, label: "Comments" },
              { value: item.shares, label: "Shares" },
            ].map(({ value, label }) => (
              <div key={label} className="bg-surface rounded-xl p-3 text-center border border-border/50">
                <p className="text-lg font-bold text-foreground">{formatNumber(value)}</p>
                <p className="text-[10px] text-muted uppercase tracking-wider mt-0.5">{label}</p>
              </div>
            ))}
          </div>

          {/* Performance metrics */}
          {(item.performance_label !== "normal" || hasRatio) && (
            <div className="bg-surface rounded-xl p-4 border border-border/50">
              <h3 className="text-[11px] font-semibold text-muted uppercase tracking-wider mb-3 flex items-center gap-2">
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M3 13.125C3 12.504 3.504 12 4.125 12h2.25c.621 0 1.125.504 1.125 1.125v6.75C7.5 20.496 6.996 21 6.375 21h-2.25A1.125 1.125 0 013 19.875v-6.75zM9.75 8.625c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125v11.25c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 01-1.125-1.125V8.625zM16.5 4.125c0-.621.504-1.125 1.125-1.125h2.25C20.496 3 21 3.504 21 4.125v15.75c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 01-1.125-1.125V4.125z" />
                </svg>
                Performance Analysis
              </h3>
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <p className="text-[10px] text-muted mb-0.5">Status</p>
                  <p
                    className={`text-sm font-bold capitalize ${
                      item.performance_label === "outperformed"
                        ? "text-success"
                        : item.performance_label === "above_average"
                        ? "text-warning"
                        : "text-accent"
                    }`}
                  >
                    {item.performance_label.replace("_", " ")}
                  </p>
                </div>
                <div>
                  <p className="text-[10px] text-muted mb-0.5">Viral Score</p>
                  <p className="text-sm font-bold text-foreground">
                    {item.viral_score}<span className="text-muted font-normal">/100</span>
                  </p>
                </div>
                {hasRatio && (
                  <div>
                    <p className="text-[10px] text-muted mb-0.5">Views/Followers</p>
                    <p className="text-sm font-bold text-foreground">
                      {item.views_to_followers_ratio}x
                    </p>
                  </div>
                )}
              </div>

              {/* Score bar */}
              <div className="mt-3">
                <div className="w-full h-1.5 bg-border rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-700 ${
                      item.viral_score >= 70
                        ? "bg-gradient-to-r from-success to-success-light"
                        : item.viral_score >= 40
                        ? "bg-gradient-to-r from-warning to-warning"
                        : "bg-gradient-to-r from-accent to-accent-light"
                    }`}
                    style={{ width: `${Math.min(100, item.viral_score)}%` }}
                  />
                </div>
              </div>
            </div>
          )}

          {/* Transcript section */}
          {item.transcript && (
            <div>
              <button
                onClick={() => setShowTranscript(!showTranscript)}
                className="w-full flex items-center justify-between text-[11px] font-semibold text-muted uppercase tracking-wider py-2 hover:text-foreground transition-colors"
              >
                <span className="flex items-center gap-2">
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M7.5 8.25h9m-9 3H12m-9.75 1.51c0 1.6 1.123 2.994 2.707 3.227 1.129.166 2.27.293 3.423.379.35.026.67.21.865.501L12 21l2.755-4.133a1.14 1.14 0 01.865-.501 48.172 48.172 0 003.423-.379c1.584-.233 2.707-1.626 2.707-3.228V6.741c0-1.602-1.123-2.995-2.707-3.228A48.394 48.394 0 0012 3c-2.392 0-4.744.175-7.043.513C3.373 3.746 2.25 5.14 2.25 6.741v6.018z" />
                  </svg>
                  Transcript
                  <span className="text-[10px] normal-case font-normal px-1.5 py-0.5 rounded-md bg-surface border border-border">
                    {item.transcript_source}
                  </span>
                </span>
                <svg
                  className={`w-4 h-4 transition-transform duration-200 ${showTranscript ? "rotate-180" : ""}`}
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  strokeWidth={2}
                >
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
                </svg>
              </button>
              {showTranscript && (
                <div className="bg-surface rounded-xl p-4 max-h-60 overflow-y-auto border border-border/50 animate-fade-in">
                  <p className="text-sm text-foreground/80 leading-relaxed whitespace-pre-wrap">
                    {item.transcript}
                  </p>
                </div>
              )}
            </div>
          )}

          {/* Caption */}
          {item.caption && item.caption !== item.transcript && (
            <div>
              <h3 className="text-[11px] font-semibold text-muted uppercase tracking-wider mb-2 flex items-center gap-2">
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
                </svg>
                Caption
              </h3>
              <div className="bg-surface rounded-xl p-4 max-h-32 overflow-y-auto border border-border/50">
                <p className="text-sm text-foreground/70 leading-relaxed whitespace-pre-wrap">
                  {item.caption}
                </p>
              </div>
            </div>
          )}

          {/* Bio for X posts */}
          {item.bio && (
            <div>
              <h3 className="text-[11px] font-semibold text-muted uppercase tracking-wider mb-2">
                Creator Bio
              </h3>
              <p className="text-xs text-muted leading-relaxed">{item.bio}</p>
            </div>
          )}

          {/* Music info */}
          {item.music_name && (
            <div className="flex items-center gap-2 text-xs text-muted px-3 py-2 bg-surface rounded-lg border border-border/50">
              <svg className="w-3.5 h-3.5 text-accent/50" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 9l10.5-3m0 6.553v3.75a2.25 2.25 0 01-1.632 2.163l-1.32.377a1.803 1.803 0 11-.99-3.467l2.31-.66a2.25 2.25 0 001.632-2.163zm0 0V2.25L9 5.25v10.303m0 0v3.75a2.25 2.25 0 01-1.632 2.163l-1.32.377a1.803 1.803 0 01-.99-3.467l2.31-.66A2.25 2.25 0 009 15.553z" />
              </svg>
              {item.music_name} {item.music_author && `- ${item.music_author}`}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
