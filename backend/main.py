import os
import tempfile

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from chunking import extract_text, split_text
from db import delete_source, save_chunks
from embeddings import embed_texts
from rag import ask

app = FastAPI(title="RAG Bot")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Question(BaseModel):
    question: str


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported")

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(await file.read())
        path = tmp.name
    try:
        text = extract_text(path)
    finally:
        os.remove(path)

    if not text.strip():
        raise HTTPException(400, "No text found in PDF (maybe it is a scan)")

    chunks = split_text(text)
    name = file.filename or "unknown"
    delete_source(name)
    save_chunks(chunks, embed_texts(chunks), source=name)
    return {"filename": name, "chunks": len(chunks)}


@app.post("/ask")
def ask_endpoint(body: Question):
    try:
        result = ask(body.question)
    except Exception as e:
        raise HTTPException(502, f"AI error: {e}")
    return {
        "answer": result["answer"],
        "sources": [
            {"content": s["content"], "source": s["source"], "similarity": s["similarity"]}
            for s in result["sources"]
        ],
    }