from datetime import date
from functools import wraps
import sqlite3

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-secret-key-before-deployment"
DATABASE = "tasks.db"

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                due_date TEXT,
                priority TEXT NOT NULL DEFAULT 'Medium',
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "info")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

@app.route("/")
def home():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 6:
            flash("Enter your name and email, and use a password with at least 6 characters.", "error")
            return render_template("register.html")
        try:
            with get_db() as db:
                db.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                    (name, email, generate_password_hash(password))
                )
            flash("Account created. Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("That email is already registered.", "error")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with get_db() as db:
            user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    status_filter = request.args.get("status", "All")
    allowed = {"All", "Pending", "In Progress", "Completed"}
    if status_filter not in allowed:
        status_filter = "All"
    with get_db() as db:
        counts = {
            row["status"]: row["count"]
            for row in db.execute(
                "SELECT status, COUNT(*) AS count FROM tasks WHERE user_id = ? GROUP BY status",
                (session["user_id"],)
            ).fetchall()
        }
        query = "SELECT * FROM tasks WHERE user_id = ?"
        params = [session["user_id"]]
        if status_filter != "All":
            query += " AND status = ?"
            params.append(status_filter)
        query += " ORDER BY CASE status WHEN 'Pending' THEN 1 WHEN 'In Progress' THEN 2 ELSE 3 END, due_date IS NULL, due_date"
        tasks = db.execute(query, params).fetchall()
    return render_template("dashboard.html", tasks=tasks, counts=counts, status_filter=status_filter, today=date.today().isoformat())

@app.route("/tasks/new", methods=["GET", "POST"])
@login_required
def create_task():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        due_date = request.form.get("due_date") or None
        priority = request.form.get("priority", "Medium")
        if not title:
            flash("Task title is required.", "error")
            return render_template("task_form.html", task=None)
        if priority not in {"Low", "Medium", "High"}:
            priority = "Medium"
        with get_db() as db:
            db.execute(
                "INSERT INTO tasks (user_id, title, description, due_date, priority) VALUES (?, ?, ?, ?, ?)",
                (session["user_id"], title, description, due_date, priority)
            )
        flash("Task created successfully.", "success")
        return redirect(url_for("dashboard"))
    return render_template("task_form.html", task=None)

@app.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit_task(task_id):
    with get_db() as db:
        task = db.execute("SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, session["user_id"])).fetchone()
        if not task:
            flash("Task not found.", "error")
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            if not title:
                flash("Task title is required.", "error")
                return render_template("task_form.html", task=task)
            priority = request.form.get("priority", "Medium")
            status = request.form.get("status", "Pending")
            if priority not in {"Low", "Medium", "High"}:
                priority = "Medium"
            if status not in {"Pending", "In Progress", "Completed"}:
                status = "Pending"
            db.execute("""
                UPDATE tasks SET title = ?, description = ?, due_date = ?, priority = ?, status = ?
                WHERE id = ? AND user_id = ?
            """, (
                title, request.form.get("description", "").strip(),
                request.form.get("due_date") or None, priority, status,
                task_id, session["user_id"]
            ))
            flash("Task updated successfully.", "success")
            return redirect(url_for("dashboard"))
    return render_template("task_form.html", task=task)

@app.route("/tasks/<int:task_id>/status", methods=["POST"])
@login_required
def update_status(task_id):
    status = request.form.get("status", "Pending")
    if status not in {"Pending", "In Progress", "Completed"}:
        flash("Invalid task status.", "error")
    else:
        with get_db() as db:
            db.execute("UPDATE tasks SET status = ? WHERE id = ? AND user_id = ?",
                       (status, task_id, session["user_id"]))
        flash("Task status updated.", "success")
    return redirect(url_for("dashboard"))

@app.route("/tasks/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id):
    with get_db() as db:
        db.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, session["user_id"]))
    flash("Task deleted.", "success")
    return redirect(url_for("dashboard"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
