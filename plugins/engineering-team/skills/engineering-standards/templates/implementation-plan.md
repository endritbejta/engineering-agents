# Run: <title>

**State:** planned | in progress | waiting for the user | done
**Branch:** <branch> · **Started from:** <commit>

## Goal
What the change achieves and for whom, in two or three sentences.

## Acceptance criteria
- [ ] Observable, testable outcome
- [ ] ...

## Context found
Relevant architecture, conventions, existing code to reuse, constraints.
Cite files as `path:line`.

## Approach
The chosen approach and why. Alternatives considered and why they were rejected.

## Tasks
| # | Task | Owner (agent) | Files it owns | Depends on | State | Evidence |
|---|---|---|---|---|---|---|
| 1 | ... | ... | ... | - | open | - |

States: open, started, done, failed. Tasks that run in parallel must not own the
same files.

## Risks and regressions
What could break, who else depends on the changed code, and how each risk is mitigated.

## Verification
The exact checks that will prove the acceptance criteria: tests to add or run,
commands, manual steps.

## Needs approval
Any action from the approval list in the standards ("Autonomy and approvals"), or "None".

## Log
One line for each failure, change of plan or decision, with the reason.
