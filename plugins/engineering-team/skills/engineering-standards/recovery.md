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

When the user asks to continue, or an unfinished run file (any state but `done`)
covers the work they ask about:

1. Read the run file. If several are unfinished and it is unclear which is
   meant, ask.
2. Check it against the repository before trusting it: is each finished task's
   code there, on this branch, and does its check still pass? Do not redo what is
   confirmed. Set anything unconfirmed back to `open` and tell the user.
   A task that is `started` was cut off: its half-made edits may be in the files.
   Read that diff first, then finish it, or have it redone from a clean start.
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
back to a checkpoint discards work, so it needs the user's approval, and every
engineer in this folder has to stop first.

## Scope check

Before starting engineers, note the starting point: a checkpoint id, or the
commit if nothing is uncommitted. When they finish, use the checkpoint skill with
`changed <id or commit>` followed by every path that any of the engineers owned.
For an engineer in a worktree, run it inside that worktree with the base commit.
For committed work, `git diff --stat <base> <commit>` shows the same.

Look at each file it lists and find out whose change it is:

- An engineer's edit outside its brief: accept it on purpose, or have that
  engineer undo it. Name it in the report either way.
- The user's or your own edit: leave it alone.

Never undo an edit with `git checkout` or `git restore`: that also discards what
the user had not committed. The check does not see ignored files or submodules.
