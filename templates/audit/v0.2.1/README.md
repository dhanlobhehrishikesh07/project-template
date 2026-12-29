# Audit template v0.2.1 (draft)

Full-project audit with deeper work on the parts that matter most. Records live in the project's git repository, in `audit/`.

## Start
1. Copy the `audit/` folder into the project repository.
2. Fill the focus and success goals in `audit/PLAN.md`. Commit.
3. Run `python audit/tools/baseline.py`. Commit.
4. Set the address and name in `audit/PACK.bat`.
5. Send each new chat: `Read audit/START_HERE.md and follow it: do the next step, then give me the update.`

## Layout
| Path | Holds |
|---|---|
| `START_HERE.md` | rules for every session |
| `STATE.json` | where we are and what is next |
| `PLAN.md` | focus, stages, depth levels, done criteria |
| `registers/` | coverage, requirements, trace, findings, risks, decisions |
| `sessions/` | one handoff note per session |
| `evidence/` | tests, reproductions and logs, listed in `MANIFEST.csv` |
| `packs/` | extra methods: adaptive control, simulation lab, run logs |
| `tools/` | baseline, checker and the checker's tests |

The checker compares rows with the last commit. To catch deletions already committed, give an older commit: `python audit/tools/check_audit.py <ref>`.

See [CHANGES.md](CHANGES.md). No audit proves there are no bugs.
