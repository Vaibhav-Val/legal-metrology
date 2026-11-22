"""
LegalMetro Verify — Instruments Router

Endpoints:
  POST /api/instruments       — trader registers a new instrument
  GET  /api/instruments       — list (trader: own; admin: all)
  GET  /api/instruments/{id}  — single instrument detail
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_role
from app.database import get_db
from app.models import Instrument, User, UserRole
import app.schemas as schemas

router = APIRouter(prefix="/api/instruments", tags=["instruments"])


@router.post("", response_model=schemas.InstrumentOut)
def register_instrument(
    payload: schemas.InstrumentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.trader, UserRole.admin)),
):
    """Trader registers a new weighing/measuring instrument."""
    # Check serial number is unique
    if db.query(Instrument).filter(Instrument.serial_number == payload.serial_number).first():
        raise HTTPException(400, f"Instrument with serial '{payload.serial_number}' already registered")

    instrument = Instrument(
        owner_id=current_user.id,
        **payload.model_dump(),
    )
    db.add(instrument)
    db.commit()
    db.refresh(instrument)
    return instrument


@router.get("", response_model=list[schemas.InstrumentOut])
def list_instruments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Trader: sees only their own instruments.
    Admin/Inspector: sees all.
    """
    if current_user.role == UserRole.trader:
        return db.query(Instrument).filter(Instrument.owner_id == current_user.id).all()
    return db.query(Instrument).all()


@router.get("/{instrument_id}", response_model=schemas.InstrumentOut)
def get_instrument(
    instrument_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inst = db.query(Instrument).filter(Instrument.id == instrument_id).first()
    if not inst:
        raise HTTPException(404, "Instrument not found")
    # Traders can only view their own
    if current_user.role == UserRole.trader and inst.owner_id != current_user.id:
        raise HTTPException(403, "Access denied")
    return inst
