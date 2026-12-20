"""Deployment configs must point at paths that exist after the26/ was flattened."""

from __future__ import annotations

import re

import yaml

from conftest import ROOT_DIR


def load(path):
    return yaml.safe_load((ROOT_DIR / path).read_text(encoding="utf-8"))


def services(blueprint):
    return {service["name"]: service for service in blueprint["services"]}


def test_render_backend_paths_exist():
    backend = services(load("render.yaml"))["the26-backend"]
    context = ROOT_DIR / backend["dockerContext"]
    assert context.resolve() == ROOT_DIR
    assert (ROOT_DIR / backend["dockerfilePath"]).is_file()
    assert backend["healthCheckPath"] == "/api/health"


def test_render_keeps_previous_provider_switches():
    env = {item["key"]: item.get("value") for item in services(load("render.yaml"))["the26-backend"]["envVars"]}
    assert (env["LLM_PROVIDER"], env["GUARDRAILS_PROVIDER"], env["QDRANT_MODE"], env["VOICE_PROVIDER"]) == (
        "lyzr", "enkrypt", "cloud", "deepgram",
    )
    secrets = {item["key"] for item in services(load("render.yaml"))["the26-backend"]["envVars"] if item.get("sync") is False}
    assert {"LYZR_API_KEY", "ENKRYPTAI_API_KEY", "QDRANT_URL", "QDRANT_API_KEY", "DEEPGRAM_API_KEY"} <= secrets


def test_render_frontend_build_paths_exist():
    frontend = services(load("render.yaml"))["the26-frontend"]
    build_dir = re.match(r"cd (\S+) &&", frontend["buildCommand"]).group(1)
    assert (ROOT_DIR / build_dir / "package.json").is_file()
    assert (ROOT_DIR / build_dir / "package-lock.json").is_file()
    assert frontend["staticPublishPath"].lstrip("./").startswith(build_dir + "/")
    destinations = [route["destination"] for route in frontend["routes"]]
    assert "https://the26-backend.onrender.com/api/*" in destinations


def test_backend_dockerfile_copy_sources_exist_in_root_context():
    dockerfile = (ROOT_DIR / "backend" / "Dockerfile").read_text(encoding="utf-8")
    sources = [line.split()[1] for line in dockerfile.splitlines() if line.startswith("COPY ")]
    assert sources
    for source in sources:
        assert (ROOT_DIR / source).exists(), source


def test_compose_build_contexts_exist():
    compose = load("docker-compose.yml")
    assert compose["name"] == "the26"  # keeps the pre-flattening volume name
    for service in compose["services"].values():
        build = service["build"]
        context = ROOT_DIR / build["context"]
        assert (context / build["dockerfile"]).is_file()


def test_no_config_still_points_into_the26():
    for path in ["render.yaml", "docker-compose.yml", "backend/Dockerfile", "frontend/Dockerfile", "run.sh", "run.ps1"]:
        text = (ROOT_DIR / path).read_text(encoding="utf-8")
        assert "the26/" not in text, path
