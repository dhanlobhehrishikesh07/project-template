# How to use (for you, not for Claude)

## Every session, always the same
1. Open a NEW chat. Attach the LATEST zip (highest `_v###`).
2. Paste the one line from `PROMPT.txt`:  `Read START_HERE.md in the attached zip and follow it exactly.`
3. Claude reports, does one task, and hands back a new zip. That zip replaces the old one. Keep only the newest.

## First time
1. Put your code in `CODE/`. Edit `ACTIVE_DOCS/STATE.md` (project name) and `README.md` (2-3 lines).
2. Zip the folder as `PROJECT_v001.zip`. Paste the one-line prompt and add `goal: build X` on the next line.
3. Session 1 runs task T001 (maps your old code into PROJECT_MAP.md). Session 2 plans the goal (PLAN mode): a phase, small tasks,
   and one card per task listing the files to read, directories allowed for searching, and files it may change.
4. Then it loops: one task per session (WORK), documentation folding when notes pile up (DOC), a check of "done" claims
   when a phase ends (AUDIT).

## Modes (Claude picks automatically)
WORK, DETAIL (fill later task cards), PLAN, DOC, AUDIT, RESUME. Doc lag (unfolded notes) of 3 forces DOC; at 6 coding is refused
unless you type `force`.

## When you hit the usage limit (or switch accounts)
- Wait, or open another account. Attach the LAST zip Claude gave you. Same one-line prompt. Nothing else is needed.
- Anything Claude did after its last delivered zip is lost. That is why tasks are small and zips are delivered after every task.
- Never edit files inside the zip yourself unless you also bump the Version in STATE.md.

## Overrides (add a line after the prompt)
`mode: doc` | `mode: plan` | `mode: audit` | `task: T004` | `goal: ...` | `force` (code despite doc lag 6+) | `skip audit`

## Suggested settings (claude.ai, free plan; check what your account offers)
- WORK / RESUME: Sonnet 5.5, medium effort. PLAN or hard bugs: high effort only if needed.
- DOC: low effort, or Haiku, to save usage.
- Turn off web search unless the task needs it. One task per chat. Do not continue old chats.
- Needs code execution / file creation enabled in Claude settings so it can unzip and build the zip.
  If that is unavailable, Claude uses the FALLBACK in START_HERE.md.

## Privacy
The zip includes ARCHIVE/ (old notes). Claude is told not to read it, but it IS uploaded. Delete ARCHIVE/ contents
from the zip before uploading if they are sensitive. Never store secrets in any file.
