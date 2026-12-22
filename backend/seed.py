from data_access.database import SessionLocal
from models.criteria import Criteria
from business_logic.saw_service import REQUIRED_CRITERIA
import math

def seed_criteria():
    db = SessionLocal()

    try:
        stored_criteria = db.query(Criteria).all()
        existing = {criterion.name: criterion for criterion in stored_criteria}
        if len(existing) != len(stored_criteria):
            raise ValueError("Terdapat nama kriteria duplikat")
        unexpected = set(existing) - set(REQUIRED_CRITERIA)
        if unexpected:
            raise ValueError(f"Kriteria tak dikenal: {', '.join(sorted(unexpected))}")

        missing = []
        for name, (weight, criterion_type) in REQUIRED_CRITERIA.items():
            criterion = existing.get(name)
            if criterion is None:
                missing.append(Criteria(name=name, weight=weight, type=criterion_type))
                continue
            if (
                not math.isclose(criterion.weight, weight, abs_tol=1e-6)
                or criterion.type.lower() != criterion_type
            ):
                raise ValueError(f"Konfigurasi kriteria {name} tidak sesuai")

        db.add_all(missing)
        db.commit()
        print(f"{len(missing)} kriteria ditambahkan; konfigurasi SAW sudah valid.")
    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_criteria()
