"""
LegalMetro Verify — Admin Router

Endpoints:
  GET /api/admin/dashboard          — aggregate stats for the admin dashboard
  GET /api/admin/audit-log          — paginated tamper-evident audit log
  GET /api/admin/audit-log/verify   — verify the integrity of the entire hash chain
"""
import hashlib
import json
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth import require_role
from app.database import get_db
from app.models import (
    Instrument, VerificationRequest, Certificate, AuditLog,
    User, UserRole, VerificationStatus
)
import app.schemas as schemas

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/dashboard", response_model=schemas.DashboardStats)
def dashboard(
    db: Session = Depends(get_db),
    _: User = Depends(require_role(UserRole.admin)),
):
    """
    Aggregate statistics for the admin dashboard:
    - Total instruments, verified, expiring within 30 days, rejected
    - List of certificates expiring soon (alerts)
    """
    now = datetime.utcnow()
    soon = now + timedelta(days=30)

    total_instruments   = db.query(Instrument).count()
    total_verified      = db.query(Certificate).filter(Certificate.is_revoked == False).count()
    total_rejected      = (
        db.query(VerificationRequest)
        .filter(VerificationRequest.status == VerificationStatus.rejected)
        .count()
    )

    # Certificates expiring within 30 days (and not yet expired)
    expiring_certs = (
        db.query(Certificate)
        .filter(Certificate.expires_at > now, Certificate.expires_at <= soon, Certificate.is_revoked == False)
        .all()
    )
    expiring_in_30_days = len(expiring_certs)

    # Build alert list with instrument details
    alerts = []
    for cert in expiring_certs:
        inst = db.query(Instrument).filter(Instrument.id == cert.instrument_id).first()
        alerts.append({
            "cert_id":       cert.id,
            "instrument_id": cert.instrument_id,
            "serial_number": inst.serial_number if inst else "?",
            "owner_name":    inst.owner_name   if inst else "?",
            "expires_at":    cert.expires_at.isoformat(),
        })

    return schemas.DashboardStats(
        total_instruments=total_instruments,
        total_verified=total_verified,
        expiring_in_30_days=expiring_in_30_days,
        total_rejected=total_rejected,
        expiry_alerts=alerts,
    )


@router.get("/audit-log")
def get_audit_log(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(require_role(UserRole.admin)),
):
    """Return paginated audit log entries (newest first)."""
    total = db.query(AuditLog).count()
    records = (
        db.query(AuditLog)
        .order_by(AuditLog.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return {
        "total": total,
        "skip":  skip,
        "limit": limit,
        "records": [
            {
                "id":          r.id,
                "event_type":  r.event_type,
                "actor_id":    r.actor_id,
                "target_id":   r.target_id,
                "description": r.description,
                "prev_hash":   r.prev_hash,
                "record_hash": r.record_hash,
                "created_at":  r.created_at.isoformat() if r.created_at else None,
            }
            for r in records
        ],
    }


@router.get("/audit-log/verify")
def verify_audit_chain(
    db: Session = Depends(get_db),
    _: User = Depends(require_role(UserRole.admin)),
):
    """
    Verify the integrity of the entire audit log hash chain.
    Re-computes each record's hash and checks prev_hash links.
    Returns:
      - intact: True/False
      - total_records checked
      - first_broken_id (if any)
    """
    records = db.query(AuditLog).order_by(AuditLog.id.asc()).all()

    if not records:
        return {"intact": True, "total_records": 0, "message": "No audit records found."}

    genesis_prev = "0" * 64
    prev_hash = genesis_prev

    for rec in records:
        # Reconstruct the content that was hashed when the record was created
        content = json.dumps({
            "event_type":  rec.event_type,
            "actor_id":    rec.actor_id,
            "target_id":   rec.target_id,
            "description": rec.description,
            "prev_hash":   rec.prev_hash,
        }, sort_keys=True)
        expected_hash = hashlib.sha256(content.encode()).hexdigest()

        # Check 1: prev_hash matches what we expect
        if rec.prev_hash != prev_hash:
            return {
                "intact":           False,
                "total_records":    len(records),
                "first_broken_id":  rec.id,
                "detail":           f"Record {rec.id}: prev_hash mismatch (chain broken)",
            }

        # Check 2: record_hash is correct
        if rec.record_hash != expected_hash:
            return {
                "intact":          False,
                "total_records":   len(records),
                "first_broken_id": rec.id,
                "detail":          f"Record {rec.id}: record_hash mismatch (record tampered)",
            }

        prev_hash = rec.record_hash

    return {
        "intact":        True,
        "total_records": len(records),
        "message":       f"All {len(records)} audit records verified. Chain is intact.",
    }
