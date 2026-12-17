"""개발 환경 명세(docs/env.md)와 pyproject.toml, 실제 설치된 버전이 같은지 확인한다."""

import re
import tomllib
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ["mujoco", "numpy", "matplotlib", "scipy"]


def env_versions() -> dict[str, str]:
    """env.md 표에서 '이름 x.y.z' 를 읽는다. 예: MuJoCo 3.17.0, numpy 2.5.4"""
    text = (ROOT / "docs" / "env.md").read_text(encoding="utf-8")
    found = {}
    for name in PACKAGES:
        m = re.search(rf"{name}\s+(\d+\.\d+\.\d+)", text, re.IGNORECASE)
        assert m, f"env.md 에 {name} 버전이 없다"
        found[name] = m.group(1)
    return found


def pinned_versions() -> dict[str, str]:
    deps = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]
    return dict(d.split("==") for d in deps if "==" in d)


def test_pyproject_pins_match_env_md():
    assert pinned_versions() == env_versions()


def test_installed_versions_match_env_md():
    assert {p: version(p) for p in PACKAGES} == env_versions()
