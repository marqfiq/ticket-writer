#!/usr/bin/env python3
"""
Build dist/ticket-writer.zip: the skill folder, ready to upload to Claude
(in the Skills section of its settings) or to unzip into any agent's skills folder.

Usage: python3 scripts/package.py
"""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "ticket-writer"
DIST = ROOT / "dist"


def main() -> None:
    DIST.mkdir(exist_ok=True)
    out = DIST / "ticket-writer.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(SKILL.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                zf.write(path, Path("ticket-writer") / path.relative_to(SKILL))
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
