export function LoadingSkeleton() {
  return (
    <div className="space-y-6" aria-busy="true" aria-label="Loading recommendations">
      <div className="skeleton h-36 rounded-xl" />
      {[0, 1, 2].map((i) => (
        <div
          key={i}
          className="overflow-hidden rounded-2xl border border-stroke bg-surface-container-low"
        >
          <div className="grid grid-cols-1 lg:grid-cols-12">
            <div className="skeleton h-56 lg:col-span-5 lg:h-64" />
            <div className="space-y-3 p-6 lg:col-span-7">
              <div className="skeleton h-6 w-2/3 rounded" />
              <div className="skeleton h-4 w-1/2 rounded" />
              <div className="flex gap-2">
                <div className="skeleton h-7 w-20 rounded" />
                <div className="skeleton h-7 w-24 rounded" />
              </div>
              <div className="skeleton h-24 rounded-xl" />
            </div>
          </div>
        </div>
      ))}
      <p className="text-center text-sm text-on-surface-variant">
        Ranking with AI… matching culinary fit &amp; preferences
      </p>
    </div>
  );
}
