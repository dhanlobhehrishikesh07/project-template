#!/usr/bin/env python3
"""Finds stale or missing documentation. Standard library only.

A document declares the code it describes on one line:
    <!-- covers: CODE/app/*.py, CODE/main.py | verified: 0123456789ab -->

  python tools/docguard.py                 report problems (exit 0: warnings only)
  python tools/docguard.py --strict        exit 1 if there is any problem
  python tools/docguard.py stamp DOC.md    after checking DOC against the code, record it
Add --root <folder> to check another project.
"""
import fnmatch, hashlib, os, re, subprocess, sys, urllib.parse
from pathlib import Path

CODE_EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".kt", ".c", ".h", ".cpp", ".cs", ".go", ".rs", ".swift", ".ino"}
SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
FROZEN = {"archive", "ARCHIVE", "PASSIVE_DOCS", "templates"}
MARK = re.compile(r"<!--\s*covers:\s*([^|>]+?)\s*(?:\|\s*verified:\s*([0-9a-f]*)\s*)?-->")


def files(root):
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "-co", "--exclude-standard"],
                             capture_output=True, check=True).stdout.decode("utf-8")
        names = [n for n in out.split("\0") if n and (root / n).is_file()]
    except (OSError, subprocess.CalledProcessError):
        names = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
    return sorted(set(names))


def prose(text):
    """Text without code blocks and inline code, so examples are not read as real."""
    return re.sub(r"`[^`\n]*`", "", re.sub(r"^ *(```+|~~~+).*?^ *\1", "", text, flags=re.M | re.S))


def fingerprint(root, names):
    h = hashlib.sha256()
    for n in names:
        h.update(n.encode() + b"\0" + (root / n).read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()[:12]


def matched(patterns, code):
    pats = [p.strip() for p in patterns.split(",") if p.strip()]
    return [n for n in code if any(fnmatch.fnmatchcase(n, p) for p in pats)]


def scan(root):
    every = files(root)
    live = [n for n in every if not SKIP & set(n.split("/"))]
    code = [n for n in live if Path(n).suffix in CODE_EXT and not FROZEN & set(n.split("/"))]
    problems, covered = [], set()
    for n in live:
        if not n.endswith(".md") or FROZEN & set(n.split("/")):
            continue
        text = prose((root / n).read_text(encoding="utf-8", errors="replace"))
        for patterns, stamp in MARK.findall(text):
            hit = matched(patterns, code)
            covered.update(hit)
            if not hit:
                problems.append(("MISSING CODE", n, "nothing matches: " + patterns))
            elif stamp != fingerprint(root, hit):
                problems.append(("STALE", n, "covered code changed or was never verified"))
        for link in re.findall(r"\]\(([^)#\s]+)", text):
            if not re.match(r"[a-z]+:", link) and not (root / n).parent.joinpath(urllib.parse.unquote(link)).exists():
                problems.append(("BROKEN LINK", n, link))
    for n in code:
        in_scope = n.startswith("CODE/") if (root / "CODE").is_dir() else not n.startswith("tools/")
        if in_scope and n not in covered and "tests" not in n.split("/") and not Path(n).name.startswith("test_"):
            problems.append(("UNDOCUMENTED", n, "no document covers this file"))
    for n in every:
        if len(n) > 160:
            problems.append(("LONG PATH", n, "may fail to clone on Windows"))
        if "node_modules" in n.split("/"):
            problems.append(("COMMITTED PACKAGES", "node_modules", "add it to .gitignore"))
            break
    return problems


def stamp(root, doc):
    path = root / doc
    text = path.read_text(encoding="utf-8")
    code = [n for n in files(root) if Path(n).suffix in CODE_EXT and not (SKIP | FROZEN) & set(n.split("/"))]
    done = []

    def new(m):
        hit = matched(m.group(1), code)
        if not hit:
            return m.group(0)
        done.append(1)
        return "<!-- covers: %s | verified: %s -->" % (m.group(1).strip(), fingerprint(root, hit))

    lines, fence = text.split("\n"), False
    for i, line in enumerate(lines):
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        elif not fence and line.lstrip().startswith("<!--"):
            lines[i] = MARK.sub(new, line)
    path.write_bytes("\n".join(lines).encode("utf-8"))
    print("stamped %s (%d)" % (doc, len(done)))
    return 0 if done else 1


def main(args):
    root = Path(".")
    if "--root" in args:
        i = args.index("--root")
        root = Path(args[i + 1])
        del args[i:i + 2]
    root = root.resolve()
    if args[:1] == ["stamp"]:
        return max([stamp(root, d) for d in args[1:]] or [1])
    problems = scan(root)
    for kind, where, why in problems:
        prefix = "::warning file=%s::" % where if os.environ.get("GITHUB_ACTIONS") else ""
        print("%s%s: %s (%s)" % (prefix, kind, where, why))
    print("docguard: %d problem(s)" % len(problems))
    return 1 if problems and "--strict" in args else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
