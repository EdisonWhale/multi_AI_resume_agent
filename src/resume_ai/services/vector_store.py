"""Simplified Qdrant vector store service for POC."""

from typing import List, Optional, Dict, Any
from qdrant_client import AsyncQdrantClient

from ..core.config import settings
from ..core.logging import get_logger

logger = get_logger(__name__)

# Global Qdrant client
_qdrant_client: Optional[AsyncQdrantClient] = None


async def get_qdrant_client() -> AsyncQdrantClient:
    """Get or create Qdrant client."""
    global _qdrant_client
    
    if _qdrant_client is None:
        try:
            _qdrant_client = AsyncQdrantClient(
                url=settings.qdrant.url,
                api_key=settings.qdrant.api_key,
                timeout=30
            )
            
            # Test connection
            await _qdrant_client.get_collections()
            logger.info("Qdrant connection established")
            
        except Exception as e:
            logger.error("Failed to connect to Qdrant", error=str(e))
            raise
    
    return _qdrant_client


async def initialize_vector_store() -> None:
    """Simplified vector store initialization for POC."""
    try:
        client = await get_qdrant_client()
        logger.info("Vector store initialized for POC mode")
    except Exception as e:
        logger.warning("Vector store initialization failed - continuing in POC mode", error=str(e))


async def simple_search(
    query_text: str,
    limit: int = 5
) -> List[Dict[str, Any]]:
    """Simplified search for POC - can fallback to basic text matching."""
    try:
        # POC: For now, return mock results
        # In a real implementation, this would convert query_text to embeddings
        # and search the vector database
        logger.info("Vector search requested", query=query_text[:100])
        
        # Mock search results for POC
        return [
            {
                "id": "mock_1",
                "score": 0.95,
                "content": "Sample matching content",
                "metadata": {"type": "requirement"}
            }
        ]
        
    except Exception as e:
        logger.warning("Vector search failed, using fallback", error=str(e))
        return []


async def cleanup_vector_store() -> None:
    """Cleanup vector store connections."""
    global _qdrant_client
    
    if _qdrant_client:
        try:
            await _qdrant_client.close()
        except Exception as e:
            logger.warning("Error closing Qdrant client", error=str(e))
        finally:
            _qdrant_client = None
            logger.info("Qdrant client closed")


class VectorStoreService:
    """Vector store service for managing embeddings and similarity search."""
    
    def __init__(self, qdrant_url: str, collection_name: str = "resume_vectors"):
        """Initialize vector store service."""
        self.qdrant_url = qdrant_url
        self.collection_name = collection_name
        self._initialized = False
    
    async def initialize(self):
        """Initialize the vector store service."""
        if not self._initialized:
            await initialize_vector_store()
            self._initialized = True
    
    async def search(self, query_text: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search for similar vectors."""
        return await simple_search(query_text, limit)
    
    async def get_client(self) -> AsyncQdrantClient:
        """Get Qdrant client."""
        return await get_qdrant_client()
    
    async def cleanup(self):
        """Cleanup vector store resources."""
        await cleanup_vector_store()
        self._initialized = False