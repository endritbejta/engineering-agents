# Fewer permission questions

In the default ("ask first") mode, Claude Code asks before every edit and before
every command that changes or runs something. The team asks more than you do
alone, because three agents work and each one is checked. You have three choices.

| Choice | What still asks | Risk you accept |
|---|---|---|
| Keep the default | Edits and commands | None added |
| Add the rules below | Edits, and anything not listed | Listed commands run without asking |
| Use auto mode | What its safety check blocks | A model, not you, decides what is safe |

In a test of one small fix with an engineer and a reviewer, one "Allow" per
question: 10 and 15 questions with 0.5.1, 7 with 0.6.0, and 2 to 3 with the rules
below. Your project will differ.

## Optional allow rules

A plugin cannot grant itself permissions, and this one does not try. Nothing
changes unless you copy these yourself. To undo, delete the lines.

### 1. For every project

Add to `~/.claude/settings.json`. If the file already has a `permissions` entry,
add the lines to its `allow` and `ask` lists and keep what is there.

<!-- rules: general -->
```json
{
  "permissions": {
    "allow": [
      "Read(~/.claude/plugins/cache/engineering-agents/**)",
      "Bash(git add *)",
      "Bash(git commit *)",
      "Bash(git switch -c *)"
    ],
    "ask": [
      "Bash(git add -*f*)",
      "Bash(git add * -*f*)",
      "Bash(git add --f*)",
      "Bash(git add * --f*)",
      "Bash(git add *--pathspec-from*)",
      "Bash(git commit *--am*)",
      "Bash(git commit *--no-v*)",
      "Bash(git commit -n*)",
      "Bash(git commit * -n*)",
      "Bash(git commit -qn*)",
      "Bash(git commit -an*)",
      "Bash(git commit -sn*)",
      "Bash(git commit -vn*)",
      "Bash(git commit * -qn*)",
      "Bash(git commit * -an*)",
      "Bash(git commit * -sn*)",
      "Bash(git commit * -vn*)",
      "Bash(git commit *--fil*)",
      "Bash(git commit *--templ*)",
      "Bash(git commit *--pathspec-from*)",
      "Bash(git commit -t*)",
      "Bash(git commit * -t *)",
      "Bash(git commit *-F /*)",
      "Bash(git commit *-F ~*)",
      "Bash(git commit *-F ..*)",
      "Bash(git commit *-F/*)",
      "Bash(git switch -c * *)",
      "Bash(git switch * -*f*)",
      "Bash(git switch * --f*)",
      "Bash(git switch * --d*)",
      "Bash(xargs *)"
    ]
  }
}
```

| Rule | Lets the team |
|---|---|
| `Read(...engineering-agents/**)` | Read this plugin's own rule files, and nothing else outside your project |
| `git add`, `git commit` | Commit on your machine. Nothing is sent anywhere |
| `git switch -c` | Create a working branch from where you are |

The `ask` lines keep a question for: forcing ignored files in, rewriting a
commit, skipping commit hooks, taking a commit message from a file elsewhere,
switching to another branch's files or dropping changes, and any `xargs`, which
would hide arguments from the other lines.

If you set `CLAUDE_CONFIG_DIR`, use that folder instead of `~/.claude`.

### 2. For one project: its own checks

The test and lint commands differ per project, so write your own, exactly as your
`CLAUDE.md` lists them, in `.claude/settings.local.json` in that project. Example:

<!-- rules: project -->
```json
{
  "permissions": {
    "allow": [
      "Bash(npm test)",
      "Bash(npm run lint)",
      "Bash(npm --prefix backend test)",
      "Bash(npm --prefix backend run lint)"
    ]
  }
}
```

**Read this before you add them.** A test command runs your project's code, and
that code can do anything you can: delete, send or install. These rules trust the
project. You still see each edit the team makes before it can run, unless you
also allow edits.

### What the rules do not do

- They match the text of a command, not what it does. Git hooks and test scripts
  run whatever they contain.
- The `ask` lines catch the usual spellings. An unusual one can slip past, such
  as short commit flags bundled in another order (`-qsn`) or a path to a file
  outside the project written another way. A commit can then hold such a file;
  it stays on your machine until a push, which asks.
- They do not cover edits. In a session, the first edit question offers "allow
  all edits during this session". Choosing it, or pressing Shift+Tab for "accept
  edits", also lets `rm`, `mv` and `sed` run inside the project without asking.
  Together with a test rule, the team can then run code it wrote with no question
  in between.
- Never add `Bash(*)`, `Bash(git *)`, `Bash(npm *)` or `Bash(node *)`.

To keep a question for dangerous commands in every mode, also add the `ask` and
`deny` rules in the [README](../README.md#block-what-must-never-happen).

## Auto mode: the simplest alternative

```bash
claude --agent engineering-team:technical-lead --effort high --permission-mode auto
```

Or press Shift+Tab until it shows. Claude Code then has a second model check each
action instead of asking you, and your `ask` and `deny` rules still apply.

Limits, from the Claude Code documentation:

- It reduces questions and does not guarantee safety. It can allow something you
  would not have, and block something you wanted. After repeated blocks it goes
  back to asking.
- It installs dependencies listed in your manifests, and edits and deletes
  files the session created, without asking.
- The checks use tokens, and add a short wait.
- It needs a recent model, and an administrator can turn it off.
- It drops broad allow rules, including package-manager run commands.

Details: [permission modes](https://code.claude.com/docs/en/permission-modes).
