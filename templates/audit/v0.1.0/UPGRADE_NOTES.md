# Gaps seen in v0.1.0 (to discuss; nothing changed yet)

1. `check_audit.py` always exits successfully. It does not check finding IDs, statuses or coverage against real files.
2. The baseline covers only the project, so an edit or deletion in `audit/` goes unnoticed.
3. No script creates the baseline, coverage rows or code inventory.
4. No list of packages and system libraries needed to re-run the verification.
5. The source audit had not yet run its later code sessions, wiring, optimisation or final check.
6. No finding in it was FIXED or VERIFIED, so the fix loop is untested.
7. The same kind of assistant finds and checks. A separate reviewer step would help.
8. MPSAS needs concurrency, multi-device and fault-injection sessions.
