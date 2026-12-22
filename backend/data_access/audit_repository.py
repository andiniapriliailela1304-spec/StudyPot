import json

from sqlalchemy.orm import Session

from business_logic.audit_repository_interface import AuditRepositoryInterface
from models.audit_log import AuditLog


HTTP_REQUEST_ACTIVITY = "HTTP_REQUEST"


class SQLAlchemyAuditRepository(AuditRepositoryInterface):
    def __init__(self, db: Session):
        self.db = db

    def create(self, user_id: int | None, activity: str, description: str) -> AuditLog:
        log = AuditLog(
            user_id=user_id,
            activity=activity,
            description=description,
        )
        self.db.add(log)
        self.db.flush()
        return log

    def get_all(self) -> list[AuditLog]:
        return self.db.query(AuditLog).order_by(
            AuditLog.created_at.desc()
        ).all()

    def get_by_user(self, user_id: int) -> list[AuditLog]:
        return self.db.query(AuditLog).filter(
            AuditLog.user_id == user_id
        ).order_by(AuditLog.created_at.desc()).all()

    def record_request_log(
        self,
        ip_address: str,
        endpoint: str,
        status_code: int,
    ) -> AuditLog:
        return self.create(
            user_id=None,
            activity=HTTP_REQUEST_ACTIVITY,
            description=json.dumps(
                {
                    "ip_address": ip_address,
                    "endpoint": endpoint,
                    "status_code": status_code,
                },
                separators=(",", ":"),
            ),
        )

    def get_request_logs(self) -> list[AuditLog]:
        return self.db.query(AuditLog).filter(
            AuditLog.activity == HTTP_REQUEST_ACTIVITY
        ).order_by(
            AuditLog.created_at.desc(),
            AuditLog.id.desc(),
        ).all()
