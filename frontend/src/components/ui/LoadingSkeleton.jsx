export function SkeletonLine({ width = 'w-full', height = 'h-4' }) {
  return <div className={`skeleton ${width} ${height}`} />;
}

export function SkeletonCard() {
  return (
    <div className="glass-card p-6 rounded-xl space-y-4">
      <div className="flex justify-between">
        <div className="skeleton w-10 h-10 rounded-lg" />
        <div className="skeleton w-20 h-4" />
      </div>
      <div className="skeleton w-32 h-3" />
      <div className="skeleton w-20 h-8" />
    </div>
  );
}

export function SkeletonTable({ rows = 3 }) {
  return (
    <div className="glass-card rounded-2xl overflow-hidden">
      <div className="p-6 border-b border-border-glass flex justify-between">
        <div className="skeleton w-40 h-6" />
        <div className="skeleton w-28 h-6" />
      </div>
      <div className="p-6 space-y-4">
        {Array.from({ length: rows }).map((_, i) => (
          <div key={i} className="flex gap-4 items-center">
            <div className="skeleton w-8 h-8 rounded" />
            <div className="skeleton flex-1 h-4" />
            <div className="skeleton w-24 h-6 rounded-full" />
            <div className="skeleton w-16 h-4" />
          </div>
        ))}
      </div>
    </div>
  );
}
