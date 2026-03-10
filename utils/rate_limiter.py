import asyncio
import time
from typing import Optional

class AsyncRateLimiter:
    """
    A token-bucket rate limiter for asynchronous tasks.
    Ensures that requests across multiple workers stay within a global rate.
    """
    def __init__(self, requests_per_second: float):
        self.delay = 1.0 / requests_per_second
        self.last_request_time = 0.0
        self._lock = asyncio.Lock()

    async def wait(self):
        """Wait until it's safe to make the next request."""
        async with self._lock:
            now = time.time()
            elapsed = now - self.last_request_time
            if elapsed < self.delay:
                await asyncio.sleep(self.delay - elapsed)
            self.last_request_time = time.time()

class GlobalWikipediaLimiter:
    """Shared singleton for Wikipedia rate limiting."""
    _instance: Optional[AsyncRateLimiter] = None

    @classmethod
    def get_instance(cls, rps: float = 2.0):
        if cls._instance is None:
            cls._instance = AsyncRateLimiter(rps)
        return cls._instance
