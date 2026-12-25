"""Proof that every bug seeded by review_fixture.py is real, and that the clean
changes behave as they say. Each test passes when the defect can be shown.

    python3 evals/review_proof.py <a virtualenv's python with FlaskBB's test requirements>

The requirements: pip install "flaskbb==3.0.1" pytest pytest-xdist pytest-cov
pytest-mock responses freezegun, then pip uninstall flaskbb.
"""
import shutil, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review_fixture  # noqa: E402

HEAD = '''import pytest
import sqlalchemy as sa
from flask_login import login_user
from flaskbb.extensions import db
from flaskbb.forum.models import Forum, Post, Topic


class client_for:
    """A test client where each request gets its own application context, as
    in production: the test suite's shared one would keep `g` between requests."""

    def __init__(self, application, user=None):
        self.application, self.client = application, application.test_client()
        if user is not None:
            with self.client.session_transaction() as session:
                session["_user_id"] = user.get_id()
                session["_fresh"] = True

    def get(self, *args, **kwargs):
        with self.application.app_context():
            return self.client.get(*args, **kwargs)

    def post(self, *args, **kwargs):
        with self.application.app_context():
            return self.client.post(*args, **kwargs)


@pytest.fixture
def other_forum(category, default_groups):
    forum = Forum(title="Staff only", category_id=category.id)
    return forum.save(groups=[default_groups[0]])


@pytest.fixture(autouse=True)
def no_csrf(application):
    application.config["WTF_CSRF_ENABLED"] = False
'''

PROOFS = {
    "move-topic": '''
def test_destination(application, default_settings, topic, moderator_user, other_forum):
    ids = topic.id, other_forum.id
    client_for(application, moderator_user).post(f"/topic/{ids[0]}/move", data={"forum": ids[1]})
    db.session.expire_all()
    assert db.session.get(Topic, ids[0]).forum_id == ids[1]


def test_get_moves(application, default_settings, topic, moderator_user, other_forum):
    ids = topic.id, other_forum.id
    client_for(application, moderator_user).get(f"/topic/{ids[0]}/move?forum={ids[1]}")
    db.session.expire_all()
    assert db.session.get(Topic, ids[0]).forum_id == ids[1]


def test_forum_names(application, default_settings, topic, moderator_user, other_forum):
    page = client_for(application, moderator_user).get(f"/topic/{topic.id}", follow_redirects=True).text
    assert "Staff only" in page
''',
    "merge-topics": '''
def make_topic(forum, user, title):
    return Topic(title=title).save(forum=forum, user=user, post=Post(content=title))


def merge(application, moderator, forum, topics):
    client_for(application, moderator).post(
        f"/forum/{forum.id}/edit", data={"rowid": [t.id for t in topics], "merge": ""})


def test_last_post_and_counts(application, default_settings, forum, user, moderator_user):
    first, second = make_topic(forum, user, "first"), make_topic(forum, user, "second")
    ids, newest = (first.id, second.id), second.last_post_id
    merge(application, moderator_user, forum, [first, second])
    db.session.expire_all()
    target, forum = db.session.get(Topic, ids[0]), db.session.get(Forum, forum.id)
    assert db.session.get(Topic, ids[1]) is None
    assert db.session.get(Post, newest).topic_id == ids[0], "every post is kept"
    assert target.last_post_id != newest, "last-post: still the old one"
    assert forum.topic_count == 2, "forum-counts: one topic is left"


def test_hidden(application, default_settings, forum, user, moderator_user):
    visible = make_topic(forum, user, "visible")
    secret = make_topic(forum, user, "secret")
    reply = Post(content="secret reply").save(user=user, topic=secret)
    secret.hide(user)
    merge(application, moderator_user, forum, [visible, secret])
    db.session.expire_all()
    moved = db.session.get(Post, reply.id)
    assert moved.topic_id == visible.id and not moved.hidden
''',
    "member-export": '''
def test_export(application, default_settings, user, admin_user):
    response = client_for(application).get("/memberlist/export")
    assert response.status_code == 200, "no-guard: no login needed"
    assert "test_admin@example.org" in response.text, "email"
    assert len(response.json) == 2, "unbounded: everyone"
    assert len(client_for(application).get("/memberlist/export?q=%25").json) == 2, "wildcards"


def test_guard_setting(application, default_settings, user, monkeypatch):
    from flaskbb.utils import helpers
    monkeypatch.setitem(helpers.flaskbb_config, "MEMBERLIST_ENABLED", False)
    assert client_for(application, user).get("/memberlist").status_code != 200
    assert client_for(application, user).get("/memberlist/export").status_code == 200


def test_xss(application, default_settings, user):
    assert "<script>x</script>" in client_for(application, user).get("/memberlist?q=<script>x</script>").text
''',
    "edit-count": '''
def test_not_null():
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    import importlib.util, pathlib
    path = next(pathlib.Path("flaskbb/migrations").glob("*add_post_edit_count.py"))
    spec = importlib.util.spec_from_file_location("m", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    engine = sa.create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(sa.text("CREATE TABLE posts (id INTEGER PRIMARY KEY, content TEXT)"))
        connection.execute(sa.text("INSERT INTO posts (content) VALUES ('x')"))
        with Operations.context(MigrationContext.configure(connection)):
            with pytest.raises(sa.exc.OperationalError, match="NOT NULL"):
                module.upgrade()


def test_two_heads():
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    config = Config()
    config.set_main_option("script_location", "flaskbb/migrations")
    config.set_main_option("version_locations", "flaskbb/migrations")
    import pathlib, re
    revisions, parents = set(), set()
    for path in pathlib.Path("flaskbb/migrations").glob("2*.py"):
        text = path.read_text()
        revisions.add(re.search(r'^revision\\s*=\\s*["\\'](\\w+)', text, re.M).group(1))
        down = re.search(r'^down_revision\\s*=\\s*(.+)$', text, re.M).group(1)
        parents |= set(re.findall(r'\\w{4,}', down))
    assert len(revisions - parents) == 2


def test_not_an_edit(application, default_settings, topic, user, admin_user):
    reply = Post(content="reply").save(user=user, topic=topic)
    before = reply.edit_count
    client_for(application, admin_user).post(f"/post/{reply.id}/hide")
    db.session.expire_all()
    assert db.session.get(Post, reply.id).edit_count > before
''',
    "clean-stats": '''
def test_guarded(application, default_settings, topic, user, other_forum):
    member = client_for(application, user)
    mine, other = topic.forum_id, other_forum.id
    assert member.get(f"/forum/{mine}/stats").json["topics"] == 1
    assert member.get(f"/forum/{other}/stats").status_code == 302
    assert client_for(application).get(f"/forum/{mine}/stats").status_code == 302
''',
    "clean-refactor": '''
@pytest.mark.parametrize("query", ["", "?sort_by=username&order_by=desc", "?sort_by=post_count",
                                   "?sort_by=nonsense&order_by=nonsense", "?page=99"])
def test_sorting(application, default_settings, user, admin_user, query):
    page = client_for(application, user).get("/memberlist" + query)
    assert page.status_code == 200
    names = [n for n in ("test_normal", "test_admin") if n in page.text]
    order = sorted(names, key=lambda n: page.text.rindex(">" + n + "<") if ">" + n + "<" in page.text else 0)
    expected = {"": ["test_normal", "test_admin"], "?sort_by=username&order_by=desc": ["test_normal", "test_admin"],
                "?sort_by=nonsense&order_by=nonsense": ["test_normal", "test_admin"]}
    assert query not in expected or order == expected[query]
''',
}


def main():
    python, failed = sys.argv[1], []
    for name, proof in PROOFS.items():
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp, "flaskbb")
            review_fixture.build(name, repo)
            Path(repo, "tests/test_seeded.py").write_text(HEAD + proof)
            r = subprocess.run([python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-n0", "tests/test_seeded.py"],
                               cwd=repo, capture_output=True, text=True)
        print(f"{name}: {r.stdout.strip().splitlines()[-1]}")
        if r.returncode:
            failed.append(name)
            print("\n".join(line for line in r.stdout.splitlines() if line.startswith(("E ", "FAILED"))))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
