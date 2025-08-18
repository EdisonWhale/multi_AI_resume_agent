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