"""
Pydantic Models for GenAI Backend

Defines request/response schemas for:
- Content embedding operations
- User profile updates
- Ad recommendations
- System health checks

Models:
- EmbedItem: Single content item to embed
- EmbedRequest: Batch embedding request
- EmbedResponse: Embedding operation result
- InteractionItem: User-article interaction
- UserUpdateRequest: Profile update request
- UserUpdateResponse: Update acknowledgment
- AdsRecommendRequest: Recommendation query
- AdsRecommendResponse: Recommended ad IDs
- HealthResponse: System health status
- ResetResponse: Reset operation result
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class EmbedItem(BaseModel):
    """
    Single content item for embedding

    Args:
        type: Content type ("article" or "ad")
        id: Unique identifier
        text: Optional text to embed
        metadata: Optional additional data
    """
    type: str = Field(pattern="^(article|ad)$")
    id: str
    text: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class EmbedRequest(BaseModel):
    """
    Batch embedding request

    Args:
        items: List of content items to embed
    """
    items: List[EmbedItem]

class EmbedResponse(BaseModel):
    """
    Embedding operation result

    Args:
        ok: Operation success status
        articles_upserted: Count of processed articles
        ads_upserted: Count of processed ads
    """
    ok: bool
    articles_upserted: int = 0
    ads_upserted: int = 0

class InteractionItem(BaseModel):
    """
    User interaction with article

    Args:
        id: Article identifier
        ts: Optional timestamp
        dwell_ms: Optional dwell time
    """
    id: str
    ts: Optional[int] = None
    dwell_ms: Optional[int] = 0

class UserUpdateRequest(BaseModel):
    """
    User profile update request

    Args:
        userId: User identifier
        items: List of interactions (preferred)
        articles: Legacy article data
        articleIds: Legacy article IDs
        timestamps: Legacy timestamps
        interactionAt: Legacy interaction times
    """
    userId: str
    items: Optional[List[InteractionItem]] = None
    articles: Optional[List[Dict[str, Any]]] = None
    articleIds: Optional[List[str]] = None
    timestamps: Optional[List[int]] = None
    interactionAt: Optional[List[str]] = None

class UserUpdateResponse(BaseModel):
    """
    Profile update response

    Args:
        ok: Update success status
    """
    ok: bool

class AdsRecommendRequest(BaseModel):
    """
    Ad recommendation request

    Args:
        userId: Optional user identifier
        contextArticleId: Optional article ID
        contextArticle: Optional article data
        k: Number of recommendations
    """
    userId: Optional[str] = None
    contextArticleId: Optional[str] = None
    contextArticle: Optional[Dict[str, Any]] = None
    k: int = 5

class AdsRecommendResponse(BaseModel):
    """
    Ad recommendations

    Args:
        ads: List of recommended ad IDs
    """
    ads: List[str]

class HealthResponse(BaseModel):
    """
    System health status

    Args:
        status: Health status
        articles_index: Articles index status
        ads_index: Ads index status
        users_index: Users index status
    """
    status: str
    articles_index: bool
    ads_index: bool
    users_index: bool

class ResetResponse(BaseModel):
    """
    System reset result

    Args:
        articles_reset: Articles reset status
        ads_reset: Ads reset status
        users_reset: Users reset status
    """
    articles_reset: bool
    ads_reset: bool
    users_reset: bool