"""
LegalMetro Verify — Key Generation Utility

Run ONCE before starting the server to create an Ed25519 key pair.
  python certs/keygen.py

Keys are saved to paths from .env (PRIVATE_KEY_PATH / PUBLIC_KEY_PATH).
NEVER commit private_key.pem to version control — it's in .gitignore.
"""
import sys
import os
from pathlib import Path

# Allow running from any directory
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization


def generate_keys(private_path: str, public_path: str) -> None:
    """Generate an Ed25519 key pair and write to PEM files."""
    # Generate private key
    private_key = Ed25519PrivateKey.generate()

    # Serialize private key — no password for demo (use encryption in production)
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )

    # Serialize public key
    pub_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    # Write to disk
    Path(private_path).parent.mkdir(parents=True, exist_ok=True)
    Path(private_path).write_bytes(priv_pem)
    Path(public_path).write_bytes(pub_pem)

    print(f"✅ Ed25519 key pair generated:")
    print(f"   Private key: {private_path}")
    print(f"   Public key:  {public_path}")
    print(f"\n⚠️  NEVER commit {private_path} to git!")


if __name__ == "__main__":
    from app.config import settings
    generate_keys(settings.PRIVATE_KEY_PATH, settings.PUBLIC_KEY_PATH)
