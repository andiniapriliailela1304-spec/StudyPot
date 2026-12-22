from fastapi.testclient import TestClient

from core.auth import get_current_user
from data_access.database import Base, get_db
from main import app
from models.user import User
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
import models


def test_student_cannot_access_admin_endpoints():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)

    with Session(engine) as db:
        student = User(
            name="Test Student",
            email="student-role@example.test",
            password_hash="not-used",
            role="student",
        )
        db.add(student)
        db.commit()
        db.refresh(student)

        def override_get_db():
            yield db

        def override_current_user():
            return student

        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_current_user

        try:
            with TestClient(app) as client:
                assert client.get("/admin/places").status_code == 403
                assert client.get("/audit-logs/summary").status_code == 403
                assert client.get("/audit-logs/statistics").status_code == 403
        finally:
            app.dependency_overrides.clear()

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_profile_endpoint_requires_authentication():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    try:
        client = TestClient(app)
        response = client.get("/me")
        assert response.status_code == 401
        assert response.json()["detail"] == "Token autentikasi diperlukan"
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
