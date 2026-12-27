# Maintaining this repository

## Rules
1. A released folder in `templates/` is never edited. A fix is a new version.
2. Versions are `MAJOR.MINOR.PATCH`: major changes the workflow or layout, minor adds a feature, patch fixes a fault.
3. Every release has a folder, a tag, a CHANGELOG entry, a README row and a line in `templates/RELEASES.tsv`.
4. No keys, `.env` files, raw data or personal data.

## Release a new version (example v3.1.0, PowerShell)
1. `Copy-Item templates\v3.0.0 templates\v3.1.0 -Recurse` and make the changes there.
2. In that folder run `python tools/validate.py .` and both `tools/test_*.py` files.
3. Update `CHANGELOG.md`, `README.md` and the path in `.github/workflows/check.yml`.
4. `git add -A`, then `git rev-parse "$(git write-tree):templates/v3.1.0"`. Add the version and that hash, tab-separated, to `templates/RELEASES.tsv`.
5. `git add -A`, `python maintenance/check_repo.py`, commit, `git tag -a v3.1.0 -m "..."`, push `main` and the tag.

## Improving the template
When a real project hits a problem with the workflow, open a GitHub issue: what happened, which version, what should change.
Collect the issues into the next version.
