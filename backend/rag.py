import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

from db import search
from embeddings import embed_query

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
CHAT_MODEL = "gemini-3.5-flash-lite"

SYSTEM = """You are a document assistant.
Rules:
1. Answer ONLY using the provided context. If the answer is not there, say you don't know.
2. Cite sources as [1], [2] after the facts you use.
3. Always reply in the language of the user's Question, never in the language of the context.
   If the Question is in English, reply in English. If in Russian, reply in Russian."""


def ask(question: str) -> dict:
    chunks = search(embed_query(question), k=4)
    context = "\n\n".join(f"[{i + 1}] {c['content']}" for i, c in enumerate(chunks))

    response = client.models.generate_content(
        model=CHAT_MODEL,
        contents=f"Context:\n{context}\n\nQuestion: {question}",
        config=types.GenerateContentConfig(system_instruction=SYSTEM, temperature=0.2),
    )
    return {"answer": response.text, "sources": chunks}