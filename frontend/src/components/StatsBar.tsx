"use client";

import { ScrapeResponse } from "@/lib/types";

interface StatsBarProps {
  data: ScrapeResponse;
}

export default function StatsBar({ data }: StatsBarProps) {
  const stats = [
    {
      value: data.total,
      label: "Total",
      color: "text-foreground",
      bg: "bg-accent/8",
      iconColor: "text-accent",
      icon: (
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M3.75 6A2.25 2.25 0 016 3.75h2.25A2.25 2.25 0 0110.5 6v2.25a2.25 2.25 0 01-2.25 2.25H6a2.25 2.25 0 01-2.25-2.25V6zM3.75 15.75A2.25 2.25 0 016 13.5h2.25a2.25 2.25 0 012.25 2.25V18a2.25 2.25 0 01-2.25 2.25H6A2.25 2.25 0 013.75 18v-2.25zM13.5 6a2.25 2.25 0 012.25-2.25H18A2.25 2.25 0 0120.25 6v2.25A2.25 2.25 0 0118 10.5h-2.25a2.25 2.25 0 01-2.25-2.25V6zM13.5 15.75a2.25 2.25 0 012.25-2.25H18a2.25 2.25 0 012.25 2.25V18A2.25 2.25 0 0118 20.25h-2.25a2.25 2.25 0 01-2.25-2.25v-2.25z" />
        </svg>
      ),
    },
    {
      value: data.outperformed_count,
      label: "Outperformed",
      color: "text-success",
      bg: "bg-success/8",
      iconColor: "text-success",
      icon: (
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M2.25 18L9 11.25l4 4L21 7.5" />
        </svg>
      ),
    },
    {
      value: data.transcript_count,
      label: "Transcripts",
      color: "text-accent",
      bg: "bg-accent/8",
      iconColor: "text-accent",
      icon: (
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M7.5 8.25h9m-9 3H12m-9.75 1.51c0 1.6 1.123 2.994 2.707 3.227 1.129.166 2.27.293 3.423.379.35.026.67.21.865.501L12 21l2.755-4.133a1.14 1.14 0 01.865-.501 48.172 48.172 0 003.423-.379c1.584-.233 2.707-1.626 2.707-3.228V6.741c0-1.602-1.123-2.995-2.707-3.228A48.394 48.394 0 0012 3c-2.392 0-4.744.175-7.043.513C3.373 3.746 2.25 5.14 2.25 6.741v6.018z" />
        </svg>
      ),
    },
  ];

  return (
    <div className="flex flex-wrap items-center gap-3">
      {stats.map(({ value, label, color, bg, iconColor, icon }) => (
        <div key={label} className="flex items-center gap-2.5 px-4 py-2.5 bg-card border border-border rounded-xl">
          <div className={`w-8 h-8 rounded-lg ${bg} flex items-center justify-center ${iconColor}`}>
            {icon}
          </div>
          <div>
            <p className={`text-base font-bold ${color} leading-none`}>{value}</p>
            <p className="text-[10px] text-muted mt-0.5">{label}</p>
          </div>
        </div>
      ))}

      {/* Platform breakdown inline */}
      <div className="flex items-center gap-1.5 ml-auto">
        {Object.entries(data.platforms).map(([platform, count]) => (
          <span key={platform} className="text-[11px] text-muted bg-surface px-2.5 py-1.5 rounded-lg border border-border">
            {platform} <span className="text-foreground font-semibold">{count}</span>
          </span>
        ))}
      </div>
    </div>
  );
}
