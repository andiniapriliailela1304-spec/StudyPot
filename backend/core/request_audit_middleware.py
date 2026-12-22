import asyncio
from collections.abc import Callable
from typing import Any

from business_logic.log_tracker import ILogTracker, LogEntry


class RequestAuditMiddleware:
    def __init__(
        self,
        app: Callable[..., Any],
        tracker: ILogTracker,
        persist_entry: Callable[[LogEntry], None],
    ) -> None:
        self.app = app
        self.tracker = tracker
        self.persist_entry = persist_entry

    async def __call__(self, scope: dict, receive: Callable, send: Callable) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        status_code = None
        record_attempted = False

        async def capture_response_status(message: dict) -> None:
            nonlocal status_code, record_attempted
            if message["type"] == "http.response.start":
                status_code = message["status"]
                record_attempted = True
                await self._record_entry(self._create_entry(scope, status_code))
            await send(message)

        try:
            await self.app(scope, receive, capture_response_status)
        except Exception:
            if not record_attempted:
                await self._record_entry(self._create_entry(scope, 500))
            raise

        if status_code is None:
            raise RuntimeError("HTTP response tidak memiliki status code")

    @staticmethod
    def _create_entry(scope: dict, status_code: int) -> LogEntry:
        client = scope.get("client")
        ip_address = client[0] if client else "unknown"
        return LogEntry(
            ip_address=ip_address,
            endpoint=scope["path"],
            status_code=status_code,
        )

    async def _record_entry(self, entry: LogEntry) -> None:
        await asyncio.to_thread(self._persist_and_track, entry)

    def _persist_and_track(self, entry: LogEntry) -> None:
        self.persist_entry(entry)
        self.tracker.record_log(entry)
