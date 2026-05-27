from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date
import sqlite3

app = Flask(__name__)
app.secret_key = "secret123"


# ================= DATABASE =================
def get_db():
    return sqlite3.connect("database.db")


def init_db():
    conn = get_db()
    cur = conn.cursor()

    # USERS TABLE
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    """)

    # TASKS TABLE
    cur.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        text TEXT,
        deadline TEXT,
        status TEXT
    )
    """)

    conn.commit()
    conn.close()


init_db()


# ================= LOGIN =================
@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE username=?", (username,))
        user = cur.fetchone()

        conn.close()

        if user and check_password_hash(user[2], password):
            session["user_id"] = user[0]
            return redirect(url_for("dashboard"))
        else:
            return render_template("login.html", error="❌ Invalid credentials")

    return render_template("login.html")


# ================= SIGNUP =================
@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        username = request.form["username"]
        password = generate_password_hash(request.form["password"])

        conn = get_db()
        cur = conn.cursor()

        try:
            cur.execute("INSERT INTO users (username, password) VALUES (?, ?)",
                        (username, password))
            conn.commit()
        except:
            return render_template("signup.html", error="⚠️ User already exists")

        conn.close()

        return redirect(url_for("login"))

    return render_template("signup.html")


# ================= DASHBOARD =================
@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    conn = get_db()
    cur = conn.cursor()

    # ADD TASK
    if request.method == "POST":
        text = request.form["task"]
        deadline = request.form["deadline"]

        cur.execute("""
        INSERT INTO tasks (user_id, text, deadline, status)
        VALUES (?, ?, ?, ?)
        """, (user_id, text, deadline, "Pending"))

        conn.commit()

    # FETCH TASKS
    cur.execute("SELECT * FROM tasks WHERE user_id=?", (user_id,))
    rows = cur.fetchall()

    conn.close()

    # FORMAT TASKS
    task_list = []
    today = date.today()

    for r in rows:
        d = datetime.strptime(r[3], "%Y-%m-%d").date()
        days_left = (d - today).days

        task_list.append({
            "id": r[0],
            "text": r[2],
            "deadline": r[3],
            "status": r[4],
            "days_left": days_left
        })

    return render_template("dashboard.html", task_list=task_list)


# ================= DELETE =================
@app.route("/delete/<int:id>")
def delete_task(id):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("DELETE FROM tasks WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect(url_for("dashboard"))


# ================= EDIT =================
@app.route("/edit/<int:id>", methods=["POST"])
def edit_task(id):

    text = request.form["task"]
    deadline = request.form["deadline"]
    status = request.form["status"]

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    UPDATE tasks
    SET text=?, deadline=?, status=?
    WHERE id=?
    """, (text, deadline, status, id))

    conn.commit()
    conn.close()

    return redirect(url_for("dashboard"))


# ================= TOGGLE =================
@app.route("/toggle/<int:id>")
def toggle_status(id):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT status FROM tasks WHERE id=?", (id,))
    status = cur.fetchone()[0]

    new_status = "Completed" if status == "Pending" else "Pending"

    cur.execute("UPDATE tasks SET status=? WHERE id=?", (new_status, id))

    conn.commit()
    conn.close()

    return redirect(url_for("dashboard"))


# ================= LOGOUT =================
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ================= RUN =================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)