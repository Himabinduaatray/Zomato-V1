# TasteAI — AI-Powered Restaurant Recommender (Zomato use case)

Hybrid **filter → LLM rank/explain** system: hard preferences narrow the Zomato dataset deterministically; an LLM then ranks only those candidates and explains why they fit.

**Live demo**

| Layer | URL |
|---|---|
| Frontend (Vercel) | https://zomato-v1-lovat.vercel.app |
| Backend (Railway) | https://zomato-v1-production.up.railway.app |
| Health | https://zomato-v1-production.up.railway.app/health |

---

## Tech stack

| Layer | Choice |
|---|---|
| Backend API | Python 3.11, FastAPI, Uvicorn |
| Data | Pandas + PyArrow (`restaurants.parquet`), Hugging Face dataset for ingest |
| LLM | Groq OpenAI-compatible API (`openai/gpt-oss-20b` by default) |
| Prompt / validation | Custom `PromptBuilder` + Pydantic grounding parser |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind (TasteAI / Stitch UI) |
| Legacy UI | Streamlit (`src/ui/`) |
| Deploy | Railway (Docker API) + Vercel (`frontend/`) |
| Tests | Pytest |

---

## System prompt

Canonical system prompt lives in [`src/llm/prompt_builder.py`](src/llm/prompt_builder.py) as `SYSTEM_PROMPT`:

```text
You are a restaurant recommendation assistant.
You MUST only recommend restaurants from the provided candidate list.
Never invent restaurants, IDs, names, ratings, or costs.
Hard filters (location, budget, cuisine, min rating) are already applied — do not
re-filter them away. Use additional soft preferences only as ranking signals.
Return STRICT JSON only (no markdown fences, no prose outside JSON) matching:
{
  "summary": "short overview of the set",
  "items": [
    {"id": "<candidate id>", "rank": 1, "explanation": "1-2 short sentences"}
  ]
}
Rules:
- Every items[].id MUST be one of the candidate ids.
- Rank from 1 (best) upward without gaps or duplicates.
- Return at most `limit` items.
- Keep each explanation under ~40 words and grounded in candidate fields + soft prefs.
- If soft prefs are empty, rank by overall fit using rating and candidate attributes.
```

The **user** message is JSON containing:

- `preferences` (location, budget, cuisine, min_rating, sanitized `additional_preferences`, `limit`)
- `candidates` (compact restaurant rows — no raw blobs)
- `candidate_ids` (explicit allow-list)
- `instructions` (rank up to `limit`, JSON only)

---

## Response schema

### 1) LLM output schema (what the model must return)

Validated by [`src/llm/models.py`](src/llm/models.py) → `LLMRecommendationPayload`:

```json
{
  "summary": "string",
  "items": [
    {
      "id": "string (must be a candidate id)",
      "rank": 1,
      "explanation": "string"
    }
  ]
}
```

Alternate key `recommendations` is accepted and normalized to `items` during parse.

### 2) Public API schema — `POST /recommend`

**Request** ([`RecommendRequest`](src/api/schemas.py)):

```json
{
  "location": "Koramangala",
  "budget": "medium",
  "cuisine": "North Indian",
  "min_rating": 4.0,
  "additional_preferences": "quiet, family-friendly",
  "limit": 5
}
```

**Response** ([`RecommendResponse`](src/api/schemas.py)):

```json
{
  "summary": "…",
  "recommendations": [
    {
      "rank": 1,
      "id": "…",
      "name": "…",
      "cuisine": ["North Indian"],
      "rating": 4.3,
      "estimated_cost": 800,
      "budget_band": "medium",
      "location": "…",
      "explanation": "…"
    }
  ],
  "hints": [],
  "meta": {
    "candidates_considered": 18,
    "filters_applied": ["location", "budget", "cuisine", "min_rating"],
    "total_matched": 18,
    "source": "llm",
    "preference_hash": "…",
    "latency_ms": 420.5,
    "parse_repaired": false,
    "stage_counts": {},
    "model": "openai/gpt-oss-20b",
    "dropped_invalid_ids": []
  }
}
```

`source` may be `"llm"`, `"filter_fallback"`, or `"empty"`. Hallucinated IDs never appear in `recommendations` — they are dropped into `meta.dropped_invalid_ids`.

---

## Prompt versions — what changed and why

The shipped prompt is the result of deliberate iterations (documented against edge cases in [`docs/edge-case.md`](docs/edge-case.md)). Summary:

| Version | Prompt focus | Why it changed |
|---|---|---|
| **v0 — Open recommend** | “Suggest restaurants for these preferences” with little structure | Baseline; high hallucination risk (invented names/places). |
| **v1 — Candidate grounding** | “Only recommend from the provided candidate list; never invent IDs/names” | Stops open-world invention; every pick must map to filtered rows (INP-14, LLM-06). |
| **v2 — Hard vs soft prefs** | State that location/budget/cuisine/rating are **already applied**; free text is **ranking only** | Early prompts re-filtered hard constraints and emptied valid sets. Soft prefs must not override deterministic filters. |
| **v3 — Strict JSON contract** | Embed exact `{ summary, items[{id,rank,explanation}] }` schema; forbid markdown fences | Free-form prose broke the API. Strict JSON + fence stripping makes parsing reliable (LLM-04). |
| **v4 — Limit + brevity + fallback ranking** | “At most `limit` items”; short grounded explanations; if soft prefs empty, rank by rating/attributes | Bounds cost/latency and UI noise; avoids empty/rambling explanations when soft prefs are blank. |
| **v5 — Compact user payload (current)** | User message is structured JSON with `candidates` + explicit `candidate_ids` allow-list | Reduces token use, makes allow-list unambiguous for the model and for the post-parse validator. |

**Current code = v5** (`SYSTEM_PROMPT` + JSON user payload in `PromptBuilder.build_messages`).

Post-model **grounding** (not only the prompt) enforces the same rules in [`src/llm/parser.py`](src/llm/parser.py): drop unknown IDs, dedupe, renumber ranks, truncate explanations, clamp to `limit`.

---

## How the scope limit is enforced

“Scope” means: the LLM may only reason over a **bounded, pre-filtered** set and return at most **N** grounded items.

| Control | Default | Where enforced |
|---|---|---|
| **Hard filters first** | location, budget, cuisine, min_rating | [`src/filtering/candidate_filter.py`](src/filtering/candidate_filter.py) — LLM never sees the full dataset |
| **Candidate window (`CANDIDATE_CAP`)** | 30 | Settings + filter pipeline — max rows sent to the prompt (token/cost bound) |
| **Result limit (`limit`)** | default 5, max 10 (`MAX_RESULT_LIMIT`) | [`UserPreferences._clamp_limit`](src/filtering/models.py): `min(limit, MAX_RESULT_LIMIT, CANDIDATE_CAP)` |
| **Prompt instruction** | “Return at most `limit` items” | `SYSTEM_PROMPT` + user `instructions` |
| **Parse truncate** | keep ≤ `limit` after grounding | `validate_and_normalize_items(..., limit=)` in [`parser.py`](src/llm/parser.py) |
| **Engine clamp** | `min(result_limit, max_result_limit)` | [`RecommendationEngine`](src/llm/engine.py) |
| **ID allow-list** | only `candidate_ids` | Prompt rule + parser drops unknown IDs |
| **Free-text soft prefs** | max 500 chars (`MAX_ADDITIONAL_PREFERENCES_CHARS`) | `sanitize_additional_preferences` |
| **Explanation length** | max 280 chars (`MAX_EXPLANATION_CHARS`) | `truncate_explanation` |
| **LLM tokens / timeout** | `LLM_MAX_TOKENS`, `LLM_TIMEOUT_SECONDS` | Groq client settings |
| **Empty candidate set** | no LLM call | Orchestrator returns hints only (FLT-01) |

Net effect: the model cannot search the whole city catalog, invent venues, or return unbounded lists — scope is enforced **before** (filters + caps), **inside** (prompt), and **after** (validator).

---

## Docs

- [Problem statement](docs/problemStatement.md)
- [Architecture](docs/architecture.md)
- [Implementation plan](docs/implementation-plan.md)
- [Deployment plan](docs/deployment-plan.md) (Vercel + Railway)
- [Edge cases](docs/edge-case.md)
- [Data dictionary](docs/data-dictionary.md)
- [Interview questions (35 + answer keys)](docs/interview-questions.md)

---

## Setup (local)

```bash
cd Zomato
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Set `LLM_API_KEY` (or `GROQ_API_KEY`) in `.env`.

```bash
# Data (if needed)
python -m src.ingestion.load_dataset

# API
python -m src.main
# http://127.0.0.1:8000/docs

# UI
cd frontend && cp .env.example .env.local && npm install && npm run dev
# http://127.0.0.1:3000
```

## Tests

```bash
pytest
```

## Project layout

```text
Zomato/
├── docs/
├── data/processed/restaurants.parquet
├── frontend/                 # Next.js TasteAI UI
├── src/
│   ├── api/                  # FastAPI routes + schemas
│   ├── filtering/            # Hard-constraint candidate retrieval
│   ├── llm/                  # Prompt, Groq client, parse/grounding
│   ├── store/                # In-memory restaurant store
│   ├── ingestion/            # HF → parquet
│   └── main.py
├── tests/
├── Dockerfile                # Railway API image
└── requirements.txt
```
