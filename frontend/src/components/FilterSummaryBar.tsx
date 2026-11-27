"use client";

import { BUDGET_LABELS, BUDGET_OPTIONS } from "@/lib/constants";
import type { PreferenceFormState } from "@/lib/types";

interface FilterSummaryBarProps {
  prefs: PreferenceFormState;
  matchCount: number;
  onRefine: () => void;
}

export function FilterSummaryBar({
  prefs,
  matchCount,
  onRefine,
}: FilterSummaryBarProps) {
  const symbol =
    BUDGET_OPTIONS.find((b) => b.value === prefs.budget)?.symbol ?? "₹₹";
  const vibe = prefs.additionalPreferences.trim();

  return (
    <section className="sticky top-16 z-30 -mx-6 border-b border-surface-container bg-surface-container-lowest/95 px-6 py-4 shadow-md backdrop-blur-xl">
      <div className="mx-auto flex max-w-content flex-col justify-between gap-4 lg:flex-row lg:items-center">
        <div className="scrollbar-none flex items-center gap-2 overflow-x-auto pb-1 lg:pb-0">
          <Chip>
            <span className="material-symbols-outlined text-[16px] text-secondary">
              location_on
            </span>
            {prefs.location}
          </Chip>
          <Chip>
            <span className="font-bold text-secondary">{symbol}</span>
            {BUDGET_LABELS[prefs.budget]}
          </Chip>
          <Chip>
            <span className="material-symbols-outlined text-[16px] text-primary">
              restaurant
            </span>
            {prefs.cuisines.join(", ") || "Any cuisine"}
          </Chip>
          <Chip>
            <span className="material-symbols-outlined fill text-[16px] text-secondary">
              star
            </span>
            {Math.round(prefs.minRating)}+ Verified
          </Chip>
          {vibe && (
            <Chip muted>
              <span className="material-symbols-outlined text-[16px] text-tertiary">
                spatial_audio_off
              </span>
              Vibe: &ldquo;{vibe.length > 40 ? `${vibe.slice(0, 40)}…` : vibe}
              &rdquo;
            </Chip>
          )}
        </div>
        <div className="flex shrink-0 items-center justify-between gap-3 lg:justify-end">
          <span className="hidden text-xs text-on-surface-variant xl:inline">
            <strong className="text-on-surface">{matchCount} matching</strong>{" "}
            spots
          </span>
          <button
            type="button"
            onClick={onRefine}
            className="flex items-center gap-1.5 rounded bg-surface-container-high px-3.5 py-1.5 text-xs font-semibold text-on-surface shadow-sm transition-all hover:bg-surface-bright"
          >
            <span className="material-symbols-outlined text-[16px]">tune</span>
            Refine Filters
          </button>
        </div>
      </div>
    </section>
  );
}

function Chip({
  children,
  muted = false,
}: {
  children: React.ReactNode;
  muted?: boolean;
}) {
  return (
    <div
      className={`flex shrink-0 items-center gap-1.5 rounded px-3 py-1.5 text-xs font-semibold ${
        muted
          ? "bg-surface-container text-on-surface-variant"
          : "bg-surface-container-high text-on-surface"
      }`}
    >
      {children}
    </div>
  );
}
