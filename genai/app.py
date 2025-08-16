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

load_dotenv()

app = FastAPI(title="News Gen-AI Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(
        status="ok",
        articles_index=index_exists("articles"),
        ads_index=index_exists("ads"),
        users_index=index_exists("users"),
    )

@app.post("/embed", response_model=EmbedResponse)
def embed(req: EmbedRequest):
    art_texts, art_meta = [], []
    ads_texts, ads_meta = [], []

    pending_ad_ids = []

    for it in req.items:
        if it.type == "article":
            if not it.text and not it.metadata:
                rec = fetch_article_by_id(it.id)
                if not rec:
                    print(f"[embed] article not found in DB id={it.id}")
                    continue
                t = article_text(rec["title"], rec["content"], rec["tags"])
                art_texts.append(t)
                art_meta.append({"id": it.id, "title": rec["title"], "tags": rec["tags"]})
                print(f"[embed] article fetched id={it.id} title={rec['title'][:60]!r} tags={rec['tags']}")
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
                print(f"[embed] article provided id={it.id} meta_keys={list((it.metadata or {}).keys())}")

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
                meta["timestamp"] = meta.get("timestamp") or datetime.now().isoformat()  # add freshness
                ads_texts.append(t)
                ads_meta.append(meta)

    if pending_ad_ids:
        recs = fetch_ads_by_ids(pending_ad_ids)
        by_id = {r["id"]: r for r in recs}
        for ad_id in pending_ad_ids:
            rec = by_id.get(ad_id)
            if not rec:
                print(f"[embed] ad not found in DB id={ad_id}")
                continue
            t = ad_text(rec["tags"])
            ads_texts.append(t)
            ads_meta.append({"id": ad_id, "tags": rec["tags"]})
            print(f"[embed] ad fetched id={ad_id} tags={rec['tags']}")

    if art_texts:
        upsert_texts("articles", art_texts, art_meta)
        print(f"[embed] articles_upserted={len(art_texts)} sample_meta_ids={[m.get('id') for m in art_meta[:3]]}")
    if ads_texts:
        upsert_texts("ads", ads_texts, ads_meta)
        print(f"[embed] ads_upserted={len(ads_texts)} sample_meta_ids={[m.get('id') for m in ads_meta[:3]]}")

    return EmbedResponse(ok=True, articles_upserted=len(art_texts), ads_upserted=len(ads_texts))


@app.post("/user/update", response_model=UserUpdateResponse)
def user_update(req: UserUpdateRequest):
    articles = req.articles or []

    if (not articles) and req.articleIds:
        # Pass timestamps/items so fetch can attach interaction_ts
        # If your request uses items [{id, ts}], derive ids and ts arrays here.
        ids = req.articleIds
        ts = getattr(req, "timestamps", None)
        articles = fetch_articles_by_ids(ids, interaction_ts=ts)
        print(f"[user/update] user={req.userId} fetched={len(articles)} ids={ids[:5]}")
        if articles[:1]:
            print(f"[user/update] sample_title={articles[0].get('title','')[:60]!r}")

    if not articles:
        print(f"[user/update] user={req.userId} no articles to build profile")
        return UserUpdateResponse(ok=False)

    upsert_user_profile(req.userId, articles)
    print(f"[user/update] user={req.userId} profile_upserted len_articles={len(articles)}")
    return UserUpdateResponse(ok=True)


@app.post("/ads/recommend", response_model=AdsRecommendResponse)
def ads_recommend(req: AdsRecommendRequest):
    # Support contextArticleId fetch on the backend
    context_article = req.contextArticle
    if (not context_article) and req.contextArticleId:
        context_article = fetch_article_by_id(req.contextArticleId)
        if not context_article:
            print(f"[ads/recommend] context_article not found id={req.contextArticleId}")

    ids = recommend_ads(
        k=max(1, min(20, req.k or 5)),
        user_id=req.userId,
        context_article=context_article,
    ) or []

    print(f"[ads/recommend] userId={req.userId} ctxId={req.contextArticleId} k={req.k} returned={len(ids)}")
    return AdsRecommendResponse(ads=ids)

@app.post("/reset", response_model=ResetResponse)
def reset():
    a = reset_index("articles")
    b = reset_index("ads")
    c = reset_index("users")
    return ResetResponse(articles_reset=a, ads_reset=b, users_reset=c)
