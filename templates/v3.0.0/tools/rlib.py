"""Shared helpers for the research track (used by validate.py and research.py). Standard library only."""
import csv, re
from pathlib import Path

STUDY_TYPES = ("investigate", "explore", "optimize")
STUDY_STATUS = ("planning", "running", "paused", "closed")
TRUST = ("untrusted", "trusted", "n/a")
EXP_KINDS = ("calibration", "measure", "control", "spike", "replay")
EXP_STATUS = ("planned", "ready", "analyzed", "abandoned")
HYP_STATUS = ("open", "supported", "refuted", "inconclusive", "superseded")
FIND_STATUS = ("open", "closed", "superseded", "defect")
GATE_STATUS = ("pending", "decided", "skipped")
CONF = ("none", "low", "medium", "high")
PRIORITY = ("high", "normal", "paused")

HEADERS = {
    "hypotheses.csv": "id,study,question,statement,prediction,refuted_if,status,confidence,evidence,experiments,updated".split(","),
    "findings.csv": "id,finding,evidence,confidence,status,next_action,study,hypotheses,runs".split(","),
    "gates.csv": "id,study,stage,question,rule,requires,status,outcome,decision,impact".split(","),
    "evidence.csv": "id,study,experiment,run,date,pack,pack_sha256,digest_dir,raw_listed,analyzed,notes".split(","),
}
EXP_REQUIRED = ["ID", "Study", "Stage", "Kind", "Status", "Tests", "Registered", "Repeats", "Script",
                "Outputs", "Pass rule", "Fail rule"]
STUDY_REQUIRED = ["ID", "Title", "Type", "Status", "Stage", "Instrument trust", "Baseline", "Created"]
TEMPLATE_NAMES = ["STUDY.md", "EXPERIMENT_CARD.md", "RUN_SHEET.md", "RNOTE.md", "STUDY_REPORT.md",
                  "LEARNING_LOG.md", "SHOWCASE.md", "hypotheses.csv", "findings.csv", "gates.csv", "evidence.csv"]


def strip_comments(t):
    return re.sub(r"<!--.*?-->", "", t, flags=re.S)


def card_fields(text):
    """`Key: value` lines at column 0 in the part before the first `## ` heading (comments removed)."""
    head = strip_comments(text).split("\n## ")[0]
    out = {}
    for ln in head.splitlines():
        m = re.match(r"^([A-Z][A-Za-z ]*?):[ \t]*(.*?)[ \t]*$", ln)
        if m and m.group(1) not in out:
            out[m.group(1)] = m.group(2)
    return out


def set_card_field(path, key, value):
    t = Path(path).read_text(encoding="utf-8")
    new, n = re.subn(rf"^{re.escape(key)}:[ \t]*.*$", lambda m: f"{key}: {value}", t, count=1, flags=re.M)
    if not n:
        raise KeyError(f"{path}: no '{key}:' line")
    Path(path).write_text(new, encoding="utf-8")


def read_csv(path):
    p = Path(path)
    if not p.exists():
        return None, []
    with open(p, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, [dict(row) for row in r]


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in header})


def state_fields(root):
    p = Path(root) / "ACTIVE_DOCS/STATE.md"
    t = strip_comments(p.read_text(encoding="utf-8")) if p.exists() else ""
    return {m.group(1): m.group(2) for m in re.finditer(r"^\*\*([^*:]+):\*\*[ \t]*(.*?)[ \t]*$", t, re.M)}


def split_ids(v):
    return [x.strip() for x in re.split(r"[;,\s]+", v or "") if x.strip() and x.strip().lower() != "none"]


def load(root):
    """Everything under RESEARCH/studies as plain dicts."""
    root = Path(root)
    studies = []
    base = root / "RESEARCH/studies"
    for d in sorted(base.glob("S[0-9][0-9][0-9]_*")) if base.exists() else []:
        s = {"dir": d, "name": d.name, "id": d.name[:4], "study": {}, "exps": [], "files": {}}
        sp = d / "STUDY.md"
        s["study"] = card_fields(sp.read_text(encoding="utf-8")) if sp.exists() else {}
        for fn in HEADERS:
            s["files"][fn] = read_csv(d / fn)
        for c in sorted((d / "experiments").glob("E[0-9][0-9][0-9]_*.md")) if (d / "experiments").exists() else []:
            if c.name.endswith("_RUNSHEET.md"):
                continue
            s["exps"].append({"path": c, "f": card_fields(c.read_text(encoding="utf-8"))})
        studies.append(s)
    return studies


def rows(s, fn):
    return s["files"][fn][1]


def all_ids(studies, prefix_re):
    ids = []
    for s in studies:
        for fn in HEADERS:
            ids += [r.get("id", "") for r in rows(s, fn)]
        ids += [e["f"].get("ID", "") for e in s["exps"]]
    return [i for i in ids if re.fullmatch(prefix_re, i or "")]


def next_id(studies, kind):
    pats = {"H": (r"H\d{3}", "H%03d"), "E": (r"E\d{3}", "E%03d"), "G": (r"G\d{3}", "G%03d"),
            "V": (r"V\d{3}", "V%03d"), "F": (r"F-\d{2,3}", "F-%02d")}
    pat, fmt = pats[kind]
    nums = [int(re.sub(r"\D", "", i)) for i in all_ids(studies, pat)]
    return fmt % (max(nums) + 1 if nums else 1)


def next_study_id(root):
    nums = [int(p.name[1:4]) for p in (Path(root) / "RESEARCH/studies").glob("S[0-9][0-9][0-9]_*")]
    return "S%03d" % (max(nums) + 1 if nums else 1)


def decisions_text(root):
    p = Path(root) / "ACTIVE_DOCS/DECISIONS.md"
    return p.read_text(encoding="utf-8") if p.exists() else ""


def check_research(root):
    """Returns (errors, warnings) for the whole RESEARCH/ tree and the STATE research fields."""
    root = Path(root)
    E, W = [], []
    R = root / "RESEARCH"
    for r in ["PROTOCOL.md", "README.md", "INDEX.md", "lib/rpack.py"] + ["templates/" + n for n in TEMPLATE_NAMES]:
        if not (R / r).exists():
            E.append(f"missing: RESEARCH/{r}")
    for d in ("notes", "studies"):
        if not (R / d).exists():
            E.append(f"missing: RESEARCH/{d}/")
    if not (root / "ARCHIVE/retired_research_notes").exists():
        E.append("missing: ARCHIVE/retired_research_notes/")

    studies = load(root)
    dec = decisions_text(root)
    study_ids = {s["id"] for s in studies}
    exp_by_id, seen = {}, {}

    def dup(i, where):
        if i in seen:
            E.append(f"{where}: duplicate id {i} (also in {seen[i]})")
        seen[i] = where

    for s in studies:  # pass 1: experiment index
        for e in s["exps"]:
            i = e["f"].get("ID", "")
            if i in exp_by_id:
                E.append(f"duplicate experiment id {i}")
            exp_by_id[i] = (s, e)
    hyp_all = {r["id"]: (s, r) for s in studies for r in rows(s, "hypotheses.csv")}
    ev_all = {r["id"]: r for s in studies for r in rows(s, "evidence.csv")}
    gate_all = {r["id"]: r for s in studies for r in rows(s, "gates.csv")}

    def retro(vids):
        exps = [ev_all[v]["experiment"] for v in vids if v in ev_all]
        return bool(exps) and all(exp_by_id.get(x, (None, {"f": {}}))[1]["f"].get("Retroactive", "no").lower() == "yes" for x in exps)

    for s in studies:
        n, sf = s["name"], s["study"]
        if not sf:
            E.append(f"{n}: STUDY.md missing or has no fields"); continue
        for k in STUDY_REQUIRED:
            if not sf.get(k):
                E.append(f"{n}: STUDY.md missing '{k}:'")
        if sf.get("ID") and sf["ID"] != s["id"]:
            E.append(f"{n}: STUDY.md ID says {sf['ID']}")
        for k, enum in (("Type", STUDY_TYPES), ("Status", STUDY_STATUS), ("Instrument trust", TRUST)):
            if sf.get(k) and sf[k] not in enum:
                E.append(f"{n}: {k} must be one of {enum} (got '{sf[k]}')")
        if sf.get("Stage") and not sf["Stage"].isdigit():
            E.append(f"{n}: Stage must be a number")
        if sf.get("Type") == "optimize" and sf.get("Baseline", "none") == "none":
            W.append(f"{n}: optimize study has no Baseline experiment yet")
        if sf.get("Baseline", "none") not in ("none", "") and sf["Baseline"] not in exp_by_id:
            E.append(f"{n}: Baseline {sf['Baseline']} is not an experiment")
        trust = sf.get("Instrument trust", "untrusted")
        for fn in ("LEARNING_LOG.md", "SHOWCASE.md"):
            if not (s["dir"] / fn).exists():
                W.append(f"{n}: {fn} missing (research track: learning and showcase files; copy from RESEARCH/templates/)")
        if sf.get("Depth") and sf["Depth"] not in ("standard", "deep"):
            E.append(f"{n}: Depth must be standard or deep (got '{sf['Depth']}')")
        if sf.get("Domain", "none") not in ("none", "") and not (s["dir"] / "DOMAIN.md").exists():
            W.append(f"{n}: Domain is {sf['Domain']} but DOMAIN.md is missing")
        rep = s["dir"] / "STUDY_REPORT.md"
        if sf.get("Depth") == "deep" and rep.exists() and "## 9." not in rep.read_text(encoding="utf-8"):
            W.append(f"{n}: Depth is deep but STUDY_REPORT.md has no section 9 (academic layer)")
        for fn, hdr in HEADERS.items():
            got, _ = s["files"][fn]
            if got is None:
                E.append(f"{n}: missing {fn}")
            elif got != hdr:
                E.append(f"{n}: {fn} header must be: {','.join(hdr)}")
        # hypotheses
        for r in rows(s, "hypotheses.csv"):
            i = r["id"]
            if not re.fullmatch(r"H\d{3}", i): E.append(f"{n}: bad hypothesis id '{i}'"); continue
            dup(i, n)
            if r["status"] not in HYP_STATUS: E.append(f"{i}: status must be one of {HYP_STATUS}")
            if r["confidence"] not in CONF: E.append(f"{i}: confidence must be one of {CONF}")
            for k in ("statement", "prediction", "refuted_if"):
                if not r[k].strip(): E.append(f"{i}: '{k}' is empty (a hypothesis needs a prediction and what would refute it)")
            if r["status"] in ("supported", "refuted"):
                if not r["evidence"].strip() or r["confidence"] == "none":
                    E.append(f"{i}: {r['status']} needs evidence ids and a confidence")
            if trust == "untrusted" and r["confidence"] in ("medium", "high"):
                E.append(f"{i}: confidence {r['confidence']} not allowed while the study's instrument is untrusted (max low)")
            if r["confidence"] == "high" and retro(split_ids(r["evidence"])):
                E.append(f"{i}: high confidence from retroactive evidence only (max medium)")
            for x in split_ids(r["experiments"]):
                if x not in exp_by_id: E.append(f"{i}: unknown experiment {x}")
            for x in split_ids(r["evidence"]):
                if re.fullmatch(r"V\d{3}", x) and x not in ev_all: E.append(f"{i}: unknown evidence {x}")
        # findings
        for r in rows(s, "findings.csv"):
            i = r["id"]
            if not re.fullmatch(r"F-\d{2,3}", i): E.append(f"{n}: bad finding id '{i}'"); continue
            dup(i, n)
            if r["status"] not in FIND_STATUS: E.append(f"{i}: status must be one of {FIND_STATUS}")
            if r["confidence"] not in CONF: E.append(f"{i}: confidence must be one of {CONF}")
            if trust == "untrusted" and r["confidence"] in ("medium", "high"):
                E.append(f"{i}: confidence {r['confidence']} not allowed while the study's instrument is untrusted (max low)")
            if r["confidence"] == "high" and retro(split_ids(r["runs"]) + split_ids(r["evidence"])):
                E.append(f"{i}: high confidence from retroactive evidence only (max medium)")
            for x in split_ids(r["hypotheses"]):
                if x not in hyp_all: E.append(f"{i}: unknown hypothesis {x}")
        # gates
        for r in rows(s, "gates.csv"):
            i = r["id"]
            if not re.fullmatch(r"G\d{3}", i): E.append(f"{n}: bad gate id '{i}'"); continue
            dup(i, n)
            if r["status"] not in GATE_STATUS: E.append(f"{i}: status must be one of {GATE_STATUS}")
            if not r["rule"].strip(): E.append(f"{i}: gate needs a pre-registered rule")
            if not r["stage"].isdigit(): E.append(f"{i}: stage must be a number")
            for x in split_ids(r["requires"]):
                if x not in exp_by_id: E.append(f"{i}: requires unknown experiment {x}")
            if r["status"] == "decided":
                if not r["outcome"].strip() or not r["impact"].strip(): E.append(f"{i}: decided gate needs outcome and impact")
                if not re.search(rf"\b{re.escape(r['decision'])}\b", dec) or not r["decision"]:
                    E.append(f"{i}: decision '{r['decision']}' is not in ACTIVE_DOCS/DECISIONS.md")
        # evidence
        for r in rows(s, "evidence.csv"):
            i = r["id"]
            if not re.fullmatch(r"V\d{3}", i): E.append(f"{n}: bad evidence id '{i}'"); continue
            dup(i, n)
            if r["experiment"] not in exp_by_id: E.append(f"{i}: unknown experiment {r['experiment']}")
            if r["digest_dir"] and not (root / r["digest_dir"]).exists(): E.append(f"{i}: digest folder missing: {r['digest_dir']}")
            if r["analyzed"] not in ("yes", "no"): E.append(f"{i}: analyzed must be yes or no")
        shas = [r["pack_sha256"] for r in rows(s, "evidence.csv") if r["pack_sha256"]]
        if len(shas) != len(set(shas)): E.append(f"{n}: the same pack was ingested twice")
        # experiments
        for e in s["exps"]:
            f, p = e["f"], e["path"]
            i = f.get("ID", "")
            for k in EXP_REQUIRED:
                if not f.get(k): E.append(f"{p.name}: missing '{k}:'")
            if i and not p.name.startswith(i + "_"): E.append(f"{p.name}: file name must start with {i}_")
            if f.get("Study") and f["Study"] != s["id"]: E.append(f"{i}: Study says {f['Study']}")
            if f.get("Kind") and f["Kind"] not in EXP_KINDS: E.append(f"{i}: Kind must be one of {EXP_KINDS}")
            if f.get("Status") and f["Status"] not in EXP_STATUS: E.append(f"{i}: Status must be one of {EXP_STATUS}")
            if f.get("Repeats") and not f["Repeats"].isdigit(): E.append(f"{i}: Repeats must be a number")
            elif f.get("Repeats") and f.get("Kind") == "measure" and int(f["Repeats"]) < 3:
                W.append(f"{i}: measure experiment with Repeats < 3 (single runs cannot support a verdict)")
            tests = split_ids(f.get("Tests"))
            if not tests and f.get("Kind") not in ("calibration", "replay"):
                E.append(f"{i}: Tests: must name hypotheses (calibration / replay may say none)")
            for x in tests:
                if x not in hyp_all: E.append(f"{i}: Tests unknown hypothesis {x}")
            if f.get("Status") in ("ready", "analyzed"):
                for k in ("Pass rule", "Fail rule"):
                    v = f.get(k, "")
                    if not v or v.startswith("["): E.append(f"{i}: '{k}' must be filled in (pre-registered) before the experiment is {f['Status']}")
                is_retro = f.get("Retroactive", "no").lower() == "yes"
                if f["Status"] == "ready" or not is_retro:  # a legacy (retroactive) experiment has no script or run sheet of ours
                    sc = f.get("Script", "none")
                    if sc.lower() != "none" and not (root / sc).exists(): E.append(f"{i}: Script not found: {sc}")
                    if f.get("Kind") != "replay" and not (p.parent / f"{i}_RUNSHEET.md").exists():
                        E.append(f"{i}: ready experiment needs a run sheet {i}_RUNSHEET.md")
            if f.get("Status") == "analyzed":
                if not any(r["experiment"] == i and r["analyzed"] == "yes" for r in rows(s, "evidence.csv")):
                    E.append(f"{i}: analyzed but no evidence row with analyzed=yes")
            if f.get("Status") == "ready" and f.get("Kind") == "measure" and trust == "untrusted" and \
               not any(x["f"].get("Kind") == "calibration" and x["f"].get("Status") == "analyzed" for x in s["exps"]):
                W.append(f"{i}: measure experiment while the instrument is untrusted and no calibration experiment is analyzed")

    # STATE research fields
    sf = state_fields(root)
    notes = sorted(p.name for p in (R / "notes").glob("RNOTE_*.md")) if (R / "notes").exists() else []
    for p in notes:
        t = (R / "notes" / p).read_text(encoding="utf-8")
        if not re.search(r"^\*\*Mode:\*\*", t, re.M) or not re.search(r"^\*\*Study:\*\*", t, re.M):
            W.append(f"{p}: missing **Study:** / **Mode:** lines")
    need = ("Research active", "Research priority", "Research lag", "Awaiting owner")
    for k in need:
        if k not in sf: E.append(f"STATE.md: missing '**{k}:**'")
    if all(k in sf for k in need):
        if sf["Research active"] not in study_ids | {"none"}: E.append(f"STATE.md: Research active '{sf['Research active']}' is not a study")
        if sf["Research priority"] not in PRIORITY: E.append(f"STATE.md: Research priority must be one of {PRIORITY}")
        if not sf["Research lag"].isdigit() or int(sf["Research lag"]) != len(notes):
            E.append(f"STATE.md: Research lag is '{sf['Research lag']}' but {len(notes)} research notes exist")
        awaiting = sorted(i for i, (_, e) in exp_by_id.items() if e["f"].get("Status") == "ready")
        listed = sorted(split_ids(sf["Awaiting owner"]))
        if awaiting != listed: E.append(f"STATE.md: Awaiting owner is {listed or 'none'} but ready experiments are {awaiting or 'none'}")
    if len(notes) >= 6: W.append(f"RESEARCH LAG {len(notes)}: planning / building refused until R-SYNTH (user can override with `force`)")
    elif len(notes) >= 3: W.append(f"RESEARCH LAG {len(notes)}: next research session must be R-SYNTH")
    idx = (R / "INDEX.md").read_text(encoding="utf-8") if (R / "INDEX.md").exists() else ""
    for s in studies:
        if s["id"] not in idx: W.append(f"RESEARCH/INDEX.md does not list {s['id']}")
    return E, W, gate_all
