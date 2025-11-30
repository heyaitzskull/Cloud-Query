import sqlite3
import numpy as np
import pickle
import faiss
from sentence_transformers import SentenceTransformer

DB_NAME = "database.db"

model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# Stored globally after loading
global_chunks = []
global_index = None


def chunk_text(text, max_words=200, overlap=40):
    words = text.split()
    result = []
    i = 0
    while i < len(words):
        chunk = words[i:i+max_words]
        if not chunk:
            break
        result.append(" ".join(chunk))
        i += max_words - overlap
    return result


def embedd_chunks(chunks):
    return model.encode(chunks, convert_to_numpy=True, normalize_embeddings=True)


def load_documents_and_build_index():
    """
    Loads ALL chunks + embeddings from the SQLite database
    and rebuilds FAISS index.
    """
    global global_chunks, global_index

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute("SELECT chunk_text, embedding FROM chunks")
    rows = c.fetchall()
    conn.close()

    if not rows:
        global_chunks = []
        global_index = None
        return None

    chunks = []
    embeddings = []

    for chunk_text, emb_blob in rows:
        chunks.append(chunk_text)
        embeddings.append(pickle.loads(emb_blob))

    embeddings = np.array(embeddings).astype("float32")

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)

    global_chunks = chunks
    global_index = index

    print(f"[FAISS] Loaded {len(chunks)} chunks into index.")

    return index


def search(query, k=3):
    """
    Searches the FAISS index for the top-k similar chunks.
    """
    global global_index, global_chunks

    if global_index is None:
        return []

    q_emb = model.encode([query], convert_to_numpy=True, normalize_embeddings=True)

    scores, idxs = global_index.search(q_emb, k)

    results = []
    for rank, (i, s) in enumerate(zip(idxs[0], scores[0]), start=1):
        if i < 0: 
            continue
        results.append({
            "rank": rank,
            "score": float(s),
            "chunk": global_chunks[i]
        })

    return results
