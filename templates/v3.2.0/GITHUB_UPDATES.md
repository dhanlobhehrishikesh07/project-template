# One-click GitHub updates

A guideline for every project on this account: the owner downloads one zip, extracts it and double-clicks one file. Commits and push happen by themselves.

## Owner
1. Right-click the zip, **Extract All**.
2. Double-click `UPDATE.bat` (Mac or Linux: `bash update.sh`).
3. Wait for SUCCESS. If it says FAILED, send the assistant the text or a screenshot.
4. Run `git pull` before next using a local copy.

Run only bundles from your own assistant session. A script can do anything on your PC.

## Assistant
1. Discuss first. Make a bundle only for changes the owner agreed to.
2. The bundle holds `UPDATE.bat`, `update.sh` and the patch files.
3. The script must:
   - work on a fresh clone, never on the owner's local folder;
   - stop if GitHub moved since the bundle was made;
   - push only if the result matches exactly what was tested;
   - be safe to run twice;
   - never force push or rewrite history.
4. With several repositories, prepare and check all of them before pushing any.
5. Never put keys, passwords, private data or market data in a bundle or a commit.
6. Test the script against a local copy first, and say what could not be tested.
7. After the owner reports success, read GitHub and confirm the result.
8. Commit as the owner with the GitHub noreply address, and follow each repository's own commit style.
