"""
Rate limiting middleware with in-memory storage.

Provides configurable rate limits for API endpoints and auth endpoints
with client IP-based key function.
"""
import time
from collections import defaultdict
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


# In-memory storage for rate limiting
# Structure: {client_ip: [(timestamp, count), ...]}
_rate_limit_storage: dict[str, list[tuple[float, int]]] = defaultdict(list)


def get_client_ip(request: Request) -> str:
    """
    Extract client IP address from request.

    Checks X-Forwarded-For header first (for reverse proxy setups),
    then falls back to direct client IP.
    """
    # Check for forwarded IP (when behind proxy/load balancer)
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # Take the first IP in the chain (original client)
        return forwarded_for.split(",")[0].strip()

    # Check for real IP header (some proxies use this)
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()

    # Fall back to direct client IP
    client_host = request.client
    if client_host:
        return client_host.host
    return "unknown"


def check_rate_limit(client_ip: str, limit: int, window: int) -> tuple[bool, dict]:
    """
    Check if the client has exceeded the rate limit.

    Args:
        client_ip: The client's IP address
        limit: Maximum number of requests allowed in the window
        window: Time window in seconds

    Returns:
        Tuple of (allowed, headers_dict)
    """
    current_time = time.time()
    window_start = current_time - window

    # Clean up old entries
    _rate_limit_storage[client_ip] = [
        (ts, count) for ts, count in _rate_limit_storage[client_ip]
        if ts > window_start
    ]

    # Count requests in current window
    request_count = sum(count for _, count in _rate_limit_storage[client_ip])

    # Check if limit exceeded
    if request_count >= limit:
        # Calculate reset time
        oldest_entry = min(_rate_limit_storage[client_ip], key=lambda x: x[0]) if _rate_limit_storage[client_ip] else (current_time, 0)
        reset_time = int(oldest_entry[0] + window)
        return False, {
            "X-RateLimit-Limit": str(limit),
            "X-RateLimit-Remaining": "0",
            "X-RateLimit-Reset": str(reset_time),
            "Retry-After": str(window),
        }

    # Add current request
    _rate_limit_storage[client_ip].append((current_time, 1))

    # Calculate remaining
    remaining = max(0, limit - request_count - 1)
    reset_time = int(current_time + window)

    return True, {
        "X-RateLimit-Limit": str(limit),
        "X-RateLimit-Remaining": str(remaining),
        "X-RateLimit-Reset": str(reset_time),
    }


# Rate limit configurations for different endpoint types
RATE_LIMIT_API = (100, 60)      # 100 requests per 60 seconds (1 minute)
RATE_LIMIT_AUTH = (10, 60)      # 10 requests per 60 seconds (1 minute)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Custom rate limit middleware that works correctly with FastAPI.

    This middleware:
    1. Checks rate limit before processing the request
    2. Adds rate limit headers to the response after processing
    """

    def __init__(self, app, limit: int = 100, window: int = 60):
        super().__init__(app)
        self.limit = limit
        self.window = window

    async def dispatch(self, request: Request, call_next):
        # Get the client identifier
        client_ip = get_client_ip(request)

        # Check rate limit
        allowed, headers = check_rate_limit(client_ip, self.limit, self.window)

        if not allowed:
            # Return 429 Too Many Requests
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please try again later."},
                headers=headers,
            )

        # Process the request
        response = await call_next(request)

        # Add rate limit headers to the response
        for key, value in headers.items():
            response.headers[key] = value

        return response


def setup_rate_limiting(app) -> None:
    """
    Configure rate limiting for the FastAPI application.

    Adds:
    - Custom RateLimitMiddleware for rate limiting with proper headers
    """
    # Add custom rate limit middleware with default limits (100/minute)
    app.add_middleware(RateLimitMiddleware, limit=100, window=60)


def get_rate_limit_headers(response: Response) -> dict:
    """
    Extract rate limit headers from response.

    Returns dict with X-RateLimit-Limit, X-RateLimit-Remaining, X-RateLimit-Reset
    """
    headers = {}
    for key in ["X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset"]:
        if key in response.headers:
            headers[key] = response.headers[key]
    return headers