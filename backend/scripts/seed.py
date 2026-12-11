"""
LegalMetro Verify — Database Seed Script

Creates demo users and sample instruments for the presentation.

Usage:
  python scripts/seed.py

Demo credentials:
  Admin:     admin1    / Admin@123
  Inspector: inspector1 / Inspect@123
  Trader:    trader1   / Trade@123
"""
import sys
import os
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.database import SessionLocal, engine
from app.models import Base, User, Instrument, UserRole
from app.auth import hash_password

# Create tables if they don't exist yet
Base.metadata.create_all(bind=engine)

# ── Demo users ────────────────────────────────────────────────────────────────
DEMO_USERS = [
    {
        "username": "admin1",
        "email":    "admin@legalmetro.in",
        "password": "Admin@123",
        "full_name": "Admin User",
        "role":     UserRole.admin,
    },
    {
        "username": "inspector1",
        "email":    "inspector@legalmetro.in",
        "password": "Inspect@123",
        "full_name": "Ravi Kumar (Inspector)",
        "role":     UserRole.inspector,
    },
    {
        "username": "trader1",
        "email":    "trader@legalmetro.in",
        "password": "Trade@123",
        "full_name": "Priya Sharma (Trader)",
        "role":     UserRole.trader,
    },
]

# ── Demo instruments (all owned by trader1) ───────────────────────────────────
DEMO_INSTRUMENTS = [
    {
        "owner_name":      "Priya Sharma",
        "shop_name":       "Sharma General Store",
        "instrument_type": "Platform Scale",
        "capacity":        "100 kg",
        "serial_number":   "PLS-2024-001",
        "manufacturer":    "Essae Teraoka Ltd.",
        "location":        "Shop No. 12, Dharavi Market, Mumbai, Maharashtra",
    },
    {
        "owner_name":      "Priya Sharma",
        "shop_name":       "Sharma General Store",
        "instrument_type": "Counter Scale",
        "capacity":        "30 kg",
        "serial_number":   "CTS-2024-002",
        "manufacturer":    "Phoenix Weighing Instruments Pvt. Ltd.",
        "location":        "Shop No. 12, Dharavi Market, Mumbai, Maharashtra",
    },
    {
        "owner_name":      "Priya Sharma",
        "shop_name":       "Sharma Jewellers",
        "instrument_type": "Jewellery Scale",
        "capacity":        "500 g",
        "serial_number":   "JWL-2024-003",
        "manufacturer":    "Brecknell India",
        "location":        "1st Floor, Diamond Bazaar, Mumbai, Maharashtra",
    },
]


def seed():
    db = SessionLocal()
    trader_id = None

    try:
        print("🌱 Seeding database...\n")

        # Create users
        for u in DEMO_USERS:
            existing = db.query(User).filter(User.username == u["username"]).first()
            if existing:
                print(f"  ⏭️  User '{u['username']}' already exists, skipping.")
                if u["role"] == UserRole.trader:
                    trader_id = existing.id
                continue

            user = User(
                id=str(uuid.uuid4()),
                username=u["username"],
                email=u["email"],
                hashed_password=hash_password(u["password"]),
                full_name=u["full_name"],
                role=u["role"],
            )
            db.add(user)
            db.flush()  # get the ID without committing yet

            if u["role"] == UserRole.trader:
                trader_id = user.id

            print(f"  ✅ Created user: {u['username']} ({u['role'].value})")

        db.commit()

        # Find trader if not set above
        if not trader_id:
            trader = db.query(User).filter(User.role == UserRole.trader).first()
            if trader:
                trader_id = trader.id

        if not trader_id:
            print("  ⚠️  No trader found — skipping instruments.")
            return

        # Create instruments
        for inst_data in DEMO_INSTRUMENTS:
            existing = db.query(Instrument).filter(
                Instrument.serial_number == inst_data["serial_number"]
            ).first()
            if existing:
                print(f"  ⏭️  Instrument '{inst_data['serial_number']}' already exists, skipping.")
                continue

            instrument = Instrument(
                id=str(uuid.uuid4()),
                owner_id=trader_id,
                **inst_data,
            )
            db.add(instrument)
            print(f"  ✅ Registered: {inst_data['instrument_type']} ({inst_data['serial_number']})")

        db.commit()

        print("\n✅ Seed complete!")
        print("\n" + "=" * 50)
        print("Demo credentials:")
        print("  Admin:     admin1    / Admin@123")
        print("  Inspector: inspector1 / Inspect@123")
        print("  Trader:    trader1   / Trade@123")
        print("=" * 50)

    except Exception as e:
        db.rollback()
        print(f"\n❌ Seed failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
