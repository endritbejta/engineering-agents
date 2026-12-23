#!/usr/bin/env python3
"""Checks that the real Claude Code starts our kind of hook command here.

Loads a throwaway plugin whose SessionStart hook uses the same command line as
hooks/hooks.json, then runs a local command. No login, no model call, no cost.
Usage: wiring.py [sh|powershell]   the script variant expected to run
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins/engineering-team"
command = json.loads((PLUGIN / "hooks/hooks.json").read_text())["hooks"]["SubagentStop"][0]["hooks"][0]["command"]
with tempfile.TemporaryDirectory() as tmp:
    probe, out = Path(tmp, "probe"), Path(tmp, "out.txt")
    (probe / ".claude-plugin").mkdir(parents=True)
    (probe / "hooks").mkdir()
    (probe / ".claude-plugin/plugin.json").write_text('{"name": "probe"}')
    (probe / "hooks/hooks.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": command}]}]}}))
    shutil.copy(PLUGIN / "hooks/run.ps1", probe / "hooks/run.ps1")
    (probe / "hooks/team-hook.sh").write_bytes(b'input=$(cat); printf "sh %s" "$input" > "$PROBE_OUT"\nexit 0\n')
    (probe / "hooks/team-hook.ps1").write_text(
        "$r = New-Object System.IO.StreamReader([Console]::OpenStandardInput())\n"
        "[System.IO.File]::WriteAllText($env:PROBE_OUT, 'powershell ' + $r.ReadToEnd())\nexit 0\n")
    env = dict(os.environ, PROBE_OUT=str(out), CLAUDE_CONFIG_DIR=str(Path(tmp, "config")), MSYS_NO_PATHCONV="1")
    p = subprocess.run([shutil.which("claude"), "-p", "--plugin-dir", str(probe), "--verbose", "--output-format", "stream-json", "/cost"],
                       env=env, cwd=tmp, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
    got = out.read_text(encoding="utf-8") if out.exists() else ""
    print("hook wrote:", got[:120] or "nothing")
    ok = got.startswith(sys.argv[1] if len(sys.argv) > 1 else "sh") and '"hook_event_name":"SessionStart"' in got
    if not ok:
        print(p.returncode, p.stdout[-3000:], p.stderr[-1500:])
    sys.exit(0 if ok else 1)
