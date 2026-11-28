from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def test_ci_has_read_only_token_permissions():
    ci = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    assert ci["permissions"] == {"contents": "read"}


def _compose() -> dict:
    return yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))["services"]["assistant"]


def test_image_does_not_switch_user_so_existing_data_stays_writable():
    # an existing ./data was written by the root container of older versions; `git pull && up --build` must keep working
    lines = [ln.strip() for ln in (ROOT / "Dockerfile").read_text(encoding="utf-8").splitlines()]
    assert not any(ln.startswith("USER ") and ln != "USER root" for ln in lines)
    assert any("useradd" in ln and "10001" in ln for ln in lines)  # the optional unprivileged user exists


def test_compose_runs_as_root_by_default_and_as_app_uid_when_set():
    assert _compose()["user"] == "${APP_UID:-0}:${APP_GID:-0}"


def test_compose_keeps_only_the_capabilities_root_needs_for_data():
    compose = _compose()
    assert compose["cap_drop"] == ["ALL"]
    # without DAC_OVERRIDE root cannot write to a ./data owned by another uid
    assert sorted(compose["cap_add"]) == ["CHOWN", "DAC_OVERRIDE", "FOWNER"]
    assert "no-new-privileges:true" in compose["security_opt"]
    assert "./data:/app/data" in compose["volumes"]
