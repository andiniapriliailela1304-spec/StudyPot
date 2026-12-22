from data_access.database import SessionLocal
from data_access.audit_repository import SQLAlchemyAuditRepository

if __name__ == "__main__":
    db = SessionLocal()
    try:
        repository = SQLAlchemyAuditRepository(db)
        logs = repository.get_all()
        print("Total Audit Log:", len(logs))

        for log in logs:
            print(log.id, log.activity, log.user_id)
    finally:
        db.close()