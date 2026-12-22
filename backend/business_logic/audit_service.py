from collections import Counter, defaultdict, namedtuple

from business_logic.audit_repository_interface import AuditRepositoryInterface
from business_logic.log_tracker import build_request_log_summary


def create_audit_log(
    repository: AuditRepositoryInterface,
    user_id: int | None,
    activity: str,
    description: str,
):
    return repository.create(user_id, activity, description)


def get_all_audit_logs(repository: AuditRepositoryInterface):
    return repository.get_all()


def get_user_audit_logs(repository: AuditRepositoryInterface, user_id: int):
    return repository.get_by_user(user_id)


def get_activity_summary(repository: AuditRepositoryInterface):
    return dict(Counter(log.activity for log in repository.get_all()))


def get_activity_by_user(repository: AuditRepositoryInterface):
    user_activities = defaultdict(list)
    for log in repository.get_all():
        user_activities[log.user_id].append(log.activity)
    return {
        f"user_{user_id}": activities
        for user_id, activities in user_activities.items()
    }


ActivitySummary = namedtuple(
    "ActivitySummary",
    ["total_activities", "unique_activities", "total_users"],
)


def get_audit_statistics(repository: AuditRepositoryInterface):
    logs = repository.get_all()
    summary = ActivitySummary(
        total_activities=len(logs),
        unique_activities=len({log.activity for log in logs}),
        total_users=len({
            log.user_id for log in logs if log.user_id is not None
        }),
    )
    return summary._asdict()


def get_unique_activities(repository: AuditRepositoryInterface):
    return sorted({log.activity for log in repository.get_all()})


def get_audit_logs_using_repository(repository: AuditRepositoryInterface):
    return repository.get_all()


def get_user_logs_using_repository(
    repository: AuditRepositoryInterface,
    user_id: int,
):
    return repository.get_by_user(user_id)


def get_request_log_summary(repository: AuditRepositoryInterface):
    return build_request_log_summary(repository.get_request_logs())
