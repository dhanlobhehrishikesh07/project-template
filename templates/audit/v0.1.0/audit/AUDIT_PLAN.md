# Audit plan

Goal, in order: (1) the maths and domain logic are correct, (2) the code is correct and safe, (3) features are connected and work together.
No audit proves zero bugs. This one records what was checked, how, and what was not.

## The stages

| Stage | Sessions | Question answered | Starts when |
|---|---|---|---|
| 0 Baseline and automated scan | S0 (and the owner's target-machine run) | What can tools find, and what fails today? | Now |
| 1 Maths and domain logic | M1-M<n> | Are the results right? | S0 done |
| 2 Code | C1-C<n> | Is the code safe, complete and robust? | Stage 1 done |
| 3 Wiring and cross-feature | W1-W<n> | Does each control reach its effect, and do features coexist? | Stage 2 done |
| 4 Parameter optimisation | O1 | Can it perform better? | No open S1 or S2 |
| 5 Final verification | V1 | Is it ready? | Stage 4 done |

The owner decides whether open S1 findings block the next stage. Code changed by a fix must pass its maths tests again.

## S0: baseline and automated scan
Record file hashes and the test results. Run lint, unused-code, security, coverage and sanitizer tools for the language.
Tool output is a `LEAD` until confirmed. The owner does a clean install and run on the target machine.

## Stage 1: maths and domain logic

| Session | Group | Code files | Code lines | Test lines |
|---|---|---|---|---|
| M1 | <group> | | | |

Method per function: state what it should compute, find an independent reference, write a numeric test
with a stated tolerance, run it, record PASS or a finding. Keep new tests in `audit/verification/`.

| Topic | Reference check |
|---|---|
| <formula or algorithm> | <standard, textbook formula or hand calculation> |

## Stage 2: code

| Session | Group | Code files | Code lines | Test lines |
|---|---|---|---|---|
| C1 | <group> | | | |

Read every line. Check: crashes and edge cases, thread safety, rules for time-critical paths, hidden errors,
stubs and incomplete work, unused code, resource cleanup, file and deserialisation safety, and whether each
test would fail if the code were wrong (deliberate faults on a temporary copy).

## Stage 3: wiring and cross-feature

| Session | Journey |
|---|---|
| W1 | <end-to-end user journey> |

For every feature, one row in `FEATURE_MATRIX.csv`: control, callback, setting, engine call, output,
saved, restored, proof, result. A feature passes only when the whole chain is shown.
Also test failure paths: missing dependency, lost device or network, bad input file.

## Stage 4: parameter optimisation
Name a numeric goal, record the baseline, change one parameter or a declared group within valid limits,
keep it only if nothing else gets worse, confirm with a fair side-by-side comparison, log old and new values.

## Stage 5: done means
No open S1 or S2; S3 and S4 fixed or accepted by the owner; all coverage rows DONE or N/A; full tests pass
on the target machine; a long heavy run with no crash, drift or memory growth; the owner's manual tests passed.

A session too big to finish marks files PARTIAL and continues next time. Quality comes before speed.
