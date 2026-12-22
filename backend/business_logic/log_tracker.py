import json
from abc import ABC, abstractmethod
from collections import Counter, defaultdict, namedtuple
from threading import Lock
from typing import Any


LogEntry = namedtuple("LogEntry", ["ip_address", "endpoint", "status_code"])


class ILogTracker(ABC):
    @abstractmethod
    def record_log(self, entry: LogEntry) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_frequency_by_status(self) -> Counter:
        raise NotImplementedError


class MemoryLogTracker(ILogTracker):
    def __init__(self) -> None:
        self._entries: list[LogEntry] = []
        self._frequency_by_status: Counter = Counter()
        self._endpoints_by_status: defaultdict[int, list[str]] = defaultdict(list)
        self._unique_ips: set[str] = set()
        self._lock = Lock()

    def record_log(self, entry: LogEntry) -> None:
        if not isinstance(entry, LogEntry):
            raise TypeError("entry harus berupa LogEntry")

        with self._lock:
            self._entries.append(entry)
            self._frequency_by_status[entry.status_code] += 1
            self._endpoints_by_status[entry.status_code].append(entry.endpoint)
            self._unique_ips.add(entry.ip_address)

    def get_frequency_by_status(self) -> Counter:
        with self._lock:
            return Counter(self._frequency_by_status)

    @property
    def total_requests(self) -> int:
        with self._lock:
            return len(self._entries)

    @property
    def endpoints_by_status(self) -> dict[int, list[str]]:
        with self._lock:
            return {
                status_code: list(endpoints)
                for status_code, endpoints in self._endpoints_by_status.items()
            }

    @property
    def unique_ips(self) -> frozenset[str]:
        with self._lock:
            return frozenset(self._unique_ips)

    @property
    def activity_history(self) -> tuple[LogEntry, ...]:
        with self._lock:
            return tuple(self._entries)


def build_request_log_summary(
    logs: list[Any],
) -> dict[str, Any]:
    tracker = MemoryLogTracker()
    activity_history = []

    for log in logs:
        payload = json.loads(log.description)
        entry = LogEntry(
            ip_address=payload["ip_address"],
            endpoint=payload["endpoint"],
            status_code=int(payload["status_code"]),
        )
        tracker.record_log(entry)
        activity_history.append(
            {
                "id": log.id,
                "ip_address": entry.ip_address,
                "endpoint": entry.endpoint,
                "status_code": entry.status_code,
                "created_at": log.created_at,
            }
        )

    return {
        "total_requests": tracker.total_requests,
        "frequency_by_status": {
            str(status_code): frequency
            for status_code, frequency in tracker.get_frequency_by_status().items()
        },
        "endpoints_by_status": {
            str(status_code): endpoints
            for status_code, endpoints in tracker.endpoints_by_status.items()
        },
        "unique_ips": sorted(tracker.unique_ips),
        "unique_ip_count": len(tracker.unique_ips),
        "activity_history": activity_history,
    }
