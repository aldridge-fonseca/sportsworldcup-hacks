# Contributing

Thanks for helping improve The 26.

## Development setup

1. Create a Python virtual environment and install backend/data dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r backend/requirements.txt -r data/requirements.txt
   ```

2. Install frontend dependencies:

   ```bash
   cd frontend
   npm ci
   ```

3. Seed local embedded Qdrant storage from the repository root:

   ```bash
   python data/ingest.py
   ```

4. Run the app:

   ```bash
   ./run.sh
   ```

## Contribution guidelines

- Open a pull request against the default branch; do not push directly to it.
- Keep changes focused and describe user-facing behavior in the PR.
- Do not commit `.env` files, credentials, generated vector stores, recordings, build output, or `node_modules`.
- Preserve the keyless local development path where possible.
- Update documentation when commands, environment variables, or architecture change.
- For frontend changes, run `npm run lint` and `npm run build` in `frontend/` when possible.
- For backend changes, at minimum run Python compile checks and exercise relevant API behavior when possible.

## Data changes

Player data is source-sensitive. Document provenance and transformations in `data/`; do not present projected, partial, or proxy statistics as official measurements.
