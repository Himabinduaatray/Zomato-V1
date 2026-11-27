"use client";

import { useCallback, useEffect, useState } from "react";
import { fetchRecommendations } from "@/lib/api";
import { DEFAULT_PREFERENCES } from "@/lib/constants";
import {
  loadSavedPicks,
  removeSavedPick,
  upsertSavedPick,
} from "@/lib/savedPicks";
import type {
  NavTab,
  PreferenceFormState,
  RankedRecommendation,
  RecommendResponse,
  UiView,
} from "@/lib/types";
import { AiSummaryBanner } from "./AiSummaryBanner";
import { AppFooter } from "./AppFooter";
import { AppHeader } from "./AppHeader";
import { EmptyState } from "./EmptyState";
import { ErrorState } from "./ErrorState";
import { FilterSummaryBar } from "./FilterSummaryBar";
import { HowAiRanks } from "./HowAiRanks";
import { LoadingSkeleton } from "./LoadingSkeleton";
import { PreferenceForm } from "./PreferenceForm";
import { RecommendationCard } from "./RecommendationCard";
import { SavedPicks } from "./SavedPicks";

function navTabFromView(view: UiView): NavTab {
  if (view === "saved" || view === "how-ai-ranks") return view;
  return "discover";
}

export function TasteAiApp() {
  const [prefs, setPrefs] = useState<PreferenceFormState>(DEFAULT_PREFERENCES);
  const [view, setView] = useState<UiView>("discover");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<RecommendResponse | null>(null);
  const [submittedPrefs, setSubmittedPrefs] =
    useState<PreferenceFormState | null>(null);
  const [savedPicks, setSavedPicks] = useState<RankedRecommendation[]>([]);

  useEffect(() => {
    setSavedPicks(loadSavedPicks());
  }, []);

  // Always land at the top of the recommendations page (form scroll was mid-page).
  useEffect(() => {
    if (view !== "results") return;
    window.scrollTo({ top: 0, left: 0, behavior: "auto" });
  }, [view, loading, result]);

  const runRecommend = useCallback(async (nextPrefs: PreferenceFormState) => {
    if (!nextPrefs.location.trim()) {
      setError("Location is required.");
      return;
    }
    if (nextPrefs.cuisines.length === 0) {
      setError("Select at least one cuisine.");
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);
    setView("results");
    setSubmittedPrefs(nextPrefs);
    window.scrollTo({ top: 0, left: 0, behavior: "auto" });

    try {
      const data = await fetchRecommendations(nextPrefs);
      setResult(data);
    } catch (err) {
      setResult(null);
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setLoading(false);
      requestAnimationFrame(() => {
        window.scrollTo({ top: 0, left: 0, behavior: "auto" });
      });
    }
  }, []);

  function handleReset() {
    setPrefs(DEFAULT_PREFERENCES);
  }

  function handleRefine() {
    setView("discover");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function handleNavigate(tab: NavTab) {
    setView(tab === "discover" ? "discover" : tab);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function toggleSave(item: RankedRecommendation) {
    const exists = savedPicks.some((p) => p.id === item.id);
    setSavedPicks((prev) =>
      exists ? removeSavedPick(prev, item.id) : upsertSavedPick(prev, item),
    );
  }

  const activeTab = navTabFromView(view);
  const savedIds = new Set(savedPicks.map((p) => p.id));

  return (
    <div className="flex min-h-screen flex-col">
      <AppHeader
        locationHint={prefs.location}
        activeTab={activeTab}
        onNavigate={handleNavigate}
        savedCount={savedPicks.length}
      />

      <main className="w-full flex-1 pt-16">
        {view === "how-ai-ranks" && (
          <HowAiRanks onDiscover={() => handleNavigate("discover")} />
        )}

        {view === "saved" && (
          <SavedPicks
            items={savedPicks}
            onRemove={(id) =>
              setSavedPicks((prev) => removeSavedPick(prev, id))
            }
            onDiscover={() => {
              setView("discover");
              window.scrollTo({ top: 0, behavior: "smooth" });
            }}
          />
        )}

        {view === "discover" && (
          <div className="mx-auto max-w-content px-6 py-8">
            <div className="relative mx-auto w-full max-w-5xl">
              <div className="pointer-events-none absolute -top-12 left-1/2 -z-10 h-96 w-96 -translate-x-1/2 rounded-full bg-primary-container/10 blur-3xl" />
              <div className="pointer-events-none absolute right-12 top-48 -z-10 h-64 w-64 rounded-full bg-secondary/5 blur-2xl" />

              <header className="mx-auto max-w-2xl space-y-4 pb-10 pt-4 text-center">
                <div className="inline-flex items-center gap-2 rounded-full border border-surface-container-highest bg-surface-container-high px-3 py-1 shadow-sm">
                  <span className="material-symbols-outlined text-base text-primary">
                    auto_awesome
                  </span>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-primary">
                    Contextual Sensory Matching
                  </span>
                </div>
                <h1 className="font-display text-[32px] font-semibold leading-10 tracking-tight text-on-surface md:text-[38px] md:leading-[46px]">
                  Find dining{" "}
                  <em className="font-normal italic text-primary">
                    tailored to your taste
                  </em>
                  , curated by AI
                </h1>
                <p className="mx-auto max-w-xl text-sm leading-relaxed text-on-surface-variant">
                  Enter your city, cravings, and vibe. Our LLM ranks verified
                  local spots and explains every recommendation.
                </p>
              </header>

              <PreferenceForm
                value={prefs}
                onChange={(next) => {
                  setPrefs(next);
                  if (error) setError(null);
                }}
                onSubmit={() => void runRecommend(prefs)}
                onReset={handleReset}
                loading={loading}
              />

              {error && (
                <div className="mx-auto mt-6 max-w-3xl">
                  <ErrorState message={error} />
                </div>
              )}
            </div>
          </div>
        )}

        {view === "results" && (
          <div className="mx-auto flex w-full max-w-content flex-col gap-6 px-6 py-8">
            <div className="flex flex-col justify-between gap-4 pb-2 md:flex-row md:items-center">
              <div className="flex items-center gap-3">
                <span className="rounded bg-surface-container-high px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider text-primary">
                  Live Neural Query
                </span>
                <span className="text-xs text-on-surface-variant">
                  {loading
                    ? "Ranking in progress…"
                    : result
                      ? `${result.meta.total_matched || result.recommendations.length} spots in scope`
                      : "Awaiting response"}
                </span>
              </div>
            </div>

            {submittedPrefs && (
              <FilterSummaryBar
                prefs={submittedPrefs}
                matchCount={
                  result?.recommendations.length ??
                  result?.meta.total_matched ??
                  0
                }
                onRefine={handleRefine}
              />
            )}

            {loading && <LoadingSkeleton />}

            {!loading && error && (
              <div className="space-y-4">
                <ErrorState
                  message={error}
                  onRetry={() =>
                    submittedPrefs && void runRecommend(submittedPrefs)
                  }
                />
                <button
                  type="button"
                  onClick={handleRefine}
                  className="text-sm font-semibold text-primary hover:underline"
                >
                  ← Back to preferences
                </button>
              </div>
            )}

            {!loading && !error && result && submittedPrefs && (
              <>
                <AiSummaryBanner
                  summary={result.summary}
                  location={submittedPrefs.location}
                  meta={result.meta}
                />

                <div className="flex flex-col justify-between gap-3 pt-2 sm:flex-row sm:items-center">
                  <div>
                    <h1 className="font-display text-[32px] font-semibold tracking-tight text-on-surface">
                      Curated Recommendations
                    </h1>
                    <p className="text-sm text-on-surface-variant">
                      Ranked by preference fit, rating, and AI explanation
                      quality
                    </p>
                  </div>
                </div>

                {result.recommendations.length === 0 ? (
                  <EmptyState hints={result.hints} onRefine={handleRefine} />
                ) : (
                  <div className="flex flex-col gap-6">
                    {result.recommendations.map((item, index) => (
                      <RecommendationCard
                        key={`${item.id}-${item.rank}`}
                        item={item}
                        index={index}
                        saved={savedIds.has(item.id)}
                        onToggleSave={() => toggleSave(item)}
                      />
                    ))}
                  </div>
                )}
              </>
            )}
          </div>
        )}
      </main>

      <AppFooter />
    </div>
  );
}
