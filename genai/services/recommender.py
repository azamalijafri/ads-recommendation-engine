"""
Recommender Service for Ads

This module provides functions to recommend ads to users based on their profile,
recent activity, and the context of the current article. It supports:
- Personalized recommendations using user profiles and tag frequencies
- Contextual recommendations based on the current article
- Fallback to diverse/random ads if no personalization is possible
- Tracking of recently shown ads to avoid repetition

Functions:
- recommend_ads: Main recommendation entry point
- _get_personalized_ads: Generates personalized recommendations
- _get_context_relevant_ads: Gets context-based recommendations
- _is_profile_ready: Checks if user profile is ready
- _cleanup_old_history: Maintains ad history size
- _docs_to_ids: Extracts document IDs
- _get_tag_frequencies: Extracts tag frequencies
- _score_ads_by_tag_relevance: Scores ads by tag relevance
- _get_user_profile_content: Retrieves user profile

Constants:
- MAX_HISTORY_SIZE: Maximum number of ads to track per user (100)
- MIN_PROFILE_ARTICLES: Minimum articles required for profile personalization (5)
"""

from typing import List, Optional, Dict, Any, Set, Tuple
from langchain.docstore.document import Document
from services.vectorstore import retriever, load_store, random_ids_from_store
from services.text import article_text
from datetime import datetime
from collections import defaultdict
import logging

# Track recently shown ads per user
USER_AD_HISTORY: Dict[str, Set[str]] = {}
MAX_HISTORY_SIZE = 100
MIN_PROFILE_ARTICLES = 5  # Minimum articles needed before personalization

def _docs_to_ids(docs: List[Document], k: int) -> List[str]:
    """
    Extract up to k ad IDs from a list of Document objects.

    Args:
        docs: List of Document objects.
        k: Maximum number of IDs to return.

    Returns:
        List of ad IDs as strings.
    """
    out: List[str] = []
    for d in docs:
        _id = d.metadata.get("id") or d.metadata.get("uuid") or d.metadata.get("pk")
        if _id:
            out.append(_id)
        if len(out) >= k:
            break
    return out

def _cleanup_old_history():
    """
    Trims the USER_AD_HISTORY for each user to the last MAX_HISTORY_SIZE items.
    """
    global USER_AD_HISTORY
    for user_id in list(USER_AD_HISTORY.keys()):
        if len(USER_AD_HISTORY[user_id]) > MAX_HISTORY_SIZE:
            items = list(USER_AD_HISTORY[user_id])
            USER_AD_HISTORY[user_id] = set(items[-MAX_HISTORY_SIZE:])

def _is_profile_ready(user_id: str) -> bool:
    """
    Checks if a user's profile has enough articles for personalized recommendations.

    Args:
        user_id: The user's unique identifier.

    Returns:
        True if the profile is ready, False otherwise.
    """
    store = load_store("users")
    if store is None:
        return False

    for doc in store.docstore._dict.values():
        if doc.metadata.get("id") == user_id:
            # Count the number of articles referenced in the profile
            article_count = doc.page_content.count("Title:")
            return article_count >= MIN_PROFILE_ARTICLES
    return False

def _get_context_relevant_ads(k: int, context_article: Dict[str, Any], exclude_ids: Set[str]) -> List[str]:
    """
    Retrieves up to k ads relevant to the current article context, first trying to exclude already shown ads,
    but falling back to including them if not enough relevant ads are available.

    Args:
        k: Number of ads to recommend.
        context_article: Dictionary with article details (title, content, tags).
        exclude_ids: Set of ad IDs to exclude (unless not enough ads are available).

    Returns:
        List of recommended ad IDs.
    """
    q = article_text(
        context_article.get("title", ""),
        context_article.get("content", ""),
        context_article.get("tags", []),
    )

    # Get more candidates than we need to account for exclusions
    ads_ret = retriever("ads", k=k*2)
    if not ads_ret:
        return []

    ads_docs = ads_ret.get_relevant_documents(f"Current Article: {q}")
    if not ads_docs:
        return []

    # First pass - try to exclude already shown ads
    scored_ads = []
    for doc in ads_docs:
        _id = doc.metadata.get("id") or doc.metadata.get("uuid") or doc.metadata.get("pk")
        if not _id:
            continue

        if _id in exclude_ids:
            continue

        score = doc.metadata.get("score", 0)

        # Add freshness bonus
        ts = doc.metadata.get("timestamp")
        if ts:
            try:
                dt = datetime.fromisoformat(ts)
                freshness = (dt - datetime(1970,1,1)).total_seconds() / 86400
                score += freshness * 0.1
            except:
                pass

        scored_ads.append((score, _id))

    # If we have enough ads after exclusion, return them
    if len(scored_ads) >= k:
        scored_ads.sort(reverse=True, key=lambda x: x[0])
        return [ad_id for score, ad_id in scored_ads[:k]]

    # Second pass - include previously excluded ads if we don't have enough
    fallback_ads = []
    for doc in ads_docs:
        _id = doc.metadata.get("id") or doc.metadata.get("uuid") or doc.metadata.get("pk")
        if not _id:
            continue

        score = doc.metadata.get("score", 0)

        # Add freshness bonus
        ts = doc.metadata.get("timestamp")
        if ts:
            try:
                dt = datetime.fromisoformat(ts)
                freshness = (dt - datetime(1970,1,1)).total_seconds() / 86400
                score += freshness * 0.1
            except:
                pass

        fallback_ads.append((score, _id))

    # Sort and return top k, potentially including previously excluded ads
    fallback_ads.sort(reverse=True, key=lambda x: x[0])
    return [ad_id for score, ad_id in fallback_ads[:k]]

def _get_personalized_ads(k: int, user_id: str, exclude_ids: Set[str]) -> List[str]:
    """
    Retrieves up to k personalized ad recommendations for a user, based on their profile.

    Args:
        k: Number of ads to recommend.
        user_id: The user's unique identifier.
        exclude_ids: Set of ad IDs to exclude.

    Returns:
        List of recommended ad IDs.
    """
    profile_text = _get_user_profile_content(user_id)
    if not profile_text:
        return []

    tag_freq = _get_tag_frequencies(profile_text)
    ads_ret = retriever("ads", k=k*5)
    if not ads_ret:
        return []

    ads_docs = ads_ret.get_relevant_documents(f"User Profile: {profile_text}")
    if not ads_docs:
        return []

    # Score and select ads
    scored_ads = _score_ads_by_tag_relevance(ads_docs, tag_freq)
    scored_ads.sort(reverse=True, key=lambda x: x[0])


    final_ads = []
    tag_counts = defaultdict(int)

    for score, doc in scored_ads:
        _id = doc.metadata.get("id") or doc.metadata.get("uuid") or doc.metadata.get("pk")
        if not _id or _id in exclude_ids:
            continue

        doc_tags = set()
        if doc.metadata.get("tags"):
            doc_tags.update(t.lower().strip() for t in doc.metadata.get("tags", []))

        best_tag = None
        best_tag_score = 0
        for tag in doc_tags:
            if tag in tag_freq and tag_freq[tag] > best_tag_score:
                best_tag = tag
                best_tag_score = tag_freq[tag]

        if best_tag:
            desired_count = max(1, int(tag_freq[best_tag] * k * 2))
            if tag_counts[best_tag] < desired_count:
                final_ads.append(_id)
                tag_counts[best_tag] += 1
                if len(final_ads) >= k:
                    break

    if len(final_ads) < k:
        for score, doc in scored_ads:
            _id = doc.metadata.get("id") or doc.metadata.get("uuid") or doc.metadata.get("pk")
            if not _id:
                continue
            if _id not in final_ads:
                final_ads.append(_id)
                if len(final_ads) >= k:
                    break

    return final_ads[:k]

def _get_tag_frequencies(profile_text: str) -> Dict[str, float]:
    """
    Extracts tag frequencies from a user's profile text.

    Args:
        profile_text: The user's profile content.

    Returns:
        Dictionary mapping tags to their frequency/weight.
    """
    if not profile_text:
        return {}

    # Parse the "User's Top Interests" line
    freq = defaultdict(float)
    lines = profile_text.split('\n')
    if lines and lines[0].startswith("User's Top Interests:"):
        tags_line = lines[0].replace("User's Top Interests:", "").strip()
        tags = [t.strip().lower() for t in tags_line.split(',')]

        # Give higher weight to tags mentioned earlier
        for i, tag in enumerate(tags):
            freq[tag] = 1.0 / (i + 1)  # First tag gets weight 1, second 0.5, etc

    # Also count tags in the profile content
    for line in lines[1:]:
        if line.startswith("Tags:"):
            tags = [t.strip().lower() for t in line.replace("Tags:", "").split(',')]
            for tag in tags:
                freq[tag] += 0.2  # Smaller weight for mentions in content

    return dict(freq)

def _score_ads_by_tag_relevance(ads: List[Document], tag_freq: Dict[str, float]) -> List[Tuple[float, Document]]:
    """
    Scores ads based on how well their tags match the user's frequent tags.

    Args:
        ads: List of ad Document objects.
        tag_freq: Dictionary of tag frequencies from the user profile.

    Returns:
        List of (score, Document) tuples.
    """
    scored = []

    for doc in ads:
        score = 0.0
        doc_tags = set()

        # Get tags from metadata
        if doc.metadata.get("tags"):
            doc_tags.update(t.lower().strip() for t in doc.metadata.get("tags", []))

        # Get tags from content (if any)
        content = doc.page_content.lower()
        if "tags:" in content:
            tags_part = content.split("tags:")[1].split("\n")[0]
            doc_tags.update(t.strip() for t in tags_part.split(','))

        # Calculate relevance score
        for tag in doc_tags:
            score += tag_freq.get(tag, 0)

        # Add freshness bonus
        ts = doc.metadata.get("timestamp")
        if ts:
            try:
                dt = datetime.fromisoformat(ts)
                freshness = (dt - datetime(1970,1,1)).total_seconds() / 86400
                score += freshness * 0.1
            except:
                pass

        scored.append((score, doc))

    return scored

def _get_user_profile_content(user_id: str) -> Optional[str]:
    """
    Retrieves the profile content for a given user.

    Args:
        user_id: The user's unique identifier.

    Returns:
        The profile content as a string, or None if not found.
    """
    store = load_store("users")
    if store is None:
        return None
    for doc in store.docstore._dict.values():
        if doc.metadata.get("id") == user_id:
            return doc.page_content
    return None

def recommend_ads(k: int, user_id: Optional[str] = None, context_article: Optional[Dict[str, Any]] = None) -> List[str]:
    """
    Main entry point to recommend up to k ads for a user, optionally using context.

    Args:
        k: Number of ads to recommend.
        user_id: The user's unique identifier (optional).
        context_article: Dictionary with article details (optional).

    Returns:
        List of recommended ad IDs.
    """
    _cleanup_old_history()
    exclude_ids = USER_AD_HISTORY.get(user_id, set()) if user_id else set()

    # Case 1: No user ID - return random/diverse ads
    if not user_id:
        print("No user_id provided. Returning random/diverse ads.")
        store = load_store("ads")
        if store:
            all_ads = list(store.docstore._dict.values())
            result = _docs_to_ids(all_ads[:k*2], k)
            print(f"Recommended ad IDs: {result}")
            return result
        print("No ad store found.")
        return []

    # Case 2: User exists but profile not ready - use context article if available
    if not _is_profile_ready(user_id):
        print(f"User {user_id} profile not ready.")
        if context_article:
            print(f"Using context article for user {user_id}.")
            ads = _get_context_relevant_ads(k, context_article, exclude_ids)
            if ads:
                if user_id not in USER_AD_HISTORY:
                    USER_AD_HISTORY[user_id] = set()
                USER_AD_HISTORY[user_id].update(ads)
                print(f"Recommended context-based ad IDs for user {user_id}: {ads}")
                return ads
        # Fallback to diverse sampling if no context article
        print(f"No context article for user {user_id}. Returning random/diverse ads.")
        store = load_store("ads")
        if store:
            all_ads = list(store.docstore._dict.values())
            result = _docs_to_ids(all_ads[:k*2], k)
            print(f"Recommended ad IDs: {result}")
            return result
        print("No ad store found.")
        return []

    # Case 3: Profile is ready - use personalized recommendations
    print(f"User {user_id} profile ready. Using personalized recommendations.")
    ads = _get_personalized_ads(k, user_id, exclude_ids)
    if ads:
        if user_id not in USER_AD_HISTORY:
            USER_AD_HISTORY[user_id] = set()
        USER_AD_HISTORY[user_id].update(ads)
        print(f"Recommended personalized ad IDs for user {user_id}: {ads}")
        return ads

    # Final fallback
    print(f"Personalized recommendations failed for user {user_id}. Returning random/diverse ads.")
    store = load_store("ads")
    if store:
        all_ads = list(store.docstore._dict.values())
        result = _docs_to_ids(all_ads[:k*2], k)
        print(f"Recommended ad IDs: {result}")
        return result
    print("No ad store found.")
    return []
