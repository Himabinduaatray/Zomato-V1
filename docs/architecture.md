# Architecture — AI-Powered Restaurant Recommendation System

## 1. Purpose

This document defines the system architecture for the Zomato-inspired restaurant recommendation service. The system combines **structured data filtering** with an **LLM reasoning layer** to produce personalized, explainable restaurant recommendations.

Related context: [`problemStatement.md`](./problemStatement.md)

---

## 2. High-Level Architecture

```mermaid
flowchart LR
    User([User]) --> UI[Presentation Layer]
    UI --> API[API / Orchestration Layer]
    API --> Filter[Candidate Retrieval]
    Filter --> Store[(Restaurant Store)]
    API --> Prompt[Prompt Builder]
    Prompt --> LLM[LLM Provider]
    LLM --> API
    API --> UI
    Ingest[Data Ingestion] --> Store
    HF[(Hugging Face Dataset)] --> Ingest
```

**Core idea:** narrow candidates with deterministic filters, then let the LLM rank and explain — not search the full dataset blindly.

---

## 3. Architectural Style

| Decision | Choice | Rationale |
|---|---|---|
| Pattern | Layered + pipeline orchestration | Clear separation of ingestion, filtering, LLM, and UI |
| Recommendation strategy | Hybrid: rule-based filter → LLM rank/explain | Cost control, grounded answers, better relevance |
| Data access | In-memory / local store after preprocessing | Dataset is static; fast filtering without a heavy DB for MVP |
| LLM usage | Ranking + explanation only | Avoids hallucination over raw search; grounded in filtered rows |
| Deployment (MVP) | Single app (API + UI) or API + simple frontend | Fast to build and demo |

---

## 4. Component Breakdown

### 4.1 Data Ingestion Layer

**Responsibility:** Load, clean, and normalize the Zomato dataset once (or on startup / refresh).

| Concern | Detail |
|---|---|
| Source | [ManikaSaini/zomato-restaurant-recommendation](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation) |
| Operations | Download → schema mapping → null handling → type coercion → budget banding → cuisine normalization → persist |
| Output | Clean restaurant records ready for filtering |

**Canonical restaurant schema (logical):**

| Field | Type | Notes |
|---|---|---|
| `id` | string | Stable unique key |
| `name` | string | Restaurant name |
| `location` | string | City / locality (normalized) |
| `cuisines` | string[] | Normalized cuisine tags |
| `cost_for_two` | number | Numeric cost when available |
| `budget_band` | enum: `low` \| `medium` \| `high` | Derived from cost |
| `rating` | number | Aggregate rating |
| `votes` | number? | Optional vote count |
| `attributes` | string[] | e.g. family-friendly signals if derivable |
| `raw` | object | Optional original row for debugging |

---

### 4.2 Presentation Layer (UI)

**Responsibility:** Collect preferences and display recommendations.

**Inputs collected:**

- Location
- Budget (`low` / `medium` / `high`)
- Cuisine
- Minimum rating
- Free-text additional preferences (e.g. family-friendly, quick service)

**Outputs displayed per recommendation:**

- Restaurant name
- Cuisine
- Rating
- Estimated cost / budget band
- AI-generated explanation
- Optional overall summary of the set

---

### 4.3 API / Orchestration Layer

**Responsibility:** Single request lifecycle for a recommendation call.

```mermaid
sequenceDiagram
    participant U as User / UI
    participant O as Orchestrator
    participant F as Filter Service
    participant P as Prompt Builder
    participant L as LLM Client
    participant S as Restaurant Store

    U->>O: POST /recommend (preferences)
    O->>O: Validate & normalize preferences
    O->>F: filter(preferences)
    F->>S: query candidates
    S-->>F: candidate rows
    F-->>O: top-N candidates
    alt no candidates
        O-->>U: empty result / relax-filters hint
    else candidates found
        O->>P: build prompt(preferences, candidates)
        P-->>O: messages / prompt
        O->>L: complete(prompt)
        L-->>O: ranked recommendations + explanations
        O->>O: validate / parse LLM JSON
        O-->>U: recommendation response
    end
```

**Orchestrator steps:**

1. Validate and normalize user preferences
2. Retrieve filtered candidates (hard constraints)
3. Truncate to a safe candidate window for the LLM (token budget)
4. Build grounded prompt
5. Call LLM
6. Parse and validate structured LLM output
7. Map back to restaurant fields and return response

---

### 4.4 Candidate Retrieval (Filter Service)

**Responsibility:** Apply deterministic filters before any LLM call.

**Filter order (typical):**

1. Location match (exact / contains / alias map)
2. Minimum rating
3. Budget band (or cost range)
4. Cuisine overlap
5. Soft preference keywords (optional pre-score; may also be left to LLM)

**Guarantees:**

- Only restaurants that satisfy hard constraints are sent to the LLM
- Candidate count is capped (e.g. 10–30) to control cost and latency
- If zero results, return empty set with suggested relaxations (do not invent restaurants)

---

### 4.5 Prompt Builder

**Responsibility:** Convert preferences + candidate rows into a grounded LLM prompt.

**Prompt design principles:**

- Instruct the model to **only** choose from provided candidates
- Ask for **ranked** results with short explanations
- Request **structured JSON** output for reliable UI rendering
- Include user soft preferences (family-friendly, quick service, etc.) as ranking signals
- Cap explanation length for readability

**Logical prompt sections:**

1. System role: restaurant recommendation assistant
2. User preferences (structured)
3. Candidate restaurant list (compact JSON / table)
4. Output schema instructions

---

### 4.6 Recommendation Engine (LLM Client)

**Responsibility:** Rank candidates and generate explanations.

| Concern | Detail |
|---|---|
| Role | Ranking + explanation + optional summary |
| Not responsible for | Inventing restaurants outside the candidate set |
| Output contract | Structured JSON (see §6) |
| Failure modes | Retries, parse fallback, degraded “filter-only” ranking |

**Optional enhancements (post-MVP):**

- Caching responses for identical preference hashes
- Temperature low (deterministic ranking)
- Multi-model failover

---

### 4.7 Restaurant Store

**Responsibility:** Fast local access to preprocessed restaurants.

| MVP option | When to use |
|---|---|
| Pandas / in-memory DataFrame or list of dicts | Small–medium dataset, simplest path |
| SQLite / DuckDB | SQL filters, larger local datasets |
| Vector index (embeddings) | Semantic cuisine / vibe search (later) |

MVP default: **in-memory store** loaded at startup from a cleaned artifact (CSV/Parquet/JSON).

---

## 5. Logical Module Layout

Suggested project structure (implementation may evolve):

```text
Zomato/
├── docs/
│   ├── problemStatement.md
│   └── architecture.md
├── data/
│   ├── raw/                  # optional local cache of HF dataset
│   └── processed/            # cleaned restaurant records
├── src/
│   ├── ingestion/
│   │   ├── load_dataset.py
│   │   └── preprocess.py
│   ├── store/
│   │   └── restaurant_store.py
│   ├── filtering/
│   │   └── candidate_filter.py
│   ├── llm/
│   │   ├── prompt_builder.py
│   │   └── client.py
│   ├── api/
│   │   ├── schemas.py
│   │   └── routes.py
│   ├── ui/                   # or separate frontend app
│   └── main.py
├── tests/
├── .env.example
└── README.md
```

---

## 6. API Contracts (Logical)

### 6.1 Request — `POST /recommend`

```json
{
  "location": "Bangalore",
  "budget": "medium",
  "cuisine": "Italian",
  "min_rating": 4.0,
  "additional_preferences": "family-friendly, quiet ambience",
  "limit": 5
}
```

### 6.2 Response

```json
{
  "summary": "Here are the best medium-budget Italian spots in Bangalore matching a 4.0+ rating.",
  "recommendations": [
    {
      "rank": 1,
      "id": "r_1024",
      "name": "Example Trattoria",
      "cuisine": ["Italian"],
      "rating": 4.3,
      "estimated_cost": 1200,
      "budget_band": "medium",
      "location": "Bangalore",
      "explanation": "Strong rating, fits your medium budget, and matches Italian cuisine with a family-friendly vibe."
    }
  ],
  "meta": {
    "candidates_considered": 18,
    "filters_applied": ["location", "budget", "cuisine", "min_rating"]
  }
}
```

### 6.3 LLM Output Schema (expected from model)

The LLM should return only JSON conforming to:

```json
{
  "summary": "string",
  "items": [
    {
      "id": "string (must exist in candidates)",
      "rank": 1,
      "explanation": "string"
    }
  ]
}
```

The orchestrator joins `id` back to store records for name, cuisine, rating, and cost.

---

## 7. Data Flow Summary

```mermaid
flowchart TD
    A[User Preferences] --> B[Normalize Inputs]
    B --> C[Hard Filters]
    C --> D{Candidates > 0?}
    D -->|No| E[Empty Result + Relax Hints]
    D -->|Yes| F[Cap to Top-N Candidates]
    F --> G[Build Grounded Prompt]
    G --> H[LLM Rank + Explain]
    H --> I[Parse / Validate JSON]
    I --> J[Join Restaurant Metadata]
    J --> K[UI: Top Recommendations]
```

---

## 8. Cross-Cutting Concerns

| Concern | Approach |
|---|---|
| Grounding | LLM may only recommend IDs from the filtered candidate list |
| Validation | Pydantic (or equivalent) for request/response and LLM parse |
| Observability | Log preference hash, candidate count, latency, parse failures |
| Secrets | API keys via environment variables (never committed) |
| Cost control | Candidate cap, short prompts, low max tokens, optional cache |
| Latency | Preload dataset; keep filter local; single LLM call per request |
| Safety | Strip PII from logs; sanitize free-text preferences before prompt |

---

## 9. Technology Options (Suggested)

Not locked — choose based on team preference:

| Layer | Suggested options |
|---|---|
| Language | Python |
| API | FastAPI |
| Data | Hugging Face `datasets`, Pandas / Polars |
| LLM | **Groq** (OpenAI-compatible Chat Completions API) |
| UI | Streamlit / Gradio (fast demo) or React frontend |
| Config | `.env` + settings module |
| Tests | Pytest for filters, prompt assembly, and response parsing |

---

## 10. Non-Goals (MVP)

- Real-time restaurant availability / booking
- User accounts, history, or collaborative filtering
- Live maps / geo routing
- Training a custom recommendation model from scratch
- Scraping Zomato (use the provided Hugging Face dataset only)

---

## 11. Evolution Path

1. **MVP:** ingest → filter → LLM rank/explain → simple UI
2. **v1.1:** caching, better location/cuisine normalization, richer empty-state UX
3. **v1.2:** embeddings / semantic preference matching for soft attributes
4. **v2:** user sessions, feedback loop (“more like this”), evaluation harness for ranking quality

---

## 12. Success Criteria (Architecture View)

- Hard constraints are always enforced before LLM ranking
- Recommendations are explainable and tied to real dataset rows
- End-to-end path from preferences → top-N results is observable and testable
- Components (ingest, filter, prompt, LLM, UI) can be developed and tested independently
