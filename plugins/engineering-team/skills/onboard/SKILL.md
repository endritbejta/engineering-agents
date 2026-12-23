---
name: onboard
description: Propose a short CLAUDE.md for this repository (stack, commands, conventions, known issues), or a small update to the existing one, with every command tried and nothing written until the user approves. Use whenever asked to create, set up, initialize, check or update CLAUDE.md, or to onboard the team to a project.
argument-hint: "[what to pay attention to, optional]"
---

# Onboard a project

Focus (optional): $ARGUMENTS

Follow the engineering-standards skill; its knowledge.md says what belongs in
`CLAUDE.md`, which commands may run and how the file is changed. Write nothing
and commit nothing before the user says yes.

1. Read the existing instruction files (knowledge.md), the README, manifests, CI configuration, build files and scripts, and enough code to see
   the conventions.
2. Run each command you intend to list: setup, build, test, lint and run, as far
   as they exist. Run `git status` before and after, and say if a command changed
   a file.
3. Show the proposal:
   - **No file yet:** the whole text in one `markdown` block, with `## Commands`
     (one per line: ``- `command` - what it does``), `## Conventions` and
     `## Known issues`. Leave out empty sections.
   - **A file exists:** check its commands and claims against the repository,
     then show a `diff` block that changes only what is wrong or missing, with
     the reason for each change. Change the file that holds the entry, which may
   be an imported one. Keep its layout. If nothing is wrong, say so.
4. Say which commands you ran and their results, ask the user to approve, and
   end your turn.
5. After a yes, write exactly what you showed and change nothing else.
