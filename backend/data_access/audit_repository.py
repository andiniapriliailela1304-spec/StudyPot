from abc import ABC, abstractmethod
import json

from sqlalchemy.orm import Session

from models.audit_log import AuditLog


HTTP_REQUEST_ACTIVITY = "HTTP_REQUEST"


class AuditRepositoryInterface(ABC):

    @abstractmethod
    def get_all(self):
        pass

    @abstractmethod
    def get_by_user(self, user_id: int):
        pass


class SQLAlchemyAuditRepository(AuditRepositoryInterface):

    def __init__(self, db: Session):
        self.db = db

    def get_all(self):
        return self.db.query(AuditLog).order_by(
            AuditLog.created_at.desc()
        ).all()

    def get_by_user(self, user_id: int):
        return self.db.query(AuditLog).filter(
            AuditLog.user_id == user_id
        ).order_by(
            AuditLog.created_at.desc()
        ).all()

    def record_request_log(
        self,
        ip_address: str,
        endpoint: str,
        status_code: int,
    ) -> AuditLog:
        audit_log = AuditLog(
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
        self.db.add(audit_log)
        self.db.flush()
        return audit_log

    def get_request_logs(self) -> list[AuditLog]:
        return self.db.query(AuditLog).filter(
            AuditLog.activity == HTTP_REQUEST_ACTIVITY
        ).order_by(
            AuditLog.created_at.desc(),
            AuditLog.id.desc(),
        ).all()