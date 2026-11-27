import type { RankedRecommendation } from "./types";

const STORAGE_KEY = "tasteai.savedPicks";

export function loadSavedPicks(): RankedRecommendation[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as RankedRecommendation[];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function saveSavedPicks(items: RankedRecommendation[]): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
}

export function upsertSavedPick(
  items: RankedRecommendation[],
  item: RankedRecommendation,
): RankedRecommendation[] {
  if (items.some((p) => p.id === item.id)) return items;
  const next = [item, ...items];
  saveSavedPicks(next);
  return next;
}

export function removeSavedPick(
  items: RankedRecommendation[],
  id: string,
): RankedRecommendation[] {
  const next = items.filter((p) => p.id !== id);
  saveSavedPicks(next);
  return next;
}
