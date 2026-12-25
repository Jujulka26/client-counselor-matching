"""Runs against a throwaway database. Needs a MySQL or MariaDB server (DB_HOST, DB_PORT, DB_USER, DB_PASSWORD)."""
import hashlib
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).parent.parent
DATABASE = f"ccms_test_{os.getpid()}"  # its own database, so runs never clash
os.environ["DB_NAME"] = DATABASE
sys.path[:0] = [str(ROOT / "backend" / "app"), str(ROOT / "database")]

import db
import setup as database_setup
from main import app
from routers import contact, model_performance as models, requests as requests_router
from security import hash_password

client = TestClient(app)
ADMIN = {"email": "admin@example.com", "password": "correct-password"}


def run(sql, params=()):
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute(sql, params)
    rows = cursor.fetchall() if cursor.with_rows else None
    conn.commit()
    conn.close()
    return rows


@pytest.fixture(autouse=True)
def database(monkeypatch):
    monkeypatch.setattr(requests_router, "send_approval_email", lambda *a: None)
    database_setup.create_tables()
    database_setup.add_sample_counselors()
    run("INSERT INTO tbl_user (email, password_hash, role) VALUES (%s, %s, 'admin')",
        (ADMIN["email"], hash_password(ADMIN["password"])))
    yield
    run(f"DROP DATABASE {DATABASE}")


@pytest.fixture
def admin():
    token = client.post("/auth/login", json=ADMIN).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def request_body(email="client@example.com", counselor_id=1):
    return {"client_name": "Test Client", "client_email": email, "counselor_id": counselor_id, "compatibility_score": 90.5}


@pytest.mark.parametrize("method, path", [
    ("get", "/requests/"),
    ("put", "/requests/1/approve"),
    ("patch", "/requests/1/close"),
    ("post", "/requests/1/send-approval-email"),
    ("get", "/contact/enquiries"),
    ("patch", "/contact/enquiries/1"),
    ("post", "/counselors/"),
    ("put", "/counselors/1"),
    ("delete", "/counselors/1"),
    ("get", "/model-performance/"),
    ("get", "/model-performance/history"),
    ("post", "/model-performance/retrain"),
    ("post", "/model-performance/deploy/v_initial"),
    ("delete", "/model-performance/versions/v_20260101_000000"),
])
def test_admin_pages_need_a_login(method, path):
    assert client.request(method, path).status_code == 401


def test_wrong_password_is_refused():
    assert client.post("/auth/login", json={**ADMIN, "password": "wrong"}).status_code == 401


def test_old_password_hash_still_works_and_is_upgraded():
    run("UPDATE tbl_user SET password_hash=%s", (hashlib.sha256(ADMIN["password"].encode()).hexdigest(),))
    assert client.post("/auth/login", json=ADMIN).status_code == 200
    assert run("SELECT password_hash FROM tbl_user")[0][0].startswith("scrypt$")
    assert client.post("/auth/login", json=ADMIN).status_code == 200


def test_admin_can_add_a_counselor_without_a_photo(admin):
    body = {
        "name": "New Counselor", "age": 40, "gender": "Female", "ethnicity": "Malay", "specialization": "Stress",
        "counselor_language": "English", "counselor_modality": "Cognitive", "experience_years": 9,
        "modality_desc": "Talking", "image": None, "availability": ["Weekend"],
    }
    assert client.post("/counselors/", json=body, headers=admin).status_code == 201
    assert client.get("/counselors/").json()[-1]["name"] == "New Counselor"


def test_request_goes_from_pending_to_closed_once(admin):
    assert client.post("/requests/", json=request_body()).status_code == 201
    request_id = client.get("/requests/", headers=admin).json()[0]["request_id"]

    assert client.patch(f"/requests/{request_id}/close", headers=admin).status_code == 409
    assert client.put(f"/requests/{request_id}/approve", headers=admin).status_code == 200
    assert client.put(f"/requests/{request_id}/approve", headers=admin).status_code == 409
    assert client.post(f"/requests/{request_id}/send-approval-email", headers=admin).status_code == 200
    assert client.patch(f"/requests/{request_id}/close", headers=admin).status_code == 200


def test_second_pending_request_is_refused():
    client.post("/requests/", json=request_body())
    response = client.post("/requests/", json=request_body(counselor_id=2))
    assert response.status_code == 409
    assert "already has a pending request" in response.json()["detail"]


def test_full_counselor_takes_no_more_requests():
    for i in range(db.MAX_CASELOAD):
        assert client.post("/requests/", json=request_body(f"client{i}@example.com")).status_code == 201
    response = client.post("/requests/", json=request_body("late@example.com"))
    assert response.status_code == 409
    assert "fully booked" in response.json()["detail"]


def test_enquiry_is_kept_when_the_email_fails(admin, monkeypatch):
    def fail(*args):
        raise RuntimeError("no email service")
    monkeypatch.setattr(contact, "send_enquiry_email", fail)
    body = {"name": "Ana", "email": "ana@example.com", "subject": "Hi", "message": "Hello"}
    assert client.post("/contact/send-enquiry", json=body).status_code == 200
    assert client.get("/contact/enquiries", headers=admin).json()[0]["message"] == "Hello"


@pytest.mark.parametrize("version", ["%2e%2e", "artifacts", "v_missing"])
def test_only_real_versions_can_be_deleted(admin, version):
    assert client.delete(f"/model-performance/versions/{version}", headers=admin).status_code in (404, 405)
    assert (ROOT / "ml" / "features.py").exists()


def test_going_back_restores_the_latest_first_model(admin, monkeypatch, tmp_path):
    live = tmp_path / "ensemble_soft.pkl"
    versions = tmp_path / "versions"
    for name, path in {
        "VERSIONS_DIR": versions, "ACTIVE_FILE": tmp_path / "active.txt", "_BEST_MODEL": live,
        "_TUNED_CSV": tmp_path / "tuned_result.csv", "_TRAIN_CSV": tmp_path / "train_result.csv",
    }.items():
        monkeypatch.setattr(models, name, path)
    monkeypatch.setattr(models.ml, "reload_model", lambda: None)

    live.write_text("first")
    client.get("/model-performance/history", headers=admin)
    live.write_text("first, trained again by hand")
    new = versions / "v_20260101_120000"
    new.mkdir()
    (new / "ensemble_soft.pkl").write_text("new")

    assert client.post(f"/model-performance/deploy/{new.name}", headers=admin).status_code == 200
    assert live.read_text() == "new"
    assert client.post("/model-performance/deploy/v_initial", headers=admin).status_code == 200
    assert live.read_text() == "first, trained again by hand"
