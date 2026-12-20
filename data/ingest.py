"""ingest.py — load players.json into Qdrant collection `players` (docs/contracts.md §2).

Default (keyless): embedded local Qdrant on disk at backend/qdrant_local/
(resolved relative to this file, so it works from any CWD).

Cloud mode:  set QDRANT_MODE=cloud + QDRANT_URL (+ QDRANT_API_KEY).

- Named vectors: style(16) / form(8) / durability(4), cosine distance, built
  deterministically by vectors.py (no embedding model needed).
- Payload = full player object. Payload indexes on nation / pos_group / age.
- Idempotent: the collection is dropped and recreated on every run.
- Point IDs: deterministic UUID5 of player_id (player_id itself stays in payload).

Run:  python ingest.py [--file real_players.json]
"""

from __future__ import annotations

import argparse
import json
import os
import uuid
from pathlib import Path

from qdrant_client import QdrantClient, models

from vectors import VECTOR_SIZES, build_all_vectors

HERE = Path(__file__).resolve().parent            # data
DEFAULT_LOCAL_QDRANT_PATH = HERE.parent / "backend" / "qdrant_local"
PLAYERS_JSON = HERE / "players.json"
COLLECTION = "players"


def local_qdrant_path() -> Path:
    """Resolve QDRANT_LOCAL_PATH relative to the repository root, not the cwd."""
    configured = Path(os.environ.get("QDRANT_LOCAL_PATH", str(DEFAULT_LOCAL_QDRANT_PATH)))
    return configured if configured.is_absolute() else (HERE.parent / configured).resolve()


def _dotenv_value(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def load_dotenv_defaults() -> None:
    """Fill os.environ from .env for any unset keys (no dependency).

    The root .env wins; a leftover the26/.env from before the repository was
    flattened is read afterwards so existing local setups keep working.
    """
    for env_path in (HERE.parent / ".env", HERE.parent / "the26" / ".env"):
        if not env_path.is_file():
            continue
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), _dotenv_value(v))


def point_id_for(player_id: str) -> str:
    """Deterministic UUID for a player_id (Qdrant point ids must be int or UUID)."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"the26/{player_id}"))


def make_client() -> QdrantClient:
    """Embedded local client by default; cloud client when QDRANT_MODE=cloud."""
    if os.environ.get("QDRANT_MODE", "local").lower() == "cloud":
        url = os.environ.get("QDRANT_URL")
        if not url:
            raise RuntimeError("QDRANT_MODE=cloud requires QDRANT_URL (and usually QDRANT_API_KEY).")
        return QdrantClient(url=url, api_key=os.environ.get("QDRANT_API_KEY"))
    path = local_qdrant_path()
    path.mkdir(parents=True, exist_ok=True)
    return QdrantClient(path=str(path))


def recreate_collection(client: QdrantClient) -> None:
    """Drop + create `players` with the three named vectors (idempotent)."""
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(
        collection_name=COLLECTION,
        vectors_config={
            name: models.VectorParams(size=size, distance=models.Distance.COSINE)
            for name, size in VECTOR_SIZES.items()
        },
    )
    client.create_payload_index(COLLECTION, "nation", models.PayloadSchemaType.KEYWORD)
    client.create_payload_index(COLLECTION, "pos_group", models.PayloadSchemaType.KEYWORD)
    client.create_payload_index(COLLECTION, "age", models.PayloadSchemaType.INTEGER)
    client.create_payload_index(COLLECTION, "league", models.PayloadSchemaType.KEYWORD)
    # player_id is filtered on by the backend (get_player / find_replacements) —
    # cloud mode requires an index for filterable fields (local mode does not enforce this).
    client.create_payload_index(COLLECTION, "player_id", models.PayloadSchemaType.KEYWORD)
    client.create_payload_index(COLLECTION, "name", models.PayloadSchemaType.KEYWORD)
    client.create_payload_index(COLLECTION, "search_aliases", models.PayloadSchemaType.KEYWORD)


def main() -> None:
    ap = argparse.ArgumentParser(description="Ingest a players JSON file into Qdrant.")
    ap.add_argument("--file", default=str(PLAYERS_JSON),
                    help="players JSON array to ingest (default: players.json)")
    args = ap.parse_args()
    load_dotenv_defaults()
    src = Path(args.file)
    if not src.is_absolute():
        src = HERE / src
    players = json.loads(src.read_text(encoding="utf-8"))
    print(f"Loaded {len(players)} players from {src.name}")
    client = make_client()
    try:
        recreate_collection(client)
        points = [
            models.PointStruct(
                id=point_id_for(p["player_id"]),
                vector=build_all_vectors(p),
                payload=p,  # full player object (vectors are separate, per contract)
            )
            for p in players
        ]
        # upsert in batches to stay friendly to cloud mode
        for i in range(0, len(points), 64):
            client.upsert(COLLECTION, points=points[i:i + 64], wait=True)
        count = client.count(COLLECTION, exact=True).count
        mode = os.environ.get("QDRANT_MODE", "local")
        target = os.environ.get("QDRANT_URL", str(local_qdrant_path()))
        print(f"Ingested {count} players into '{COLLECTION}' ({mode} mode -> {target})")
    finally:
        client.close()  # release the embedded-storage lock (important on Windows)


if __name__ == "__main__":
    main()
