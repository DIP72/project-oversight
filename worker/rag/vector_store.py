"""
Vector Store - ChromaDB setup for RAG document retrieval

Provides in-memory vector store for storing and retrieving
deployment documentation, error patterns, and runbooks.
"""

import os
import logging
from typing import List, Optional
from pathlib import Path

try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    chromadb = None

logger = logging.getLogger(__name__)

# Global client instance
_client = None
_collection = None

COLLECTION_NAME = "deployment_docs"


def get_client():
    """Get or create ChromaDB client."""
    global _client
    
    if not CHROMADB_AVAILABLE:
        logger.warning("ChromaDB not installed. RAG will use fallback mode.")
        return None
    
    if _client is None:
        # Use in-memory storage for simplicity
        _client = chromadb.Client(Settings(
            anonymized_telemetry=False,
            allow_reset=True
        ))
        logger.info("ChromaDB client initialized (in-memory)")
    
    return _client


def get_collection():
    """Get or create the document collection."""
    global _collection
    
    client = get_client()
    if client is None:
        return None
    
    if _collection is None:
        _collection = client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"description": "Deployment documentation for RAG"}
        )
        logger.info(f"Collection '{COLLECTION_NAME}' ready with {_collection.count()} documents")
    
    return _collection


def add_documents(documents: List[dict]) -> int:
    """
    Add documents to the vector store.
    
    Args:
        documents: List of dicts with 'id', 'content', and optional 'metadata'
        
    Returns:
        Number of documents added
    """
    collection = get_collection()
    if collection is None:
        return 0
    
    ids = []
    contents = []
    metadatas = []
    
    for doc in documents:
        ids.append(doc.get("id", str(hash(doc.get("content", "")))))
        contents.append(doc.get("content", ""))
        metadatas.append(doc.get("metadata", {}))
    
    collection.add(
        ids=ids,
        documents=contents,
        metadatas=metadatas
    )
    
    logger.info(f"Added {len(documents)} documents to vector store")
    return len(documents)


def search(query: str, n_results: int = 3) -> List[dict]:
    """
    Search for relevant documents.
    
    Args:
        query: Search query
        n_results: Number of results to return
        
    Returns:
        List of matching documents with content and metadata
    """
    collection = get_collection()
    if collection is None:
        # Fallback: return empty list
        return []
    
    if collection.count() == 0:
        logger.warning("Vector store is empty. Load documents first.")
        return []
    
    results = collection.query(
        query_texts=[query],
        n_results=min(n_results, collection.count())
    )
    
    documents = []
    if results and results.get("documents"):
        for i, doc in enumerate(results["documents"][0]):
            documents.append({
                "content": doc,
                "metadata": results["metadatas"][0][i] if results.get("metadatas") else {},
                "distance": results["distances"][0][i] if results.get("distances") else 0
            })
    
    return documents


def clear_collection():
    """Clear all documents from the collection."""
    global _collection
    
    client = get_client()
    if client is None:
        return
    
    try:
        client.delete_collection(COLLECTION_NAME)
        _collection = None
        logger.info(f"Collection '{COLLECTION_NAME}' cleared")
    except Exception as e:
        logger.warning(f"Failed to clear collection: {e}")


def get_document_count() -> int:
    """Get number of documents in the store."""
    collection = get_collection()
    return collection.count() if collection else 0
