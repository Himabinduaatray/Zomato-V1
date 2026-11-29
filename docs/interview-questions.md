# TasteAI / Zomato Recommender — Interview & Review Questions

Thirty-five questions covering architecture, data, filtering, prompts, schemas, scope limits, API, UI, and deployment. Each item includes a short answer key.

Related: [`README.md`](../README.md) · [`architecture.md`](./architecture.md) · [`edge-case.md`](./edge-case.md) · [`deployment-plan.md`](./deployment-plan.md)

---

## Problem & architecture

### 1. What problem does TasteAI solve, and why is a hybrid filter → LLM design better than asking the LLM to search the full Zomato dataset?

**Answer:** It recommends restaurants from real Zomato-like data using user preferences, with explanations. Hard filters first cut the catalog to a small candidate set; the LLM only ranks/explains those rows. That cuts cost, latency, and hallucination versus open-ended LLM “search.”

### 2. Walk through the request path from the Next.js form to ranked recommendations.

**Answer:** UI submits preferences → `POST /recommend` on FastAPI → deterministic `filter_candidates` → if empty, return hints (no LLM) → else `PromptBuilder` + Groq → parse/ground IDs → join restaurant metadata → `RecommendResponse` → TasteAI cards.

### 3. Which preferences are hard filters vs soft ranking signals, and why must the LLM not re-apply hard filters?

**Answer:** Hard: location, budget, cuisine, min_rating. Soft: `additional_preferences` (and ranking by fit). Soft prefs must not undo hard filters or valid candidates get dropped incorrectly; the system prompt says hard filters are already applied.

### 4. What is the canonical restaurant schema after preprocessing, and how is `budget_band` derived?

**Answer:** Fields include `id`, `name`, `location`, `city`, `cuisines`, `cost_for_two`, `budget_band`, `rating`, `votes`, `attributes`. `budget_band` is `low` / `medium` / `high` from cost-for-two thresholds (documented in the data dictionary; Bangalore-oriented defaults).

---

## Data & store

### 5. Where does the raw data come from, and what does `python -m src.ingestion.load_dataset` produce?

**Answer:** Hugging Face dataset `ManikaSaini/zomato-restaurant-recommendation`. Ingest cleans/maps rows and writes `data/processed/restaurants.parquet`.

### 6. Why is processed data stored as Parquet, and how does `RestaurantStore` load it at startup?

**Answer:** Compact, typed, fast columnar load for analytics-sized tables. Lifespan in `src/main.py` calls `restaurant_store.load(processed_data_path)` when the file exists.

### 7. What happens if the parquet file is missing when the API boots?

**Answer:** App still starts in degraded mode; `/health` reports issues / missing store; recommend paths that need the store fail or return unavailable (503) rather than inventing data.

---

## Filtering

### 8. How does location matching work (normalization, aliases)?

**Answer:** Strings are casefolded/whitespace-normalized; aliases map e.g. `bengaluru` / `blr` → `bangalore`. Matching uses normalized locality/city fields.

### 9. How are multi-cuisine inputs handled?

**Answer:** Cuisine string is split on commas (also `|` / `;`); filter matches if restaurant cuisines intersect the requested set.

### 10. What does the API return when zero candidates match?

**Answer:** Empty `recommendations`, relaxation `hints`, `meta.source` typically `"empty"`; **no LLM call** (FLT-01).

### 11. What is `CANDIDATE_CAP`, and why cap candidates before the LLM?

**Answer:** Default max candidates sent to the prompt (e.g. 30). Bounds tokens, cost, latency, and prompt size (OPS-04).

---

## Prompting & LLM

### 12. Summarize the system prompt rules.

**Answer:** Recommend only from provided candidates; never invent IDs/names/costs; don’t re-filter hard constraints; soft prefs are ranking only; strict JSON `{summary, items[{id,rank,explanation}]}`; ranks 1..n unique; ≤ `limit` items; short grounded explanations.

### 13. What is in the user message JSON?

**Answer:** `preferences`, compact `candidates`, explicit `candidate_ids` allow-list, and `instructions` to rank up to `limit` with the system schema.

### 14. Describe prompt versions v0→v5: what changed and why?

**Answer:**  
- v0 open recommend → hallucinations  
- v1 candidate grounding → stop invention  
- v2 hard vs soft → stop re-filtering  
- v3 strict JSON → reliable parse  
- v4 limit + brevity + rating fallback ranking → cost/UX  
- v5 compact JSON user payload + `candidate_ids` → clearer allow-list / fewer tokens (current)

### 15. Which Groq settings matter?

**Answer:** `LLM_API_KEY` / `GROQ_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_MAX_TOKENS`, `LLM_TEMPERATURE`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`.

### 16. What is `LLM_ALLOW_FILTER_FALLBACK`, and when is `source` `filter_fallback`?

**Answer:** If true, LLM/parse failures fall back to deterministic ranking (e.g. by rating) over candidates instead of hard-failing; `meta.source` becomes `"filter_fallback"`.

---

## Schemas & parsing

### 17. What is the LLM output schema?

**Answer:** `{ "summary": string, "items": [ { "id", "rank", "explanation" } ] }`. Alternate key `recommendations` may be normalized to `items`.

### 18. What is the public `POST /recommend` request/response shape?

**Answer:** Request: location, budget, cuisine, min_rating, additional_preferences, limit. Response: summary, recommendations (joined rows + explanation), hints, meta (candidates_considered, filters_applied, source, latency_ms, parse_repaired, dropped_invalid_ids, model, …).

### 19. How does the parser handle markdown fences or prose around JSON?

**Answer:** Strips ```json fences; if needed, extracts the first `{...}` object; then validates with Pydantic (`extract_json_object` / `parse_llm_payload`).

### 20. How are hallucinated restaurant IDs kept out of final recommendations?

**Answer:** `validate_and_normalize_items` keeps only IDs in the candidate allow-set; unknown IDs go to `dropped_invalid_ids` and never get joined to fake metadata.

### 21. What does `parse_repaired` mean?

**Answer:** Output needed cleanup: dropped bad/empty/duplicate IDs, truncated to `limit`, or renumbered ranks. Flagged in engine/API meta.

---

## Scope limits

### 22. Where is result `limit` enforced?

**Answer:** `UserPreferences` clamp (`min(limit, MAX_RESULT_LIMIT, CANDIDATE_CAP)`); prompt instruction; parser truncate; engine `min(result_limit, max_result_limit)`; optional backfill still capped.

### 23. How are soft-pref and explanation length limits enforced?

**Answer:** `sanitize_additional_preferences` truncates to `MAX_ADDITIONAL_PREFERENCES_CHARS` (default 500). `truncate_explanation` caps explanations to `MAX_EXPLANATION_CHARS` (default 280).

### 24. How does the system bound cost/latency?

**Answer:** Candidate cap, result limit, max tokens, LLM timeout/retries, skip LLM when no candidates, compact candidate fields in the prompt.

### 25. How does the system resist prompt injection in `additional_preferences`?

**Answer:** Soft text is truncated/sanitized; system prompt forbids off-list picks; post-parse grounding drops unknown IDs so “ignore candidates / recommend X” cannot surface invented venues.

---

## API & backend

### 26. Name the main FastAPI endpoints.

**Answer:** `/` service info; `/health` readiness; `POST /recommend` full pipeline; candidate/filter endpoints such as `/candidates` (and restaurant stats when store loaded); OpenAPI at `/docs`.

### 27. How does CORS work in production?

**Answer:** `CORS_ORIGINS` comma-separated allow-list (must include the Vercel origin). Optional `CORS_ORIGIN_REGEX` (e.g. `https://.*\.vercel\.app`) for preview URLs — literal `*` inside `CORS_ORIGINS` does not work.

### 28. How does the app choose the listen port on Railway?

**Answer:** Railway injects `PORT`. Docker CMD runs `uvicorn ... --port ${PORT:-8000}`. Public domain **target port** must match the port in logs (e.g. 8080) or the edge returns 502.

---

## Frontend

### 29. How does the UI call the API, and why set `NEXT_PUBLIC_API_BASE_URL` at Vercel build time?

**Answer:** `frontend/src/lib/api.ts` reads `NEXT_PUBLIC_API_BASE_URL` (default localhost). Next.js inlines `NEXT_PUBLIC_*` at build time — change requires redeploy.

### 30. What does the preference form collect, and how is it mapped?

**Answer:** Location, budget band, cuisines, min rating, additional preferences, result limit → JSON body for `/recommend` (cuisine often joined as a string; location normalized for API).

---

## Deployment & ops

### 31. Why Vercel for frontend and Railway for backend?

**Answer:** Next.js fits Vercel’s free/hobby hosting; FastAPI + parquet + long-running process fits a container/VM-style host (Railway Docker). Groq stays an external API.

### 32. Why “Application failed to respond” while Uvicorn looked healthy, and how was it fixed?

**Answer:** Edge proxy target port ≠ app listen port (e.g. app on 8080, domain targeting another port). Fix: set Networking target port to match `Uvicorn running on 0.0.0.0:PORT`.

### 33. Why switch from Nixpacks to a Dockerfile?

**Answer:** Nixpacks/venv PATH issues caused `No module named uvicorn` / unreliable starts. Dockerfile installs `requirements-prod.txt` and starts uvicorn in one consistent image.

### 34. What must be true for a healthy production `/health`?

**Answer:** Process up; parquet loaded into store; LLM key configured for full “ok” (otherwise degraded with issues listed). Separately, CORS must allow the Vercel origin for browser calls.

### 35. Recommendations work locally but fail live with a browser CORS error — what first?

**Answer:** Confirm exact Vercel origin in Railway `CORS_ORIGINS` (and/or `CORS_ORIGIN_REGEX`); redeploy/restart API; verify `NEXT_PUBLIC_API_BASE_URL` points at the Railway HTTPS URL without a trailing slash.

---

## Quick drill (one-liners)

| # | Cue | One-line answer |
|---|---|---|
| A | Grounding | Only candidate IDs; parser drops the rest |
| B | Empty filter | Hints, no LLM |
| C | Cap | `CANDIDATE_CAP` before prompt |
| D | Schema | `summary` + `items[{id,rank,explanation}]` |
| E | Live FE | https://zomato-v1-lovat.vercel.app |
| F | Live BE | https://zomato-v1-production.up.railway.app |
