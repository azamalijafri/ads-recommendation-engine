"""
Text Builders for Embedding

This module provides functions to create standardized text representations of content
for embedding and retrieval. It supports:
- Structured article text combining title, content and tags.
- Flexible ad text with optional fields and mandatory tags.
- Consistent formatting to improve embedding quality.

Functions:
- article_text: Creates complete article text for embedding.
- ad_text: Builds ad representation emphasizing tags.
"""

from typing import List, Optional

def article_text(title: str, content: str, tags: List[str]) -> str:
    """
    Create standardized text representation of an article.

    Args:
        title: Article headline
        content: Main article body text
        tags: List of topic tags

    Returns:
        Formatted string combining all components with labels
    """
    tags_s = ", ".join(tags or [])
    return f"{title}\n\n{content}\n\nTags: {tags_s}"


def ad_text(tags: List[str], title: Optional[str] = None, description: Optional[str] = None) -> str:
    """
    Create standardized text representation of an ad.

    Args:
        tags: List of category/brand tags (required)
        title: Optional ad title
        description: Optional descriptive text

    Returns:
        Formatted string with labeled components
    """
    parts: List[str] = []
    if title:
        parts.append(f"Title: {title}")
    if description:
        parts.append(f"Description: {description}")
    if tags:
        parts.append(f"Tags: {', '.join(tags)}")
    return "\n".join(parts)