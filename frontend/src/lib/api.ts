import { normalizeLocationForApi } from "./constants";
import type { PreferenceFormState, RecommendRequest, RecommendResponse } from "./types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ||
  "http://127.0.0.1:8000";

export function toRecommendPayload(
  prefs: PreferenceFormState,
): RecommendRequest {
  return {
    location: normalizeLocationForApi(prefs.location),
    budget: prefs.budget,
    cuisine: prefs.cuisines.join(", "),
    min_rating: prefs.minRating,
    additional_preferences: prefs.additionalPreferences.trim(),
    limit: prefs.limit,
  };
}

export async function fetchRecommendations(
  prefs: PreferenceFormState,
  signal?: AbortSignal,
): Promise<RecommendResponse> {
  const payload = toRecommendPayload(prefs);
  const response = await fetch(`${API_BASE}/recommend`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = body.detail ?? JSON.stringify(body);
    } catch {
      detail = await response.text();
    }
    throw new Error(
      typeof detail === "string" ? detail : `API ${response.status}`,
    );
  }

  return response.json() as Promise<RecommendResponse>;
}

export { API_BASE };
