"""
LegalMetro Verify — OCR Vision Module
Reads the weight value from a photo of a digital scale display.

Pipeline:
  1. Load image with OpenCV
  2. Grayscale → resize to 800px wide → CLAHE → adaptive threshold → denoise
  3. Run EasyOCR on the preprocessed image
  4. Extract weight with a regex: digits + optional decimal + optional unit
  5. Return OCRResult(weight, confidence, raw_text, needs_manual)

If confidence < CONFIDENCE_THRESHOLD (0.6) or no weight found,
needs_manual=True — the inspector must enter or confirm the value manually.
"""
import re
import os
import tempfile
from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

# ── EasyOCR (lazy-loaded to avoid slow startup) ───────────────────────────────
try:
    import easyocr as _easyocr
    _reader_instance = None

    def _get_reader():
        global _reader_instance
        if _reader_instance is None:
            # gpu=False → runs on CPU; set True if CUDA is available
            _reader_instance = _easyocr.Reader(["en"], gpu=False, verbose=False)
        return _reader_instance

    EASYOCR_AVAILABLE = True
except ImportError:
    EASYOCR_AVAILABLE = False

# ── Constants ─────────────────────────────────────────────────────────────────
CONFIDENCE_THRESHOLD = 0.6   # below this → ask inspector to enter manually
TARGET_WIDTH = 800           # resize to this width before OCR

# Regex: matches "50.000 kg", "1250 g", "0.500 KG", "12.5", etc.
WEIGHT_PATTERN = re.compile(
    r"(\d+\.?\d*)\s*(kg|g|lb|KG|G|LB)?",
    re.IGNORECASE,
)


# ── Result dataclass ──────────────────────────────────────────────────────────

@dataclass
class OCRResult:
    weight:       Optional[float]  # Detected weight in kg (None if not found)
    confidence:   float            # Best confidence score [0.0, 1.0]
    raw_text:     str              # Raw OCR text (for display/debugging)
    needs_manual: bool             # True when inspector should confirm/override


# ── Image preprocessing ───────────────────────────────────────────────────────

def preprocess_image(image_path: str) -> np.ndarray:
    """
    Load and preprocess an image for better OCR accuracy on digital scale displays.

    Steps:
      1. Resize to fixed width (keeps aspect ratio, improves OCR consistency)
      2. Convert to grayscale
      3. CLAHE — boosts low-contrast LCD digits
      4. Adaptive threshold — binarize (black digits on white bg)
      5. Denoise — remove sensor noise
    """
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Cannot load image: {image_path}")

    # Step 1: resize
    h, w = img.shape[:2]
    scale = TARGET_WIDTH / w
    img = cv2.resize(img, (TARGET_WIDTH, int(h * scale)), interpolation=cv2.INTER_CUBIC)

    # Step 2: grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Step 3: CLAHE (Contrast Limited Adaptive Histogram Equalization)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    gray = clahe.apply(gray)

    # Step 4: adaptive threshold (handles uneven lighting)
    binary = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=11,
        C=2,
    )

    # Step 5: denoise
    denoised = cv2.fastNlMeansDenoising(binary, h=10)
    return denoised


# ── Weight extraction ─────────────────────────────────────────────────────────

def extract_weight(ocr_results: list) -> tuple:
    """
    Parse EasyOCR results (list of (bbox, text, confidence)) and find the weight.

    Strategy:
      - Run WEIGHT_PATTERN regex on each text token.
      - Among matches, pick the one with the highest confidence.
      - Return (weight_float_or_None, confidence_float).
    """
    best_weight = None
    best_conf = 0.0

    for _bbox, text, conf in ocr_results:
        m = WEIGHT_PATTERN.search(text)
        if m:
            try:
                val = float(m.group(1))
                if conf > best_conf:
                    best_weight = val
                    best_conf = float(conf)
            except ValueError:
                continue

    return best_weight, best_conf


# ── Main entry point ──────────────────────────────────────────────────────────

def read_weight_from_image(image_path: str) -> OCRResult:
    """
    Given a path to a scale display photo, return an OCRResult.

    If EasyOCR is not installed, returns a stub result with needs_manual=True
    so the system degrades gracefully and asks the inspector to type the value.
    """
    if not EASYOCR_AVAILABLE:
        return OCRResult(
            weight=None,
            confidence=0.0,
            raw_text="[EasyOCR not installed — install it with: pip install easyocr]",
            needs_manual=True,
        )

    # Preprocess
    try:
        processed = preprocess_image(image_path)
    except FileNotFoundError as e:
        return OCRResult(weight=None, confidence=0.0, raw_text=str(e), needs_manual=True)

    # Write preprocessed image to a temp file for EasyOCR
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp_path = tmp.name
        cv2.imwrite(tmp_path, processed)

        reader = _get_reader()
        results = reader.readtext(tmp_path)  # list of (bbox, text, confidence)

        raw_text = " ".join(text for _bbox, text, _conf in results)
        weight, confidence = extract_weight(results)

        return OCRResult(
            weight=weight,
            confidence=confidence,
            raw_text=raw_text,
            needs_manual=(confidence < CONFIDENCE_THRESHOLD or weight is None),
        )
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
