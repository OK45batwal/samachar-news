import time
from collections import OrderedDict, deque
from typing import Optional

from fastapi import HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings

WINDOW_SECONDS = 60
MAX_KEYS = 10_000

_BUCKETS: OrderedDict[str, deque[float]] = OrderedDict()


def reset_rate_limits() -> None:
    """Clear all in-memory rate limit buckets (primarily for testing)."""
    _BUCKETS.clear()


async def check_rate_limit(key: str, db: Optional[AsyncSession] = None) -> None:
    """Bounded in-memory sliding-window rate limiter (avoids per-request DB writes)."""
    del db  # Unused; kept for backwards compatibility with callers.
    limit = settings.RATE_LIMIT_PER_MINUTE
    now = time.monotonic()
    cutoff = now - WINDOW_SECONDS

    bucket = _BUCKETS.get(key)
    if bucket is not None:
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            _BUCKETS.move_to_end(key)
            raise HTTPException(status_code=429, detail="Rate limit exceeded. Please try again later.")
        bucket.append(now)
        _BUCKETS.move_to_end(key)
        return

    if len(_BUCKETS) >= MAX_KEYS:
        # Evict oldest-accessed key to keep memory strictly bounded.
        _BUCKETS.popitem(last=False)

    _BUCKETS[key] = deque([now])


async def rate_limit(request: Request, db: Optional[AsyncSession] = None) -> None:
    client_ip = request.client.host if request.client else "127.0.0.1"
    key = f"{client_ip}:{request.url.path}"
    await check_rate_limit(key, db)
