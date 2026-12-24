import logging
import os
import secrets
import tempfile
import time
from collections import defaultdict, deque
from typing import Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from chunking import extract_text, split_text
from db import (
    delete_source,
    get_tenant_by_key,
    get_tenant_by_server_key,
    is_origin_allowed,
    save_chunks,
)
from embeddings import embed_texts
from rag import ask

load_dotenv()
logger = logging.getLogger("rag-bot")

ADMIN_SECRET = os.getenv("ADMIN_SECRET", "")
MAX_UPLOAD_BYTES = 10 * 1024 * 1024

RATE_LIMIT = 10  # requests per window, per tenant and IP
WINDOW = 60  # seconds
hits: dict = defaultdict(deque)

app = FastAPI(title="RAG Bot")

# Access control is done per client (keys + allowed domains), not by CORS.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def check_rate_limit(request: Request, bucket_key: str) -> None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        ip = forwarded.split(",")[0].strip()
    else:
        ip = request.client.host if request.client else "unknown"
    key = f"{bucket_key}:{ip}"
    now = time.time()
    q = hits[key]
    while q and now - q[0] > WINDOW:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        raise HTTPException(429, "Too many requests. Try again in a minute.")
    q.append(now)


def tenant_from_key(
    x_bot_key: Optional[str] = Header(default=None, alias="X-Bot-Key"),
    x_server_key: Optional[str] = Header(default=None, alias="X-Server-Key"),
) -> dict:
    # Server-side clients (Telegram bot, automations) use the secret server key.
    if x_server_key:
        tenant = get_tenant_by_server_key(x_server_key)
        if not tenant:
            raise HTTPException(401, "Invalid server key")
        return {**tenant, "via_server_key": True}
    tenant = get_tenant_by_key(x_bot_key or "")
    if not tenant:
        raise HTTPException(401, "Invalid or missing bot key")
    return tenant


def require_tenant(request: Request, tenant: dict = Depends(tenant_from_key)) -> dict:
    if tenant.get("via_server_key"):
        return tenant
    if not is_origin_allowed(
        tenant, request.headers.get("origin"), request.headers.get("referer")
    ):
        raise HTTPException(403, "Domain is not allowed for this bot key")
    return tenant


def require_admin(
    x_admin_secret: Optional[str] = Header(default=None, alias="X-Admin-Secret"),
) -> None:
    if (
        not ADMIN_SECRET
        or not x_admin_secret
        or not secrets.compare_digest(x_admin_secret, ADMIN_SECRET)
    ):
        raise HTTPException(403, "Admin access required")


class Question(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)


@app.get("/")
def health():
    return {"status": "ok"}


@app.post("/upload", dependencies=[Depends(require_admin)])
async def upload(
    file: UploadFile = File(...),
    tenant: dict = Depends(tenant_from_key),
):
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported")

    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File is too large (max 10 MB)")

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(content)
        path = tmp.name
    try:
        text = extract_text(path)
    finally:
        os.remove(path)

    if not text.strip():
        raise HTTPException(400, "No text found in PDF (maybe it is a scan)")

    chunks = split_text(text)
    name = file.filename or "unknown"
    tenant_id = tenant["id"]
    delete_source(name, tenant_id=tenant_id)
    save_chunks(chunks, embed_texts(chunks), source=name, tenant_id=tenant_id)
    return {"filename": name, "chunks": len(chunks), "tenant": tenant["name"]}


@app.post("/ask")
def ask_endpoint(
    body: Question,
    request: Request,
    tenant: dict = Depends(require_tenant),
):
    check_rate_limit(request, bucket_key=tenant["id"])
    try:
        result = ask(body.question, tenant_id=tenant["id"])
    except Exception:
        logger.exception("ask failed")
        raise HTTPException(502, "The assistant is temporarily unavailable")
    return {
        "answer": result["answer"],
        "sources": [
            {"content": s["content"], "source": s["source"], "similarity": s["similarity"]}
            for s in result["sources"]
        ],
    }