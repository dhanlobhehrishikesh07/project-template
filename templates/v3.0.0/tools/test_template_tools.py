"""Tests for the v3 rules in validate.py and pack.py. Run: python3 tools/test_template_tools.py"""
import shutil, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TemplateRules(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = self.tmp / "p"
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns("__pycache__", ".git"))
        # Work on a clean board so the tests also pass in a project that is already under way.
        (self.root / "ACTIVE_DOCS/QUEUE.md").write_text("- [ ] T001 | W1 | S | deps: none | map\n")

    def run_tool(self, name):
        return subprocess.run([sys.executable, str(self.root / "tools" / name), str(self.root)], capture_output=True, text=True)

    def test_done_task_needs_verification_row(self):
        (self.root / "ACTIVE_DOCS/QUEUE.md").write_text("- [x] T001 | W1 | S | deps: none | map\n")
        (self.root / "ACTIVE_DOCS/VERIFICATION.md").write_text("| Task |\n")
        self.assertIn("no row in VERIFICATION", self.run_tool("validate.py").stdout)

    def test_duplicate_problem_id(self):
        (self.root / "ACTIVE_DOCS/PROBLEMS.md").write_text("| P001 | a |\n| P001 | b |\n")
        self.assertIn("duplicate id P001", self.run_tool("validate.py").stdout)

    def test_pack_leaves_out_secrets_and_raw_data(self):
        for rel in ("CODE/.env", "CODE/serviceAccountKey.json", "DATA/raw/prices.csv", "CODE/keep.py"):
            (self.root / rel).write_text("x")
        r = self.run_tool("pack.py")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        names = zipfile.ZipFile(next(self.tmp.glob("PROJECT_v*.zip"))).namelist()
        self.assertIn("p/CODE/keep.py", names)
        for bad in (".env", "serviceAccountKey.json", "prices.csv"):
            self.assertFalse([n for n in names if n.endswith(bad)], bad)


if __name__ == "__main__":
    unittest.main()
