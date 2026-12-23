---
name: status
description: Report where saved plans and interrupted work stand, checked against the repository. Use when the user asks what is done, what is left or what was going on.
argument-hint: "[plan name, optional]"
---

# Status

Which plan (optional): $ARGUMENTS

Read-only: change no file, not even the run file.

1. Read the run files, `.engineering-team/*.md`. If there are none, say so,
   summarise recent work from `git status` and `git log`, and stop.
2. For each one that is not `done`, compare every finished task with the
   repository, as "Continuing a run" in recovery.md describes.
3. Report, unfinished runs first: the goal, tasks done and confirmed, tasks
   recorded as done but not confirmed, what is next, and anything that waits for
   the user. Mention finished runs in one line each.
