"""
LegalMetro Verify — SQLAlchemy ORM Models

Tables:
  users                  — Auth users with roles (trader / inspector / admin)
  instruments            — Weighing/measuring instruments
  verification_requests  — Workflow: Requested → In Review → Approved/Rejected
  certificates           — Signed digital certificates
  audit_log              — Tamper-evident hash-chain log
"""
import uuid
import enum
from datetime import datetime

from sqlalchemy import (
    Column, String, Integer, Float, DateTime, Boolean,
    ForeignKey, Text, Enum as SAEnum
)
from sqlalchemy.orm import relationship
from app.database import Base


def new_uuid() -> str:
    return str(uuid.uuid4())


# ── Enums ─────────────────────────────────────────────────────────────────────

class UserRole(str, enum.Enum):
    trader    = "trader"
    inspector = "inspector"
    admin     = "admin"


class VerificationStatus(str, enum.Enum):
    requested  = "requested"
    in_review  = "in_review"
    approved   = "approved"
    rejected   = "rejected"
    expired    = "expired"


# ── Models ────────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id               = Column(String, primary_key=True, default=new_uuid)
    username         = Column(String(64), unique=True, nullable=False, index=True)
    email            = Column(String(128), unique=True, nullable=False)
    hashed_password  = Column(String, nullable=False)
    full_name        = Column(String(128))
    role             = Column(SAEnum(UserRole), nullable=False, default=UserRole.trader)
    is_active        = Column(Boolean, default=True)
    created_at       = Column(DateTime, default=datetime.utcnow)

    instruments  = relationship("Instrument", back_populates="owner")
    requests     = relationship("VerificationRequest", back_populates="trader",
                                foreign_keys="VerificationRequest.trader_id")
    inspections  = relationship("VerificationRequest", back_populates="inspector",
                                foreign_keys="VerificationRequest.inspector_id")


class Instrument(Base):
    __tablename__ = "instruments"

    id              = Column(String, primary_key=True, default=new_uuid)
    owner_id        = Column(String, ForeignKey("users.id"), nullable=False)
    owner_name      = Column(String(128), nullable=False)
    shop_name       = Column(String(128), nullable=False)
    instrument_type = Column(String(64),  nullable=False)   # e.g. "Platform Scale"
    capacity        = Column(String(32),  nullable=False)   # e.g. "100 kg"
    serial_number   = Column(String(64),  unique=True, nullable=False, index=True)
    manufacturer    = Column(String(128), nullable=False)
    location        = Column(String(256), nullable=False)
    is_active       = Column(Boolean, default=True)
    registered_at   = Column(DateTime, default=datetime.utcnow)

    owner    = relationship("User", back_populates="instruments")
    requests = relationship("VerificationRequest", back_populates="instrument")


class VerificationRequest(Base):
    __tablename__ = "verification_requests"

    id           = Column(String, primary_key=True, default=new_uuid)
    instrument_id = Column(String, ForeignKey("instruments.id"), nullable=False)
    trader_id    = Column(String, ForeignKey("users.id"), nullable=False)
    inspector_id = Column(String, ForeignKey("users.id"), nullable=True)

    status = Column(SAEnum(VerificationStatus), default=VerificationStatus.requested, nullable=False)
    notes  = Column(Text)

    # Vision results (populated after inspector uploads photos)
    display_image_path = Column(String)   # path to uploaded scale photo
    seal_image_path    = Column(String)   # path to uploaded seal photo
    ocr_weight         = Column(Float)    # weight read by OCR (kg)
    ocr_confidence     = Column(Float)    # OCR confidence score [0.0, 1.0]
    manual_weight      = Column(Float)    # inspector manual override
    seal_match_score   = Column(Float)    # ORB+SSIM similarity [0.0, 1.0]
    seal_pass          = Column(Boolean)  # True = seal OK

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    instrument  = relationship("Instrument", back_populates="requests")
    trader      = relationship("User", back_populates="requests",    foreign_keys=[trader_id])
    inspector   = relationship("User", back_populates="inspections", foreign_keys=[inspector_id])
    certificate = relationship("Certificate", back_populates="request", uselist=False)


class Certificate(Base):
    __tablename__ = "certificates"

    id           = Column(String, primary_key=True, default=new_uuid)
    request_id   = Column(String, ForeignKey("verification_requests.id"), unique=True, nullable=False)
    instrument_id = Column(String, ForeignKey("instruments.id"), nullable=False)
    inspector_id = Column(String, ForeignKey("users.id"), nullable=False)

    certificate_data = Column(Text, nullable=False)  # canonical JSON (what was signed)
    signature        = Column(Text, nullable=False)  # hex-encoded Ed25519 signature
    qr_code_path     = Column(String)                # path to QR PNG
    pdf_path         = Column(String)                # path to PDF

    issued_at  = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)
    is_revoked = Column(Boolean, default=False)

    request = relationship("VerificationRequest", back_populates="certificate")


class AuditLog(Base):
    __tablename__ = "audit_log"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    event_type  = Column(String(64), nullable=False)   # e.g. "CERTIFICATE_ISSUED"
    actor_id    = Column(String, ForeignKey("users.id"), nullable=True)
    target_id   = Column(String)                        # instrument/request/cert ID
    description = Column(Text)
    prev_hash   = Column(String(64))  # SHA-256 of previous record — forms the chain
    record_hash = Column(String(64))  # SHA-256 of this record's content
    created_at  = Column(DateTime, default=datetime.utcnow)
