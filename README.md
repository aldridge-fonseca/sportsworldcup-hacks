# The 26

**The 26** is an AI-assisted World Cup squad-selection workbench. Choose a nation, watch a five-persona scouting committee debate and fill a 26-player squad, inspect the evidence behind each claim, and test injury replacement scenarios with vector-similarity search.

The project was built for the Sports World Cup Hackathon and is now maintained as post-hackathon work. The original submission write-up is preserved in [`docs/hackathon-submission.md`](docs/hackathon-submission.md).

![The 26 landing page](docs/screenshots/landing.png)

## What it does

- **Committee Room** — streams a squad-selection debate over server-sent events, including objections, dissents, votes, and final squad minutes.
- **Scout** — accepts free-text scouting queries, screens them through guardrails, searches player vectors, and returns a comparative dossier.
- **Explorer** — browses player pools by nation and position group, with sortable statistics, player detail views, and similar-player lookup.
- **Replay mode** — ships prerecorded committee sessions so the product can still be demonstrated when live model or backend access is unavailable.
- **Voice support** — can use Deepgram text-to-speech/speech-to-text when configured; the interface remains usable without it.

## How it works

```text
React/Vite frontend
  └─ SSE + JSON API
      └─ FastAPI backend
          ├─ optional Lyzr agent for committee/scout language
          ├─ optional Enkrypt AI input guardrails
          ├─ Qdrant named vectors for player similarity
          ├─ local citation verification against player payloads
          └─ prerecorded SSE fixtures for replay mode
```

The application is **keyless-first**: with the default `.env.example` values it uses the template committee, local citation checks, and embedded Qdrant storage. External providers can be enabled later without code changes by setting the environment variables described in `.env.example`.

## Quick start

Requirements: Python 3.10+, Node.js 22+, and npm.

```bash
# Backend dependencies
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt -r data/requirements.txt

# Frontend dependencies
(cd frontend && npm ci)

# Seed the embedded local vector store with the bundled demo dataset
python data/ingest.py

# Run backend (:8080) and frontend (:5173)
./run.sh
```

Open <http://localhost:5173>. To use the larger real-player dataset instead of the small demo dataset, run:

```bash
python data/ingest.py --file real_players.json
```

For a production-like local run:

```bash
docker compose up --build
```

See [`deploy/DEPLOY.md`](deploy/DEPLOY.md) for Render, Docker, and smoke-test instructions.

## Verification

Useful local checks:

```bash
python -m compileall -q backend data fixtures scripts
pip install -r backend/requirements-dev.txt
(cd backend && python -m pytest -q tests)   # offline: API routes, legacy aliases, deploy paths
(cd backend && python -m app.committee.selftest)
python fixtures/validate.py
python data/verify.py
(cd frontend && npm ci && npm run lint && npm run build)
docker compose config --quiet
```

Browser and live-provider API end-to-end checks are documented in [`e2e/README.md`](e2e/README.md).

Provider telemetry is served at `/api/providers/stats` and `/api/providers/claims`. The original `/api/sponsors/stats` and `/api/sponsors/claims` paths remain as aliases with the same counters, so older clients keep working.

## Data and results

- `data/real_players.json` contains 2,155 player records assembled from FBref and Understat-derived season data, plus a small number of documented supplemental entries.
- `data/players.json` is a smaller deterministic demo dataset focused on USA and England.
- `docs/guardrails-report.md` records a 10-case defensive evaluation of the input-safety layer and the citation-verification design.
- Data provenance and manual additions are documented in `data/CURATED_STARS.md` and the scripts in `data/`.

These are hackathon-derived research/demo datasets, not official federation data and not professional scouting advice.

## Repository layout

```text
backend/    FastAPI application, committee engine, providers, vector-store adapter
data/       player datasets, ingestion, validation, and data-build scripts
deploy/     container entrypoint and deployment guide
docs/       hackathon submission archive and safety evaluation
e2e/        browser/API end-to-end scripts
fixtures/   prerecorded replay streams and validators
frontend/   React/Vite/Tailwind single-page application
scripts/    operational evaluation scripts
```

## Configuration

No secrets belong in git. Copy `.env.example` to `.env` only if you want to enable external providers:

```bash
cp .env.example .env
```

Leave values blank for keyless local operation. See `SECURITY.md` for credential-handling expectations.

## Project status and limitations

Built at the Sports World Cup Hackathon; continued as post-hackathon work. Known limitations:

- player statistics and availability are static snapshots;
- some defensive and goalkeeping rates are proxied from available source fields;
- live LLM, guardrail, cloud-vector, and voice behavior depends on external accounts and network access;
- replay mode is prerecorded and does not represent live model output;
- the project does not determine real-world squad selection or player quality.

## Contributing and security

- Contributing: [`CONTRIBUTING.md`](CONTRIBUTING.md)
- Security reports and secret-handling: [`SECURITY.md`](SECURITY.md)
