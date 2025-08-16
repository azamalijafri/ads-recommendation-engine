from typing import List, Optional

def article_text(title: str, content: str, tags: List[str]) -> str:
    tags_s = ", ".join(tags or [])
    return f"{title}\n\n{content}\n\nTags: {tags_s}"

def ad_text(tags: List[str], title: Optional[str] = None, description: Optional[str] = None) -> str:
    """Enrich ad representation with more semantic information"""
    parts = []
    if title:
        parts.append(f"Title: {title}")
    if description:
        parts.append(f"Description: {description}")
    if tags:
        parts.append(f"Tags: {', '.join(tags)}")
    return "\n".join(parts)
