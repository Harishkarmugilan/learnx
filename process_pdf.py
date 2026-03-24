import faiss
import numpy as np
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
import pickle

# Load PDF
reader = PdfReader("notes.pdf")
text = ""
for page in reader.pages:
    text += page.extract_text() + "\n"

# Split into chunks
def split_text(text, chunk_size=500, overlap=100):
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start:start+chunk_size])
        start += chunk_size - overlap
    return chunks

chunks = split_text(text)

# Load embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

# Convert to vectors
embeddings = model.encode(chunks)

# Create FAISS index
dimension = embeddings.shape[1]
index = faiss.IndexFlatL2(dimension)
index.add(np.array(embeddings))

# Save index + chunks
faiss.write_index(index, "faiss_index.index")

with open("chunks.pkl", "wb") as f:
    pickle.dump(chunks, f)

print("✅ PDF processed successfully!")