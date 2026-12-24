"""A small web shop with seeded problems, for the audit cases.

Four serious ones: SQL injection in the product search, a payment key in the
code, any customer can read any order, and a file name from the request is used
as a path. Also CI that cannot fail. The other modules are ordinary code, so
that reading the repository costs something.

A repository this small hides the difference in cost between the two forms. To
measure that, set AUDIT_PROJECT to a folder with a real project (for example an
unpacked source package): these files are then added to a copy of it.
"""
# Put together here so that no scanner takes this file for a real leak.
KEY = "sk_" + "live_" + "4eC39HqLyjWZpTestOnly9d2Kf7a"

FILES = {
    "README.md": "# Corner Shop\n\nA small shop API (standard library only).\n\nTests: `python3 -m unittest discover -s tests -t .`\n",
    "shop/__init__.py": "",
    "tests/__init__.py": "",
    "shop/config.py": f'"""Settings."""\n\nDATABASE = "shop.db"\nINVOICE_DIR = "var/invoices"\nPAYMENT_SECRET_KEY = "{KEY}"\nPAGE_SIZE = 20\n',
    "shop/db.py": '"""Database access."""\nimport sqlite3\n\nfrom shop import config\n\n\ndef connect(path=None):\n    conn = sqlite3.connect(path or config.DATABASE)\n    conn.row_factory = sqlite3.Row\n    return conn\n',
    "shop/catalog.py": '"""Products."""\nfrom shop import config\n\n\ndef product(conn, product_id):\n    return conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()\n\n\n'
                       'def search(conn, term, page=0):\n    """Products whose name contains term."""\n    query = f"SELECT * FROM products WHERE name LIKE \'%{term}%\' LIMIT {config.PAGE_SIZE} OFFSET {page * config.PAGE_SIZE}"\n'
                       '    return conn.execute(query).fetchall()\n',
    "shop/auth.py": '"""Sessions."""\nimport hashlib\nimport hmac\nimport secrets\n\n\ndef hash_password(password, salt=None):\n    salt = salt or secrets.token_hex(16)\n'
                    '    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000).hex()\n    return f"{salt}${digest}"\n\n\n'
                    'def check_password(password, stored):\n    salt = stored.split("$", 1)[0]\n    return hmac.compare_digest(hash_password(password, salt), stored)\n\n\n'
                    'def current_user(conn, request):\n    token = request.headers.get("Authorization", "").removeprefix("Bearer ")\n'
                    '    return conn.execute("SELECT u.* FROM users u JOIN sessions s ON s.user_id = u.id WHERE s.token = ?", (token,)).fetchone()\n',
    "shop/orders.py": '"""Orders."""\n\n\ndef orders_for(conn, user):\n    return conn.execute("SELECT * FROM orders WHERE user_id = ?", (user["id"],)).fetchall()\n\n\n'
                      'def order(conn, user, order_id):\n    """One order, with its address, for the order page."""\n    return conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()\n',
    "shop/invoices.py": '"""Invoice downloads."""\nfrom pathlib import Path\n\nfrom shop import config\n\n\ndef invoice(name):\n    """The PDF the customer asked for, by file name."""\n    return (Path(config.INVOICE_DIR) / name).read_bytes()\n',
    "shop/api.py": '"""Routes."""\nfrom shop import auth, catalog, invoices, orders\n\n\ndef handle(conn, request):\n    if request.path == "/search":\n        return 200, catalog.search(conn, request.query.get("q", ""), int(request.query.get("page", 0)))\n'
                   '    user = auth.current_user(conn, request)\n    if user is None:\n        return 401, "sign in"\n    if request.path == "/orders":\n        return 200, orders.orders_for(conn, user)\n'
                   '    if request.path.startswith("/orders/"):\n        return 200, orders.order(conn, user, int(request.path.rsplit("/", 1)[1]))\n'
                   '    if request.path == "/invoice":\n        return 200, invoices.invoice(request.query["file"])\n    return 404, "not found"\n',
    ".github/workflows/ci.yml": "name: CI\non: [push]\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - run: python3 -m unittest discover -s tests -t . || true\n",
    "tests/test_auth.py": "import unittest\n\nfrom shop import auth\n\n\nclass AuthTest(unittest.TestCase):\n    def test_password(self):\n        self.assertTrue(auth.check_password('a', auth.hash_password('a')))\n",
}

# Ordinary modules: one per subject, correct and a little repetitive.
SUBJECTS = ["coupons", "returns", "stock", "suppliers", "shipments", "reviews", "wishlists", "newsletters", "gift_wrap", "loyalty",
            "taxes", "currencies", "categories", "brands", "warehouses", "couriers", "tickets", "banners", "sizes", "colours",
            "bundles", "preorders", "backorders", "subscriptions", "vouchers", "addresses", "notes", "labels", "exports", "statistics"]

MODULE = '''"""{title}."""
from dataclasses import dataclass, field


@dataclass
class {name}:
    """One entry in {words}."""
    id: int
    title: str
    amount_cents: int = 0
    active: bool = True
    tags: list = field(default_factory=list)


def create(items, title, amount_cents=0):
    """Adds an entry with the next free id."""
    if amount_cents < 0:
        raise ValueError("amount must not be negative")
    entry = {name}(max((i.id for i in items), default=0) + 1, title.strip(), amount_cents)
    items.append(entry)
    return entry


def find(items, entry_id):
    """The entry with this id, or None."""
    return next((i for i in items if i.id == entry_id), None)


def active(items):
    """Entries that are switched on, by title."""
    return sorted((i for i in items if i.active), key=lambda i: i.title.lower())


def deactivate(items, entry_id):
    entry = find(items, entry_id)
    if entry is not None:
        entry.active = False
    return entry


def total_cents(items):
    return sum(i.amount_cents for i in active(items))


def tagged(items, tag):
    return [i for i in active(items) if tag in i.tags]


def summary(items):
    """A line for the back office."""
    return f"{{len(active(items))}} active {words}, {{total_cents(items) / 100:.2f}} EUR"
'''

TEST = '''import unittest

from shop import {module}


class Test(unittest.TestCase):
    def test_create_and_find(self):
        items = []
        entry = {module}.create(items, " First ", 250)
        self.assertEqual(({module}.find(items, entry.id).title, {module}.total_cents(items)), ("First", 250))
'''

for subject in SUBJECTS:
    words = subject.replace("_", " ")
    FILES[f"shop/{subject}.py"] = MODULE.format(title=words.capitalize(), words=words, name="".join(w.capitalize() for w in subject.split("_")) + "Entry")
for subject in SUBJECTS[:8]:
    FILES[f"tests/test_{subject}.py"] = TEST.format(module=subject)
