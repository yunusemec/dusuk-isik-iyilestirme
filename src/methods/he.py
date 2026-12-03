"""Histogram eşitleme (HE), yalnızca parlaklık kanalında (K-27).

Ders sunumundaki formülle kendi NumPy gerçekleştirimimiz:
    h(v) = round( (cdf(v) - cdf_min) / (M*N - cdf_min) * (L - 1) )
cdf: birikimli histogram, cdf_min: sıfır olmayan en küçük cdf değeri, M*N: piksel sayısı, L = 256.
"""
import cv2
import numpy as np

from src.methods.luminance import apply_to_luminance

LEVELS = 256  # 8 bitlik kanalın düzey sayısı (L)


def he_lut(channel: np.ndarray) -> np.ndarray:
    """Tek kanallı uint8 görüntü için HE dönüşüm tablosunu (256 eleman) hesaplar."""
    hist = np.bincount(channel.ravel(), minlength=LEVELS)  # her düzeyden kaç piksel var
    cdf = np.cumsum(hist)                                   # birikimli histogram
    cdf_min = cdf[cdf > 0][0]                               # görüntüdeki en koyu düzeyin cdf'i
    total = channel.size                                    # M * N
    if total == cdf_min:
        # Tek renkli görüntü: payda sıfır olur, eşitlenecek bir dağılım yok.
        return np.arange(LEVELS, dtype=np.uint8)
    lut = np.round((cdf - cdf_min) / (total - cdf_min) * (LEVELS - 1))
    return np.clip(lut, 0, LEVELS - 1).astype(np.uint8)


def equalize(channel: np.ndarray) -> np.ndarray:
    """Tek kanala HE uygular (cv2.equalizeHist ile aynı sonucu vermesi beklenir)."""
    return cv2.LUT(channel, he_lut(channel))


def enhance(img_bgr: np.ndarray, *, color_space: str) -> np.ndarray:
    """Parlaklık kanalına histogram eşitleme uygular; parametresizdir (renk uzayı hariç)."""
    return apply_to_luminance(img_bgr, equalize, color_space)
