import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def lower_bounds():
    out = {}
    for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?>=([0-9][0-9.]*)", line.strip())
        if m:
            out[m.group(1).lower().replace("_", "-")] = tuple(int(x) for x in m.group(2).split("."))
    return out


def test_lower_bounds_exclude_versions_with_known_vulnerabilities():
    bounds = lower_bounds()
    assert bounds["pypdf"] >= (6, 21, 4)
    assert bounds["cryptography"] >= (49, 0)
    assert bounds["python-dotenv"] >= (1, 2, 2)


def test_every_dependency_has_an_upper_bound():
    lines = [ln for ln in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
             if ln.strip() and not ln.startswith("#") and not ln.startswith("tzdata")]
    assert all("<" in ln for ln in lines), [ln for ln in lines if "<" not in ln]
