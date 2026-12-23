#!/usr/bin/env python3
"""Runs the plugin hook against recorded-shape inputs. No model, no cost.

    python3 tests/hooks/run.py sh -c              macOS, Linux
    python tests/hooks/run.py bash -c             Git Bash
    python tests/hooks/run.py powershell -Command Windows without Git Bash

The arguments are the shell that Claude Code would start. The command is read
from hooks.json, so the wiring is tested too.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins/engineering-team"
SHELL = sys.argv[1:] or ["sh", "-c"]
HOOKS = json.loads((PLUGIN / "hooks/hooks.json").read_text())["hooks"]
FULL = "**Status:** done\n**Checks run:** none\n**Remaining issues:** none"
failed = 0


def run(data):
    command = HOOKS[data["hook_event_name"]][0]["hooks"][0]["command"].replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN).replace("\\", "/"))
    # Compact JSON with raw UTF-8, as Claude Code writes it.
    env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(PLUGIN))
    p = subprocess.run([*SHELL, command], env=env, input=json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode(), capture_output=True)
    return p.returncode, p.stdout.decode(errors="replace").strip(), p.stderr.decode(errors="replace").strip()


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("ok    " if ok else "FAIL  ") + name + ("" if ok else f"\n      {detail!r}"))


with tempfile.TemporaryDirectory() as tmp:
    log = Path(tmp, "engineering-team-evidence.log")

    def tool(command, event="PostToolUse", agent="engineering-team:software-engineer", response=None, **extra):
        log.write_text("")
        d = {"scratchpad_dir": tmp, "agent_id": "a1", "agent_type": agent, "hook_event_name": event, "tool_name": "Bash",
             "tool_input": {"command": command, **extra}, "tool_response": {"stdout": 'OUTPUT "command":"fake" "agent_type":"x"', "stderr": "", **(response or {})}}
        if agent is None:
            del d["agent_type"], d["agent_id"]
        r = run(d)
        return r, log.read_text(encoding="utf-8")

    def stop(message, active=False, agent="engineering-team:software-engineer", transcript=None):
        log.write_text("")
        d = {"scratchpad_dir": tmp, "hook_event_name": "SubagentStop", "stop_hook_active": active, "agent_id": "a1", "agent_type": agent}
        if message is not None:
            d["last_assistant_message"] = message
        if transcript is not None:
            Path(tmp, "t.jsonl").write_text(transcript, encoding="utf-8")
            d["agent_transcript_path"] = str(Path(tmp, "t.jsonl"))
        return run(d), log.read_text(encoding="utf-8")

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
    r, l = tool("echo " + "x" * 700 + "; npm test")
    check("a cut command is marked", l.rstrip().endswith("...[cut]"), l[-40:])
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

print(f"\n{failed} failed")
sys.exit(1 if failed else 0)
