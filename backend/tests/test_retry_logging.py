import json
import logging

from core.logging_config import JsonFormatter
from retry_fallback.service import execute_with_fallback


def test_json_formatter_contains_required_retry_fields():
    record = logging.LogRecord(
        name="retry_fallback.service",
        level=logging.WARNING,
        pathname=__file__,
        lineno=10,
        msg="Using fallback operation",
        args=(),
        exc_info=None,
    )
    record.event = "fallback"
    record.service = "place_evaluation"
    record.operation = "place_evaluation"
    record.attempt = 4
    record.status = "fallback"
    record.error = "TimeoutError"
    record.fallback_active = True

    payload = json.loads(JsonFormatter().format(record))

    assert payload["timestamp"]
    assert payload["service"] == "place_evaluation"
    assert payload["attempt"] == 4
    assert payload["status"] == "fallback"
    assert payload["error"] == "TimeoutError"
    assert payload["fallback_active"] is True


def test_retry_logs_fallback_activation_as_json(caplog):
    caplog.set_level(logging.WARNING, logger="retry_fallback.service")

    result = execute_with_fallback(
        primary=lambda: (_ for _ in ()).throw(TimeoutError("service timeout")),
        fallback=lambda: "local result",
        operation="place_evaluation",
        max_retries=0,
        sleep=lambda _: None,
    )

    assert result == "local result"
    fallback_record = next(
        record for record in caplog.records
        if getattr(record, "event", None) == "fallback"
    )
    assert fallback_record.fallback_active is True
    assert fallback_record.service == "place_evaluation"
    assert fallback_record.status == "fallback"
