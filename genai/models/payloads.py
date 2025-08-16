from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class EmbedItem(BaseModel):
    type: str = Field(pattern="^(article|ad)$")
    id: str
    text: Optional[str] = None           # optional direct text
    metadata: Optional[Dict[str, Any]] = None  # optional: title/content/tags

class EmbedRequest(BaseModel):
    items: List[EmbedItem]

class EmbedResponse(BaseModel):
    ok: bool
    articles_upserted: int = 0
    ads_upserted: int = 0

class UserUpdateRequest(BaseModel):
    userId: str = Field(..., description="UUID for the user")
    # Either pass fully populated articles OR articleIds (+ optional timestamps)
    articles: Optional[List[Dict[str, Any]]] = Field(None, description="List of article objects with title/content/tags and optional timestamps")
    articleIds: Optional[List[str]] = Field(None, description="List of article IDs, newest-first by interaction time")
    timestamps: Optional[List[int]] = Field(None, description="Epoch seconds aligned with articleIds (interaction time)")
    # Optional: allow ISO strings instead of epoch
    interactionAt: Optional[List[str]] = Field(None, description="ISO timestamps aligned with articleIds (alternative to timestamps)")

class UserUpdateResponse(BaseModel):
    ok: bool

class UserUpdateResponse(BaseModel):
    ok: bool

class AdsRecommendRequest(BaseModel):
    userId: Optional[str] = None
    contextArticleId: Optional[str] = None
    # Legacy/optional: allow passing full object if caller already has it
    contextArticle: Optional[Dict[str, Any]] = None
    k: int = 5

class AdsRecommendResponse(BaseModel):
    ads: List[str]

class HealthResponse(BaseModel):
    status: str
    articles_index: bool
    ads_index: bool
    users_index: bool

class ResetResponse(BaseModel):
    articles_reset: bool
    ads_reset: bool
    users_reset: bool
