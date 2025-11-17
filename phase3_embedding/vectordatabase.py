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

chunks = chunk_text(text, max_words=40, overlap=10)
print(f"Total chunks: {len(chunks)}")


model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")  # 384-dim

def embedd_chunks(chunks):
    embeddings = model.encode(chunks, convert_to_numpy=True, normalize_embeddings=True)
    return embeddings

def vector_database(embeddings):
    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)  
    index.add(embeddings)  
    return index

embeddings = embedd_chunks(chunks)
index = vector_database(embeddings)

def search(query, k=3):
    q_emb = model.encode([query], convert_to_numpy=True, normalize_embeddings=True)
    scores, idxs = index.search(q_emb, k)  # (1, k)
    results = []
    for rank, (i, s) in enumerate(zip(idxs[0], scores[0]), start=1):
        results.append({"rank": rank, "score": float(s), "chunk": chunks[i]})
    return results



query = input("Enter a question on Cloud System Compromises? ")\

#example: "What are Adversaries?"
#example: "How do attackers exploit misconfigurations?"
#example: "What is a common vulnerability in cloud systems?"
#example: "What are the platforms affected?"

hits = search(query, k=3)
print("\nTop matches:")
for h in hits:
    print(f"[{h['rank']}] score={h['score']:.3f}\n{h['chunk']}\n---")