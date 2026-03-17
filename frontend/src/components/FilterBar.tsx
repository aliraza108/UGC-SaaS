"use client";

interface FilterBarProps {
  platforms: Record<string, number>;
  activePlatform: string;
  onPlatformChange: (platform: string) => void;
  sortBy: string;
  onSortChange: (sort: string) => void;
  showOutperformedOnly: boolean;
  onOutperformedToggle: () => void;
}

export default function FilterBar({
  platforms,
  activePlatform,
  onPlatformChange,
  sortBy,
  onSortChange,
  showOutperformedOnly,
  onOutperformedToggle,
}: FilterBarProps) {
  const allPlatforms = [
    { key: "all", label: "All" },
    ...Object.keys(platforms).map((p) => ({ key: p, label: p })),
  ];

  return (
    <div className="flex flex-wrap items-center gap-2.5">
      {/* Platform filter pills */}
      <div className="flex items-center gap-0.5 bg-surface rounded-xl p-0.5 border border-border">
        {allPlatforms.map(({ key, label }) => (
          <button
            key={key}
            onClick={() => onPlatformChange(key)}
            className={`px-3 py-1.5 rounded-[10px] text-xs font-medium transition-all ${
              activePlatform === key
                ? "bg-accent text-white shadow-sm shadow-accent/25"
                : "text-muted hover:text-foreground"
            }`}
          >
            {label}
            {key !== "all" && (
              <span className={`ml-1 ${activePlatform === key ? "text-white/60" : "text-muted/50"}`}>
                {platforms[key] || 0}
              </span>
            )}
          </button>
        ))}
      </div>

      <div className="h-5 w-px bg-border hidden sm:block" />

      {/* Sort dropdown */}
      <select
        value={sortBy}
        onChange={(e) => onSortChange(e.target.value)}
        className="bg-surface border border-border rounded-xl px-3 py-1.5 text-xs text-foreground focus:outline-none focus:border-accent/30 cursor-pointer"
      >
        <option value="engagement">Engagement</option>
        <option value="views">Views</option>
        <option value="likes">Likes</option>
        <option value="viral_score">Viral Score</option>
        <option value="recent">Most Recent</option>
      </select>

      {/* Outperformed toggle */}
      <button
        onClick={onOutperformedToggle}
        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium border transition-all ${
          showOutperformedOnly
            ? "bg-success/10 border-success/20 text-success"
            : "bg-surface border-border text-muted hover:text-foreground"
        }`}
      >
        <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M4.5 10.5L12 3m0 0l7.5 7.5M12 3v18" />
        </svg>
        Viral Only
      </button>
    </div>
  );
}
