from pathlib import Path

from config import _ENV_TO_CONFIG


REPO_ROOT = Path(__file__).resolve().parent.parent
ENV_EXAMPLE_PATH = REPO_ROOT / ".env.example"


def _read_env_keys(path: Path) -> set[str]:
    keys: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _ = stripped.split("=", 1)
        keys.add(key.strip())
    return keys


def test_env_example_contains_all_config_mapped_keys():
    env_keys = _read_env_keys(ENV_EXAMPLE_PATH)
    missing = set(_ENV_TO_CONFIG.keys()) - env_keys
    assert not missing, (
        ".env.example is missing config-mapped env keys: "
        + ", ".join(sorted(missing))
    )
