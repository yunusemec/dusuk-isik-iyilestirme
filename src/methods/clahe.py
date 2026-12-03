"""CLAHE (Zuiderveld 1994), yalnızca parlaklık kanalında (K-28).

Görüntü tile_grid x tile_grid karoya bölünür; her karoda histogram, clip_limit'i aşan
kısmı kırpılıp bütün düzeylere eşit dağıtılarak eşitlenir. Karo sınırlarında dikiş
görünmesin diye her piksel en yakın dört karonun dönüşümlerinden çift doğrusal
aradeğerlemeyle hesaplanır. Kırpma, HE'nin düz bölgelerdeki gürültüyü aşırı
büyütmesini sınırlar.
"""
import cv2
import numpy as np

from src.methods.luminance import apply_to_luminance


def enhance(img_bgr: np.ndarray, *, clip_limit: float, tile_grid: int, color_space: str) -> np.ndarray:
    """Parlaklık kanalına CLAHE uygular. tile_grid: karo sayısı (ör. 8 -> 8x8 karo)."""
    clahe = cv2.createCLAHE(clipLimit=float(clip_limit), tileGridSize=(int(tile_grid), int(tile_grid)))
    return apply_to_luminance(img_bgr, clahe.apply, color_space)
