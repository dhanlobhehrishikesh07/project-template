#!/usr/bin/env python3
"""Check the project folder is consistent. Usage: python3 tools/validate.py <project_root>
Exit code 1 if any ERROR. Doc lag only warns (it must never block delivering a zip)."""
import re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rlib

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
errors, warns = [], []
err, warn = errors.append, warns.append
A = root / "ACTIVE_DOCS"

required = ["START_HERE.md", "PROMPT.txt", "HOW_TO_USE.md", "CODE", "DELIVERABLES/INDEX.md",
            "ARCHIVE/retired_sessions", "ACTIVE_DOCS/STATE.md", "ACTIVE_DOCS/QUEUE.md",
            "ACTIVE_DOCS/PROJECT_MAP.md", "ACTIVE_DOCS/DECISIONS.md", "ACTIVE_DOCS/README.md",
            "ACTIVE_DOCS/ROADMAP.md", "ACTIVE_DOCS/CHANGELOG.md", "ACTIVE_DOCS/USAGE_LOG.md",
            "ACTIVE_DOCS/VERIFICATION.md", "ACTIVE_DOCS/PROBLEMS.md", "ACTIVE_DOCS/DESIGN.md", "ACTIVE_DOCS/TEST_BASELINE.md",
            "ACTIVE_DOCS/sessions/TEMPLATE_SESSION_NOTE.md", "ACTIVE_DOCS/tasks/TEMPLATE_TASK_CARD.md",
            "tools/rlib.py", "tools/research.py", "tools/pack.py"]
for r in required:
    if not (root / r).exists():
        err(f"missing: {r}")

# ---------- STATE ----------
def field(text, name):
    m = re.search(rf"^\*\*{re.escape(name)}:\*\*[ \t]*(.*?)[ \t]*$", text, re.M)
    return m.group(1) if m else None

state_p = A / "STATE.md"
lag_actual = None
if state_p.exists():
    st = re.sub(r"<!--.*?-->", "", state_p.read_text(encoding="utf-8"), flags=re.S)
    if not re.fullmatch(r"\d+", field(st, "Version") or ""):
        err("STATE.md: missing '**Version:** <number>'")
    status = field(st, "Status") or ""
    if status not in ("READY", "IN PROGRESS", "INTERRUPTED"):
        err(f"STATE.md: Status must be READY, IN PROGRESS or INTERRUPTED (got '{status}')")
    if status != "READY":
        rp = st.split("## Resume point")[-1].split("##")[0]
        if "none." in rp or not rp.strip():
            warn("STATE.md: Status is not READY but Resume point looks empty")
    if (field(st, "Audit due") or "") not in ("yes", "no"):
        err("STATE.md: 'Audit due' must be yes or no")
    for f in ("Docs current through", "Code at"):
        if field(st, f) is None:
            err(f"STATE.md: missing '**{f}:**'")
    if "YYYY-MM-DD" in (field(st, "Last updated") or ""):
        warn("STATE.md: timestamp still a placeholder")
    if len(st.splitlines()) > 60:
        warn(f"STATE.md is {len(st.splitlines())} lines; keep it under ~60 (move detail to Tier B docs)")
    sec = re.search(r"## Unfolded session notes\n(.*?)(?=\n## |\Z)", st, re.S)
    listed = set(re.findall(r"SESSION_[\w\-]+\.md", sec.group(1))) if sec else set()
    actual = {p.name for p in (A / "sessions").glob("SESSION_*.md")}
    for n in sorted(actual - listed):
        err(f"note exists but not listed in STATE unfolded list: {n}")
    for n in sorted(listed - actual):
        err(f"STATE lists a note that is not in ACTIVE_DOCS/sessions/: {n}")
    lag_actual = len(actual)
    lag_field = field(st, "Doc lag")
    if not re.fullmatch(r"\d+", lag_field or ""):
        err("STATE.md: missing '**Doc lag:** <number>'")
    elif int(lag_field) != lag_actual:
        err(f"STATE.md: Doc lag is {lag_field} but {lag_actual} session notes exist")
    if lag_actual >= 6:
        warn(f"DOC LAG {lag_actual}: coding is gated; run a DOC session (user can override with `force`)")
    elif lag_actual >= 3:
        warn(f"DOC LAG {lag_actual}: next session must be DOC mode")

# ---------- QUEUE + CARDS ----------
def norm_paths(v):
    out = []
    for item in (v or "").split(";"):
        item = re.sub(r"\(.*?\)", "", item).strip()
        if item and item.lower() != "none":
            out.append(item)
    return out

def overlap(a, b):
    if a == b: return True
    if a.endswith("/") and b.startswith(a): return True
    if b.endswith("/") and a.startswith(b): return True
    return False

def any_overlap(xs, ys):
    return [(x, y) for x in xs for y in ys if overlap(x, y)]

qline = re.compile(r"^- \[( |~|x)\] (T\d+) \| W(\d+) \| ([SM]) \| deps: (.*?) \| (.+)$")
tasks = {}
q = A / "QUEUE.md"
if q.exists():
    for ln in q.read_text(encoding="utf-8").splitlines():
        if not ln.startswith("- ["):
            continue
        m = qline.match(ln)
        if not m:
            err(f"QUEUE.md: malformed line: {ln[:70]}")
            continue
        mark, tid, wave, size, deps, title = m.groups()
        if tid in tasks:
            err(f"QUEUE.md: duplicate task id {tid}")
        d = [x.strip() for x in deps.split(",") if x.strip() and x.strip().lower() != "none"]
        tasks[tid] = dict(mark=mark, wave=int(wave), deps=d, size=size)
    if sum(1 for t in tasks.values() if t["mark"] == "~") > 1:
        err("QUEUE.md: more than one task in progress")

need = ["ID", "Detail", "Wave", "Depends", "Size", "Must read", "May search", "Writes", "Interfaces", "Acceptance"]
stub_need = ["ID", "Detail", "Wave", "Depends", "Size"]
for tid, t in tasks.items():
    cp = A / "tasks" / f"{tid}.md"
    if not cp.exists():
        err(f"{tid}: missing card ACTIVE_DOCS/tasks/{tid}.md")
        continue
    ct = cp.read_text(encoding="utf-8")
    c = {k: (re.search(rf"^{re.escape(k)}:[ \t]*(.*?)[ \t]*$", ct, re.M) or [None, None])[1] for k in need}
    t["card"] = c
    detail = c["Detail"]
    if detail not in ("full", "stub"):
        err(f"{tid}: card 'Detail' must be full or stub"); continue
    for k in (need if detail == "full" else stub_need):
        if not c[k]:
            err(f"{tid}: card missing '{k}:'")
    if c["ID"] and c["ID"] != tid: err(f"{tid}: card ID says {c['ID']}")
    if c["Wave"] and c["Wave"] != str(t["wave"]): err(f"{tid}: wave differs between QUEUE (W{t['wave']}) and card (W{c['Wave']})")
    cd = {x.strip() for x in (c["Depends"] or "").split(",") if x.strip() and x.strip().lower() != "none"}
    if cd != set(t["deps"]): err(f"{tid}: deps differ between QUEUE and card")
    if c["Size"] and c["Size"] != t["size"]: err(f"{tid}: size differs between QUEUE and card")
    if detail == "full":
        t["reads"], t["writes"] = norm_paths(c["Must read"]), norm_paths(c["Writes"])
        if len(t["writes"]) > 5: warn(f"{tid}: {len(t['writes'])} files in Writes; split the task (limit ~5)")
        if t["mark"] != "x":
            for p in t["reads"]:
                if not (root / p).exists():
                    warn(f"{tid}: Must read path not found (stale hint?): {p}")
            for p in norm_paths(c["May search"]):
                if not (root / p).exists():
                    warn(f"{tid}: May search path not found: {p}")

for tid, t in tasks.items():
    for d in t["deps"]:
        if d not in tasks: err(f"{tid}: depends on unknown task {d}")
        elif tasks[d]["wave"] >= t["wave"]: err(f"{tid}: wave W{t['wave']} must be greater than dependency {d} (W{tasks[d]['wave']})")

open_t = {k: v for k, v in tasks.items() if v["mark"] != "x"}
if open_t:
    low = min(v["wave"] for v in open_t.values())
    for k, v in open_t.items():
        if v["wave"] == low and v.get("card") and v["card"].get("Detail") == "stub":
            err(f"{k}: lowest unfinished wave (W{low}) needs a full card, not a stub")
by_wave = {}
for k, v in open_t.items():
    if "writes" in v: by_wave.setdefault(v["wave"], []).append(k)
for w, ids in by_wave.items():
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            ta, tb = open_t[a], open_t[b]
            for x, y in any_overlap(ta["writes"], tb["writes"]):
                err(f"W{w}: {a} and {b} both write {x} / {y}; not independent")
            for x, y in any_overlap(ta["writes"], tb["reads"]) + any_overlap(tb["writes"], ta["reads"]):
                err(f"W{w}: {a}/{b} write a file the other must read ({x} / {y}); not independent")

# ---------- research track ----------
r_err, r_warn, gate_all = rlib.check_research(root)
errors.extend(r_err)
warns.extend(r_warn)
for tid, t in tasks.items():
    cp = A / "tasks" / f"{tid}.md"
    if not cp.exists():
        continue
    gv = rlib.card_fields(cp.read_text(encoding="utf-8")).get("Gate", "none")
    for gid in rlib.split_ids(gv):
        if gid not in gate_all:
            err(f"{tid}: Gate {gid} is not a known gate")
        elif gate_all[gid]["status"] == "pending" and t["mark"] in ("~", "x"):
            err(f"{tid}: marked {'in progress' if t['mark'] == '~' else 'done'} but gate {gid} is still pending (research decides first)")

# ---------- verification + problems ----------
vp = A / "VERIFICATION.md"
if vp.exists():
    rows = set(re.findall(r"^\|\s*(T\d+)\s*\|", vp.read_text(encoding="utf-8"), re.M))
    for tid, t in tasks.items():
        if t["mark"] == "x" and tid not in rows:
            err(f"{tid}: done but has no row in VERIFICATION.md")
pp = A / "PROBLEMS.md"
if pp.exists():
    ids = re.findall(r"^\|\s*(P\d+)\s*\|", pp.read_text(encoding="utf-8"), re.M)
    for i in sorted({i for i in ids if ids.count(i) > 1}):
        err(f"PROBLEMS.md: duplicate id {i}")

# ---------- secrets ----------
pats = [re.compile(r"(?i)\b(api[_-]?key|secret|passw(or)?d|token)\b\s*[:=]\s*['\"]?[A-Za-z0-9_\-/+]{12,}"),
        re.compile(r"AKIA[0-9A-Z]{16}"), re.compile(r"sk-[A-Za-z0-9\-_]{20,}"),
        re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")]
skip = {".git", "node_modules", "__pycache__", "ARCHIVE"}
for p in root.rglob("*"):
    if not p.is_file() or any(s in p.parts for s in skip) or p.stat().st_size > 1_000_000:
        continue
    try: t = p.read_text(encoding="utf-8")
    except Exception: continue
    if any(x.search(t) for x in pats):
        err(f"possible secret in: {p.relative_to(root)}")

for w in warns: print("WARN :", w)
for e in errors: print("ERROR:", e)
print("validate:", "FAILED" if errors else "OK", f"({len(errors)} errors, {len(warns)} warnings)")
sys.exit(1 if errors else 0)
