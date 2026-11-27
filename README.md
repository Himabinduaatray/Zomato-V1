# Zomato Restaurant Recommender

AI-powered restaurant recommendation service inspired by Zomato. Combines structured dataset filtering with an LLM that ranks candidates and explains recommendations.

## Docs

- [Problem statement](docs/problemStatement.md)
- [Architecture](docs/architecture.md)
- [Implementation plan](docs/implementation-plan.md)
- [Deployment plan](docs/deployment-plan.md) (Vercel + Railway)
- [Edge cases](docs/edge-case.md)

## Current status

**TasteAI frontend (Next.js)** — dark Stitch design system calling `POST /recommend`. Legacy Streamlit UI remains under `src/ui/` as a fallback.

## Setup

```bash
cd Zomato
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set a **Groq** API key (`LLM_API_KEY` or `GROQ_API_KEY`). Defaults:

- `LLM_BASE_URL=https://api.groq.com/openai/v1`
- `LLM_MODEL=openai/gpt-oss-20b`

Frontend:

```bash
cd frontend
cp .env.example .env.local   # optional; defaults to http://127.0.0.1:8000
npm install
```

## Ingest data (Phase 1)

```bash
python -m src.ingestion.load_dataset
```

Writes `data/processed/restaurants.parquet`. See [data dictionary](docs/data-dictionary.md).

## Run

### 1. API

```bash
source .venv/bin/activate
python -m src.main
```

- API root: http://127.0.0.1:8000/
- Health: http://127.0.0.1:8000/health
- Recommend: `POST http://127.0.0.1:8000/recommend`
- OpenAPI docs: http://127.0.0.1:8000/docs

### 2. UI (Next.js — TasteAI)

In a second terminal (API must already be running):

```bash
cd frontend
npm run dev
```

Opens http://127.0.0.1:3000 — preference form + curated recommendation cards.

Optional env: `NEXT_PUBLIC_API_BASE_URL` (default `http://127.0.0.1:8000`).

### Legacy UI (Streamlit)

```bash
streamlit run src/ui/app.py
```

## Tests

```bash
pytest
```

## Project layout

```text
Zomato/
├── docs/
├── data/
├── frontend/           # Next.js TasteAI UI (Stitch dark theme)
├── src/
│   ├── api/
│   ├── config/
│   ├── ingestion/
│   ├── store/
│   ├── filtering/
│   ├── llm/
│   ├── ui/             # Legacy Streamlit UI
│   └── main.py
├── tests/
├── .env.example
├── requirements.txt
└── pyproject.toml
```
