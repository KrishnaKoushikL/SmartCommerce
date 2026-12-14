"""Per-process sliding windows and redacted JSON request records."""
from collections import OrderedDict, deque
import json
import logging
from math import ceil
from threading import Lock
from time import monotonic
from uuid import uuid4

from starlette.responses import JSONResponse

from app.config import APP_ENV, settings

logger = logging.getLogger("smartcommerce")
if not logger.handlers:
    logger.addHandler(logging.StreamHandler())
logger.setLevel(logging.INFO)
logger.propagate = False


class Window:
    def __init__(self, capacity=4096):
        self.buckets = OrderedDict()
        self.lock = Lock()
        self.capacity = capacity

    def check(self, key, limit):
        with self.lock:
            now = monotonic()
            bucket = self.buckets.setdefault(key, deque())
            self.buckets.move_to_end(key)
            if len(self.buckets) > self.capacity:
                self.buckets.popitem(last=False)
            while bucket and now - bucket[0] >= 60:
                bucket.popleft()
            if len(bucket) >= limit:
                return max(1, ceil(60 - now + bucket[0]))
            bucket.append(now)
            return 0


class Traffic:
    def __init__(self, app):
        self.app = app
        self.window = Window()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        start = monotonic()
        request_id = uuid4().hex
        status = 500
        path = scope["path"].rstrip("/")
        peer = (scope.get("client") or ("unknown",))[0]
        auth = path in {"/api/v1/auth/login", "/api/v1/auth/register"}

        async def capture(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = message.setdefault("headers", [])
                headers.extend([
                    (b"x-request-id", request_id.encode()),
                    (b"x-content-type-options", b"nosniff"),
                    (b"x-frame-options", b"DENY"),
                    (b"referrer-policy", b"no-referrer"),
                ])
                if APP_ENV == "production":
                    headers.append((b"strict-transport-security", b"max-age=31536000"))
                if path == "/api/v1/ready":
                    headers.append((b"cache-control", b"no-store"))
                if auth or scope.get("method") != "GET" or any(
                    name.lower() == b"authorization" for name, _ in scope["headers"]
                ):
                    headers.append((b"cache-control", b"no-store"))
            await send(message)

        try:
            if scope["method"] != "OPTIONS" and path != "/api/v1/health":
                delay = self.window.check((peer, auth), settings.AUTH_RPM if auth else settings.API_RPM)
                if delay:
                    response = JSONResponse({"detail": "Too many requests. Try again later."},
                                            429, headers={"Retry-After": str(delay)})
                    return await response(scope, receive, capture)
            await self.app(scope, receive, capture)
        finally:
            logger.info(json.dumps({
                "event": "request", "request_id": request_id, "method": scope["method"],
                "route": getattr(scope.get("route"), "path", "unmatched"),
                "status": status, "ms": round(1000 * (monotonic() - start), 1),
            }))
