import os

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
supabase = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])


def save_chunks(chunks: list[str], vectors: list[list[float]], source: str) -> None:
    rows = [
        {"content": c, "embedding": v, "source": source}
        for c, v in zip(chunks, vectors)
    ]
    for i in range(0, len(rows), 100):
        supabase.table("chunks").insert(rows[i:i + 100]).execute()


def search(query_embedding: list[float], k: int = 5) -> list[dict]:
    res = supabase.rpc(
        "match_chunks",
        {"query_embedding": query_embedding, "match_count": k},
    ).execute()
    return list(res.data)# type: ignore

def delete_source(source: str) -> None:
    supabase.table("chunks").delete().eq("source", source).execute()