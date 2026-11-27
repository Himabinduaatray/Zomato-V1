import { formatCost, formatRating, restaurantImage } from "@/lib/constants";
import type { RankedRecommendation } from "@/lib/types";

interface RecommendationCardProps {
  item: RankedRecommendation;
  index: number;
  saved?: boolean;
  onToggleSave?: () => void;
}

function rankMeta(rank: number) {
  if (rank === 1) {
    return {
      label: "#1 Top Pick",
      dot: "bg-primary-container",
      text: "text-primary",
      explain: "text-primary",
    };
  }
  if (rank === 2) {
    return {
      label: "#2 Runner Up",
      dot: "bg-secondary",
      text: "text-secondary",
      explain: "text-secondary",
    };
  }
  return {
    label: `#${rank} High Affinity`,
    dot: "bg-tertiary",
    text: "text-tertiary",
    explain: "text-tertiary",
  };
}

export function RecommendationCard({
  item,
  index,
  saved = false,
  onToggleSave,
}: RecommendationCardProps) {
  const meta = rankMeta(item.rank);
  const image = restaurantImage(item.id || item.name);
  const tags = (item.cuisine || []).slice(0, 5);
  const budget = item.budget_band
    ? `${item.budget_band.charAt(0).toUpperCase()}${item.budget_band.slice(1)} Budget`
    : "Budget n/a";

  return (
    <article
      className="group animate-fade-up overflow-hidden rounded-2xl bg-surface-container-low shadow-md transition-all duration-300 hover:shadow-xl"
      style={{ animationDelay: `${index * 80}ms` }}
    >
      <div className="grid grid-cols-1 gap-0 lg:grid-cols-12">
        <div className="relative h-64 min-h-[240px] lg:col-span-5 lg:h-auto">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={image}
            alt=""
            className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-surface-container-low via-surface-container-low/20 to-transparent" />
          <div className="absolute left-4 top-4 flex items-center gap-1.5 rounded-lg bg-surface-container-lowest/90 px-3 py-1.5 shadow-md backdrop-blur-md">
            <span
              className={`h-2.5 w-2.5 rounded-full ${meta.dot} ${item.rank === 1 ? "animate-pulse" : ""}`}
            />
            <span
              className={`text-[10px] font-bold uppercase tracking-wider ${meta.text}`}
            >
              {meta.label}
            </span>
          </div>
          <div className="absolute bottom-4 left-4 flex items-center gap-2 rounded bg-surface-container-lowest/80 px-2.5 py-1 text-xs font-semibold text-on-surface backdrop-blur-sm">
            <span className="material-symbols-outlined text-[16px] text-secondary">
              near_me
            </span>
            <span>{item.location || "Location n/a"}</span>
          </div>
        </div>

        <div className="flex flex-col justify-between gap-6 p-6 sm:p-8 lg:col-span-7">
          <div className="space-y-4">
            <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-[22px] font-bold tracking-tight text-on-surface transition-colors group-hover:text-primary">
                    {item.name}
                  </h2>
                  {item.rank === 1 && (
                    <span className="material-symbols-outlined fill text-[20px] text-tertiary">
                      verified
                    </span>
                  )}
                </div>
                <p className="pt-0.5 text-sm text-on-surface-variant">
                  {formatCost(item.estimated_cost)} · {budget}
                </p>
              </div>
              <div className="flex shrink-0 items-center gap-2 sm:flex-col sm:items-end sm:gap-1">
                <div className="flex items-center gap-1.5 rounded-lg bg-secondary-container/20 px-3 py-1.5 text-lg font-bold text-secondary">
                  <span className="material-symbols-outlined fill text-[18px]">
                    star
                  </span>
                  <span>{formatRating(item.rating)}</span>
                </div>
              </div>
            </div>

            {tags.length > 0 && (
              <div className="flex flex-wrap items-center gap-2">
                {tags.map((tag) => (
                  <span
                    key={tag}
                    className="rounded bg-surface-container-high px-2.5 py-1 text-xs font-semibold text-on-surface"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            )}

            <div className="relative rounded-xl bg-surface-container p-4">
              <div className="flex items-start gap-2.5">
                <span
                  className={`material-symbols-outlined fill mt-0.5 shrink-0 text-[20px] ${meta.explain}`}
                >
                  psychology
                </span>
                <div className="space-y-1">
                  <span
                    className={`text-[10px] font-bold uppercase tracking-wider ${meta.explain}`}
                  >
                    Why this fits your query
                  </span>
                  <p className="text-sm italic leading-relaxed text-on-surface">
                    “{item.explanation || "No explanation provided."}”
                  </p>
                </div>
              </div>
            </div>
          </div>

          {onToggleSave && (
            <div className="flex items-center gap-2 pt-1">
              <button
                type="button"
                onClick={onToggleSave}
                className={`flex items-center gap-2 rounded-lg px-4 py-2.5 text-sm font-semibold transition-colors ${
                  saved
                    ? "bg-primary-container/20 text-primary"
                    : "bg-surface-container-high text-on-surface hover:bg-surface-bright"
                }`}
              >
                <span
                  className={`material-symbols-outlined text-[20px] ${saved ? "fill" : ""}`}
                >
                  {saved ? "bookmark" : "bookmark_add"}
                </span>
                {saved ? "Saved" : "Save pick"}
              </button>
            </div>
          )}
        </div>
      </div>
    </article>
  );
}
