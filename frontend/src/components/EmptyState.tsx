interface EmptyStateProps {
  hints?: string[];
  onRefine: () => void;
}

export function EmptyState({ hints = [], onRefine }: EmptyStateProps) {
  return (
    <div className="rounded-xl border border-stroke bg-surface-container-low px-6 py-12 text-center">
      <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-surface-container">
        <span className="material-symbols-outlined text-2xl text-on-surface-variant">
          search_off
        </span>
      </div>
      <h3 className="text-lg font-semibold text-on-surface">No matches found</h3>
      <p className="mx-auto mt-2 max-w-md text-sm text-on-surface-variant">
        Try relaxing location, cuisine, budget, or minimum rating.
      </p>
      {hints.length > 0 && (
        <ul className="mx-auto mt-4 max-w-lg space-y-2 text-left">
          {hints.map((hint) => (
            <li
              key={hint}
              className="rounded-lg border border-secondary/25 bg-secondary/10 px-3 py-2 text-sm text-on-surface-variant"
            >
              {hint}
            </li>
          ))}
        </ul>
      )}
      <button
        type="button"
        onClick={onRefine}
        className="mt-6 rounded-xl bg-surface-container-high px-5 py-2.5 text-sm font-semibold text-on-surface transition-colors hover:bg-surface-bright"
      >
        Refine filters
      </button>
    </div>
  );
}
