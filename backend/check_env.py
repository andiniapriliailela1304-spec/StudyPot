from pathlib import Path
import os

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env", override=False)

secret_token = os.getenv("SECRET_TOKEN")
if secret_token:
    print("SECRET_TOKEN berhasil dibaca dan tersedia.")
else:
    print("SECRET_TOKEN belum tersedia. Periksa konfigurasi .env.")
