from data_access.database import engine, Base

# Memuat seluruh model agar terdaftar pada Base.metadata
import models

def create_tables():
    print("Memulai pembuatan tabel StudySpot...")

    Base.metadata.create_all(bind=engine)

    print("Semua tabel berhasil dibuat!")


if __name__ == "__main__":
    create_tables()
