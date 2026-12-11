# 🏛️ LegalMetro Verify

**Unified Online Verification and Digital Certification System for Weighing and Measuring Instruments**  
*Legal Metrology, India — Smart India Hackathon 2024*

---

## Overview

LegalMetro Verify digitizes the end-to-end verification workflow mandated by the **Legal Metrology Act, 2009**. Traders register their weighing/measuring instruments, inspectors visit and verify them (uploading photos), an AI vision module reads the weight via OCR and checks the official seal, and the system issues a **tamper-proof, digitally signed certificate** with a QR code that anyone can scan to instantly verify authenticity.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    LegalMetro Verify                    │
├──────────────┬──────────────────┬───────────────────────┤
│   Frontend   │    Backend API   │   Supporting Modules  │
│  React/Vite  │  FastAPI + SQLite│                       │
│  Port 5173   │   Port 8000      │  vision/   - OCR+Seal │
│              │                  │  certs/    - Ed25519  │
│  5 Pages:    │  5 Routers:      │  scripts/  - Seed/Demo│
│  Login       │  /api/auth       │  tests/    - 4 suites │
│  Register    │  /api/instruments│                       │
│  Dashboard   │  /api/verifs     │  SQLite DB:           │
│  Instruments │  /api/certs      │  users, instruments,  │
│  Verifications│  /api/admin     │  verification_requests│
│  InspReview  │  /verify/{id}    │  certificates,        │
│  VerifyPublic│  (public HTML)   │  audit_log            │
└──────────────┴──────────────────┴───────────────────────┘
```

---

## Folder Structure

```
legalmetro-verify/
│
├── backend/                    # Backend (FastAPI + AI Vision + Certs)
│   ├── app/                    # FastAPI Application
│   │   ├── main.py             # App entry point, middleware, router registration
│   │   ├── config.py           # Settings from .env (never hardcode secrets)
│   │   ├── database.py         # SQLAlchemy engine + session
│   │   ├── auth.py             # JWT creation, bcrypt, role dependency
│   │   ├── schemas.py          # Pydantic v2 request/response models
│   │   ├── models/
│   │   │   └── __init__.py     # All SQLAlchemy ORM models
│   │   ├── routers/
│   │   │   ├── auth.py         # POST /api/auth/register, /token
│   │   │   ├── instruments.py  # CRUD for instruments
│   │   │   ├── verifications.py# Verification flow + image upload + OCR
│   │   │   ├── certificates.py # Certificate listing + public verify endpoint
│   │   │   └── admin.py        # Dashboard stats + audit log
│   │   └── static/
│   │       └── portal.html     # Interactive single-page web portal
│   ├── vision/                 # AI Vision Module
│   │   ├── ocr.py              # OpenCV preprocessing + EasyOCR weight reading
│   │   └── seal.py             # ORB + SSIM seal comparison
│   ├── certs/                  # Digital Certificate Module
│   │   ├── keygen.py           # One-time key pair generation
│   │   └── certificate.py      # Sign, verify, QR, PDF export
│   ├── scripts/
│   │   ├── seed.py             # Create demo users + instruments
│   │   └── demo_flow.py        # Full end-to-end API demo script
│   ├── tests/
│   │   ├── test_auth.py        # Password hashing + JWT tests
│   │   ├── test_certificates.py# Ed25519 sign/verify/tamper tests
│   │   ├── test_audit_chain.py # Hash-chain integrity tests
│   │   ├── test_ocr_regex.py   # OCR weight regex tests
│   │   └── sample_images/      # Place test images here
│   ├── uploads/                # Uploaded images, QR codes, and PDFs
│   ├── requirements.txt
│   └── .env.example            # Copy to .env and fill in values
│
├── frontend/                   # Frontend (React + Vite + TypeScript)
│   ├── src/
│   │   ├── App.tsx             # Router + protected routes
│   │   ├── api.ts              # Axios instance with JWT interceptor
│   │   └── pages/
│   │       ├── Login.tsx
│   │       ├── Register.tsx
│   │       ├── Dashboard.tsx   # Admin stats / trader welcome
│   │       ├── Instruments.tsx # Register + list instruments
│   │       ├── Verifications.tsx
│   │       ├── InspectorReview.tsx  # Upload → OCR → approve/reject
│   │       └── VerifyPublic.tsx     # Public certificate scan page
│   └── package.json
│
├── .gitignore
└── README.md
```

---

## Setup & Run

### Prerequisites
- Python 3.11+
- Node.js 18+ and npm (for the React frontend)

### 1. Clone & Create Virtual Environment

```bash
git clone <repo-url>
cd legalmetro-verify
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/Mac
```

### 2. Install Python Dependencies

```bash
pip install -r backend/requirements.txt
```

> **Note:** EasyOCR downloads a ~200 MB model on first use. The system works without it
> (needs_manual=True fallback), but install it for full OCR functionality.

### 3. Configure Environment

```bash
copy backend\.env.example backend\.env         # Windows
# cp backend/.env.example backend/.env         # Linux/Mac
```

Edit `backend/.env` and change `SECRET_KEY` to a random string.

### 4. Generate Ed25519 Key Pair

```bash
python backend/certs/keygen.py
```

This creates `backend/certs/private_key.pem` and `backend/certs/public_key.pem`.  
⚠️ **Never commit `private_key.pem` to git** (it's in `.gitignore`).

### 5. Seed the Database with Demo Data

```bash
python backend/scripts/seed.py
```

### 6. Start the Backend Server

```bash
uvicorn app.main:app --app-dir backend --reload --host 0.0.0.0 --port 8000
```

API docs: http://localhost:8000/api/docs

### 7. Start the Frontend (Optional — for full UI)

```bash
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

> Without the React frontend, all endpoints work directly via the API docs at `/api/docs`.

---

## Demo Credentials

| Role      | Username    | Password     |
|-----------|-------------|--------------|
| Admin     | `admin1`    | `Admin@123`  |
| Inspector | `inspector1` | `Inspect@123` |
| Trader    | `trader1`   | `Trade@123`  |

---

## Full Demo Flow (Presentation)

Run the automated demo script (server must be running):
```bash
python backend/scripts/demo_flow.py
```

**Manual demo steps:**
1. Login as **trader1** → Register an instrument
2. Request verification for it
3. Login as **inspector1** → Go to Verifications
4. Click Review → Upload a scale photo + seal photo
5. OCR extracts weight; if confidence < 60%, enter weight manually
6. Click "Approve & Issue Certificate"
7. System signs certificate with Ed25519, generates QR + PDF
8. Trader can download PDF or scan QR code
9. Scan or visit `/verify/{cert_id}` — anyone sees: **VALID** ✅
10. Admin dashboard shows all stats + audit chain verify

---

## API Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/api/auth/register` | — | Create account |
| POST | `/api/auth/token` | — | Login → JWT |
| POST | `/api/instruments` | Trader | Register instrument |
| GET | `/api/instruments` | Any | List instruments |
| POST | `/api/verifications` | Trader | Request verification |
| GET | `/api/verifications` | Any | List requests |
| POST | `/api/verifications/{id}/upload` | Inspector | Upload photos, run OCR |
| POST | `/api/verifications/{id}/review` | Inspector | Approve/reject |
| GET | `/api/certificates` | Any | List certificates |
| **GET** | **`/api/certificates/verify/{id}`** | **None** | **Public verify** |
| GET | `/api/certificates/{id}/download` | Any | Download PDF |
| GET | `/api/admin/dashboard` | Admin | Stats |
| GET | `/api/admin/audit-log` | Admin | Audit log |
| GET | `/api/admin/audit-log/verify` | Admin | Chain integrity |

---

## How the Digital Signature Works

```
1. Build canonical JSON (sorted keys, no spaces):
   {"cert_id":"...","instrument":{...},"measured_weight_kg":50.0,...}

2. Sign with Ed25519 private key:
   signature = private_key.sign(json_bytes)   → 64 bytes → hex string

3. Store in DB: certificate_data (JSON) + signature (hex)

4. Verify at /verify/{id}:
   public_key.verify(signature_bytes, json_bytes)
   → VALID  (signature matches)
   → TAMPERED (any byte changed)
```

Ed25519 is chosen for:
- Very short signatures (64 bytes vs 256+ for RSA)
- Fast verification (single elliptic-curve operation)
- No padding oracle attacks
- Deterministic (same input always produces same signature)

---

## Audit Log Hash Chain

Each event appended to the audit log includes:
- `prev_hash`: SHA-256 of the previous record
- `record_hash`: SHA-256 of this record's content

This creates a **tamper-evident chain** similar to a blockchain.
Modifying any historical record breaks all subsequent links.

Verify at: `GET /api/admin/audit-log/verify`

---

## Running Tests

```bash
pytest backend/tests/ -v
```

Test suites:
- `test_auth.py` — bcrypt hashing, JWT creation
- `test_certificates.py` — Ed25519 sign/verify/tamper detection
- `test_audit_chain.py` — hash chain integrity
- `test_ocr_regex.py` — weight extraction regex (no hardware needed)

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend API | Python 3.11 + FastAPI + SQLAlchemy |
| Database | SQLite (dev) / PostgreSQL (prod) |
| Auth | JWT (HS256) + bcrypt |
| OCR | OpenCV preprocessing + EasyOCR |
| Seal Check | ORB feature matching + SSIM |
| Digital Signature | Ed25519 (cryptography library) |
| QR Code | qrcode + Pillow |
| PDF | ReportLab |
| Frontend | React 18 + Vite + TypeScript |
| Testing | pytest |

---

## ✅ Implemented vs 🔧 Stub

### ✅ Fully Implemented
- Role-based auth (Trader / Inspector / Admin) with JWT
- Instrument registration (all required fields)
- Verification request workflow (5 statuses)
- Image upload with file storage
- OCR preprocessing pipeline (OpenCV + EasyOCR)
- Weight regex extraction with confidence scoring
- Manual weight fallback when OCR confidence < 60%
- Seal comparison (ORB + SSIM, weighted score)
- Ed25519 digital certificate signing
- Canonical JSON payload (deterministic, tamper-evident)
- Signature verification at public endpoint
- QR code generation (embeds verification URL)
- PDF certificate generation (ReportLab)
- Public verify page (HTML + React, no login)
- Tamper-evident audit log with SHA-256 hash chain
- Chain integrity verification endpoint
- Admin dashboard with expiry alerts
- Seed script with demo users + instruments
- End-to-end demo script (10 steps)
- 20+ unit tests across 4 test suites

### 🔧 Stub / Not Yet Implemented
- **Email notifications** (send OTP or certificate link to trader)
- **Alembic migrations** (using create_all for demo; production needs Alembic)
- **Real seal reference database** (currently uses previous approval's photo as reference)
- **Certificate revocation** (DB field exists; revocation endpoint not wired to UI)
- **GPS location verification** (location is text; could add geofencing)
- **Multi-language support** (Pydantic error messages are English only)
- **Rate limiting** on API endpoints
- **Admin can assign inspector to request** (inspector self-assigns by uploading)
- **Push notifications** for expiry alerts
- **Offline PWA support** for inspectors in low-connectivity areas
