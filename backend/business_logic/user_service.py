
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from models.user import User
from core.security import hash_password
from core.security import verify_password, create_access_token
from business_logic.audit_service import create_audit_log

def register_user(db: Session, name: str, email: str, password: str):
    email = email.strip().lower()
    # Periksa apakah email sudah digunakan
    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise ValueError("Email sudah terdaftar")

    # Hash password sebelum disimpan
    hashed_password = hash_password(password)

    # Buat objek user baru
    new_user = User(
        name=name,
        email=email,
        password_hash=hashed_password,
        role="student"
    )

    try:
        db.add(new_user)
        db.flush()
        create_audit_log(
            db,
            user_id=new_user.id,
            activity="REGISTER",
            description="Pengguna menyelesaikan registrasi",
        )
        db.commit()
        db.refresh(new_user)
        return new_user

    except IntegrityError:
        db.rollback()
        raise ValueError("Email sudah terdaftar")


def login_user(db: Session, email: str, password: str):
    email = email.strip().lower()
    # Cari pengguna berdasarkan email
    user = db.query(User).filter(
        User.email == email
    ).first()

    # Periksa apakah akun ditemukan
    if not user:
        raise ValueError("Email atau password salah")

    # Verifikasi password
    if not verify_password(password, user.password_hash):
        raise ValueError("Email atau password salah")

    create_audit_log(
        db,
        user_id=user.id,
        activity="LOGIN",
        description="Pengguna berhasil login",
    )
    db.commit()

    # Buat JWT
    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "role": user.role
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }
