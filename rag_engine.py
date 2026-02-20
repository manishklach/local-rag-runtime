import requests
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

DB_PATH = "vector_db"

embedding = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

db = Chroma(
    persist_directory=DB_PATH,
    embedding_function=embedding
)

def retrieve_context(query, k=5):
    docs = db.similarity_search(query, k=k)

    context = "\n\n".join([d.page_content for d in docs])
    sources = [d.metadata.get("source", "Unknown") for d in docs]

    return context, sources


def ask_llm(context, question):

    prompt = f"""
You MUST answer ONLY using the provided context.

If answer not present, say:
"Not found in provided documents."

Context:
{context}

Question:
{question}

Answer grounded strictly in the context:
"""

    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "mistral",
            "prompt": prompt,
            "stream": False
        }
    )

    return response.json()["response"]