from getpass import getpass

from pydantic import EmailStr, TypeAdapter
from sqlalchemy.exc import IntegrityError

from core.security import hash_password
from data_access.audit_repository import SQLAlchemyAuditRepository
from data_access.database import SessionLocal
from models.user import User


def main() -> None:
    name = input("Nama admin: ").strip()
    email = TypeAdapter(EmailStr).validate_python(
        input("Email admin: ").strip()
    ).lower()
    password = getpass("Password admin (minimal 12 karakter): ")

    if len(name) < 3 or len(email) < 3 or len(password) < 12:
        raise ValueError("Nama/email tidak valid atau password kurang dari 12 karakter")

    db = SessionLocal()
    try:
        admin = User(
            name=name,
            email=email,
            password_hash=hash_password(password),
            role="admin",
        )
        db.add(admin)
        db.flush()
        SQLAlchemyAuditRepository(db).create(
            user_id=admin.id,
            activity="ADMIN_CREATED",
            description="Akun admin dibuat melalui perintah provisioning lokal",
        )
        db.commit()
        print(f"Akun admin {email} berhasil dibuat.")
    except IntegrityError as error:
        db.rollback()
        raise ValueError("Email sudah terdaftar") from error
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
