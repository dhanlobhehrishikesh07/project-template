#!/usr/bin/env python3
"""Result-pack builder. Runs on the OWNER'S PC (Windows/Linux/Mac), standard library only.

An experiment script (or you, by hand) turns the files of one run into ONE small zip that you
attach to a Claude chat. The zip carries a manifest.json (experiment id, run label, environment,
file hashes, metrics) so the analysis session can verify and ingest it mechanically.

From a script:
    import sys; sys.path.insert(0, "RESEARCH/lib")
    from rpack import ResultPack
    p = ResultPack("E003", "excl256_r1")      # experiment id from the card, run label
    p.add_file("captures/raw_summary.csv")    # small file: copied into the pack
    p.add_raw("captures/raw.wav")             # big file: only name + size + sha256 listed, stays on your PC
    p.metrics(rtt_ms=19.8, bursts_per_s=0.0)  # numbers the card asks for
    p.finish()                                # writes results/E003_excl256_r1.zip (+ notes.txt template)

From the command line:
    python RESEARCH/lib/rpack.py make E003 excl256_r1 --file a.csv --file b.png --raw raw.wav --metric rtt_ms=19.8
    python RESEARCH/lib/rpack.py check results/E003_excl256_r1.zip
    python RESEARCH/lib/rpack.py env            (print the environment record only)

Never put secrets in a pack. Device names and Windows user paths are recorded; use --no-devices
if you do not want to share device names.
"""
import argparse, datetime, hashlib, json, os, platform, re, subprocess, sys, zipfile
from pathlib import Path

SCHEMA = 1
SOFT_LIMIT_MB = 25  # warn above this size (chat attachment friendliness)
NOTES_TEMPLATE = """Notes for this run (edit, then send the pack). One line each; write "unknown" if you do not know.
setting changed since the previous run:
what I did, step by step (if different from the run sheet):
what I saw:
errors, word for word:
other programs running:
anything else (data source, settings, versions):
"""


def ask_notes():
    """Interactive: one question per template line (only when a person is at the keyboard)."""
    lines = NOTES_TEMPLATE.strip().splitlines()[1:]
    out = ["Notes for this run."]
    print("Notes for this run (short answers; Enter on its own = unknown):")
    for q in lines:
        a = input("  " + q.rstrip(":") + ": ").strip() or "unknown"
        out.append(f"{q} {a}")
    return "\n".join(out) + "\n"


def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def _try(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def capture_env(devices=True):
    """Facts about this machine and software. Every probe is optional and failure-tolerant."""
    env = {
        "captured": datetime.datetime.now().isoformat(timespec="seconds"),
        "os": platform.platform(), "machine": platform.machine(),
        "python": platform.python_version(), "cpu_count": os.cpu_count(),
        "packages": {},
    }
    for mod in ("numpy", "scipy", "pandas", "statsmodels", "soundfile", "sounddevice", "matplotlib"):
        v = _try(lambda m=mod: __import__(m).__version__)
        if v:
            env["packages"][mod] = str(v)
    if platform.system() == "Windows":
        out = _try(lambda: subprocess.run(["powercfg", "/getactivescheme"], capture_output=True,
                                          text=True, timeout=5).stdout.strip())
        if out:
            env["power_plan"] = out
    if devices:
        sd = _try(lambda: __import__("sounddevice"))
        if sd:
            env["portaudio"] = _try(lambda: str(sd.get_portaudio_version()[1]))
            env["host_apis"] = _try(lambda: [h["name"] for h in sd.query_hostapis()])
            env["devices"] = _try(lambda: [
                {"id": i, "name": d["name"], "hostapi": d["hostapi"], "in": d["max_input_channels"],
                 "out": d["max_output_channels"], "default_rate": d["default_samplerate"]}
                for i, d in enumerate(sd.query_devices())])
    return env


class ResultPack:
    def __init__(self, exp, run, out_dir="results", devices=True, include_env=True):
        if not re.fullmatch(r"E\d{3}", exp):
            raise ValueError("experiment id must look like E003")
        if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,40}", run):
            raise ValueError("run label: letters, digits, _ . - only (max 40)")
        self.exp, self.run = exp, run
        self.out_dir = Path(out_dir)
        self.files, self.raw, self._metrics = [], [], {}
        self.env = capture_env(devices) if include_env else {}
        self.notes_text = None

    def add_file(self, path, role="data"):
        self.files.append((Path(path), role))
        return self

    def add_raw(self, path):
        self.raw.append(Path(path))
        return self

    def metrics(self, **kw):
        self._metrics.update(kw)
        return self

    def notes(self, text):
        self.notes_text = text
        return self

    def finish(self):
        self.out_dir.mkdir(parents=True, exist_ok=True)
        out = self.out_dir / f"{self.exp}_{self.run}.zip"
        entries, seen = [], set()
        for p, role in self.files:
            if not p.is_file():
                raise FileNotFoundError(p)
            if p.name in seen:
                raise ValueError(f"two files named {p.name}; rename one")
            seen.add(p.name)
            entries.append({"name": p.name, "role": role, "size": p.stat().st_size,
                            "sha256": sha256(p), "included": True})
        for p in self.raw:
            if not p.is_file():
                raise FileNotFoundError(p)
            entries.append({"name": p.name, "role": "raw", "size": p.stat().st_size, "sha256": sha256(p),
                            "included": False, "kept_at": str(p.resolve())})
        if self.notes_text is None and sys.stdin is not None and sys.stdin.isatty():
            self.notes_text = ask_notes()
        notes = self.notes_text if self.notes_text is not None else NOTES_TEMPLATE
        manifest = {"schema": SCHEMA, "experiment": self.exp, "run": self.run,
                    "created": datetime.datetime.now().isoformat(timespec="seconds"),
                    "metrics": self._metrics, "env": self.env, "files": entries,
                    "notes_file": "notes.txt"}
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("manifest.json", json.dumps(manifest, indent=2))
            z.writestr("notes.txt", notes)
            for p, _ in self.files:
                z.write(p, p.name)
        mb = out.stat().st_size / 1e6
        print(f"pack written: {out} ({mb:.1f} MB)")
        if mb > SOFT_LIMIT_MB:
            print(f"WARNING: larger than {SOFT_LIMIT_MB} MB; move big files to --raw (listed by hash, not copied).")
        if self.notes_text is None:
            print("No notes were given (not a keyboard session). Rebuild with --notes <file.txt>: the analysis needs your words.")
        return out


def check(zip_path):
    """Verify a pack. Returns (manifest, problems)."""
    problems = []
    with zipfile.ZipFile(zip_path) as z:
        if "manifest.json" not in z.namelist():
            return None, ["no manifest.json"]
        m = json.loads(z.read("manifest.json"))
        if m.get("schema") != SCHEMA:
            problems.append(f"schema {m.get('schema')} (expected {SCHEMA})")
        if not re.fullmatch(r"E\d{3}", str(m.get("experiment", ""))):
            problems.append("manifest.experiment missing or malformed")
        for e in m.get("files", []):
            if not e.get("included"):
                continue
            if e["name"] not in z.namelist():
                problems.append(f"listed but missing: {e['name']}")
                continue
            if hashlib.sha256(z.read(e["name"])).hexdigest() != e["sha256"]:
                problems.append(f"hash mismatch: {e['name']}")
        if "notes.txt" not in z.namelist():
            problems.append("notes.txt missing")
        elif z.read("notes.txt").decode("utf-8", "replace").strip() == NOTES_TEMPLATE.strip():
            problems.append("notes.txt was not filled in (still the blank template)")
    return m, problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    mk = sub.add_parser("make")
    mk.add_argument("exp")
    mk.add_argument("run")
    mk.add_argument("--file", action="append", default=[], help="small file to include (repeatable)")
    mk.add_argument("--raw", action="append", default=[], help="big file: list name+hash only (repeatable)")
    mk.add_argument("--metric", action="append", default=[], help="name=value (repeatable)")
    mk.add_argument("--notes", help="path of a filled notes text file")
    mk.add_argument("--out", default="results")
    mk.add_argument("--no-devices", action="store_true")
    ck = sub.add_parser("check")
    ck.add_argument("pack")
    sub.add_parser("env")
    a = ap.parse_args(argv)
    if a.cmd == "env":
        print(json.dumps(capture_env(), indent=2))
        return 0
    if a.cmd == "check":
        m, probs = check(a.pack)
        print("experiment:", (m or {}).get("experiment"), "run:", (m or {}).get("run"))
        for p in probs:
            print("PROBLEM:", p)
        print("pack OK" if not probs else "pack has problems")
        return 1 if probs else 0
    p = ResultPack(a.exp, a.run, a.out, devices=not a.no_devices)
    for f in a.file:
        p.add_file(f)
    for f in a.raw:
        p.add_raw(f)
    for kv in a.metric:
        k, _, v = kv.partition("=")
        try:
            v = float(v) if ("." in v or "e" in v.lower()) else int(v)
        except ValueError:
            pass
        p.metrics(**{k: v})
    if a.notes:
        p.notes(Path(a.notes).read_text(encoding="utf-8"))
    p.finish()
    return 0


if __name__ == "__main__":
    sys.exit(main())
