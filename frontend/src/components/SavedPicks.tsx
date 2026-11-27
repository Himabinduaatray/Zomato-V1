"use client";

import type { RankedRecommendation } from "@/lib/types";
import { RecommendationCard } from "./RecommendationCard";

interface SavedPicksProps {
  items: RankedRecommendation[];
  onRemove: (id: string) => void;
  onDiscover: () => void;
}

export function SavedPicks({ items, onRemove, onDiscover }: SavedPicksProps) {
  return (
    <div className="mx-auto max-w-content space-y-6 px-6 py-10">
      <header className="space-y-2">
        <p className="text-[10px] font-bold uppercase tracking-wider text-primary">
          Your collection
        </p>
        <h1 className="font-display text-[32px] font-semibold tracking-tight text-on-surface">
          Saved Picks
        </h1>
        <p className="text-sm text-on-surface-variant">
          Bookmarked restaurants from your TasteAI recommendations. Saved in
          this browser.
        </p>
      </header>

      {items.length === 0 ? (
        <div className="rounded-xl border border-stroke bg-surface-container-low px-6 py-12 text-center">
          <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-surface-container">
            <span className="material-symbols-outlined text-2xl text-on-surface-variant">
              bookmark
            </span>
          </div>
          <h3 className="text-lg font-semibold text-on-surface">No saved picks yet</h3>
          <p className="mx-auto mt-2 max-w-md text-sm text-on-surface-variant">
            Run Discover, then tap the bookmark on a recommendation card to save
            it here.
          </p>
          <button
            type="button"
            onClick={onDiscover}
            className="mt-6 rounded-xl bg-primary-container px-5 py-2.5 text-sm font-semibold text-on-primary-container shadow-sm transition-opacity hover:opacity-95"
          >
            Go to Discover
          </button>
        </div>
      ) : (
        <div className="flex flex-col gap-6">
          {items.map((item, index) => (
            <div key={item.id} className="relative">
              <RecommendationCard
                item={item}
                index={index}
                saved
                onToggleSave={() => onRemove(item.id)}
              />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
