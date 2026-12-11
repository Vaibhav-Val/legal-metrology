"""
LegalMetro Verify — Seal Verification Module
Compares a new seal photo with a reference seal photo.

Methods:
  - ORB feature matching (robust to rotation/scale)
  - SSIM structural similarity (sensitive to pixel-level changes)
  - Combined weighted score: 40% ORB + 60% SSIM

A combined score >= SEAL_PASS_THRESHOLD (0.60) → PASS
"""
from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

# scikit-image SSIM (optional — falls back to ORB-only if not installed)
try:
    from skimage.metrics import structural_similarity as _ssim_fn
    SKIMAGE_AVAILABLE = True
except ImportError:
    SKIMAGE_AVAILABLE = False

SEAL_PASS_THRESHOLD = 0.60   # match score must exceed this to PASS
COMPARE_SIZE = (256, 256)    # normalize both images to this size for fair comparison


@dataclass
class SealResult:
    match_score: float   # 0.0 (no match) → 1.0 (perfect)
    passed:      bool    # True if score >= SEAL_PASS_THRESHOLD
    method:      str     # "ORB+SSIM", "ORB", or "no_reference"


def _load_gray(path: str) -> np.ndarray:
    """Load an image as grayscale and resize to COMPARE_SIZE."""
    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError(f"Cannot load image: {path}")
    return cv2.resize(img, COMPARE_SIZE)


def _orb_score(img1: np.ndarray, img2: np.ndarray) -> float:
    """
    ORB keypoint matching score.
    Returns ratio of 'good' matches to max keypoints [0.0, 1.0].
    Good = Hamming distance < 60.
    """
    orb = cv2.ORB_create(nfeatures=500)
    kp1, des1 = orb.detectAndCompute(img1, None)
    kp2, des2 = orb.detectAndCompute(img2, None)

    if des1 is None or des2 is None or len(kp1) == 0 or len(kp2) == 0:
        return 0.0

    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    matches = bf.match(des1, des2)

    if not matches:
        return 0.0

    good = [m for m in matches if m.distance < 60]
    return min(len(good) / max(len(kp1), len(kp2)), 1.0)


def _ssim_score(img1: np.ndarray, img2: np.ndarray) -> float:
    """SSIM structural similarity score [0.0, 1.0]."""
    if not SKIMAGE_AVAILABLE:
        return 0.0
    score, _ = _ssim_fn(img1, img2, full=True)
    return float(max(score, 0.0))


def check_seal(new_seal_path: str, reference_seal_path: Optional[str] = None) -> SealResult:
    """
    Compare a new seal photo against a reference.

    If no reference is available (first-time registration), auto-pass with score=1.0
    so the inspector can verify the physical seal manually on-site.
    """
    if reference_seal_path is None:
        # No reference → auto-pass; inspector physically verifies
        return SealResult(match_score=1.0, passed=True, method="no_reference")

    try:
        img_new = _load_gray(new_seal_path)
        img_ref = _load_gray(reference_seal_path)
    except FileNotFoundError as e:
        return SealResult(match_score=0.0, passed=False, method=f"error: {e}")

    orb_s  = _orb_score(img_new, img_ref)
    ssim_s = _ssim_score(img_new, img_ref)

    if SKIMAGE_AVAILABLE:
        combined = round(0.4 * orb_s + 0.6 * ssim_s, 4)
        method = "ORB+SSIM"
    else:
        combined = round(orb_s, 4)
        method = "ORB"

    return SealResult(
        match_score=combined,
        passed=combined >= SEAL_PASS_THRESHOLD,
        method=method,
    )
