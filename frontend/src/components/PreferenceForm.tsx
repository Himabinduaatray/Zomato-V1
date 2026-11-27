"use client";

import { FormEvent, useMemo } from "react";
import {
  BUDGET_OPTIONS,
  CUISINE_OPTIONS,
  ratingLabel,
} from "@/lib/constants";
import type { BudgetBand, PreferenceFormState } from "@/lib/types";

interface PreferenceFormProps {
  value: PreferenceFormState;
  onChange: (next: PreferenceFormState) => void;
  onSubmit: () => void;
  onReset: () => void;
  loading?: boolean;
}

export function PreferenceForm({
  value,
  onChange,
  onSubmit,
  onReset,
  loading = false,
}: PreferenceFormProps) {
  const activeCount = useMemo(() => {
    let count = 1; // budget always set
    if (value.location.trim()) count += 1;
    if (value.cuisines.length) count += 1;
    if (value.minRating > 0) count += 1;
    return count;
  }, [value]);

  const locationShort =
    value.location.split("—")[1]?.trim() ||
    value.location.split(",")[0]?.trim() ||
    value.location ||
    "your area";

  function patch(partial: Partial<PreferenceFormState>) {
    onChange({ ...value, ...partial });
  }

  function toggleCuisine(name: string) {
    const selected = value.cuisines.includes(name)
      ? value.cuisines.filter((c) => c !== name)
      : [...value.cuisines, name];
    patch({ cuisines: selected });
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    onSubmit();
  }

  return (
    <section
      aria-label="Culinary Taste Matching Criteria"
      className="relative mx-auto max-w-3xl overflow-hidden rounded-2xl border border-surface-container-high bg-surface-container-low p-6 shadow-elevated backdrop-blur-sm sm:p-10"
    >
      <div className="absolute left-0 right-0 top-0 h-1 bg-gradient-to-r from-transparent via-primary-container/40 to-transparent" />

      <form className="flex flex-col gap-8" onSubmit={handleSubmit}>
        {/* Location */}
        <div className="flex flex-col gap-2">
          <label
            htmlFor="locationInput"
            className="flex items-center justify-between text-xs font-semibold text-on-surface"
          >
            <span className="flex items-center gap-1.5">
              <span className="material-symbols-outlined text-[18px] text-primary">
                location_on
              </span>
              Location
            </span>
            <span className="text-[10px] font-bold uppercase tracking-wider text-on-surface-variant">
              Required
            </span>
          </label>
          <div className="relative group">
            <span className="material-symbols-outlined pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-[20px] text-on-surface-variant transition-colors group-focus-within:text-primary">
              near_me
            </span>
            <input
              id="locationInput"
              required
              value={value.location}
              onChange={(e) => patch({ location: e.target.value })}
              placeholder="e.g. Bandra West, Mumbai or Koramangala"
              className="w-full rounded-xl bg-surface-container-high py-3.5 pl-11 pr-4 text-sm text-on-surface outline-none transition-all placeholder:text-outline/70 focus:bg-surface-container-highest focus:ring-1 focus:ring-primary-container/80"
            />
          </div>
          <p className="text-xs text-on-surface-variant">
            Supports specific neighborhoods, dining clusters, or major landmarks.
          </p>
        </div>

        {/* Budget */}
        <div className="flex flex-col gap-2.5">
          <label className="flex items-center gap-1.5 text-xs font-semibold text-on-surface">
            <span className="material-symbols-outlined text-[18px] text-secondary">
              payments
            </span>
            Budget
          </label>
          <div
            role="radiogroup"
            aria-label="Budget tiers"
            className="grid grid-cols-1 gap-2 rounded-xl bg-surface-container-lowest p-1 sm:grid-cols-3"
          >
            {BUDGET_OPTIONS.map((opt) => {
              const active = value.budget === opt.value;
              return (
                <button
                  key={opt.value}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  onClick={() => patch({ budget: opt.value as BudgetBand })}
                  className={`flex items-center justify-center gap-1 rounded-lg px-3 py-3 text-center text-xs font-semibold transition-all ${
                    active
                      ? "bg-surface-container-high text-on-surface shadow-sm ring-1 ring-primary/40"
                      : "text-on-surface-variant hover:bg-surface-container hover:text-on-surface"
                  }`}
                >
                  <span
                    className={`font-bold tracking-tight ${
                      active
                        ? "text-primary"
                        : opt.value === "high"
                          ? "text-secondary"
                          : "text-on-surface"
                    }`}
                  >
                    {opt.symbol}
                  </span>
                  <span>{opt.label}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Cuisines */}
        <div className="flex flex-col gap-2.5">
          <label className="flex items-center gap-1.5 text-xs font-semibold text-on-surface">
            <span className="material-symbols-outlined text-[18px] text-primary">
              restaurant_menu
            </span>
            Cuisine &amp; Culinary Profile
          </label>
          <div className="flex flex-wrap gap-2 pt-1" role="group">
            {CUISINE_OPTIONS.map((name) => {
              const selected = value.cuisines.includes(name);
              return (
                <button
                  key={name}
                  type="button"
                  onClick={() => toggleCuisine(name)}
                  className={`flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition-all ${
                    selected
                      ? "bg-primary-container text-on-primary-container shadow-sm"
                      : "bg-surface-container-high text-on-surface-variant hover:bg-surface-bright hover:text-on-surface"
                  }`}
                >
                  {selected && (
                    <span className="material-symbols-outlined text-[16px]">
                      check
                    </span>
                  )}
                  <span>{name}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Rating */}
        <div className="flex flex-col gap-3 rounded-xl bg-surface-container-lowest p-4">
          <div className="flex items-center justify-between">
            <label
              htmlFor="ratingSlider"
              className="flex items-center gap-1.5 text-xs font-semibold text-on-surface"
            >
              <span className="material-symbols-outlined text-[18px] text-secondary">
                grade
              </span>
              Rating
            </label>
            <span className="flex items-center gap-1 rounded-full bg-secondary/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-secondary">
              <span className="material-symbols-outlined fill text-[13px]">
                star
              </span>
              {Math.round(value.minRating)}+ {ratingLabel(value.minRating)}
            </span>
          </div>
          <div className="flex items-center gap-4 pt-1">
            <span className="text-[10px] font-bold text-outline">3</span>
            <input
              id="ratingSlider"
              type="range"
              min={3}
              max={5}
              step={1}
              value={Math.round(value.minRating)}
              onChange={(e) =>
                patch({ minRating: Number.parseInt(e.target.value, 10) })
              }
              className="taste-slider flex-1"
            />
            <span className="text-[10px] font-bold text-outline">5</span>
          </div>
        </div>

        {/* Atmosphere + limit */}
        <div className="grid gap-6 md:grid-cols-5">
          <div className="flex flex-col gap-2 md:col-span-3">
            <div className="flex items-center justify-between">
              <label
                htmlFor="contextNotes"
                className="flex items-center gap-1.5 text-xs font-semibold text-on-surface"
              >
                <span className="material-symbols-outlined text-[18px] text-tertiary">
                  chat_bubble
                </span>
                Atmosphere
              </label>
              <span className="text-[10px] font-bold text-on-surface-variant">
                {value.additionalPreferences.length}/200
              </span>
            </div>
            <textarea
              id="contextNotes"
              maxLength={200}
              rows={3}
              value={value.additionalPreferences}
              onChange={(e) =>
                patch({ additionalPreferences: e.target.value })
              }
              placeholder="e.g. family-friendly, good for groups, not too loud"
              className="w-full resize-none rounded-xl bg-surface-container-high p-3.5 text-sm text-on-surface outline-none transition-all placeholder:text-outline/70 focus:bg-surface-container-highest focus:ring-1 focus:ring-primary-container/80"
            />
          </div>
          <div className="flex flex-col gap-2 md:col-span-2">
            <label className="text-xs font-semibold text-on-surface">
              Number of results
            </label>
            <input
              type="range"
              min={1}
              max={10}
              step={1}
              value={value.limit}
              onChange={(e) => patch({ limit: Number(e.target.value) })}
              className="taste-slider mt-2"
            />
            <div className="mt-1 flex justify-between px-0.5 text-[10px] font-semibold text-outline">
              {Array.from({ length: 10 }, (_, i) => i + 1).map((n) => (
                <button
                  key={n}
                  type="button"
                  onClick={() => patch({ limit: n })}
                  className={`w-4 text-center transition-colors ${
                    value.limit === n
                      ? "text-primary"
                      : "hover:text-on-surface-variant"
                  }`}
                  aria-label={`Set results to ${n}`}
                >
                  {n}
                </button>
              ))}
            </div>
            <p className="text-sm font-semibold text-primary">
              Top {value.limit} recommendations
            </p>
          </div>
        </div>

        {/* Actions */}
        <div className="flex flex-col items-center justify-between gap-4 border-t border-surface-container-high pt-4 sm:flex-row">
          <div className="flex items-center gap-2 self-start text-xs font-semibold text-on-surface-variant sm:self-center">
            <span className="h-2 w-2 animate-pulse rounded-full bg-tertiary" />
            <span>
              Ready: {activeCount} criteria active in {locationShort}
            </span>
          </div>
          <div className="flex w-full items-center gap-3 sm:w-auto">
            <button
              type="button"
              onClick={onReset}
              disabled={loading}
              className="rounded-xl px-4 py-3 text-xs font-semibold text-on-surface-variant transition-all hover:bg-surface-container hover:text-on-surface disabled:opacity-50"
            >
              Reset
            </button>
            <button
              type="submit"
              disabled={loading || !value.location.trim() || value.cuisines.length === 0}
              className="group flex flex-1 items-center justify-center gap-2 rounded-xl bg-primary-container px-6 py-3.5 text-sm font-semibold text-on-primary-container shadow-lg transition-all hover:opacity-95 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50 sm:flex-initial"
            >
              <span>
                {loading ? "Ranking with AI…" : "Get recommendations"}
              </span>
              <span className="material-symbols-outlined text-lg transition-transform group-hover:translate-x-0.5">
                arrow_forward
              </span>
            </button>
          </div>
        </div>
      </form>
    </section>
  );
}
