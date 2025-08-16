from typing import List, Optional, Dict, Any
from langchain.docstore.document import Document
from services.vectorstore import retriever, load_store, random_ids_from_store
from services.text import article_text
from datetime import datetime

def _docs_to_ids(docs: List[Document], k: int) -> List[str]:
    out: List[str] = []
    for d in docs:
        _id = d.metadata.get("id") or d.metadata.get("uuid") or d.metadata.get("pk")
        if _id:
            out.append(_id)
        if len(out) >= k:
            break
    return out

def _get_user_profile_content(user_id: str) -> Optional[str]:
    store = load_store("users")
    if store is None:
        return None
    for doc in store.docstore._dict.values():
        if doc.metadata.get("id") == user_id:
            return doc.page_content
    return None


def recommend_ads(k: int, user_id: Optional[str] = None, context_article: Optional[Dict[str, Any]] = None) -> List[str]:
    # 1) Hybrid approach - combine user and context signals when available
    query_texts = []
    
    if user_id:
        profile_text = _get_user_profile_content(user_id)
        if profile_text:
            query_texts.append(f"User Profile: {profile_text}")
    
    if context_article:
        q = article_text(
            context_article.get("title", ""),
            context_article.get("content", ""),
            context_article.get("tags", []),
        )
        query_texts.append(f"Current Context: {q}")
    
    # If we have any signals, use them
    if query_texts:
        combined_query = "\n\n".join(query_texts)
        print(f"[recommend] combined_query_len={len(combined_query)}")
        
        ads_ret = retriever("ads", k=k*2)  # get extra candidates for filtering
        if ads_ret:
            ads_docs = ads_ret.get_relevant_documents(combined_query)
            
            # Add freshness scoring - prefer newer ads
            scored_docs = []
            for doc in ads_docs:
                freshness_score = 0
                ts = doc.metadata.get("timestamp")
                if ts:
                    try:
                        # Higher score for newer ads (1 point per day since epoch)
                        dt = datetime.fromisoformat(ts)
                        freshness_score = (dt - datetime(1970,1,1)).total_seconds() / 86400
                    except:
                        pass
                
                # Combine relevance score (from retriever) with freshness
                combined_score = doc.metadata.get("score", 0) + (freshness_score * 0.1)
                scored_docs.append((combined_score, doc))
            
            # Sort by combined score and take top k
            scored_docs.sort(reverse=True, key=lambda x: x[0])
            ids = _docs_to_ids([d for _, d in scored_docs], k)
            
            if ids:
                print(f"[recommend] recommended_ids={ids}")
                return ids

    # Fallback to diversity sampling rather than pure random
    store = load_store("ads")
    if store:
        # Get all ads and sample diverse ones
        all_ads = list(store.docstore._dict.values())
        if all_ads:
            # Sort by recency if possible
            try:
                all_ads.sort(
                    key=lambda x: datetime.fromisoformat(x.metadata.get("timestamp", "")) 
                    if x.metadata.get("timestamp") else datetime.min,
                    reverse=True
                )
            except:
                pass
            
            # Take most recent k if available
            ids = _docs_to_ids(all_ads[:k*2], k)
            if ids:
                return ids

    return []