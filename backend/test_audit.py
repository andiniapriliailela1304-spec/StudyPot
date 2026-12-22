from data_access.database import SessionLocal
from business_logic.audit_service import create_audit_log

if __name__ == "__main__":
    db = SessionLocal()
    try:
        log = create_audit_log(
            db=db,
            user_id=2,
            activity="TEST",
            description="Pengujian fitur Audit Log StudySpot"
        )
        print("Audit Log berhasil disimpan!")
        print("ID:", log.id)
        print("Aktivitas:", log.activity)
    finally:
        db.close()