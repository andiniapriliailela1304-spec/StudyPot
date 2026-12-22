from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from business_logic.user_repository_interface import UserRepositoryInterface
from models.audit_log import AuditLog
from models.user import User


class SQLAlchemyUserRepository(UserRepositoryInterface):
    """Implementasi repository pengguna menggunakan SQLAlchemy."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_email(self, email: str):
        return self.db.query(User).filter(User.email == email).first()

    def get_by_id(self, user_id: int):
        return self.db.query(User).filter(User.id == user_id).first()

    def create_user(self, name: str, email: str, password_hash: str):
        user = User(
            name=name,
            email=email,
            password_hash=password_hash,
            role="student",
        )
        try:
            self.db.add(user)
            self.db.flush()
            self.db.add(
                AuditLog(
                    user_id=user.id,
                    activity="REGISTER",
                    description="Pengguna menyelesaikan registrasi",
                )
            )
            self.db.commit()
            self.db.refresh(user)
            return user
        except IntegrityError:
            self.db.rollback()
            raise ValueError("Email sudah terdaftar")
        except Exception:
            self.db.rollback()
            raise

    def record_login(self, user: User) -> None:
        try:
            self.db.add(
                AuditLog(
                    user_id=user.id,
                    activity="LOGIN",
                    description="Pengguna berhasil login",
                )
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
