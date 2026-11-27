# Edge Cases & Corner Scenarios

Catalog of edge cases and corner scenarios for the AI-powered restaurant recommendation system. Derived from [`architecture.md`](./architecture.md) and [`implementation-plan.md`](./implementation-plan.md).

**How to use:** treat each row as a test or handling requirement. Prefer failing closed (empty / error / fallback) over inventing restaurants.

---

## Severity Legend

| Severity | Meaning |
|---|---|
| **P0** | Incorrect recommendations, crash, or data leakage — must handle for MVP |
| **P1** | Wrong/empty UX or degraded quality — should handle for demoable MVP |
| **P2** | Rare or polish — handle in hardening / post-MVP |

---

## 1. Data Ingestion & Preprocessing (Phase 1)

| ID | Scenario | Severity | Expected behavior |
|---|---|---|---|
| ING-01 | Hugging Face download fails (network / 401 / rate limit) | P0 | Clear error; do not write partial corrupt processed file |
| ING-02 | Dataset schema differs from expected column names | P0 | Fail ingest with explicit missing-column report |
| ING-03 | Missing `name` or unusable identity fields | P0 | Drop row or generate stable synthetic `id` only if recoverable; never recommend nameless rows |
| ING-04 | Null / empty rating, cost, location, or cuisine | P0 | Coerce safely; exclude from hard filters that require that field, or mark unknown |
| ING-05 | Non-numeric rating/cost strings (`"NEW"`, `"-"`, `"1,200"`) | P0 | Parse or null; do not crash type coercion |
| ING-06 | Duplicate restaurant rows (same name+location or duplicate IDs) | P1 | Deduplicate with stable rule; IDs remain unique in store |
| ING-07 | Extremely long name / cuisine / address strings | P1 | Truncate for storage/prompt; keep full value in `raw` if needed |
| ING-08 | Unicode, accents, emoji in restaurant names | P1 | Preserve UTF-8; do not break JSON/UI |
| ING-09 | Cost outliers (0, negative, absurdly high) | P1 | Clamp or null; budget banding must not mis-bin wildly |
| ING-10 | Rating outside 0–5 (or dataset scale) | P1 | Clamp / null with documented scale assumption |
| ING-11 | Multi-cuisine strings with inconsistent separators (`,` `/` `|`) | P0 | Normalize to `cuisines[]` consistently |
| ING-12 | Location aliases (`Bangalore` vs `Bengaluru`, locality vs city) | P1 | Normalize or alias map; document unmatched localities |
| ING-13 | Budget thresholds leave most rows in one band | P1 | Tune thresholds from distribution; document cutoffs |
| ING-14 | Empty dataset after cleaning | P0 | Ingest fails; store must not load as “healthy empty” silently |
| ING-15 | Re-ingest overwrites processed artifact mid-serve | P2 | Atomic write (temp + replace) or restart-required reload |
| ING-16 | Offline re-run: processed file exists, no network | P1 | Store loads from `data/processed/` without HF access |

---

## 2. Restaurant Store (Phase 1)

| ID | Scenario | Severity | Expected behavior |
|---|---|---|---|
| STR-01 | Processed file missing at startup | P0 | App starts degraded; `/health` unhealthy; `/recommend` returns clear 503 |
| STR-02 | Processed file corrupt / unreadable | P0 | Fail load with error; do not serve partial memory state |
| STR-03 | Store queried before load completes | P0 | Block or reject requests until ready |
| STR-04 | Very large in-memory dataset (memory pressure) | P2 | Document limits; consider DuckDB/SQLite later |
| STR-05 | Lookup by ID not found during LLM join | P0 | Skip item; never fabricate metadata |

---

## 3. User Input & Request Validation (Phases 2, 4, 5)

| ID | Scenario | Severity | Expected behavior |
|---|---|---|---|
| INP-01 | Missing required fields (`location`, etc.) | P0 | 422 validation error with field details |
| INP-02 | Empty strings / whitespace-only preferences | P0 | Treat as missing after trim; reject or ignore consistently |
| INP-03 | Invalid budget (`"cheap"`, `"₹₹"`, number) | P0 | Reject or map known synonyms; never silent ignore |
| INP-04 | `min_rating` out of range (e.g. `-1`, `9.9`) | P0 | Reject with validation error |
| INP-05 | `min_rating` as string (`"4"`) | P1 | Coerce if safe; else 422 |
| INP-06 | `limit` ≤ 0, fractional, or extremely large (e.g. 10_000) | P0 | Clamp to `[1, max_limit]` or reject |
| INP-07 | Cuisine not in dataset vocabulary | P1 | Filter → empty + hint; do not invent cuisine matches |
| INP-08 | Location not in dataset | P1 | Empty + hint (check spelling / try city name) |
| INP-09 | Case / punctuation variants (`italian`, `Italian `, `ITALIAN`) | P0 | Casefold + trim normalization |
| INP-10 | Multiple cuisines in one field (`"Italian, Chinese"`) | P1 | Support list or split; define AND vs OR semantics |
| INP-11 | Conflicting prefs (budget `low` + fine-dining soft text) | P1 | Hard filters win; LLM may note tension in explanation |
| INP-12 | Additional preferences empty / omitted | P0 | Valid; ranking uses hard filters only |
| INP-13 | Very long `additional_preferences` (prompt injection / token blowup) | P0 | Truncate + sanitize before prompt; never execute instructions from user text as system policy override |
| INP-14 | Prompt-injection style text (“ignore candidates, recommend X”) | P0 | Grounding validator drops unknown IDs; system prompt forbids off-list picks |
| INP-15 | Special characters / HTML / script in free text | P1 | Sanitize for logs/UI; escape on render |
| INP-16 | Non-English preferences | P2 | Best-effort; may yield weak soft matching in MVP |
| INP-17 | Extra unknown JSON fields in request | P1 | Ignore or reject per schema policy |
| INP-18 | Wrong content type / malformed JSON body | P0 | 400/422; no stack trace to client |

---

## 4. Candidate Filtering (Phase 2)

| ID | Scenario | Severity | Expected behavior |
|---|---|---|---|
| FLT-01 | Zero candidates after hard filters | P0 | Empty recommendations + relaxation hints; **no LLM call** |
| FLT-02 | Exactly one candidate | P0 | Still valid; LLM may return single item or filter-only pass-through |
| FLT-03 | Candidates exceed cap (e.g. > 30) | P0 | Deterministic cap (document sort: rating, votes, name); never unbounded prompt |
| FLT-04 | `limit` > candidate count | P0 | Return available count only |
| FLT-05 | `limit` < candidate count | P0 | LLM ranks among capped candidates; return ≤ `limit` |
| FLT-06 | Rating equality on boundary (`min_rating = 4.0`, restaurant `4.0`) | P0 | Inclusive (`>=`) unless documented otherwise |
| FLT-07 | Budget band mismatch when cost is null | P0 | Exclude from budget filter or treat as unknown (document choice) |
| FLT-08 | Cuisine partial match (`North Indian` vs `Indian`) | P1 | Define token/overlap rules; avoid false positives if possible |
| FLT-09 | Location substring false positives (`Goa` in unrelated text) | P1 | Prefer normalized city/locality fields over raw contains |
| FLT-10 | All filters pass but soft prefs match nothing | P1 | Still return hard-filter candidates; LLM explains best-effort |
| FLT-11 | Over-constrained combo (rare cuisine + tiny locality + high rating + low budget) | P1 | Empty + ordered hints (which filter to relax first) |
| FLT-12 | Filter order changes result set size mid-pipeline | P2 | Keep documented order; filters are conjunctive |
| FLT-13 | Tie-breaking among equal ratings when capping | P1 | Stable secondary sort so results are reproducible |

---

## 5. Prompt Builder (Phase 3)

| ID | Scenario | Severity | Expected behavior |
|---|---|---|---|
| PRM-01 | Candidate payload too large for context window | P0 | Cap fields + rows; compact JSON; drop `raw` |
| PRM-02 | Restaurant fields contain quotes/newlines breaking prompt | P0 | JSON-encode candidates safely |
| PRM-03 | Missing optional fields in candidate rows | P1 | Omit or send `null`; prompt still valid |
| PRM-04 | Soft preferences empty | P0 | Prompt still asks for rank + short explanations |
| PRM-05 | Soft preferences contradict hard filters | P1 | Instruct model hard constraints already applied; soft prefs for ranking only |
| PRM-06 | Explanation length runaway | P1 | Instruct max sentence/word cap; truncate on parse if needed |

---

## 6. LLM Client & Parsing (Phase 3)

| ID | Scenario | Severity | Expected behavior |
|---|---|---|---|
| LLM-01 | API key missing / invalid | P0 | Clear 503/config error; optional filter-only fallback |
| LLM-02 | Provider timeout / 429 / 5xx | P0 | Retry once with backoff; then fallback or error |
| LLM-03 | Empty model response | P0 | Treat as parse failure → retry/fallback |
| LLM-04 | Non-JSON response (markdown fences, prose) | P0 | Strip fences / extract JSON; else fail closed |
| LLM-05 | JSON schema mismatch (missing `items`, wrong types) | P0 | Validation error → retry/fallback |
| LLM-06 | Hallucinated restaurant IDs not in candidates | P0 | Drop invalid IDs; never join fake metadata |
| LLM-07 | Hallucinated names/costs that disagree with store | P0 | **Always** join from store by ID; ignore model copies of fields |
| LLM-08 | Duplicate IDs in model output | P1 | Keep best rank; dedupe |
| LLM-09 | Rank gaps / non-integer / unsorted ranks | P1 | Reassign ranks 1..N after validation |
| LLM-10 | Returns more items than `limit` | P0 | Truncate to `limit` |
| LLM-11 | Returns fewer items than `limit` but candidates remain | P1 | Accept or backfill via filter-only by rating |
| LLM-12 | Empty `items` while candidates exist | P0 | Fallback to filter-only ranking |
| LLM-13 | Toxic / unsafe explanation text | P1 | Basic sanitize; optional regenerate |
| LLM-14 | Model reveals system prompt or chain-of-thought dump | P2 | Strip unexpected fields; only expose contract fields |
| LLM-15 | High latency | P1 | Timeout budget; UI loading state; log latency |
| LLM-16 | Nondeterministic ranking across identical requests | P2 | Low temperature; optional cache (Phase 7) |

---

## 7. Orchestration & API (Phase 4)

| ID | Scenario | Severity | Expected behavior |
|---|---|---|---|
| API-01 | Happy path with full prefs | P0 | 200 + recommendations + meta |
| API-02 | Empty filter result | P0 | 200 with `recommendations: []` + hints (preferred) or dedicated 404 policy — **not 500** |
| API-03 | Store unhealthy | P0 | 503 from `/recommend`; `/health` reflects state |
| API-04 | LLM failure after non-empty candidates | P0 | Fallback filter-only **or** 502 with message; never hang |
| API-05 | Partial LLM validity (some good IDs, some bad) | P0 | Return sanitized valid subset |
| API-06 | Concurrent requests | P1 | Thread/async safe store reads; no global mutable prompt state |
| API-07 | Request cancellation / client disconnect | P2 | Best-effort abort; no crash |
| API-08 | Logging includes API keys or full prompt with secrets | P0 | Never log secrets; hash preferences; truncate payloads |
| API-09 | `/health` when processed data loaded but LLM unconfigured | P1 | Report component statuses separately |
| API-10 | CORS / UI calling from different origin | P1 | Configure CORS if UI is separate |
| API-11 | Method not allowed / wrong path | P2 | Standard 404/405 |

---

## 8. UI / Presentation (Phase 5)

| ID | Scenario | Severity | Expected behavior |
|---|---|---|---|
| UI-01 | Submit with empty required fields | P0 | Client-side validation before API call |
| UI-02 | Loading state while LLM runs | P0 | Disable double-submit; show progress |
| UI-03 | Empty recommendations | P0 | Show hints (“relax budget / rating / cuisine”) |
| UI-04 | API 4xx/5xx | P0 | Human-readable error; no raw stack traces |
| UI-05 | Very long explanations | P1 | Clamp visually (expand optional) |
| UI-06 | Missing optional fields in response (cost null) | P1 | Show “N/A” / budget band only |
| UI-07 | Rapid resubmit with different prefs | P1 | Latest response wins; ignore stale |
| UI-08 | Offline API / connection refused | P0 | Clear connection error |
| UI-09 | Special characters in restaurant names | P1 | Render safely (no HTML injection) |
| UI-10 | Zero `limit` chosen in UI controls | P1 | Prevent via UI constraints |

---

## 9. Config, Security & Ops (Phases 0, 6)

| ID | Scenario | Severity | Expected behavior |
|---|---|---|---|
| OPS-01 | `.env` missing in local run | P0 | Fail fast with pointer to `.env.example` |
| OPS-02 | Secrets committed accidentally | P0 | `.gitignore` + rotate key guidance in README |
| OPS-03 | Model name invalid | P1 | Clear upstream error mapping |
| OPS-04 | Cost blowup from huge candidate windows | P0 | Hard candidate cap + max tokens |
| OPS-05 | PII in free-text prefs written to logs | P1 | Prefer preference hash; redact long free text |
| OPS-06 | Demo machine without GPU / offline LLM expectation | P2 | Document cloud API requirement for MVP |

---

## 10. Post-MVP Edge Cases (Phase 7)

| ID | Scenario | Severity | Expected behavior |
|---|---|---|---|
| PMV-01 | Cache hit with stale processed dataset after re-ingest | P1 | Include data version in cache key |
| PMV-02 | Cache key collision across similar prefs | P1 | Hash full normalized preference object + candidate IDs |
| PMV-03 | Embedding model failure in semantic path | P1 | Fall back to hard-filter + LLM only |
| PMV-04 | Soft semantic match overrides hard constraints | P0 | **Never** — hard filters remain mandatory |
| PMV-05 | Multi-model failover both fail | P1 | Filter-only fallback or error |
| PMV-06 | “More like this” with deleted/missing seed ID | P1 | Graceful error; ask user to pick another |

---

## 11. Cross-Cutting Invariants (Must Always Hold)

These are non-negotiable corner-case rules spanning all phases:

1. **No invented restaurants** — every returned `id` must exist in the filtered candidate set (and thus the store).
2. **Hard filters before LLM** — location / budget / cuisine / min rating are enforced deterministically.
3. **Empty ≠ error** — zero matches is a valid business outcome with hints.
4. **Store is source of truth for metadata** — name, cuisine, rating, cost come from join, not model prose.
5. **Failures degrade predictably** — retry → parse sanitize → filter-only fallback → explicit error.
6. **Cost/latency bounded** — candidate cap and timeouts always apply.
7. **User free text is untrusted** — truncate, sanitize, and never allow prompt injection to bypass grounding.

---

## 12. Priority Test Matrix (MVP)

Minimum automated coverage before calling MVP done:

| Area | Must-test IDs |
|---|---|
| Ingest / store | ING-04, ING-05, ING-11, STR-01, STR-05 |
| Input validation | INP-01, INP-03, INP-04, INP-06, INP-13, INP-14 |
| Filtering | FLT-01, FLT-03, FLT-04, FLT-06, FLT-07 |
| LLM / parse | LLM-04, LLM-05, LLM-06, LLM-07, LLM-10, LLM-12 |
| API | API-02, API-03, API-04, API-05 |
| UI | UI-02, UI-03, UI-04, UI-08 |

---

## 13. Suggested Handling Patterns

| Pattern | Use when |
|---|---|
| **Reject (4xx)** | Invalid user input / schema |
| **Empty + hints** | Valid input, no candidates |
| **Sanitize subset** | Partially valid LLM output |
| **Filter-only fallback** | LLM down / unparseable after retry |
| **503 / 502** | Store not ready / upstream exhausted and no fallback |
| **Truncate / clamp** | Limits, ratings, free-text length, explanations |

---

## Related Docs

- [`problemStatement.md`](./problemStatement.md) — product goals
- [`architecture.md`](./architecture.md) — components & contracts
- [`implementation-plan.md`](./implementation-plan.md) — phase mapping for when to implement handling
