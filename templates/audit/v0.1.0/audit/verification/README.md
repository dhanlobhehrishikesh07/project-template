# Verification

Tests and reproductions written by audit sessions go here. List each file and the findings it covers.

| File pattern | Purpose |
|---|---|
| `test_m<n>_reference.py` | maths against independent references (pytest) |
| `<session>_findings_repro.py` | reproduces confirmed findings |
| `<session>_mutation_check.py` | puts deliberate faults in a temporary copy and checks the tests catch them |
| `s0_*` | tool output from the baseline scan |
