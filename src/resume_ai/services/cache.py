"""Redis cache service."""

import json
from typing import Any, Optional
import redis.asyncio as redis

from ..core.config import settings
from ..core.logging import get_logger

logger = get_logger(__name__)

# Global Redis client
_redis_client: Optional[redis.Redis] = None


async def get_redis_client() -> redis.Redis:
    """Get or create Redis client."""
    global _redis_client
    
    if _redis_client is None:
        try:
            _redis_client = redis.from_url(
                settings.redis.url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
                health_check_interval=30
            )
            
            # Test connection
            await _redis_client.ping()
            logger.info("Redis connection established")
            
        except Exception as e:
            logger.error("Failed to connect to Redis", error=str(e))
            raise
    
    return _redis_client


async def set_cache(key: str, value: Any, ttl: Optional[int] = None) -> bool:
    """Set cache value."""
    try:
        client = await get_redis_client()
        serialized_value = json.dumps(value)
        
        if ttl is None:
            ttl = settings.redis.cache_ttl
        
        await client.setex(key, ttl, serialized_value)
        return True
        
    except Exception as e:
        logger.error("Cache set failed", key=key, error=str(e))
        return False


async def get_cache(key: str) -> Optional[Any]:
    """Get cache value."""
    try:
        client = await get_redis_client()
        value = await client.get(key)
        
        if value is None:
            return None
        
        return json.loads(value)
        
    except Exception as e:
        logger.error("Cache get failed", key=key, error=str(e))
        return None


async def delete_cache(key: str) -> bool:
    """Delete cache key."""
    try:
        client = await get_redis_client()
        result = await client.delete(key)
        return bool(result)
        
    except Exception as e:
        logger.error("Cache delete failed", key=key, error=str(e))
        return False


async def cleanup_cache() -> None:
    """Cleanup Redis connections."""
    global _redis_client
    
    if _redis_client:
        await _redis_client.close()
        _redis_client = None
        logger.info("Redis client closed")