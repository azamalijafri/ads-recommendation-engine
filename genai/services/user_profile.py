"""
User Profile Builder (Frequency-Based)

This module builds user profile documents by analyzing article interactions and
tag frequencies. Key features:
- Frequency-based profile building with tag weighting
- Dwell time and recency considerations
- Configurable thresholds for tag inclusion
- Profile size limits to control output length

Functions:
- upsert_user_profile: Main entry point to build/update user profiles
- build_user_profile_doc: Creates profile document from articles
- _build_simple_profile: Core profile construction logic
- _get_block_text: Formats individual article blocks
- _parse_ts_any: Helper for timestamp parsing
- _article_sort_key: Sorting key for articles
- _sort_newest_first: Sorts articles by recency
- _has_any_dwell: Checks for dwell time data
- _qualified: Determines if article meets inclusion criteria
- _primary_tag: Extracts primary tag from list

"""
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timezone
from collections import defaultdict
from services.vectorstore import upsert_texts, load_store, save_store

# Configuration parameters
TAG_MIN_OCCURRENCES = 3           # Minimum tag occurrences to include
TAG_MIN_DWELL_MS = 2000           # Minimum dwell time per tag (milliseconds)
MAX_DOC_CHARS = 4000              # Maximum profile document length
MAX_ITEM_CHARS = 400              # Maximum content length per article
TOPIC_MAX_REPEATS = 5             # Maximum repeats per topic
DROPOUT_DWELL_MS = 2000           # Minimum dwell time to qualify article
SAFE_MODE_ALLOW_WITHOUT_DWELL = True  # Whether to include articles without dwell data

def _parse_ts_any(ts: Optional[Any]) -> Optional[datetime]:
    """
    Parses various timestamp formats into datetime objects.
    
    Args:
        ts: Timestamp in various formats (int, float, str, None)
        
    Returns:
        datetime object in UTC timezone, or None if parsing fails
        
    Supported formats:
    - Unix timestamp (seconds or milliseconds)
    - ISO 8601 strings (with/without timezone)
    - Date strings in common formats
    """
    if ts is None:
        return None
    if isinstance(ts, (int, float)):
        try:
            if ts > 10**12:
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

def _article_sort_key(a: Dict[str, Any]) -> Tuple[bool, float]:
    """
    Creates a sorting key for articles based on timestamp fields.
    
    Args:
        a: Article dictionary
        
    Returns:
        Tuple where first element indicates if timestamp was found,
        and second element is the timestamp value or negative infinity
    """
    for k in ("interaction_ts", "interaction_at"):
        dt = _parse_ts_any(a.get(k))
        if dt is not None:
            return False, dt.timestamp()
    for k in ("created_at", "updated_at", "published_at"):
        dt = _parse_ts_any(a.get(k))
        if dt is not None:
            return False, dt.timestamp()
    return True, float("-inf")

def _sort_newest_first(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Sorts articles by recency using available timestamp fields.
    
    Args:
        articles: List of article dictionaries
        
    Returns:
        List of articles sorted newest to oldest
    """
    return sorted(articles, key=_article_sort_key, reverse=True)

def _has_any_dwell(articles: List[Dict[str, Any]]) -> bool:
    """
    Checks if any article in the list has dwell time data.
    
    Args:
        articles: List of article dictionaries
        
    Returns:
        True if any article has dwell_ms > 0, False otherwise
    """
    for a in articles:
        if int(a.get("dwell_ms") or 0) > 0:
            return True
    return False

def _qualified(a: Dict[str, Any], safe_mode: bool) -> bool:
    """
    Determines if an article meets the inclusion criteria.
    
    Args:
        a: Article dictionary
        safe_mode: Whether to bypass dwell time checks
        
    Returns:
        True if article should be included in profile, False otherwise
    """
    if safe_mode:
        return True
    dwell_ms = int(a.get("dwell_ms") or 0)
    return dwell_ms >= DROPOUT_DWELL_MS

def _primary_tag(tags: List[str]) -> str:
    """
    Extracts the primary tag from a list of tags.
    
    Args:
        tags: List of tag strings
        
    Returns:
        First tag in lowercase, or empty string if no tags
    """
    if not tags:
        return ""
    return (tags[0] or "").strip().lower()

def _get_block_text(article: Dict[str, Any]) -> str:
    """
    Formats an article into a standardized text block for the profile.
    
    Args:
        article: Article dictionary with title, tags, and content
        
    Returns:
        Formatted string with title, tags, and truncated content
    """
    title = (article.get("title") or "").strip()
    tags = article.get("tags") or []
    tags_str = ", ".join(tags)
    content = (article.get("content") or "").strip()[:MAX_ITEM_CHARS]
    return f"Title: {title}\nTags: {tags_str}\nContent: {content}\n---"

def _build_simple_profile(articles: List[Dict[str, Any]]) -> str:
    """
    Constructs the user profile document from qualified articles.
    
    Args:
        articles: List of article interaction dictionaries
        
    Returns:
        Complete profile document as a formatted string
    """
    parts: List[str] = []
    safe_mode = SAFE_MODE_ALLOW_WITHOUT_DWELL and (not _has_any_dwell(articles))

    qualified_articles = [
        a for a in articles
        if _qualified(a, safe_mode) and len(a.get("tags") or []) > 0
    ]

    # Enhanced tag tracking
    tag_counts = defaultdict(int)
    tag_dwell = defaultdict(int)
    tag_articles = defaultdict(list)
    
    for a in qualified_articles:
        for tag in set(t.lower().strip() for t in a.get("tags") or []):
            tag_counts[tag] += 1
            tag_dwell[tag] += int(a.get("dwell_ms") or 0)
            tag_articles[tag].append(a)

    # Calculate tag weights (combination of frequency and dwell time)
    total_qualified = len(qualified_articles)
    tag_weights = {}
    for tag in tag_counts:
        freq_weight = tag_counts[tag] / total_qualified
        dwell_weight = min(tag_dwell[tag] / (TAG_MIN_DWELL_MS * 5), 1.0)
        tag_weights[tag] = 0.7 * freq_weight + 0.3 * dwell_weight

    # Select tags meeting minimum requirements
    approved_tags = [
        tag for tag in tag_weights
        if tag_counts[tag] >= TAG_MIN_OCCURRENCES 
        and tag_dwell[tag] >= TAG_MIN_DWELL_MS
    ]

    # Build profile content with weighted tags
    for tag in sorted(approved_tags, key=lambda t: -tag_weights[t]):
        articles_for_tag = _sort_newest_first(tag_articles[tag])
        repeats = min(len(articles_for_tag), TOPIC_MAX_REPEATS)
        
        for article in articles_for_tag[:repeats]:
            block = _get_block_text(article)
            if len('\n'.join(parts + [block])) > MAX_DOC_CHARS:
                break
            parts.append(block)

    # Fallback for empty profiles
    if not parts:
        for a in qualified_articles[:5]:
            block = _get_block_text(a)
            if len('\n'.join(parts + [block])) > MAX_DOC_CHARS:
                break
            parts.append(block)

    # Enhanced header with explicit tag weights
    top_tags = sorted(tag_weights.items(), key=lambda x: -x[1])[:10]
    header_lines = [
        "User Interest Tags (weighted):",
        *[f"- {tag}: {weight:.2f}" for tag, weight in top_tags],
        "\nProfile Content:"
    ]
    header = "\n".join(header_lines)

    if not parts:
        return header[:MAX_DOC_CHARS]

    doc = f"{header}\n" + "\n".join(parts)
    return doc[:MAX_DOC_CHARS]

def build_user_profile_doc(articles: List[Dict[str, Any]]) -> str:
    """
    Builds a complete user profile document from articles.
    
    Args:
        articles: List of article interaction dictionaries
        
    Returns:
        Formatted profile document string
    """
    articles_nf = _sort_newest_first(articles)
    return _build_simple_profile(articles_nf)

def upsert_user_profile(user_id: str, articles: List[Dict[str, Any]]):
    """
    Main entry point - builds and stores a user profile.
    
    Args:
        user_id: Unique user identifier
        articles: List of article interaction dictionaries
        
    Processes:
    1. Builds profile document from articles
    2. Clears existing profile for user
    3. Upserts new profile to vector store
    """
    if not user_id or not articles:
        print(f"[user/profile] skipped user={user_id} empty_articles={len(articles) if articles else 0}")
        return
    doc = build_user_profile_doc(articles)
    print(f"[user/profile] user={user_id} new_profile_chars={len(doc)} preview={doc[:120]!r}")

    store = load_store("users")
    if store and getattr(store.docstore, "_dict", None):
        keys_to_delete = [k for k, d in store.docstore._dict.items() if d.metadata.get("id") == user_id]
        for k in keys_to_delete:
            del store.docstore._dict[k]
        save_store("users", store)

    upsert_texts("users", texts=[doc], metadatas=[{"id": user_id}])
    print(f"[user/profile] user={user_id} replaced_profile")