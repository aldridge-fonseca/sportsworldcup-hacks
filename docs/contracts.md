# Project contracts

This document consolidates the implementation contracts referenced throughout the codebase. It describes the current application boundary; it is not a claim that every provider integration is configured in every deployment.

## §1 Player record

A player payload is a JSON object with these required fields:

- `player_id`: stable lowercase identifier such as `usa-0001`
- `name`, `nation`, `club`, `league`, `position`
- `pos_group`: one of `GK`, `DEF`, `MID`, `FWD`
- `age`, `minutes`
- `stats`: counting statistics keyed at least by `goals`, `assists`, `xg`, `xa`, `key_passes`, `prog_carries`, `tackles`, `press_regains`
- `per90`: per-90 rates for the same core keys, consistent with `stats / minutes * 90` within rounding tolerance
- `percentiles`: integer percentile values in `0..100`
- `history`: prior-season summaries keyed by season name
- `availability`: `{ "status": "fit" | "doubt" | "out", "note": string }`
- `profile_text`: short provenance/scouting context used by generators

## §2 Vector store

Player records are stored in Qdrant collection `players` as full payloads. Each point has deterministic UUID identity and three named cosine vectors:

- `style`: 16 dimensions
- `form`: 8 dimensions
- `durability`: 4 dimensions

The backend adapter exposes player lookup, nation-pool listing, filtered search, replacement recommendation, and full scrolling for explorer facets. Local mode uses embedded storage under `backend/qdrant_local/`; cloud mode uses `QDRANT_URL` and optional `QDRANT_API_KEY`.

## §3 Squad selection

A legal squad contains exactly 26 players:

- 3 goalkeepers (`GK-1..3`)
- 9 defenders (`DEF-1..9`)
- 8 midfielders (`MID-1..8`)
- 6 forwards (`FWD-1..6`)

The committee auto-fills 23 slots and debates 3 contested slots. Each debated pick records dissent. A nation is committee-ready when its pool has enough players in every position group to field a legal squad.

The optional Sporting Director brief has four 0..1 axes (`press`, `youth`, `flair`, `durability`, all defaulting to `0.5`) plus an optional opponent nation. The brief influences selection weighting but does not change the squad-shape contract.

## §4 Providers

Providers are environment-selectable and keyless by default.

- LLM: `mock` template committee or `lyzr`
- Guardrails: `mock` local verification or `enkrypt`
- Vector store: `local` embedded Qdrant or `cloud`
- Voice: `none` or `deepgram`

Generated statistical claims use inline markers of the form `[[cite:player_id.path=value]]`. Verification resolves the marker against the referenced player payload and compares the numeric value within a small tolerance. Truthy guardrail detector summaries, including non-empty lists or dictionaries, count as flagged input.

## §5 Server-sent events

Streams emit one JSON object per SSE `data:` frame. Event types:

- `phase`: `{phase,label}` for `convening`, `autopicks`, `debate`, `verdict`, or `whatif`
- `step_start`: `{id,tool,detail}`
- `step_done`: `{id,result_summary,raw}`
- `player`: `{player,slot,auto}`
- `argument`: `{agent,spot,player_id,text,claims}`
- `dissent`: `{agent:"advocate",spot,for_player_id,text,claims}`
- `pick`: `{spot,player_id,rationale,dissent_recorded}`
- `text`: `{chunk}`
- `done`
- `error`: `{message}`

`step_done.id` must match a prior `step_start.id`. Tool names currently used are `qdrant.search`, `qdrant.recommend`, `guardrails.verify`, and `lyzr.run`.

## §6 HTTP API

Primary endpoints:

- `GET /api/health`
- `GET /api/nations`
- `GET /api/players?nation=...`
- `GET /api/committee/select/stream?nation=...`
- `GET /api/committee/whatif/stream?nation=...&player_id=...`
- `GET /api/scout/stream?q=...`
- `GET /api/explorer/pool?nation=...`
- `GET /api/explorer/player/{player_id}`
- `GET /api/explorer/similar/{player_id}`
- `GET /api/explorer/facets`
- `GET /api/providers/stats` (alias: `GET /api/sponsors/stats`)
- `POST /api/providers/claims` (alias: `POST /api/sponsors/claims`)
- `GET /api/replay/select?nation=...`

All committee and scout streams use SSE. Explorer and metadata endpoints return JSON.

The `/api/sponsors/*` paths are the original names of the telemetry endpoints. They remain as deprecated aliases that share the same handlers and counters as `/api/providers/*`; new clients should use `/api/providers/*`.

## §7 Replay fixtures

Replay files are newline-delimited JSON SSE payloads in `fixtures/`. A valid full-selection replay:

1. follows the event schema in §5;
2. progresses through `convening`, `autopicks`, `debate`, and `verdict`;
3. fills exactly the legal 26 slots in §3, with 23 automatic and 3 debated fills;
4. contains exactly 3 picks, each with matching dissent;
5. cites only player data emitted earlier in the stream;
6. ends with one `done` event.

Validate fixtures with:

```bash
python fixtures/validate.py
```

## §8 Frontend behavior

The frontend is a React/Vite/Tailwind single-page application. In development it proxies `/api` to the FastAPI backend on port 8080. It renders committee streams incrementally, groups the squad board by the §3 slots, exposes explorer and scout modes, and badges citation claims from their verification state.

Replay resilience is part of the interface contract: if the backend is unreachable, the UI can use bundled replay data instead of failing the demonstration. User interaction interrupts automated demo playback.
