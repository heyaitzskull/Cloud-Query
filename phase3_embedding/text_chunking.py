import numpy as np
from sentence_transformers import SentenceTransformer
import faiss


def chunk_text(text, max_words=200, overlap=40):
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = words[i:i+max_words]
        if not chunk:
            break
        chunks.append(" ".join(chunk))
        i += max_words - overlap  # slide window with overlap
    return chunks

# load text from the file and chunk it
with open("cloudsystems.txt", "r", encoding="utf-8") as f:
    text = f.read()

chunks = chunk_text(text, max_words=20, overlap=10)
print(f"Total chunks: {len(chunks)}")


def embedd_chunks(chunks):
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")  # 384-dim

    embeddings = model.encode(chunks, convert_to_numpy=True, normalize_embeddings=True)
    return embeddings

def vector_database(embeddings):
    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)  
    index.add(embeddings)  
    return index
    