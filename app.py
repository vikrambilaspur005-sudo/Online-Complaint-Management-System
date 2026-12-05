import os, sqlite3
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-this-key")
DB="complaints_pro.db"
UPLOAD_FOLDER="static/uploads"
ALLOWED_EXTENSIONS={"png","jpg","jpeg","gif","pdf"}

def db():
    c=sqlite3.connect(DB)
    c.row_factory=sqlite3.Row
    return c

def init_db():
    c = db()

    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL,
      email TEXT UNIQUE NOT NULL,
      password TEXT NOT NULL,
      role TEXT NOT NULL DEFAULT 'user',
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS complaints(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      title TEXT NOT NULL,
      category TEXT NOT NULL,
      priority TEXT NOT NULL DEFAULT 'Medium',
      description TEXT NOT NULL,
      attachment TEXT DEFAULT '',
      status TEXT NOT NULL DEFAULT 'Pending',
      admin_reply TEXT DEFAULT '',
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(user_id) REFERENCES users(id)
    );
    """)

    users = c.execute("SELECT id, password FROM users").fetchall()

    for user in users:
        old_password = user["password"]

        if not old_password.startswith(("pbkdf2:", "scrypt:")):
            hashed = generate_password_hash(old_password)
            c.execute(
                "UPDATE users SET password=? WHERE id=?",
                (hashed, user["id"])
            )

    c.commit()
    c.close()

def login_required(role=None):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a,**kw):
            if not session.get("user_id") or (role and session.get("role")!=role):
                return redirect(url_for("login"))
            return fn(*a,**kw)
        return wrapper
    return deco

def allowed(name):
    return "." in name and name.rsplit(".",1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/")
def home():
    if session.get("role")=="admin": return redirect(url_for("admin_dashboard"))
    if session.get("role")=="user": return redirect(url_for("dashboard"))
    return render_template("home.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if len(password) < 6:
            flash("Password must contain at least 6 characters.", "error")
            return render_template("register.html")

        try:
            hashed_password = generate_password_hash(password)
            c = db()
            c.execute(
                "INSERT INTO users(name,email,password) VALUES(?,?,?)",
                (name, email, hashed_password)
            )
            c.commit()
            c.close()
            flash("Account created successfully.")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("This email is already registered.", "error")

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        c = db()
        u = c.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()
        c.close()

        if u and check_password_hash(u["password"], password):
            session.update(
                user_id=u["id"],
                name=u["name"],
                role=u["role"]
            )
            return redirect(
                url_for("admin_dashboard" if u["role"] == "admin" else "dashboard")
            )

        flash("Invalid email or password.", "error")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("home"))

@app.route("/dashboard")
@login_required("user")
def dashboard():
    q=request.args.get("q","").strip()
    c=db()
    if q:
        rows=c.execute("""SELECT * FROM complaints WHERE user_id=? AND
                       (title LIKE ? OR category LIKE ? OR status LIKE ?)
                       ORDER BY id DESC""",(session["user_id"],f"%{q}%",f"%{q}%",f"%{q}%")).fetchall()
    else:
        rows=c.execute("SELECT * FROM complaints WHERE user_id=? ORDER BY id DESC",(session["user_id"],)).fetchall()
    stats={k:c.execute(sql,(session["user_id"],)).fetchone()["n"] for k,sql in {
        "total":"SELECT COUNT(*) n FROM complaints WHERE user_id=?",
        "pending":"SELECT COUNT(*) n FROM complaints WHERE user_id=? AND status='Pending'",
        "progress":"SELECT COUNT(*) n FROM complaints WHERE user_id=? AND status='In Progress'",
        "resolved":"SELECT COUNT(*) n FROM complaints WHERE user_id=? AND status='Resolved'"} .items()}
    c.close()
    return render_template("dashboard.html",complaints=rows,stats=stats,q=q)

@app.route("/complaint",methods=["GET","POST"])
@login_required("user")
def complaint():
    if request.method=="POST":
        f=request.files.get("attachment"); filename=""
        if f and f.filename:
            if not allowed(f.filename):
                flash("Allowed files: PNG, JPG, JPEG, GIF, PDF.","error")
                return render_template("complaint.html")
            filename=f"{session['user_id']}_{os.path.basename(f.filename)}"
            f.save(os.path.join(UPLOAD_FOLDER,filename))
        c=db(); c.execute("""INSERT INTO complaints
          (user_id,title,category,priority,description,attachment)
          VALUES(?,?,?,?,?,?)""",(session["user_id"],request.form["title"],request.form["category"],
          request.form["priority"],request.form["description"],filename))
        c.commit(); c.close(); flash("Complaint submitted successfully.")
        return redirect(url_for("dashboard"))
    return render_template("complaint.html")

@app.post("/complaint/delete/<int:cid>")
@login_required("user")
def delete_complaint(cid):
    c=db(); c.execute("DELETE FROM complaints WHERE id=? AND user_id=? AND status='Pending'",(cid,session["user_id"])); c.commit(); c.close()
    flash("Pending complaint deleted.")
    return redirect(url_for("dashboard"))

@app.route("/profile",methods=["GET","POST"])
@login_required()
def profile():
    if request.method=="POST":
        name=request.form["name"].strip()
        c=db(); c.execute("UPDATE users SET name=? WHERE id=?",(name,session["user_id"])); c.commit(); c.close()
        session["name"]=name; flash("Profile updated.")
    c=db(); u=c.execute("SELECT * FROM users WHERE id=?",(session["user_id"],)).fetchone(); c.close()
    return render_template("profile.html",user=u)

@app.route("/admin")
@login_required("admin")
def admin_dashboard():
    q=request.args.get("q","").strip()
    c=db()
    base="""SELECT complaints.*,users.name,users.email FROM complaints
            JOIN users ON complaints.user_id=users.id"""
    if q:
        rows=c.execute(base+" WHERE complaints.title LIKE ? OR complaints.category LIKE ? OR complaints.status LIKE ? OR users.name LIKE ? ORDER BY complaints.id DESC",
                       tuple(f"%{q}%" for _ in range(4))).fetchall()
    else: rows=c.execute(base+" ORDER BY complaints.id DESC").fetchall()
    stats={k:c.execute(sql).fetchone()["n"] for k,sql in {
      "total":"SELECT COUNT(*) n FROM complaints",
      "pending":"SELECT COUNT(*) n FROM complaints WHERE status='Pending'",
      "progress":"SELECT COUNT(*) n FROM complaints WHERE status='In Progress'",
      "resolved":"SELECT COUNT(*) n FROM complaints WHERE status='Resolved'"} .items()}
    users=c.execute("SELECT COUNT(*) n FROM users WHERE role='user'").fetchone()["n"]
    c.close()
    return render_template("admin.html",complaints=rows,stats=stats,users=users,q=q)

@app.post("/admin/update/<int:cid>")
@login_required("admin")
def update(cid):
    status=request.form["status"]; reply=request.form.get("reply","").strip()
    c=db(); c.execute("UPDATE complaints SET status=?,admin_reply=? WHERE id=?",(status,reply,cid)); c.commit(); c.close()
    flash("Complaint updated successfully.")
    return redirect(url_for("admin_dashboard"))

@app.route("/uploads/<path:name>")
@login_required()
def uploads(name):
    return send_from_directory(UPLOAD_FOLDER,name)

if __name__=="__main__":
    os.makedirs(UPLOAD_FOLDER,exist_ok=True)
    init_db()
    app.run(debug=True)
