import type { RecommendMeta } from "@/lib/types";

interface AiSummaryBannerProps {
  summary: string;
  location: string;
  meta: RecommendMeta;
}

export function AiSummaryBanner({
  summary,
  location,
  meta,
}: AiSummaryBannerProps) {
  const body =
    summary.trim() ||
    "Ranking filtered candidates with culinary fit, budget alignment, and your soft preferences.";

  return (
    <section className="relative overflow-hidden rounded-xl bg-surface-container p-6 shadow-md">
      <div className="pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full bg-primary-container/10 blur-3xl" />
      <div className="relative z-10 flex flex-col justify-between gap-6 md:flex-row md:items-start">
        <div className="max-w-3xl space-y-3">
          <div className="flex flex-wrap items-center gap-2 text-sm font-semibold uppercase tracking-wide text-primary">
            <span className="material-symbols-outlined fill text-[20px]">
              auto_awesome
            </span>
            <span>AI Synthesis for {location}</span>
            <span className="rounded bg-tertiary px-2 py-0.5 text-[10px] font-bold uppercase text-[#00201e]">
              {meta.source === "llm" ? "High Confidence" : meta.source}
            </span>
          </div>
          <p className="text-base leading-relaxed text-on-surface">{body}</p>
          <div className="flex flex-wrap items-center gap-4 pt-1 text-xs text-on-surface-variant">
            <span className="flex items-center gap-1.5">
              <span className="material-symbols-outlined text-[16px] text-secondary">
                analytics
              </span>
              Candidates considered: {meta.candidates_considered}
            </span>
            <span className="flex items-center gap-1.5">
              <span className="material-symbols-outlined text-[16px] text-tertiary">
                timer
              </span>
              Latency: {meta.latency_ms?.toFixed?.(0) ?? "—"} ms
            </span>
            {meta.model && (
              <span className="flex items-center gap-1.5">
                <span className="material-symbols-outlined text-[16px] text-primary">
                  psychology
                </span>
                Model: {meta.model}
              </span>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
