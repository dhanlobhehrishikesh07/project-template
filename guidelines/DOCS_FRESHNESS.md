# Documentation rules

A guideline for every project on this account. The checker is `templates/v3.2.0/tools/docguard.py`; projects made from older templates add it once.

## Where things go
| Place | Holds |
|---|---|
| `CODE/` | Source and tests |
| `docs/` | How the code works now |
| `ACTIVE_DOCS/` | Plans, state and decisions |
| `ARCHIVE/` | Old material, never edited, not checked |

## Rules
1. Every code file is covered by at least one document in `docs/`.
2. The document declares what it covers on one line at the top, for example `<!-- covers: CODE/app/*.py | verified: -->`.
3. When covered code changes, update the document in the same commit, then run `python tools/docguard.py stamp docs/NAME.md`.
4. Never stamp a document you have not compared with the code.
5. Prefer one short page per area over one large document.
6. Generate lists and tables from the code where you can, rather than typing them.

## What the check cannot see
It cannot tell whether an explanation or diagram is true. A person or a review session still reads it.

## Turn on the local check (once per copy)
`git config core.hooksPath .githooks`
