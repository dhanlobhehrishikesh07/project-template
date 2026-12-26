#!/usr/bin/env python3
"""Validate, then zip the project as PROJECT_v<NNN>.zip next to the project folder. Usage: python3 tools/pack.py <project_root>"""
import re, subprocess, sys, zipfile
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
if subprocess.run([sys.executable, str(root / "tools/validate.py"), str(root)]).returncode:
    sys.exit("pack aborted: fix validation errors first")
ver = int(re.search(r"^\*\*Version:\*\*\s*(\d+)", (root / "ACTIVE_DOCS/STATE.md").read_text(encoding="utf-8"), re.M).group(1))
out = root.parent / f"PROJECT_v{ver:03d}.zip"
skip = {".git", "node_modules", "__pycache__"}
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(root.rglob("*")):
        if p.is_file() and not any(s in p.parts for s in skip) and p.suffix != ".zip":
            z.write(p, Path(root.name) / p.relative_to(root))
print("packed:", out)
