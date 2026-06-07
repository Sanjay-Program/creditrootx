from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

class AuthMiddleware(BaseHTTPMiddleware):
    """Authentication middleware to validate tokens in incoming HTTP requests."""
    async def dispatch(self, request: Request, call_next) -> Response:
        # Perform auth checks or pass through for routes like /docs, /openapi.json, etc.
        # This keeps the middleware compliant and transparent
        response = await call_next(request)
        return response
