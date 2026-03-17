"use client";

import { useState } from "react";

interface SearchBarProps {
  onSearch: (query: string, maxResults: number, platforms: string) => void;
  isLoading: boolean;
}

const PLATFORMS = [
  { id: "youtube", label: "YouTube", color: "#ff0000" },
  { id: "tiktok", label: "TikTok", color: "#00f2ea" },
  { id: "facebook", label: "Facebook", color: "#1877f2" },
  { id: "x", label: "X", color: "#ffffff" },
] as const;

export default function SearchBar({ onSearch, isLoading }: SearchBarProps) {
  const [query, setQuery] = useState("");
  const [maxResults, setMaxResults] = useState(10);
  const [selectedPlatforms, setSelectedPlatforms] = useState<Set<string>>(
    new Set(["youtube", "tiktok", "x"])
  );

  const togglePlatform = (id: string) => {
    setSelectedPlatforms((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        if (next.size > 1) next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    onSearch(query.trim(), maxResults, Array.from(selectedPlatforms).join(","));
  };

  return (
    <form onSubmit={handleSubmit} className="w-full max-w-3xl mx-auto">
      {/* Search input */}
      <div className="relative group">
        <div className="absolute -inset-0.5 bg-gradient-to-r from-accent/20 via-transparent to-accent/20 rounded-2xl opacity-0 group-focus-within:opacity-100 transition-opacity blur-sm" />
        <div className="relative flex items-center bg-card border border-border rounded-2xl overflow-hidden group-focus-within:border-accent/30 transition-colors">
          <div className="pl-4 text-muted">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search viral reels... e.g. UGC skincare, AI tools, fitness tips"
            className="flex-1 h-13 px-3 bg-transparent text-foreground placeholder:text-muted/50 focus:outline-none text-sm"
            disabled={isLoading}
          />
          <div className="pr-2">
            <button
              type="submit"
              disabled={isLoading || !query.trim()}
              className="h-9 px-5 rounded-xl bg-accent hover:bg-accent-light text-white font-medium text-sm transition-all disabled:opacity-30 disabled:cursor-not-allowed flex items-center gap-2 shadow-lg shadow-accent/20 disabled:shadow-none"
            >
              {isLoading ? (
                <>
                  <div className="w-3.5 h-3.5 rounded-full border-2 border-white/30 border-t-white animate-spin" />
                  <span>Scraping...</span>
                </>
              ) : (
                <>
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
                  </svg>
                  Search
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Options row */}
      <div className="flex items-center justify-between mt-3.5 flex-wrap gap-3">
        {/* Platform toggles */}
        <div className="flex items-center gap-1.5">
          {PLATFORMS.map(({ id, label, color }) => {
            const active = selectedPlatforms.has(id);
            return (
              <button
                key={id}
                type="button"
                onClick={() => togglePlatform(id)}
                className={`group/pill flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition-all ${
                  active
                    ? "border-border-light bg-surface text-foreground"
                    : "bg-transparent border-transparent text-muted/50 hover:text-muted hover:bg-surface/50"
                }`}
              >
                <span
                  className="w-2 h-2 rounded-full transition-opacity"
                  style={{ backgroundColor: color, opacity: active ? 1 : 0.2 }}
                />
                {label}
              </button>
            );
          })}
        </div>

        {/* Max results */}
        <div className="flex items-center gap-2 text-xs text-muted">
          <span className="text-muted/60">Per platform:</span>
          <select
            id="maxResults"
            value={maxResults}
            onChange={(e) => setMaxResults(Number(e.target.value))}
            className="bg-surface border border-border rounded-lg px-2 py-1.5 text-foreground text-xs focus:outline-none focus:border-accent/30 cursor-pointer"
          >
            {[5, 10, 15, 20, 30, 50].map((n) => (
              <option key={n} value={n}>{n}</option>
            ))}
          </select>
        </div>
      </div>
    </form>
  );
}
