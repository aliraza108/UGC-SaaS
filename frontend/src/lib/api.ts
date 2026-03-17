import { ScrapeResponse } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function scrapeReels(
  query: string,
  maxResults: number = 10,
  platforms: string = "youtube,tiktok,x"
): Promise<ScrapeResponse> {
  const params = new URLSearchParams({
    query,
    max_results: String(maxResults),
    platforms,
  });

  const res = await fetch(`${API_BASE}/scrape?${params}`);

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "API request failed" }));
    throw new Error(error.detail || `HTTP ${res.status}`);
  }

  return res.json();
}
