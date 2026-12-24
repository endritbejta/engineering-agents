# ADR-0009: Fewer permission questions without the plugin granting any

- Status: accepted
- Date: 2026-12-24
- Deciders: technical lead, under the roadmap's 0.6.0 scope

## Context
In the default permission mode, one small fix with an engineer and a reviewer
needed 24 "Allow" clicks on a real project. Each file the team opens outside the
project, each edit and each command that runs or changes something can ask. A
plugin cannot grant itself permissions, and an agent that could would not be
safe to install.

## Decision
1. **Remove causes inside the plugin.** Rule files that ordinary work needs are
   skills, which load without a question. The standards tell agents to edit with
   Edit and Write, join checks into one command, and avoid `git -C`, loops,
   `$(...)` and inline scripts.
2. **Offer rules, never install them.** `docs/permissions.md` holds two small
   sets the user copies: general ones (read this plugin's files, `git add`,
   `git commit`, `git switch -c`, with `ask` rules for the risky spellings) and
   the project's own test commands. No installer option writes them.
3. **Test the rules against the real CLI.** `tests/permissions` reads them from
   the document, so the two cannot drift.
4. **Name auto mode** as the simplest alternative, with its limits.

## Options considered
1. **`allowed-tools` in skill frontmatter, or a hook that answers "allow"** -
   no clicks, but the plugin would be granting itself permissions. Rejected.
2. **An installer option that merges the rules** - easier to add, but it edits a
   file that holds the user's other settings, in two shells. Copying a few lines
   is explicit and reversible by itself. Not built.
3. **An `Edit` rule in the set** - removes the last two or three questions.
   With a test rule, the team could then write code and run it with no question
   in between. Left to the user's own choice in the session.
4. **Recommend "accept edits"** - it also allows `rm`, `mv` and `sed` in the
   project. Described, not recommended.

## Consequences
Without the rules the reduction is small and varies, because edits, checks and
the commit still ask. With them, mostly edits ask. The rules match text, not
behaviour: a test command runs whatever the project's scripts contain, and an
unusual spelling can slip past an `ask` rule. The agents' habits are
instructions, so a model can ignore them; `evals/permissions.py` measures it.
Revisit if Claude Code lets a plugin's own files be read without a question, or
if users want the installer to add the rules.
