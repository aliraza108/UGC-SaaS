"use client";

export default function SkeletonGrid() {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
      {Array.from({ length: 8 }).map((_, i) => (
        <div
          key={i}
          className="bg-card border border-border rounded-2xl overflow-hidden"
          style={{ animationDelay: `${i * 50}ms` }}
        >
          <div className="aspect-[9/11] skeleton" />
          <div className="p-3.5 space-y-2.5">
            <div className="h-4 skeleton rounded-lg w-4/5" />
            <div className="h-3 skeleton rounded-lg w-3/5" />
            <div className="flex items-center gap-2">
              <div className="w-5 h-5 skeleton rounded-full" />
              <div className="h-3 skeleton rounded-lg w-24" />
            </div>
            <div className="grid grid-cols-4 gap-0.5">
              {[1, 2, 3, 4].map((n) => (
                <div key={n} className="text-center py-1.5 rounded-lg bg-surface/30">
                  <div className="h-3 skeleton rounded mx-auto w-8 mb-1" />
                  <div className="h-2 skeleton rounded mx-auto w-5" />
                </div>
              ))}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
