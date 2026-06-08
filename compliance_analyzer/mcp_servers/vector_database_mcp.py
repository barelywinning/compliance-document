import os
import json
import hashlib
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()

# Attempt to import chromadb
CHROMA_AVAILABLE = False
try:
    import chromadb
    from chromadb.config import Settings
    CHROMA_AVAILABLE = True
except ImportError:
    print("[Warning] ChromaDB is not available. Falling back to JSON-based vector database.")

# Attempt to import google-generativeai
GEMINI_AVAILABLE = False
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    print("[Warning] google-generativeai is not available. Using local hash-based embeddings.")

# Configure Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
if GEMINI_AVAILABLE and GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
else:
    print("[Warning] GEMINI_API_KEY is not set. All generative and embedding tools will operate in mock mode.")

class VectorDatabaseMCPServer:
    def __init__(self):
        self.chroma_path = os.getenv("CHROMA_DB_PATH", "./chroma_db")
        self.fallback_db_path = "./vector_db_fallback.json"
        self.fallback_data = {}
        
        if CHROMA_AVAILABLE:
            try:
                self.client = chromadb.PersistentClient(path=self.chroma_path)
                self.collection = self.client.get_or_create_collection("compliance_chunks")
                print(f"ChromaDB initialized at {self.chroma_path}")
            except Exception as e:
                print(f"Failed to initialize ChromaDB ({e}). Falling back to JSON vector store.")
                self.client = None
                self._load_fallback_db()
        else:
            self._load_fallback_db()

    def _load_fallback_db(self):
        if os.path.exists(self.fallback_db_path):
            try:
                with open(self.fallback_db_path, "r") as f:
                    self.fallback_data = json.load(f)
            except Exception:
                self.fallback_data = {}
        else:
            self.fallback_data = {}

    def _save_fallback_db(self):
        try:
            with open(self.fallback_db_path, "w") as f:
                json.dump(self.fallback_data, f, indent=2)
        except Exception as e:
            print(f"Failed to write fallback DB: {e}")

    def create_embedding(self, text: str) -> List[float]:
        """
        Creates an embedding using Gemini API, or fallback to hash-based deterministic mock embedding.
        """
        text = text.strip()
        if not text:
            return [0.0] * 768

        if GEMINI_AVAILABLE and GEMINI_API_KEY:
            try:
                # text-embedding-004 returns 768 dimensions
                response = genai.embed_content(
                    model="models/text-embedding-004",
                    contents=text,
                    task_type="retrieval_document"
                )
                if 'embedding' in response:
                    return response['embedding']
                elif isinstance(response, dict) and 'embedding' in response:
                    return response['embedding']
                # Sometimes it returns object with .embedding
                return response.embedding
            except Exception as e:
                print(f"Gemini embedding API call failed ({e}). Falling back to mock embeddings.")
        
        # Mock embedding: deterministic hash-based 768 floats
        # Generate 768 floats from hashing the text chunk by chunk
        embeddings = []
        for i in range(12):  # 12 * 64 = 768
            h = hashlib.sha512(f"{text}_{i}".encode('utf-8')).digest()
            for b in h:
                # Normalize byte to [-1.0, 1.0]
                embeddings.append((b / 255.0) * 2.0 - 1.0)
        return embeddings[:768]

    def store_embedding(self, document_id: int, chunk_id: int, page: int, text: str, embedding: List[float]):
        """
        Stores the text chunk and its embedding with metadata.
        """
        metadata = {
            "document_id": document_id,
            "chunk_id": chunk_id,
            "page": page
        }
        
        if CHROMA_AVAILABLE and hasattr(self, 'collection') and self.collection:
            try:
                # Chroma DB expects IDs as strings
                id_str = f"doc_{document_id}_chunk_{chunk_id}"
                self.collection.add(
                    embeddings=[embedding],
                    documents=[text],
                    metadatas=[metadata],
                    ids=[id_str]
                )
                return
            except Exception as e:
                print(f"ChromaDB store failed ({e}). Saving to fallback DB.")
        
        # Fallback storage
        doc_key = str(document_id)
        if doc_key not in self.fallback_data:
            self.fallback_data[doc_key] = []
            
        self.fallback_data[doc_key].append({
            "chunk_id": chunk_id,
            "page": page,
            "text": text,
            "embedding": embedding
        })
        self._save_fallback_db()

    def similarity_search(self, query_text: str, limit: int = 5, document_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Executes similarity search. If document_id is provided, filters for that document.
        """
        query_embedding = self.create_embedding(query_text)
        
        if CHROMA_AVAILABLE and hasattr(self, 'collection') and self.collection:
            try:
                where_clause = {}
                if document_id is not None:
                    where_clause = {"document_id": document_id}
                
                results = self.collection.query(
                    query_embeddings=[query_embedding],
                    n_results=limit,
                    where=where_clause
                )
                
                hits = []
                if results and 'documents' in results and results['documents']:
                    docs = results['documents'][0]
                    metas = results['metadatas'][0]
                    distances = results['distances'][0] if 'distances' in results else [0.0] * len(docs)
                    
                    for i in range(len(docs)):
                        hits.append({
                            "text": docs[i],
                            "metadata": metas[i],
                            "score": 1.0 - (distances[i] if i < len(distances) else 0.0)
                        })
                return hits
            except Exception as e:
                print(f"ChromaDB search failed ({e}). Falling back to manual search.")
        
        # Fallback manual similarity search
        hits = []
        for doc_key, chunks in self.fallback_data.items():
            if document_id is not None and doc_key != str(document_id):
                continue
            for chunk in chunks:
                # Cosine similarity manually
                v1 = query_embedding
                v2 = chunk["embedding"]
                dot_product = sum(a * b for a, b in zip(v1, v2))
                norm1 = sum(a * a for a in v1) ** 0.5
                norm2 = sum(a * a for a in v2) ** 0.5
                sim = dot_product / (norm1 * norm2) if norm1 and norm2 else 0.0
                
                hits.append({
                    "text": chunk["text"],
                    "metadata": {
                        "document_id": int(doc_key),
                        "chunk_id": chunk["chunk_id"],
                        "page": chunk["page"]
                    },
                    "score": sim
                })
        
        # Sort by score descending
        hits.sort(key=lambda x: x["score"], reverse=True)
        return hits[:limit]

# Global Instance
_vector_db = VectorDatabaseMCPServer()

def create_embedding(text: str) -> List[float]:
    return _vector_db.create_embedding(text)

def store_embedding(document_id: int, chunk_id: int, page: int, text: str, embedding: List[float]):
    return _vector_db.store_embedding(document_id, chunk_id, page, text, embedding)

def similarity_search(query_text: str, limit: int = 5, document_id: Optional[int] = None) -> List[Dict[str, Any]]:
    return _vector_db.similarity_search(query_text, limit, document_id)
