from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

# Import document DB helpers
from database import insert_document, insert_chunks, delete_document

# Import vector DB utilities
from vectordb import chunk_text, embedd_chunks, load_documents_and_build_index, search

app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = "my_ninjaturtles_key_123!"

USER_DB = "users.db"
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ---------------------------------------------------------
# USERS DATABASE (for login & roles)
# ---------------------------------------------------------
def get_user_db():
    conn = sqlite3.connect(USER_DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_user_db():
    with get_user_db() as db:
        db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user'
        )
        """)
    print("User database initialized.")


# ---------------------------------------------------------
# ROUTES
# ---------------------------------------------------------
@app.route("/")
def home():
    return render_template("index.html")


# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    message = ""

    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"] if "role" in request.form else "user"

        hashed_pw = generate_password_hash(password)

        db = get_user_db()
        try:
            db.execute(
                "INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
                (username, email, hashed_pw, role)
            )
            db.commit()
            message = "Account created! Please login."
        except sqlite3.IntegrityError:
            message = "Email already registered."

    return render_template("register.html", message=message)


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    message = ""

    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        db = get_user_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))

        message = "Invalid email or password."

    return render_template("login.html", message=message)


# ---------------- DASHBOARD ----------------
@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    role = session["role"]

    if role == "admin":
        return redirect(url_for("admin_users"))
    if role == "curator":
        return redirect(url_for("curator_dashboard"))
    
    results = None
    if request.method == "POST":
        query = request.form.get("query")
        print(f"Received query: {query}")
        results = search(query, k=5)

        conn= get_user_db()
        conn.execute("INSERT INTO queries (user_id, query) VALUES (?, ?)",
                        (session["user_id"], query,results))
        conn.commit()

    return render_template("dashboard.html", user=session["username"], results=results)


# ---------------- ADMIN ----------------
@app.route("/admin/users")
def admin_users():
    if "user_id" not in session or session["role"] != "admin":
        return "Access denied.", 403

    db = get_user_db()
    users = db.execute("SELECT id, username, email, role FROM users").fetchall()

    return render_template("admin_users.html", users=users)


@app.route("/admin/users/edit/<int:user_id>", methods=["GET", "POST"])
def admin_edit_user(user_id):
    if "user_id" not in session or session["role"] != "admin":
        return "Access denied.", 403

    db = get_user_db()

    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        role = request.form["role"]

        try:
            db.execute("UPDATE users SET username=?, email=?, role=? WHERE id=?",
                       (username, email, role, user_id))
            db.commit()
            return redirect(url_for("admin_users"))
        except sqlite3.IntegrityError:
            return "Email already taken.", 400

    user = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    return render_template("edit_user.html", user=user)

@app.route("/admin/delete_user/<int:user_id>")
def delete_user(user_id):
    if session.get("role") != "admin":
        return "Unauthorized", 403

    db = get_user_db()
    db.execute("DELETE FROM queries WHERE user_id=?", (user_id,))
    db.execute("DELETE FROM users WHERE id=?", (user_id,))
    db.commit()
    return redirect(url_for('admin_list_users'))


# ---------------- CURATOR ----------------
@app.route("/curator")
def curator_dashboard():
    if "user_id" not in session or session["role"] != "curator":
        return redirect(url_for("login"))

    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    docs = conn.execute("SELECT * FROM documents WHERE curator_id=?",
                        (session["user_id"],)).fetchall()
    conn.close()

    return render_template("curator_dashboard.html", docs=docs)


@app.route("/curator/upload", methods=["GET", "POST"])
def curator_upload():
    if "user_id" not in session or session["role"] != "curator":
        return redirect(url_for("login"))

    if request.method == "POST":
        file = request.files["document"]
        title = request.form["title"]
        curator_id = session["user_id"]

        # Save file
        filename = file.filename
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)

        # Read file
        text = open(filepath, "r", encoding="utf8").read()

        # Chunk + embed
        chunks = chunk_text(text)
        embeddings = embedd_chunks(chunks)

        # Save doc + chunks
        doc_id = insert_document(curator_id, filename, title)
        insert_chunks(doc_id, chunks, embeddings)

        # Rebuild FAISS
        load_documents_and_build_index()

        return redirect(url_for("curator_dashboard"))

    return render_template("curator_upload.html")


@app.route("/curator/delete/<int:doc_id>")
def curator_delete(doc_id):
    if "user_id" not in session or session["role"] != "curator":
        return redirect(url_for("login"))

    delete_document(doc_id)
    load_documents_and_build_index()

    return redirect(url_for("curator_dashboard"))


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# ---------------------------------------------------------
# STARTUP
# ---------------------------------------------------------
if __name__ == "__main__":
    init_user_db()               # Create users.db tables
    load_documents_and_build_index()  # Load embeddings from database.db
    app.run(debug=True)
