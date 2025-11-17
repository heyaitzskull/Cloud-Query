# QueryCloud
QuestionAnsweringCloudSystem is a lightweight question-answering application designed to help users quickly understand concepts, risks, and common compromises related to cloud technologies. The system is trained on a curated text-based dataset containing detailed explanations of cloud security issues, and vulnerabilities.


## Phase 3

The `phase3_embedding/` directory contains two main files that make up the vector pipeline:

### 1. `cloudsystems.txt`
A text-based dataset used for the text-chunking process. This file provides the source material that is split into chunks before embedding.

### 2. `vectordatabase.py`
This file includes all functionality related to the vector database, including:
- Text chunking
- Generating embeddings
- Storing vector representations
- Performing similarity searches and queries

Together, these files form the complete vector-processing pipeline used in **Phase 3**.


## Step 1 Text -> Chunks
Splits text dataset into chunks with overlaps

Functionality:
    
    def chunk_text(text, max_words=200, overlap=40):
        words = text.split()
        chunks = []
        i = 0
        while i < len(words):
            chunk = words[i:i+max_words]
            if not chunk:
                break
            chunks.append(" ".join(chunk))
            i += max_words - overlap
        return chunks

Examples In Use:
    with open("cloudsystems.txt", "r", encoding="utf-8") as f:
        text = f.read()

    chunks = chunk_text(text, max_words=40, overlap=10)
    print(f"Total chunks: {len(chunks)}")
To run to output:
    
    python vectordatabase.py

## Step 2 Chunks -> Vectors
Embeddings created through SentenceTransformers

Functionality:
    
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

    def embedd_chunks(chunks):
        embeddings = model.encode(chunks, convert_to_numpy=True, normalize_embeddings=True)
        return embeddings

Example In Use:
    
    embeddings = embedd_chunks(chunks)


## Step 3 Vector -> Vector DB
Storing the embeddings in a FAISS in-memory index

Functionality:
    
    def vector_database(embeddings):
        dim = embeddings.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(embeddings)
        return index

Example In Use:
    
    index = vector_database(embeddings)


## Step 4 Query Answering
User Input for query and passed to  the system and retrieves the top-k most similar chunks

Functionality:
    
    def search(query, k=3):
        q_emb = model.encode([query], convert_to_numpy=True, normalize_embeddings=True)
        scores, idxs = index.search(q_emb, k)
        results = []
        for rank, (i, s) in enumerate(zip(idxs[0], scores[0]), start=1):
            results.append({"rank": rank, "score": float(s), "chunk": chunks[i]})
        return results

Example In Use:
    
    query = input("Enter a question on Cloud System Compromises? ")\

    #example: "What are Adversaries?"
    #example: "How do attackers exploit misconfigurations?"
    #example: "What is a common vulnerability in cloud systems?"
    #example: "What are the platforms affected?"

    hits = search(query, k=3)
    print("\nTop matches:")
    for h in hits:
        print(f"[{h['rank']}] score={h['score']:.3f}\n{h['chunk']}\n---")






