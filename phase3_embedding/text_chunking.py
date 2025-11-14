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