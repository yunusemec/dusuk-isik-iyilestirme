"""Referanssız ölçüt NIQE (Mittal, Soundararajan, Bovik 2013), K-21 ve K-45.

NIQE, doğal görüntülerin yerel istatistiklerinden (MSCN katsayıları) öğrenilmiş çok
değişkenli bir Gauss modeline uzaklıktır; düşük değer daha doğal görüntü demektir.
Referans görüntü gerektirmez.

Gerçekleştirim: pyiqa'nın 'niqe_matlab' varyantı. MATLAB'ın niqe() fonksiyonunu (ve
literatürdeki çoğu tabloyu) birebir taklit eder: görüntü MATLAB'daki gibi Y kanalına
çevrilir, model parametreleri MATLAB'ınkilerdir. Hesap CPU'da yapılır (cihazdan bağımsız sonuç).
"""
from __future__ import annotations

import cv2
import numpy as np

VARIANT = "niqe_matlab"
DEVICE = "cpu"
_metric = None


def _get_metric():
    """pyiqa ölçütünü ilk çağrıda kurar (torch ve pyiqa yalnızca gerektiğinde yüklenir)."""
    global _metric
    if _metric is None:
        import pyiqa
        _metric = pyiqa.create_metric(VARIANT, device=DEVICE)
    return _metric


def niqe(img_bgr: np.ndarray) -> float:
    """uint8 BGR görüntünün NIQE skoru (düşük = daha iyi)."""
    import torch
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    x = torch.from_numpy(rgb).permute(2, 0, 1)[None].float().div(255.0)
    with torch.no_grad():
        return float(_get_metric()(x))


def protocol() -> dict:
    """summary.json'a yazılacak NIQE ayarları."""
    import pyiqa
    return {"library": "pyiqa", "version": pyiqa.__version__, "variant": VARIANT,
            "device": DEVICE, "input": "RGB [0,1]; pyiqa içinde MATLAB uyumlu Y kanalı"}
