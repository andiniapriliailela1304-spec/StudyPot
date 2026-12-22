import logging
import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")
MAX_RETRIES = 3
logger = logging.getLogger(__name__)


def execute_with_fallback(
    primary: Callable[[], T],
    fallback: Callable[[], T],
    operation: str,
    max_retries: int = 3,
    base_delay: float = 0.25,
    sleep: Callable[[float], None] = time.sleep,
    retry_on: tuple[type[Exception], ...] = (ConnectionError, TimeoutError),
) -> T:
    if max_retries < 0 or max_retries > MAX_RETRIES:
        raise ValueError("max_retries harus berada di antara 0 dan 3")
    if base_delay < 0:
        raise ValueError("base_delay tidak boleh negatif")

    def info(attempt: int, status: str, **more) -> dict:
        return {"service": operation, "operation": operation, "attempt": attempt,
                "status": status, "retries": max_retries, **more}

    for attempt in range(1, max_retries + 2):
        try:
            result = primary()
        except Exception as error:
            logger.warning("Primary operation failed", extra=info(
                attempt, "failed", event="retry", error=type(error).__name__,
                fallback_active=False))
            if not isinstance(error, retry_on) or attempt > max_retries:
                break
            sleep(base_delay * (2 ** (attempt - 1)))
        else:
            logger.info("Primary operation succeeded", extra=info(
                attempt, "success", event="attempt", fallback_active=False))
            return result

    logger.warning("Using fallback operation", extra=info(
        attempt, "fallback", event="fallback", fallback_active=True))
    return fallback()
