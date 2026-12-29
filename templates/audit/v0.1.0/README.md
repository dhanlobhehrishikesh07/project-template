# Audit template v0.1.0 (draft, extracted as used)

A session-by-session AI audit of an existing project. Extracted from a real audit, with all project content removed.

## Layout
```
START_HERE.md          instructions every session reads
PROJECT/               the project being audited (copy it in)
audit/
  AUDIT_PLAN.md        stages and sessions
  AUDIT_LOG.md         the only record of status, findings and history
  COVERAGE.csv         one row per file: maths and code status
  FEATURE_MATRIX.csv   one row per feature, control to output
  check_audit.py       reports changed files and coverage counts
  BASELINE_SHA256.csv  create at the start: path,sha256 (no header)
  verification/        reference tests, reproductions, mutation checks
```
The original also had `BASELINE_TESTS.txt` (first test run) and `CODE_INVENTORY.xlsx` (names and line numbers).

## The prompt design
| Technique | What it prevents |
|---|---|
| Same one-line prompt every session | the owner having to re-explain |
| Instructions and memory kept inside the zip | lost context between chats |
| Fixed rule for choosing the next step | the assistant picking easy work |
| One session ID at a time | shallow, wide reviews |
| Truth order: running code, code, log, docs | trusting comments |
| Evidence required; `LEAD` until reproduced | invented findings |
| `NOT CHECKED` must be stated | false confidence |
| Audit and fix sessions separated | silent changes during an audit |
| Independent reference for maths | tests copying the code's mistake |
| Deliberate faults | tests that pass whatever the code does |

## Use
Copy this folder, put the project in `PROJECT/`, fill the placeholders in the plan, create the baseline, then send
the one-line prompt from `START_HERE.md`.
