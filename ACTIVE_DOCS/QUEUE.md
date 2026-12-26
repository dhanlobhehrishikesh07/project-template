# Task queue (index only; details live in tasks/T###.md)

Line format: `- [ ] T### | W# | S/M | deps: T001, T002 or none | title`
Markers: `[ ]` ready/waiting, `[~]` in progress (max one), `[x]` done (move under Done).
Ready = `[ ]` and all deps are `[x]`. Lowest wave first, then lowest ID.
Every line needs a card `ACTIVE_DOCS/tasks/T###.md`. Wave and deps here must match the card (validate.py checks).

## Ready / waiting
- [ ] T001 | W1 | S | deps: none | Map the existing code into PROJECT_MAP.md

## Done
