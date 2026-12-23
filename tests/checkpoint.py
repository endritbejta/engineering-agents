#!/usr/bin/env python3
"""Tests the checkpoint scripts in throwaway repositories. No model, no cost.

    python3 tests/checkpoint.py sh
    python tests/checkpoint.py powershell -NoProfile -ExecutionPolicy Bypass -File
"""
import os, subprocess, sys, tempfile
from pathlib import Path

SHELL = sys.argv[1:] or ["sh"]
DIR = Path(__file__).resolve().parents[1] / "plugins/engineering-team/skills/checkpoint"
SCRIPT = str(DIR / ("checkpoint.ps1" if "-File" in SHELL else "checkpoint.sh"))
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("ok    " if ok else "FAIL  ") + name + ("" if ok else f"\n      {detail!r}"))


def git(*a):
    return subprocess.run(["git", *a], cwd=repo, capture_output=True, check=True).stdout.decode().strip()


def cp(*a, cwd=None):
    p = subprocess.run([*SHELL, SCRIPT, *a], cwd=cwd or repo, capture_output=True)
    return p.returncode, p.stdout.decode(errors="replace").replace("\r\n", "\n").strip(), p.stderr.decode(errors="replace").strip()


def files():
    return {str(p.relative_to(repo)).replace("\\", "/"): p.read_bytes() for p in repo.rglob("*") if p.is_file() and ".git" not in p.relative_to(repo).parts}


def put(path, text):
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_bytes(text.encode())


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp).resolve() / "my repo"
    repo.mkdir()
    git("init", "-q", "-b", "main")
    git("config", "core.autocrlf", "false")
    put("a.txt", "one\n")
    check("works before the first commit", cp("save", "empty")[0] == 0, cp("save", "empty"))
    for k, v in (("user.name", "t"), ("user.email", "t@example.com")):
        git("config", k, v)
    for f in ("a.txt", "src/keep.txt", "src/gone.txt", "tool"):
        put(f, "one\n")
    put(".gitignore", "*.log\n")
    git("add", "-A"); git("commit", "-qm", "first")

    put("a.txt", "staged\n"); git("add", "a.txt")
    put("a.txt", "edited\n")
    put("new ü file.txt", "untracked\n")
    put("debug.log", "ignored\n")
    before, status, head = files(), git("status", "--porcelain"), git("rev-parse", "HEAD")
    code, one, err = cp("save", "before", "the risky step")
    check("save prints an id", code == 0 and len(one.split()) == 1, (code, one, err))
    check("save changes no file, stage, commit or stash", (files(), git("status", "--porcelain"), git("rev-parse", "HEAD"), git("stash", "list")) == (before, status, head, ""), git("status", "--porcelain"))
    check("list shows it with its label", f"{one}  before the risky step" in cp("list")[1], cp("list"))
    check("nothing changed yet", cp("changed", one) == (0, "", ""), cp("changed", one))

    put("a.txt", "broken\n")
    os.remove(repo / "src/gone.txt"); os.remove(repo / "new ü file.txt")
    put("src/extra/deep.txt", "extra\n"); put("src/keep.txt", "changed\n")
    os.remove(repo / "tool"); put("tool/now-a-folder.txt", "x\n")
    put("debug.log", "ignored, newer\n")
    git("add", "src"); staged = git("diff", "--cached")
    broken = files()
    code, out, err = cp("changed", one)
    want = {"M\ta.txt", "D\tsrc/gone.txt", "D\tnew ü file.txt", "A\tsrc/extra/deep.txt", "M\tsrc/keep.txt", "D\ttool", "A\ttool/now-a-folder.txt"}
    check("changed lists every kind of change", set(out.split("\n")) == want, out)
    code, out, err = cp("changed", one, "src", "tool", "tool/")
    check("changed leaves out owned paths", set(out.split("\n")) == {"M\ta.txt", "D\tnew ü file.txt"}, out)
    if not SHELL[0].endswith("bash.exe"):  # started from Windows, it expands * before the script runs
        check("a path is not a pattern", "M\ta.txt" in cp("changed", one, "*")[1], cp("changed", one, "*"))
    check("changed works from a subfolder", cp("changed", one, "src", cwd=repo / "src")[1] == cp("changed", one, "src")[1])
    check("changed accepts a commit", "A\tsrc/extra/deep.txt" in cp("changed", "HEAD")[1])

    code, out, err = cp("restore", one)
    check("restore without approval changes nothing", code == 3 and files() == broken and "A\tsrc/extra/deep.txt" in out, (code, out, err))
    code, out, err = cp("restore", one, "--approved")
    want = dict(before, **{"debug.log": b"ignored, newer\n"})
    check("restore brings back the exact files", code == 0 and files() == want, (code, out, err, sorted(set(files().items()) ^ set(want.items()))))
    check("restore leaves staged changes alone", git("diff", "--cached") == staged)
    undo = out.split("restore ")[-1].split()[0]
    code, out, err = cp("restore", undo, "--approved")
    check("restore can be undone", code == 0 and files() == broken, (code, out, err))

    git("add", "-A"); git("commit", "-qm", "second")
    code, out, err = cp("restore", one, "--approved")
    check("it says when the branch has moved on", code == 0 and files() == want and "still on the branch" in out, (code, out, err))
    check("unknown ids are refused", cp("restore", "nope", "--approved")[0] == 1 and cp("changed", "nope")[0] == 1 and files() == want)
    check("a commit is not a checkpoint to restore", cp("restore", "HEAD", "--approved")[0] == 1 and files() == want)
    check("no temporary file is left", not list((repo / ".git").glob("engineering-team-index*")))
    check("checkpoints are not pushed", "engineering-team" not in git("for-each-ref", "refs/heads", "refs/tags"))
    check("outside a repository it says so", cp("save", cwd=tmp)[0] == 1)

print(f"\n{failed} failed")
sys.exit(1 if failed else 0)
