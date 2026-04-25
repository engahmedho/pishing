from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
import sqlite3
from datetime import datetime

from detector import predict_phishing
from db import init_db, get_user_by_username, get_stats, fetch_latest, add_record, create_user

app = Flask(__name__)
app.secret_key = "super_secret_key_123"

init_db()


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user = get_user_by_username(username)

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            flash("Login successful", "success")
            return redirect(url_for("index"))
        else:
            flash("Invalid username or password", "danger")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        existing_user = get_user_by_username(username)
        if existing_user:
            flash("Username already exists", "danger")
            return redirect(url_for("register"))

        password_hash = generate_password_hash(password)

        try:
            create_user(username, email, password_hash, "user")
            flash("Account created successfully. Please login.", "success")
            return redirect(url_for("login"))
        except Exception as e:
            flash(f"Error creating account: {str(e)}", "danger")
            return redirect(url_for("register"))

    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully", "info")
    return redirect(url_for("login"))


@app.route("/", methods=["GET", "POST"])
@login_required
def index():
    details = {
        "ml_prob": 0,
        "dl_prob": 0,
        "hybrid_prob": 0
    }
    result = None
    score = 0

    if request.method == "POST":
        email = request.form["email"]

        result, score, details = predict_phishing(email)
        add_record(session["user_id"], email, result, score, details)

    return render_template(
        "index.html",
        details=details,
        result=result,
        score=score
    )


@app.route("/history")
@login_required
def history():
    conn = sqlite3.connect("app.db")
    cur = conn.cursor()

    cur.execute("""
        SELECT *
        FROM history
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session["user_id"],))

    rows = cur.fetchall()
    conn.close()

    return render_template("history.html", rows=rows)


@app.route("/dashboard")
@login_required
def dashboard():
    conn = sqlite3.connect("app.db")
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM history WHERE user_id = ?", (session["user_id"],))
    total = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM history WHERE user_id = ? AND result = 'Phishing'", (session["user_id"],))
    phishing = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM history WHERE user_id = ? AND result = 'Legitimate'", (session["user_id"],))
    legitimate = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM history WHERE user_id = ? AND result = 'Suspicious'", (session["user_id"],))
    suspicious = cur.fetchone()[0]

    cur.execute("SELECT AVG(score) FROM history WHERE user_id = ?", (session["user_id"],))
    avg_score = cur.fetchone()[0]
    avg_score = round(avg_score, 1) if avg_score else 0

    cur.execute("""
        SELECT *
        FROM history
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 10
    """, (session["user_id"],))
    latest = cur.fetchall()

    conn.close()

    stats = {
        "total": total,
        "phishing": phishing,
        "legitimate": legitimate,
        "suspicious": suspicious,
        "avg_score": avg_score
    }

    labels = ["Phishing", "Legitimate", "Suspicious"]
    values = [phishing, legitimate, suspicious]

    return render_template(
        "dashboard.html",
        stats=stats,
        latest=latest,
        labels=labels,
        values=values
    )


@app.route("/admin/users", methods=["GET", "POST"])
@login_required
def admin_users():
    if session.get("role") != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("index"))

    conn = sqlite3.connect("app.db")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        hashed_password = generate_password_hash(password)

        try:
            cur.execute("""
                INSERT INTO users (username, email, password_hash, role, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (username, email, hashed_password, "user", str(datetime.now())))

            conn.commit()
            flash("User created successfully", "success")

        except Exception as e:
            flash(f"Error creating user: {str(e)}", "danger")

    cur.execute("SELECT * FROM users ORDER BY id DESC")
    users = cur.fetchall()

    conn.close()

    return render_template("admin_users.html", users=users)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)