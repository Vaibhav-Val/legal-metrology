"""
LegalMetro Verify — Pydantic v2 Schemas (request/response models)
"""
from __future__ import annotations
from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, EmailStr
from app.models import UserRole, VerificationStatus


# ── Auth ──────────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    username:  str
    email:     EmailStr
    password:  str
    full_name: Optional[str] = None
    role:      Optional[UserRole] = UserRole.trader


class UserOut(BaseModel):
    id:         str
    username:   str
    email:      str
    full_name:  Optional[str]
    role:       UserRole
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type:   str
    role:         str
    user_id:      str


# ── Instrument ────────────────────────────────────────────────────────────────

class InstrumentCreate(BaseModel):
    owner_name:      str
    shop_name:       str
    instrument_type: str
    capacity:        str
    serial_number:   str
    manufacturer:    str
    location:        str


class InstrumentOut(BaseModel):
    id:              str
    owner_name:      str
    shop_name:       str
    instrument_type: str
    capacity:        str
    serial_number:   str
    manufacturer:    str
    location:        str
    registered_at:   datetime

    model_config = {"from_attributes": True}


# ── Verification Request ──────────────────────────────────────────────────────

class VerificationRequestCreate(BaseModel):
    instrument_id: str
    notes:         Optional[str] = None


class VerificationRequestOut(BaseModel):
    id:               str
    instrument_id:    str
    trader_id:        str
    inspector_id:     Optional[str]
    status:           VerificationStatus
    notes:            Optional[str]
    ocr_weight:       Optional[float]
    ocr_confidence:   Optional[float]
    manual_weight:    Optional[float]
    seal_match_score: Optional[float]
    seal_pass:        Optional[bool]
    created_at:       datetime
    updated_at:       datetime

    model_config = {"from_attributes": True}


class InspectorReview(BaseModel):
    manual_weight: Optional[float] = None  # override when OCR confidence < 0.6
    approve:       bool                    # True = approve, False = reject
    notes:         Optional[str] = None


# ── Certificate ───────────────────────────────────────────────────────────────

class CertificateOut(BaseModel):
    id:            str
    request_id:    str
    instrument_id: str
    inspector_id:  str
    issued_at:     datetime
    expires_at:    datetime
    is_revoked:    bool
    verify_url:    str

    model_config = {"from_attributes": True}


# ── Dashboard ─────────────────────────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_instruments:   int
    total_verified:      int
    expiring_in_30_days: int
    total_rejected:      int
    expiry_alerts:       List[Any]


# ── Upload / OCR result returned to inspector ─────────────────────────────────

class UploadResult(BaseModel):
    ocr_weight:       Optional[float]
    ocr_confidence:   float
    ocr_raw_text:     str
    needs_manual:     bool
    seal_match_score: float
    seal_pass:        bool
    seal_method:      str
