from abc import ABC, abstractmethod
from collections import Counter, defaultdict
from typing import Any

from business_logic.audit_repository_interface import AuditRepositoryInterface
from models.audit_log import AuditLog


class IAuditReportGenerator(ABC):
    @abstractmethod
    def generate(self, logs: list[AuditLog]) -> dict[str, Any]:
        raise NotImplementedError


class ActivitySummaryReportGenerator(IAuditReportGenerator):
    def generate(self, logs: list[AuditLog]) -> dict[str, Any]:
        activity_counts = Counter(log.activity for log in logs)
        activities_by_user: defaultdict[str, list[str]] = defaultdict(list)

        for log in logs:
            user_key = str(log.user_id) if log.user_id is not None else "system"
            activities_by_user[user_key].append(log.activity)

        return {
            "total_activities": len(logs),
            "unique_activities": len({log.activity for log in logs}),
            "activity_counts": dict(activity_counts),
            "activities_by_user": dict(activities_by_user),
        }


class ActivityTimelineReportGenerator(IAuditReportGenerator):
    def generate(self, logs: list[AuditLog]) -> dict[str, Any]:
        return {
            "total_activities": len(logs),
            "activities": [
                {
                    "id": log.id,
                    "user_id": log.user_id,
                    "activity": log.activity,
                    "description": log.description,
                    "created_at": (
                        log.created_at.isoformat()
                        if log.created_at is not None
                        else None
                    ),
                }
                for log in logs
            ],
        }


class ActivityCountReportGenerator(IAuditReportGenerator):
    """Menghasilkan laporan jumlah aktivitas per jenis aktivitas."""

    def generate(self, logs: list[AuditLog]) -> dict[str, Any]:
        activity_counts = Counter(log.activity for log in logs)
        return {
            "total_activities": len(logs),
            "activity_counts": dict(activity_counts),
        }


class AuditReportService:
    def __init__(
        self,
        repository: AuditRepositoryInterface,
        generator: IAuditReportGenerator,
    ) -> None:
        self._repository = repository
        self._generator = generator

    def generate_report(self) -> dict[str, Any]:
        return self._generator.generate(self._repository.get_all())
