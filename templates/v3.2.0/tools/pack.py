#!/usr/bin/env python3
"""Validate, then zip the project as PROJECT_v<NNN>.zip next to the project folder. Usage: python3 tools/pack.py <root>"""
import re, subprocess, sys, zipfile
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}
SECRET = re.compile(r"(^\.env(?!\.example)|serviceaccount|client_secret|credentials.*\.json$|\.(pem|key)$)", re.I)


def skipped(rel):
    if SKIP_DIRS & set(rel.parts) or rel.suffix == ".zip":
        return True
    if rel.parts[:2] == ("DATA", "raw") and rel.name != ".gitkeep":
        return True
    return bool(SECRET.search(rel.name))


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if subprocess.run([sys.executable, str(root / "tools/validate.py"), str(root)]).returncode:
        sys.exit("pack aborted: fix validation errors first")
    ver = int(re.search(r"^\*\*Version:\*\*\s*(\d+)", (root / "ACTIVE_DOCS/STATE.md").read_text(encoding="utf-8"), re.M).group(1))
    out = root.parent / f"PROJECT_v{ver:03d}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(root.rglob("*")):
            rel = p.relative_to(root)
            if p.is_file() and not skipped(rel):
                z.write(p, Path(root.name) / rel)
    print("packed:", out)


if __name__ == "__main__":
    main()
