interface ErrorStateProps {
  message: string;
  onRetry?: () => void;
}

export function ErrorState({ message, onRetry }: ErrorStateProps) {
  return (
    <div className="rounded-xl border border-primary-soft/35 bg-primary-soft/10 px-6 py-10 text-center">
      <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-primary-soft/10">
        <span className="material-symbols-outlined text-2xl text-primary-container">
          error
        </span>
      </div>
      <h3 className="text-lg font-semibold text-on-surface">Something went wrong</h3>
      <p className="mx-auto mt-2 max-w-lg text-sm text-on-surface-variant">
        {message}
      </p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-6 rounded-xl bg-primary-container px-5 py-2.5 text-sm font-semibold text-on-primary-container shadow-sm transition-opacity hover:opacity-95"
        >
          Try again
        </button>
      )}
    </div>
  );
}
