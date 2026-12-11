"""
LegalMetro Verify — Verification Requests Router

Flow:
  1. Trader POSTs /api/verifications        → status: requested
  2. Inspector POSTs /upload               → uploads photos, OCR runs → status: in_review
  3. Inspector POSTs /review               → approve/reject → status: approved/rejected
     If approved: certificate is issued, QR generated, PDF exported, audit log updated.
"""
import hashlib
import json
import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_role
from app.database import get_db
from app.models import (
    Instrument, VerificationRequest, VerificationStatus,
    User, UserRole, AuditLog, Certificate
)
import app.schemas as schemas
from app.config import settings, to_storage_relative_path, resolve_storage_path

router = APIRouter(prefix="/api/verifications", tags=["verifications"])

# Directory for uploaded images
UPLOAD_DIR = Path(settings.BASE_DIR) / "uploads" / "images"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ── Audit log helper ──────────────────────────────────────────────────────────

def add_audit_log(db: Session, event_type: str, actor_id: str, target_id: str, description: str):
    """
    Append a tamper-evident record to the audit log.
    Each record stores a SHA-256 hash of the previous record (hash chain).
    """
    # Get the hash of the most recent record
    last = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
    prev_hash = last.record_hash if last else "0" * 64  # genesis

    # Build the content that will be hashed
    content = json.dumps({
        "event_type":  event_type,
        "actor_id":    actor_id,
        "target_id":   target_id,
        "description": description,
        "prev_hash":   prev_hash,
    }, sort_keys=True)
    record_hash = hashlib.sha256(content.encode()).hexdigest()

    log = AuditLog(
        event_type=event_type,
        actor_id=actor_id,
        target_id=target_id,
        description=description,
        prev_hash=prev_hash,
        record_hash=record_hash,
    )
    db.add(log)
    # Note: caller commits


# ── Save uploaded file ────────────────────────────────────────────────────────

def save_upload(file: UploadFile, subfolder: str) -> str:
    """Save an uploaded file and return its path relative to BASE_DIR."""
    dest_dir = UPLOAD_DIR / subfolder
    dest_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(file.filename or "img.jpg").suffix or ".jpg"
    filename = f"{uuid.uuid4()}{ext}"
    dest = dest_dir / filename
    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)
    return to_storage_relative_path(dest)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("", response_model=schemas.VerificationRequestOut, status_code=201)
def create_verification_request(
    payload: schemas.VerificationRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.trader)),
):
    """Trader requests verification for one of their instruments."""
    inst = db.query(Instrument).filter(Instrument.id == payload.instrument_id).first()
    if not inst:
        raise HTTPException(404, "Instrument not found")
    if inst.owner_id != current_user.id:
        raise HTTPException(403, "This instrument does not belong to you")

    # Check no pending request exists
    pending = db.query(VerificationRequest).filter(
        VerificationRequest.instrument_id == inst.id,
        VerificationRequest.status.in_([VerificationStatus.requested, VerificationStatus.in_review]),
    ).first()
    if pending:
        raise HTTPException(400, "A verification request is already pending for this instrument")

    req = VerificationRequest(
        instrument_id=payload.instrument_id,
        trader_id=current_user.id,
        notes=payload.notes,
    )
    db.add(req)
    add_audit_log(db, "VERIFICATION_REQUESTED", current_user.id, inst.id,
                  f"Trader {current_user.username} requested verification for {inst.serial_number}")
    db.commit()
    db.refresh(req)
    return req


@router.get("", response_model=list[schemas.VerificationRequestOut])
def list_verification_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Trader: sees their own requests.
    Inspector: sees all requests.
    Admin: sees all requests.
    """
    if current_user.role == UserRole.trader:
        return db.query(VerificationRequest).filter(
            VerificationRequest.trader_id == current_user.id
        ).order_by(VerificationRequest.created_at.desc()).all()
    return db.query(VerificationRequest).order_by(VerificationRequest.created_at.desc()).all()


@router.get("/{req_id}", response_model=schemas.VerificationRequestOut)
def get_verification_request(
    req_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(VerificationRequest).filter(VerificationRequest.id == req_id).first()
    if not req:
        raise HTTPException(404, "Verification request not found")
    if current_user.role == UserRole.trader and req.trader_id != current_user.id:
        raise HTTPException(403, "Access denied")
    return req


@router.post("/{req_id}/upload", response_model=schemas.UploadResult)
def upload_images(
    req_id: str,
    display_image: UploadFile = File(..., description="Photo of the digital scale display"),
    seal_image: UploadFile = File(..., description="Photo of the verification seal"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.inspector, UserRole.admin)),
):
    """
    Inspector uploads the scale display photo and seal photo.
    - OCR reads the weight from the display image.
    - Seal check compares with any previous seal reference.
    - Request status moves to 'in_review'.
    """
    req = db.query(VerificationRequest).filter(VerificationRequest.id == req_id).first()
    if not req:
        raise HTTPException(404, "Verification request not found")
    if req.status not in (VerificationStatus.requested, VerificationStatus.in_review):
        raise HTTPException(400, f"Cannot upload: request is in status '{req.status}'")

    # Save files (stored as relative paths in DB for portability across environments)
    display_path = save_upload(display_image, "display")
    seal_path    = save_upload(seal_image, "seals")
    display_abs  = str(resolve_storage_path(display_path))
    seal_abs     = str(resolve_storage_path(seal_path))

    # --- OCR ---
    try:
        from vision.ocr import read_weight_from_image
        ocr = read_weight_from_image(display_abs)
    except Exception as exc:
        # OCR failure is non-fatal; inspector will enter weight manually
        from vision.ocr import OCRResult
        ocr = OCRResult(weight=None, confidence=0.0, raw_text=str(exc), needs_manual=True)

    # --- Seal check ---
    try:
        from vision.seal import check_seal
        # Use previous seal image as reference if available
        prev_req = (
            db.query(VerificationRequest)
            .filter(
                VerificationRequest.instrument_id == req.instrument_id,
                VerificationRequest.status == VerificationStatus.approved,
                VerificationRequest.seal_image_path.isnot(None),
            )
            .order_by(VerificationRequest.updated_at.desc())
            .first()
        )
        ref_seal = str(resolve_storage_path(prev_req.seal_image_path)) if prev_req else None
        seal = check_seal(seal_abs, ref_seal)
    except Exception as exc:
        from vision.seal import SealResult
        seal = SealResult(match_score=0.0, passed=False, method=f"error: {exc}")

    # Update the request record
    req.inspector_id       = current_user.id
    req.display_image_path = display_path
    req.seal_image_path    = seal_path
    req.ocr_weight         = ocr.weight
    req.ocr_confidence     = ocr.confidence
    req.seal_match_score   = seal.match_score
    req.seal_pass          = seal.passed
    req.status             = VerificationStatus.in_review

    add_audit_log(db, "IMAGES_UPLOADED", current_user.id, req_id,
                  f"Inspector {current_user.username} uploaded images; OCR={ocr.weight}kg conf={ocr.confidence:.2f}")
    db.commit()

    return schemas.UploadResult(
        ocr_weight=ocr.weight,
        ocr_confidence=ocr.confidence,
        ocr_raw_text=ocr.raw_text,
        needs_manual=ocr.needs_manual,
        seal_match_score=seal.match_score,
        seal_pass=seal.passed,
        seal_method=seal.method,
    )


@router.post("/{req_id}/review", response_model=schemas.VerificationRequestOut)
def review_request(
    req_id: str,
    payload: schemas.InspectorReview,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.inspector, UserRole.admin)),
):
    """
    Inspector approves or rejects after reviewing OCR results.
    If approved:
      - manual_weight overrides OCR weight (required if needs_manual)
      - Certificate is issued (signed JSON + QR + PDF)
      - Audit log updated
    """
    req = db.query(VerificationRequest).filter(VerificationRequest.id == req_id).first()
    if not req:
        raise HTTPException(404, "Verification request not found")
    if req.status not in (VerificationStatus.requested, VerificationStatus.in_review):
        raise HTTPException(400, f"Request is already in status '{req.status}'")

    # Apply manual weight override if provided
    if payload.manual_weight is not None:
        req.manual_weight = payload.manual_weight

    if payload.notes:
        req.notes = (req.notes or "") + f"\n[Inspector note] {payload.notes}"

    if payload.approve:
        # Determine the final weight for the certificate
        final_weight = req.manual_weight or req.ocr_weight
        if final_weight is None:
            raise HTTPException(400, "Weight not determined. Enter manual weight before approving.")

        # Build instrument dict for certificate payload
        inst = db.query(Instrument).filter(Instrument.id == req.instrument_id).first()
        instrument_dict = {
            "id":              inst.id,
            "owner_name":      inst.owner_name,
            "shop_name":       inst.shop_name,
            "instrument_type": inst.instrument_type,
            "capacity":        inst.capacity,
            "serial_number":   inst.serial_number,
            "manufacturer":    inst.manufacturer,
            "location":        inst.location,
        }
        seal_dict = {
            "score":  req.seal_match_score or 0.0,
            "passed": req.seal_pass or False,
        }

        # Issue the digital certificate
        try:
            from certs.certificate import issue_certificate
            cert_data = issue_certificate(
                instrument_dict=instrument_dict,
                measured_weight=final_weight,
                seal_result_dict=seal_dict,
                inspector_id=current_user.id,
            )
        except Exception as exc:
            raise HTTPException(500, f"Certificate issuance failed: {exc}")

        # Store certificate in DB
        cert = Certificate(
            id=cert_data["cert_id"],
            request_id=req.id,
            instrument_id=req.instrument_id,
            inspector_id=current_user.id,
            certificate_data=cert_data["certificate_data"],
            signature=cert_data["signature"],
            qr_code_path=cert_data["qr_code_path"],
            pdf_path=cert_data["pdf_path"],
            issued_at=cert_data["issued_at"],
            expires_at=cert_data["expires_at"],
        )
        db.add(cert)
        req.status = VerificationStatus.approved
        add_audit_log(db, "CERTIFICATE_ISSUED", current_user.id, cert_data["cert_id"],
                      f"Certificate issued for {inst.serial_number}; weight={final_weight}kg")
    else:
        req.status = VerificationStatus.rejected
        add_audit_log(db, "VERIFICATION_REJECTED", current_user.id, req_id,
                      f"Inspector {current_user.username} rejected request for instrument {req.instrument_id}")

    db.commit()
    db.refresh(req)
    return req
