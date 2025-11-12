import time
from fastapi import Request, HTTPException, status
from .config import getSettings


settings = getSettings()

# Simple in-memory bucket: { key: [timestamps...] }
rateBucket: dict[str, list[float]] = {}


def checkRateLimit(request: Request, keySuffix: str = "") -> None:
    """Tiny sliding-window limiter keyed by client IP and a suffix."""
    key = f"{request.client.host}:{keySuffix}"
    nowTs = time.time()
    window = settings.rateLimitWindowSeconds
    maxReq = settings.rateLimitMax

    hits = rateBucket.get(key, [])
    hits = [t for t in hits if nowTs - t < window]
    if len(hits) >= maxReq:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many requests")
    hits.append(nowTs)
    rateBucket[key] = hits


