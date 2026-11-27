export function AppFooter() {
  return (
    <footer className="w-full border-t border-surface-container-highest bg-surface-container-lowest">
      <div className="mx-auto max-w-content px-6 py-12">
        <div className="flex flex-col items-start justify-between gap-6 border-b border-surface-container pb-8 md:flex-row md:items-center">
          <div className="space-y-1.5">
            <div className="flex items-center gap-2">
              <span className="text-lg font-semibold text-on-surface">TasteAI</span>
              <span className="text-[10px] font-bold uppercase tracking-wider text-secondary">
                Gastronomic Intelligence
              </span>
            </div>
            <p className="max-w-md text-xs text-on-surface-variant">
              Curating culinary expeditions guided by structured filters and
              contextual LLM ranking.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-6 text-xs font-semibold text-on-surface-variant">
            <span>Methodology</span>
            <a
              href="http://127.0.0.1:8000/docs"
              target="_blank"
              rel="noreferrer"
              className="transition-colors hover:text-on-surface"
            >
              API
            </a>
            <span>Privacy</span>
          </div>
        </div>
        <div className="flex flex-col items-center justify-between gap-4 pt-8 text-xs text-on-surface-variant sm:flex-row">
          <div>© {new Date().getFullYear()} TasteAI. All rights reserved.</div>
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 animate-pulse rounded-full bg-tertiary-container" />
            <span className="text-[10px] font-bold uppercase tracking-wider text-outline">
              Powered by contextual LLM restaurant ranking engine
            </span>
          </div>
        </div>
      </div>
    </footer>
  );
}
