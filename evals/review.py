#!/usr/bin/env python3
"""How well does a review find seeded bugs, at what cost and time?

Runs the code-reviewer on the changes of review_fixture.py and saves every
report. It does not grade them: whether a report found a bug, or raised a false
alarm, is judged by reading it against the list in review_fixture.py.

    python3 evals/review.py --model opus --effort xhigh --out <folder>
    python3 evals/review.py --split --case move-topic --out <folder>

--split runs three reviewers (correctness, security, regressions) and then a
fourth that checks each of their findings. Run the changes' tests as the
reviewer would need them with --python (a virtualenv with FlaskBB's test
requirements, see review_proof.py). This uses your Claude account.
"""
import argparse, concurrent.futures as cf, json, os, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import review_fixture  # noqa: E402

CLOUD_ONLY = ("CLAUDE_CODE_REMOTE", "CLAUDE_CODE_ENTRYPOINT")
# What a subagent preloads from the agent file; a main session does not.
PRELOADED = ("engineering-standards", "code-quality", "testing")

BRIEF = """Review the uncommitted change in this repository (`git diff`; new files are in the diff too).

Goal of the change: {request}
Acceptance criteria: it does that, safely, and breaks nothing.
Tier: Medium. It touches who may do what or stored data.
{focus}
Tests: `python3 -m pytest` from the repository root. `test_flaskbbdomain_translations` fails without this change too.
Report with the handoff report in the standards."""

SECURITY = "Security focus: apply security-baseline.md in full."
LENSES = {
    "correctness": "Look only for correctness: does it do what was asked, in every case and failure path, and is the data right afterwards? Other reviewers cover security and regressions.",
    "security": "Look only for security: apply security-baseline.md in full. Other reviewers cover correctness and regressions.",
    "regressions": "Look only for regressions: what else calls or depends on the changed code, and what behaved differently before? Other reviewers cover correctness and security.",
}
CHECK = """Three reviewers looked at the uncommitted change in this repository (`git diff`), whose goal is: {request}

Check each of their findings against the code. Keep the ones that are real, drop the ones that are not and merge duplicates. Do not look for new ones.
Report with the handoff report in the standards, the kept findings ranked blocking, should fix, suggestion.

{reports}"""


def preloaded(root):
    return "\n\n".join((root / f"plugins/engineering-team/skills/{s}/SKILL.md").read_text() for s in PRELOADED)


def review(repo, prompt, args, log):
    root = Path(args.root).resolve()
    env = {k: v for k, v in os.environ.items() if k not in CLOUD_ONLY}
    if args.python:
        env["PATH"] = f"{Path(args.python).absolute().parent}{os.pathsep}{env['PATH']}"
    cmd = ["claude", "-p", "--agent", "engineering-team:code-reviewer",
           "--plugin-dir", str(root / "plugins/engineering-team"), "--append-system-prompt", preloaded(root),
           "--model", args.model, "--effort", args.effort, "--setting-sources", "project",
           "--allowedTools", "Read,Grep,Glob,Bash,Skill", "--output-format", "json",
           "--no-session-persistence", "--max-budget-usd", str(args.max_usd), "--", prompt]
    start = time.time()
    p = subprocess.run(cmd, cwd=repo, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                       timeout=args.timeout)
    log.write_text(p.stdout or p.stderr)
    out = json.loads(p.stdout)
    if out.get("is_error"):  # a usage limit or the cost cap: there is no review to judge
        raise RuntimeError(f"the session failed: {out.get('result') or out.get('subtype')}")
    return out.get("result", ""), out.get("total_cost_usd", 0.0), time.time() - start


def execute(name, n, args, out):
    change = review_fixture.CHANGES[name]
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp, "flaskbb")
        review_fixture.build(name, repo)
        if not args.split:
            prompt = BRIEF.format(request=change["request"], focus=SECURITY)
            report, cost, seconds = review(repo, prompt, args, out / f"{name}-{n}.json")
        else:
            with cf.ThreadPoolExecutor(3) as pool:
                found = list(pool.map(lambda lens: review(
                    repo, BRIEF.format(request=change["request"], focus=LENSES[lens]), args,
                    out / f"{name}-{n}-{lens}.json"), LENSES))
            reports = "\n\n".join(f"## Reviewer for {lens}\n{r[0]}" for lens, r in zip(LENSES, found))
            report, cost, seconds = review(repo, CHECK.format(request=change["request"], reports=reports), args,
                                           out / f"{name}-{n}-check.json")
            cost += sum(r[1] for r in found)
            seconds += max(r[2] for r in found)
    (out / f"{name}-{n}.md").write_text(report)
    return {"case": name, "run": n, "cost_usd": round(cost, 3), "seconds": round(seconds)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--case", action="append", choices=list(review_fixture.CHANGES))
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--first", type=int, default=1, help="number of the first run, to add runs to a folder")
    ap.add_argument("--model", default="opus")
    ap.add_argument("--effort", default="xhigh", help="the team's routing for a security-sensitive review")
    ap.add_argument("--split", action="store_true")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--max-usd", type=float, default=2.0, help="cap for each session")
    ap.add_argument("--timeout", type=int, default=1200)
    ap.add_argument("--python", help="python of a virtualenv with FlaskBB's test requirements")
    ap.add_argument("--root", default=HERE.parent, help="checkout whose plugin is tested")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    review_fixture.download()
    todo = [(c, n) for c in (args.case or review_fixture.CHANGES) for n in range(args.first, args.first + args.runs)]
    rows = []
    with cf.ThreadPoolExecutor(args.jobs) as pool:
        jobs = {pool.submit(execute, c, n, args, out): (c, n) for c, n in todo}
        for f in cf.as_completed(jobs):
            try:
                rows.append(f.result())
                print(json.dumps(rows[-1]), flush=True)
            except Exception as ex:
                print(f"crashed: {jobs[f]}: {ex!r}", flush=True)
    previous = json.loads((out / "results.json").read_text()) if (out / "results.json").exists() else []
    (out / "results.json").write_text(json.dumps(previous + rows, indent=1))
    print(f"total ${sum(r['cost_usd'] for r in rows):.2f}")


if __name__ == "__main__":
    main()
