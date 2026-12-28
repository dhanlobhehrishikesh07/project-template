import contextlib, io, tempfile, unittest
from pathlib import Path
import docguard


class DocGuard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.put("CODE/a.py", "x = 1\n")
        self.put("docs/a.md", "<!-- covers: CODE/*.py | verified: -->\n# A\n")

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, name, text):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode())

    def kinds(self):
        return [k for k, _, _ in docguard.scan(self.root)]

    def stamp(self):
        with contextlib.redirect_stdout(io.StringIO()):
            docguard.stamp(self.root, "docs/a.md")

    def test_stale_then_verified_then_stale(self):
        self.assertEqual(self.kinds(), ["STALE"])
        self.stamp()
        self.assertEqual(self.kinds(), [])
        self.put("CODE/a.py", "x = 2\n")
        self.assertEqual(self.kinds(), ["STALE"])

    def test_windows_line_endings_are_not_a_change(self):
        self.stamp()
        self.put("CODE/a.py", "x = 1\r\n")
        self.assertEqual(self.kinds(), [])

    def test_undocumented_and_broken_link(self):
        self.stamp()
        self.put("CODE/sub.js", "1\n")
        self.put("docs/b.md", "[gone](nope.md) `[example](x.md)`\n")
        self.assertEqual(sorted(self.kinds()), ["BROKEN LINK", "UNDOCUMENTED"])


if __name__ == "__main__":
    unittest.main()
