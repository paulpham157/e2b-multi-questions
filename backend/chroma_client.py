import os
import chromadb
from chromadb import Settings

_client = None


def get_client():
    global _client
    if _client is None:
        path = os.getenv("CHROMA_DIR", "./chroma_data")
        os.makedirs(path, exist_ok=True)
        _client = chromadb.PersistentClient(path=path, settings=Settings(allow_reset=False))
    return _client


def get_collection(name: str, metadata: dict | None = None):
    client = get_client()
    return client.get_or_create_collection(name=name, metadata=metadata or {})
