import os
from typing import List, Optional, Dict, Any
from langchain_community.vectorstores import FAISS
from langchain_huggingface.embeddings import HuggingFaceEmbeddings

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
DATA_DIR = os.getenv("VECTORSTORE_DIR", "./data/vector_store")

PATHS = {
    "articles": os.path.join(DATA_DIR, "articles.faiss"),
    "ads": os.path.join(DATA_DIR, "ads.faiss"),
    "users": os.path.join(DATA_DIR, "users.faiss"),
}

def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)

def get_embeddings():
    return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

def load_store(name: str) -> Optional[FAISS]:
    path = PATHS[name]
    if os.path.exists(path):
        return FAISS.load_local(path, get_embeddings(), allow_dangerous_deserialization=True)
    return None

def save_store(name: str, store: FAISS):
    ensure_dir(DATA_DIR)
    store.save_local(PATHS[name])

def upsert_texts(name: str, texts: List[str], metadatas: Optional[List[Dict[str, Any]]] = None):
    if not texts:
        return
    store = load_store(name)
    if store is None:
        store = FAISS.from_texts(texts, get_embeddings(), metadatas=metadatas)
    else:
        store.add_texts(texts, metadatas=metadatas)
    save_store(name, store)

def retriever(name: str, k: int = 5):
    store = load_store(name)
    if store is None:
        return None
    return store.as_retriever(search_kwargs={"k": k})

def index_exists(name: str) -> bool:
    return os.path.exists(PATHS[name])

def reset_index(name: str) -> bool:
    p = PATHS[name]
    if os.path.exists(p):
        os.remove(p)
        return True
    return False

def random_ids_from_store(name: str, k: int) -> List[str]:
    store = load_store(name)
    if store is None:
        return []
    docs = store.docstore._dict  # {internal_id: Document}
    import random
    vals = list(docs.values())
    random.shuffle(vals)
    out: List[str] = []
    for d in vals:
        _id = d.metadata.get("id") or d.metadata.get("uuid") or d.metadata.get("pk")
        if _id:
            out.append(_id)
        if len(out) >= k:
            break
    return out
