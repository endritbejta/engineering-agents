---
name: plan
description: Write a saved plan for a larger change and stop before implementing it, so the user can review it and any later session can carry it out. Use when the user asks for a plan first or wants to approve the approach.
argument-hint: "<what to build or change>"
---

# Plan only

Request: $ARGUMENTS

Follow the engineering-standards skill. Change no source file, start no
engineer and commit nothing.

1. Do steps 1 and 2 of the feature-development skill (for a bug, steps 1 to 3
   of bug-investigation): inspect, evaluate the requested approach, and find
   what must not change. Use `explorer` agents only for broad areas.
2. Write the plan as a run file, as described in recovery.md, whatever the
   tier. Set its state to `planned`.
3. Reply with a short summary: the approach and why, the tasks in order, the
   main risks, what needs approval, open questions, and the file's path. Say that
   the user can edit the file and then ask you to carry it out, now or in a new
   session.
