export type BudgetBand = "low" | "medium" | "high";

export interface PreferenceFormState {
  location: string;
  budget: BudgetBand;
  cuisines: string[];
  minRating: number;
  additionalPreferences: string;
  limit: number;
}

export interface RecommendRequest {
  location: string;
  budget: BudgetBand;
  cuisine: string;
  min_rating: number;
  additional_preferences: string;
  limit: number;
}

export interface RankedRecommendation {
  rank: number;
  id: string;
  name: string;
  cuisine: string[];
  rating: number | null;
  estimated_cost: number | null;
  budget_band: string | null;
  location: string | null;
  explanation: string;
}

export interface RecommendMeta {
  candidates_considered: number;
  filters_applied: string[];
  total_matched: number;
  source: "llm" | "filter_fallback" | "empty";
  preference_hash: string;
  latency_ms: number;
  parse_repaired: boolean;
  stage_counts: Record<string, number>;
  model?: string | null;
  dropped_invalid_ids: string[];
}

export interface RecommendResponse {
  summary: string;
  recommendations: RankedRecommendation[];
  hints: string[];
  meta: RecommendMeta;
}

export type UiView = "discover" | "results" | "saved" | "how-ai-ranks";

export type NavTab = "discover" | "saved" | "how-ai-ranks";
