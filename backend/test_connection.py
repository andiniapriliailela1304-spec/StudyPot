from sqlalchemy import text
from data_access.database import engine

if __name__ == "__main__":
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT version()"))
            print("Koneksi database berhasil!")
            print(result.fetchone()[0])
    except Exception as error:
        print("Koneksi database gagal!")
        print(error)