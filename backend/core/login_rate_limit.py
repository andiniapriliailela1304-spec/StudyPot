"""Per-process login rate limiter. Use shared storage for multi-worker deployment."""
from collections import defaultdict, deque
from math import ceil
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request, status


class LoginRateLimiter:
    def __init__(self, max_attempts: int = 5, window_seconds: int = 900):
        if max_attempts < 1 or window_seconds < 1:
            raise ValueError("Batas percobaan dan jendela waktu harus positif.")
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts = defaultdict(deque)
        self._lock = Lock()

    def check(self, client_key: str, now: float | None = None) -> int | None:
        current = monotonic() if now is None else now
        cutoff = current - self.window_seconds
        with self._lock:
            for key in list(self._attempts):
                bucket = self._attempts[key]
                while bucket and bucket[0] <= cutoff:
                    bucket.popleft()
                if not bucket:
                    del self._attempts[key]

            bucket = self._attempts[client_key]
            if len(bucket) >= self.max_attempts:
                return max(1, ceil(bucket[0] + self.window_seconds - current))
            bucket.append(current)
            return None


login_rate_limiter = LoginRateLimiter(max_attempts=5, window_seconds=900)


def enforce_login_rate_limit(request: Request) -> None:
    client_key = request.client.host if request.client else "unknown"
    retry_after = login_rate_limiter.check(client_key)
    if retry_after is not None:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Terlalu banyak percobaan login. Coba lagi setelah 15 menit.",
            headers={"Retry-After": str(retry_after)},
        )
