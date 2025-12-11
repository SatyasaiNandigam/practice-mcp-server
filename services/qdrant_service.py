from qdrant_client import QdrantClient, AsyncQdrantClient
from qdrant_client.models import VectorParams, Distance

class QdrantService:
    def __init__(self, url: str = "http://localhost:6333"):
        self.client = QdrantClient(url=url, timeout=30)
        self.aclient = AsyncQdrantClient(url=url, timeout=30)
        
    
    def get_client(self):
        return self.client
    
    def get_aclient(self):
        return self.aclient
    
    def ensure_collection(self, collection_name: str, dim: int):
        if not self.client.collection_exists(collection_name):
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=dim, distance=Distance.COSINE)
            )
    