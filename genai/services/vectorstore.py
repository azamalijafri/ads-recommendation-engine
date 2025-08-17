"""
Vector Store Utilities (FAISS + HF Embeddings)
----------------------------------------------
Provides helpers to manage FAISS indexes with HuggingFace embeddings.

Functions:
- load_store: Load existing FAISS store
- save_store: Save store to disk
- upsert_texts: Add/update texts in store
- retriever: Create document retriever
- index_exists: Check if store exists
- reset_index: Delete store
- random_ids_from_store: Get random document IDs
"""

import os
from typing import List, Optional, Dict, Any
from langchain_community.vectorstores import FAISS
from langchain_huggingface.embeddings import HuggingFaceEmbeddings

# Configuration via environment variables
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
DATA_DIR = os.getenv("VECTORSTORE_DIR", "./data/vector_store")

# Per-domain store paths
PATHS = {
    "articles": os.path.join(DATA_DIR, "articles.faiss"),
    "ads": os.path.join(DATA_DIR, "ads.faiss"),
    "users": os.path.join(DATA_DIR, "users.faiss"),
}

def ensure_dir(path: str):
    """Ensure directory exists."""
    os.makedirs(path, exist_ok=True)

def get_embeddings():
    """Get HuggingFace embeddings model."""
    return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

def load_store(name: str) -> Optional[FAISS]:
    """
    Load FAISS store from disk.
    
    Args:
        name: Store name ("articles", "ads", "users")
    
    Returns:
        FAISS instance or None if not exists
    """
    path = PATHS[name]
    if os.path.exists(path):
        return FAISS.load_local(path, get_embeddings(), allow_dangerous_deserialization=True)
    return None

def save_store(name: str, store: FAISS):
    """
    Save FAISS store to disk.
    
    Args:
        name: Store name
        store: FAISS instance to save
    """
    ensure_dir(DATA_DIR)
    store.save_local(PATHS[name])

def upsert_texts(name: str, texts: List[str], metadatas: Optional[List[Dict[str, Any]]] = None):
    """
    Add/update texts in store.
    
    Args:
        name: Store name
        texts: List of text strings
        metadatas: Optional metadata for each text
    """
    if not texts:
        return
    store = load_store(name)
    if store is None:
        store = FAISS.from_texts(texts, get_embeddings(), metadatas=metadatas)
    else:
        store.add_texts(texts, metadatas=metadatas)
    save_store(name, store)

def retriever(name: str, k: int = 5):
    """
    Create document retriever.
    
    Args:
        name: Store name
        k: Number of results to return
    
    Returns:
        Retriever instance or None
    """
    store = load_store(name)
    if store is None:
        return None
    return store.as_retriever(search_kwargs={"k": k})

def index_exists(name: str) -> bool:
    """
    Check if store exists.
    
    Args:
        name: Store name
    
    Returns:
        True if store exists, False otherwise
    """
    return os.path.exists(PATHS[name])

def reset_index(name: str) -> bool:
    """
    Delete store.
    
    Args:
        name: Store name
    
    Returns:
        True if deleted, False otherwise
    """
    p = PATHS[name]
    if os.path.exists(p):
        try:
            if os.path.isdir(p):
                import shutil
                shutil.rmtree(p)
            else:
                os.remove(p)
            return True
        except Exception:
            return False
    return False

def random_ids_from_store(name: str, k: int) -> List[str]:
    """
    Get random document IDs.
    
    Args:
        name: Store name
        k: Max number of IDs to return
    
    Returns:
        List of document IDs
    """
    store = load_store(name)
    if store is None:
        return []
    docs = store.docstore._dict
    import random as _random
    vals = list(docs.values())
    _random.shuffle(vals)
    out: List[str] = []
    for d in vals:
        _id = d.metadata.get("id") or d.metadata.get("uuid") or d.metadata.get("pk")
        if _id:
            out.append(_id)
        if len(out) >= k:
            break
    return out