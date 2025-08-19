    def _make_request_sync(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, BinaryIO]] = None,
        params: Optional[Dict[str, Any]] = None,
        cache_key: Optional[str] = None,
        cache_ttl: Optional[float] = None
    ) -> Dict[str, Any]:
        """Make synchronous HTTP request with comprehensive error handling."""
        
        # Check circuit breaker
        if not self.circuit_breaker.can_execute():
            raise APIError(
                "Service temporarily unavailable",
                status_code=503,
                error_code="CIRCUIT_BREAKER_OPEN",
                user_message="服务暂时不可用，请稍后重试"
            )
        
        # Check cache for GET requests
        if method.upper() == "GET" and cache_key:
            cached_response = cache_manager.get("api_responses", cache_key)
            if cached_response is not None:
                logger.debug("API cache hit", endpoint=endpoint, cache_key=cache_key)
                return cached_response
        
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        start_time = time.time()
        
        # Prepare request
        kwargs = {
            "params": params,
            "timeout": self.timeout
        }
        
        if files:
            # For file uploads, don't set JSON content type
            kwargs["files"] = files
            if data:
                kwargs["data"] = data
        elif data:
            kwargs["json"] = data
        
        last_exception = None
        
        # Retry logic
        for attempt in range(self.max_retries + 1):
            try:
                logger.debug(
                    "Making API request",
                    method=method,
                    url=url,
                    attempt=attempt + 1
                )
                
                response = self.client.request(method, url, **kwargs)
                duration_ms = (time.time() - start_time) * 1000
                
                if response.is_success:
                    # Success - record and parse response
                    self.circuit_breaker.record_success()
                    
                    try:
                        response_data = response.json()
                    except json.JSONDecodeError:
                        response_data = {"message": response.text}
                    
                    # Cache successful GET responses
                    if method.upper() == "GET" and cache_key:
                        cache_manager.set(
                            "api_responses",
                            cache_key,
                            response_data,
                            cache_ttl
                        )
                    
                    logger.info("API request successful", method=method, url=url, status_code=response.status_code, duration_ms=duration_ms)
                    return response_data
                
                else:
                    # Handle HTTP errors
                    try:
                        error_data = response.json()
                        error_message = error_data.get("message", "API request failed")
                        error_details = error_data.get("details", {})
                    except json.JSONDecodeError:
                        error_message = f"HTTP {response.status_code}: {response.text}"
                        error_details = {}
                    
                    api_error = APIError(
                        message=error_message,
                        status_code=response.status_code,
                        response_data=error_data if 'error_data' in locals() else {},
                        error_code=f"HTTP_{response.status_code}",
                        details=error_details
                    )
                    
                    # Don't retry on client errors (4xx)
                    if 400 <= response.status_code < 500:
                        self.circuit_breaker.record_failure()
                        logger.error("API client error", error=str(api_error))
                        raise api_error
                    
                    # Retry on server errors (5xx)
                    last_exception = api_error
                    logger.warning(
                        "API server error, retrying",
                        status_code=response.status_code,
                        attempt=attempt + 1
                    )
            
            except httpx.RequestError as e:
                # Network/connection errors
                last_exception = APIError(
                    message=f"Network error: {str(e)}",
                    status_code=0,  # Indicate network/connection error
                    error_code="NETWORK_ERROR",
                    details={"original_error": str(e)}
                )
                
                logger.warning(
                    "API network error, retrying",
                    error=str(e),
                    attempt=attempt + 1
                )
            
            except Exception as e:
                # Unexpected errors
                last_exception = APIError(
                    message=f"Unexpected error: {str(e)}",
                    status_code=0,  # Indicate client-side error
                    error_code="UNEXPECTED_ERROR",
                    details={"original_error": str(e)}
                )
                
                logger.error(
                    "Unexpected API error",
                    error=str(e),
                    attempt=attempt + 1
                )
            
            # Wait before retry (with exponential backoff)
            if attempt < self.max_retries:
                delay = self.retry_delay * (2 ** attempt)
                logger.debug("Waiting before retry", delay=delay)
                time.sleep(delay)
        
        # All retries exhausted
        self.circuit_breaker.record_failure()
        
        if last_exception:
            logger.error("API request failed after all retries")
            raise last_exception
        else:
            raise APIError(
                "API request failed after all retries",
                status_code=0,  # Indicate client-side retry exhaustion
                error_code="MAX_RETRIES_EXCEEDED"
            )