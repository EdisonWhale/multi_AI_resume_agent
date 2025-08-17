"""Qdrant vector store service."""

from typing import List, Optional, Dict, Any
from qdrant_client import AsyncQdrantClient
from qdrant_client.http import models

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
    """Initialize vector store collections."""
    try:
        client = await get_qdrant_client()
        collection_name = settings.qdrant.collection_name
        
        # Check if collection exists
        collections = await client.get_collections()
        existing_collections = [c.name for c in collections.collections]
        
        if collection_name not in existing_collections:
            # Create collection with optimized settings
            await client.create_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(
                    size=3072,  # text-embedding-3-large dimension
                    distance=models.Distance.COSINE,
                ),
                optimizers_config=models.OptimizersConfig(
                    default_segment_number=2,
                ),
                hnsw_config=models.HnswConfig(
                    m=16,
                    ef_construct=100,
                    full_scan_threshold=10000,
                ),
                quantization_config=models.ScalarQuantization(
                    type=models.ScalarType.INT8,
                    always_ram=True,
                ),
            )
            logger.info("Vector collection created", collection=collection_name)
        else:
            logger.info("Vector collection already exists", collection=collection_name)
            
    except Exception as e:
        logger.error("Failed to initialize vector store", error=str(e))
        raise


async def search_vectors(
    query_vector: List[float],
    limit: int = 10,
    score_threshold: float = 0.7,
    filter_conditions: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """Search for similar vectors."""
    try:
        client = await get_qdrant_client()
        collection_name = settings.qdrant.collection_name
        
        search_result = await client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            limit=limit,
            score_threshold=score_threshold,
            query_filter=models.Filter(**filter_conditions) if filter_conditions else None,
            with_payload=True,
            with_vectors=False
        )
        
        return [
            {
                "id": hit.id,
                "score": hit.score,
                "payload": hit.payload
            }
            for hit in search_result
        ]
        
    except Exception as e:
        logger.error("Vector search failed", error=str(e))
        return []


async def insert_vectors(
    vectors: List[Dict[str, Any]]
) -> bool:
    """Insert vectors into the collection."""
    try:
        client = await get_qdrant_client()
        collection_name = settings.qdrant.collection_name
        
        points = [
            models.PointStruct(
                id=vector["id"],
                vector=vector["vector"],
                payload=vector.get("payload", {})
            )
            for vector in vectors
        ]
        
        await client.upsert(
            collection_name=collection_name,
            points=points
        )
        
        logger.info("Vectors inserted", count=len(vectors))
        return True
        
    except Exception as e:
        logger.error("Vector insertion failed", error=str(e))
        return False


async def delete_vectors(vector_ids: List[str]) -> bool:
    """Delete vectors from the collection."""
    try:
        client = await get_qdrant_client()
        collection_name = settings.qdrant.collection_name
        
        await client.delete(
            collection_name=collection_name,
            points_selector=models.PointIdsList(
                points=vector_ids
            )
        )
        
        logger.info("Vectors deleted", count=len(vector_ids))
        return True
        
    except Exception as e:
        logger.error("Vector deletion failed", error=str(e))
        return False


async def cleanup_vector_store() -> None:
    """Cleanup vector store connections."""
    global _qdrant_client
    
    if _qdrant_client:
        await _qdrant_client.close()
        _qdrant_client = None
        logger.info("Qdrant client closed")