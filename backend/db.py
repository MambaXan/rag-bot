import os
from typing import Any, Optional
from urllib.parse import urlparse

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
supabase = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])


def get_tenant_by_key(api_key: str) -> Optional[dict[str, Any]]:
    if not api_key:
        return None
    res = (
        supabase.table("tenants")
        .select("id, name, public_key, allowed_domains, is_active")
        .eq("public_key", api_key)
        .eq("is_active", True)
        .limit(1)
        .execute()
    )
    rows: list[Any] = list(res.data or [])
    if not rows:
        return None
    first = rows[0]
    return first if isinstance(first, dict) else None


def is_origin_allowed(
    tenant: dict[str, Any],
    origin: Optional[str],
    referer: Optional[str],
) -> bool:
    allowed = tenant.get("allowed_domains") or []
    if not allowed:
        return True
    candidate = origin or referer
    if not candidate:
        return False
    host = (urlparse(candidate).hostname or "").lower()
    for d in allowed:
        domain = d.lower().lstrip("*.")
        if host == domain or host.endswith("." + domain):
            return True
    return False


def save_chunks(
    chunks: list[str],
    vectors: list[list[float]],
    source: str,
    tenant_id: str,
) -> None:
    rows = [
        {"content": c, "embedding": v, "source": source, "tenant_id": tenant_id}
        for c, v in zip(chunks, vectors)
    ]
    for i in range(0, len(rows), 100):
        supabase.table("chunks").insert(rows[i:i + 100]).execute()


def delete_source(source: str, tenant_id: str) -> None:
    (
        supabase.table("chunks")
        .delete()
        .eq("source", source)
        .eq("tenant_id", tenant_id)
        .execute()
    )


def search(query_embedding: list[float], tenant_id: str, k: int = 5) -> list[dict]:
    res = supabase.rpc(
        "match_tenant_chunks",
        {
            "query_embedding": query_embedding,
            "match_tenant": tenant_id,
            "match_count": k,
        },
    ).execute()
    return list(res.data or [])  # type: ignore

def get_tenant_by_server_key(server_key: str) -> Optional[dict[str, Any]]:
    if not server_key:
        return None
    res = (
        supabase.table("tenants")
        .select("id, name, allowed_domains, is_active")
        .eq("server_key", server_key)
        .eq("is_active", True)
        .limit(1)
        .execute()
    )
    rows: list[Any] = list(res.data or [])
    if not rows:
        return None
    first = rows[0]
    return first if isinstance(first, dict) else None