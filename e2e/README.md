# End-to-end checks

These scripts expect the application to already be running locally.

## Browser check

```bash
./run.sh
```

In another terminal:

```bash
cd e2e
npm ci
npx playwright install chromium
npm test
```

The browser check drives the replay-safe UI flow and writes screenshots to `e2e/shots/`.

## API smoke check

`api_e2e.py` is a live-provider smoke test. It expects the backend on port 8080 with `LLM_PROVIDER=lyzr`, `GUARDRAILS_PROVIDER=enkrypt`, and `QDRANT_MODE=cloud`, plus valid provider credentials in the environment or `.env`.

```bash
pip install -r e2e/requirements.txt
python e2e/api_e2e.py
```

Do not commit credentials or generated provider output.
