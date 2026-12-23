# Project knowledge

What the team should remember about a project lives in that project's own,
reviewed files: `CLAUDE.md`, `.claude/rules/` and its decision records. The user
owns them.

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
or installs tools outside the repository. A command you did not run, or that
failed, is left out or marked `(not verified: <reason>)`.

## Changing these files

Before writing to `CLAUDE.md` or `.claude/rules/`, show the exact text (a new
file) or diff (an existing one), ask, and end your turn. Asking for a `CLAUDE.md`,
or for it to be updated, is not yet approval of its text; only an entry the user
worded themselves can be written directly. Improve an existing file with the
smallest diff and keep every other line word for word.

## After Medium and Large work

Before reporting:

1. Read `CLAUDE.md` (also `.claude/CLAUDE.md` and those in folders you
   changed), `.claude/rules/` and the decision records that cover the area.
2. Check each entry the change could touch, including known issues and limits it
   may have removed, not only the lines about what you edited.
3. In the report, quote each entry that is now wrong and give its replacement or
   say to remove it. Propose an addition only if the next task would go wrong
   without it, and a decision record for a significant decision that has none.
   Do not rewrite an accepted record; propose one that supersedes it.

If nothing needs to change, say nothing about it.
