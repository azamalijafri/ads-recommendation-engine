"""
GenAI Backend API (FastAPI)

Core endpoints for content embedding, user profiles, and ad recommendations.

Endpoints:
- POST /embed: Upsert content into vector stores
- POST /user/update: Update user profile
- POST /ads/recommend: Get ad recommendations
- GET /health: Check service health
- POST /reset: Reset vector stores (dev only)
"""

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from datetime import datetime

from models.payloads import (
    EmbedRequest, EmbedResponse,
    UserUpdateRequest, UserUpdateResponse,
    AdsRecommendRequest, AdsRecommendResponse,
    HealthResponse, ResetResponse,
)
from services.vectorstore import index_exists, reset_index, upsert_texts
from services.text import article_text, ad_text
from services.user_profile import upsert_user_profile
from services.recommender import recommend_ads
from db import fetch_article_by_id, fetch_articles_by_ids, fetch_ads_by_ids

# Initialize environment
load_dotenv()

# Configure FastAPI app
app = FastAPI(title="News Gen-AI Backend")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health", response_model=HealthResponse)
def health():
    """
    Check service health status
    
    Returns:
        Health status for all vector stores
    """
    return HealthResponse(
        status="ok",
        articles_index=index_exists("articles"),
        ads_index=index_exists("ads"),
        users_index=index_exists("users"),
    )

@app.post("/embed", response_model=EmbedResponse)
def embed(req: EmbedRequest):
    """
    Upsert content into vector stores
    
    Args:
        req: EmbedRequest with items to process
    
    Returns:
        EmbedResponse with upsert counts
    """
    art_texts, art_meta = [], []
    ads_texts, ads_meta = [], []
    pending_ad_ids = []

    for it in req.items:
        if it.type == "article":
            if not it.text and not it.metadata:
                rec = fetch_article_by_id(it.id)
                if not rec:
                    continue
                t = article_text(rec["title"], rec["content"], rec["tags"])
                art_texts.append(t)
                art_meta.append({"id": it.id, "title": rec["title"], "tags": rec["tags"]})
            else:
                t = it.text or article_text(
                    (it.metadata or {}).get("title", ""),
                    (it.metadata or {}).get("content", ""),
                    (it.metadata or {}).get("tags", []),
                )
                meta = dict(it.metadata or {})
                meta["id"] = it.id
                art_texts.append(t)
                art_meta.append(meta)

        elif it.type == "ad":
            if not it.text and not it.metadata:
                pending_ad_ids.append(it.id)
            else:
                t = it.text or ad_text(
                    (it.metadata or {}).get("tags", []),
                    (it.metadata or {}).get("title", ""),
                    (it.metadata or {}).get("description", ""),
                )
                meta = dict(it.metadata or {})
                meta["id"] = it.id
                meta["timestamp"] = meta.get("timestamp") or datetime.now().isoformat()
                ads_texts.append(t)
                ads_meta.append(meta)

    if pending_ad_ids:
        recs = fetch_ads_by_ids(pending_ad_ids)
        by_id = {r["id"]: r for r in recs}
        for ad_id in pending_ad_ids:
            rec = by_id.get(ad_id)
            if rec:
                t = ad_text(rec["tags"])
                ads_texts.append(t)
                ads_meta.append({"id": ad_id, "tags": rec["tags"]})

    try:
        if art_texts:
            upsert_texts("articles", art_texts, art_meta)
        if ads_texts:
            upsert_texts("ads", ads_texts, ads_meta)
    except Exception as e:
        print(f"Embed error: {e}")
        return EmbedResponse(ok=False, articles_upserted=0, ads_upserted=0)

    return EmbedResponse(ok=True, articles_upserted=len(art_texts), ads_upserted=len(ads_texts))

@app.post("/user/update", response_model=UserUpdateResponse)
def user_update(req: UserUpdateRequest):
    """
    Update user profile from interactions
    
    Args:
        req: UserUpdateRequest with interaction data
    
    Returns:
        UserUpdateResponse with operation status
    """
    if req.items:
        ids = [it.id for it in req.items]
        ts = [int(it.ts) if isinstance(it.ts, int) else None for it in req.items]
        dwell = [int(it.dwell_ms or 0) for it in req.items]
        articles = fetch_articles_by_ids(ids, interaction_ts=ts, dwell_ms_list=dwell)
        if not articles:
            return UserUpdateResponse(ok=False)
        upsert_user_profile(req.userId, articles)
        return UserUpdateResponse(ok=True)

    articles = req.articles or []
    if (not articles) and req.articleIds:
        articles = fetch_articles_by_ids(req.articleIds, interaction_ts=req.timestamps)

    if not articles:
        return UserUpdateResponse(ok=False)

    upsert_user_profile(req.userId, articles)
    return UserUpdateResponse(ok=True)

@app.post("/ads/recommend", response_model=AdsRecommendResponse)
def ads_recommend(req: AdsRecommendRequest):
    """
    Get personalized ad recommendations
    
    Args:
        req: AdsRecommendRequest with query parameters
    
    Returns:
        AdsRecommendResponse with recommended ad IDs
    """
    context_article = None
    if req.contextArticleId:
        context_article = fetch_article_by_id(req.contextArticleId)

    ids = recommend_ads(
        k=max(1, min(20, req.k or 5)),
        user_id=req.userId,
        context_article=context_article,
    ) or []

    return AdsRecommendResponse(ads=ids)

@app.post("/reset", response_model=ResetResponse)
def reset():
    """
    Reset vector stores (development only)
    
    Returns:
        ResetResponse with reset status
    """
    a = reset_index("articles")
    b = reset_index("ads")
    c = reset_index("users")
    return ResetResponse(articles_reset=a, ads_reset=b, users_reset=c)