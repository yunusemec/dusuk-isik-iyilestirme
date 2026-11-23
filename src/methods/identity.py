"""Taban çizgisi: iyileştirmesiz yöntem (çıkış = giriş)."""
import numpy as np


def enhance(img_bgr: np.ndarray, **params) -> np.ndarray:
    """Görüntüyü değiştirmeden (kopyasını) döndürür. Parametre almaz."""
    if params:
        raise TypeError(f"identity parametre almaz, verilen: {sorted(params)}")
    return img_bgr.copy()
