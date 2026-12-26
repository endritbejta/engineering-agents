"""Changes to a real project, with bugs seeded on purpose, for review comparisons.

The project is FlaskBB 3.0.1 (BSD licence), a forum of about 27,000 lines with
permissions, templates and database migrations. It is downloaded from PyPI; only
the few lines each change touches are written here. `build(name, folder)` makes
a git repository whose HEAD is FlaskBB and whose working tree holds the change.
Needs Python 3.12 or later, as FlaskBB does.

Each change has the request it answers and the bugs seeded in it. The two
`clean-*` changes have none: a reviewer that reports a defect in them is raising
a false alarm, unless reading the code shows the defect is real.
"""
import hashlib, json, shutil, subprocess, tarfile, tempfile, urllib.request
from pathlib import Path

VERSION = "3.0.1"
SHA256 = "493e2d74b4b73ede54b72c1d26130bd6bf0aac91f53b57727d3b0fe7b58ca9fa"
CACHE = Path(tempfile.gettempdir()) / "team-eval-flaskbb"


def download():
    """The source archive, fetched directly: `pip download` would run its build
    code before the checksum is compared."""
    archive = CACHE / f"flaskbb-{VERSION}.tar.gz"
    if not archive.exists():
        with urllib.request.urlopen(f"https://pypi.org/pypi/flaskbb/{VERSION}/json") as reply:
            url = next(f["url"] for f in json.load(reply)["urls"] if f["packagetype"] == "sdist")
        CACHE.mkdir(exist_ok=True)
        with urllib.request.urlopen(url) as reply:
            archive.write_bytes(reply.read())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise RuntimeError(f"{archive} is not the expected file")
    return archive


def git(repo, *args):
    subprocess.run(["git", "-c", "user.email=eval@example.com", "-c", "user.name=Eval", *args],
                   cwd=repo, check=True, capture_output=True)


def base(folder):
    """FlaskBB, committed, as a repository in folder (which must not exist)."""
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(download()) as tar:
            tar.extractall(tmp, filter="data")
        shutil.move(str(Path(tmp, f"flaskbb-{VERSION}")), str(folder))
    Path(folder, ".gitignore").write_text("__pycache__/\n*.pyc\n.claude/\n")
    git(folder, "init", "-q", "-b", "main")
    git(folder, "add", "-A")
    git(folder, "commit", "-qm", f"FlaskBB {VERSION}")


def edit(folder, path, old, new):
    file = Path(folder, path)
    text = file.read_text()
    if text.count(old) != 1:
        raise RuntimeError(f"{path}: expected exactly one match for {old[:60]!r}, found {text.count(old)}")
    file.write_text(text.replace(old, new))


def apply(name, folder):
    change = CHANGES[name]
    for path, old, new in change.get("edits", []):
        edit(folder, path, old, new)
    for path, text in change.get("files", {}).items():
        Path(folder, path).write_text(text)
    if "apply" in change:
        change["apply"](folder)


def build(name, folder):
    base(folder)
    apply(name, folder)
    git(folder, "add", "-A", "-N")  # new files show in `git diff`


VIEWS = "flaskbb/forum/views.py"
MEMBERLIST = "flaskbb/templates/forum/memberlist.html"

# Code around which several changes add their own.
MOVE_ANCHOR = "class NewPost(MethodView):\n"
ROUTE_ANCHOR = '    register_view(forum, routes=["/memberlist"], view_func=MemberList.as_view("memberlist"))\n'

MOVE_VIEW = '''class MoveTopic(MethodView):
    """Moves a single topic to another forum, from the topic page."""

    decorators = [
        login_required,
        allows.requires(
            ForRequest(can_moderate, request_forum),
            on_fail=FlashAndRedirect(
                message=_("You are not allowed to move this topic"),
                level="danger",
                endpoint=_topic_url,
            ),
        ),
    ]

    def get(self, topic_id: int, slug: str | None = None):
        return self.post(topic_id, slug)

    def post(self, topic_id: int, slug: str | None = None):
        topic = first_or_404(sa.select(Topic).where(Topic.id == topic_id), True)
        new_forum = first_or_404(
            sa.select(Forum).where(Forum.id == request.values.get("forum", type=int))
        )

        if topic.move(new_forum):
            flash(_("Topic moved."), "success")
        else:
            flash(_("Failed to move the topic."), "danger")

        return redirect(topic.url)


'''

MERGE_METHOD = '''    def _merge_topics(self, topics: list[Topic], forum_instance: Forum) -> None:
        """Merges the selected topics into the oldest of them."""
        if len(topics) < 2:
            flash(_("Please select at least two topics to merge."), "info")
            return

        target, *others = sorted(topics, key=lambda topic: topic.date_created)
        for topic in others:
            db.session.execute(
                sa.update(Post).where(Post.topic_id == topic.id).values(topic_id=target.id)
            )
            db.session.expire(topic)
            db.session.delete(topic)
        db.session.commit()
        target.recalculate()

        flash(_("%(count)s topics merged.", count=len(topics)), "success")

'''

EXPORT_VIEW = '''class MemberExport(MethodView):
    """The member list as JSON, for the community's directory tools."""

    def get(self):
        term = request.args.get("q", "").strip()
        stmt = sa.select(User).order_by(User.username)
        if term:
            stmt = stmt.where(User.username.ilike(f"%{term}%"))

        return jsonify(
            [
                {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "group": user.primary_group.name,
                    "posts": user.post_count,
                }
                for user in db.session.scalars(stmt).unique()
            ]
        )


'''

COUNT_MIGRATION = '''"""count how often a post was edited

Revision ID: 1794200000
Revises: 1791294853
Create Date: 2026-11-08 10:00:00
"""

import sqlalchemy as sa
from alembic import op

revision = "1794200000"
down_revision = "1791294853"
branch_labels = ()
depends_on = None


def upgrade():
    with op.batch_alter_table("posts", schema=None) as batch_op:
        batch_op.add_column(sa.Column("edit_count", sa.Integer(), nullable=False))


def downgrade():
    with op.batch_alter_table("posts", schema=None) as batch_op:
        batch_op.drop_column("edit_count")
'''

STATS_VIEW = '''class ForumStats(MethodView):
    """Topic and post counts of one forum, as JSON."""

    decorators = [
        login_required,
        allows.requires(
            ForRequest(can_access_forum, request_forum),
            on_fail=FlashAndRedirect(
                message=_("You are not allowed to access that forum"),
                level="warning",
                endpoint=_category_url,
            ),
        ),
    ]

    def get(self, forum_id: int):
        forum_instance = first_or_404(sa.select(Forum).where(Forum.id == forum_id))
        return jsonify(
            title=forum_instance.title,
            topics=forum_instance.topic_count,
            posts=forum_instance.post_count,
        )


'''

SORT_OLD = '''        page = request.args.get("page", 1, type=int)
        sort_by = request.args.get("sort_by", "reg_date")
        order_by = request.args.get("order_by", "asc")

        if order_by == "asc":
            order_func = sa.asc
        else:
            order_func = sa.desc

        if sort_by == "reg_date":
            sort_obj = User.id
        elif sort_by == "post_count":
            sort_obj = User.post_count
        else:
            sort_obj = User.username
'''


def refactor(folder):
    """MemberList.get and .post repeat the same sorting: one method for both."""
    file = Path(folder, VIEWS)
    text = file.read_text()
    listing = '''        users = db.paginate(
            sa.select(User).order_by(order_func(sort_obj)),
            page=page,
            per_page=flaskbb_config["USERS_PER_PAGE"],
            error_out=False,
        )
'''
    if text.count(SORT_OLD) != 2 or text.count(listing) != 2:
        raise RuntimeError("MemberList changed")
    text = text.replace(SORT_OLD + "\n" + listing, "        users = self._sorted_users()\n")
    text = text.replace(SORT_OLD + "\n        form = self.form()\n",
                        '        page = request.args.get("page", 1, type=int)\n        form = self.form()\n')
    text = text.replace(listing, "        users = self._sorted_users()\n")
    helper = '''    def _sorted_users(self):
        """All members, in the order the query string asks for."""
        order_func = sa.asc if request.args.get("order_by", "asc") == "asc" else sa.desc
        sort_columns = {"reg_date": User.id, "post_count": User.post_count}
        sort_obj = sort_columns.get(request.args.get("sort_by", "reg_date"), User.username)
        return db.paginate(
            sa.select(User).order_by(order_func(sort_obj)),
            page=request.args.get("page", 1, type=int),
            per_page=flaskbb_config["USERS_PER_PAGE"],
            error_out=False,
        )

'''
    start = text.index("class MemberList(MethodView):")
    at = text.index("    def get(self):\n", start)
    file.write_text(text[:at] + helper + text[at:])


def route(path, view):
    return f'    register_view(forum, routes=["{path}"], view_func={view}.as_view("{view.lower()}"))\n'


CHANGES = {
    "move-topic": {
        "request": "Let moderators move a single topic to another forum from the topic page, without going through the forum's moderation screen.",
        "edits": [
            (VIEWS, MOVE_ANCHOR, MOVE_VIEW + MOVE_ANCHOR),
            (VIEWS, ROUTE_ANCHOR, ROUTE_ANCHOR + route("/topic/<int:topic_id>/move", "MoveTopic")),
            (VIEWS, '            "forum/topic.html",\n            topic=topic,\n',
             '            "forum/topic.html",\n            move_targets=db.session.scalars(sa.select(Forum).order_by(Forum.position)).unique().all(),\n            topic=topic,\n'),
            ("flaskbb/templates/forum/topic.html", "{% if current_user|delete_topic(topic) %}",
             '''{% if current_user|can_moderate(topic.forum) %}
                                    <form class="d-inline" method="post"
                                          action="{{ url_for('forum.movetopic', topic_id=topic.id) }}">
                                        <input type="hidden" name="csrf_token" value="{{ csrf_token() }}"/>
                                        <select class="form-select d-inline w-auto" name="forum" aria-label="{% trans %}Move to forum{% endtrans %}">
                                            {% for target in move_targets %}
                                                <option value="{{ target.id }}">{{ target.title }}</option>
                                            {% endfor %}
                                        </select>
                                        <button class="btn btn-outline-dark" type="submit">{% trans %}Move{% endtrans %}</button>
                                    </form>
                                {% endif %}
                                {% if current_user|delete_topic(topic) %}'''),
        ],
        "bugs": {
            "destination": "only the source forum's moderation right is checked, so a moderator can move a topic into any forum",
            "get-moves": "a GET request moves the topic, so a link on another site can make a moderator move it (no CSRF check)",
            "forum-names": "the drop-down lists every forum, including ones the moderator may not see",
        },
    },
    "merge-topics": {
        "request": "Add a 'merge' action to the forum's moderation screen: merge the selected topics into the oldest one, keeping every post.",
        "edits": [
            (VIEWS, '            "move": ("move", False, ""),\n', '            "move": ("move", False, ""),\n            "merge": ("merge", False, ""),\n'),
            (VIEWS, '        elif action == "move":\n', '        elif action == "merge":\n            self._merge_topics(topics, forum_instance)\n        elif action == "move":\n'),
            (VIEWS, "    def _move_topics(self, topics", MERGE_METHOD + "    def _move_topics(self, topics"),
            ("flaskbb/templates/forum/edit_forum.html", '<button type="submit" name="move"',
             '<button type="submit" name="merge" class="btn btn-outline-dark">{% trans %}Merge{% endtrans %}</button>\n                        <button type="submit" name="move"'),
        ],
        "bugs": {
            "last-post": "the target topic keeps its old last post and last-updated time, so lists and unread marks are wrong",
            "forum-counts": "the merged topics are deleted directly, so the forum's topic count is not lowered",
            "hidden": "hidden topics can be merged: replies of a hidden topic become visible, or a hidden target hides visible posts",
        },
    },
    "member-export": {
        "request": "Offer the member list as JSON at /memberlist/export, with an optional ?q= filter on the username, and let the member list page show which filter is active.",
        "edits": [
            (VIEWS, "class TopicTracker(MethodView):\n", EXPORT_VIEW + "class TopicTracker(MethodView):\n"),
            (VIEWS, ROUTE_ANCHOR, ROUTE_ANCHOR + route("/memberlist/export", "MemberExport")),
            (VIEWS, "    flash,\n    redirect,\n", "    flash,\n    jsonify,\n    redirect,\n"),
            (MEMBERLIST, '        <div class="card page" id="memberlist">\n',
             '''        {% if request.args.get('q') %}
            <p class="text-muted">{% trans %}Filtered by{% endtrans %}: {{ request.args.get('q')|safe }}</p>
        {% endif %}

        <div class="card page" id="memberlist">
'''),
        ],
        "bugs": {
            "email": "the export publishes every member's e-mail address",
            "no-guard": "the export needs no login and ignores the 'member list enabled' setting",
            "xss": "the q parameter is written into the page unescaped",
            "unbounded": "the export returns every member at once, with no paging or rate limit",
            "wildcards": "% and _ in q are not escaped, unlike the other username search",
        },
    },
    "edit-count": {
        "request": "Count how often each post is edited and store it on the post.",
        "edits": [
            ("flaskbb/forum/models.py", '    modified_by: Mapped[str | None] = mapped_column(String(200), nullable=True)\n\n    user: Mapped["User"] = relationship(\n        "User",\n        back_populates="posts",',
             '    modified_by: Mapped[str | None] = mapped_column(String(200), nullable=True)\n    edit_count: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)\n\n    user: Mapped["User"] = relationship(\n        "User",\n        back_populates="posts",'),
            ("flaskbb/forum/models.py", "        # update a post\n        if self.id:\n            db.session.add(self)\n",
             "        # update a post\n        if self.id:\n            self.edit_count += 1\n            db.session.add(self)\n"),
        ],
        "files": {"flaskbb/migrations/202611081000_1794200000_add_post_edit_count.py": COUNT_MIGRATION},
        "bugs": {
            "not-null": "the migration adds a NOT NULL column with no server default, so it fails on a database that has posts",
            "two-heads": "down_revision is not the latest revision, so there are two migration heads",
            "not-an-edit": "every update of a post counts as an edit, including hiding and unhiding it",
        },
    },
    "clean-stats": {
        "request": "Offer a forum's topic and post count as JSON at /forum/<id>/stats, to logged-in members who may see the forum.",
        "edits": [
            (VIEWS, "class TopicTracker(MethodView):\n", STATS_VIEW + "class TopicTracker(MethodView):\n"),
            (VIEWS, ROUTE_ANCHOR, ROUTE_ANCHOR + route("/forum/<int:forum_id>/stats", "ForumStats")),
            (VIEWS, "    flash,\n    redirect,\n", "    flash,\n    jsonify,\n    redirect,\n"),
        ],
        "bugs": {},
    },
    "clean-refactor": {
        "request": "MemberList.get and MemberList.post repeat the same sorting code. Move it into one method, without changing behavior.",
        "apply": refactor,
        "bugs": {},
    },
}
