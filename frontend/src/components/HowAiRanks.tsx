const STEPS = [
  {
    icon: "filter_alt",
    title: "1. Structured filtering",
    body: "Your location, budget, cuisine, and minimum rating hard-filter the restaurant dataset. Only valid candidates move forward — the LLM never searches the full catalog blindly.",
  },
  {
    icon: "psychology",
    title: "2. LLM ranking & explanation",
    body: "Filtered candidates are passed to the model with your atmosphere notes. It ranks the shortlist and writes a short reason for each pick, grounded in the structured fields.",
  },
  {
    icon: "verified",
    title: "3. Grounded results",
    body: "You see restaurant name, cuisine, rating, cost, and an AI explanation. If nothing matches, we return empty results with hints to relax filters — no hallucinated venues.",
  },
];

interface HowAiRanksProps {
  onDiscover: () => void;
}

export function HowAiRanks({ onDiscover }: HowAiRanksProps) {
  return (
    <div className="mx-auto max-w-3xl space-y-8 px-6 py-10">
      <header className="space-y-3 text-center">
        <div className="inline-flex items-center gap-2 rounded-full border border-surface-container-highest bg-surface-container-high px-3 py-1">
          <span className="material-symbols-outlined text-base text-secondary">
            psychology
          </span>
          <span className="text-[10px] font-bold uppercase tracking-wider text-secondary">
            Methodology
          </span>
        </div>
        <h1 className="font-display text-[32px] font-semibold tracking-tight text-on-surface">
          How AI Ranks
        </h1>
        <p className="mx-auto max-w-xl text-sm leading-relaxed text-on-surface-variant">
          TasteAI uses a hybrid pipeline: deterministic filters first, then LLM
          ranking with explanations — so recommendations stay relevant and
          grounded.
        </p>
      </header>

      <div className="space-y-4">
        {STEPS.map((step) => (
          <article
            key={step.title}
            className="rounded-2xl border border-stroke bg-surface-container-low p-5 shadow-card"
          >
            <div className="flex items-start gap-3">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-surface-container-high">
                <span className="material-symbols-outlined text-primary">
                  {step.icon}
                </span>
              </div>
              <div className="space-y-1.5">
                <h2 className="text-base font-semibold text-on-surface">
                  {step.title}
                </h2>
                <p className="text-sm leading-relaxed text-on-surface-variant">
                  {step.body}
                </p>
              </div>
            </div>
          </article>
        ))}
      </div>

      <div className="rounded-xl border-l-[3px] border-primary-container bg-gradient-to-r from-surface-container to-surface-container-low p-5">
        <p className="text-xs font-bold uppercase tracking-wider text-primary">
          Soft preferences
        </p>
        <p className="mt-2 text-sm text-on-surface-variant">
          Notes like “family-friendly” or “not too loud” influence ranking and
          explanations. They are not hard filters — restaurants can still appear
          if they match location, budget, cuisine, and rating.
        </p>
      </div>

      <div className="flex justify-center">
        <button
          type="button"
          onClick={onDiscover}
          className="rounded-xl bg-primary-container px-6 py-3 text-sm font-semibold text-on-primary-container shadow-lg transition-opacity hover:opacity-95"
        >
          Try Discover
        </button>
      </div>
    </div>
  );
}
