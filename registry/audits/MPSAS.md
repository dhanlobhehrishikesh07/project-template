# MPSAS audit

State: live records are in [MPSAS `audit/`](https://github.com/dhanlobhehrishikesh07/MPSAS/tree/main/audit). Template: [v0.2.1](../../templates/audit/v0.2.1/).

## Owner decisions
- Audit records are public and kept in full. Keys, tokens and personal data are never saved.
- Audit the whole project. Go deepest on the MultiGate adaptive throttling engine, wherever its logic lives.
- Find all issues first, fix in later upgrade sessions, then re-audit. A separate expectation audit is allowed.
- Real-device proof is hard now: use expectations to decide what to test and simulation to test it. Real run logs come later.

## Expectations (to become requirements in A2)
| It should | Meaning |
|---|---|
| Sense | know CPU, disk, network and service limits |
| Adapt | raise files per hour when there is room |
| Protect | back off before things break; devices respect the shared limit |
| Heal | recover without help, losing no file |
| Remember | start from what it learned (may be new work) |
| Explain | say why it changed speed |

It should feel like a living system. Correct files come before higher files per hour.
Targets are set per workload (small, mixed, large files).

## Next
See `audit/STATE.json` in MPSAS.
