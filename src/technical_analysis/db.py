from functools import lru_cache

from supabase import Client, create_client

from .config import settings

PAGE = 1000


@lru_cache
def get_client() -> Client:
    return create_client(settings.supabase_url, settings.supabase_service_key)


def fetch_all(
    table: str,
    select: str,
    filters: dict | None = None,
    order: str | None = None,
) -> list[dict]:
    """Fetch every row, paging past Supabase's 1,000-row response cap."""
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
