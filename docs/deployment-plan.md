# Deployment Plan — TasteAI (Vercel + Railway)

Free / low-cost deployment for this monorepo:

| Layer | Service | What runs |
|---|---|---|
| Frontend | [Vercel](https://vercel.com) | Next.js app in `frontend/` |
| Backend | [Railway](https://railway.app) | FastAPI app (`src.main`) + `data/processed/restaurants.parquet` |
| LLM | [Groq](https://console.groq.com) | External API (no hosting); key stored only on Railway |

```mermaid
flowchart LR
  User([Browser]) --> Vercel[Vercel — Next.js]
  Vercel -->|POST /recommend| Railway[Railway — FastAPI]
  Railway --> Parquet[(restaurants.parquet)]
  Railway -->|OpenAI-compatible API| Groq[Groq LLM]
```

Related: [`architecture.md`](./architecture.md) · [`implementation-plan.md`](./implementation-plan.md) · [`.env.example`](../.env.example)

---

## 1. Goals and constraints

**Goals**

- Public HTTPS URLs for UI and API
- Secrets never committed (Groq key only in Railway env)
- Redeploy from Git on push (optional)

**Constraints / checklist**

1. **CORS** — API reads `CORS_ORIGINS` (comma-separated). Defaults cover local Next.js; you **must** add the Vercel URL on Railway after the frontend is live or the browser will block `/recommend`. ✅ code supports this (see §3.1).
2. **Dataset on Railway** — `restaurants.parquet` is tracked in git (Option A) so deploys include data. ✅ see §3.3.
3. **`$PORT`** — `railway.toml` starts uvicorn with `--port $PORT`; `python -m src.main` also prefers `PORT` over `APP_PORT`. ✅ see §3.2.
4. **Railway free usage** is credit / trial based (limits change). Enough for demos; watch usage in the Railway dashboard.
5. **`NEXT_PUBLIC_API_BASE_URL` is baked in at build time** on Vercel — set it before (or rebuild after) the Railway URL is known.

---

## 2. Prerequisites

- [ ] GitHub (or GitLab/Bitbucket) remote with this repo pushed
- [ ] [Vercel](https://vercel.com) account (Hobby / free)
- [ ] [Railway](https://railway.app) account with available credits
- [ ] Groq API key (`LLM_API_KEY` or `GROQ_API_KEY`)
- [ ] Local smoke test: API `/health` OK + Next.js can call `/recommend`

Suggested local checks:

```bash
# API
source .venv/bin/activate
python -m src.main
curl -s http://127.0.0.1:8000/health

# Frontend
cd frontend && npm run build && npm run start
```

---

## 3. Pre-deploy code / repo changes

Status: **implemented in repo** for CORS (+ optional Vercel regex), `$PORT`, parquet Option A, `railway.toml`, lean `requirements-prod.txt`, and Vercel Node 20 pin. You still must set production env vars on Railway/Vercel (§4–§5).

### 3.1 CORS — allow the Vercel origin ✅

`CORS_ORIGINS` (comma-separated) is loaded in `src/config/settings.py` and applied in `src/main.py`. Defaults keep local Next.js working.

Example env values:

```text
# Local (.env / .env.example)
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001

# Production (set on Railway after Vercel URL exists)
CORS_ORIGINS=https://your-app.vercel.app,http://localhost:3000,http://127.0.0.1:3000
```

If you use a custom Vercel domain later, add that origin too. Prefer exact origins over `*`, especially with `allow_credentials=True`.

### 3.2 Port binding for Railway ✅

- Root [`railway.toml`](../railway.toml) start command:  
  `uvicorn src.main:app --host 0.0.0.0 --port $PORT`
- `Settings.bind_port` prefers platform `PORT` over `APP_PORT` so `python -m src.main` also works on Railway.

Do **not** rely on hard-coded `8000` in production.

### 3.3 Ship the restaurant dataset to Railway ✅ (Option A)

**Chosen:** track `data/processed/restaurants.parquet` in git (~3.3 MB). `.gitignore` still ignores other processed artifacts but allows this file.

| Option | How | Pros | Cons |
|---|---|---|---|
| **A. Commit parquet for deploy** ✅ | `!data/processed/restaurants.parquet` in `.gitignore` | Zero runtime ingest; fast cold start | Binary in git |
| **B. Build-time ingest on Railway** | Start command runs `python -m src.ingestion.load_dataset` then uvicorn | Always regenerable from Hugging Face | Slower first boot; needs network + `datasets` |
| **C. Volume / external object storage** | Upload parquet to S3/R2 and download on boot | Cleaner git | Extra setup; may leave free tier |

Confirm on Railway after deploy: `/health` reports store loaded (not “dataset missing”).

### 3.4 Optional hardening ✅

- [x] `GET /health` as Railway health check (`railway.toml` → `healthcheckPath`)
- [x] Pin Python (`runtime.txt` → `python-3.11.11`)
- [x] Root `railway.toml` with start command
- [x] Lean prod install via `requirements-prod.txt` (no Streamlit) + `nixpacks.toml` Python-only provider
- [x] Vercel Node pin: `frontend/.nvmrc` + `package.json` `engines.node >= 20` + `frontend/vercel.json`

### 3.5 Frontend env contract (already implemented)

`frontend/src/lib/api.ts` uses:

```text
NEXT_PUBLIC_API_BASE_URL   # no trailing slash; e.g. https://xxx.up.railway.app
```

Default locally: `http://127.0.0.1:8000`.

---

## 4. Deploy backend on Railway

**Order:** deploy API first so you have a public base URL for Vercel.

### 4.1 Create the service

1. Log in to Railway → **New Project** → **Deploy from GitHub repo**.
2. Select this repository.
3. Set **Root Directory** to repo root (where `requirements.txt` / `src/` live) — **not** `frontend/`.
4. Railway should detect Python via Nixpacks (or add a Dockerfile later if you prefer).

### 4.2 Environment variables (Railway → Variables)

Set at least:

| Variable | Example / notes |
|---|---|
| `LLM_API_KEY` | Groq key (or use `GROQ_API_KEY`) |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` |
| `LLM_MODEL` | `openai/gpt-oss-20b` (or your chosen Groq model) |
| `APP_HOST` | `0.0.0.0` |
| `APP_DEBUG` | `false` |
| `PROCESSED_DATA_PATH` | `data/processed/restaurants.parquet` |
| `CORS_ORIGINS` | Temporary: localhost only until Vercel URL exists; then update (§5.4) |
| `CORS_ORIGIN_REGEX` | Optional: `https://.*\.vercel\.app` for Vercel previews (§5.4) |
| `CANDIDATE_CAP` | `30` (optional) |
| `DEFAULT_RESULT_LIMIT` | `5` (optional) |
| `MAX_RESULT_LIMIT` | `10` (optional) |

Railway provides `PORT` automatically — do not override unless you know you need to.

Do **not** commit `.env`; paste secrets only in the Railway UI (or Railway CLI).

### 4.3 Start / build commands

Suggested:

| Setting | Value |
|---|---|
| **Install** | `pip install -r requirements-prod.txt` (via `railway.toml` / `nixpacks.toml`) |
| **Start** | `uvicorn src.main:app --host 0.0.0.0 --port $PORT` |

Configured in root [`railway.toml`](../railway.toml). Local/dev still uses `requirements.txt` (includes Streamlit + pytest).

If using Option B (ingest on boot) instead of committed parquet:

```bash
python -m src.ingestion.load_dataset && uvicorn src.main:app --host 0.0.0.0 --port $PORT
```

### 4.4 Public networking

1. Open the service → **Settings** → **Networking** → **Generate domain**.
2. Copy the HTTPS URL, e.g. `https://zomato-recommender-production.up.railway.app`.
3. This becomes `NEXT_PUBLIC_API_BASE_URL` (no trailing slash).

### 4.5 Verify API

```bash
curl -s https://YOUR-RAILWAY-DOMAIN/health
curl -s https://YOUR-RAILWAY-DOMAIN/
```

Expect health JSON without “dataset missing” / missing LLM key warnings for a full demo.

Manual recommend smoke test:

```bash
curl -s -X POST https://YOUR-RAILWAY-DOMAIN/recommend \
  -H "Content-Type: application/json" \
  -d '{"location":"Koramangala","budget":"medium","cuisine":"North Indian","limit":3}'
```

---

## 5. Deploy frontend on Vercel

### 5.1 Import project

1. [Vercel Dashboard](https://vercel.com/new) → Import the same Git repo.
2. **Root Directory:** `frontend` (critical — not repo root).
3. Framework preset: **Next.js** (auto-detected).
4. Build settings (defaults are usually correct):

| Setting | Value |
|---|---|
| Install | `npm install` |
| Build | `npm run build` |
| Output | Next.js default |

### 5.2 Environment variables (Vercel)

| Variable | Value | Environment |
|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `https://YOUR-RAILWAY-DOMAIN` (no trailing `/`) | Production (and Preview if you want preview deploys to hit prod API) |

Redeploy after changing `NEXT_PUBLIC_*` vars — they are inlined at build time.

### 5.3 Deploy and note the URL

After deploy, copy the production URL, e.g. `https://tasteai.vercel.app` (or `*.vercel.app`).

### 5.4 Wire CORS on Railway

Update Railway CORS so the browser can call the API:

```text
# Exact production origin (always set this)
CORS_ORIGINS=https://tasteai.vercel.app,http://localhost:3000,http://127.0.0.1:3000

# Optional: allow all *.vercel.app previews (supported via allow_origin_regex)
CORS_ORIGIN_REGEX=https://.*\.vercel\.app
```

**Note:** Listing `https://*.vercel.app` inside `CORS_ORIGINS` does **not** work — FastAPI treats that as a literal string. Use `CORS_ORIGIN_REGEX` instead (implemented in `src/main.py`).

Then **restart / redeploy** the Railway service so CORS changes load.

### 5.5 Verify end-to-end

1. Open the Vercel URL.
2. Submit dining preferences.
3. Confirm recommendation cards load (network tab: `POST …/recommend` → 200).
4. Confirm no CORS errors in the browser console.

---

## 6. Environment reference (checklist)

### Railway (backend)

```text
LLM_API_KEY=...
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=openai/gpt-oss-20b
APP_HOST=0.0.0.0
APP_DEBUG=false
PROCESSED_DATA_PATH=data/processed/restaurants.parquet
CORS_ORIGINS=https://YOUR-APP.vercel.app,http://localhost:3000,http://127.0.0.1:3000
CORS_ORIGIN_REGEX=https://.*\.vercel\.app
```

### Vercel (frontend)

```text
NEXT_PUBLIC_API_BASE_URL=https://YOUR-SERVICE.up.railway.app
```

### Local (unchanged)

- Root `.env` from `.env.example`
- `frontend/.env.local` → `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000`

---

## 7. Deployment order (runbook)

```text
1. §3 code is already in repo (CORS_ORIGINS, PORT / railway.toml, parquet Option A)
2. Push to GitHub (include data/processed/restaurants.parquet)
3. Railway: create service → set secrets (incl. LLM key) → generate domain
   (start command comes from railway.toml; override only if needed)
4. Verify /health and /recommend on Railway
5. Vercel: import → root = frontend → set NEXT_PUBLIC_API_BASE_URL → deploy
6. Railway: set CORS_ORIGINS to Vercel URL → restart
7. Browser E2E test on Vercel URL
8. (Optional) Custom domains on both sides; update CORS again
```

---

## 8. Continuous deployment

| Event | Result |
|---|---|
| Push to `main` (or connected branch) affecting `src/`, `data/`, `requirements.txt` | Railway redeploys API |
| Push affecting `frontend/` | Vercel redeploys UI |
| Change `NEXT_PUBLIC_API_BASE_URL` | Trigger Vercel **Redeploy** |
| Change CORS / Groq key | Update Railway vars → restart service |

Keep preview: Vercel Preview deployments are free on Hobby; point them at the same Railway API only if CORS allows those origins.

---

## 9. Ops notes and free-tier limits

| Topic | What to expect |
|---|---|
| Railway credits | Free/trial credits; service may stop when exhausted — check billing/usage |
| Cold starts | Idle services may sleep; first request after idle can be slow |
| Groq rate limits | Free tier RPM/TPM caps; UI should already surface API errors |
| Parquet memory | ~3.3 MB file; pandas load is fine on small Railway instances for MVP |
| Logs | Railway deploy logs + Vercel build/function logs for debugging |
| Secrets | Rotate Groq key in Railway only; never put it in Vercel or the client |

---

## 10. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Browser CORS error | Vercel origin not in `CORS_ORIGINS` | Add exact `https://….vercel.app`; restart Railway |
| UI calls `127.0.0.1:8000` in prod | Missing / stale `NEXT_PUBLIC_API_BASE_URL` | Set on Vercel; **redeploy** |
| `/health` says dataset missing | Parquet not on Railway filesystem | §3.3 Option A or B |
| LLM errors / empty explanations | Missing/invalid Groq key or model name | Fix `LLM_API_KEY` / `LLM_MODEL` on Railway |
| Railway crash on boot | Wrong start command / not binding `$PORT` | Use uvicorn `--port $PORT` |
| Vercel build fails | Wrong root dir or Node version | Root = `frontend`; use Node 20+ |
| 502 from UI → API | Railway asleep / crashed / wrong URL | Check Railway metrics/logs; hit `/health` |

---

## 11. Success criteria

- [ ] `GET https://<railway>/health` returns OK with store loaded and LLM configured
- [ ] `POST https://<railway>/recommend` returns ranked restaurants with explanations
- [ ] `https://<vercel>` loads TasteAI UI and completes a full recommend flow
- [ ] No CORS failures in production browser console
- [ ] Groq key present only in Railway (not in git / not in Vercel)

---

## 12. Out of scope (later)

- Custom domains + TLS (both platforms support this on free/hobby tiers with DNS)
- Dockerfile for reproducible Railway builds
- Staging vs production Railway environments
- CDN caching of static assets beyond Vercel defaults
- Moving parquet to object storage / a real DB
- Auth, rate limiting, or abuse protection on `/recommend`
