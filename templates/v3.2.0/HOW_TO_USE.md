# How to use (for you)

## First time
1. Copy this folder, name the project in `ACTIVE_DOCS/STATE.md`, put any existing code in `CODE/`.
2. Zip it, attach it to a new chat, paste the "Start a new project" prompt from `PROMPTS.md`.
3. Session 1 maps the code (T001). Session 2 plans phases and task cards. Then one task per session.

## The loop
PLAN -> WORK (one task) -> you run the owner check -> REVIEW for risky tasks -> DOC -> AUDIT at the end of a phase.
Research (`r-plan` ... `r-synth`) runs beside it when a question needs measurement: see `RESEARCH/README.md`.

## Save usage
One task per chat. Always attach only the newest zip. Keep STATE.md under 60 lines. Keep big data in `DATA/raw/` (it is not packed).
Use web search only when the task needs current facts. Use a stronger model or higher effort for PLAN, REVIEW and hard bugs.

## Git
Commit after each delivered zip and tag each finished phase. CI (`.github/workflows/check.yml`) runs the checks on every push.
Never commit keys, `.env` files or raw data. Decide whether the repository is private before the first push.

## What this does not do
It cannot prove code is correct, replace a human reviewer, or make a research result true. It makes claims traceable and gaps visible.
