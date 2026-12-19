from functools import lru_cache

from supabase import Client, create_client

from .config import settings


@lru_cache
def get_client() -> Client:
    return create_client(settings.supabase_url, settings.supabase_service_key)


PAGE = 1000


def fetch_all(
    table: str, select: str, filters: dict | None = None, order: str | None = None
) -> list[dict]:
    db = get_client()
    rows, start = [], 0
    while True:
        q = db.table(table).select(select)
        for col, val in (filters or {}).items():
            q = q.eq(col, val)
        if order:
            q = q.order(order)
        res = q.range(start, start + PAGE - 1).execute()
        rows.extend(res.data)
        if len(res.data) < PAGE:
            return rows
        start += PAGE
