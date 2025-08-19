"""Intelligent caching system for frontend performance optimization.

Provides efficient caching with TTL, size limits, and automatic cleanup.
Designed for easy migration to Redis or other cache backends.
"""

import time
import threading
from typing import Any, Dict, Optional, TypeVar, Generic, Callable
from dataclasses import dataclass, field
from collections import OrderedDict

from config.settings import get_settings
from .logging import get_logger
from .exceptions import CacheError

T = TypeVar('T')

logger = get_logger(__name__)


@dataclass
class CacheEntry(Generic[T]):
    """Cache entry with metadata."""
    
    value: T
    created_at: float = field(default_factory=time.time)
    accessed_at: float = field(default_factory=time.time)
    access_count: int = 0
    ttl_seconds: Optional[float] = None
    
    def is_expired(self) -> bool:
        """Check if cache entry is expired."""
        if self.ttl_seconds is None:
            return False
        return time.time() - self.created_at > self.ttl_seconds
    
    def touch(self) -> None:
        """Update access timestamp and count."""
        self.accessed_at = time.time()
        self.access_count += 1


class LRUCache(Generic[T]):
    """Thread-safe LRU cache with TTL support."""
    
    def __init__(
        self,
        max_size: int = 100,
        default_ttl: Optional[float] = None
    ) -> None:
        """Initialize LRU cache.
        
        Args:
            max_size: Maximum number of cache entries
            default_ttl: Default TTL in seconds
        """
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._cache: OrderedDict[str, CacheEntry[T]] = OrderedDict()
        self._lock = threading.RLock()
        
        logger.debug(
            "LRU cache initialized",
            max_size=max_size,
            default_ttl=default_ttl
        )
    
    def get(self, key: str) -> Optional[T]:
        """Get value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        with self._lock:
            entry = self._cache.get(key)
            
            if entry is None:
                logger.debug("Cache miss", key=key)
                return None
            
            if entry.is_expired():
                logger.debug("Cache entry expired", key=key)
                del self._cache[key]
                return None
            
            # Move to end (most recently used)
            entry.touch()
            self._cache.move_to_end(key)
            
            logger.debug(
                "Cache hit",
                key=key,
                access_count=entry.access_count
            )
            return entry.value
    
    def set(
        self,
        key: str,
        value: T,
        ttl: Optional[float] = None
    ) -> None:
        """Set value in cache.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: TTL in seconds (overrides default)
        """
        with self._lock:
            effective_ttl = ttl if ttl is not None else self.default_ttl
            entry = CacheEntry(value=value, ttl_seconds=effective_ttl)
            
            if key in self._cache:
                # Update existing entry
                self._cache[key] = entry
                self._cache.move_to_end(key)
            else:
                # Add new entry
                self._cache[key] = entry
                
                # Evict least recently used if over capacity
                while len(self._cache) > self.max_size:
                    oldest_key = next(iter(self._cache))
                    del self._cache[oldest_key]
                    logger.debug("Cache eviction", evicted_key=oldest_key)
            
            logger.debug(
                "Cache set",
                key=key,
                ttl=effective_ttl,
                cache_size=len(self._cache)
            )
    
    def delete(self, key: str) -> bool:
        """Delete value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            True if key existed and was deleted
        """
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                logger.debug("Cache delete", key=key)
                return True
            return False
    
    def clear(self) -> None:
        """Clear all cache entries."""
        with self._lock:
            size = len(self._cache)
            self._cache.clear()
            logger.debug("Cache cleared", entries_removed=size)
    
    def cleanup_expired(self) -> int:
        """Remove expired entries.
        
        Returns:
            Number of entries removed
        """
        with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items()
                if entry.is_expired()
            ]
            
            for key in expired_keys:
                del self._cache[key]
            
            if expired_keys:
                logger.debug(
                    "Cache cleanup",
                    expired_count=len(expired_keys)
                )
            
            return len(expired_keys)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics.
        
        Returns:
            Cache statistics dictionary
        """
        with self._lock:
            total_accesses = sum(entry.access_count for entry in self._cache.values())
            
            return {
                "size": len(self._cache),
                "max_size": self.max_size,
                "total_accesses": total_accesses,
                "average_accesses": total_accesses / len(self._cache) if self._cache else 0
            }


class CacheManager:
    """Central cache management system."""
    
    def __init__(self) -> None:
        """Initialize cache manager."""
        settings = get_settings()
        
        self._caches: Dict[str, LRUCache] = {}
        self._enabled = settings.cache.enable_caching
        self._default_ttl = settings.cache.cache_ttl_seconds
        self._max_size = settings.cache.max_cache_size
        
        logger.info(
            "Cache manager initialized",
            enabled=self._enabled,
            default_ttl=self._default_ttl,
            max_size=self._max_size
        )
    
    def get_cache(self, namespace: str) -> LRUCache:
        """Get or create cache for namespace.
        
        Args:
            namespace: Cache namespace
            
        Returns:
            Cache instance for namespace
        """
        if namespace not in self._caches:
            self._caches[namespace] = LRUCache(
                max_size=self._max_size,
                default_ttl=self._default_ttl
            )
            logger.debug("Created cache namespace", namespace=namespace)
        
        return self._caches[namespace]
    
    def cached(
        self,
        namespace: str,
        ttl: Optional[float] = None,
        key_func: Optional[Callable[..., str]] = None
    ):
        """Decorator for caching function results.
        
        Args:
            namespace: Cache namespace
            ttl: Cache TTL in seconds
            key_func: Function to generate cache key
            
        Returns:
            Decorated function
        """
        def decorator(func: Callable[..., T]) -> Callable[..., T]:
            def wrapper(*args, **kwargs) -> T:
                if not self._enabled:
                    return func(*args, **kwargs)
                
                # Generate cache key
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    cache_key = f"{func.__name__}:{hash(str(args) + str(kwargs))}"
                
                cache = self.get_cache(namespace)
                
                # Try to get from cache
                cached_result = cache.get(cache_key)
                if cached_result is not None:
                    return cached_result
                
                # Execute function and cache result
                try:
                    result = func(*args, **kwargs)
                    cache.set(cache_key, result, ttl)
                    return result
                except Exception as e:
                    logger.error(
                        "Error in cached function",
                        function=func.__name__,
                        error=str(e)
                    )
                    raise
            
            return wrapper
        return decorator
    
    def get(self, namespace: str, key: str) -> Optional[Any]:
        """Get value from cache.
        
        Args:
            namespace: Cache namespace
            key: Cache key
            
        Returns:
            Cached value or None
        """
        if not self._enabled:
            return None
        
        try:
            cache = self.get_cache(namespace)
            return cache.get(key)
        except Exception as e:
            logger.error(
                "Cache get error",
                namespace=namespace,
                key=key,
                error=str(e)
            )
            return None
    
    def set(
        self,
        namespace: str,
        key: str,
        value: Any,
        ttl: Optional[float] = None
    ) -> None:
        """Set value in cache.
        
        Args:
            namespace: Cache namespace
            key: Cache key
            value: Value to cache
            ttl: TTL in seconds
        """
        if not self._enabled:
            return
        
        try:
            cache = self.get_cache(namespace)
            cache.set(key, value, ttl)
        except Exception as e:
            logger.error(
                "Cache set error",
                namespace=namespace,
                key=key,
                error=str(e)
            )
            raise CacheError(f"Failed to set cache value: {e}")
    
    def delete(self, namespace: str, key: str) -> bool:
        """Delete value from cache.
        
        Args:
            namespace: Cache namespace
            key: Cache key
            
        Returns:
            True if key existed and was deleted
        """
        if not self._enabled:
            return False
        
        try:
            cache = self.get_cache(namespace)
            return cache.delete(key)
        except Exception as e:
            logger.error(
                "Cache delete error",
                namespace=namespace,
                key=key,
                error=str(e)
            )
            return False
    
    def clear_namespace(self, namespace: str) -> None:
        """Clear all entries in namespace.
        
        Args:
            namespace: Cache namespace to clear
        """
        if namespace in self._caches:
            self._caches[namespace].clear()
            logger.info("Cache namespace cleared", namespace=namespace)
    
    def clear_all(self) -> None:
        """Clear all cache entries."""
        for namespace, cache in self._caches.items():
            cache.clear()
        logger.info("All caches cleared")
    
    def cleanup_expired(self) -> Dict[str, int]:
        """Clean up expired entries across all namespaces.
        
        Returns:
            Dictionary of namespace -> expired count
        """
        results = {}
        for namespace, cache in self._caches.items():
            expired_count = cache.cleanup_expired()
            if expired_count > 0:
                results[namespace] = expired_count
        
        return results
    
    def get_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all cache namespaces.
        
        Returns:
            Dictionary of namespace -> stats
        """
        return {
            namespace: cache.get_stats()
            for namespace, cache in self._caches.items()
        }


# Global cache manager instance
cache_manager = CacheManager()