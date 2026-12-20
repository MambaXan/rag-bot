import os
import tempfile
import time
from collections import defaultdict, deque

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from chunking import extract_text, split_text
from db import delete_source, save_chunks
from embeddings import embed_texts
from rag import ask

load_dotenv()

def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.strip().strip("\"'").lower() in ("true", "1", "yes")


DEMO_MODE = env_bool("DEMO_MODE", default=True)


DEMO_MODE = env_bool("DEMO_MODE")
ALLOWED_ORIGINS = [
    o.strip().strip("\"'").rstrip("/")
    for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if o.strip()
]

RATE_LIMIT = 10  # requests per IP
WINDOW = 60  # seconds
hits: dict = defaultdict(deque)

app = FastAPI(title="RAG Bot")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=r"https://rag-bot[a-z0-9-]*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)


def check_rate_limit(request: Request) -> None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        ip = forwarded.split(",")[0].strip()
    else:
        ip = request.client.host if request.client else "unknown"
    now = time.time()
    q = hits[ip]
    while q and now - q[0] > WINDOW:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        raise HTTPException(429, "Too many requests. Try again in a minute.")
    q.append(now)


class Question(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)


@app.get("/")
def health():
    return {
        "status": "ok",
        "demo": DEMO_MODE,
        "origins": ALLOWED_ORIGINS,
        "demo_raw": os.getenv("DEMO_MODE"),
        "env_names": sorted(
            k for k in os.environ if "DEMO" in k.upper() or "ORIGIN" in k.upper()
        ),
    }


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    if DEMO_MODE:
        raise HTTPException(403, "Uploads are disabled in the demo")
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
def ask_endpoint(body: Question, request: Request):
    check_rate_limit(request)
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