"""
LegalMetro Verify — Tests for OCR weight extraction regex.
No camera, GPU, or EasyOCR installation needed.
Tests the pure regex parsing logic from vision/ocr.py.
"""
import sys
import os
import re

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest

# Import the same regex and extractor used in the real OCR module
from vision.ocr import WEIGHT_PATTERN, CONFIDENCE_THRESHOLD


def extract(text: str):
    """Convenience wrapper: extract weight float from a text string."""
    m = WEIGHT_PATTERN.search(text)
    return float(m.group(1)) if m else None


# ── Basic extraction ──────────────────────────────────────────────────────────

def test_integer_kg():
    assert extract("12 kg") == 12.0

def test_decimal_kg():
    assert extract("12.500 KG") == 12.5

def test_decimal_lowercase_kg():
    assert extract("0.250 kg") == 0.25

def test_grams():
    assert extract("1250 g") == 1250.0

def test_uppercase_G():
    assert extract("500 G") == 500.0

def test_pounds():
    assert extract("5.5 lb") == 5.5

def test_no_unit():
    assert extract("0.500") == 0.5

def test_no_unit_integer():
    assert extract("100") == 100.0

def test_padded_whitespace():
    assert extract("  08.750 kg  ") == 8.75

def test_leading_zero():
    assert extract("0.001 kg") == 0.001


# ── Embedded text (typical OCR output) ───────────────────────────────────────

def test_embedded_before_colon():
    assert extract("WEIGHT: 50.000 kg") == 50.0

def test_embedded_with_tare():
    # Should pick the FIRST number found
    assert extract("GROSS: 55.000 kg TARE: 2.000 kg") == 55.0

def test_display_style():
    assert extract("NET  12.345 KG") == 12.345

def test_manufacturer_noise():
    assert extract("ESSAE 50.000 kg ABC123") == 50.0


# ── No-match cases ────────────────────────────────────────────────────────────

def test_pure_text_no_weight():
    assert extract("HELLO WORLD abc") is None

def test_empty_string():
    assert extract("") is None

def test_letters_only():
    assert extract("KG LB G") is None


# ── Confidence threshold ──────────────────────────────────────────────────────

def test_confidence_threshold_value():
    """The threshold should be 0.6 as spec'd."""
    assert CONFIDENCE_THRESHOLD == 0.6


# ── extract_weight function ───────────────────────────────────────────────────

def test_extract_weight_picks_highest_confidence():
    """extract_weight should return the token with the highest confidence."""
    from vision.ocr import extract_weight
    # Simulate EasyOCR output: list of (bbox, text, confidence)
    results = [
        (None, "12.0 kg", 0.4),
        (None, "50.5 KG", 0.9),   # highest confidence
        (None, "30.0 g", 0.7),
    ]
    weight, conf = extract_weight(results)
    assert weight == 50.5
    assert conf == pytest.approx(0.9)


def test_extract_weight_no_numbers():
    from vision.ocr import extract_weight
    results = [(None, "TARE", 0.95), (None, "NET", 0.9)]
    weight, conf = extract_weight(results)
    assert weight is None
    assert conf == 0.0
