"""Provider telemetry routes and their /api/sponsors/* compatibility aliases."""

from __future__ import annotations

import re

import pytest

from conftest import ROOT_DIR

NEW_STATS, OLD_STATS = "/api/providers/stats", "/api/sponsors/stats"
NEW_CLAIMS, OLD_CLAIMS = "/api/providers/claims", "/api/sponsors/claims"


def claims(stats: dict) -> tuple[int, int]:
    return stats["enkrypt"]["claims_verified"], stats["enkrypt"]["claims_flagged"]


@pytest.mark.parametrize("path", [NEW_STATS, OLD_STATS])
def test_stats_routes_return_snapshot(client, path):
    response = client.get(path)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"lyzr", "qdrant", "enkrypt"}
    assert {"calls", "last_ms"} <= set(body["lyzr"])
    assert {"searches", "recommends", "last_ms"} <= set(body["qdrant"])
    assert {"input_checks", "claims_verified", "claims_flagged"} <= set(body["enkrypt"])


def test_old_and_new_stats_are_identical(client):
    assert client.get(OLD_STATS).json() == client.get(NEW_STATS).json()


@pytest.mark.parametrize(
    ("post_path", "read_path"),
    [
        (NEW_CLAIMS, NEW_STATS),
        (NEW_CLAIMS, OLD_STATS),
        (OLD_CLAIMS, NEW_STATS),
        (OLD_CLAIMS, OLD_STATS),
    ],
)
def test_claims_on_either_route_update_shared_counters(client, post_path, read_path):
    before = claims(client.get(read_path).json())

    response = client.post(post_path, json={"verified": 3, "flagged": 2})

    assert response.status_code == 200
    assert claims(response.json()) == (before[0] + 3, before[1] + 2)
    assert claims(client.get(read_path).json()) == (before[0] + 3, before[1] + 2)
    assert client.get(OLD_STATS).json() == client.get(NEW_STATS).json()


@pytest.mark.parametrize("path", [NEW_CLAIMS, OLD_CLAIMS])
def test_claims_are_clamped_the_same_on_both_routes(client, path):
    before = claims(client.get(NEW_STATS).json())

    client.post(path, json={"verified": 10_000, "flagged": -5})
    assert claims(client.get(NEW_STATS).json()) == (before[0] + 200, before[1])

    client.post(path, json={})
    client.post(path, json={"verified": 0, "flagged": None})
    assert claims(client.get(NEW_STATS).json()) == (before[0] + 200, before[1])


@pytest.mark.parametrize("path", [NEW_CLAIMS, OLD_CLAIMS])
def test_claims_reject_non_object_body(client, path):
    assert client.post(path, json=[1, 2]).status_code == 422


def test_openapi_lists_both_paths_and_marks_aliases_deprecated(client):
    paths = client.get("/openapi.json").json()["paths"]

    for path, method in [(NEW_STATS, "get"), (NEW_CLAIMS, "post"), (OLD_STATS, "get"), (OLD_CLAIMS, "post")]:
        assert method in paths[path]
    assert paths[OLD_STATS]["get"].get("deprecated") is True
    assert paths[OLD_CLAIMS]["post"].get("deprecated") is True
    assert not paths[NEW_STATS]["get"].get("deprecated")

    # Same operation ids the original /api/sponsors/* routes had on main.
    assert paths[OLD_STATS]["get"]["operationId"] == "sponsors_stats_api_sponsors_stats_get"
    assert paths[OLD_CLAIMS]["post"]["operationId"] == "sponsors_claims_api_sponsors_claims_post"
    operation_ids = [op["operationId"] for item in paths.values() for op in item.values()]
    assert len(operation_ids) == len(set(operation_ids))


def test_every_api_path_the_frontend_calls_is_served(client):
    """Clients moved out of the26/ must still hit routes the backend serves."""
    served = set(client.get("/openapi.json").json()["paths"])
    called = set()
    for source in (ROOT_DIR / "frontend" / "src").rglob("*.ts*"):
        called.update(re.findall(r"['\"`](/api/[A-Za-z0-9_/\-]+)", source.read_text(encoding="utf-8")))

    assert {NEW_STATS, NEW_CLAIMS} <= called
    missing = {
        path for path in called
        if path not in served and not any(s.startswith(path.rstrip("/") + "/{") for s in served)
    }
    assert not missing, f"frontend calls unserved API paths: {sorted(missing)}"
