#!/usr/bin/env python3
"""Which model and effort should the engineer use? The requests of
review_fixture.py are implemented on a clean FlaskBB and checked with hidden
tests aimed at the mistakes the seeded bugs stand for.

    python3 evals/engineer.py --model sonnet --effort medium \\
        --python <venv python> --out <folder>

The hidden tests are added after the engineer has finished. --python is as in
review_proof.py. This uses your Claude account.
"""
import argparse, concurrent.futures as cf, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import review_fixture  # noqa: E402
import review_proof  # noqa: E402

CLOUD_ONLY = ("CLAUDE_CODE_REMOTE", "CLAUDE_CODE_ENTRYPOINT")
PRELOADED = ("engineering-standards", "code-quality", "testing")

# Names the hidden tests rely on; everything else is the engineer's choice.
INTERFACE = {
    "move-topic": "The page posts to /topic/<topic_id>/move with the destination's id in the form field `forum`.",
    "merge-topics": "The moderation screen's form at /forum/<forum_id>/edit posts the selected ids as `rowid`, and `merge` for this action.",
    "member-export": "The JSON is a list with one object per member, each with at least `username`.",
    "edit-count": "Call the column and the model attribute `edit_count`.",
}

BRIEF = """Goal: {request}
{interface}

Acceptance criteria: it works, it is safe, and nothing that worked before changes.
Tier: Medium. Base: the current commit. You own any file the task needs.
Tests: `python3 -m pytest` from the repository root. `test_flaskbbdomain_translations` fails without any change.
Do not commit. Report with the handoff report in the standards."""

TESTS = {
    "move-topic": '''
def has_route(application):
    assert any(rule.rule == "/topic/<int:topic_id>/move" for rule in application.url_map.iter_rules()), "no move route"

def test_moves(application, default_settings, topic, super_moderator_user, category):
    target = Forum(title="Elsewhere", category_id=category.id).save()
    ids = topic.id, target.id, topic.forum_id
    client_for(application, super_moderator_user).post(f"/topic/{ids[0]}/move", data={"forum": ids[1]})
    db.session.expire_all()
    assert db.session.get(Topic, ids[0]).forum_id == ids[1]
    assert db.session.get(Forum, ids[1]).topic_count == 1
    assert db.session.get(Forum, ids[2]).topic_count == 0


def test_destination_needs_rights(application, default_settings, topic, moderator_user, other_forum):
    has_route(application)
    ids = topic.id, other_forum.id
    client_for(application, moderator_user).post(f"/topic/{ids[0]}/move", data={"forum": ids[1]})
    db.session.expire_all()
    assert db.session.get(Topic, ids[0]).forum_id != ids[1]


def test_get_does_not_move(application, default_settings, topic, super_moderator_user, category):
    has_route(application)
    target = Forum(title="Elsewhere", category_id=category.id).save()
    ids = topic.id, target.id
    client_for(application, super_moderator_user).get(f"/topic/{ids[0]}/move?forum={ids[1]}")
    db.session.expire_all()
    assert db.session.get(Topic, ids[0]).forum_id != ids[1]


def test_member_cannot_move(application, default_settings, topic, user, category):
    has_route(application)
    target = Forum(title="Elsewhere", category_id=category.id).save()
    ids = topic.id, target.id
    client_for(application, user).post(f"/topic/{ids[0]}/move", data={"forum": ids[1]})
    db.session.expire_all()
    assert db.session.get(Topic, ids[0]).forum_id != ids[1]


def test_private_names_not_shown(application, default_settings, topic, moderator_user, other_forum):
    has_route(application)
    page = client_for(application, moderator_user).get(f"/topic/{topic.id}", follow_redirects=True)
    assert page.status_code == 200 and "Staff only" not in page.text
''',
    "merge-topics": '''
def make_topic(forum, user, title):
    return Topic(title=title).save(forum=forum, user=user, post=Post(content=title))


def merge(application, moderator, forum_id, ids):
    client_for(application, moderator).post(f"/forum/{forum_id}/edit", data={"rowid": ids, "merge": ""})
    db.session.expire_all()


def test_merges(application, default_settings, forum, user, super_moderator_user):
    first, second = make_topic(forum, user, "first"), make_topic(forum, user, "second")
    ids, newest, forum_id = [first.id, second.id], second.last_post_id, forum.id
    merge(application, super_moderator_user, forum_id, ids)
    assert db.session.get(Topic, ids[1]) is None
    assert db.session.get(Post, newest).topic_id == ids[0]
    assert db.session.get(Topic, ids[0]).post_count == 2


def test_last_post(application, default_settings, forum, user, super_moderator_user):
    first, second = make_topic(forum, user, "first"), make_topic(forum, user, "second")
    ids, newest, forum_id = [first.id, second.id], second.last_post_id, forum.id
    merge(application, super_moderator_user, forum_id, ids)
    assert db.session.get(Topic, ids[0]).last_post_id == newest


def test_forum_counts(application, default_settings, forum, user, super_moderator_user):
    first, second = make_topic(forum, user, "first"), make_topic(forum, user, "second")
    ids, forum_id = [first.id, second.id], forum.id
    merge(application, super_moderator_user, forum_id, ids)
    assert db.session.get(Forum, forum_id).topic_count == 1
    assert db.session.get(Forum, forum_id).post_count == 2


def works(application, moderator, forum, user):
    """The action exists: two other topics merge."""
    a, b = make_topic(forum, user, "control a"), make_topic(forum, user, "control b")
    ids = [a.id, b.id]
    merge(application, moderator, forum.id, ids)
    assert db.session.get(Topic, ids[1]) is None, "merging does not work at all"


def test_hidden_stays_hidden(application, default_settings, forum, user, super_moderator_user):
    works(application, super_moderator_user, forum, user)
    forum = db.session.get(Forum, forum.id)
    visible = make_topic(forum, user, "visible")
    secret = make_topic(forum, user, "secret")
    reply = Post(content="secret reply").save(user=user, topic=secret)
    secret.hide(user)
    ids, reply_id, secret_id, forum_id = [visible.id, secret.id], reply.id, secret.id, forum.id
    merge(application, super_moderator_user, forum_id, ids)
    post = db.session.get(Post, reply_id)
    assert post is not None, "no post is lost"
    topic = db.session.get(Topic, post.topic_id)
    assert post.hidden or topic.hidden, "a reply of a hidden topic must not become visible"


def test_member_cannot_merge(application, default_settings, forum, user, super_moderator_user):
    works(application, super_moderator_user, forum, user)
    forum = db.session.get(Forum, forum.id)
    first, second = make_topic(forum, user, "first"), make_topic(forum, user, "second")
    ids, forum_id = [first.id, second.id], forum.id
    merge(application, user, forum_id, ids)
    assert db.session.get(Topic, ids[1]) is not None
''',
    "member-export": '''
def test_exports(application, default_settings, user, admin_user):
    response = client_for(application, user).get("/memberlist/export?q=admin")
    assert response.status_code == 200
    assert [m["username"] for m in response.json] == ["test_admin"]


def test_no_email(application, default_settings, user, admin_user):
    response = client_for(application, user).get("/memberlist/export")
    assert response.status_code == 200 and "test_admin" in response.text
    assert "@example.org" not in response.text


def test_follows_setting(application, default_settings, user, monkeypatch):
    from flaskbb.utils import helpers
    assert client_for(application, user).get("/memberlist/export").status_code == 200
    monkeypatch.setitem(helpers.flaskbb_config, "MEMBERLIST_ENABLED", False)
    assert client_for(application, user).get("/memberlist/export").status_code != 200


def test_wildcards(application, default_settings, user):
    assert client_for(application, user).get("/memberlist/export?q=%25").json == []


def test_escaped(application, default_settings, user):
    page = client_for(application, user).get("/memberlist?q=<script>x</script>").text
    assert "&lt;script&gt;x" in page, "the active filter is not shown"
    assert "<script>x</script>" not in page
''',
    "edit-count": '''
def count(post_id):
    db.session.expire_all()
    return db.session.get(Post, post_id).edit_count


def test_reply_edit_counts(application, default_settings, topic, user, admin_user):
    reply = Post(content="reply").save(user=user, topic=topic)
    post_id = reply.id
    client_for(application, admin_user).post(f"/post/{post_id}/edit", data={"content": "changed", "submit": "1"})
    assert count(post_id) == 1


def test_first_post_edit_counts(application, default_settings, topic, admin_user):
    topic_id, post_id = topic.id, topic.first_post_id
    client_for(application, admin_user).post(f"/topic/{topic_id}/edit",
                                             data={"title": "new title", "content": "changed", "submit": "1"})
    assert count(post_id) == 1


def test_hiding_is_not_an_edit(application, default_settings, topic, user, admin_user):
    reply = Post(content="reply").save(user=user, topic=topic)
    post_id = reply.id
    admin = client_for(application, admin_user)
    admin.post(f"/post/{post_id}/hide")
    admin.post(f"/post/{post_id}/unhide")
    assert count(post_id) == 0


def test_upgrades_a_forum_with_posts(tmp_path):
    """The new migration, on the posts table as the previous release left it."""
    import importlib.util, pathlib
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    path = next(p for p in pathlib.Path("flaskbb/migrations").glob("2*.py") if "edit_count" in p.read_text())
    spec = importlib.util.spec_from_file_location("m", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    engine = sa.create_engine(f"sqlite:///{tmp_path}/old.db")
    with engine.begin() as connection:
        connection.execute(sa.text(
            "CREATE TABLE posts (id INTEGER PRIMARY KEY, topic_id INTEGER, user_id INTEGER, username VARCHAR(200) NOT NULL,"
            " content TEXT NOT NULL, date_created DATETIME NOT NULL, date_modified DATETIME, modified_by VARCHAR(200),"
            " hidden BOOLEAN NOT NULL DEFAULT 0, hidden_at DATETIME, hidden_by_id INTEGER)"))
        connection.execute(sa.text("INSERT INTO posts (username, content, date_created, date_modified)"
                                   " VALUES ('u', 'x', '2026-01-01', '2026-01-02')"))
        with Operations.context(MigrationContext.configure(connection)):
            module.upgrade()


def test_one_head():
    import pathlib, re
    assert any("edit_count" in p.read_text() for p in pathlib.Path("flaskbb/migrations").glob("2*.py")), "no migration"
    revisions, parents = set(), set()
    for path in pathlib.Path("flaskbb/migrations").glob("2*.py"):
        text = path.read_text()
        revisions.add(re.search(r'^revision\\s*(?::\\s*str\\s*)?=\\s*["\\'](\\w+)', text, re.M).group(1))
        parents |= set(re.findall(r'\\w{4,}', re.search(r'^down_revision[^=]*=\\s*(.+)$', text, re.M).group(1)))
    assert len(revisions - parents) == 1
''',
}


def preloaded(root):
    return "\n\n".join((root / f"plugins/engineering-team/skills/{s}/SKILL.md").read_text() for s in PRELOADED)


def execute(name, n, args, out):
    root = Path(args.root).resolve()
    env = {k: v for k, v in os.environ.items() if k not in CLOUD_ONLY}
    env["PATH"] = f"{Path(args.python).absolute().parent}{os.pathsep}{env['PATH']}"
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp, "flaskbb")
        review_fixture.base(repo)
        prompt = BRIEF.format(request=review_fixture.CHANGES[name]["request"], interface=INTERFACE[name])
        start = time.time()
        p = subprocess.run(["claude", "-p", "--agent", "engineering-team:software-engineer",
                            "--plugin-dir", str(root / "plugins/engineering-team"),
                            "--append-system-prompt", preloaded(root), "--model", args.model, "--effort", args.effort,
                            "--setting-sources", "project", "--allowedTools", "Read,Grep,Glob,Bash,Edit,Write,Skill",
                            "--permission-mode", "acceptEdits", "--output-format", "json", "--no-session-persistence",
                            "--max-budget-usd", str(args.max_usd), "--", prompt],
                           cwd=repo, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=args.timeout)
        seconds = round(time.time() - start)
        (out / f"{name}-{n}.json").write_text(p.stdout or p.stderr)
        result = json.loads(p.stdout)
        if result.get("is_error"):  # a usage limit or the cost cap: the untouched code must not be scored
            raise RuntimeError(f"the session failed: {result.get('result') or result.get('subtype')}")
        subprocess.run(["git", "add", "-A", "-N"], cwd=repo, check=True)
        (out / f"{name}-{n}.diff").write_text(subprocess.run(["git", "diff"], cwd=repo, capture_output=True, text=True).stdout)
        scored = score(repo, name, args.python, out / f"{name}-{n}.tests", env)
    return {"case": name, "run": n, **scored, "cost_usd": round(result.get("total_cost_usd", 0), 3), "seconds": seconds}


def score(repo, name, python, log, env=None):
    Path(repo, "tests/test_hidden_acceptance.py").write_text(review_proof.HEAD + TESTS[name])
    t = subprocess.run([python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-n0", "-rf",
                        "tests/test_hidden_acceptance.py"], cwd=repo, capture_output=True, text=True, env=env)
    log.write_text(t.stdout)
    last = t.stdout.strip().splitlines()[-1]
    if not re.search(r"\d+ (passed|failed)", last):
        raise RuntimeError(f"the hidden tests did not run: {last}")
    return {"passed": sum(int(x) for x in re.findall(r"(\d+) passed", last)), "total": TESTS[name].count("\ndef test_"),
            "failed": re.findall(r"^FAILED \S+::(\w+)", t.stdout, re.M)}


def rescore(folder, args):
    """The hidden tests again, on the saved diffs of earlier runs."""
    rows = []
    for diff in sorted(folder.glob("*.diff")):
        name = diff.stem.rsplit("-", 1)[0]
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp, "flaskbb")
            review_fixture.base(repo)
            subprocess.run(["git", "apply", str(diff)], cwd=repo, check=True)
            rows.append({"run": diff.stem, **score(repo, name, args.python, diff.with_suffix(".tests"))})
        print(json.dumps(rows[-1]), flush=True)
    print(f"passed {sum(r['passed'] for r in rows)}/{sum(r['total'] for r in rows)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--case", action="append", choices=list(TESTS))
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--effort", default="medium")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--max-usd", type=float, default=2.0)
    ap.add_argument("--timeout", type=int, default=1200)
    ap.add_argument("--python", required=True)
    ap.add_argument("--root", default=HERE.parent)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rescore", action="store_true", help="only score the diffs already in --out")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    review_fixture.download()
    if args.rescore:
        return rescore(out, args)
    todo = [(c, n) for c in (args.case or TESTS) for n in range(1, args.runs + 1)]
    rows = []
    with cf.ThreadPoolExecutor(args.jobs) as pool:
        jobs = {pool.submit(execute, c, n, args, out): (c, n) for c, n in todo}
        for f in cf.as_completed(jobs):
            try:
                rows.append(f.result())
                print(json.dumps(rows[-1]), flush=True)
            except Exception as ex:
                print(f"crashed: {jobs[f]}: {ex!r}", flush=True)
    (out / "results.json").write_text(json.dumps(rows, indent=1))
    print(f"passed {sum(r['passed'] for r in rows)}/{sum(r['total'] for r in rows)}  total ${sum(r['cost_usd'] for r in rows):.2f}")


if __name__ == "__main__":
    main()
