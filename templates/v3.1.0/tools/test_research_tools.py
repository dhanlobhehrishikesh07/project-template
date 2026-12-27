"""Tests for tools/research.py, tools/rlib.py, RESEARCH/lib/rpack.py and the research rules of tools/validate.py.
Run from the project root:  python3 tools/test_research_tools.py
Each test copies the project skeleton into a temp folder, so nothing real is touched."""
import contextlib, io, json, shutil, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "RESEARCH/lib"))
import research, rlib, rpack  # noqa: E402


def make_skeleton(dst):
    """Smallest project that validate.py accepts: the real control files, no CODE history."""
    dst = Path(dst)
    dst.mkdir(parents=True)
    for rel in ("START_HERE.md", "PROMPT.txt", "HOW_TO_USE.md", "RESEARCH", "tools"):
        s = ROOT / rel
        (shutil.copytree if s.is_dir() else shutil.copy)(s, dst / rel, **({"ignore": shutil.ignore_patterns("__pycache__", "studies", "RNOTE_*")} if s.is_dir() else {}))
    (dst / "RESEARCH/studies").mkdir(exist_ok=True)
    (dst / "RESEARCH/notes").mkdir(exist_ok=True)
    (dst / "CODE").mkdir()
    (dst / "DELIVERABLES").mkdir()
    (dst / "DELIVERABLES/INDEX.md").write_text("# index\n")
    (dst / "ARCHIVE/retired_sessions").mkdir(parents=True)
    (dst / "ARCHIVE/retired_research_notes").mkdir()
    a = dst / "ACTIVE_DOCS"
    for d in ("sessions", "tasks"):
        (a / d).mkdir(parents=True)
    for n in ("PROJECT_MAP", "DECISIONS", "README", "ROADMAP", "CHANGELOG", "USAGE_LOG",
              "VERIFICATION", "PROBLEMS", "DESIGN", "TEST_BASELINE"):
        (a / f"{n}.md").write_text(f"# {n}\n- D001 | x\n" if n == "DECISIONS" else f"# {n}\n")
    for n in ("sessions/TEMPLATE_SESSION_NOTE.md", "tasks/TEMPLATE_TASK_CARD.md"):
        shutil.copy(ROOT / "ACTIVE_DOCS" / n, a / n)
    (a / "QUEUE.md").write_text("# q\n## Ready / waiting\n## Done\n")
    (a / "STATE.md").write_text(STATE)
    return dst


STATE = """# Project state
**Project:** t
**Last updated:** 2026-01-01 00:00
**Version:** 1
**Status:** READY
**Docs current through:** none
**Code at:** none
**Doc lag:** 0
**Audit due:** no
**Research active:** none
**Research priority:** normal
**Research lag:** 0
**Awaiting owner:** none

## Unfolded session notes
none

## Resume point
none.
"""


def run(root, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        research.main(["--root", str(root)] + list(args))
    return buf.getvalue()


def validate(root):
    p = subprocess.run([sys.executable, str(Path(root) / "tools/validate.py"), str(root)], capture_output=True, text=True)
    return p.returncode, p.stdout


def set_state(root, **kv):
    p = Path(root) / "ACTIVE_DOCS/STATE.md"
    t = p.read_text()
    for k, v in kv.items():
        t = __import__("re").sub(rf"(\*\*{k}:\*\*).*", rf"\g<1> {v}", t)
    p.write_text(t)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = make_skeleton(Path(self.tmp) / "P")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def study(self):
        run(self.root, "new-study", "Low latency", "--type", "investigate")
        return "S001"

    def hyp(self, **kw):
        base = dict(question="RQ1", statement="s", prediction="p", refuted_if="r")
        base.update(kw)
        run(self.root, "add", "hyp", "S001", *[f"{k}={v}" for k, v in base.items()])

    def ready_exp(self, create=True):
        if create:
            run(self.root, "new-exp", "S001", "tone test", "--kind", "measure", "--tests", "H001")
        card = next((self.root / "RESEARCH/studies").glob("S001_*/experiments/E001_*.md"))
        rlib.set_card_field(card, "Pass rule", "error < -55 dB in 3 of 3 runs")
        rlib.set_card_field(card, "Fail rule", "any run worse than -40 dB")
        script = self.root / "RESEARCH/studies" / card.parent.parent.name / "scripts/e001_tone_test.py"
        script.parent.mkdir(exist_ok=True)
        script.write_text("print('x')\n")
        (card.parent / "E001_RUNSHEET.md").write_text("# run sheet\n")
        return card

    def make_pack(self, label="r1", notes="filled in"):
        f = Path(self.tmp) / "m.csv"
        f.write_text("a,b\n1,2\n")
        big = Path(self.tmp) / "raw.wav"
        big.write_bytes(b"\0" * 4096)
        p = rpack.ResultPack("E001", label, out_dir=str(Path(self.tmp) / "results"), devices=False)
        p.add_file(f).add_raw(big).metrics(bursts_per_s=0.0, rtt_ms=19.8).notes(notes)
        with contextlib.redirect_stdout(io.StringIO()):
            return p.finish()


class TestScaffold(Base):
    def test_new_study_creates_valid_tree(self):
        self.study()
        d = next((self.root / "RESEARCH/studies").glob("S001_*"))
        for n in ("STUDY.md", "hypotheses.csv", "findings.csv", "gates.csv", "evidence.csv", "STUDY_REPORT.md"):
            self.assertTrue((d / n).exists(), n)
        f = rlib.card_fields((d / "STUDY.md").read_text())
        self.assertEqual((f["ID"], f["Type"], f["Instrument trust"]), ("S001", "investigate", "untrusted"))
        self.assertIn("S001", (self.root / "RESEARCH/INDEX.md").read_text())
        code, out = validate(self.root)
        self.assertEqual(code, 0, out)

    def test_ids_are_global_and_sequential(self):
        self.study()
        run(self.root, "new-study", "Second", "--type", "optimize")
        self.hyp()
        run(self.root, "add", "hyp", "S002", "question=q", "statement=s", "prediction=p", "refuted_if=r")
        run(self.root, "new-exp", "S002", "other", "--tests", "H002")
        studies = rlib.load(self.root)
        self.assertEqual(rlib.rows(studies[1], "hypotheses.csv")[0]["id"], "H002")
        self.assertEqual(studies[1]["exps"][0]["f"]["ID"], "E001")
        self.assertEqual(rlib.next_id(studies, "E"), "E002")

    def test_csv_quoting_roundtrip(self):
        self.study()
        self.hyp(statement='has "quotes", commas; and\nnewline')
        s = rlib.load(self.root)[0]
        self.assertEqual(rlib.rows(s, "hypotheses.csv")[0]["statement"], 'has "quotes", commas; and\nnewline')

    def test_set_updates_row_and_rejects_bad_column(self):
        self.study(); self.hyp()
        run(self.root, "set", "hyp", "H001", "status=inconclusive", "confidence=low")
        r = rlib.rows(rlib.load(self.root)[0], "hypotheses.csv")[0]
        self.assertEqual((r["status"], r["confidence"]), ("inconclusive", "low"))
        with self.assertRaises(SystemExit):
            run(self.root, "set", "hyp", "H001", "nonsense=1")


class TestValidateRules(Base):
    def test_hypothesis_needs_prediction_and_refuter(self):
        self.study(); self.hyp(prediction="", refuted_if="")
        code, out = validate(self.root)
        self.assertEqual(code, 1)
        self.assertIn("'prediction' is empty", out)

    def test_untrusted_instrument_caps_confidence(self):
        self.study(); self.hyp()
        run(self.root, "set", "hyp", "H001", "status=supported", "confidence=high", "evidence=V001")
        code, out = validate(self.root)
        self.assertIn("not allowed while the study's instrument is untrusted", out)
        self.assertEqual(code, 1)

    def test_ready_needs_pre_registered_rules_script_and_runsheet(self):
        self.study(); self.hyp()
        run(self.root, "new-exp", "S001", "tone", "--tests", "H001")
        run(self.root, "set", "exp", "E001", "Status=ready")
        set_state(self.root, **{"Awaiting owner": "E001"})
        code, out = validate(self.root)
        self.assertEqual(code, 1)
        self.assertIn("'Pass rule' must be filled in", out)
        self.assertIn("Script not found", out)
        self.assertIn("run sheet", out)

    def test_ready_experiment_validates_and_state_must_list_it(self):
        self.study(); self.hyp(); self.ready_exp()
        run(self.root, "set", "exp", "E001", "Status=ready")
        code, out = validate(self.root)
        self.assertEqual(code, 1)
        self.assertIn("Awaiting owner is none but ready experiments are ['E001']", out)
        set_state(self.root, **{"Awaiting owner": "E001"})
        code, out = validate(self.root)
        self.assertEqual(code, 0, out)

    def test_research_lag_must_match_notes(self):
        self.study()
        (self.root / "RESEARCH/notes/RNOTE_2026-01-01_0000_S001.md").write_text("**Study:** S001\n**Mode:** R-PLAN\n")
        code, out = validate(self.root)
        self.assertIn("Research lag is '0' but 1 research notes exist", out)
        set_state(self.root, **{"Research lag": "1"})
        self.assertEqual(validate(self.root)[0], 0)

    def test_decided_gate_needs_decision_in_decisions_md(self):
        self.study()
        run(self.root, "add", "gate", "S001", "stage=0", "question=q", "rule=r1 below 20 ms")
        run(self.root, "set", "gate", "G001", "status=decided", "outcome=pass", "impact=x", "decision=D099")
        code, out = validate(self.root)
        self.assertIn("decision 'D099' is not in ACTIVE_DOCS/DECISIONS.md", out)

    def test_task_with_pending_gate_cannot_be_done(self):
        self.study()
        run(self.root, "add", "gate", "S001", "stage=0", "question=q", "rule=r")
        a = self.root / "ACTIVE_DOCS"
        (a / "QUEUE.md").write_text("# q\n## Ready / waiting\n## Done\n- [x] T001 | W1 | S | deps: none | thing\n")
        (a / "tasks/T001.md").write_text("# T001\n\nID: T001\nDetail: stub\nWave: 1\nDepends: none\nSize: S\nGate: G001\n")
        code, out = validate(self.root)
        self.assertIn("gate G001 is still pending", out)

    def test_retroactive_evidence_capped_at_medium(self):
        self.study(); self.hyp()
        run(self.root, "set", "hyp", "H001", "status=supported", "confidence=high", "evidence=V001")
        run(self.root, "new-exp", "S001", "old", "--tests", "H001", "--retroactive")
        studies = rlib.load(self.root)
        s = studies[0]
        # trust must be trusted for this specific rule to be the one that fires
        p = s["dir"] / "STUDY.md"
        rlib.set_card_field(p, "Instrument trust", "trusted")
        dm = self.root / "RESEARCH/studies" / s["name"] / "evidence.csv"
        rlib.write_csv(dm, rlib.HEADERS["evidence.csv"], [{"id": "V001", "study": "S001", "experiment": "E001", "run": "x", "date": "d", "pack": "legacy-import", "pack_sha256": "a", "digest_dir": "", "raw_listed": "", "analyzed": "yes", "notes": ""}])
        code, out = validate(self.root)
        self.assertIn("high confidence from retroactive evidence only", out)


class TestPackAndIngest(Base):
    def test_pack_roundtrip_and_hash_check(self):
        self.study(); self.hyp(); self.ready_exp()
        pack = self.make_pack()
        m, probs = rpack.check(pack)
        self.assertEqual((m["experiment"], m["run"], probs), ("E001", "r1", []))
        big = next(e for e in m["files"] if e["role"] == "raw")
        self.assertFalse(big["included"])
        self.assertEqual(len(big["sha256"]), 64)

    def test_blank_notes_flagged(self):
        self.study(); self.hyp(); self.ready_exp()
        pack = self.make_pack(notes=rpack.NOTES_TEMPLATE)
        self.assertTrue(any("not filled in" in p for p in rpack.check(pack)[1]))

    def test_tampered_pack_is_refused(self):
        self.study(); self.hyp(); self.ready_exp()
        pack = self.make_pack()
        bad = Path(self.tmp) / "bad.zip"
        with zipfile.ZipFile(pack) as zi, zipfile.ZipFile(bad, "w") as zo:
            for n in zi.namelist():
                zo.writestr(n, b"tampered" if n == "m.csv" else zi.read(n))
        self.assertTrue(any("hash mismatch" in p for p in rpack.check(bad)[1]))
        with self.assertRaises(SystemExit):
            with contextlib.redirect_stdout(io.StringIO()):
                research.main(["--root", str(self.root), "ingest", str(bad)])

    def test_ingest_files_evidence_and_refuses_duplicates(self):
        self.study(); self.hyp(); card = self.ready_exp()
        run(self.root, "set", "exp", "E001", "Status=ready")
        pack = self.make_pack()
        out = run(self.root, "ingest", str(pack))
        self.assertIn("ingested as V001", out)
        s = rlib.load(self.root)[0]
        ev = rlib.rows(s, "evidence.csv")[0]
        self.assertEqual((ev["experiment"], ev["analyzed"]), ("E001", "no"))
        self.assertTrue((self.root / ev["digest_dir"] / "manifest.json").exists())
        self.assertTrue((self.root / ev["digest_dir"] / "m.csv").exists())
        self.assertIn("raw.wav", ev["raw_listed"])
        with self.assertRaises(SystemExit):
            run(self.root, "ingest", str(pack))

    def test_import_legacy_lists_big_files_by_hash(self):
        self.study(); self.hyp()
        run(self.root, "new-exp", "S001", "legacy", "--tests", "H001", "--retroactive")
        d = Path(self.tmp) / "old"; d.mkdir()
        (d / "small.txt").write_text("hi")
        (d / "big.bin").write_bytes(b"x" * (research.DIGEST_MAX + 10))
        (d / "tone.wav").write_bytes(b"RIFF" + b"\0" * 100)
        out = run(self.root, "import", "--study", "S001", "--exp", "E001", "--run", "legacy1", "--note", "orig session 1", str(d))
        self.assertIn("imported as V001", out)
        ev = rlib.rows(rlib.load(self.root)[0], "evidence.csv")[0]
        self.assertIn("big.bin", ev["raw_listed"])
        self.assertTrue((self.root / ev["digest_dir"] / "small.txt").exists())
        self.assertFalse((self.root / ev["digest_dir"] / "big.bin").exists())
        self.assertIn("tone.wav", ev["raw_listed"])  # audio is listed by hash even when small
        self.assertFalse((self.root / ev["digest_dir"] / "tone.wav").exists())

    def test_retroactive_analyzed_experiment_needs_no_script(self):
        self.study(); self.hyp()
        run(self.root, "new-exp", "S001", "legacy", "--tests", "H001", "--retroactive")
        run(self.root, "import", "--study", "S001", "--exp", "E001", "--run", "l", "--note", "x", str(Path(self.tmp)))
        run(self.root, "set", "ev", "V001", "analyzed=yes")
        run(self.root, "set", "exp", "E001", "Status=analyzed", "Pass rule=legacy: not pre-registered", "Fail rule=legacy: not pre-registered")
        code, out = validate(self.root)
        self.assertEqual(code, 0, out)


class TestNotesPrompt(unittest.TestCase):
    def test_ask_notes_fills_every_line_and_defaults_to_unknown(self):
        import builtins
        answers = iter(["b128", "steps", "", "", "none", "vol 20"])
        old = builtins.input
        builtins.input = lambda prompt="": next(answers)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                txt = rpack.ask_notes()
        finally:
            builtins.input = old
        self.assertIn("b128", txt)
        self.assertEqual(txt.count("unknown"), 2)
        self.assertNotEqual(txt.strip(), rpack.NOTES_TEMPLATE.strip())


class TestStatusAndFold(Base):
    def test_status_walks_the_lifecycle(self):
        self.study()
        self.assertIn("NEXT: R-PLAN S001", run(self.root, "status"))
        self.hyp()
        run(self.root, "new-exp", "S001", "tone test", "--tests", "H001")
        self.assertIn("NEXT: R-BUILD S001", run(self.root, "status"))
        self.ready_exp(create=False)
        run(self.root, "set", "exp", "E001", "Status=ready")
        self.assertIn("NEXT: WAIT-OWNER S001", run(self.root, "status"))
        run(self.root, "add", "gate", "S001", "stage=0", "question=q", "rule=r", "requires=E001")
        run(self.root, "set", "exp", "E001", "Status=analyzed")
        self.assertIn("NEXT: R-SYNTH S001 - gate G001 is ready", run(self.root, "status"))

    def test_status_lists_tasks_blocked_by_gate(self):
        self.study()
        run(self.root, "add", "gate", "S001", "stage=0", "question=q", "rule=r")
        (self.root / "ACTIVE_DOCS/tasks/T001.md").write_text("ID: T001\nGate: G001\n")
        self.assertIn("T001 (waits for G001)", run(self.root, "status"))

    def test_lag_three_forces_synth_and_fold_resets(self):
        self.study()
        for i in range(3):
            (self.root / f"RESEARCH/notes/RNOTE_2026-01-0{i+1}_0000_S001.md").write_text("**Study:** S001\n**Mode:** R-ANALYZE\n")
        self.assertIn("NEXT: R-SYNTH", run(self.root, "status"))
        out = run(self.root, "fold")
        self.assertIn("RNOTE_2026-01-01", out)
        self.assertEqual(list((self.root / "RESEARCH/notes").glob("RNOTE_*.md")), [])
        self.assertEqual(len(list((self.root / "ARCHIVE/retired_research_notes").glob("RNOTE_*.md"))), 3)


class TestLearningAndShowcase(Base):
    def test_new_study_copies_learning_showcase_and_domain(self):
        run(self.root, "new-study", "Market study", "--type", "investigate", "--depth", "deep", "--domain", "markets")
        d = next((self.root / "RESEARCH/studies").glob("S001_*"))
        for n in ("LEARNING_LOG.md", "SHOWCASE.md", "DOMAIN.md"):
            self.assertTrue((d / n).exists(), n)
        f = rlib.card_fields((d / "STUDY.md").read_text())
        self.assertEqual((f["Depth"], f["Domain"]), ("deep", "markets"))
        self.assertIn("S001", (d / "LEARNING_LOG.md").read_text())
        self.assertIn("## 9.", (d / "STUDY_REPORT.md").read_text())
        code, out = validate(self.root)
        self.assertEqual(code, 0, out)

    def test_missing_learning_file_is_a_warning_not_an_error(self):
        self.study()
        d = next((self.root / "RESEARCH/studies").glob("S001_*"))
        (d / "LEARNING_LOG.md").unlink()
        code, out = validate(self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("LEARNING_LOG.md missing", out)

    def test_bad_depth_is_an_error(self):
        self.study()
        d = next((self.root / "RESEARCH/studies").glob("S001_*"))
        rlib.set_card_field(d / "STUDY.md", "Depth", "extreme")
        code, out = validate(self.root)
        self.assertNotEqual(code, 0)
        self.assertIn("Depth must be", out)

    def test_unknown_domain_is_refused(self):
        with self.assertRaises(SystemExit):
            run(self.root, "new-study", "X", "--domain", "nope")

    def test_showcase_facts_are_generated_from_csvs(self):
        self.study()
        self.hyp()
        run(self.root, "add", "finding", "S001", "finding=tone clean in shared mode", "evidence=V001", "confidence=low")
        run(self.root, "showcase", "S001")
        d = next((self.root / "RESEARCH/studies").glob("S001_*"))
        facts = (d / "showcase/FACTS.md").read_text()
        self.assertIn("Hypotheses | 1", facts)
        self.assertIn("tone clean in shared mode", facts)
        self.assertIn("untrusted", facts)


class TestRealProject(unittest.TestCase):
    def test_shipped_project_validates(self):
        code, out = validate(ROOT)
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main(verbosity=1)
