# START HERE: instructions for every AI audit session

## The one-line prompt (same every time)

```
Open this zip, read START_HERE.md and follow it: do the next step, then give me back the whole updated project as one zip.
```

Other prompts (add them to the line above, or send them with the latest zip):

- `fix F-NNN` : fix only that finding (several IDs are allowed).

## Save everything in the zip (every session)

Chat is not remembered between sessions, so anything left only in a reply is lost.

- Give every problem, suspicion or unchecked point its own `F-` row in `AUDIT_LOG.md`, even a small one.
  Use `LEAD` if not reproduced. Do not leave it only in session notes or in the reply.
- Save the person's decisions, approvals and target-machine notes in the session history.
- Keep new tests and reproductions in `audit/verification/`.
- This applies to fix sessions and to follow-up questions that change anything.

## Zip name

`AUDIT_PROJECT_after-<session>.zip`, where `<session>` is the last audit session in status-table order
that is `DONE`, for example `AUDIT_PROJECT_after-M2.zip`. Add to the end as needed:

- `_M3-partial` if the next session was started but not finished.
- `_fix-F-NNN` for findings fixed since that audit session (list each ID; more than three: `_fix-5-findings`).

The folder inside the zip is always `AUDIT_PROJECT`.

## The person's workflow

The one-line prompt above is enough from start to finish. One chat at a time, always with the newest zip
(never parallel chats, their notes would split). First all audit sessions up to the last wiring session, then fix the findings
(several chats if needed), then O1 and V1. Until F-NNN is `FIXED`, remind the person in one line to back up
their project files.

## How to choose the next step

1. If the person's message asks to fix findings (for example "fix F-NNN"), run a FIX SESSION for those only.
2. Otherwise, if a `CONFIRMED` S1 finding is still open, remind the person in one line and continue (their decision:
   find all issues first, fix later).
3. Otherwise, take the first session in the `AUDIT_LOG.md` status table that is not `DONE`
   (S0, M*, C*, W*, O1, V1). Resume a `PARTIAL` one.
   But if that is O1 or V1 and findings are still `CONFIRMED` or `LEAD`, run a FIX SESSION first:
   S1, then S2, S3, S4. Reproduce a `LEAD` before fixing it, or mark it `REJECTED` with the reason.
4. The target-machine run belongs to the person. If there are no notes for it, remind them once and continue.

Say which session you chose in your first line.

**Audit session:** read `audit/AUDIT_PLAN.md`, do that one session, change nothing under `PROJECT/`.
**Fix session:** write a failing test, make the smallest fix, show the test passing, run related tests.

**Before finishing:** update `audit/AUDIT_LOG.md` (status, findings, session history) and
`audit/COVERAGE.csv`, run `python audit/check_audit.py`, zip the whole `AUDIT_PROJECT` folder
(without caches), name it as in "Zip name", and tell the person in a few lines what was done, what was not checked and what comes next.

## Truth order (when two things disagree)

1. What you observe by running the code.
2. The code itself.
3. `audit/AUDIT_LOG.md`, the only record of audit status and findings.
4. README, CHANGELOG, docs and comments. These are **claims to be checked**, never proof.

`CODE_INVENTORY.xlsx` is a snapshot of names and line numbers from the baseline.
It helps you find things. It does not say that anything works.

## Rules

1. One session ID at a time. A problem seen outside its scope is logged as `LEAD`, not chased.
2. Read every line of every file in the session scope. Do not judge a file from its docstring.
3. No finding without evidence: file, line, and a reproduction, calculation or quoted line.
4. Say `NOT CHECKED` when something could not be checked (hardware, operating system, external services).
5. Never weaken, skip or delete a test to make it pass.
6. A test written by AI may share the code's mistake. Check maths against an independent
   formula or a published standard, not against the code under test.
7. Audit sessions do not edit anything under `PROJECT/`. New tests go in `audit/verification/`.
8. If the session runs short, mark unfinished files `PARTIAL` with the last line read.
9. Never invent results. An empty findings list is acceptable if the checks are listed.
10. Do not delete earlier findings. Change their status and say why.

## Finding statuses

`LEAD` suspicion, `CONFIRMED` reproduced, `FIXED` changed with a test,
`VERIFIED` rechecked by a later session or by you, `REJECTED` not a bug (give the reason).

## Severity

- **S1** crash, data loss, dangerous output, or security hole
- **S2** wrong result, or a feature that is not connected
- **S3** works in the normal case, fails in an edge case
- **S4** cleanup, wording, unused code
