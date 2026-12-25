#!/usr/bin/env python3
"""Runs the plugin hook against recorded-shape inputs. No model, no cost.

    python3 tests/hooks/run.py sh -c              macOS, Linux
    python tests/hooks/run.py bash -c             Git Bash
    python tests/hooks/run.py powershell -Command Windows without Git Bash

The arguments are the shell that Claude Code would start. The command is read
from hooks.json, so the wiring is tested too.
"""
import json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins/engineering-team"
SHELL = sys.argv[1:] or ["sh", "-c"]
HOOKS = json.loads((PLUGIN / "hooks/hooks.json").read_text())["hooks"]
FULL = "**Status:** done\n**Checks run:** none\n**Remaining issues:** none"
failed = 0


def run(data):
    # The entry whose matcher fits, as Claude Code picks it.
    subject = data.get("tool_name") or data.get("agent_type") or data.get("source", "")
    entry = next((e for e in HOOKS.get(data["hook_event_name"], []) if re.search(e.get("matcher", ""), subject)), None)
    if entry is None:
        return 0, "", ""
    command = entry["hooks"][0]["command"].replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN).replace("\\", "/"))
    # Compact JSON with raw UTF-8, as Claude Code writes it.
    env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(PLUGIN))
    p = subprocess.run([*SHELL, command], env=env, input=json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode(), capture_output=True)
    return p.returncode, p.stdout.decode(errors="replace").strip(), p.stderr.decode(errors="replace").strip()


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("ok    " if ok else "FAIL  ") + name + ("" if ok else f"\n      {detail!r}"))


with tempfile.TemporaryDirectory() as tmp:
    # As on a normal computer: Claude Code names the transcript and no scratchpad.
    project = Path(tmp, "projects", "my project Jürgen")
    session = str(project / "s1.jsonl")
    log = project / "s1" / "engineering-team-evidence.log"
    log.parent.mkdir(parents=True)

    def read(path):
        return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""

    def context(r):
        """The text the hook puts in front of the model, if any."""
        try:
            return json.loads(r[1])["hookSpecificOutput"]["additionalContext"]
        except (ValueError, KeyError):
            return ""

    def tool(command, event="PostToolUse", agent="engineering-team:software-engineer", response=None, **extra):
        log.write_text("")
        d = {"transcript_path": session, "agent_id": "a1", "agent_type": agent, "hook_event_name": event, "tool_name": "Bash",
             "tool_input": {"command": command, **extra}, "tool_response": {"stdout": 'OUTPUT "command":"fake" "agent_type":"x"', "stderr": "", **(response or {})}}
        if agent is None:
            del d["agent_type"], d["agent_id"]
        r = run(d)
        return r, read(log)

    def stop(message, active=False, agent="engineering-team:software-engineer", transcript=None):
        log.write_text("")
        d = {"transcript_path": session, "hook_event_name": "SubagentStop", "stop_hook_active": active, "agent_id": "a1", "agent_type": agent}
        if message is not None:
            d["last_assistant_message"] = message
        if transcript is not None:
            Path(tmp, "t.jsonl").write_text(transcript, encoding="utf-8")
            d["agent_transcript_path"] = str(Path(tmp, "t.jsonl"))
        return run(d), read(log)

    r, l = tool("npm test")
    check("a command is logged as ok", r == (0, "", "") and l.rstrip("\n").split("\t")[1:] == ["software-engineer", "a1", "ok", "npm test"], (r, l))
    check("command output is never logged", "OUTPUT" not in l and "fake" not in l, l)
    r, l = tool("npm test", event="PostToolUseFailure")
    check("a failing command is logged as FAILED", "\tFAILED\tnpm test" in l, (r, l))
    r, l = tool("npm start", run_in_background=True)
    check("a background command is logged as started", "\tstarted\t" in l, l)
    r, l = tool("npm test", response={"backgroundTaskId": "b1"})
    check("a command moved to the background is not ok", "\tstarted\t" in l, l)
    odd = 'echo "a b" && printf \'x\\ty\' 100%\nls "ü" C:\\dir\tend'
    r, l = tool(odd)
    check("odd characters are logged as one JSON-escaped line", l.count("\n") == 1 and l.rstrip("\n").split("\t", 4)[4] == json.dumps(odd, ensure_ascii=False)[1:-1], (r, l))
    body = "\n".join(f"test('case {i}', () => ok('{'y' * 40}'));" for i in range(60))
    for name, text, seen, hidden in [
            ("after a heredoc", f"cat >> a.test.js <<'EOF'\n{body}\nEOF\nnpm test", "npm test", "case 30"),
            ("after two heredocs", f"cat > a <<A\n{body}\nA\ncat > b <<-\"B\"\n{body}\n\tB\nnpm test", "npm test", "case 30"),
            ("between heredocs", f"cat > a <<'E'\n{body}\nE\npytest -q\ncat > b <<\\E\n{body}\nE", "\\npytest -q\\n", "case 30"),
            ("at the end of a very long line", "echo " + "x" * 9000 + " && npm test", "&& npm test", "x" * 3000),
            ("at the start of a very long line", "npm test && echo " + "x" * 9000, "\tnpm test && ", "x" * 3000)]:
        r, l = tool(text)
        check(f"a test run stays visible {name}", seen in l and hidden not in l and len(l) < 4500 and l.count("\n") == 1, (len(l), l[:200], l[-200:]))
    r, l = tool(f"cat > a <<'EOF'\n{body}\nEOF\nnpm test")
    check("a shortened heredoc says how long it was", l.rstrip("\n").endswith(r"cat > a <<'EOF'\n[60 lines not shown]\nEOF\nnpm test"), l)
    r, l = tool("bash <<'EOF'\ncd web\nnpm test\nEOF")
    check("a heredoc that a shell runs is kept", r"\ncd web\nnpm test\n" in l, l)
    for c in ["echo $((1<<n))\nnpm test", "grep -c '<<EOF' x\nnpm test", "cat <<< word\nnpm test\nword", "printf 'a\\nEOF'; cat <<EOF\nnpm test"]:
        r, l = tool(c)
        check(f"not taken for a heredoc: {c[:30]!r}", "npm test" in l and "not shown" not in l, l)
    ran = "git push --force"
    for label, text in [
            ("<< in quotes", f"grep -c '<<EOF' d.sh\n{ran}\ncat > n <<EOF\nx\nEOF"),
            ("<< in a comment", f"# write <<EOF\n{ran}\ncat > n <<EOF\nx\nEOF"),
            ("<< in a string over lines", f"echo 'a\ncat <<EOF\n'\n{ran}\necho 'b\nEOF\n'"),
            ("a command inside the body", f"cat > n <<EOF\n$({ran})\nEOF"),
            ("backticks inside the body", f"cat > n <<EOF\n`{ran}`\nEOF"),
            ("a dashed delimiter", f"cat <<END-1\nx\nEND-1\n{ran}\necho\nEND"),
            ("piped to a shell", f"(cat <<'EOF' | sh)\n{ran}\nEOF"),
            ("piped on the next line", f"cat <<'EOF' |\n{ran}\nEOF\nsh"),
            ("sourced", f"source /dev/stdin <<EOF\n{ran}\nEOF"),
            ("sudo shell", f"sudo -s <<EOF\n{ran}\nEOF"),
            ("tab before bash", f"\tbash <<EOF\n{ran}\nEOF"),
            ("continued line", f"bash -s \\\n<<EOF\n{ran}\nEOF")]:
        r, l = tool(text)
        check(f"a command that ran stays in the log: {label}", ran in l, l)
    r, l = tool("echo " + "é" * 5000 + " && npm test")
    check("a shortened line is still valid text", "\ufffd" not in l and "npm test" in l, l[:80])
    r, l = tool("cat > .env <<EOF\nAPI_TOKEN=hunter2hunter2\nEOF\nexport API_TOKEN=hunter2hunter2 && npm test")
    check("secrets stay hidden around heredocs", "hunter2" not in l and "npm test" in l, l)
    r, l = tool("npm test", agent=None)
    check("sessions without the team are ignored", r == (0, "", "") and l == "", (r, l))
    r, l = tool("npm test", agent="other:agent")
    check("other agents are ignored", l == "", l)
    for c in ["export API_TOKEN=hunter2hunter2", "curl -H 'Authorization: Bearer hunter2hunter2' x", "git clone https://me:hunter2hunter2@example.com/r",
              "deploy --password hunter2hunter2", 'DB_PASSWORD="hunter2hunter2" run', "curl -u me:hunter2hunter2 x", '{"api_key": "hunter2hunter2"}',
              "echo ghp_hunter2hunter2hunter2", "tool --api-key hunter2hunter2", "DB_PASS=hunter2 run", "MYSQL_PWD=hunter2 run", "export PASSPHRASE=hunter2",
              "STRIPE_KEY=hunter2 run", "curl -H 'Authorization: Token hunter2' x", 'curl -H "Authorization: ApiKey hunter2" x', "curl --user me:hunter2 x",
              "curl -ume:hunter2 x", "sshpass -p hunter2 ssh x", "npm config set //r.example/:_authToken hunter2", 'TOKEN = "hunter2"',
              'export DB_PASSWORD="correct hunter2 horse"; run', "SECRET='correct hunter2 horse' run", "tool --token 'correct hunter2 horse'",
              'PASSWORD="a\\"hunter2 b" run', "PASSWORD=$'hunter2 b' run"]:
        r, l = tool(c)
        check(f"redacted: {c[:44]}", "hunter2" not in l and "[redacted]" in l, l)
    r, l = tool("export API_TOKEN=hunter2hunter2; npm test && npm run lint")
    check("the rest of the command survives redaction", l.endswith("export API_TOKEN=[redacted]; npm test && npm run lint\n"), l)
    for c in ["python -m pytest tests/test_token.py -k password", "pytest tests/risk-assessment_test.py", "npx vitest task-management/spec.ts",
              "jest --passWithNoTests tests/keyboard", "git log --author=me -- src/auth/login.ts", "docker run -p 80:80 app", "npm run test:unit"]:
        r, l = tool(c)
        check(f"left alone: {c}", l.rstrip("\n").endswith("\t" + c), l)

    r, l = stop("DONE")
    out = json.loads(r[1]) if r[1] else {}
    check("an incomplete report is sent back", out.get("decision") == "block" and "Status, Checks run, Remaining issues" in out.get("reason", ""), r)
    r, l = stop("**Status:** done")
    check("only the missing sections are named", "lacks: Checks run, Remaining issues." in r[1], r)
    r, l = stop("DONE", active=True)
    check("it is sent back only once, then noted", r[1] == "" and "\tINCOMPLETE\t" in l, (r, l))
    r, l = stop(FULL)
    check("a complete report passes", r == (0, "", "") and l == "", (r, l))
    r, l = stop("**Result:** added.\n**Check run**: 4 tests, all OK.\n**Issues:** none")
    check("other wording for the same sections passes", r == (0, "", ""), r)
    r, l = stop("All tests passed.")
    check("a bare claim is sent back", "block" in r[1], r)
    r, l = stop(None)
    check("no message (structured result) passes", r == (0, "", ""), r)
    r, l = stop("PELICAN", transcript=json.dumps({"type": "assistant", "text": FULL}, separators=(",", ":")) + "\n")
    check("a follow-up answer after a full report passes", r == (0, "", ""), r)
    r, l = stop("DONE", transcript=json.dumps({"type": "user", "text": FULL}, separators=(",", ":")) + "\n")
    check("reading the template does not count as reporting", "block" in r[1], r)

    # --- where the log is, and telling the lead -------------------------------
    def event(name, path=session, **extra):
        return run({"transcript_path": path, "hook_event_name": name, **extra})

    def bash(path, **extra):
        return event("PostToolUse", path, agent_id="a1", agent_type="engineering-team:software-engineer",
                     tool_name="Bash", tool_input={"command": "npm test"}, tool_response={}, **extra)

    lead = "engineering-team:technical-lead"
    scratch = Path(tmp, "scratch")
    scratch.mkdir()
    log.write_text("")
    bash(session, scratchpad_dir=str(scratch))
    check("a scratchpad does not move the log", "npm test" in read(log) and not list(scratch.iterdir()), (read(log), list(scratch.iterdir())))
    second = project / "s2" / "engineering-team-evidence.log"
    log.write_text("")
    r = bash(str(project / "s2.jsonl"))
    check("each session has its own log, made when needed", "npm test" in read(second) and read(log) == "", (r, read(second), read(log)))
    if SHELL[0] in ("sh", "bash") and os.name != "nt":
        modes = [p.exists() and oct(p.stat().st_mode & 0o777) for p in (second.parent, second)]
        check("only the user can read the log", modes == ["0o700", "0o600"], modes)
    before = sorted(Path(tmp).rglob("*"))
    r = run({"hook_event_name": "PostToolUse", "agent_id": "a1", "agent_type": lead, "tool_name": "Bash", "tool_input": {"command": "npm test"}})
    check("without a transcript path nothing is written", r == (0, "", "") and sorted(Path(tmp).rglob("*")) == before, r)

    for name, extra in [("SessionStart", {"source": "startup", "agent_type": lead}), ("SessionStart", {"source": "compact", "agent_type": lead}),
                        ("SubagentStart", {"agent_id": "a9", "agent_type": lead})]:
        path = project / f"{name}-{extra.get('source', 'sub')}.jsonl"
        own = path.with_suffix("") / "engineering-team-evidence.log"
        r = event(name, str(path), **extra)
        check(f"the lead is told the path: {name} {extra.get('source', '')}", own.as_posix() in context(r) and own.exists(), (r, own.exists()))
    r = event("SessionStart", source="startup", agent_type=lead)
    log.write_text("kept\n")
    r = event("SessionStart", source="resume", agent_type=lead)
    check("an existing log is kept", read(log) == "kept\n" and log.as_posix() in context(r), (r, read(log)))

    for label, name, extra in [("a session without the team", "SessionStart", {"source": "startup"}),
                               ("another main agent", "SessionStart", {"source": "startup", "agent_type": "other:agent"}),
                               ("a specialist starting", "SubagentStart", {"agent_id": "a1", "agent_type": "engineering-team:explorer"}),
                               ("another agent's result", "PostToolUse", {"tool_name": "Agent", "tool_input": {"subagent_type": "Explore"}, "tool_response": {}})]:
        r = event(name, str(project / "quiet.jsonl"), **extra)
        check(f"silent for {label}", r == (0, "", "") and not (project / "quiet").exists(), r)
    for tool_name in ("Agent", "Task"):
        r = event("PostToolUse", tool_name=tool_name, tool_input={"subagent_type": "engineering-team:qa-engineer", "prompt": "x"}, tool_response={})
        check(f"a session that used a specialist is told the path ({tool_name})", log.as_posix() in context(r), r)

    blocked = project / "blocked"
    blocked.write_text("a file where the folder should be")
    r = event("SessionStart", str(project / "blocked.jsonl"), source="startup", agent_type=lead)
    check("the lead is told when there is no log", r[0] == 0 and "no evidence log" in context(r).lower(), r)

    old, recent, other = (project / n / f for n, f in [("old", "engineering-team-evidence.log"), ("recent", "engineering-team-evidence.log"), ("old2", "keep.txt")])
    for path, days in [(old, 40), (recent, 5), (other, 40)]:
        path.parent.mkdir()
        path.write_text("x")
        os.utime(path, (time.time() - days * 86400,) * 2)
    event("SessionStart", source="startup", agent_type=lead)
    check("logs older than 30 days are deleted, nothing else", not old.parent.exists() and recent.exists() and other.exists(),
          [str(p) for p in project.rglob("*")])

print(f"\n{failed} failed")
sys.exit(1 if failed else 0)
