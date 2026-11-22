"""
LegalMetro Verify — FastAPI Application Entry Point

Startup:
  1. Creates all DB tables (use Alembic for production migrations)
  2. Mounts static file directories
  3. Registers all API routers
"""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pathlib import Path

from app.database import engine, Base
from app.config import settings

# Import all models so SQLAlchemy discovers them before create_all
import app.models  # noqa: F401

# Import routers
from app.routers import auth, instruments, verifications, certificates, admin

# ── Create DB tables ──────────────────────────────────────────────────────────
Base.metadata.create_all(bind=engine)

# ── App instance ──────────────────────────────────────────────────────────────
app = FastAPI(
    title="LegalMetro Verify",
    description=(
        "Unified Online Verification and Digital Certification System "
        "for Weighing and Measuring Instruments — Legal Metrology, India"
    ),
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Static files ──────────────────────────────────────────────────────────────
uploads_dir = Path(settings.BASE_DIR) / "uploads"
uploads_dir.mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

# Mount built React frontend (created by: cd frontend && npm run build)
frontend_dist = Path(settings.BASE_DIR) / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/app", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")

# ── API Routers ───────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(instruments.router)
app.include_router(verifications.router)
app.include_router(certificates.router)
app.include_router(admin.router)


# ── Utility endpoints ─────────────────────────────────────────────────────────

portal_html_path = Path(settings.BASE_DIR) / "app" / "static" / "portal.html"

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
@app.get("/portal", response_class=HTMLResponse, include_in_schema=False)
def serve_portal():
    """Interactive single-page web portal for LegalMetro Verify."""
    if portal_html_path.exists():
        return FileResponse(portal_html_path)
    return "<h1>LegalMetro Verify</h1><p>API is running. Visit <a href='/api/docs'>/api/docs</a></p>"


@app.get("/api/health", tags=["health"])
def health():
    """Health check — returns app name and status."""
    return {"status": "ok", "app": settings.APP_NAME, "version": "1.0.0"}


@app.get("/verify/{cert_id}", response_class=HTMLResponse, include_in_schema=False)
def public_verify_page(cert_id: str):
    """
    Public certificate verification page — works without the React SPA.
    Fetches /api/certificates/verify/{cert_id} and renders the result as HTML.
    Anyone can scan the QR code and land here.
    """
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>LegalMetro Verify — Certificate {cert_id[:8]}...</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #f0f2f5; min-height: 100vh; display: flex; align-items: center; justify-content: center; }}
    .card {{ background: white; border-radius: 16px; padding: 40px; max-width: 540px; width: 100%; box-shadow: 0 4px 24px rgba(0,0,0,0.1); }}
    h1 {{ color: #1a237e; font-size: 22px; margin-bottom: 8px; }}
    .subtitle {{ color: #666; font-size: 13px; margin-bottom: 24px; }}
    .status {{ padding: 20px; border-radius: 10px; margin-bottom: 20px; }}
    .valid   {{ background: #e8f5e9; border: 2px solid #4caf50; }}
    .expired {{ background: #fff3e0; border: 2px solid #ff9800; }}
    .tampered{{ background: #ffebee; border: 2px solid #f44336; }}
    .status h2 {{ font-size: 20px; margin-bottom: 12px; }}
    .row {{ display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #eee; font-size: 14px; }}
    .label {{ color: #666; }}
    .loading {{ color: #999; text-align: center; padding: 24px; }}
  </style>
</head>
<body>
  <div class="card">
    <h1>🏛️ LegalMetro Verify</h1>
    <p class="subtitle">Department of Legal Metrology, Government of India</p>
    <div id="content"><p class="loading">⏳ Verifying certificate...</p></div>
  </div>
  <script>
  fetch('/api/certificates/verify/{cert_id}')
    .then(r => r.json())
    .then(d => {{
      const el = document.getElementById('content');
      if (d.status === 'VALID') {{
        const inst = d.instrument || {{}};
        el.innerHTML = `
          <div class="status valid">
            <h2>✅ VALID CERTIFICATE</h2>
            <div class="row"><span class="label">Certificate ID</span><span>{cert_id}</span></div>
            <div class="row"><span class="label">Instrument</span><span>${{inst.instrument_type || '—'}}</span></div>
            <div class="row"><span class="label">Owner</span><span>${{inst.owner_name || '—'}}</span></div>
            <div class="row"><span class="label">Shop</span><span>${{inst.shop_name || '—'}}</span></div>
            <div class="row"><span class="label">Serial No.</span><span>${{inst.serial_number || '—'}}</span></div>
            <div class="row"><span class="label">Measured Weight</span><span>${{d.measured_weight_kg}} kg</span></div>
            <div class="row"><span class="label">Issued</span><span>${{d.issued_at?.split('T')[0]}}</span></div>
            <div class="row"><span class="label">Expires</span><span>${{d.expires_at?.split('T')[0]}}</span></div>
          </div>`;
      }} else if (d.status === 'EXPIRED') {{
        el.innerHTML = `<div class="status expired"><h2>⏰ EXPIRED</h2><p>${{d.detail}}</p></div>`;
      }} else if (d.status === 'TAMPERED') {{
        el.innerHTML = `<div class="status tampered"><h2>⚠️ TAMPERED</h2><p>${{d.detail}}</p></div>`;
      }} else {{
        el.innerHTML = `<div class="status tampered"><h2>❌ ${{d.status}}</h2><p>${{d.detail || 'Unknown error'}}</p></div>`;
      }}
    }})
    .catch(() => {{
      document.getElementById('content').innerHTML =
        '<div class="status tampered"><h2>❌ NOT FOUND</h2><p>Certificate not found or server error.</p></div>';
    }});
  </script>
</body>
</html>"""
