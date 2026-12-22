from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import models  
from core.auth import get_current_user
from data_access.database import Base, get_db
from main import app
from models.user import User


@pytest.fixture
def api_client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)

    with Session(engine) as db:
        admin = User(
            name="Admin Test",
            email="admin-api@example.test",
            password_hash="test-hash",
            role="admin",
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)

        def override_get_db():
            yield db

        def override_current_user():
            return admin

        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_current_user

        try:
            with TestClient(app) as client:
                yield client
        finally:
            app.dependency_overrides.clear()

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def valid_place_payload() -> dict:
    return {
        "name": "Perpustakaan Uji",
        "address": "Samata, Gowa",
        "district": "Somba Opu",
        "category": "Library",
        "description": "Tempat belajar untuk pengujian API.",
        "facilities": "WiFi, AC",
        "access_type": "public",
        "total_seats": 20,
        "latitude": -5.18,
        "longitude": 119.49,
        "phone": "081234567890",
        "website": "https://example.test",
    }


def test_post_place_valid_data_returns_201_and_persists(api_client: TestClient):
    response = api_client.post("/places", json=valid_place_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Perpustakaan Uji"
    assert body["total_seats"] == 20
    assert isinstance(body["id"], int)


def test_get_places_returns_200_and_saved_data(api_client: TestClient):
    created = api_client.post("/places", json=valid_place_payload())
    assert created.status_code == 201

    response = api_client.get("/places")

    assert response.status_code == 200
    assert any(place["id"] == created.json()["id"] for place in response.json())


@pytest.mark.parametrize(
    "payload",
    [
        {**valid_place_payload(), "name": ""},
        {**valid_place_payload(), "total_seats": "banyak"},
        {**valid_place_payload(), "total_seats": -1},
    ],
    ids=["field-kosong", "tipe-data-salah", "nilai-di-luar-batas"],
)
def test_post_place_invalid_data_returns_422(
    api_client: TestClient,
    payload: dict,
):
    response = api_client.post("/places", json=payload)

    assert response.status_code == 422
    assert "detail" in response.json()


def test_post_register_duplicate_email_returns_client_error(api_client: TestClient):
    payload = {
        "name": "Mahasiswa Uji",
        "email": "duplicate@example.com",
        "password": "StrongPass123",
    }

    first_response = api_client.post("/register", json=payload)
    second_response = api_client.post("/register", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 400
    assert "terdaftar" in second_response.json()["detail"].lower()


def test_put_place_updates_existing_record(api_client: TestClient):
    created = api_client.post("/places", json=valid_place_payload())
    assert created.status_code == 201
    place_id = created.json()["id"]

    response = api_client.put(
        f"/places/{place_id}",
        json={"name": "Perpustakaan Diperbarui", "total_seats": 25},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Perpustakaan Diperbarui"
    assert response.json()["total_seats"] == 25


def test_put_place_not_found_returns_404(api_client: TestClient):
    response = api_client.put(
        "/places/999999",
        json={"name": "Tempat Tidak Ada"},
    )

    assert response.status_code == 404


def test_delete_place_returns_success_and_deactivates_record(api_client: TestClient):
    created = api_client.post("/places", json=valid_place_payload())
    assert created.status_code == 201
    place_id = created.json()["id"]

    response = api_client.delete(f"/places/{place_id}")

    assert response.status_code == 200
    assert response.json()["place_id"] == place_id

    # Soft-deleted places are hidden from public detail but retained for admins.
    public_detail = api_client.get(f"/places/{place_id}")
    assert public_detail.status_code == 404

    admin_places = api_client.get("/admin/places")
    assert admin_places.status_code == 200
    saved_record = next(place for place in admin_places.json() if place["id"] == place_id)
    assert saved_record["is_active"] is False


def test_delete_place_not_found_returns_404(api_client: TestClient):
    response = api_client.delete("/places/999999")

    assert response.status_code == 404
