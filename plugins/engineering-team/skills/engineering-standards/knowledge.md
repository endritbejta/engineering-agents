# Project knowledge

What the team should remember about a project lives in that project's own,
reviewed files: its decision records and its instruction files. **Instruction
files** are `CLAUDE.md`, `CLAUDE.local.md`, `.claude/rules/` and any file they
import, such as `AGENTS.md`. The user owns all of them.

## What belongs in CLAUDE.md

Only what someone working there needs again and cannot quickly see in the code:
the stack in a line, commands, conventions that no tool enforces, and known
issues or traps. Keep it under about 40 lines. No tour of files or folders, no
restating the code, no general advice.

## Commands

List a command only after running it from the repository root, typed exactly as
listed: not through a loop, a variable or a variation, so the call shows what
ran. Read what it runs first. Do not run a command that deploys, publishes,
pushes, migrates or deletes data, needs secrets or a service you do not have,
or installs tools outside the repository. Nor one that can rewrite existing
files (formatters, `--fix`, snapshot updates, installs that change a lockfile):
it could destroy uncommitted work, so use its check-only form. Run a server or
watcher only with a time limit, and stop what you started. A command you did not
run, or that failed, is left out or marked `(not verified: <reason>)`.

## Changing these files

Before writing to an instruction file, show the exact text (a new
file) or diff (an existing one), ask, and end your turn. Asking for a `CLAUDE.md`,
or for it to be updated, is not yet approval of its text; only an entry the user
worded themselves can be written directly. Improve an existing file with the
smallest diff and keep every other line word for word.

## After Medium and Large work

Before reporting:

1. Read the instruction files, including those in `.claude/` and in folders you
   changed, and the decision records that cover the area.
2. Check each entry the change could touch, including known issues and limits it
   may have removed, not only the lines about what you edited.
3. In the report, quote each entry that is now wrong and give its replacement or
   say to remove it. Propose an addition only if the next task would go wrong
   without it. Records for this task's own decisions are written as usual;
   propose one for an older significant decision that has none. Do not rewrite
   an accepted record; supersede it.

If nothing needs to change, say nothing about it.
