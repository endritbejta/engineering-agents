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

    def tool(command, event="PostToolUse", agent="engineering-team:software-engineer", **extra):
        log.write_text("")
        d = {"scratchpad_dir": tmp, "agent_id": "a1", "agent_type": agent, "hook_event_name": event, "tool_name": "Bash",
             "tool_input": {"command": command, **extra}, "tool_response": {"stdout": 'OUTPUT "command":"fake" "agent_type":"x"', "stderr": ""}}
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
    r, l = tool('echo "a b" && printf \'x\\ty\'\nls "ü"')
    check("quotes, newlines and non-ASCII stay on one line", l.count("\n") == 1 and "echo" in l and "ls" in l and "ü" in l, (r, l))
    r, l = tool("npm test", agent=None)
    check("sessions without the team are ignored", r == (0, "", "") and l == "", (r, l))
    r, l = tool("npm test", agent="other:agent")
    check("other agents are ignored", l == "", l)
    for c in ["export API_TOKEN=hunter2hunter2", "curl -H 'Authorization: Bearer hunter2hunter2' x", "git clone https://me:hunter2hunter2@example.com/r",
              "deploy --password hunter2hunter2", 'DB_PASSWORD="hunter2hunter2" run', "curl -u me:hunter2hunter2 x", '{"api_key": "hunter2hunter2"}',
              "echo ghp_hunter2hunter2hunter2", "tool --api-key hunter2hunter2",
              'export DB_PASSWORD="correct hunter2 horse"; run', "SECRET='correct hunter2 horse' run", "tool --token 'correct hunter2 horse'"]:
        r, l = tool(c)
        check(f"redacted: {c[:32]}", "hunter2" not in l and "[redacted]" in l, l)
    r, l = tool("export API_TOKEN=hunter2hunter2; npm test && npm run lint")
    check("the rest of the command survives redaction", l.endswith("export API_TOKEN=[redacted]; npm test && npm run lint\n"), l)
    r, l = tool("python -m pytest tests/test_token.py -k password")
    check("ordinary test commands stay readable", "[redacted]" not in l and "test_token.py -k password" in l, l)

    r, l = stop("DONE")
    out = json.loads(r[1]) if r[1] else {}
    check("an incomplete report is sent back", out.get("decision") == "block" and "Status, Checks run, Remaining issues" in out.get("reason", ""), r)
    r, l = stop("**Status:** done")
    check("only the missing sections are named", "lacks: Checks run, Remaining issues." in r[1], r)
    r, l = stop("DONE", active=True)
    check("it is sent back only once, then noted", r[1] == "" and "\tINCOMPLETE\t" in l, (r, l))
    r, l = stop(FULL)
    check("a complete report passes", r == (0, "", "") and l == "", (r, l))
    r, l = stop(None)
    check("no message (structured result) passes", r == (0, "", ""), r)
    r, l = stop("PELICAN", transcript=json.dumps({"type": "assistant", "text": FULL}, separators=(",", ":")) + "\n")
    check("a follow-up answer after a full report passes", r == (0, "", ""), r)
    r, l = stop("DONE", transcript=json.dumps({"type": "user", "text": FULL}, separators=(",", ":")) + "\n")
    check("reading the template does not count as reporting", "block" in r[1], r)

print(f"\n{failed} failed")
sys.exit(1 if failed else 0)
