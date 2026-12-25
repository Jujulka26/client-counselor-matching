import os

import requests
import streamlit as st

BASE_URL = os.environ.get("API_URL", "http://localhost:8000")
_BACKEND_CONN_ERROR = "Cannot connect to the backend. Please make sure it is running (see README)."


def _send(method: str, path: str, **kwargs) -> requests.Response:
    """Every call to the backend goes through here, with the admin's token when there is one."""
    token = st.session_state.get("admin_token")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return requests.request(method, f"{BASE_URL}{path}", headers=headers, **kwargs)


def _error_detail(response: requests.Response) -> str:
    try:
        detail = response.json().get("detail")
    except ValueError:
        detail = None
    if isinstance(detail, str):
        return detail
    if response.status_code == 422:
        return "Some of the details are not valid. Please check them and try again."
    return "Something went wrong. Please try again."


def _request(method: str, path: str, body: dict | None = None, timeout: int = 10, files: dict | None = None):
    try:
        r = _send(method, path, json=body, files=files, timeout=timeout)
    except requests.exceptions.RequestException:
        st.error(_BACKEND_CONN_ERROR)
        st.stop()
    if r.status_code == 401:
        # The login lasts one hour
        st.session_state.pop("admin_token", None)
        st.session_state.role = "admin_login"
        st.session_state.login_notice = "Your session has ended. Please sign in again."
        st.rerun()
    if not r.ok:
        st.error(_error_detail(r))
        st.stop()
    return r.json()


def _get(path: str):          return _request("get",    path)
def _post(path: str, body):   return _request("post",   path, body, timeout=60)
def _patch(path: str, body):  return _request("patch",  path, body)
def _put(path: str, body):    return _request("put",    path, body)
def _delete(path: str):       return _request("delete", path)


# ── Counselors ─────────────────────────────────────────────────────────────────

@st.cache_data(ttl=300)
def get_counselors() -> list[dict]:
    return _get("/counselors/")


def add_counselor(data: dict):
    _post("/counselors/", data)


def update_counselor(counselor_id: int, data: dict):
    _put(f"/counselors/{counselor_id}", data)


def delete_counselor(counselor_id: int):
    _delete(f"/counselors/{counselor_id}")


# ── Auth ───────────────────────────────────────────────────────────────────────

def login(email: str, password: str) -> bool:
    try:
        r = _send("post", "/auth/login", json={"email": email, "password": password}, timeout=10)
    except requests.exceptions.RequestException:
        st.error(_BACKEND_CONN_ERROR)
        st.stop()
    if r.status_code == 401:
        return False
    if not r.ok:
        st.error(_error_detail(r))
        st.stop()
    st.session_state.admin_token = r.json()["access_token"]
    return True


# ── Requests ───────────────────────────────────────────────────────────────────

@st.cache_data(ttl=60)
def get_requests() -> list[dict]:
    return _get("/requests/")


def save_intro_request(
    client_name: str, client_email: str, counselor_id: int, compatibility_score: float,
    client_age: int = None, client_gender: str = None, client_ethnicity: str = None,
    client_issue: str = None, prev_exp: int = None, preferred_language: str = None,
    preferred_modality: str = None, preferred_c_gender: str = None,
):
    _post("/requests/", {
        "client_name": client_name,
        "client_email": client_email,
        "counselor_id": counselor_id,
        "compatibility_score": compatibility_score,
        "client_age": client_age,
        "client_gender": client_gender,
        "client_ethnicity": client_ethnicity,
        "client_issue": client_issue,
        "prev_exp": prev_exp,
        "preferred_language": preferred_language,
        "preferred_modality": preferred_modality,
        "preferred_c_gender": preferred_c_gender,
    })


def approve_request(request_id: int):
    _put(f"/requests/{request_id}/approve", {})


def close_request(request_id: int):
    _patch(f"/requests/{request_id}/close", {})


def send_approval_email(request_id: int) -> bool:
    try:
        return _send("post", f"/requests/{request_id}/send-approval-email", timeout=15).ok
    except requests.exceptions.RequestException:
        return False


# ── Contact ────────────────────────────────────────────────────────────────────

def send_enquiry_email(name: str, email: str, subject: str, message: str):
    _post("/contact/send-enquiry", {"name": name, "email": email, "subject": subject, "message": message})


@st.cache_data(ttl=60)
def get_enquiries() -> list[dict]:
    return _get("/contact/enquiries")


def update_enquiry_status(enquiry_id: int, status: str):
    _patch(f"/contact/enquiries/{enquiry_id}", {"status": status})


# ── Matching ───────────────────────────────────────────────────────────────────

@st.cache_data(ttl=300)
def get_reference_data() -> dict:
    return _get("/matching/reference-data")


def post_match(data: dict) -> dict:
    return _post("/matching/", data)


def post_shap(features: dict) -> dict:
    return _post("/matching/shap", {"features": features})


# ── Model Performance ──────────────────────────────────────────────────────────

@st.cache_data(ttl=600)
def get_model_performance() -> dict:
    return _get("/model-performance/")


def trigger_retrain(file_bytes: bytes, filename: str) -> dict:
    return _request("post", "/model-performance/retrain", files={"file": (filename, file_bytes)}, timeout=30)


def get_retrain_status(job_id: str) -> dict | None:
    try:
        r = _send("get", f"/model-performance/retrain/status/{job_id}", timeout=10)
    except requests.exceptions.RequestException:
        st.error(_BACKEND_CONN_ERROR)
        st.stop()
    if r.status_code == 404:
        return None
    if r.status_code == 401:
        # Training can outlast the login. It keeps running, and the result appears in the history.
        return {"status": "error", "error": "Your session has ended. Sign in again to see the result in the history."}
    if not r.ok:
        st.error(_error_detail(r))
        st.stop()
    return r.json()


def discard_version(version_id: str):
    _delete(f"/model-performance/versions/{version_id}")


def get_model_history() -> list[dict]:
    return _get("/model-performance/history")


def deploy_version(version_id: str) -> dict:
    result = _request("post", f"/model-performance/deploy/{version_id}", timeout=60)
    get_model_performance.clear()
    return result
