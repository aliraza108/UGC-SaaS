"use client";

import { useState, useMemo, useCallback } from "react";
import { ReelItem, ScrapeResponse } from "@/lib/types";
import { scrapeReels } from "@/lib/api";
import Sidebar from "@/components/Sidebar";
import SearchBar from "@/components/SearchBar";
import StatsBar from "@/components/StatsBar";
import FilterBar from "@/components/FilterBar";
import ReelCard from "@/components/ReelCard";
import DetailModal from "@/components/DetailModal";
import SkeletonGrid from "@/components/SkeletonGrid";

export default function Home() {
  const [data, setData] = useState<ScrapeResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedItem, setSelectedItem] = useState<ReelItem | null>(null);
  const [activeSection, setActiveSection] = useState("scrape");

  // Filters
  const [activePlatform, setActivePlatform] = useState("all");
  const [sortBy, setSortBy] = useState("engagement");
  const [showOutperformedOnly, setShowOutperformedOnly] = useState(false);

  const handleSearch = useCallback(
    async (query: string, maxResults: number, platforms: string) => {
      setIsLoading(true);
      setError(null);
      setData(null);
      setActivePlatform("all");
      setSortBy("engagement");
      setShowOutperformedOnly(false);

      try {
        const result = await scrapeReels(query, maxResults, platforms);
        setData(result);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Something went wrong");
      } finally {
        setIsLoading(false);
      }
    },
    []
  );

  const filteredResults = useMemo(() => {
    if (!data) return [];

    let items = [...data.results];

    if (activePlatform !== "all") {
      items = items.filter((item) => item.platform === activePlatform);
    }

    if (showOutperformedOnly) {
      items = items.filter((item) => item.is_outperformed);
    }

    items.sort((a, b) => {
      switch (sortBy) {
        case "views":
          return (b.views || 0) - (a.views || 0);
        case "likes":
          return (b.likes || 0) - (a.likes || 0);
        case "viral_score":
          return (b.viral_score || 0) - (a.viral_score || 0);
        case "recent":
          return (
            new Date(b.posted_at || 0).getTime() -
            new Date(a.posted_at || 0).getTime()
          );
        case "engagement":
        default:
          return (b.engagement_score || 0) - (a.engagement_score || 0);
      }
    });

    return items;
  }, [data, activePlatform, sortBy, showOutperformedOnly]);

  return (
    <div className="min-h-screen bg-gradient-orb noise-overlay">
      <Sidebar activeSection={activeSection} onSectionChange={setActiveSection} />

      {/* Main content area */}
      <div className="lg:pl-[260px] min-h-screen flex flex-col">
        {/* Top bar */}
        <header className="sticky top-0 z-30 bg-background/80 backdrop-blur-xl border-b border-border/50 mt-14 lg:mt-0">
          <div className="flex items-center justify-between px-6 h-14">
            <div className="flex items-center gap-3">
              <h2 className="text-sm font-semibold text-foreground">
                {activeSection === "scrape" && "Content Discovery"}
                {activeSection === "trending" && "Trending Content"}
                {activeSection === "saved" && "Saved Content"}
              </h2>
              {data && (
                <span className="hidden sm:inline-flex items-center px-2.5 py-1 rounded-lg bg-surface border border-border text-[11px] text-muted">
                  <span className="text-foreground font-semibold mr-1">{data.total}</span>
                  results for &ldquo;{data.query}&rdquo;
                </span>
              )}
            </div>
            <div className="flex items-center gap-2">
              <button className="w-8 h-8 rounded-xl bg-surface border border-border flex items-center justify-center text-muted hover:text-foreground transition-colors">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M14.857 17.082a23.848 23.848 0 005.454-1.31A8.967 8.967 0 0118 9.75v-.7V9A6 6 0 006 9v.75a8.967 8.967 0 01-2.312 6.022c1.733.64 3.56 1.085 5.455 1.31m5.714 0a24.255 24.255 0 01-5.714 0m5.714 0a3 3 0 11-5.714 0" />
                </svg>
              </button>
              <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-accent to-accent-light flex items-center justify-center text-white text-xs font-bold cursor-pointer">
                U
              </div>
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 px-4 sm:px-6 py-6 relative z-10">
          {activeSection === "scrape" && (
            <div className="space-y-6 max-w-[1400px] mx-auto">
              {/* Hero / Search - only when no data */}
              {!data && !isLoading && (
                <div className="text-center py-16 sm:py-24 animate-fade-in">
                  <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-accent/10 border border-accent/15 text-accent text-xs font-medium mb-6">
                    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
                    </svg>
                    AI-Powered Content Intelligence
                  </div>
                  <h2 className="text-3xl sm:text-5xl font-bold text-foreground tracking-tight leading-tight">
                    Discover Viral Content
                    <br />
                    <span className="bg-gradient-to-r from-accent to-accent-light bg-clip-text text-transparent">
                      Across Every Platform
                    </span>
                  </h2>
                  <p className="text-muted max-w-xl mx-auto text-sm leading-relaxed mt-5">
                    Search YouTube, TikTok, Facebook, and X to find reels that outperform.
                    Spot viral content from emerging creators with full transcripts and engagement analytics.
                  </p>
                  <div className="flex items-center justify-center gap-8 text-xs text-muted/60 mt-8">
                    {[
                      { color: "bg-youtube", label: "YouTube" },
                      { color: "bg-tiktok", label: "TikTok" },
                      { color: "bg-facebook", label: "Facebook" },
                      { color: "bg-x", label: "X / Twitter" },
                    ].map(({ color, label }) => (
                      <span key={label} className="flex items-center gap-2">
                        <span className={`w-1.5 h-1.5 rounded-full ${color}`} />
                        {label}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <SearchBar onSearch={handleSearch} isLoading={isLoading} />

              {/* Error */}
              {error && (
                <div className="max-w-2xl mx-auto bg-danger/5 border border-danger/15 rounded-2xl p-5 text-center animate-fade-in">
                  <div className="w-10 h-10 rounded-xl bg-danger/10 flex items-center justify-center mx-auto mb-3">
                    <svg className="w-5 h-5 text-danger" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
                    </svg>
                  </div>
                  <p className="text-sm text-danger font-medium">{error}</p>
                  <p className="text-xs text-muted mt-1.5">
                    Check your API URL and keys, then try again.
                  </p>
                </div>
              )}

              {/* Loading */}
              {isLoading && (
                <div className="space-y-6 animate-fade-in">
                  <div className="text-center space-y-2">
                    <div className="inline-flex items-center gap-3 px-5 py-2.5 rounded-2xl bg-card border border-border text-sm text-muted">
                      <div className="relative w-5 h-5">
                        <div className="absolute inset-0 rounded-full border-2 border-accent/20" />
                        <div className="absolute inset-0 rounded-full border-2 border-transparent border-t-accent animate-spin" />
                      </div>
                      <span>Scraping platforms...</span>
                      <span className="text-muted/50">This may take 30-60s</span>
                    </div>
                  </div>
                  <SkeletonGrid />
                </div>
              )}

              {/* Results */}
              {data && !isLoading && (
                <div className="space-y-5 animate-fade-in">
                  <StatsBar data={data} />

                  <FilterBar
                    platforms={data.platforms}
                    activePlatform={activePlatform}
                    onPlatformChange={setActivePlatform}
                    sortBy={sortBy}
                    onSortChange={setSortBy}
                    showOutperformedOnly={showOutperformedOnly}
                    onOutperformedToggle={() =>
                      setShowOutperformedOnly((v) => !v)
                    }
                  />

                  {filteredResults.length === 0 ? (
                    <div className="text-center py-20">
                      <div className="w-14 h-14 rounded-2xl bg-surface border border-border flex items-center justify-center mx-auto mb-4">
                        <svg className="w-6 h-6 text-muted/30" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                          <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-5.197-5.197m0 0A7.5 7.5 0 105.196 5.196a7.5 7.5 0 0010.607 10.607z" />
                        </svg>
                      </div>
                      <p className="text-muted text-sm">No results match your filters.</p>
                      <p className="text-muted/50 text-xs mt-1">Try adjusting your filter criteria.</p>
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
                      {filteredResults.map((item, i) => (
                        <div
                          key={`${item.platform}-${item.post_id}-${i}`}
                          style={{ animationDelay: `${i * 30}ms` }}
                          className="animate-fade-in opacity-0"
                        >
                          <ReelCard
                            item={item}
                            rank={i + 1}
                            onSelect={setSelectedItem}
                          />
                        </div>
                      ))}
                    </div>
                  )}

                  {/* API errors warning */}
                  {data.errors && Object.keys(data.errors).length > 0 && (
                    <div className="bg-warning/5 border border-warning/15 rounded-2xl p-4">
                      <p className="text-xs font-semibold text-warning mb-2 flex items-center gap-1.5">
                        <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                          <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z" />
                        </svg>
                        Some platforms returned errors
                      </p>
                      {Object.entries(data.errors).map(([platform, err]) => (
                        <p key={platform} className="text-[11px] text-muted ml-5">
                          {platform}: {err}
                        </p>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* Placeholder sections for future features */}
          {activeSection === "trending" && (
            <div className="flex flex-col items-center justify-center py-32 animate-fade-in">
              <div className="w-16 h-16 rounded-2xl bg-surface border border-border flex items-center justify-center mb-5">
                <svg className="w-7 h-7 text-muted/30" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M2.25 18L9 11.25l4 4L21 7.5" />
                </svg>
              </div>
              <h3 className="text-lg font-semibold text-foreground mb-2">Trending Content</h3>
              <p className="text-sm text-muted max-w-md text-center">
                Trending content discovery is coming soon. Search for content using the Content Discovery tab.
              </p>
            </div>
          )}

          {activeSection === "saved" && (
            <div className="flex flex-col items-center justify-center py-32 animate-fade-in">
              <div className="w-16 h-16 rounded-2xl bg-surface border border-border flex items-center justify-center mb-5">
                <svg className="w-7 h-7 text-muted/30" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M17.593 3.322c1.1.128 1.907 1.077 1.907 2.185V21L12 17.25 4.5 21V5.507c0-1.108.806-2.057 1.907-2.185a48.507 48.507 0 0111.186 0z" />
                </svg>
              </div>
              <h3 className="text-lg font-semibold text-foreground mb-2">Saved Content</h3>
              <p className="text-sm text-muted max-w-md text-center">
                Save your favorite content to access it later. This feature is coming soon.
              </p>
            </div>
          )}
        </main>
      </div>

      {/* Detail Modal */}
      <DetailModal item={selectedItem} onClose={() => setSelectedItem(null)} />
    </div>
  );
}
