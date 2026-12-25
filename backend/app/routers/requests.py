import logging

from fastapi import APIRouter, Depends, HTTPException
from schemas import IntroRequestCreate, RequestResponse
from email_utils import send_approval_email
from security import verify_token
import db

log = logging.getLogger("uvicorn.error")
router = APIRouter(prefix="/requests", tags=["requests"])


@router.get("/", response_model=list[RequestResponse])
def get_requests(_: None = Depends(verify_token)):
    try:
        return db.get_all_requests()
    except Exception:
        log.exception("Failed to fetch requests")
        raise HTTPException(status_code=500, detail="Failed to fetch requests.")


@router.post("/", status_code=201)
def create_request(payload: IntroRequestCreate):
    try:
        db.save_intro_request(**payload.model_dump())
        return {"message": "Request saved successfully."}
    except db.RequestNotAllowed as e:
        raise HTTPException(status_code=409, detail=str(e))
    except Exception:
        log.exception("Failed to save request")
        raise HTTPException(status_code=500, detail="Failed to save request.")


@router.put("/{request_id}/approve")
def approve_request(request_id: int, _: None = Depends(verify_token)):
    return _change_status(request_id, "Pending", "Approved")


@router.patch("/{request_id}/close")
def close_request(request_id: int, _: None = Depends(verify_token)):
    return _change_status(request_id, "Approved", "Closed")


def _change_status(request_id: int, current: str, new: str):
    try:
        changed = db.change_request_status(request_id, current, new)
    except Exception:
        log.exception("Failed to update request")
        raise HTTPException(status_code=500, detail="Failed to update request status.")
    if not changed:
        raise HTTPException(status_code=409, detail=f"This request is no longer {current.lower()}. Please refresh the page.")
    return {"message": f"Request {request_id} is now {new}."}


@router.post("/{request_id}/send-approval-email")
def send_email(request_id: int, _: None = Depends(verify_token)):
    request = db.get_request(request_id)
    if not request or request["status"] != "Approved":
        raise HTTPException(status_code=404, detail="Approved request not found.")
    try:
        send_approval_email(request["client_name"], request["client_email"], request["counselor_name"])
        return {"message": "Approval email sent."}
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception:
        log.exception("Failed to send approval email")
        raise HTTPException(status_code=500, detail="Failed to send approval email.")
