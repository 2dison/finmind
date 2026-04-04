from __future__ import annotations

from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
CHECK_DIRS = [
    "agents",
    "backtest",
    "data",
    "llm",
    "notification",
    "pipeline",
    "scheduler",
    "storage",
    "tests",
]
CHECK_FILES = {"main.py", "config.py", "README.md"}

# Common mojibake markers seen in UTF-8/GBK mis-decoding.
# Keep the source ASCII-only to avoid editor/terminal encoding pollution.
SUSPICIOUS_PATTERNS = [
    chr(0xFFFD),  # replacement character
    chr(0x9369),
    "".join(chr(cp) for cp in (0x6D63, 0x72B3)),
    chr(0x951B),
    chr(0x9286),
    chr(0x9983),
    chr(0x922B),
]


def iter_target_files() -> list[Path]:
    files: list[Path] = []
    for rel in CHECK_DIRS:
        root = REPO_ROOT / rel
        if not root.exists():
            continue
        files.extend([p for p in root.rglob("*") if p.is_file()])

    for name in CHECK_FILES:
        p = REPO_ROOT / name
        if p.exists() and p.is_file():
            files.append(p)
    return files


def scan_file(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return ["<non-utf8-file>"]

    hits: list[str] = []
    for marker in SUSPICIOUS_PATTERNS:
        if marker in text:
            hits.append(marker)
    return hits


def main() -> int:
    failures: list[tuple[Path, list[str]]] = []
    for f in iter_target_files():
        hits = scan_file(f)
        if hits:
            failures.append((f, hits))

    if not failures:
        print("Mojibake check passed.")
        return 0

    print("Mojibake check failed. Suspicious files:")
    for f, hits in failures:
        rel = f.relative_to(REPO_ROOT)
        print(f"- {rel}: {', '.join(hits)}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
