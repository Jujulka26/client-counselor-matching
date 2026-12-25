import logging

from fastapi import APIRouter, Depends, HTTPException
from schemas import EnquiryRequest, UpdateEnquiryStatus
from email_utils import send_enquiry_email
from security import verify_token
import db

log = logging.getLogger("uvicorn.error")
router = APIRouter(prefix="/contact", tags=["contact"])


@router.post("/send-enquiry")
def send_enquiry(payload: EnquiryRequest):
    # Persist first so the enquiry is never lost even if email delivery fails.
    try:
        db.save_enquiry(payload.name, payload.email, payload.subject, payload.message)
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to save enquiry.")

    try:
        send_enquiry_email(payload.name, payload.email, payload.subject, payload.message)
    except Exception:
        # Already saved for the admin's Enquiries page, so the client must not be told it failed
        log.exception("Enquiry saved, but the email could not be sent")
    return {"message": "Enquiry received."}


@router.get("/enquiries")
def list_enquiries(_: None = Depends(verify_token)):
    try:
        return db.get_enquiries()
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to fetch enquiries.")


@router.patch("/enquiries/{enquiry_id}")
def set_enquiry_status(enquiry_id: int, payload: UpdateEnquiryStatus, _: None = Depends(verify_token)):
    try:
        db.update_enquiry_status(enquiry_id, payload.status)
        return {"message": f"Enquiry {enquiry_id} updated to {payload.status}."}
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to update enquiry.")
