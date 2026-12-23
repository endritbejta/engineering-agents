# Recovery: saved plans, failures and checkpoints

For the Technical Lead. Trivial and Small work needs none of this.

## Run files

Large work is tracked in a run file, so that another session can continue it.
Write one for Medium work only if it is likely to be interrupted.

- **Where:** `.engineering-team/<date>-<short-name>.md` in the repository root.
  Create `.engineering-team/.gitignore` containing `*` first, so git ignores the
  folder. Never put secrets in it.
- **What:** the implementation-plan template.
- **When to update:** when a task starts, finishes or fails, when the plan
  changes, and before you wait for the user. Mark a task `done` only after you
  have validated it, with the evidence: a commit, or the check and its result.
- **At the end:** set the state to `done`. Leave the file for the user.

## Continuing a run

When the user asks to continue, or a run file is `in progress` for the work they
ask about:

1. Read the run file. If several are unfinished and it is unclear which is
   meant, ask.
2. Check it against the repository before trusting it: is each finished task's
   code there, on this branch, and does its check still pass? Do not redo what is
   confirmed. Set anything unconfirmed back to `open` and tell the user.
3. Check whether the files or the requirements changed since. If so, adjust the
   plan first.
4. Continue with the tasks whose dependencies are done. Agents from an earlier
   session are gone, so brief new ones.

## When a task fails

First find out why: a gap in the brief, a problem in the environment, or a task
that is harder than expected. Then take the first step that fits, and move down
one step each time it fails again:

1. **Same agent, new information.** Use SendMessage with the exact failure and
   what to do differently. It keeps its context, model and effort. Once per task.
2. **Stronger new agent.** Raise effort first, then the model. A new agent knows
   nothing, so brief it with what was tried, why it failed (with the output), and
   whether to build on the edits already in the files.
3. **New plan.** The approach or the split is wrong. Change it, record why in the
   run file, and continue.
4. **Stop and ask.** Report what was tried, the evidence, and the options with your
   recommendation.

Never send the same brief twice. Go straight to step 4 when requirements
contradict each other, when only an action that needs approval would help, or
when the check itself seems wrong. Never weaken a check, special-case it or
hide a failure to get a green result.

When a requirement changes, stop the agents it affects, update the plan, and
keep the finished work that is still valid.

## Checkpoints

Use the `engineering-team:checkpoint` skill to save the working files:

- before a step that is hard to undo by hand (moving or rewriting many files,
  running a code generator, a second attempt over a failed one);
- whenever the user has uncommitted work that the step could touch.

`/rewind` does not restore files that agents or shell commands changed. Going
back to a checkpoint discards work, so it needs the user's approval.

## Scope check

Before starting engineers, note the starting point: a checkpoint id, or the
commit if nothing is uncommitted. When they finish, list what changed outside the
files their briefs gave them:

`checkpoint.sh changed <id or commit> <owned path> <owned path> ...`

For an engineer in a worktree, run it inside that worktree with the base
commit. Every line it prints is an edit nobody was asked to make. Look at each
one and have it undone, or accept it on purpose. Either way, name it in the
report.
