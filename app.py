import faiss
import numpy as np
import pickle
import requests
from sentence_transformers import SentenceTransformer

# -------------------------
# LOAD DATA
# -------------------------
index = faiss.read_index("faiss_index.index")

with open("chunks.pkl", "rb") as f:
    chunks = pickle.load(f)

model = SentenceTransformer("all-MiniLM-L6-v2")

# -------------------------
# CHAT MEMORY
# -------------------------
chat_history = []

# -------------------------
# OLLAMA (PHI)
# -------------------------
def ask_llm(prompt):
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "phi",
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_predict": 150
            }
        }
    )
    return response.json()["response"]

# -------------------------
# RETRIEVE CHUNKS
# -------------------------
def retrieve(query, k=5):
    query_vector = model.encode([query])
    distances, indices = index.search(np.array(query_vector), k)
    return [chunks[i] for i in indices[0]]

# -------------------------
# QUERY REWRITE (ONLY FOR LONG QUESTIONS)
# -------------------------
def rewrite_query(query):
    prompt = f"Convert this into a clear question:\n{query}"
    return ask_llm(prompt)

# -------------------------
# BUILD PROMPT (SMART)
# -------------------------
def build_prompt(query, context, history):
    history_text = ""

    for h in history[-2:]:
        history_text += f"User: {h.get('user','')}\n"
        if "ai" in h:
            history_text += f"AI: {h.get('ai','')}\n"

    # -------------------------
    # POINT-WISE FOLLOW-UP
    # -------------------------
    if "point" in query.lower() and len(history) > 1:
        last_answer = history[-2].get("ai", "")
        return f"""
Convert the following answer into clear bullet points:

Answer:
{last_answer}

Rules:
- Keep it short
- Do NOT add new information
"""

    # -------------------------
    # SUMMARY MODE
    # -------------------------
    if "summary" in query.lower():
        return f"""
Give a clear and accurate summary of the story using the context.

Context:
{context}

Rules:
- Include beginning, middle, and end
- Keep it concise
- Do NOT miss important events
"""

    # -------------------------
    # FILL IN THE BLANK
    # -------------------------
    if "?" in query or "____" in query:
        return f"""
Complete the sentence using the context.

Answer ONLY the missing part.

Context:
{context}

Sentence:
{query}
"""

    # -------------------------
    # DEFAULT QA
    # -------------------------
    return f"""
You are a strict AI tutor.

Use BOTH conversation history and context.

Conversation:
{history_text}

Context:
{context}

Question:
{query}

Rules:
- Answer ONLY from context
- Do NOT guess
- Keep answer short
- If not found say: "I don't know based on the document."
"""

# -------------------------
# MAIN CHAT LOOP
# -------------------------
def chat():
    print("🤖 Smart AI Tutor Ready! Type 'exit' to quit.\n")

    while True:
        query = input("You: ")

        if query.lower() == "exit":
            print("Goodbye 👋")
            break

        # Save user input
        chat_history.append({"user": query})

        # -------------------------
        # HANDLE FOLLOW-UP QUERIES
        # -------------------------
        if len(query.split()) < 4 and len(chat_history) > 1:
            improved_query = chat_history[-2]["user"]
        else:
            improved_query = rewrite_query(query)

        # -------------------------
        # RETRIEVE CONTEXT
        # -------------------------
        docs = retrieve(improved_query, k=5)
        context = "\n\n".join([d[:300] for d in docs])

        # -------------------------
        # BUILD PROMPT
        # -------------------------
        prompt = build_prompt(query, context, chat_history)

        # -------------------------
        # GET ANSWER
        # -------------------------
        answer = ask_llm(prompt).strip()

        # Save response
        chat_history[-1]["ai"] = answer

        # Print output
        print("\n🎓 AI Tutor:\n", answer)
        print("\n" + "-"*50 + "\n")


# -------------------------
# RUN
# -------------------------
if __name__ == "__main__":
    chat()