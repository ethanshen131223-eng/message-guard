from __future__ import annotations

from io import BytesIO
from typing import Any

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None
    np = None

try:
    from PIL import Image
except ImportError:
    Image = None

try:
    import zxingcpp
except ImportError:
    zxingcpp = None


def extract_qr_text(image_bytes: bytes) -> str:
    """Return decoded payloads from QR codes found in an uploaded image."""
    if cv2 is None or np is None:
        raise RuntimeError("QR dependencies are missing. Run pip install -r backend/requirements.txt.")

    if not image_bytes:
        return ""

    pil_image = _decode_pil_image(image_bytes)
    zxing_text = _detect_with_zxing(pil_image)
    if zxing_text:
        return zxing_text

    image = _decode_image(image_bytes, pil_image)
    if image is None:
        return ""

    detector = cv2.QRCodeDetector()
    for candidate in _image_candidates(image):
        decoded_text = _detect_single_qr_code(detector, candidate)
        if decoded_text:
            return decoded_text

        multi_text = _detect_multiple_qr_codes(detector, candidate)
        if multi_text:
            return multi_text

    return ""


def _decode_pil_image(image_bytes: bytes) -> Any:
    if Image is None:
        return None

    try:
        return Image.open(BytesIO(image_bytes)).convert("RGB")
    except Exception:
        return None


def _decode_image(image_bytes: bytes, pil_image: Any = None) -> Any:
    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
    if image is not None:
        return image

    if pil_image is None:
        return None

    rgb_array = np.array(pil_image)
    return cv2.cvtColor(rgb_array, cv2.COLOR_RGB2BGR)


def _detect_with_zxing(pil_image: Any) -> str:
    if zxingcpp is None or pil_image is None:
        return ""

    try:
        results = zxingcpp.read_barcodes(pil_image)
    except Exception:
        return ""

    decoded_values = [result.text.strip() for result in results if result.text and result.text.strip()]
    return "\n".join(decoded_values).strip()


def _image_candidates(image: Any) -> list[Any]:
    candidates = [image]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    candidates.append(gray)

    for scale in (1.5, 2.0, 3.0):
        resized = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        candidates.append(resized)

    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    _, otsu = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    candidates.append(otsu)
    candidates.append(cv2.bitwise_not(otsu))

    adaptive = cv2.adaptiveThreshold(
        gray,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        2,
    )
    candidates.append(adaptive)
    candidates.append(cv2.bitwise_not(adaptive))

    return candidates


def _detect_single_qr_code(detector: Any, image: Any) -> str:
    try:
        decoded_text, _, _ = detector.detectAndDecode(image)
    except cv2.error:
        return ""

    return decoded_text.strip() if decoded_text else ""


def _detect_multiple_qr_codes(detector: Any, image: Any) -> str:
    try:
        success, decoded_info, _, _ = detector.detectAndDecodeMulti(image)
    except cv2.error:
        return ""

    if not success:
        return ""

    decoded_values = [value.strip() for value in decoded_info if value and value.strip()]
    return "\n".join(decoded_values).strip()
