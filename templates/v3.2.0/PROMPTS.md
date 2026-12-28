# Prompt library

New chat, attach the latest zip, paste one block.

## Start a new project
```
Read START_HERE.md in the attached zip and follow it exactly.
goal: <what to build, for whom, and how we will know it works>
```

## Next task (normal session)
```
Read START_HERE.md in the attached zip and follow it exactly.
```

## One chosen task
```
Read START_HERE.md in the attached zip and follow it exactly.
task: T004
```

## Plan a new feature
```
Read START_HERE.md in the attached zip and follow it exactly.
mode: plan
goal: <feature, constraints, what is out of scope>
```

## Report a bug
```
Read START_HERE.md in the attached zip and follow it exactly.
mode: plan
goal: fix this bug. Steps: ... Expected: ... Got: <exact error>
```

## Send real-machine results
```
Read START_HERE.md in the attached zip and follow it exactly.
results:
T004: pass or fail, exact output
```

## Independent review (use a fresh chat)
```
Read START_HERE.md in the attached zip and follow it exactly.
mode: review
task: T004
```

## Research a question
```
Read START_HERE.md in the attached zip and follow it exactly.
mode: r-plan
study: new
goal: <question>. Portfolio depth. Domain markets.
```

## Check the "done" claims
```
Read START_HERE.md in the attached zip and follow it exactly.
mode: audit
```

## Tidy the documents
```
Read START_HERE.md in the attached zip and follow it exactly.
mode: doc
```

## Cut off mid-task
```
Read START_HERE.md in the attached zip and follow it exactly.
```
(attach the last zip; nothing else)

## Check and refresh stale documents
```
Read START_HERE.md and docs/DOCS_RULES.md and follow them.
Run tools/docguard.py. For each warning, compare the document with the code, correct it, then stamp it.
Do not change code. List anything you could not verify.
```

## Add the document check to an existing project
```
Copy tools/docguard.py, .githooks, .github/workflows/docs-check.yml and docs/DOCS_RULES.md into this project.
Add covers lines to its documents. Warnings only. Show me the plan first.
```
