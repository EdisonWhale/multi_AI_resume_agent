"""Services layer for Resume AI Frontend.

Business logic and external service integration with proper error handling
and caching support.
"""

from .api_client import APIClient, get_api_client

__all__ = [
    "APIClient",
    "get_api_client", 
]