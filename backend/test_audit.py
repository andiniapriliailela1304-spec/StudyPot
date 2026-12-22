from data_access.database import SessionLocal
from data_access.audit_repository import SQLAlchemyAuditRepository

if __name__ == "__main__":
    db = SessionLocal()
    try:
        log = SQLAlchemyAuditRepository(db).create(
            user_id=2,
            activity="TEST",
            description="Pengujian fitur Audit Log StudySpot"
        )
        db.commit()
        print("Audit Log berhasil disimpan!")
        print("ID:", log.id)
        print("Aktivitas:", log.activity)
    finally:
        db.close()