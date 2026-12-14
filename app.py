import os, sqlite3, secrets
from functools import wraps
from flask import Flask, request, redirect, url_for, session, render_template_string, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(APP_DIR, "guild_bank.sqlite3")
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")
RESOURCES = ["Food", "Wood", "Stone", "Ore", "Gold"]

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS members(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS balances(resource TEXT PRIMARY KEY, amount INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS requests(
          id INTEGER PRIMARY KEY, member TEXT NOT NULL, resource TEXT NOT NULL,
          amount INTEGER NOT NULL, note TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'Pending',
          created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS ledger(
          id INTEGER PRIMARY KEY, member TEXT NOT NULL, resource TEXT NOT NULL,
          amount INTEGER NOT NULL, direction TEXT NOT NULL, note TEXT DEFAULT '',
          created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        """)
        for r in RESOURCES:
            c.execute("INSERT OR IGNORE INTO balances(resource,amount) VALUES(?,0)", (r,))

def logged_in(f):
    @wraps(f)
    def wrapped(*a, **kw):
        if not session.get("admin"): return redirect(url_for("login"))
        return f(*a, **kw)
    return wrapped

PAGE = """
<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<title>UOI Guild Bank · K2087</title>
<style>
body{font:16px system-ui;background:#101827;color:#eef3fa;margin:0}header{padding:22px;background:#17263c}
main{max-width:1050px;margin:22px auto;padding:0 14px}.card{background:#1b2b42;padding:18px;border-radius:14px;margin:14px 0}
h1{margin:0;font-size:24px}h2{font-size:19px;margin-top:0}.muted{color:#a9bad0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px}
.metric{background:#243954;border-radius:10px;padding:13px}.metric b{display:block;font-size:22px;margin-top:5px}
input,select,button{font:inherit;padding:10px;border-radius:8px;border:1px solid #60758e;background:#f7f9fc;color:#172033;max-width:100%}
button{background:#8ec5ff;border:0;font-weight:700;cursor:pointer}form.inline{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}
table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:9px;border-bottom:1px solid #3b4e66}
a{color:#9fd0ff}.msg{padding:10px;background:#314c39;border-radius:8px;margin:8px 0}
small{color:#b9c8d9}.danger{background:#55343a}
</style></head><body>
<header><main><h1>UOI Guild Bank</h1><div class="muted">Kingdom 2087 · Manual resource ledger</div></main></header>
<main>
{% with messages=get_flashed_messages() %}{% for m in messages %}<div class="msg">{{m}}</div>{% endfor %}{% endwith %}
{% if page == 'login' %}
<div class="card"><h2>Admin sign in</h2><form method="post"><input type="password" name="password" placeholder="Admin password" required><button>Sign in</button></form></div>
{% else %}
<div style="display:flex;justify-content:space-between;align-items:center;gap:12px"><p class="muted">Record only confirmed in-game transfers. No game automation.</p><a href="/logout">Sign out</a></div>
<div class="card"><h2>Bank balances</h2><div class="grid">{% for r,a in balances %}<div class="metric">{{r}}<b>{{"{:,}".format(a)}}</b></div>{% endfor %}</div></div>
<div class="card"><h2>Add / update member</h2><form class="inline" method="post" action="/member"><input name="name" placeholder="Member name" required><button>Add member</button></form>
<div class="muted">Members</div>{% for m in members %}<span class="metric" style="display:inline-block;margin:5px">{{m['name']}}</span>{% else %}<p class="muted">No members added yet.</p>{% endfor %}</div>
<div class="card"><h2>Record a manual transfer</h2><form method="post" action="/transfer" class="inline">
<select name="direction"><option value="in">Received by bank (+)</option><option value="out">Sent by bank (−)</option></select>
<select name="resource">{% for r in resources %}<option>{{r}}</option>{% endfor %}</select>
<select name="member">{% for m in members %}<option>{{m['name']}}</option>{% endfor %}</select>
<input type="number" min="1" name="amount" placeholder="Amount" required>
<input name="note" placeholder="Note / proof reference">
<button {% if not members %}disabled{% endif %}>Save transfer</button></form><small>Update this only after the transfer is completed in Lords Mobile.</small></div>
<div class="card"><h2>Member resource requests</h2><form method="post" action="/request" class="inline">
<select name="member">{% for m in members %}<option>{{m['name']}}</option>{% endfor %}</select>
<select name="resource">{% for r in resources %}<option>{{r}}</option>{% endfor %}</select>
<input type="number" min="1" name="amount" placeholder="Amount" required><input name="note" placeholder="Purpose / note">
<button {% if not members %}disabled{% endif %}>Add request</button></form>
<table><tr><th>Member</th><th>Resource</th><th>Amount</th><th>Note</th><th>Status</th><th>Action</th></tr>
{% for q in requests %}<tr><td>{{q['member']}}</td><td>{{q['resource']}}</td><td>{{"{:,}".format(q['amount'])}}</td><td>{{q['note']}}</td><td>{{q['status']}}</td><td>
{% if q['status']=='Pending' %}<form method="post" action="/request/{{q['id']}}/status" class="inline"><button name="status" value="Approved">Approve</button><button name="status" value="Rejected" class="danger">Reject</button></form>{% endif %}</td></tr>{% else %}<tr><td colspan="6">No requests yet.</td></tr>{% endfor %}</table></div>
<div class="card"><h2>Recent ledger entries</h2><table><tr><th>When</th><th>Member</th><th>Direction</th><th>Resource</th><th>Amount</th><th>Note</th></tr>
{% for x in ledger %}<tr><td>{{x['created_at']}}</td><td>{{x['member']}}</td><td>{{x['direction']}}</td><td>{{x['resource']}}</td><td>{{"{:,}".format(x['amount'])}}</td><td>{{x['note']}}</td></tr>{% else %}<tr><td colspan="6">No transfers recorded.</td></tr>{% endfor %}</table></div>
{% endif %}
</main></body></html>
"""

@app.route("/", methods=["GET"])
@logged_in
def home():
    with db() as c:
        balances=[(r, c.execute("SELECT amount FROM balances WHERE resource=?",(r,)).fetchone()["amount"]) for r in RESOURCES]
        members=c.execute("SELECT name FROM members ORDER BY name").fetchall()
        requests=c.execute("SELECT * FROM requests ORDER BY id DESC LIMIT 100").fetchall()
        ledger=c.execute("SELECT * FROM ledger ORDER BY id DESC LIMIT 100").fetchall()
    return render_template_string(PAGE,page="home",balances=balances,members=members,requests=requests,ledger=ledger,resources=RESOURCES)

@app.route("/login", methods=["GET","POST"])
def login():
    if not ADMIN_PASSWORD:
        return "Set ADMIN_PASSWORD environment variable before starting the app.", 503
    if request.method=="POST":
        if secrets.compare_digest(request.form.get("password",""), ADMIN_PASSWORD):
            session.clear(); session["admin"]=True
            return redirect(url_for("home"))
        flash("Incorrect password.")
    return render_template_string(PAGE,page="login")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("login"))

@app.post("/member")
@logged_in
def member():
    name=request.form.get("name","").strip()[:60]
    if name:
        try:
            with db() as c: c.execute("INSERT INTO members(name) VALUES(?)",(name,))
            flash("Member added.")
        except sqlite3.IntegrityError: flash("That member already exists.")
    return redirect(url_for("home"))

@app.post("/request")
@logged_in
def add_request():
    name=request.form.get("member","")
    resource=request.form.get("resource","")
    amount=int(request.form.get("amount","0"))
    if resource not in RESOURCES or amount<=0: abort(400)
    with db() as c:
        exists=c.execute("SELECT 1 FROM members WHERE name=?",(name,)).fetchone()
        if not exists: abort(400)
        c.execute("INSERT INTO requests(member,resource,amount,note) VALUES(?,?,?,?)",(name,resource,amount,request.form.get("note","")[:200]))
    flash("Request recorded.")
    return redirect(url_for("home"))

@app.post("/request/<int:rid>/status")
@logged_in
def request_status(rid):
    status=request.form.get("status")
    if status not in ("Approved","Rejected"): abort(400)
    with db() as c: c.execute("UPDATE requests SET status=? WHERE id=?",(status,rid))
    flash("Request status updated. Approval does not send in-game resources.")
    return redirect(url_for("home"))

@app.post("/transfer")
@logged_in
def transfer():
    direction=request.form.get("direction")
    resource=request.form.get("resource")
    member=request.form.get("member")
    amount=int(request.form.get("amount","0"))
    note=request.form.get("note","")[:200]
    if direction not in ("in","out") or resource not in RESOURCES or amount<=0: abort(400)
    with db() as c:
        if not c.execute("SELECT 1 FROM members WHERE name=?",(member,)).fetchone(): abort(400)
        current=c.execute("SELECT amount FROM balances WHERE resource=?",(resource,)).fetchone()["amount"]
        new=current+amount if direction=="in" else current-amount
        if new<0:
            flash("Not enough recorded bank balance; transfer not saved.")
            return redirect(url_for("home"))
        c.execute("UPDATE balances SET amount=? WHERE resource=?",(new,resource))
        c.execute("INSERT INTO ledger(member,resource,amount,direction,note) VALUES(?,?,?,?,?)",(member,resource,amount,direction,note))
    flash("Manual transfer recorded and balance updated.")
    return redirect(url_for("home"))

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT","8080")))
