from llama_index.core import VectorStoreIndex
from llama_index.vector_stores.qdrant import QdrantVectorStore
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.core import Document
from services.qdrant_service import QdrantService
from qdrant_client.http.models import PointStruct
import sqlite3
from uuid import uuid5, NAMESPACE_DNS
from dotenv import load_dotenv

load_dotenv()

class NotesIndexService:
    
    def __init__(self, collection_name: str = "notes_collection", db_path: str = "./database/note.db"):
        self.collection = collection_name
        self.db_path = db_path
        self.qdrant_service = QdrantService()
        self.client = self.qdrant_service.get_client()
        self.embed_model = OpenAIEmbedding(model="text-embedding-3-small")

        self.qdrant_service.ensure_collection(collection_name=self.collection, dim=1536)
        
        
    def load_note_from_db(self, note_id: int):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, title, content FROM notes WHERE id = ?", (note_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            raise ValueError(f"Note with id {note_id} not found.")
    
        return {
            "id": row[0],
            "title": row[1],
            "content": row[2]
        }
        
    
    def upsert_note(self, note_id: int):
        note = self.load_note_from_db(note_id)
        
        doc = Document(
            text= note["content"],
            metadata = {"note_id": note["id"],"title": note["title"]}
        )
        
        qdrant_point_id = uuid5(NAMESPACE_DNS, str(note["id"])).hex
        
        vector = self.embed_model.get_text_embedding(doc.text)
        
        self.client.upsert(
            collection_name=self.collection,
            points=[
                PointStruct(
                    id= qdrant_point_id,
                    vector= vector,
                    payload = {"id": note["id"], "title": note["title"], "text": note["content"]}
                )
            ]
        )
        
        return {"status": "success", "note_id": note_id}
        
        
    def search(self, query: str, top_k: int = 5):
        query_embedding = self.embed_model.get_text_embedding(query)
        
        results = self.client.query_points(
            collection_name=self.collection,
            query=query_embedding,
            limit=top_k
        )
        
        formatted = []
        for result in results.points:
            payload = getattr(result, "payload", None) or {}
            formatted.append({
                "note_id": payload.get("id"),
                "title": payload.get("title"),
                "content": payload.get("text"),
                "score": result.score
            })
        
        return formatted