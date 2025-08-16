# services/user_profile.py
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timezone
from services.vectorstore import upsert_texts, load_store, save_store


# --- replace _parse_ts with a parser that accepts ISO or epoch ---
def _parse_ts_any(ts: Optional[Any]) -> Optional[datetime]:
    """
    Parse a timestamp into a datetime.
    Supports:
      - epoch seconds (int/float) or milliseconds (>=10^12)
      - ISO strings like: 2025-08-16T10:52:00+05:30, 2025-08-16T10:52:00, 2025-08-16
    Returns timezone-aware UTC datetime or None.
    """
    if ts is None:
        return None

    # Numeric epoch
    if isinstance(ts, (int, float)):
        try:
            if ts > 10**12:  # likely ms
                return datetime.fromtimestamp(ts / 1000.0, tz=timezone.utc)
            return datetime.fromtimestamp(ts, tz=timezone.utc)
        except Exception:
            return None

    if not isinstance(ts, str):
        return None

    s = ts.strip()
    if not s:
        return None

    fmts = [
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d",
    ]
    for fmt in fmts:
        try:
            dt = datetime.strptime(s, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except Exception:
            continue
    return None

# --- replace _sort_newest_first to prioritize interaction timestamps ---
def _article_sort_key(a: Dict[str, Any]) -> Tuple[bool, float]:
    """
    Newest-first using user interaction time.
    Priority:
      1) interaction_ts (epoch) or interaction_at (ISO)
      2) created_at / updated_at / published_at
      3) None -> sink
    Returns (is_none, unix_ts) for reverse=True sorting.
    """
    # 1) Interaction-based recency
    for k in ("interaction_ts", "interaction_at"):
        dt = _parse_ts_any(a.get(k))
        if dt is not None:
            return (False, dt.timestamp())
    # 2) Article timestamps (fallback)
    for k in ("created_at", "updated_at", "published_at"):
        dt = _parse_ts_any(a.get(k))
        if dt is not None:
            return (False, dt.timestamp())
    # 3) No time information
    return (True, float("-inf"))

def _sort_newest_first(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Sort newest-first by interaction timestamp when present, otherwise by article timestamps.
    """
    # Using a stable sort with a consistent tuple key; reverse=True puts newest first, None sinks.
    return sorted(articles, key=_article_sort_key, reverse=True)

def build_user_profile_doc(articles: List[Dict[str, Any]]) -> str:
    """Build a richer user profile with interest clustering"""
    articles_nf = _sort_newest_first(articles)
    
    # Cluster similar articles to find dominant interests
    from collections import defaultdict
    tag_counts = defaultdict(int)
    for a in articles_nf[:50]:  # limit to recent 50
        for tag in a.get("tags", [])[:5]:  # limit to top 5 tags per article
            tag_counts[tag.lower()] += 1
    
    # Get top 5 most frequent tags
    top_tags = sorted(tag_counts.items(), key=lambda x: -x[1])[:5]
    top_tags_str = ", ".join([t[0] for t in top_tags])
    
    # Build profile with emphasis on recent articles and top tags
    parts = []
    parts.append(f"User's Top Interests: {top_tags_str}")
    
    max_item_chars = 700
    max_doc_chars = 5000
    
    for idx, a in enumerate(articles_nf[:20]):  # limit to 20 most recent articles
        print(a.get("title"))
        title = (a.get("title") or "").strip()
        tags = ", ".join((a.get("tags") or []))
        content = (a.get("content") or "").strip()[:max_item_chars]
        
        # Higher weight for more recent articles
        # weight = 3 - min(idx, 2)  # 3 for first, 2 for second, 1 for rest
        weight = 1
        
        block = f"Recent Reading {idx+1}:\nTitle: {title}\nTags: {tags}\nContent: {content}\n---"
        parts.extend([block] * weight)
    
    doc = "\n".join(parts)
    return doc[:max_doc_chars]


def upsert_user_profile(user_id: str, articles: List[Dict[str, Any]]):
    """
    Deterministically replace the user's profile in the 'users' index.
    - Sorts articles newest-first inside the builder.
    - Removes any prior docs for this user, then inserts the new one.
    """
    if not user_id or not articles:
        print(f"[user/profile] skipped user={user_id} empty_articles={len(articles) if articles else 0}")
        return

    doc = build_user_profile_doc(articles)
    print(f"[user/profile] user={user_id} new_profile_chars={len(doc)} preview={doc[:120]!r}")
    print(doc)
    store = load_store("users")
    # Remove any existing profile docs for this user
    if store and getattr(store.docstore, "_dict", None):
        keys_to_delete = [k for k, d in store.docstore._dict.items() if d.metadata.get("id") == user_id]
        for k in keys_to_delete:
            del store.docstore._dict[k]
        save_store("users", store)

    # Insert the new profile doc
    upsert_texts("users", texts=[doc], metadatas=[{"id": user_id}])
    print(f"[user/profile] user={user_id} replaced_profile")
