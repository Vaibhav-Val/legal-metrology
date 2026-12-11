"""
LegalMetro Verify — Tests for Ed25519 signing and certificate verification.
No network or hardware required.
"""
import sys
import os
import json
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization


# ── Fixtures ──────────────────────────────────────────────────────────────────

def setup_test_keys():
    """Generate a fresh Ed25519 key pair in a temp directory for testing."""
    tmpdir = tempfile.mkdtemp()
    private_key = Ed25519PrivateKey.generate()

    priv_pem = private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    pub_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    priv_path = os.path.join(tmpdir, "private.pem")
    pub_path  = os.path.join(tmpdir, "public.pem")
    Path(priv_path).write_bytes(priv_pem)
    Path(pub_path).write_bytes(pub_pem)

    return priv_path, pub_path


def patch_key_paths(priv: str, pub: str):
    """Monkey-patch settings to use test keys."""
    import app.config as cfg
    cfg.settings.PRIVATE_KEY_PATH = priv
    cfg.settings.PUBLIC_KEY_PATH  = pub


# ── Tests ─────────────────────────────────────────────────────────────────────

def test_sign_and_verify():
    """A freshly signed certificate should verify successfully."""
    priv, pub = setup_test_keys()
    patch_key_paths(priv, pub)

    from certs.certificate import build_cert_payload, sign_certificate, verify_certificate

    payload = build_cert_payload(
        cert_id="test-cert-001",
        instrument={"serial_number": "SN001", "instrument_type": "Platform Scale"},
        measured_weight=50.0,
        seal_result={"score": 0.85, "passed": True},
        inspector_id="inspector-uuid",
        issue_date="2024-01-01T00:00:00",
        expiry_date="2025-01-01T00:00:00",
    )
    signature = sign_certificate(payload)

    assert isinstance(signature, str)
    assert len(signature) == 128  # Ed25519 sig = 64 bytes = 128 hex chars
    assert verify_certificate(payload, signature), "Fresh certificate should verify"


def test_tampered_cert_fails_verification():
    """Changing any byte in the payload must invalidate the signature."""
    priv, pub = setup_test_keys()
    patch_key_paths(priv, pub)

    from certs.certificate import build_cert_payload, sign_certificate, verify_certificate

    payload = build_cert_payload(
        cert_id="test-cert-002",
        instrument={"serial_number": "SN002", "instrument_type": "Counter Scale"},
        measured_weight=75.0,
        seal_result={"score": 0.90, "passed": True},
        inspector_id="inspector-uuid",
        issue_date="2024-01-01T00:00:00",
        expiry_date="2025-01-01T00:00:00",
    )
    signature = sign_certificate(payload)

    # Tamper: change the weight
    tampered = payload.replace('"measured_weight_kg":75.0', '"measured_weight_kg":100.0')
    assert not verify_certificate(tampered, signature), "Tampered cert must fail"


def test_wrong_key_fails_verification():
    """A certificate signed with key A should fail verification with key B."""
    priv_a, pub_a = setup_test_keys()
    priv_b, pub_b = setup_test_keys()

    # Sign with key A
    patch_key_paths(priv_a, pub_a)
    from certs.certificate import build_cert_payload, sign_certificate
    payload = build_cert_payload(
        cert_id="test-cert-003",
        instrument={"serial_number": "SN003", "instrument_type": "Scale"},
        measured_weight=10.0,
        seal_result={"score": 0.7, "passed": True},
        inspector_id="insp",
        issue_date="2024-01-01T00:00:00",
        expiry_date="2025-01-01T00:00:00",
    )
    signature = sign_certificate(payload)

    # Verify with key B → should fail
    patch_key_paths(priv_b, pub_b)
    from certs.certificate import verify_certificate
    # Need to reload module to pick up new key paths
    import importlib, certs.certificate
    importlib.reload(certs.certificate)
    from certs.certificate import verify_certificate as verify2
    assert not verify2(payload, signature), "Different key should fail verification"


def test_canonical_json_deterministic():
    """The same inputs should always produce the same canonical JSON."""
    from certs.certificate import build_cert_payload
    args = dict(
        cert_id="abc",
        instrument={"b": 2, "a": 1},
        measured_weight=5.0,
        seal_result={"passed": True},
        inspector_id="x",
        issue_date="2024-01-01",
        expiry_date="2025-01-01",
    )
    p1 = build_cert_payload(**args)
    p2 = build_cert_payload(**args)
    assert p1 == p2, "Canonical JSON must be deterministic"
    # Keys should be sorted
    parsed = json.loads(p1)
    keys = list(parsed.keys())
    assert keys == sorted(keys), "Payload keys should be sorted"


def test_certificate_paths_are_relative_and_resolvable(tmp_path, monkeypatch):
    """Issued QR and PDF paths should be stored relative to BASE_DIR and resolve cleanly."""
    priv, pub = setup_test_keys()
    patch_key_paths(priv, pub)

    import certs.certificate as cert_mod
    from app.config import settings, resolve_storage_path

    qr_dir = Path(settings.BASE_DIR) / "uploads" / "qrcodes"
    pdf_dir = Path(settings.BASE_DIR) / "uploads" / "pdfs"
    monkeypatch.setattr(cert_mod, "QR_DIR", qr_dir)
    monkeypatch.setattr(cert_mod, "PDF_DIR", pdf_dir)

    result = cert_mod.issue_certificate(
        instrument_dict={"serial_number": "SN-REL-1", "instrument_type": "Platform Scale"},
        measured_weight=25.0,
        seal_result_dict={"score": 0.9, "passed": True},
        inspector_id="insp-rel",
    )

    try:
        assert not Path(result["qr_code_path"]).is_absolute()
        assert not Path(result["pdf_path"]).is_absolute()
        assert result["qr_code_path"].startswith("uploads/qrcodes/")
        assert result["pdf_path"].startswith("uploads/pdfs/")
        assert resolve_storage_path(result["qr_code_path"]).exists()
        assert resolve_storage_path(result["pdf_path"]).exists()
    finally:
        resolve_storage_path(result["qr_code_path"]).unlink(missing_ok=True)
        resolve_storage_path(result["pdf_path"]).unlink(missing_ok=True)
