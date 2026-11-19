from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def test_ci_has_read_only_token_permissions():
    ci = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    assert ci["permissions"] == {"contents": "read"}


def test_container_does_not_run_as_root():
    lines = [ln.strip() for ln in (ROOT / "Dockerfile").read_text(encoding="utf-8").splitlines()]
    users = [ln for ln in lines if ln.startswith("USER ")]
    assert users and users[-1] != "USER root"
    assert any("chown" in ln and "/app/data" in ln for ln in lines)  # the data volume stays writable


def test_compose_sets_a_non_root_user_and_drops_privileges():
    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))["services"]["assistant"]
    assert compose["user"].startswith("${APP_UID:-10001}")
    assert compose["cap_drop"] == ["ALL"]
    assert "no-new-privileges:true" in compose["security_opt"]
    assert "./data:/app/data" in compose["volumes"]
