import sqlite3
import pickle

DB_NAME = "database.db"


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    db = get_db()
    cur = db.cursor()

    # USERS TABLE
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        email TEXT,
        role TEXT DEFAULT 'user'
    );
    """)

    # DOCUMENTS TABLE 
    cur.execute("""
    CREATE TABLE IF NOT EXISTS documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        curator_id INTEGER NOT NULL,
        filename TEXT NOT NULL,
        title TEXT NOT NULL,
        uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # CHUNKS TABLE
    cur.execute("""
    CREATE TABLE IF NOT EXISTS chunks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        document_id INTEGER NOT NULL,
        chunk_text TEXT NOT NULL,
        embedding BLOB NOT NULL
    );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS queries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            query_text TEXT NOT NULL,
            result_text TEXT NOT NULL,
            queried_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
    """)
    db.commit()
    db.close()


def insert_document(curator_id, filename, title):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute(
        "INSERT INTO documents(curator_id, filename, title, uploaded_at) VALUES (?,?,?,datetime('now'))",
        (curator_id, filename, title)
    )
    doc_id = c.lastrowid
    conn.commit()
    conn.close()
    return doc_id


def insert_chunks(doc_id, chunks, embeddings):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    for text, emb in zip(chunks, embeddings):
        c.execute(
            "INSERT INTO chunks(document_id, chunk_text, embedding) VALUES (?,?,?)",
            (doc_id, text, pickle.dumps(emb))
        )
    conn.commit()
    conn.close()


def delete_document(doc_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM documents WHERE id=?", (doc_id,))
    c.execute("DELETE FROM chunks WHERE document_id=?", (doc_id,))
    conn.commit()
    conn.close()

def add_query(user_id, query_text, results):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    result_text = results[0]["chunk"] if results else ""
    c.execute(
        "INSERT INTO queries (user_id, query_text, result_text, queried_at) VALUES (?,?,?,datetime('now'))",
        (user_id, query_text, result_text)
    )
    conn.commit()
    conn.close()

def delete_queries(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM queries WHERE user_id=?", (user_id,))
    conn.commit()
    conn.close()