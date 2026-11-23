"""Klasik yöntemlerin ortak adımı: işlemi yalnızca parlaklık kanalına uygulamak.

    BGR -> (HSV ya da YCrCb) -> parlaklık kanalına f uygula -> BGR

Ton/doygunluk (HSV) ya da renk farkı (YCbCr) kanallarına dokunulmadığı için
renkler korunur; yalnızca parlaklık değişir.
"""
from __future__ import annotations

from typing import Callable

import cv2
import numpy as np

# renk uzayı -> (ileri dönüşüm, geri dönüşüm, parlaklık kanalının indeksi)
_SPACES = {
    "hsv": (cv2.COLOR_BGR2HSV, cv2.COLOR_HSV2BGR, 2),        # V = max(R, G, B)
    "ycbcr": (cv2.COLOR_BGR2YCrCb, cv2.COLOR_YCrCb2BGR, 0),  # Y = 0.299R + 0.587G + 0.114B
}


def _to_uint8(x: np.ndarray) -> np.ndarray:
    """[0, 1] aralığındaki float değerleri en yakın 0-255 tamsayısına çevirir."""
    return np.clip(np.round(x * 255.0), 0, 255).astype(np.uint8)


def _convert(img_bgr: np.ndarray, color_space: str) -> tuple[np.ndarray, np.ndarray]:
    """BGR'yi seçilen renk uzayına float32'de çevirir; (dönüşmüş görüntü, uint8 parlaklık) döndürür.

    Dönüşüm bilerek float32'de yapılır: OpenCV'nin 8 bitlik HSV'si tonu (H) 0-179'a
    sıkıştırdığı için yalnızca gidiş-dönüş bile renkleri birkaç düzey bozar
    (hiçbir şey yapmayan gamma=1'de bile). float32'de tek kayıp en sondaki yuvarlamadır.
    """
    to_space, _, idx = _get_space(color_space)
    converted = cv2.cvtColor(img_bgr.astype(np.float32) / 255.0, to_space)
    # HSV'de V = max(R, G, B) olduğundan V*255 tam olarak orijinal 8 bitlik değerdir.
    return converted, _to_uint8(converted[:, :, idx])


def luminance_channel(img_bgr: np.ndarray, color_space: str) -> np.ndarray:
    """Görüntünün parlaklık kanalını (HSV'de V, YCbCr'de Y) uint8 olarak döndürür."""
    return _convert(img_bgr, color_space)[1]


def apply_to_luminance(img_bgr: np.ndarray, fn: Callable[[np.ndarray], np.ndarray],
                       color_space: str) -> np.ndarray:
    """fn'i yalnızca parlaklık kanalına uygular, diğer kanalları koruyup BGR'ye döner.

    fn: uint8 tek kanal alır, aynı boyutta uint8 tek kanal döndürür.
    """
    _, from_space, idx = _get_space(color_space)
    converted, luma = _convert(img_bgr, color_space)
    converted[:, :, idx] = fn(luma).astype(np.float32) / 255.0  # yalnızca parlaklık değişir
    return _to_uint8(cv2.cvtColor(converted, from_space))


def _get_space(color_space: str) -> tuple[int, int, int]:
    """Renk uzayı adını dönüşüm kodlarına çevirir."""
    try:
        return _SPACES[color_space]
    except KeyError:
        raise ValueError(f"Bilinmeyen renk uzayı '{color_space}'. Seçenekler: {sorted(_SPACES)}") from None
