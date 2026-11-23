"""Gama düzeltme: çıkış = 255 * (giriş / 255) ^ gamma, yalnızca parlaklık kanalında."""
import cv2
import numpy as np

from src.methods.luminance import apply_to_luminance


def gamma_lut(gamma: float) -> np.ndarray:
    """0..255 her giriş değeri için gama formülünün sonucunu tutan 256 elemanlı tablo."""
    if gamma <= 0:
        raise ValueError(f"gamma pozitif olmalı, verilen: {gamma}")
    # Formül önce [0, 1] aralığında uygulanır, sonra 0-255'e ölçeklenip en yakın tamsayıya
    # yuvarlanır. gamma < 1 karanlık tonları açar (gamma=0.5'te 64 -> 128),
    # gamma > 1 koyulaştırır; 0 ve 255 her zaman yerinde kalır.
    levels = np.arange(256) / 255.0
    return np.clip(np.round(255.0 * levels ** gamma), 0, 255).astype(np.uint8)


def enhance(img_bgr: np.ndarray, *, gamma: float, color_space: str) -> np.ndarray:
    """Parlaklık kanalına gama düzeltmesi uygular; giriş/çıkış uint8 BGR.

    8 bitlik bir kanalın yalnızca 256 olası değeri olduğundan formül her piksel için
    yeniden hesaplanmaz: tablo (LUT) bir kez kurulur, cv2.LUT her pikseli tablodan okur.
    """
    lut = gamma_lut(gamma)
    return apply_to_luminance(img_bgr, lambda ch: cv2.LUT(ch, lut), color_space)
