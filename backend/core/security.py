from pwdlib import PasswordHash
import os
import jwt

from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()

# ==================================
# PASSWORD HASHING
# ==================================

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Mengubah password menjadi hash."""
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Memeriksa kecocokan password dengan hash."""
    return password_hash.verify(plain_password, hashed_password)


# ==================================
# JWT CONFIGURATION
# ==================================

SECRET_KEY = os.getenv("SECRET_TOKEN")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise RuntimeError("SECRET_TOKEN harus diatur dan memiliki minimal 32 karakter")


def create_access_token(data: dict):
    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    encoded_jwt = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return encoded_jwt


def decode_access_token(token: str):
    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM]
    )
