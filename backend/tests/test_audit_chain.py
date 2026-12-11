"""
LegalMetro Verify — Tests for the tamper-evident audit log hash chain.
No DB or server required — pure Python logic tests.
"""
import sys
import os
import hashlib
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest


# ── Helper: same logic as app/routers/verifications.py:add_audit_log ─────────

def compute_record_hash(record: dict) -> str:
    """Re-compute the SHA-256 hash for an audit record."""
    content = json.dumps({
        "event_type":  record["event_type"],
        "actor_id":    record["actor_id"],
        "target_id":   record["target_id"],
        "description": record["description"],
        "prev_hash":   record["prev_hash"],
    }, sort_keys=True)
    return hashlib.sha256(content.encode()).hexdigest()


def build_chain(n: int) -> list:
    """Build a valid chain of n audit records."""
    records = []
    prev_hash = "0" * 64  # genesis
    for i in range(n):
        rec = {
            "id":          i,
            "event_type":  "TEST_EVENT",
            "actor_id":    f"user-{i}",
            "target_id":   f"target-{i}",
            "description": f"Record {i}",
            "prev_hash":   prev_hash,
            "created_at":  f"2024-01-{i+1:02d}T00:00:00",
        }
        rec["record_hash"] = compute_record_hash(rec)
        records.append(rec)
        prev_hash = rec["record_hash"]
    return records


def verify_chain(records: list) -> tuple:
    """
    Verify a chain of records.
    Returns (intact: bool, first_broken_id or None).
    """
    genesis_prev = "0" * 64
    expected_prev = genesis_prev

    for rec in records:
        if rec["prev_hash"] != expected_prev:
            return False, rec["id"]
        expected_hash = compute_record_hash(rec)
        if rec["record_hash"] != expected_hash:
            return False, rec["id"]
        expected_prev = rec["record_hash"]

    return True, None


# ── Tests ─────────────────────────────────────────────────────────────────────

def test_valid_chain_passes():
    """A correctly built chain should verify as intact."""
    chain = build_chain(10)
    intact, broken = verify_chain(chain)
    assert intact, f"Valid chain should pass; broken at {broken}"


def test_genesis_has_zero_prev_hash():
    """First record's prev_hash must be the 64-zero genesis hash."""
    chain = build_chain(5)
    assert chain[0]["prev_hash"] == "0" * 64


def test_each_record_links_to_previous():
    """Each record's prev_hash must equal the previous record's record_hash."""
    chain = build_chain(8)
    for i in range(1, len(chain)):
        assert chain[i]["prev_hash"] == chain[i - 1]["record_hash"], \
            f"Chain broken at index {i}"


def test_tampered_record_detected():
    """Modifying one record's description should break the chain."""
    chain = build_chain(5)
    # Tamper record 2: change description without updating hashes
    chain[2]["description"] = "TAMPERED RECORD"
    intact, broken = verify_chain(chain)
    assert not intact, "Tampered chain should fail"
    assert broken == 2, f"Break should be at record 2, got {broken}"


def test_tampered_prev_hash_detected():
    """Directly modifying prev_hash should break the chain."""
    chain = build_chain(5)
    chain[3]["prev_hash"] = "a" * 64  # fake prev_hash
    intact, broken = verify_chain(chain)
    assert not intact
    assert broken == 3


def test_empty_chain_is_intact():
    """An empty chain is trivially intact."""
    intact, broken = verify_chain([])
    assert intact
    assert broken is None


def test_single_record_chain():
    """A chain with one record should verify."""
    chain = build_chain(1)
    intact, _ = verify_chain(chain)
    assert intact
