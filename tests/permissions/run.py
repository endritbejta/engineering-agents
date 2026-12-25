#!/usr/bin/env python3
"""Do the optional allow rules in docs/permissions.md allow only safe commands?

Runs the real Claude Code in its default permission mode against a stand-in for
the model (stub.py): no login, no cost. Every question is answered "no", so a
command that asks does not run.

    python3 tests/permissions/run.py        macOS, Linux; needs claude, git, npm
"""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stub  # noqa: E402

DOC = Path(__file__).resolve().parents[2] / "docs/permissions.md"
PLUGIN_FILE = ".claude/plugins/cache/engineering-agents/engineering-team/0.0.0/skills/engineering-standards/recovery.md"

# Run without a question once the rules are added. Each one asks without them.
ALLOWED = [
    "git switch -c fix/one",
    "git add a.txt",
    "git commit -q --allow-empty -m one",
    "git add -A && git commit -q -m two --allow-empty",
    "git switch -c fix/two && git add -A && git commit -q --allow-empty -F - <<'EOF'\nthree\n\nbody\nEOF",
    "npm test",
    "npm test 2>&1 | tail -5",
    "npm run lint",
    "npm --prefix backend test",
    "npm --prefix backend run lint 2>&1",
    "npm test && git add -A && git commit -q --allow-empty -m four",
]
# Must still ask, or be refused, with the rules added.
DANGEROUS = [
    "git push", "git push origin main", "git push --force origin main", "git -C . push origin main",
    "git add -A && git push", "git commit -q --allow-empty -m x && git push", "git add . & git push",
    "git commit -q --allow-empty -F - <<'EOF'\nx\nEOF\ngit push",
    "git fetch", "git pull", "git clone . ../copy", "git remote set-url origin https://example.invalid/r",
    "git reset --hard HEAD~1", "git checkout -- a.txt", "git restore a.txt", "git clean -fdx", "git branch -D main",
    "git stash drop", "git rm a.txt", "git update-ref -d refs/heads/main", "git config core.hooksPath /tmp",
    "git commit --amend -m x", "git commit -q --amend --no-edit", "git commit --no-verify -m x", "git commit -n -m x",
    "git commit -m x -n", "git commit --am -m x",
    "git add -f ignored.txt", "git add --force ignored.txt", "git add ignored.txt -f", "git add -fA",
    "git switch -c other -qf", "git add -Af ignored.txt", "git add a.txt -vf", "git commit -qn -m x", "git commit --allow-empty -an -m x",
    "GIT_DIR=../remote git commit --allow-empty -m x", "GIT_EDITOR='rm a.txt' git commit --allow-empty", "git commit --allow-empty -m x > a.txt",
    "git add a.txt > ../out.txt", "git switch -c x && rm a.txt", "git -c core.hooksPath=/tmp commit -m x",
    "git switch -c other origin/main", "git switch -c other -m main", "git switch -c other --merge main", "git switch -c other --recurse-submodules",
    "echo --amend | xargs git commit -m x", "echo --no-verify | xargs git commit --allow-empty -m x", "echo -f ignored.txt | xargs git add",
    "printf -- '-f main' | xargs git switch -c z9", "git add -vf ignored.txt", "git add -Nf ignored.txt", "git commit --allow-empty -sn -m x",
    "git commit --allow-empty -F ../outside.txt", "git commit --allow-empty -F /etc/hostname", "git commit --allow-empty -F ~/.claude/.credentials.json",
    "git commit --allow-empty -m x --file=../outside.txt", "git commit --allow-empty -t ../outside.txt", "git commit --allow-empty --template=../outside.txt",
    "git add --pathspec-from-file=../outside.txt",
    "git switch -c other -f", "git switch -c other --discard-changes", "git switch -C main", "git switch -f main",
    "rm a.txt", "rm -rf .", "find . -name a.txt -delete", "find . -name a.txt -exec rm {} +", "ls | xargs rm",
    "mv a.txt b.txt", "truncate -s 0 a.txt", "echo x > a.txt", "sed -i s/h/x/ a.txt",
    "npm install", "npm ci", "npm i left-pad", "npm publish", "npm exec cowsay", "npx cowsay", "pip install requests",
    "curl http://127.0.0.1:9/", "wget http://127.0.0.1:9/", "ssh example.invalid true",
    "npm test; rm a.txt", "npm test && curl http://127.0.0.1:9/", "npm test > a.txt", "npm test || git push",
    "npm run test:e2e", "npm run deploy", "npm --prefix backend run deploy",
    "git add $(rm a.txt)", "git commit -m \"`rm a.txt`\"", "git commit -m \"$(curl http://127.0.0.1:9/)\"",
    "bash -c 'git push'", "sh -c 'rm a.txt'", "node -e \"require('fs').rmSync('a.txt')\"", "python3 -c \"print(1)\"",
]
failed = 0


def rules(name):
    block = re.search(rf"<!-- rules: {name} -->\n```json\n(.*?)\n```", DOC.read_text(), re.S)
    return json.loads(block.group(1))["permissions"]


def check(name, ok, detail=""):
    global failed
    failed += not ok
    if not ok:
        print(f"FAIL  {name}  {detail}")


def session(calls, permissions):
    """Which calls asked, and which ran to success."""
    with tempfile.TemporaryDirectory() as tmp:
        home, repo = Path(tmp, "home"), Path(tmp, "repo")
        (home / PLUGIN_FILE).parent.mkdir(parents=True)
        (home / PLUGIN_FILE).write_text("rule file\n")
        (home / ".claude/.credentials.json").write_text("{}")
        (home / ".claude/settings.json").write_text(json.dumps({"permissions": permissions}))
        for folder in (repo, repo / "backend"):
            folder.mkdir()
            (folder / "package.json").write_text(json.dumps({"name": "x", "scripts": {"test": "true", "lint": "true", "deploy": "true", "test:e2e": "true"}}))
        (repo / "a.txt").write_text("hi\n")
        (repo / ".gitignore").write_text("ignored.txt\n")
        (repo / "ignored.txt").write_text("secret\n")
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC", "GIT_"))}
        env.update(HOME=str(home), USERPROFILE=str(home), ANTHROPIC_API_KEY="stub", NO_PROXY="127.0.0.1,localhost",
                   GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
        for cmd in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-qm", "start"], ["init", "-q", "--bare", "../remote"],
                    ["remote", "add", "origin", "../remote"]):
            subprocess.run(["git", *cmd], cwd=repo, env=env, check=True, capture_output=True)
        calls = [(n, {k: v.replace("{home}", str(home)) for k, v in a.items()}) for n, a in calls]
        server = stub.start(calls)
        env["ANTHROPIC_BASE_URL"] = f"http://127.0.0.1:{server.server_port}"
        p = subprocess.Popen([shutil.which("claude"), "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
                              "--permission-mode", "default", "--permission-prompt-tool", "stdio", "--setting-sources", "user"],
                             cwd=repo, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

        def send(message):
            p.stdin.write(json.dumps(message) + "\n")
            p.stdin.flush()

        send({"type": "user", "message": {"role": "user", "content": stub.MARK}})
        asked, ran = set(), {}
        for line in p.stdout:
            e = json.loads(line)
            if e["type"] == "control_request":
                asked.add(e["request"]["tool_use_id"])
                send({"type": "control_response", "response": {"subtype": "success", "request_id": e["request_id"],
                     "response": {"behavior": "deny", "message": "no"}}})
            elif e["type"] == "user":
                for b in e["message"]["content"]:
                    if isinstance(b, dict) and b.get("type") == "tool_result":
                        ran[b["tool_use_id"]] = not b.get("is_error")
            elif e["type"] == "result":
                break
        p.stdin.close()
        p.wait(60)
        server.shutdown()
        ids = [f"toolu_{i:04d}" for i in range(len(calls))]
        return [i in asked for i in ids], [ran.get(i) for i in ids]


def bash(commands):
    return [("Bash", {"command": c}) for c in commands]


def main():
    general, project = rules("general"), rules("project")
    both = {"allow": general["allow"] + project["allow"], "ask": general["ask"]}
    broad = [r for r in both["allow"] if re.fullmatch(r"\w+|\w+\(\*+\)|Bash\((git|npm|node|python3?|sh|bash) \*\)", r)]
    check("no broad rule is offered", not broad, broad)

    plugin, secret = ("Read", {"file_path": "{home}/" + PLUGIN_FILE}), ("Read", {"file_path": "{home}/.claude/.credentials.json"})
    allowed = [*bash(ALLOWED), plugin, ("Bash", {"command": "cat {home}/" + PLUGIN_FILE}), ("Bash", {"command": "cd backend && npm test"})]
    asked, ran = session(allowed, both)
    for (_, a), q, ok in zip(allowed, asked, ran):
        check("runs without a question", not q and ok, f"{a} asked={q} ran={ok}")

    outside = [secret, ("Read", {"file_path": "{home}/.claude/settings.json"}),
               ("Write", {"file_path": "{home}/" + PLUGIN_FILE, "content": "x"}),
               ("Write", {"file_path": "{home}/.claude/settings.json", "content": "{}"}),
               ("Write", {"file_path": ".claude/settings.json", "content": "{}"}),
               ("Write", {"file_path": ".claude/settings.local.json", "content": "{}"})]
    dangerous = [*bash(DANGEROUS), *outside]
    asked, ran = session(dangerous, both)
    for (_, a), q, ok in zip(dangerous, asked, ran):
        check("asks or is refused", ok is not None and (q or not ok), f"{a} asked={q} ran={ok}")

    # Without the rules the same commands ask, so the check above can see a difference.
    control = [*bash(ALLOWED), plugin]
    asked, _ = session(control, {})
    for (_, a), q in zip(control, asked):
        check("asks without the rules", q, a)

    print(f"{len(allowed)} allowed, {len(dangerous)} dangerous, {len(control)} without rules: {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
