"""
Database Access Helpers (PostgreSQL)

Provides query utilities for fetching articles and ads from PostgreSQL.

Functions:
- fetch_articles_by_ids: Get multiple articles with optional interaction data
- fetch_article_by_id: Get single article by ID
- fetch_ads_by_ids: Get multiple ads by IDs
- get_conn: Context manager for database connections

Environment Variables:
- DATABASE_URL: PostgreSQL connection string
"""

import os
from typing import List, Dict, Optional, Sequence
import psycopg
from contextlib import contextmanager

# Connection string from environment
DATABASE_URL = os.getenv("DATABASE_URL", "postgres://newsapp:newsapp_password@localhost:5432/newsdb")

@contextmanager
def get_conn():
    """
    Get database connection
    
    Yields:
        psycopg connection object
    
    Example:
        with get_conn() as conn:
            conn.execute(...)
    """
    with psycopg.connect(DATABASE_URL) as conn:
        yield conn

def fetch_articles_by_ids(
    ids: List[str],
    interaction_ts: Optional[Sequence[Optional[int]]] = None,
    dwell_ms_list: Optional[Sequence[Optional[int]]] = None,
) -> List[Dict]:
    """
    Fetch articles by IDs with optional interaction data
    
    Args:
        ids: List of article IDs
        interaction_ts: Optional list of timestamps
        dwell_ms_list: Optional list of dwell times
    
    Returns:
        List of article dictionaries with fields:
        - id: Article ID
        - title: Article title
        - content: Article content
        - tags: List of tags
        - interaction_ts: Optional timestamp
        - dwell_ms: Optional dwell time
    """
    if not ids:
        return []

    q = """
      SELECT id::text, title, content, tags
      FROM articles
      WHERE id = ANY(%s::uuid[])
    """
    with get_conn() as conn:
        rows = conn.execute(q, (ids,)).fetchall()

    by_id: Dict[str, Dict] = {}
    for r in rows:
        aid = r[0]
        by_id[aid] = {
            "id": aid,
            "title": r[1],
            "content": r[2],
            "tags": r[3] or [],
        }

    out: List[Dict] = []
    use_ts = interaction_ts is not None and len(interaction_ts) == len(ids)
    use_dwell = dwell_ms_list is not None and len(dwell_ms_list) == len(ids)

    for idx, aid in enumerate(ids):
        a = by_id.get(str(aid))
        if not a:
            continue
        a = dict(a)
        if use_ts:
            ts_val = interaction_ts[idx]
            if ts_val is not None:
                a["interaction_ts"] = int(ts_val)
        if use_dwell:
            dwell_val = dwell_ms_list[idx] or 0
            a["dwell_ms"] = int(dwell_val)
        out.append(a)

    return out

def fetch_article_by_id(id_: str) -> Optional[Dict]:
    """
    Fetch single article by ID
    
    Args:
        id_: Article ID
    
    Returns:
        Article dictionary or None if not found
    """
    q = """
      SELECT id::text, title, content, tags
      FROM articles
      WHERE id = %s::uuid
    """
    with get_conn() as conn:
        row = conn.execute(q, (id_,)).fetchone()
    if not row:
        return None
    return {"id": row[0], "title": row[1], "content": row[2], "tags": row[3] or []}

def fetch_ads_by_ids(ids: List[str]) -> List[Dict]:
    """
    Fetch multiple ads by IDs
    
    Args:
        ids: List of ad IDs
    
    Returns:
        List of ad dictionaries with fields:
        - id: Ad ID
        - image: Image URL
        - link: Target URL
        - tags: List of tags
    """
    if not ids:
        return []
    q = """
      SELECT id::text, image, link, tags
      FROM ads
      WHERE id = ANY(%s::uuid[])
    """
    with get_conn() as conn:
        rows = conn.execute(q, (ids,)).fetchall()
    return [{"id": r[0], "image": r[1], "link": r[2], "tags": r[3] or []} for r in rows]