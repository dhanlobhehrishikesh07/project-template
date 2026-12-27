#!/usr/bin/env python3
"""Research helper. Usage: python3 tools/research.py <command> ... (run from the project root, or pass --root).

  status                                   derived dashboard + the NEXT mode (run it at boot when studies exist)
  new-study "<title>" --type investigate [--depth deep] [--domain markets]   scaffold (also LEARNING_LOG.md, SHOWCASE.md, DOMAIN.md) RESEARCH/studies/S###_<slug>/ from the templates
  new-exp S### "<title>" --kind measure --stage 0 --tests H001,H002    scaffold an experiment card
  add hyp|finding|gate S### key=value ...  append a CSV row with the next id (quoted safely)
  set hyp|finding|gate|ev|exp ID key=value .. change fields of one row / one experiment card
  ingest <pack.zip>                        verify a result pack and file it as evidence (V###)
  import --study S### --exp E### --run <label> [--note ".."] [--copy-ext .wav] <file-or-dir>...   legacy / external evidence, no manifest
                                           (copies text, csv, json, md, png, gz up to 1.5 MB; audio and zips are listed by hash)
  showcase S###                            refresh showcase/FACTS.md (counts, claims with confidence, figures) from the study files; narrative stays in SHOWCASE.md
  fold                                     move all research notes to ARCHIVE/retired_research_notes/ (R-SYNTH step)
"""
import argparse, datetime, hashlib, json, re, shutil, sys, zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rlib  # noqa: E402

DIGEST_MAX = 1_500_000  # a file larger than this is listed by hash, not copied into the project
DIGEST_EXT = {".json", ".csv", ".md", ".txt", ".log", ".png", ".jpg", ".jpeg", ".gz", ".yaml", ".yml", ".html"}
# `import` (legacy / external files, no manifest) copies only these text-like types; audio and zips are listed by hash.
# Add more with --copy-ext .wav. Packs built with rpack are the owner's own choice and are only size-limited.


def today():
    return datetime.date.today().isoformat()


def slug(t):
    return re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")[:40] or "study"


def find_study(root, sid):
    for s in rlib.load(root):
        if s["id"] == sid:
            return s
    sys.exit(f"unknown study {sid}")


def find_exp(root, eid):
    for s in rlib.load(root):
        for e in s["exps"]:
            if e["f"].get("ID") == eid:
                return s, e
    sys.exit(f"unknown experiment {eid}")


def parse_kv(items):
    out = {}
    for it in items:
        k, sep, v = it.partition("=")
        if not sep:
            sys.exit(f"expected key=value, got: {it}")
        out[k.strip()] = v
    return out


# ---------------------------------------------------------------- scaffolding
def cmd_new_study(a):
    root = Path(a.root)
    sid = rlib.next_study_id(root)
    d = root / "RESEARCH/studies" / f"{sid}_{slug(a.title)}"
    d.mkdir(parents=True)
    t = (root / "RESEARCH/templates/STUDY.md").read_text(encoding="utf-8")
    t = t.replace("# S### : title", f"# {sid} : {a.title}").replace("ID: S###", f"ID: {sid}")
    t = t.replace("Title: short title", f"Title: {a.title}").replace("Type: investigate", f"Type: {a.type}")
    t = t.replace("Created: YYYY-MM-DD", f"Created: {today()}")
    t = t.replace("Depth: standard\n", f"Depth: {a.depth}\n", 1).replace("Domain: none\n", f"Domain: {a.domain}\n", 1)
    (d / "STUDY.md").write_text(t, encoding="utf-8")
    for fn in rlib.HEADERS:
        shutil.copy(root / "RESEARCH/templates" / fn, d / fn)
    r = (root / "RESEARCH/templates/STUDY_REPORT.md").read_text(encoding="utf-8")
    (d / "STUDY_REPORT.md").write_text(r.replace("# S### study report : title", f"# {sid} study report : {a.title}"), encoding="utf-8")
    for fn in ("LEARNING_LOG.md", "SHOWCASE.md"):
        x = (root / "RESEARCH/templates" / fn).read_text(encoding="utf-8")
        (d / fn).write_text(x.replace("S###", sid).replace("title", a.title, 1), encoding="utf-8")
    if a.domain != "none":
        src = root / "RESEARCH/templates/domains" / f"{a.domain}.md"
        if not src.exists():
            sys.exit(f"no domain annex {src.relative_to(root)}")
        shutil.copy(src, d / "DOMAIN.md")
    if a.depth == "deep":
        pass  # the report template already carries section 9
    with open(root / "RESEARCH/INDEX.md", "a", encoding="utf-8") as f:
        f.write(f"- {sid} | {slug(a.title)} | {a.type} | planning | {a.title}\n")
    print("created", d.relative_to(root))


def cmd_new_exp(a):
    root = Path(a.root)
    s = find_study(root, a.study)
    studies = rlib.load(root)
    eid = rlib.next_id(studies, "E")
    d = s["dir"] / "experiments"
    d.mkdir(exist_ok=True)
    name = slug(a.title)
    t = (root / "RESEARCH/templates/EXPERIMENT_CARD.md").read_text(encoding="utf-8")
    script = f"RESEARCH/studies/{s['name']}/scripts/{eid.lower()}_{name}.py"
    t = t.replace("# E### : title", f"# {eid} : {a.title}").replace("ID: E###", f"ID: {eid}")
    t = t.replace("Study: S###", f"Study: {s['id']}").replace("Stage: 0", f"Stage: {a.stage}")
    t = t.replace("Kind: measure", f"Kind: {a.kind}").replace("Tests: H###", f"Tests: {a.tests or 'none'}")
    t = t.replace("Registered: YYYY-MM-DD", f"Registered: {today()}")
    t = t.replace("Script: RESEARCH/studies/S###_name/scripts/e###_name.py", f"Script: {script}")
    t = t.replace("Outputs: results/E###_<run>.zip", f"Outputs: results/{eid}_<run>.zip")
    if a.retroactive:
        t = t.replace("Registered:", "Retroactive: yes\nRegistered:", 1)
    (d / f"{eid}_{name}.md").write_text(t, encoding="utf-8")
    print("created", (d / f"{eid}_{name}.md").relative_to(root), "| script path:", script)


SCHEMA = {  # kind -> (csv file, id kind, defaults)
    "hyp": ("hypotheses.csv", "H", {"status": "open", "confidence": "none", "evidence": "", "experiments": ""}),
    "finding": ("findings.csv", "F", {"status": "open", "confidence": "low", "evidence": "", "next_action": "none"}),
    "gate": ("gates.csv", "G", {"status": "pending", "outcome": "", "decision": "", "impact": ""}),
}


SETFILES = {"hyp": "hypotheses.csv", "finding": "findings.csv", "gate": "gates.csv", "ev": "evidence.csv"}


def cmd_add(a):
    root = Path(a.root)
    s = find_study(root, a.study)
    fn, idk, defaults = SCHEMA[a.kind]
    kv = parse_kv(a.pairs)
    row = {k: "" for k in rlib.HEADERS[fn]}
    row.update(defaults)
    row.update(kv)
    row["study"] = s["id"]
    row["id"] = rlib.next_id(rlib.load(root), idk)
    if "updated" in row:
        row["updated"] = today()
    unknown = set(kv) - set(rlib.HEADERS[fn])
    if unknown:
        sys.exit(f"unknown column(s) {sorted(unknown)}; columns are {rlib.HEADERS[fn]}")
    rs = rlib.rows(s, fn) + [row]
    rlib.write_csv(s["dir"] / fn, rlib.HEADERS[fn], rs)
    print("added", row["id"])


def cmd_set(a):
    root = Path(a.root)
    kv = parse_kv(a.pairs)
    if a.kind == "exp":
        _, e = find_exp(root, a.id)
        for k, v in kv.items():
            rlib.set_card_field(e["path"], k, v)
        print("updated", a.id, sorted(kv))
        return
    fn = SETFILES[a.kind]
    for s in rlib.load(root):
        rs = rlib.rows(s, fn)
        for r in rs:
            if r["id"] == a.id:
                bad = set(kv) - set(rlib.HEADERS[fn])
                if bad:
                    sys.exit(f"unknown column(s) {sorted(bad)}")
                r.update(kv)
                if "updated" in rlib.HEADERS[fn]:
                    r["updated"] = today()
                rlib.write_csv(s["dir"] / fn, rlib.HEADERS[fn], rs)
                print("updated", a.id, sorted(kv))
                return
    sys.exit(f"unknown id {a.id}")


# ---------------------------------------------------------------- evidence
def _file_evidence(root, s, exp, run, pack_name, pack_sha, entries, extra_notes, analyzed="no", ext_ok=None):
    """entries: list of (name, bytes_or_None, size, sha). Writes digests + evidence row."""
    studies = rlib.load(root)
    vid = rlib.next_id(studies, "V")
    ddir = s["dir"] / "evidence/digests" / vid
    ddir.mkdir(parents=True)
    raw = []
    for name, data, size, sha in entries:
        if data is not None and size <= DIGEST_MAX and (ext_ok is None or Path(name).suffix.lower() in ext_ok):
            (ddir / Path(name).name).write_bytes(data)
        else:
            raw.append(f"{Path(name).name}:{size}:{sha[:12]}")
    row = {"id": vid, "study": s["id"], "experiment": exp, "run": run, "date": today(), "pack": pack_name,
           "pack_sha256": pack_sha, "digest_dir": str(ddir.relative_to(root)).replace("\\", "/"),
           "raw_listed": ";".join(raw), "analyzed": analyzed, "notes": extra_notes}
    rs = rlib.rows(s, "evidence.csv") + [row]
    rlib.write_csv(s["dir"] / "evidence.csv", rlib.HEADERS["evidence.csv"], rs)
    return vid, ddir


def cmd_ingest(a):
    root = Path(a.root)
    sys.path.insert(0, str(root / "RESEARCH/lib"))
    import rpack
    m, probs = rpack.check(a.pack)
    if m is None:
        sys.exit("not a result pack: " + "; ".join(probs))
    for p in probs:
        print("PACK PROBLEM:", p)
    if any("hash mismatch" in p or "missing" in p and "notes" not in p for p in probs):
        sys.exit("pack is damaged; ask the owner to rebuild it")
    s, e = find_exp(root, m["experiment"])
    st = e["f"].get("Status")
    if st not in ("ready", "analyzed"):
        print(f"WARNING: {m['experiment']} has Status {st}; packs normally belong to a ready experiment")
    sha = hashlib.sha256(Path(a.pack).read_bytes()).hexdigest()
    if any(r["pack_sha256"] == sha for r in rlib.rows(s, "evidence.csv")):
        sys.exit("this pack was already ingested")
    entries = []
    with zipfile.ZipFile(a.pack) as z:
        for n in ("manifest.json", "notes.txt"):
            b = z.read(n)
            entries.append((n, b, len(b), hashlib.sha256(b).hexdigest()))
        for f in m["files"]:
            if f.get("included"):
                b = z.read(f["name"])
                entries.append((f["name"], b, len(b), f["sha256"]))
            else:
                entries.append((f["name"], None, f["size"], f["sha256"]))
    note = "; ".join(probs) if probs else ""
    vid, ddir = _file_evidence(root, s, m["experiment"], m["run"], Path(a.pack).name, sha, entries, note)
    print(f"ingested as {vid}: experiment {m['experiment']} run {m['run']} -> {ddir.relative_to(root)}")
    print("metrics:", json.dumps(m.get("metrics", {})))
    print("Next: read the digest files and notes.txt, then `set exp` / `set hyp` / `add finding`; set the evidence row analyzed=yes by saying so in the note.")


def cmd_import(a):
    root = Path(a.root)
    s, e = find_exp(root, a.exp)
    entries = []
    for p in a.paths:
        p = Path(p)
        files = [x for x in sorted(p.rglob("*")) if x.is_file()] if p.is_dir() else [p]
        for f in files:
            b = f.read_bytes() if f.stat().st_size <= DIGEST_MAX * 4 else None  # hashed in memory only when small enough
            sha = hashlib.sha256(b).hexdigest() if b is not None else rlib_sha(f)
            entries.append((f.name if not p.is_dir() else str(f.relative_to(p)).replace("\\", "__").replace("/", "__"),
                            b, f.stat().st_size, sha))
    h = hashlib.sha256("".join(sorted(x[3] for x in entries)).encode()).hexdigest()
    if any(r["pack_sha256"] == h for r in rlib.rows(s, "evidence.csv")):
        sys.exit("this file set was already imported")
    ext_ok = DIGEST_EXT | {e if e.startswith(".") else "." + e for e in a.copy_ext}
    vid, ddir = _file_evidence(root, s, a.exp, a.run, "legacy-import", h, entries, "legacy import: " + (a.note or ""), ext_ok=ext_ok)
    print(f"imported as {vid}: {len(entries)} files -> {ddir.relative_to(root)}")


def rlib_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ---------------------------------------------------------------- notes + status
def cmd_showcase(a):
    """Write <study>/showcase/FACTS.md: generated counts and the claims findings.csv allows, with confidence and evidence ids. No prose is invented."""
    root = Path(a.root)
    s = find_study(root, a.study)
    out = s["dir"] / "showcase"
    (out / "figures").mkdir(parents=True, exist_ok=True)
    cnt = lambda rows, k: ", ".join(f"{v} {x}" for x, v in sorted({r[k]: sum(1 for q in rows if q[k] == r[k]) for r in rows}.items())) or "none"
    hs, fs, gs = rlib.rows(s, "hypotheses.csv"), rlib.rows(s, "findings.csv"), rlib.rows(s, "gates.csv")
    evs = rlib.rows(s, "evidence.csv")
    ex = [e["f"] for e in s["exps"]]
    sf = s["study"]
    L = [f"# {s['id']} facts (generated {today()} by `research.py showcase`; do not edit, edit SHOWCASE.md)", "",
         f"Study: {sf.get('Title')} | type {sf.get('Type')} | status {sf.get('Status')} | stage {sf.get('Stage')} | depth {sf.get('Depth', 'standard')} | instrument {sf.get('Instrument trust')}", "",
         "| What | Count |", "|---|---|",
         f"| Hypotheses | {len(hs)} ({cnt(hs, 'status')}) |",
         f"| Experiments | {len(ex)} ({cnt([{'k': e.get('Status')} for e in ex], 'k')}); retroactive: {sum(1 for e in ex if e.get('Retroactive', 'no').lower() == 'yes')} |",
         f"| Evidence runs | {len(evs)} (analyzed {sum(1 for e in evs if e['analyzed'] == 'yes')}) |",
         f"| Findings | {len(fs)} (confidence: {cnt(fs, 'confidence')}; status: {cnt(fs, 'status')}) |",
         f"| Gates | {len(gs)} ({cnt(gs, 'status')}) |", ""]
    if sf.get("Instrument trust") == "untrusted":
        L += ["**Instrument is untrusted: every claim below is capped at low confidence.**", ""]
    L += ["## Claims the study currently allows (from findings.csv)", "", "| Id | Claim | Confidence | Status | Evidence |", "|---|---|---|---|---|"]
    for r in fs:
        if r["status"] in ("open", "closed"):
            L.append(f"| {r['id']} | {r['finding'][:220].replace('|', '/')}{'...' if len(r['finding']) > 220 else ''} | {r['confidence']} | {r['status']} | {r['evidence']} |")
    L += ["", "## Hypotheses", "", "| Id | Statement | Status | Confidence | Evidence |", "|---|---|---|---|---|"]
    for r in hs:
        L.append(f"| {r['id']} | {r['statement'][:160].replace('|', '/')}... | {r['status']} | {r['confidence']} | {r['evidence']} |")
    figs = []
    for e in evs:
        dd = root / e["digest_dir"]
        for p in sorted(dd.glob("*.png")) if dd.exists() else []:
            if len(figs) < 8 and p.stat().st_size < 400_000:
                dst = out / "figures" / f"{e['id']}_{p.name}"
                shutil.copy(p, dst)
                figs.append(dst.name)
    L += ["", "## Figures copied from evidence digests (captions go into SHOWCASE.md)", ""] + ([f"- figures/{f}" for f in figs] or ["- none yet (make figures with a script in spikes/ and cite V ids)"])
    L += ["", "## Learning log", f"- {'present' if (s['dir'] / 'LEARNING_LOG.md').exists() else 'missing'}: entries in section 1: " + str(sum(1 for ln in (s['dir'] / 'LEARNING_LOG.md').read_text(encoding='utf-8').split('## 2.')[0].splitlines() if ln.startswith('| ') and not ln.startswith('| Term') and not ln.startswith('|---')) if (s['dir'] / 'LEARNING_LOG.md').exists() else '0')]
    (out / "FACTS.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", (out / "FACTS.md").relative_to(root), "| figures:", len(figs))


def cmd_fold(a):
    root = Path(a.root)
    dst = root / "ARCHIVE/retired_research_notes"
    dst.mkdir(parents=True, exist_ok=True)
    moved = []
    for p in sorted((root / "RESEARCH/notes").glob("RNOTE_*.md")):
        shutil.move(str(p), dst / p.name)
        moved.append(p.name)
    print("folded:", ", ".join(moved) or "nothing")


def cmd_status(a):
    root = Path(a.root)
    studies = rlib.load(root)
    sf = rlib.state_fields(root)
    notes = list((root / "RESEARCH/notes").glob("RNOTE_*.md"))
    lag = len(notes)
    active = sf.get("Research active", "none")
    prio = sf.get("Research priority", "normal")
    print(f"research: active={active} priority={prio} lag={lag} studies={len(studies)}")
    nexts, awaiting = [], []
    gated = []
    for s in studies:
        sf_ = s["study"]
        print(f"\n{s['id']} {sf_.get('Title', '')} | {sf_.get('Type')} | {sf_.get('Status')} | stage {sf_.get('Stage')} | instrument {sf_.get('Instrument trust')}")
        hs = rlib.rows(s, "hypotheses.csv")
        cnt = {k: sum(1 for h in hs if h["status"] == k) for k in rlib.HYP_STATUS}
        print("  hypotheses:", ", ".join(f"{k} {v}" for k, v in cnt.items() if v) or "none")
        ex = {}
        for e in s["exps"]:
            ex.setdefault(e["f"].get("Status"), []).append(e["f"].get("ID"))
        print("  experiments:", "; ".join(f"{k}: {','.join(v)}" for k, v in ex.items()) or "none")
        pend = [g for g in rlib.rows(s, "gates.csv") if g["status"] == "pending"]
        print("  gates pending:", ", ".join(g["id"] for g in pend) or "none")
        if sf_.get("Status") in ("closed", "paused"):
            continue
        exps = {e["f"]["ID"]: e["f"] for e in s["exps"] if e["f"].get("ID")}
        for g in pend:
            req = rlib.split_ids(g["requires"])
            if req and all(exps.get(x, {}).get("Status") == "analyzed" for x in req):
                nexts.append(("R-SYNTH", s["id"], f"gate {g['id']} is ready to decide (all required experiments analyzed)"))
        stage = sf_.get("Stage", "0")
        cur = [f for f in exps.values() if f.get("Stage") == stage and f.get("Status") != "abandoned"]
        planned = sorted(f["ID"] for f in cur if f.get("Status") == "planned")
        ready = sorted(f["ID"] for f in exps.values() if f.get("Status") == "ready")
        awaiting += ready
        if not hs:
            nexts.append(("R-PLAN", s["id"], "no hypotheses yet: write questions, hypotheses, experiment cards, gate"))
        elif not cur:
            nexts.append(("R-PLAN", s["id"], f"stage {stage} has no experiments (or no gate): plan them"))
        elif planned:
            nexts.append(("R-BUILD", s["id"], f"build and sandbox-test the script and run sheet for {planned[0]}"))
        elif ready:
            nexts.append(("WAIT-OWNER", s["id"], f"owner must run {', '.join(ready)} and send result packs"))
    gates = {g["id"]: g for s in studies for g in rlib.rows(s, "gates.csv")}
    q = root / "ACTIVE_DOCS/tasks"
    for c in sorted(q.glob("T[0-9][0-9][0-9].md")) if q.exists() else []:
        g = rlib.card_fields(c.read_text(encoding="utf-8")).get("Gate", "none")
        for gid in rlib.split_ids(g):
            if gid in gates and gates[gid]["status"] == "pending":
                gated.append(f"{c.stem} (waits for {gid})")
    print("\nawaiting owner:", ", ".join(sorted(set(awaiting))) or "none")
    print("tasks blocked by a gate:", ", ".join(gated) or "none")
    order = []
    if lag >= 3:
        order.append(("R-SYNTH", active, f"research lag {lag} (>= 3): fold the notes into the study report"))
    order += [n for n in nexts if n[0] == "R-SYNTH"] + [n for n in nexts if n[0] != "R-SYNTH"]
    seen_, uniq = set(), []
    for n in order:
        if n not in seen_:
            seen_.add(n); uniq.append(n)
    if lag >= 6:
        uniq = [n for n in uniq if n[0] == "R-SYNTH"]
    for n in uniq:
        print("NEXT:", n[0], n[1], "-", n[2])
    if not uniq:
        print("NEXT: none (no open research action)")
    print(f"PRIORITY: {prio} (high: research before WORK; normal: WORK first; paused: research only on request)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("status"); p.set_defaults(fn=cmd_status)
    p = sub.add_parser("new-study"); p.add_argument("title"); p.add_argument("--type", choices=rlib.STUDY_TYPES, default="investigate")
    p.add_argument("--depth", choices=("standard", "deep"), default="standard"); p.add_argument("--domain", default="none"); p.set_defaults(fn=cmd_new_study)
    p = sub.add_parser("new-exp"); p.add_argument("study"); p.add_argument("title")
    p.add_argument("--kind", choices=rlib.EXP_KINDS, default="measure"); p.add_argument("--stage", default="0")
    p.add_argument("--tests", default=""); p.add_argument("--retroactive", action="store_true"); p.set_defaults(fn=cmd_new_exp)
    p = sub.add_parser("add"); p.add_argument("kind", choices=SCHEMA); p.add_argument("study"); p.add_argument("pairs", nargs="*"); p.set_defaults(fn=cmd_add)
    p = sub.add_parser("set"); p.add_argument("kind", choices=list(SETFILES) + ["exp"]); p.add_argument("id"); p.add_argument("pairs", nargs="+"); p.set_defaults(fn=cmd_set)
    p = sub.add_parser("ingest"); p.add_argument("pack"); p.set_defaults(fn=cmd_ingest)
    p = sub.add_parser("import"); p.add_argument("--study", required=True); p.add_argument("--exp", required=True)
    p.add_argument("--run", required=True); p.add_argument("--note", default=""); p.add_argument("--copy-ext", action="append", default=[]); p.add_argument("paths", nargs="+"); p.set_defaults(fn=cmd_import)
    p = sub.add_parser("showcase"); p.add_argument("study"); p.set_defaults(fn=cmd_showcase)
    p = sub.add_parser("fold"); p.set_defaults(fn=cmd_fold)
    a = ap.parse_args(argv)
    a.fn(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
