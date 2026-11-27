# Implementation Plan — AI-Powered Restaurant Recommendation System

Phase-wise plan to build the system described in [`problemStatement.md`](./problemStatement.md) and [`architecture.md`](./architecture.md).

**Stack assumption (MVP):** Python, FastAPI, Pandas/Hugging Face `datasets`, **Groq** (OpenAI-compatible LLM client), Streamlit (or Gradio) UI.

---

## Phase Overview

| Phase | Name | Goal | Depends on |
|---|---|---|---|
| 0 | Project bootstrap | Runnable repo skeleton + config | — |
| 1 | Data ingestion & store | Clean restaurant dataset ready for queries | 0 |
| 2 | Candidate filtering | Deterministic preference → candidate list | 1 |
| 3 | LLM recommendation engine | Rank + explain grounded candidates | 2 |
| 4 | API / orchestration | End-to-end `POST /recommend` | 2, 3 |
| 5 | UI | Collect preferences and show results | 4 |
| 6 | Hardening & polish | Tests, empty states, observability, docs | 4, 5 |
| 7 | Post-MVP enhancements | Cache, semantics, evaluation (optional) | 6 |

```mermaid
flowchart LR
    P0[Phase 0 Bootstrap] --> P1[Phase 1 Ingestion]
    P1 --> P2[Phase 2 Filtering]
    P2 --> P3[Phase 3 LLM Engine]
    P2 --> P4[Phase 4 API]
    P3 --> P4
    P4 --> P5[Phase 5 UI]
    P4 --> P6[Phase 6 Hardening]
    P5 --> P6
    P6 --> P7[Phase 7 Post-MVP]
```

---

## Phase 0 — Project Bootstrap

**Goal:** Create a runnable project skeleton with dependencies, config, and folder layout.

### Tasks

- [ ] Initialize Python project (`pyproject.toml` or `requirements.txt`)
- [ ] Create directory layout per architecture (`src/`, `data/`, `tests/`, `docs/`)
- [ ] Add `.env.example` for LLM API key and model name
- [ ] Add settings loader (e.g. pydantic-settings) — never commit secrets
- [ ] Add basic `README.md` with setup commands
- [ ] Add `.gitignore` (`.env`, `data/raw/`, `__pycache__/`, etc.)

### Deliverables

- Installable / runnable empty app entrypoint (`src/main.py` or equivalent)
- Documented local setup steps

### Exit criteria

- `pip install -r requirements.txt` (or equivalent) succeeds
- App starts without dataset/LLM and fails gracefully if misconfigured

---

## Phase 1 — Data Ingestion & Restaurant Store

**Goal:** Load the Hugging Face Zomato dataset, preprocess into the canonical schema, and expose an in-memory store.

### Tasks

- [ ] Load [ManikaSaini/zomato-restaurant-recommendation](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation)
- [ ] Inspect raw columns; map to canonical fields (`id`, `name`, `location`, `cuisines`, `cost_for_two`, `rating`, …)
- [ ] Clean nulls, coerce types, normalize location/cuisine strings
- [ ] Derive `budget_band` (`low` / `medium` / `high`) from cost distribution or fixed thresholds
- [ ] Persist processed artifact under `data/processed/` (CSV/Parquet/JSON)
- [ ] Implement `RestaurantStore` that loads processed data at startup
- [ ] Add a one-off ingest script or CLI (`python -m src.ingestion.load_dataset`)

### Deliverables

- `data/processed/restaurants.*`
- `src/ingestion/` + `src/store/restaurant_store.py`
- Brief data dictionary note (column meanings / assumptions)

### Exit criteria

- Store can return restaurant count and sample records
- Schema matches architecture §4.1
- Ingest is reproducible from a clean checkout

### Suggested tests

- Preprocess produces required columns
- Budget banding covers expected ranges
- Store loads processed file without network

---

## Phase 2 — Candidate Filtering

**Goal:** Given user preferences, return a capped list of restaurants that satisfy hard constraints.

### Tasks

- [ ] Define preference model (`location`, `budget`, `cuisine`, `min_rating`, `additional_preferences`, `limit`)
- [ ] Implement filter pipeline:
  1. Location match
  2. Minimum rating
  3. Budget band / cost
  4. Cuisine overlap
- [ ] Cap candidates (e.g. 10–30) before LLM
- [ ] Empty-result path with suggested filter relaxations
- [ ] Optional: light soft-preference keyword pre-score (can wait for Phase 7)

### Deliverables

- `src/filtering/candidate_filter.py`
- Unit tests for each hard filter and combinations

### Exit criteria

- Filter returns only restaurants matching hard constraints
- Zero-match case returns empty list + hints (no invented rows)
- Candidate count never exceeds configured cap

### Suggested tests

- Exact location / cuisine / rating / budget cases
- Case-insensitive matching
- Cap behavior when many matches exist
- Empty result hints

---

## Phase 3 — LLM Recommendation Engine

**Goal:** Build grounded prompts and parse ranked recommendations with explanations.

**Provider:** Groq (`LLM_BASE_URL=https://api.groq.com/openai/v1`, default `LLM_MODEL=openai/gpt-oss-20b`). Set `LLM_API_KEY` or `GROQ_API_KEY`.

### Tasks

- [x] Implement `PromptBuilder` (system role + preferences + compact candidate JSON + output schema)
- [x] Implement LLM client (OpenAI-compatible Groq); configure model via env
- [x] Enforce grounding: model may only return IDs from the candidate list
- [x] Parse structured JSON (`summary` + ranked `items`)
- [x] Validate IDs against candidates; drop/repair invalid entries
- [x] Join LLM ranks with store metadata (name, cuisine, rating, cost)
- [x] Handle failures: retry once, then optional filter-only fallback ranking

### Deliverables

- `src/llm/prompt_builder.py`
- `src/llm/client.py`
- `src/llm/parser.py`, `src/llm/engine.py`, `src/llm/models.py`
- Sample prompt fixture for tests (`tests/fixtures/sample_prompt_messages.json`)

### Exit criteria

- Given fixed preferences + candidates, returns ranked list with explanations
- No recommendation references a restaurant outside the candidate set
- Malformed LLM output is handled without crashing

### Suggested tests

- [x] Prompt contains all candidate IDs and user preferences
- [x] JSON parser accepts valid payload / rejects invalid
- [x] ID validation strips unknown restaurants
- [x] Fallback path works when LLM is unavailable (mock)

---

## Phase 4 — API / Orchestration Layer

**Goal:** Expose a single recommendation endpoint that runs the full pipeline.

### Tasks

- [x] Define request/response schemas (architecture §6)
- [x] Implement orchestrator:
  validate → filter → prompt → LLM → parse → join → respond
- [x] Add `POST /recommend`
- [x] Add health endpoint (`GET /health`) including store loaded status
- [x] Return useful HTTP errors for validation / empty / upstream LLM failures
- [x] Log preference hash, candidate count, latency, parse failures (no secrets)

### Deliverables

- `src/api/schemas.py`, `src/api/routes.py`, `src/api/orchestrator.py`, `src/api/deps.py`
- Runnable FastAPI app

### Exit criteria

- Curl/Postman call returns top-N recommendations in the agreed JSON shape
- Empty filter results return a clear empty response (not 500)
- OpenAPI docs available (`/docs`)

### Manual check

```bash
curl -X POST http://localhost:8000/recommend \
  -H 'Content-Type: application/json' \
  -d '{
    "location": "Bangalore",
    "budget": "medium",
    "cuisine": "Italian",
    "min_rating": 4.0,
    "additional_preferences": "family-friendly",
    "limit": 5
  }'
```

---

## Phase 5 — Presentation Layer (UI)

**Goal:** Simple user-facing form that calls the API and displays recommendations.

### Tasks

- [x] Build preference form (location, budget, cuisine, min rating, additional preferences)
- [x] Call `POST /recommend` and handle loading / error / empty states
- [x] Render results: name, cuisine, rating, cost, explanation (+ optional summary)
- [x] Keep UI minimal and readable (no unnecessary chrome)

### Deliverables

- Streamlit app under `src/ui/app.py`
- Run instructions in README

### Exit criteria

- User can submit preferences and see ranked recommendations end-to-end
- Empty and error states are understandable
- Display fields match problem statement output requirements

---

## Phase 6 — Hardening & Polish

**Goal:** Make the MVP reliable, testable, and demo-ready.

### Tasks

- [ ] Expand unit tests for ingest, filter, prompt, parse, API
- [ ] Add integration test with mocked LLM
- [ ] Improve location/cuisine normalization (aliases, punctuation, casing)
- [ ] Tighten empty-state UX (“try relaxing budget/rating”)
- [ ] Confirm `.env.example` and README cover setup, ingest, API, UI
- [ ] Smoke-test full demo path before sharing

### Deliverables

- Passing test suite
- Updated README (architecture links, phases complete for MVP)
- Demo script / sample queries

### Exit criteria (MVP done)

- Hard constraints enforced before LLM
- Recommendations are explainable and tied to real dataset rows
- End-to-end path is observable and testable
- Components can be developed/tested independently

---

## Phase 7 — Post-MVP Enhancements (Optional)

Aligned with architecture evolution path.

### 7.1 Reliability & cost (v1.1)

- [ ] Response cache keyed by preference hash + candidate set hash
- [ ] Richer empty-state suggestions
- [ ] Better locality aliases / cuisine synonym map

### 7.2 Semantic soft matching (v1.2)

- [ ] Embeddings for vibe / soft preferences (“romantic”, “quick lunch”)
- [ ] Hybrid score: hard filters + semantic re-rank before LLM

### 7.3 Product & quality (v2)

- [ ] Session history / “more like this”
- [ ] Offline evaluation harness (nDCG / pairwise preference on labeled sets)
- [ ] Multi-model failover

---

## Milestone Checklist

| Milestone | Phases | Definition of done |
|---|---|---|
| **M1 — Data ready** | 0–1 | Processed dataset loads into store |
| **M2 — Filter works** | 2 | Preferences → candidates without LLM |
| **M3 — AI recommendations** | 3–4 | API returns ranked + explained results |
| **M4 — Demoable MVP** | 5–6 | UI + tests + docs; stable demo path |
| **M5 — Enhanced** | 7 | Cache / semantics / eval as needed |

---

## Suggested Build Order (Practical)

1. Bootstrap repo and config  
2. Ingest + store (prove data quality early)  
3. Filters + CLI/print candidates (no LLM yet)  
4. Prompt + mocked LLM parse tests  
5. Real LLM client  
6. Wire FastAPI orchestrator  
7. Streamlit UI  
8. Tests, README, demo polish  

This order surfaces data/schema issues before spending time on prompts or UI.

---

## Out of Scope (All Phases Unless Explicitly Reopened)

- Live booking / availability
- User accounts & collaborative filtering
- Maps / geo routing
- Training a custom recommender from scratch
- Scraping Zomato (Hugging Face dataset only)

---

## Tracking Tip

Use the phase checkboxes above as the living task list. Mark a phase complete only when its **exit criteria** are met, not merely when files exist.
