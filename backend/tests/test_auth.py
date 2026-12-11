"""
LegalMetro Verify — Tests for password hashing and JWT token creation.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
from app.auth import hash_password, verify_password, create_access_token


def test_password_hash_and_verify():
    """bcrypt hash should verify against the original password, not others."""
    hashed = hash_password("MySecretPass123")
    assert verify_password("MySecretPass123", hashed), "Correct password should verify"
    assert not verify_password("WrongPassword", hashed), "Wrong password should not verify"


def test_different_passwords_different_hashes():
    """bcrypt uses a random salt — same password, different hash each time."""
    h1 = hash_password("same")
    h2 = hash_password("same")
    assert h1 != h2, "Hashes should differ due to random salt"


def test_jwt_creation_returns_string():
    token = create_access_token({"sub": "testuser", "role": "trader"})
    assert isinstance(token, str)
    assert len(token) > 20
    # JWT has 3 dot-separated segments
    assert token.count(".") == 2


def test_jwt_with_custom_expiry():
    from datetime import timedelta
    token = create_access_token({"sub": "admin1"}, expires_delta=timedelta(hours=2))
    assert isinstance(token, str)
