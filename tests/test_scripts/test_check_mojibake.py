import importlib.util
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "scripts" / "check_mojibake.py"


def test_suspicious_patterns_block_is_ascii_only():
    source = SCRIPT_PATH.read_text(encoding="utf-8")
    marker = "SUSPICIOUS_PATTERNS = ["
    start = source.index(marker)
    end = source.index("]", start)
    block = source[start:end]

    assert "\\u" in block or "chr(" in block
    assert all(ord(ch) < 128 for ch in block), (
        "SUSPICIOUS_PATTERNS should avoid non-ASCII literals to prevent "
        "mojibake reintroduction in source code."
    )


def test_suspicious_patterns_value_kept_unchanged():
    spec = importlib.util.spec_from_file_location("check_mojibake", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)

    assert module.SUSPICIOUS_PATTERNS == [
        "\uFFFD",
        "\u9369",
        "\u6D63\u72B3",
        "\u951B",
        "\u9286",
        "\u9983",
        "\u922B",
    ]
