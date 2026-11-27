import type { BudgetBand, PreferenceFormState } from "./types";

export const CUISINE_OPTIONS = [
  "Italian",
  "North Indian",
  "Chinese",
  "South Indian",
  "Continental",
  "Cafe",
  "Mediterranean",
  "Mexican",
  "Thai",
  "Japanese",
  "Asian",
  "Biryani",
] as const;

export const BUDGET_OPTIONS: {
  value: BudgetBand;
  symbol: string;
  label: string;
}[] = [
  { value: "low", symbol: "₹", label: "Modest (< ₹600)" },
  { value: "medium", symbol: "₹₹", label: "Balanced (₹600–1,500)" },
  { value: "high", symbol: "₹₹₹", label: "Fine Dining (₹1,500+)" },
];

export const DEFAULT_PREFERENCES: PreferenceFormState = {
  location: "Indiranagar",
  budget: "medium",
  cuisines: ["Italian", "North Indian"],
  minRating: 4,
  additionalPreferences: "family-friendly, good for groups, not too loud",
  limit: 5,
};

/** Normalize Stitch-style "City — Locality" into a filterable locality/city. */
export function normalizeLocationForApi(raw: string): string {
  const trimmed = raw.trim();
  if (!trimmed) return trimmed;
  const parts = trimmed.split(/\s*[—–-]\s*/);
  if (parts.length >= 2) {
    const locality = parts[parts.length - 1]?.trim();
    if (locality) return locality;
  }
  return trimmed;
}

export const BUDGET_LABELS: Record<BudgetBand, string> = {
  low: "Modest (< ₹600)",
  medium: "Balanced (₹600–1,500)",
  high: "Fine Dining (₹1,500+)",
};

export function ratingLabel(value: number): string {
  if (value >= 4.5) return "Exceptional";
  if (value >= 4.0) return "Highly Rated";
  if (value >= 3.5) return "Good Standard";
  return "Acceptable";
}

export function formatCost(value: number | null | undefined): string {
  if (value == null || Number.isNaN(Number(value))) return "—";
  return `₹${Math.round(Number(value)).toLocaleString("en-IN")} for two`;
}

export function formatRating(value: number | null | undefined): string {
  if (value == null || Number.isNaN(Number(value))) return "—";
  return Number(value).toFixed(1);
}

/** Deterministic food image placeholders by restaurant id / name. */
const FOOD_IMAGES = [
  "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?w=800&q=80",
  "https://images.unsplash.com/photo-1559339352-11d035aa65de?w=800&q=80",
  "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?w=800&q=80",
  "https://images.unsplash.com/photo-1555396273-367ea4eb4db5?w=800&q=80",
  "https://images.unsplash.com/photo-1466978913421-dad2ebd01d17?w=800&q=80",
  "https://images.unsplash.com/photo-1552566626-52f8b828add9?w=800&q=80",
];

export function restaurantImage(seed: string): string {
  let hash = 0;
  for (let i = 0; i < seed.length; i += 1) {
    hash = (hash + seed.charCodeAt(i) * (i + 1)) % FOOD_IMAGES.length;
  }
  return FOOD_IMAGES[hash] ?? FOOD_IMAGES[0];
}
