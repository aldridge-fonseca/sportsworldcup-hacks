# Deploying The 26

The application is keyless-capable: with no provider secrets it runs the template committee, local citation verification, and embedded Qdrant storage. External providers only upgrade the deployment.

Never commit provider keys. Use a local `.env` or deployment-platform secret variables.

## Docker Compose

From the repository root:

```bash
docker compose up --build
```

- Frontend: <http://localhost:5173>
- Backend health: <http://localhost:8080/api/health>

The backend container seeds embedded Qdrant storage on first boot when `QDRANT_MODE` is not `cloud`. The `qdrant_local` compose volume persists that generated store between restarts.

## Render blueprint

`render.yaml` lives at the repository root so Render can discover it directly.

1. In Render, choose **New → Blueprint** and select this repository.
2. Review the two proposed services:
   - `the26-backend`: Docker web service built from `backend/Dockerfile` with repository-root build context.
   - `the26-frontend`: static site built from `frontend/` with `/api/*` rewritten to the backend service.
3. The blueprint keeps the provider switches it had before the repository was flattened (`LLM_PROVIDER=lyzr`, `GUARDRAILS_PROVIDER=enkrypt`, `QDRANT_MODE=cloud`, `VOICE_PROVIDER=deepgram`), so an existing deployment keeps its configuration. Provide the matching `sync: false` secrets in the Render dashboard. For a keyless deployment, change those four values to `mock`, `mock`, `local` and `none` instead; `QDRANT_MODE=cloud` needs `QDRANT_URL`.
4. If the backend service is renamed, update the frontend rewrite destination in `render.yaml`.

An existing Render deployment created from the old `the26/` layout picks up the new paths (`backend/Dockerfile`, repository-root Docker context, `frontend/`) from the root `render.yaml` on its next blueprint sync. A service configured by hand in the dashboard instead needs the same paths updated there.

## Raw Docker

```bash
docker build -f backend/Dockerfile -t the26-backend .
docker run --rm -p 8080:8080 the26-backend

cd frontend
docker build -t the26-frontend .
docker run --rm -p 5173:80 -e BACKEND_URL=http://host.docker.internal:8080 the26-frontend
```

`BACKEND_URL` must be `scheme://host[:port]` with no trailing slash or path. The frontend container also honors `PORT` for platforms that inject one.

## External provider configuration

Copy `.env.example` to `.env` for local development, or configure the same names in your deployment platform:

- `LLM_PROVIDER=lyzr`, `LYZR_API_KEY`, `LYZR_AGENT_ID`
- `GUARDRAILS_PROVIDER=enkrypt`, `ENKRYPTAI_API_KEY`
- `QDRANT_MODE=cloud`, `QDRANT_URL`, `QDRANT_API_KEY`
- `VOICE_PROVIDER=deepgram`, `DEEPGRAM_API_KEY`

For Qdrant Cloud, ingest the desired dataset once before using the deployment:

```bash
QDRANT_MODE=cloud QDRANT_URL=<cluster-url> QDRANT_API_KEY=<key> python data/ingest.py --file real_players.json
```

## Smoke-test checklist

Replace `$BASE` with the frontend or backend origin.

```bash
curl -s "$BASE/api/health"
curl -s "$BASE/api/nations"
curl -N -s "$BASE/api/committee/select/stream?nation=USA"
curl -N -s "$BASE/api/scout/stream?q=high+pressing+midfielder+under+25"
curl -N -s "$BASE/api/replay/select?nation=USA"
```

Then open the frontend, choose USA, confirm the squad board fills, and inspect citation badges in committee arguments.

| Symptom | Likely fix |
|---|---|
| `/api/health` shows cloud mode but streams fail | Ingest the cloud Qdrant cluster first |
| SSE connects then stalls | Disable proxy buffering for `/api` |
| Frontend loads but `/api` returns 404 | Check the backend rewrite destination |
| Render free instance cold-starts | Hit `/api/health` before demoing or use a paid plan |
