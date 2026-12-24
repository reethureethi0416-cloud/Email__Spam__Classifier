import os
import sqlite3
import pickle
from datetime import datetime

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash


app = Flask(__name__)
app.secret_key = os.environ.get(
    "SECRET_KEY", "spamshield-demo-secret-change-before-deployment"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "website.db")

# Load trained ML model
with open(os.path.join(BASE_DIR, "spam_model.pkl"), "rb") as f:
    model = pickle.load(f)

with open(os.path.join(BASE_DIR, "vectorizer.pkl"), "rb") as f:
    vectorizer = pickle.load(f)


# Database connection
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# Create database tables
def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            result TEXT NOT NULL,
            probability REAL NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()


init_db()


# Login protection
def login_required():
    return "user_id" in session


# Home
@app.route("/")
def home():
    if login_required():
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


# Signup
@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not username or not email or not password:
            flash("Please fill all fields.")
            return redirect(url_for("signup"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("signup"))

        hashed_password = generate_password_hash(password)

        conn = get_db()

        try:
            conn.execute(
                "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                (username, email, hashed_password)
            )
            conn.commit()
            flash("Account created successfully! Please login.")

        except sqlite3.IntegrityError:
            flash("Email already registered.")

        finally:
            conn.close()

        return redirect(url_for("login"))

    return render_template("signup.html")


# Login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):

            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


# Dashboard
@app.route("/dashboard")
def dashboard():

    if not login_required():
        return redirect(url_for("login"))

    conn = get_db()

    stats = conn.execute("""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN result = 'SPAM' THEN 1 ELSE 0 END) AS spam,
            SUM(CASE WHEN result = 'NOT SPAM' THEN 1 ELSE 0 END) AS safe
        FROM scans
        WHERE user_id = ?
    """, (session["user_id"],)).fetchone()

    conn.close()

    return render_template(
        "dashboard.html",
        username=session["username"],
        total=stats["total"] or 0,
        spam=stats["spam"] or 0,
        safe=stats["safe"] or 0
    )


# Email Scanner
@app.route("/scanner", methods=["GET", "POST"])
def scanner():

    if not login_required():
        return redirect(url_for("login"))

    result = None
    probability = None
    message = ""

    if request.method == "POST":

        message = request.form.get("message", "").strip()

        if not message:
            flash("Please enter a message.")

        else:

            transformed = vectorizer.transform([message])

            prediction = model.predict(transformed)[0]

            if hasattr(model, "predict_proba"):

                probabilities = model.predict_proba(transformed)[0]
                classes = list(model.classes_)

                spam_index = next(
                    (
                        i for i, c in enumerate(classes)
                        if str(c).strip().lower() in ("spam", "1")
                    ),
                    None
                )

                if spam_index is not None:
                    spam_probability = float(probabilities[spam_index])
                else:
                    spam_probability = (
                        float(probabilities[classes.index(prediction)])
                        if str(prediction).strip().lower() == "spam"
                        else 1 - float(probabilities[classes.index(prediction)])
                    )

            else:
                spam_probability = (
                    1.0 if str(prediction).strip().lower() == "spam"
                    else 0.0
                )

            result = (
                "SPAM"
                if str(prediction).strip().lower() in ("spam", "1")
                else "NOT SPAM"
            )

            probability = round(spam_probability * 100, 2)

            conn = get_db()

            conn.execute("""
                INSERT INTO scans
                (user_id, message, result, probability, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                session["user_id"],
                message,
                result,
                probability,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))

            conn.commit()
            conn.close()

    return render_template(
        "scanner.html",
        result=result,
        probability=probability,
        message=message
    )


# Analytics
@app.route("/analytics")
def analytics():

    if not login_required():
        return redirect(url_for("login"))

    conn = get_db()

    stats = conn.execute("""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN result = 'SPAM' THEN 1 ELSE 0 END) AS spam,
            SUM(CASE WHEN result = 'NOT SPAM' THEN 1 ELSE 0 END) AS safe
        FROM scans
        WHERE user_id = ?
    """, (session["user_id"],)).fetchone()

    conn.close()

    return render_template(
        "analytics.html",
        total=stats["total"] or 0,
        spam=stats["spam"] or 0,
        safe=stats["safe"] or 0
    )


# Scan History
@app.route("/history")
def history():

    if not login_required():
        return redirect(url_for("login"))

    conn = get_db()

    records = conn.execute("""
        SELECT * FROM scans
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template("history.html", records=records)


# Logout
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)