import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from dotenv import load_dotenv
from pwdlib import PasswordHash

# Ambil konfigurasi dari .env di root proyek, bukan bergantung pada
# folder kerja saat perintah uvicorn/pytest dijalankan.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=ENV_FILE, override=False)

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
    raise RuntimeError(
        "SECRET_TOKEN harus diatur di file .env dan memiliki minimal 32 karakter."
    )


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str):
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
