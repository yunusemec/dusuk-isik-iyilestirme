"""Gürültü süzgeci (son işlem, K-32): yöntem çıktısının parlaklık kanalına uygulanır.

İyileştirme karanlık bölgelerdeki gürültüyü de büyütür. Ortanca süzgeç tuz-biber tipi
aykırı pikselleri, Gauss süzgeç ise ince taneli gürültüyü yumuşatır (Ders 4-5).
Zero-DCE dahil her yöntemin çıktısına aynı biçimde uygulanır.
"""
from __future__ import annotations

import cv2
import numpy as np

from src.methods.luminance import apply_to_luminance


def _filter_fn(kind: str, ksize: int, sigma: float | None):
    """Süzgeç adını tek kanallı uint8 alan bir fonksiyona çevirir."""
    if kind == "median":
        return lambda ch: cv2.medianBlur(ch, int(ksize))
    if kind == "gaussian":
        return lambda ch: cv2.GaussianBlur(ch, (int(ksize), int(ksize)), float(sigma),
                                           borderType=cv2.BORDER_REFLECT)
    raise ValueError(f"Bilinmeyen süzgeç '{kind}' (median ya da gaussian)")


def apply_postfilter(img_bgr: np.ndarray, spec: dict | None, color_space: str = "hsv") -> np.ndarray:
    """spec None ya da {type: none} ise görüntüyü değiştirmez; yoksa parlaklık kanalını süzer.

    spec örnekleri: {type: median, ksize: 3}, {type: gaussian, ksize: 5, sigma: 1.0}
    """
    if not spec or spec.get("type", "none") == "none":
        return img_bgr
    fn = _filter_fn(spec["type"], spec["ksize"], spec.get("sigma"))
    return apply_to_luminance(img_bgr, fn, color_space)


def describe(spec: dict | None) -> str:
    """Tablolar için kısa süzgeç adı, ör. 'ortanca 3x3'."""
    if not spec or spec.get("type", "none") == "none":
        return "yok"
    name = {"median": "ortanca", "gaussian": "Gauss"}[spec["type"]]
    extra = f" (σ={spec['sigma']})" if spec["type"] == "gaussian" else ""
    return f"{name} {spec['ksize']}x{spec['ksize']}{extra}"
