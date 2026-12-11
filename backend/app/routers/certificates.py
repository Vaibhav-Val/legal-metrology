"""
LegalMetro Verify — Certificates Router

Endpoints:
  GET /api/certificates               — list certificates (trader: own; admin: all)
  GET /api/certificates/{id}          — single certificate detail
  GET /api/certificates/verify/{id}   — PUBLIC signature verification (no auth)
  GET /api/certificates/{id}/download — redirect to PDF
"""
import json
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Certificate, VerificationRequest, Instrument, User, UserRole
from app.config import settings, resolve_storage_path
import app.schemas as schemas

router = APIRouter(prefix="/api/certificates", tags=["certificates"])


def _cert_to_out(cert: Certificate) -> dict:
    """Convert a Certificate ORM object to a response dict."""
    return {
        "id":            cert.id,
        "request_id":    cert.request_id,
        "instrument_id": cert.instrument_id,
        "inspector_id":  cert.inspector_id,
        "issued_at":     cert.issued_at,
        "expires_at":    cert.expires_at,
        "is_revoked":    cert.is_revoked,
        "verify_url":    f"{settings.BASE_URL}/verify/{cert.id}",
    }


@router.get("", response_model=list[schemas.CertificateOut])
def list_certificates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Trader: sees certificates for their own instruments.
    Inspector/Admin: sees all certificates.
    """
    if current_user.role == UserRole.trader:
        # Join via verification_request → instrument → owner
        certs = (
            db.query(Certificate)
            .join(VerificationRequest, Certificate.request_id == VerificationRequest.id)
            .filter(VerificationRequest.trader_id == current_user.id)
            .order_by(Certificate.issued_at.desc())
            .all()
        )
    else:
        certs = db.query(Certificate).order_by(Certificate.issued_at.desc()).all()

    return [_cert_to_out(c) for c in certs]


@router.get("/verify/{cert_id}")
def verify_certificate_public(cert_id: str, db: Session = Depends(get_db)):
    """
    PUBLIC endpoint — no authentication required.
    Re-checks the Ed25519 signature and returns VALID / EXPIRED / TAMPERED.
    Used by the QR code scan and the public verification page.
    """
    cert = db.query(Certificate).filter(Certificate.id == cert_id).first()
    if not cert:
        raise HTTPException(404, detail="Certificate not found")

    # 1. Check revocation
    if cert.is_revoked:
        return {"status": "REVOKED", "detail": "This certificate has been revoked."}

    # 2. Check expiry
    if cert.expires_at < datetime.utcnow():
        return {
            "status":     "EXPIRED",
            "detail":     f"Certificate expired on {cert.expires_at.date()}",
            "issued_at":  cert.issued_at.isoformat(),
            "expires_at": cert.expires_at.isoformat(),
        }

    # 3. Verify cryptographic signature
    try:
        from certs.certificate import verify_certificate as _verify
        valid = _verify(cert.certificate_data, cert.signature)
    except Exception as exc:
        return {"status": "ERROR", "detail": str(exc)}

    if not valid:
        return {"status": "TAMPERED", "detail": "Signature verification failed — certificate may have been modified."}

    # 4. Parse and return certificate details
    payload = json.loads(cert.certificate_data)
    return {
        "status":      "VALID",
        "cert_id":     cert_id,
        "instrument":  payload.get("instrument"),
        "issued_at":   cert.issued_at.isoformat(),
        "expires_at":  cert.expires_at.isoformat(),
        "inspector_id": payload.get("inspector_id"),
        "measured_weight_kg": payload.get("measured_weight_kg"),
        "seal":        payload.get("seal"),
    }


@router.get("/{cert_id}", response_model=schemas.CertificateOut)
def get_certificate(
    cert_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cert = db.query(Certificate).filter(Certificate.id == cert_id).first()
    if not cert:
        raise HTTPException(404, "Certificate not found")
    return _cert_to_out(cert)


@router.get("/{cert_id}/download")
def download_certificate_pdf(
    cert_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Download the PDF certificate."""
    cert = db.query(Certificate).filter(Certificate.id == cert_id).first()
    if not cert:
        raise HTTPException(404, "Certificate not found")
    if not cert.pdf_path:
        raise HTTPException(404, "PDF not yet generated")

    pdf_file = resolve_storage_path(cert.pdf_path)
    if not pdf_file.exists():
        raise HTTPException(404, "PDF file not found on server")

    return FileResponse(
        str(pdf_file),
        media_type="application/pdf",
        filename=f"certificate_{cert_id[:8]}.pdf",
    )
