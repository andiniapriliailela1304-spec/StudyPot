from business_logic.user_repository_interface import UserRepositoryInterface
from core.security import (
    create_access_token,
    hash_password,
    verify_password,
)


def register_user(
    repository: UserRepositoryInterface,
    name: str,
    email: str,
    password: str,
):
    normalized_email = email.strip().lower()
    if repository.get_by_email(normalized_email):
        raise ValueError("Email sudah terdaftar")

    hashed_password = hash_password(password)
    return repository.create_user(
        name=name,
        email=normalized_email,
        password_hash=hashed_password,
    )


def login_user(
    repository: UserRepositoryInterface,
    email: str,
    password: str,
):
    normalized_email = email.strip().lower()
    user = repository.get_by_email(normalized_email)

    if user is None or not verify_password(password, user.password_hash):
        raise ValueError("Email atau password salah")

    repository.record_login(user)

    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "role": user.role,
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user,
    }
