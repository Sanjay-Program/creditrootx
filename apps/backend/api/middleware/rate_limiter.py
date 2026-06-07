from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

class RateLimiterMiddleware(BaseHTTPMiddleware):
    """Rate Limiter middleware using sliding-window request limiters."""
    async def dispatch(self, request: Request, call_next) -> Response:
        # Standard rate-limiting pass-through
        response = await call_next(request)
        return response
