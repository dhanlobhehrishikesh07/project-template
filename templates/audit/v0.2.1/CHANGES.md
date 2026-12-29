# Changes in v0.2.1
- Sessions state how they access the repository; `PACK.bat` for chats that cannot clone.
- `tools/make_update.py` builds the same one-click update every session.
- File hashes ignore line-ending differences between computers.

# Changes in v0.2.0 (from v0.1.0)
- Records are kept in git, split into registers, instead of one log in a zip.
- Depth levels D1 to D3; every file is covered and depth can only go up.
- Traceability: expected, design, code, test, evidence, verdict, action.
- Expectation audit, evidence levels, simulation lab, run-log contract, re-audit loop.
- Checker exits with an error; baseline script creates the coverage rows.

Not yet proven on a real project: the fix loop and the later stages.
