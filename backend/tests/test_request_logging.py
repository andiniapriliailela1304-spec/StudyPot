import asyncio

import pytest

from business_logic.log_tracker import ILogTracker, LogEntry, MemoryLogTracker
from core.request_audit_middleware import RequestAuditMiddleware


def test_log_entry_field_order_and_tracker_status_aggregates():
    tracker = MemoryLogTracker()
    entries = [
        LogEntry("192.0.2.1", "/health", 200),
        LogEntry("192.0.2.1", "/missing", 404),
        LogEntry("192.0.2.2", "/failure", 500),
    ]

    for entry in entries:
        tracker.record_log(entry)

    assert LogEntry._fields == ("ip_address", "endpoint", "status_code")
    with pytest.raises(AttributeError):
        setattr(entries[0], "status_code", 500)
    assert isinstance(tracker, ILogTracker)
    assert tracker.total_requests == 3
    assert tracker.get_frequency_by_status() == {200: 1, 404: 1, 500: 1}
    assert tracker.endpoints_by_status == {
        200: ["/health"],
        404: ["/missing"],
        500: ["/failure"],
    }
    assert tracker.unique_ips == frozenset({"192.0.2.1", "192.0.2.2"})
    assert tracker.activity_history == tuple(entries)


def test_abstract_log_tracker_cannot_be_instantiated():
    with pytest.raises(TypeError):
        ILogTracker()


def test_request_audit_middleware_records_200_404_and_500():
    tracker = MemoryLogTracker()
    persisted_entries = []
    status_by_path = {
        "/health": 200,
        "/missing": 404,
        "/failure": 500,
    }

    async def app(scope, receive, send):
        status_code = status_by_path[scope["path"]]
        await send({
            "type": "http.response.start",
            "status": status_code,
            "headers": [],
        })
        await send({
            "type": "http.response.body",
            "body": b"",
            "more_body": False,
        })

    middleware = RequestAuditMiddleware(
        app,
        tracker=tracker,
        persist_entry=persisted_entries.append,
    )

    async def make_request(path, ip_address):
        sent = []

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message):
            sent.append(message)

        scope = {
            "type": "http",
            "method": "GET",
            "path": path,
            "query_string": b"",
            "headers": [],
            "client": (ip_address, 12345),
            "server": ("testserver", 80),
            "scheme": "http",
            "http_version": "1.1",
        }
        await middleware(scope, receive, send)
        return next(
            message["status"]
            for message in sent
            if message["type"] == "http.response.start"
        )

    async def run_requests():
        return [
            await make_request("/health", "192.0.2.1"),
            await make_request("/missing", "192.0.2.1"),
            await make_request("/failure", "192.0.2.2"),
        ]

    assert asyncio.run(run_requests()) == [200, 404, 500]
    assert [entry.status_code for entry in persisted_entries] == [200, 404, 500]
    assert tracker.get_frequency_by_status() == {200: 1, 404: 1, 500: 1}
