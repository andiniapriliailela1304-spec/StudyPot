from sqlalchemy.orm import Session
from models.audit_log import AuditLog
from collections import Counter, defaultdict, namedtuple
from data_access.audit_repository import SQLAlchemyAuditRepository
from business_logic.log_tracker import build_request_log_summary

def create_audit_log(
    db: Session,
    user_id: int | None,
    activity: str,
    description: str
):
    """
    Menyimpan aktivitas pengguna ke tabel audit_logs.
    """

    new_log = AuditLog(
        user_id=user_id,
        activity=activity,
        description=description
    )

    db.add(new_log)
    db.flush()

    return new_log
def get_all_audit_logs(db: Session):
    return db.query(AuditLog).order_by(
        AuditLog.created_at.desc()
    ).all()


def get_user_audit_logs(db: Session, user_id: int):
    return db.query(AuditLog).filter(
        AuditLog.user_id == user_id
    ).order_by(
        AuditLog.created_at.desc()
    ).all()
def get_activity_summary(db: Session):
    logs = db.query(AuditLog).all()

    activity_counter = Counter(
        log.activity for log in logs
    )

    return dict(activity_counter)
def get_activity_by_user(db: Session):
    logs = db.query(AuditLog).all()

    user_activities = defaultdict(list)

    for log in logs:
        user_activities[log.user_id].append(log.activity)

    return {
        f"user_{user_id}": activities
        for user_id, activities in user_activities.items()
    }
# Struktur data ringkasan aktivitas
ActivitySummary = namedtuple(
    "ActivitySummary",
    ["total_activities", "unique_activities", "total_users"]
)


def get_audit_statistics(db: Session):
    logs = db.query(AuditLog).all()

    total_activities = len(logs)

    unique_activities = len(set(
        log.activity for log in logs
    ))

    total_users = len(set(
        log.user_id for log in logs
        if log.user_id is not None
    ))

    summary = ActivitySummary(
        total_activities=total_activities,
        unique_activities=unique_activities,
        total_users=total_users
    )

    return summary._asdict()
def get_unique_activities(db: Session):
    logs = db.query(AuditLog).all()

    unique_activities = {
        log.activity for log in logs
    }

    return sorted(unique_activities)
def get_audit_logs_using_repository(db: Session):
    repository = SQLAlchemyAuditRepository(db)
    return repository.get_all()


def get_user_logs_using_repository(db: Session, user_id: int):
    repository = SQLAlchemyAuditRepository(db)
    return repository.get_by_user(user_id)


def get_request_log_summary(db: Session):
    repository = SQLAlchemyAuditRepository(db)
    return build_request_log_summary(repository.get_request_logs())