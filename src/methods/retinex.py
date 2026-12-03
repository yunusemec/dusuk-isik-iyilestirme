"""Retinex: tek ölçekli (SSR, K-29) ve çok ölçekli (MSR, K-30), yalnızca parlaklık kanalında.

Sezgi: görüntü = aydınlanma x yansıtırlık. Aydınlanma yavaş değişir, yani büyük bir
Gauss bulanıklığı aydınlanmanın kaba bir tahminidir. Logaritmada çarpım farka döner:
    R = log(V + 1) - log(G_sigma * V + 1)
R, aydınlanmadan arındırılmış yansıtırlıktır. Son adımda R, görüntü başına %1 ve %99
yüzdeliklerinden kırpılıp 0-255'e doğrusal gerilir.

Jobson vd. çevre işlevini exp(-r^2 / c^2) biçiminde yazar; buradaki Gauss
exp(-r^2 / (2 sigma^2)) olduğundan c = sigma * sqrt(2).
"""
from __future__ import annotations

from typing import Sequence

import cv2
import numpy as np

from src.methods.luminance import apply_to_luminance


def surround(v: np.ndarray, sigma: float) -> np.ndarray:
    """G_sigma * V: toplamı 1 olan Gauss çevre işleviyle evrişim, kenarda yansıtmalı doldurma.

    ksize=(0, 0) verildiğinde OpenCV çekirdek boyutunu sigma'dan seçer (yaklaşık 8*sigma + 1).
    sigma = 250'de çekirdek görüntüden büyük olur; BORDER_REFLECT bunu yine doğru işler
    (scipy.ndimage.gaussian_filter mode='reflect' ile 1e-5 içinde aynı sonucu verir).
    """
    return cv2.GaussianBlur(v, (0, 0), sigmaX=float(sigma), sigmaY=float(sigma),
                            borderType=cv2.BORDER_REFLECT)


def ssr_response(v: np.ndarray, sigma: float) -> np.ndarray:
    """Tek ölçekli Retinex yanıtı R (gerilmemiş, float32). v: 0-255 ölçekli float32."""
    return np.log(v + 1.0) - np.log(surround(v, sigma) + 1.0)


def stretch(r: np.ndarray, low_pct: float, high_pct: float) -> np.ndarray:
    """R'yi [p_low, p_high] yüzdeliklerinden kırpıp 0-255'e doğrusal gerer, uint8 döndürür."""
    lo, hi = np.percentile(r, [low_pct, high_pct])
    if hi <= lo:  # düz görüntü: gerilecek aralık yok
        return np.zeros(r.shape, dtype=np.uint8)
    out = (np.clip(r, lo, hi) - lo) / (hi - lo) * 255.0
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def _msr_channel(ch: np.ndarray, sigmas: Sequence[float], low_pct: float, high_pct: float) -> np.ndarray:
    """Bir uint8 kanala MSR uygular: ölçeklerin R değerlerinin eşit ağırlıklı ortalaması, sonra germe."""
    v = ch.astype(np.float32)
    r = np.mean([ssr_response(v, s) for s in sigmas], axis=0)
    return stretch(r, low_pct, high_pct)


def enhance_ssr(img_bgr: np.ndarray, *, sigma: float, low_pct: float, high_pct: float,
                color_space: str) -> np.ndarray:
    """Tek ölçekli Retinex (SSR); tek ölçekli MSR ile aynıdır."""
    return apply_to_luminance(img_bgr, lambda ch: _msr_channel(ch, [sigma], low_pct, high_pct), color_space)


def enhance_msr(img_bgr: np.ndarray, *, sigmas: Sequence[float], low_pct: float, high_pct: float,
                color_space: str) -> np.ndarray:
    """Çok ölçekli Retinex (MSR): ölçekler config'ten gelir (15, 80, 250), ayarlanmaz."""
    return apply_to_luminance(img_bgr, lambda ch: _msr_channel(ch, sigmas, low_pct, high_pct), color_space)
