#!/usr/bin/env python3
"""Fail if a released template changed or a version is undocumented. Checks what is committed or staged."""
import subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent


def git(*a):
    return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=True).stdout.strip()


tree = git("write-tree")
released = dict(l.split() for l in (root / "templates/RELEASES.tsv").read_text().splitlines() if l.strip())
folders = git("ls-tree", "--name-only", f"{tree}:templates").split()
folders = [f for f in folders if f.startswith("v")]
docs = {n: (root / n).read_text(encoding="utf-8") for n in ("README.md", "CHANGELOG.md")}
errors = [f"{v}: released but folder is missing" for v in released if v not in folders]
for v in folders:
    if v not in released:
        errors.append(f"{v}: not listed in templates/RELEASES.tsv")
    elif git("rev-parse", f"{tree}:templates/{v}") != released[v]:
        errors.append(f"{v}: released folder was changed; make a new version instead")
    errors += [f"{v}: not mentioned in {n}" for n, t in docs.items() if v not in t]
for e in errors:
    print("ERROR:", e)
print("repo check:", "FAILED" if errors else f"OK ({len(folders)} versions)")
sys.exit(1 if errors else 0)
