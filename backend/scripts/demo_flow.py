"""
LegalMetro Verify — End-to-End Demo Script

Runs the complete verification workflow via the REST API:
  1.  Trader logs in
  2.  Trader registers an instrument
  3.  Trader requests verification
  4.  Inspector logs in
  5.  Inspector uploads scale display + seal photos (placeholder images)
  6.  OCR results shown
  7.  Inspector approves → certificate issued
  8.  Trader views certificate
  9.  Public verification (no auth) → VALID

Pre-requisites:
  - Server must be running: cd backend && uvicorn app.main:app --reload
  - Keys must be generated:  python backend/certs/keygen.py
  - DB seeded:               python backend/scripts/seed.py

Run:
  python backend/scripts/demo_flow.py
"""
import sys
import os
import time
from pathlib import Path

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

BASE = "http://localhost:8000/api"


def step(title: str):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")


def login(username: str, password: str) -> dict:
    r = requests.post(f"{BASE}/auth/token",
                      data={"username": username, "password": password},
                      headers={"Content-Type": "application/x-www-form-urlencoded"})
    r.raise_for_status()
    return r.json()


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def create_placeholder_images() -> tuple:
    """
    Create simple placeholder images for the demo.
    Uses OpenCV if available, otherwise writes minimal PNGs.
    """
    img_dir = Path(__file__).resolve().parent.parent / "tests" / "sample_images"
    img_dir.mkdir(parents=True, exist_ok=True)

    display_path = img_dir / "demo_display.jpg"
    seal_path    = img_dir / "demo_seal.jpg"

    try:
        import cv2
        import numpy as np

        # Scale display: black background, green digits
        display = np.zeros((300, 500, 3), dtype=np.uint8)
        cv2.rectangle(display, (0, 0), (500, 300), (20, 20, 20), -1)
        cv2.putText(display, "50.000 kg", (60, 180),
                    cv2.FONT_HERSHEY_SIMPLEX, 3, (0, 255, 80), 4)
        cv2.putText(display, "NET WEIGHT", (140, 240),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (100, 100, 100), 2)
        cv2.imwrite(str(display_path), display)

        # Seal: circular embossed look
        seal = np.ones((300, 300, 3), dtype=np.uint8) * 220
        cv2.circle(seal, (150, 150), 130, (0, 0, 180), 5)
        cv2.circle(seal, (150, 150), 110, (0, 0, 180), 2)
        cv2.putText(seal, "LEGAL", (90, 135),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 180), 3)
        cv2.putText(seal, "METROLOGY", (45, 175),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 180), 2)
        cv2.imwrite(str(seal_path), seal)

        print(f"  Created OpenCV placeholder images in {img_dir}/")

    except ImportError:
        # Fallback: minimal valid JPEG bytes (1×1 white pixel)
        # This won't produce good OCR results but lets the API flow work
        jpeg_1x1 = bytes([
            0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x4A, 0x46, 0x49, 0x46, 0x00, 0x01,
            0x01, 0x00, 0x00, 0x01, 0x00, 0x01, 0x00, 0x00, 0xFF, 0xDB, 0x00, 0x43,
            0x00, 0x08, 0x06, 0x06, 0x07, 0x06, 0x05, 0x08, 0x07, 0x07, 0x07, 0x09,
            0x09, 0x08, 0x0A, 0x0C, 0x14, 0x0D, 0x0C, 0x0B, 0x0B, 0x0C, 0x19, 0x12,
            0x13, 0x0F, 0x14, 0x1D, 0x1A, 0x1F, 0x1E, 0x1D, 0x1A, 0x1C, 0x1C, 0x20,
            0x24, 0x2E, 0x27, 0x20, 0x22, 0x2C, 0x23, 0x1C, 0x1C, 0x28, 0x37, 0x29,
            0x2C, 0x30, 0x31, 0x34, 0x34, 0x34, 0x1F, 0x27, 0x39, 0x3D, 0x38, 0x32,
            0x3C, 0x2E, 0x33, 0x34, 0x32, 0xFF, 0xC0, 0x00, 0x0B, 0x08, 0x00, 0x01,
            0x00, 0x01, 0x01, 0x01, 0x11, 0x00, 0xFF, 0xC4, 0x00, 0x1F, 0x00, 0x00,
            0x01, 0x05, 0x01, 0x01, 0x01, 0x01, 0x01, 0x01, 0x00, 0x00, 0x00, 0x00,
            0x00, 0x00, 0x00, 0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08,
            0x09, 0x0A, 0x0B, 0xFF, 0xC4, 0x00, 0xB5, 0x10, 0x00, 0x02, 0x01, 0x03,
            0x03, 0x02, 0x04, 0x03, 0x05, 0x05, 0x04, 0x04, 0x00, 0x00, 0x01, 0x7D,
            0x01, 0x02, 0x03, 0x00, 0x04, 0x11, 0x05, 0x12, 0x21, 0x31, 0x41, 0x06,
            0x13, 0x51, 0x61, 0x07, 0x22, 0x71, 0x14, 0x32, 0x81, 0x91, 0xA1, 0x08,
            0x23, 0x42, 0xB1, 0xC1, 0x15, 0x52, 0xD1, 0xF0, 0x24, 0x33, 0x62, 0x72,
            0x82, 0x09, 0x0A, 0x16, 0x17, 0x18, 0x19, 0x1A, 0x25, 0x26, 0x27, 0x28,
            0x29, 0x2A, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x43, 0x44, 0x45,
            0x46, 0x47, 0x48, 0x49, 0x4A, 0x53, 0x54, 0x55, 0x56, 0x57, 0x58, 0x59,
            0x5A, 0x63, 0x64, 0x65, 0x66, 0x67, 0x68, 0x69, 0x6A, 0x73, 0x74, 0x75,
            0x76, 0x77, 0x78, 0x79, 0x7A, 0x83, 0x84, 0x85, 0x86, 0x87, 0x88, 0x89,
            0x8A, 0x92, 0x93, 0x94, 0x95, 0x96, 0x97, 0x98, 0x99, 0x9A, 0xA2, 0xA3,
            0xA4, 0xA5, 0xA6, 0xA7, 0xA8, 0xA9, 0xAA, 0xB2, 0xB3, 0xB4, 0xB5, 0xB6,
            0xB7, 0xB8, 0xB9, 0xBA, 0xC2, 0xC3, 0xC4, 0xC5, 0xC6, 0xC7, 0xC8, 0xC9,
            0xCA, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7, 0xD8, 0xD9, 0xDA, 0xE1, 0xE2,
            0xE3, 0xE4, 0xE5, 0xE6, 0xE7, 0xE8, 0xE9, 0xEA, 0xF1, 0xF2, 0xF3, 0xF4,
            0xF5, 0xF6, 0xF7, 0xF8, 0xF9, 0xFA, 0xFF, 0xDA, 0x00, 0x08, 0x01, 0x01,
            0x00, 0x00, 0x3F, 0x00, 0xFB, 0xD2, 0x8A, 0x28, 0x03, 0xFF, 0xD9,
        ])
        display_path.write_bytes(jpeg_1x1)
        seal_path.write_bytes(jpeg_1x1)
        print(f"  Created minimal placeholder images (OpenCV not installed)")

    return str(display_path), str(seal_path)


def run_demo():
    print("\n🏛️  LegalMetro Verify — End-to-End Demo")
    print("Connecting to", BASE)

    # ── Step 1: Trader login ──────────────────────────────────────────────────
    step("Step 1: Trader Login")
    trader = login("trader1", "Trade@123")
    print(f"  ✅ Logged in as trader1 (role: {trader['role']})")

    # ── Step 2: Register instrument ───────────────────────────────────────────
    step("Step 2: Register Instrument")
    r = requests.post(f"{BASE}/instruments", json={
        "owner_name":      "Demo Trader",
        "shop_name":       "Demo Shop",
        "instrument_type": "Platform Scale",
        "capacity":        "50 kg",
        "serial_number":   f"DEMO-{int(time.time())}",
        "manufacturer":    "Essae Teraoka",
        "location":        "Bengaluru, Karnataka",
    }, headers=auth(trader["access_token"]))
    r.raise_for_status()
    inst = r.json()
    print(f"  ✅ Instrument registered: {inst['id'][:8]}...")
    print(f"     Type: {inst['instrument_type']} | Serial: {inst['serial_number']}")

    # ── Step 3: Request verification ──────────────────────────────────────────
    step("Step 3: Request Verification")
    r = requests.post(f"{BASE}/verifications", json={
        "instrument_id": inst["id"],
        "notes":         "Annual verification per Legal Metrology Act",
    }, headers=auth(trader["access_token"]))
    r.raise_for_status()
    vreq = r.json()
    print(f"  ✅ Verification requested: {vreq['id'][:8]}...")
    print(f"     Status: {vreq['status']}")

    # ── Step 4: Inspector login ───────────────────────────────────────────────
    step("Step 4: Inspector Login")
    insp = login("inspector1", "Inspect@123")
    print(f"  ✅ Logged in as inspector1 (role: {insp['role']})")

    # ── Step 5: Upload images ─────────────────────────────────────────────────
    step("Step 5: Upload Scale Display & Seal Photos")
    display_img, seal_img = create_placeholder_images()

    with open(display_img, "rb") as d, open(seal_img, "rb") as s:
        r = requests.post(
            f"{BASE}/verifications/{vreq['id']}/upload",
            files={
                "display_image": ("display.jpg", d, "image/jpeg"),
                "seal_image":    ("seal.jpg",    s, "image/jpeg"),
            },
            headers=auth(insp["access_token"]),
        )
    r.raise_for_status()
    ocr = r.json()

    print(f"  ✅ Images uploaded and analyzed:")
    print(f"     OCR weight:    {ocr.get('ocr_weight')} kg")
    print(f"     OCR confidence: {ocr.get('ocr_confidence', 0):.2%}")
    print(f"     Needs manual:  {ocr.get('needs_manual')}")
    print(f"     Seal score:    {ocr.get('seal_match_score', 0):.2%}")
    print(f"     Seal pass:     {ocr.get('seal_pass')}")

    # ── Step 6: Approve ───────────────────────────────────────────────────────
    step("Step 6: Inspector Approves (with manual weight for demo)")
    r = requests.post(f"{BASE}/verifications/{vreq['id']}/review", json={
        "approve":       True,
        "manual_weight": 50.0,   # always provide for demo
        "notes":         "Instrument verified and sealed. Weights correct.",
    }, headers=auth(insp["access_token"]))
    r.raise_for_status()
    reviewed = r.json()
    print(f"  ✅ Reviewed. Status: {reviewed['status']}")

    # ── Step 7: View certificate ──────────────────────────────────────────────
    step("Step 7: Trader Views Certificate")
    r = requests.get(f"{BASE}/certificates", headers=auth(trader["access_token"]))
    r.raise_for_status()
    certs = r.json()

    if not certs:
        print("  ⚠️  No certificate found (check server logs)")
        return

    cert = certs[0]
    print(f"  ✅ Certificate issued!")
    print(f"     ID:         {cert['id'][:8]}...")
    print(f"     Issued:     {str(cert['issued_at'])[:10]}")
    print(f"     Expires:    {str(cert['expires_at'])[:10]}")
    print(f"     Verify URL: {cert['verify_url']}")

    # ── Step 8: Public verification ───────────────────────────────────────────
    step("Step 8: Public Verification (no auth required)")
    r = requests.get(f"{BASE}/certificates/verify/{cert['id']}")
    r.raise_for_status()
    verify = r.json()
    print(f"  ✅ Verification result: {verify.get('status')}")
    if verify.get("status") == "VALID":
        print(f"     Instrument: {verify.get('instrument', {}).get('instrument_type')}")
        print(f"     Owner:      {verify.get('instrument', {}).get('owner_name')}")

    # ── Step 9: Admin dashboard ───────────────────────────────────────────────
    step("Step 9: Admin Dashboard")
    admin = login("admin1", "Admin@123")
    r = requests.get(f"{BASE}/admin/dashboard", headers=auth(admin["access_token"]))
    r.raise_for_status()
    stats = r.json()
    print(f"  ✅ Dashboard stats:")
    print(f"     Total instruments:   {stats['total_instruments']}")
    print(f"     Total verified:      {stats['total_verified']}")
    print(f"     Expiring in 30 days: {stats['expiring_in_30_days']}")
    print(f"     Total rejected:      {stats['total_rejected']}")

    # ── Step 10: Audit chain verification ─────────────────────────────────────
    step("Step 10: Audit Chain Integrity Check")
    r = requests.get(f"{BASE}/admin/audit-log/verify", headers=auth(admin["access_token"]))
    r.raise_for_status()
    chain = r.json()
    print(f"  ✅ Audit chain intact: {chain.get('intact')}")
    print(f"     Total records: {chain.get('total_records')}")

    print(f"\n{'=' * 60}")
    print("🎉  Demo complete! All 10 steps passed.")
    print(f"{'=' * 60}")
    print(f"\nOpen the public certificate page:")
    print(f"  {cert['verify_url']}")
    print(f"\nOr view the API docs:")
    print(f"  http://localhost:8000/api/docs")


if __name__ == "__main__":
    try:
        run_demo()
    except requests.exceptions.ConnectionError:
        print("\n❌ Could not connect to the server.")
        print("   Make sure the server is running:")
        print("   uvicorn app.main:app --reload")
    except requests.exceptions.HTTPError as e:
        print(f"\n❌ HTTP error: {e}")
        print(f"   Response: {e.response.text if e.response else 'no response'}")
