from sentence_transformers import SentenceTransformer
import faiss
import numpy as np

model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

chunks = []
index = None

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
    embeddings = model.encode(chunks, convert_to_numpy=True, normalize_embeddings=True)
    return embeddings

def build_index(embeddings):
    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)  # Inner product similarity index
    index.add(embeddings)
    return index

def load_documents_and_build_index(documents):
    """
    documents: list of strings (full document texts)
    """
    global chunks, index
    chunks = []
    for doc in documents:
        chunks.extend(chunk_text(doc))
    embeddings = embedd_chunks(chunks)
    index = build_index(embeddings)

def search(query, k=3):
    global index, chunks
    if index is None or not chunks:
        return []

    q_emb = model.encode([query], convert_to_numpy=True, normalize_embeddings=True)
    scores, idxs = index.search(q_emb, k)
    results = []
    for rank, (i, s) in enumerate(zip(idxs[0], scores[0]), start=1):
        results.append({
            "rank": rank,
            "score": float(s),
            "chunk": chunks[i]
        })
    return results
