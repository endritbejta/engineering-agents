#!/usr/bin/env python3
"""Tests the checkpoint scripts in throwaway repositories. No model, no cost.

    python3 tests/checkpoint.py sh
    python tests/checkpoint.py powershell -NoProfile -ExecutionPolicy Bypass -File
"""
import os, shutil, subprocess, sys, tempfile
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



# --- ways a restore could lose something -----------------------------------

def fresh(name):
    global repo
    repo = Path(tmp).resolve() / name
    repo.mkdir()
    git("init", "-q", "-b", "main")
    for k, v in (("user.name", "t"), ("user.email", "t@example.com"), ("core.autocrlf", "false")):
        git("config", k, v)
    put("f.txt", "AAAA\n"); put("dir/g.txt", "g\n")
    git("add", "-A"); git("commit", "-qm", "first")


def refused(name, one, *mentions):
    now = files()
    preview, real = cp("restore", one), cp("restore", one, "--approved")
    ok = files() == now and preview[0] not in (0, 3) and real[0] not in (0, 3) and all(m in real[1] + real[2] and m in preview[1] + preview[2] for m in mentions)
    check(name, ok, (preview, real))


with tempfile.TemporaryDirectory() as tmp:
    fresh("ignored since")
    put("data", "old\n"); one = cp("save")[1]
    put(".gitignore", "data\n"); put("data", "new and in no backup\n")
    refused("refuses to overwrite a file that is ignored now", one, "data")

    fresh("ignored folder")
    put("build", "a file\n"); one = cp("save")[1]
    os.remove(repo / "build"); put(".gitignore", "build/\n"); put("build/out/result.bin", "hours of work\n")
    refused("refuses to replace a folder with ignored files", one, "build")

    fresh("ignored in folder")
    put("conf", "a file\n"); one = cp("save")[1]
    os.remove(repo / "conf"); put(".gitignore", ".env\n"); put("conf/.env", "SECRET\n"); put("conf/app.txt", "x\n")
    refused("refuses when an ignored file is inside a folder in the way", one, "conf")

    fresh("ignored parent")
    put("a/b.txt", "b\n"); one = cp("save")[1]
    os.remove(repo / "a/b.txt"); (repo / "a").rmdir(); put(".gitignore", "a\n"); put("a", "ignored file\n")
    refused("refuses when an ignored file is in a folder's place", one, "a")

    for deep in ("", "q/"):
        fresh("own repository" + deep.strip("/"))
        put(f"sub/{deep}x", "old\n"); one = cp("save")[1]
        subprocess.run(["git", "init", "-q", str(repo / "sub")], check=True)
        put(f"sub/{deep}x", "new and in no backup\n")
        refused(f"refuses to write into a folder that is a repository now (sub/{deep}x)", one, "sub")

    if os.name != "nt" or SHELL[0] != "sh":
        fresh("linked parent")
        put("a/b.txt", "b\n"); one = cp("save")[1]
        os.remove(repo / "a/b.txt"); (repo / "a").rmdir()
        outside = Path(tmp).resolve() / "outside"; outside.mkdir()
        (outside / "b.txt").write_bytes(b"outside the repository\n")
        put(".gitignore", "/a\n")
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(repo / "a"), str(outside)], check=True, capture_output=True)
        else:
            os.symlink(outside, repo / "a")
        r = cp("restore", one, "--approved")
        check("refuses when an ignored link is in a folder's place", r[0] == 1 and (outside / "b.txt").read_bytes() == b"outside the repository\n" and os.path.lexists(repo / "a"), r)
        if os.name == "nt":
            os.rmdir(repo / "a")  # before clean-up follows it

    fresh("forced")
    put(".gitignore", "i.txt\n"); put("i.txt", "forced\n"); git("add", "-Af"); git("commit", "-qm", "i")
    one = cp("save")[1]; git("rm", "-q", "i.txt")
    r = cp("restore", one, "--approved")
    check("a tracked file that is ignored comes back without a false alarm", r[0] == 0 and files()["i.txt"] == b"forced\n", r)

    fresh("read-only")
    one = cp("save")[1]
    put("extra.txt", "x\n"); (repo / "extra.txt").chmod(0o444)
    r = cp("restore", one, "--approved")
    check("a read-only file can be removed", r[0] == 0 and "extra.txt" not in files(), r)

    if "-File" not in SHELL and os.name != "nt":
        for tool in ("xargs", "diff"):
            fresh("broken " + tool)
            put("data", "old\n"); one = cp("save")[1]
            put(".gitignore", "data\n"); put("data", "new and in no backup\n")
            fake = Path(tmp) / ("fake-" + tool); fake.mkdir()
            name, body = ("xargs", "exit 1") if tool == "xargs" else ("git", 'case " $* " in *" --diff-filter=D "*) exit 1 ;; esac\nexec ' + shutil.which("git") + ' "$@"')
            (fake / name).write_text(f"#!/bin/sh\n{body}\n"); (fake / name).chmod(0o755)
            env = dict(os.environ, PATH=f"{fake}:{os.environ['PATH']}")
            p = subprocess.run([*SHELL, SCRIPT, "restore", one, "--approved"], cwd=repo, capture_output=True, env=env)
            check(f"stops when the safety check itself fails ({tool})", p.returncode == 1 and files()["data"] == b"new and in no backup\n", p)

    fresh("same size")
    stat = os.stat(repo / "f.txt")
    git("status")
    put("f.txt", "BBBB\n"); os.utime(repo / "f.txt", ns=(stat.st_atime_ns, stat.st_mtime_ns))
    check("an edit with the same size and time is seen", cp("changed", "HEAD")[1] == "M\tf.txt", cp("changed", "HEAD"))
    one = cp("save")[1]
    put("f.txt", "CCCC\n"); cp("restore", one, "--approved")
    check("and saved", files()["f.txt"] == b"BBBB\n", files())

    for flag in ("--skip-worktree", "--assume-unchanged"):
        fresh("flag" + flag)
        git("update-index", flag, "f.txt")
        put("f.txt", "my local config\n")
        check(f"{flag}: the edit is seen", cp("changed", "HEAD")[1] == "M\tf.txt", cp("changed", "HEAD"))
        one = cp("save")[1]
        put("f.txt", "broken\n"); r = cp("restore", one, "--approved")
        check(f"{flag}: the edit is restored and the flag kept", files()["f.txt"] == b"my local config\n" and git("ls-files", "-v", "f.txt")[0] in "Sh", r)

    fresh("no safety")
    one = cp("save")[1]
    put("extra.txt", "x\n"); put("f.txt", "edited\n")
    hook = repo / ".git/hooks/reference-transaction"
    hook.write_bytes(b"#!/bin/sh\n[ \"$1\" != prepared ]\n"); hook.chmod(0o755)
    now = files(); r = cp("restore", one, "--approved")
    check("without a safety copy nothing is touched", r[0] == 1 and files() == now, r)

    fresh("nested")
    one = cp("save")[1]
    git("worktree", "add", "-q", ".claude/worktrees/e", "-b", "e")
    (repo / ".claude/worktrees/e/work.txt").write_bytes(b"an engineer's work\n")
    put("extra.txt", "x\n"); put("f.txt", "edited\n")
    r = cp("restore", one, "--approved")
    check("a worktree inside the repository is left alone", r[0] == 0 and (repo / ".claude/worktrees/e/work.txt").exists() and files()["f.txt"] == b"AAAA\n" and "extra.txt" not in files(), r)
    check("and not listed as a change", "worktrees" not in cp("changed", "HEAD")[1], cp("changed", "HEAD"))

    fresh("untouched")
    put("eol.txt", "x\n"); put(".gitattributes", "eol.txt text eol=lf\n"); git("add", "-A"); git("commit", "-qm", "eol")
    put("eol.txt", "x\r\n"); one = cp("save")[1]
    old = 1_000_000_000_000_000_000
    os.utime(repo / "dir/g.txt", ns=(old, old))
    if os.name != "nt":
        (repo / "dir/g.txt").chmod(0o600)
    put("f.txt", "edited\n"); r = cp("restore", one, "--approved")
    st = os.stat(repo / "dir/g.txt")
    check("files that did not change are not rewritten", r[0] == 0 and st.st_mtime_ns == old and (os.name == "nt" or st.st_mode & 0o777 == 0o600) and files()["eol.txt"] == b"x\r\n", (r, st))

    fresh("filter fails")
    put("a.q", "one\n"); put(".gitattributes", "*.q filter=bad\n"); one = cp("save")[1]
    git("config", "filter.bad.smudge", "false"); git("config", "filter.bad.required", "true"); git("config", "filter.bad.clean", "cat")
    os.remove(repo / "a.q"); r = cp("restore", one, "--approved")
    check("a failure names the safety copy", r[0] == 1 and any(l.split()[0] in r[2] for l in cp("list")[1].split("\n") if "before restoring" in l), r)

    fresh("clean-up")
    def dated(label, date):
        os.environ["GIT_COMMITTER_DATE"] = date
        try:
            return cp("save", label)[1]
        finally:
            del os.environ["GIT_COMMITTER_DATE"]
    old = dated("last year", "2025-01-01T00:00:00Z")
    older = dated("two years ago", "2024-01-01T00:00:00Z")
    new = cp("save", "today")[1]
    listed = lambda: cp("list")[1]
    everything = listed()
    code, out, err = cp("prune", "30")
    check("prune names the old ones only and deletes nothing", code == 0 and old in out and older in out and new not in out and listed() == everything, (code, out, err))
    check("prune says how to delete them", "delete " in out and out.split("delete ")[-1].split() == sorted([old, older]), out)
    check("prune with nothing that old says so", cp("prune", "10000")[1].startswith("No checkpoints"), cp("prune", "10000"))
    check("prune needs a number", cp("prune")[0] == 1 and cp("prune", "-1")[0] == 1 and cp("prune", "all")[0] == 1 and listed() == everything)
    check("prune reads a leading zero as decimal", old in cp("prune", "08")[1] and new not in cp("prune", "08")[1], cp("prune", "08"))
    check("prune refuses a huge number", cp("prune", "200000000000000")[0] == 1 and listed() == everything, cp("prune", "200000000000000"))
    check("delete needs an id", cp("delete")[0] == 1 and listed() == everything)
    for bad in ("nope", "../../heads/main", "*", new + "^0", new + "~0"):
        r = cp("delete", old, bad)
        check(f"one unknown id ({bad}) and nothing is deleted", r[0] == 1 and listed() == everything, (r, listed()))
    code, out, err = cp("delete", old, older)
    check("delete removes exactly the named ones", code == 0 and new in listed() and old not in listed() and older not in listed() and git("rev-parse", "--verify", "refs/heads/main"), (code, out, err, listed()))

    fresh("environment")
    env = dict(os.environ, GIT_DIR="../.git", GIT_INDEX_FILE="nonsense")
    p = subprocess.run([*SHELL, SCRIPT, "save"], cwd=repo / "dir", capture_output=True, env=env)
    check("inherited git variables are ignored", p.returncode == 0 and cp("changed", p.stdout.decode().strip()) == (0, "", ""), p)

    fresh("arguments")
    put("f.txt", "edited\n")
    check("an empty path is refused", cp("changed", "HEAD", "")[0] == 1 and cp("changed", "HEAD", "/")[0] == 1 and cp("changed", "HEAD", ".")[0] == 1, cp("changed", "HEAD", ""))
    git("config", "core.sparseCheckout", "true")
    check("a sparse checkout is refused", cp("save")[0] == 1, cp("save"))

    fresh("ignored but tracked")
    put(".gitignore", "f.txt\n"); put("f.txt", "edited\n")
    check("a tracked file that is also ignored is seen", "M\tf.txt" in cp("changed", "HEAD")[1], cp("changed", "HEAD"))

print(f"\n{failed} failed")
sys.exit(1 if failed else 0)
