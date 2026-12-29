"""Run from anywhere: reports project files changed since the baseline, and coverage."""
import collections, csv, hashlib, os

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
base = dict(csv.reader(open("audit/BASELINE_SHA256.csv", newline="")))
skip = {"__pycache__", ".pytest_cache", ".spatial_cache", "logs"}
now = {}
for d, dirs, files in os.walk("PROJECT"):
    dirs[:] = [x for x in dirs if x not in skip]
    for f in files:
        p = os.path.join(d, f).replace(os.sep, "/")
        with open(p, "rb") as fh:
            now[p] = hashlib.sha256(fh.read()).hexdigest()
base = {p: h for p, h in base.items() if not skip & set(p.split("/"))}
for label, items in (("CHANGED", [p for p in base if p in now and now[p] != base[p]]),
                     ("REMOVED", [p for p in base if p not in now]),
                     ("ADDED", [p for p in now if p not in base])):
    print(label, len(items))
    for p in sorted(items)[:30]:
        print("  ", p)
rows = list(csv.DictReader(open("audit/COVERAGE.csv", newline="")))
for col in ("maths_status", "code_status"):
    print(col, dict(collections.Counter(r[col] for r in rows)))
