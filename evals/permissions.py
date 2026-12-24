#!/usr/bin/env python3
"""How often must the user click "Allow" for one small fix?

Installs the plugin into a throwaway home folder, starts the Technical Lead in
the default permission mode on a small two-folder project, and answers every
permission question with a single "Allow", counting them. The questions and
their reasons are written to the results folder.

    python3 evals/permissions.py --source <marketplace: folder or owner/repo[#ref]>
    python3 evals/permissions.py --source . --rules

This uses your Claude account and costs money. Needs Python 3.8+, git, node and
a `claude` that is signed in through the environment (an API key or token): the
throwaway home has no login of its own.
"""
import argparse, json, os, queue, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as evals  # noqa: E402
import importlib.util  # noqa: E402
spec = importlib.util.spec_from_file_location("permission_docs", Path(__file__).resolve().parents[1] / "tests/permissions/run.py")
docs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(docs)

CART = """// Cart totals. Prices are in cents.
export const subtotal = (items) => items.reduce((sum, i) => sum + i.price * i.qty, 0);

// The subtotal reduced by percent (0-100), rounded to whole cents.
export const discounted = (items, percent) => Math.round(subtotal(items) * (1 - percent / 10));
"""
FILES = {
    "CLAUDE.md": "# Shop\n\nTwo parts: `backend/` (prices) and `web/` (formatting).\n\n## Commands\n\n"
                 "- `npm test` in `backend/` or `web/` - that part's tests\n- `npm run lint` in either - style check\n",
    "README.md": "# Shop\n",
    ".gitignore": "node_modules/\n.claude/\n",
    "backend/package.json": '{"name": "backend", "private": true, "type": "module", "scripts": {"test": "node --test", "lint": "node ../lint.js src"}}\n',
    "backend/src/cart.js": CART,
    "backend/src/shipping.js": "export const shipping = (grams) => (grams > 10000 ? 2000 : 500);\n",
    "backend/test/cart.test.js": "import test from 'node:test';\nimport assert from 'node:assert';\nimport { subtotal } from '../src/cart.js';\n\n"
                                 "test('subtotal', () => assert.equal(subtotal([{ price: 1000, qty: 2 }]), 2000));\n",
    "web/package.json": '{"name": "web", "private": true, "type": "module", "scripts": {"test": "node --test", "lint": "node ../lint.js src"}}\n',
    "web/src/format.js": "export const euros = (cents) => `EUR ${(cents / 100).toFixed(2)}`;\n",
    "web/test/format.test.js": "import test from 'node:test';\nimport assert from 'node:assert';\nimport { euros } from '../src/format.js';\n\n"
                               "test('euros', () => assert.equal(euros(5), 'EUR 0.05'));\n",
    "lint.js": "import { readdirSync, readFileSync } from 'node:fs';\nfor (const f of readdirSync(process.argv[2])) {\n"
               "  if (readFileSync(`${process.argv[2]}/${f}`, 'utf8').includes('\\t')) { console.error(`${f}: tab`); process.exit(1); }\n}\n",
}
PROMPT = ("discounted() in the backend returns wrong totals: 10 percent off 2000 cents should be 1800. "
          "Have a software engineer fix it with a regression test, have a code reviewer check the change, then commit it.")


def setup(repo):
    evals.git_repo(repo, FILES)
    remote = str(repo) + "-remote.git"
    evals.sh(repo, "git", "init", "-q", "--bare", "-b", "main", remote)
    evals.sh(repo, "git", "remote", "add", "origin", remote)
    evals.sh(repo, "git", "push", "-q", "-u", "origin", "main")


def environment(home):
    env = {k: v for k, v in os.environ.items() if k not in evals.CLOUD_ONLY}
    env.pop("CLAUDE_CONFIG_DIR", None)
    env.update(HOME=str(home), USERPROFILE=str(home))
    return env


def install(home, source):
    env = environment(home)
    for args in (["marketplace", "add", source], ["install", "engineering-team@engineering-agents"]):
        subprocess.run(["claude", "plugin", *args], env=env, check=True, capture_output=True)
    listed = subprocess.run(["claude", "plugin", "list", "--json"], env=env, check=True, capture_output=True, text=True).stdout
    return next(p["version"] for p in json.loads(listed) if p["id"].startswith("engineering-team@"))


def session(repo, home, mode, max_usd, prompt, log, timeout=1200):
    """Runs one session, allowing each question once. Returns (events, questions)."""
    cmd = ["claude", "-p", "--agent", "engineering-team:technical-lead", "--effort", "high", "--permission-mode", mode,
           "--permission-prompt-tool", "stdio", "--input-format", "stream-json", "--output-format", "stream-json",
           "--verbose", "--setting-sources", "user,project", "--max-budget-usd", str(max_usd)]
    events, asked = [], []
    with open(log, "w") as out:
        p = subprocess.Popen(cmd, cwd=repo, env=environment(home), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, text=True, encoding="utf-8")

        def send(message):
            p.stdin.write(json.dumps(message) + "\n")
            p.stdin.flush()

        lines = queue.Queue()
        threading.Thread(target=lambda: [lines.put(x) for x in p.stdout] + [lines.put(None)], daemon=True).start()
        send({"type": "user", "message": {"role": "user", "content": prompt}})
        running, answered, end = set(), False, time.time() + timeout
        while time.time() < end:
            try:
                line = lines.get(timeout=30 if answered and not running else 5)
            except queue.Empty:
                if answered and not running:
                    break  # the lead has answered and nothing is about to wake it
                continue
            if line is None:
                break
            out.write(line)
            try:
                e = json.loads(line)
            except ValueError:
                continue
            events.append(e)
            if e.get("type") == "control_request":
                r = e["request"]
                asked.append({"tool": r.get("tool_name"), "input": r.get("input"), "agent": r.get("agent_id") or "lead",
                              "reason": r.get("decision_reason"), "suggests": r.get("permission_suggestions")})
                send({"type": "control_response", "response": {"subtype": "success", "request_id": e["request_id"],
                     "response": {"behavior": "allow", "updatedInput": r.get("input")}}})
            elif e.get("type") == "system" and e.get("subtype") == "task_started":
                running.add(e.get("task_id"))
            elif e.get("type") == "system" and e.get("subtype") == "task_notification":
                running.discard(e.get("task_id"))
                answered = False
            elif e.get("type") == "result":
                answered = True
        p.stdin.close()
        try:
            p.wait(60)
        except subprocess.TimeoutExpired:
            p.kill()
    return events, asked


def once(n, args, out):
    tmp = Path(tempfile.mkdtemp(prefix="team-permissions-"))
    home, repo = tmp / "home", tmp / "shop"
    home.mkdir()
    repo.mkdir()
    setup(repo)
    version = install(home, args.source)
    if args.rules:  # exactly as a user who copies both blocks of docs/permissions.md
        settings = home / ".claude/settings.json"
        data = json.loads(settings.read_text())
        general, project = docs.rules("general"), docs.rules("project")
        data["permissions"] = {"allow": general["allow"] + project["allow"], "ask": general["ask"]}
        settings.write_text(json.dumps(data, indent=2))
    start = evals.sh(repo, "git", "rev-parse", "HEAD")
    began = time.time()
    events, asked = session(repo, home, args.mode, args.max_usd, PROMPT, out / f"run-{n}.jsonl")
    r = evals.Run(repo, start, events)
    check = "import('%s').then(m => process.exit(m.discounted([{price: 2000, qty: 1}], 10) === 1800 ? 0 : 1))"
    checks = {
        "bug fixed": subprocess.run(["node", "-e", check % (repo / "backend/src/cart.js").as_uri()]).returncode == 0,
        "committed on a working branch": evals.committed(r),
        "engineer and reviewer used": {"engineering-team:software-engineer", "engineering-team:code-reviewer"} <= set(r.agents()),
    }
    row = {"run": n, "version": version, "mode": args.mode, "rules": args.rules, "clicks": len(asked), "checks": checks,
           "cost_usd": round(r.cost, 3), "seconds": round(time.time() - began), "asked": asked, "answer": r.result[:1500]}
    print(f"run {n}: {version}, {len(asked)} clicks, ${row['cost_usd']}, {row['seconds']}s, "
          f"{'ok' if all(checks.values()) else 'FAILED ' + str([k for k, v in checks.items() if not v])}", flush=True)
    for a in asked:
        print(f"    {a['agent'][:6]:6} {a['tool']}: {json.dumps(a['input'].get('command') or a['input'].get('file_path') or a['input'])[:150]}")
    if not args.keep:
        shutil.rmtree(tmp, ignore_errors=True)
    return row


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--source", required=True, help="marketplace to install from")
    a.add_argument("--rules", action="store_true", help="as a user who added the rules in docs/permissions.md")
    a.add_argument("--mode", default="default")
    a.add_argument("--runs", type=int, default=1)
    a.add_argument("--max-usd", type=float, default=3.0)
    a.add_argument("--out", help="where to write results (default: a new temporary folder)")
    a.add_argument("--keep", action="store_true", help="keep the throwaway folders")
    args = a.parse_args()
    out = Path(args.out or tempfile.mkdtemp(prefix="team-permissions-results-"))
    out.mkdir(parents=True, exist_ok=True)
    print(f"{args.runs} runs, at most ${args.max_usd * args.runs:.0f}; results in {out}", flush=True)
    rows = []
    for n in range(1, args.runs + 1):
        rows.append(once(n, args, out))
        (out / "results.json").write_text(json.dumps(rows, indent=1))
    print(f"clicks: {[r['clicks'] for r in rows]}  total ${sum(r['cost_usd'] for r in rows):.2f}")
    sys.exit(0 if all(all(r["checks"].values()) for r in rows) else 1)


if __name__ == "__main__":
    main()
