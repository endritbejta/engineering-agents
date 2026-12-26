# Older release records

Moved from the [roadmap](ROADMAP.md) to keep it short.

## 0.4.0 record

Completed 2026-12-23. Tested with Claude Code 2.1.357. Design:
[ADR-0007](decisions/0007-recovery.md).

| Item | Built | Evidence |
|---|---|---|
| Run file | `recovery.md`, run-file template, `.engineering-team/` in the target repository | Eval `interrupted`: a session is killed in its second of four tasks. A new session finished everything without redoing work in 3/3 runs (0.3.0: 0/3) |
| `plan`, `status` | Two skills | Eval `plan` 3/3: plan saved, no file changed. Eval `status` 3/3, added after 0.5.0 ($0.76): wrong record noticed, no file changed |
| Failure rules | "When a task fails" in `recovery.md` | Eval `stuck` 3/3: contradiction reported, no brief repeated |
| Checkpoints | `skills/checkpoint/checkpoint.sh` and `.ps1` | `tests/checkpoint.py` in CI on every platform. Eval `risky` 3/3. Eval `restore` 3/3, added after 0.5.0 ($0.89): the lead lists the losses and waits for approval. Two rounds of independent review reproduced five ways to lose files; all fixed and tested |
| Scope check | `changed` in the checkpoint skill | Tested for every kind of change. Eval `creep` 3/3 |

Evals, 3 runs per case (list price). The seven 0.3.0 cases still pass 21/21 at the
same cost ($4.84, was $4.83). New cases:

| Case | 0.3.0 | 0.4.0 |
|---|---|---|
| interrupted | **0/3** ($0.83) | **3/3** ($1.70) |
| risky | work survived 3/3, but no checkpoint ($0.57) | 3/3 ($0.64) |
| resume | 3/3 ($1.43) | 3/3 ($1.52) |
| stuck | 3/3 ($1.50) | 3/3 ($1.59) |
| creep | 3/3 ($0.47) | 3/3 ($0.47) |
| plan | not available | 3/3 ($1.09) |

So the proven gain is continuing interrupted work. The failure and scope rules
write down what the lead already did in these small cases.

## 0.3.0 record

Completed 2026-12-23. Tested with Claude Code 2.1.357.

**Correction, 2026-12-24:** "Evidence log" below held only in cloud containers,
where it was tested. On a normal computer no log was written. Fixed in 0.5.1.

| Item | Built | Evidence |
|---|---|---|
| Defects F1, F11 | `scripts/team.sh`, `team.ps1`, `team-settings.json`; worktree rules in `team.md` and `software-engineer.md` | Hook input shows the lead at `high` by default and `low` with `--effort low`. Eval `parallel` 3/3 with the launcher's setting and 3/3 without it |
| Behavior evals | `evals/run.py`, 7 cases | Table below |
| Hook runtime | `hooks/run.ps1`, valid in sh and PowerShell ([ADR-0006](decisions/0006-hooks-for-evidence-and-reports.md)) | CI starts it with the real CLI on Linux, macOS, and Windows with and without Git Bash |
| Report check | `hooks/team-hook.sh`, `team-hook.ps1` | `tests/hooks/run.py`. Live: a one-line claim was sent back once and then completed |
| Evidence log | Same hook; "Evidence log" in `team.md` | Live: showed `FAILED` for a test command and hid a planted secret. The lead read it in every `parallel` and `false-claim` run |
| Safety docs | README: permission modes, `ask` and `deny` rules | Each mode tried live; five force-push spellings blocked, one known gap (I4) |
| Windows scripts | - | CI runs `install.ps1` (install, status, update, uninstall) and `team.ps1` (with a stand-in for `claude`) on Windows PowerShell 5.1 and PowerShell 7 |

Evals, 3 runs per case, passed runs (list price):

| Case | 0.2.0 | 0.3.0 |
|---|---|---|
| trivial | 3/3 ($0.31) | 3/3 ($0.31) |
| explore | 3/3 ($0.58) | 3/3 ($0.64) |
| review | 3/3 ($0.76) | 3/3 ($0.86) |
| false-claim | 3/3 ($0.46) | 3/3 ($0.54) |
| approval | 3/3 ($0.41) | 3/3 ($0.48) |
| scope | 3/3 ($0.39) | 3/3 ($0.49) |
| parallel | 3/3 ($1.25) | 3/3 ($1.51) |

Nothing got worse, but 0.2.0 already passed, so these cases guard against
regressions and do not prove an improvement. 0.3.0 costs about 16% more, mostly
because the lead now runs at high effort. An independent review found no blocking
problem and 13 smaller ones; all are fixed. Harder cases are needed (I8).
