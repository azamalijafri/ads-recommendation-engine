import os
from typing import List, Dict, Optional
import psycopg
from contextlib import contextmanager

DATABASE_URL = os.getenv("DATABASE_URL", "postgres://newsapp:newsapp_password@localhost:5432/newsdb")

@contextmanager
def get_conn():
    with psycopg.connect(DATABASE_URL) as conn:
        yield conn
from typing import List, Dict, Optional, Sequence

def fetch_articles_by_ids(ids: List[str], interaction_ts: Optional[Sequence[int]] = None) -> List[Dict]:
    """
    Fetch articles by IDs and optionally attach per-article interaction_ts (epoch seconds)
    aligned positionally with the provided ids list.

    ids and interaction_ts must be the same length and order for interaction_ts to be applied.
    """
    if not ids:
        return []

    q = """
      SELECT id::text, title, content, tags
      FROM articles
      WHERE id = ANY(%s::uuid[])
      -- no ORDER BY; caller will sort by interaction_ts in user_profile
    """
    with get_conn() as conn:
        rows = conn.execute(q, (ids,)).fetchall()

    # Build quick lookup by id for O(1) access
    by_id: Dict[str, Dict] = {}
    for r in rows:
        aid = r[0]
        by_id[aid] = {
            "id": aid,
            "title": r[1],
            "content": r[2],
            "tags": r[3] or [],
        }

    # Preserve caller order from ids; append interaction_ts if provided and aligned
    out: List[Dict] = []
    use_ts = interaction_ts is not None and len(interaction_ts) == len(ids)
    for idx, aid in enumerate(ids):
        a = by_id.get(str(aid))
        if not a:
            # ID not found in DB; skip or include a placeholder if desired
            continue
        if use_ts:
            a = dict(a)  # shallow copy to avoid mutating by_id
            a["interaction_ts"] = int(interaction_ts[idx])
        out.append(a)

    return out


def fetch_article_by_id(id_: str) -> Optional[Dict]:
    q = """
      SELECT id::text, title, content, tags
      FROM articles
      WHERE id = %s::uuid
    """
    with get_conn() as conn:
        row = conn.execute(q, (id_,)).fetchone()
    if not row:
        return None
    return {"id": row, "title": row[1], "content": row[2], "tags": row[3] or []}

def fetch_ads_by_ids(ids: List[str]) -> List[Dict]:
    if not ids:
        return []
    q = """
      SELECT id::text, image, link, tags
      FROM ads
      WHERE id = ANY(%s::uuid[])
    """
    with get_conn() as conn:
        rows = conn.execute(q, (ids,)).fetchall()
    return [{"id": r, "image": r[1], "link": r[2], "tags": r[3] or []} for r in rows]
