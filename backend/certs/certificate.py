"""
LegalMetro Verify — Digital Certificate Module

Responsibilities:
  1. Build a canonical (sorted-key) JSON payload from instrument + verification data
  2. Sign it with the Ed25519 private key → hex-encoded signature
  3. Verify the signature using the public key (for the /verify endpoint)
  4. Generate a QR code PNG embedding the public verification URL
  5. Export the certificate as a styled PDF with the QR code

The canonical JSON is what gets signed — any change, however small,
will produce a different hash and invalidate the Ed25519 signature.
"""
import json
import os
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import qrcode
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from app.config import settings, to_storage_relative_path, resolve_storage_path

# ── Output directories (created on import) ────────────────────────────────────
CERT_DIR = Path(settings.BASE_DIR) / "uploads" / "certificates"
QR_DIR   = Path(settings.BASE_DIR) / "uploads" / "qrcodes"
PDF_DIR  = Path(settings.BASE_DIR) / "uploads" / "pdfs"

for _d in (CERT_DIR, QR_DIR, PDF_DIR):
    _d.mkdir(parents=True, exist_ok=True)


# ── Key loading ───────────────────────────────────────────────────────────────

def _load_private_key() -> Ed25519PrivateKey:
    """Load Ed25519 private key from path in settings."""
    pem = Path(settings.PRIVATE_KEY_PATH).read_bytes()
    return serialization.load_pem_private_key(pem, password=None)


def _load_public_key() -> Ed25519PublicKey:
    """Load Ed25519 public key from path in settings."""
    pem = Path(settings.PUBLIC_KEY_PATH).read_bytes()
    return serialization.load_pem_public_key(pem)


# ── Canonical JSON ────────────────────────────────────────────────────────────

def build_cert_payload(
    cert_id: str,
    instrument: dict,
    measured_weight: float,
    seal_result: dict,
    inspector_id: str,
    issue_date: str,
    expiry_date: str,
) -> str:
    """
    Build a deterministic JSON string with sorted keys and no extra whitespace.
    This is the EXACT string that gets signed — any modification breaks the signature.
    """
    payload = {
        "cert_id":            cert_id,
        "instrument":         instrument,
        "measured_weight_kg": measured_weight,
        "seal":               seal_result,
        "inspector_id":       inspector_id,
        "issue_date":         issue_date,
        "expiry_date":        expiry_date,
        "issuer":             "LegalMetro Verify — Government of India",
    }
    # sort_keys=True + no spaces → canonical, reproducible JSON
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


# ── Sign / Verify ─────────────────────────────────────────────────────────────

def sign_certificate(payload_json: str) -> str:
    """
    Sign the canonical JSON with the Ed25519 private key.
    Returns a hex-encoded signature string (stored in DB).
    """
    private_key = _load_private_key()
    sig_bytes = private_key.sign(payload_json.encode("utf-8"))
    return sig_bytes.hex()


def verify_certificate(payload_json: str, signature_hex: str) -> bool:
    """
    Re-verify the signature using the public key.
    Returns True if the JSON has not been tampered with, False otherwise.
    """
    try:
        public_key = _load_public_key()
        sig_bytes = bytes.fromhex(signature_hex)
        public_key.verify(sig_bytes, payload_json.encode("utf-8"))
        return True
    except (InvalidSignature, Exception):
        return False


# ── QR Code ───────────────────────────────────────────────────────────────────

def generate_qr_code(cert_id: str) -> str:
    """
    Generate a QR code PNG containing the public verification URL.
    Returns the path relative to BASE_DIR.

    Scan URL: {BASE_URL}/verify/{cert_id}
    """
    verify_url = f"{settings.BASE_URL}/verify/{cert_id}"

    qr = qrcode.QRCode(
        version=1,
        box_size=10,
        border=4,
        error_correction=qrcode.constants.ERROR_CORRECT_H,  # 30% error correction
    )
    qr.add_data(verify_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    file_path = QR_DIR / f"{cert_id}.png"
    img.save(str(file_path))
    return to_storage_relative_path(file_path)


# ── PDF Export ────────────────────────────────────────────────────────────────

def generate_pdf(cert_id: str, payload: dict, qr_path: str) -> str:
    """
    Export the certificate as a styled PDF.
    Uses ReportLab if installed; falls back to a plain-text file otherwise.
    Returns the file path.
    """
    pdf_path = str(PDF_DIR / f"{cert_id}.pdf")

    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            HRFlowable, Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
        )

        doc = SimpleDocTemplate(
            pdf_path, pagesize=A4,
            leftMargin=2 * cm, rightMargin=2 * cm,
            topMargin=2 * cm,  bottomMargin=2 * cm,
        )
        styles = getSampleStyleSheet()
        story  = []

        # Styles
        title_st = ParagraphStyle("title", parent=styles["Title"], fontSize=18,
                                  textColor=colors.HexColor("#1a237e"), spaceAfter=4, alignment=TA_CENTER)
        sub_st   = ParagraphStyle("sub",   parent=styles["Normal"], fontSize=10,
                                  textColor=colors.grey, spaceAfter=4, alignment=TA_CENTER)
        foot_st  = ParagraphStyle("foot",  parent=styles["Normal"], fontSize=8, textColor=colors.grey)

        # Header
        story.append(Paragraph("🏛️  LegalMetro Verify", title_st))
        story.append(Paragraph("Official Digital Certificate of Verification", sub_st))
        story.append(Paragraph("Department of Legal Metrology, Government of India", sub_st))
        story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1a237e")))
        story.append(Spacer(1, 0.4 * cm))

        # Certificate meta
        story.append(Paragraph(f"<b>Certificate No:</b> {cert_id}", styles["Normal"]))
        story.append(Paragraph(
            f"<b>Issued:</b> {payload.get('issue_date','')[:10]}  "
            f"&nbsp;&nbsp; <b>Expires:</b> {payload.get('expiry_date','')[:10]}",
            styles["Normal"],
        ))
        story.append(Spacer(1, 0.4 * cm))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
        story.append(Spacer(1, 0.3 * cm))

        # Instrument details table
        inst = payload.get("instrument", {})
        seal = payload.get("seal", {})
        rows = [
            ["Field", "Details"],
            ["Owner / Trader",  inst.get("owner_name", "")],
            ["Shop / Firm",     inst.get("shop_name", "")],
            ["Instrument Type", inst.get("instrument_type", "")],
            ["Capacity",        inst.get("capacity", "")],
            ["Serial Number",   inst.get("serial_number", "")],
            ["Manufacturer",    inst.get("manufacturer", "")],
            ["Location",        inst.get("location", "")],
            ["Measured Weight", f"{payload.get('measured_weight_kg', '')} kg"],
            ["Seal Check",      "✅ PASSED" if seal.get("passed") else "❌ FAILED"],
            ["Inspector ID",    payload.get("inspector_id", "")],
        ]
        t = Table(rows, colWidths=[5 * cm, 12 * cm])
        t.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0), colors.HexColor("#1a237e")),
            ("TEXTCOLOR",     (0, 0), (-1, 0), colors.white),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, 0), 11),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#e8eaf6")]),
            ("FONTSIZE",      (0, 1), (-1, -1), 10),
            ("GRID",          (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING",   (0, 0), (-1, -1), 8),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
            ("TOPPADDING",    (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(t)
        story.append(Spacer(1, 0.6 * cm))

        # QR code
        qr_abs = str(resolve_storage_path(qr_path))
        story.append(Paragraph("<b>Scan to verify this certificate online:</b>", styles["Normal"]))
        story.append(Spacer(1, 0.2 * cm))
        if os.path.exists(qr_abs):
            story.append(Image(qr_abs, width=4 * cm, height=4 * cm))
        story.append(Spacer(1, 0.2 * cm))
        story.append(Paragraph(f"{settings.BASE_URL}/verify/{cert_id}", styles["Normal"]))
        story.append(Spacer(1, 0.6 * cm))

        # Footer
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
        story.append(Spacer(1, 0.2 * cm))
        story.append(Paragraph(
            "This certificate is digitally signed with Ed25519 (RFC 8032). "
            "Any modification to the certificate data will render the signature invalid. "
            "Verify authenticity at the URL above or by scanning the QR code.",
            foot_st,
        ))

        doc.build(story)

    except ImportError:
        # Graceful fallback: plain text
        txt_path = pdf_path.replace(".pdf", ".txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("LEGALMETRO VERIFY — CERTIFICATE\n")
            f.write("=" * 60 + "\n")
            f.write(f"Certificate ID: {cert_id}\n\n")
            f.write(json.dumps(payload, indent=2))
        return to_storage_relative_path(txt_path)

    return to_storage_relative_path(pdf_path)


# ── Orchestrator ──────────────────────────────────────────────────────────────

def issue_certificate(
    instrument_dict: dict,
    measured_weight: float,
    seal_result_dict: dict,
    inspector_id: str,
) -> dict:
    """
    Full certificate issuance pipeline:
      1. Generate cert ID (UUID4)
      2. Build canonical JSON payload
      3. Sign with Ed25519
      4. Generate QR code
      5. Generate PDF

    Returns a dict with all data needed to store in the Certificate DB row.
    """
    cert_id     = str(uuid.uuid4())
    issue_date  = datetime.utcnow()
    expiry_date = issue_date + timedelta(days=settings.CERT_VALIDITY_DAYS)

    # Build the canonical payload (the thing we sign)
    payload_json = build_cert_payload(
        cert_id=cert_id,
        instrument=instrument_dict,
        measured_weight=measured_weight,
        seal_result=seal_result_dict,
        inspector_id=inspector_id,
        issue_date=issue_date.isoformat(),
        expiry_date=expiry_date.isoformat(),
    )

    signature = sign_certificate(payload_json)
    qr_path   = generate_qr_code(cert_id)
    payload   = json.loads(payload_json)
    pdf_path  = generate_pdf(cert_id, payload, qr_path)

    return {
        "cert_id":          cert_id,
        "certificate_data": payload_json,
        "signature":        signature,
        "qr_code_path":     qr_path,
        "pdf_path":         pdf_path,
        "issued_at":        issue_date,
        "expires_at":       expiry_date,
    }
