"""Referanslı ölçütler: PSNR ve SSIM.

Protokol (CLAUDE.md, sabit): ölçütler RGB üzerinde, veri aralığı 0-255 ile hesaplanır;
SSIM her kanalda ayrı hesaplanıp ortalanır. Tüm yöntemler bu tek dosyadaki kodla ölçülür.
"""
from __future__ import annotations

import cv2
import numpy as np
from skimage.metrics import peak_signal_noise_ratio, structural_similarity

DATA_RANGE = 255  # uint8 görüntülerin değer aralığı

# SSIM ayarları (Wang vd. 2004'teki özgün tanım):
#   - Gauss ağırlıklı pencere, sigma = 1.5 (scikit-image bunu 11x11 pencereyle uygular)
#   - popülasyon kovaryansı (N'ye bölünür, örneklemdeki gibi N-1'e değil)
#   - küçültme yok: MATLAB/Wang kodundaki otomatik alt örnekleme yapılmaz, tam çözünürlükte ölçülür
# Ayarlar burada açıkça yazılı ki her yöntem birebir aynı SSIM ile ölçülsün.
SSIM_WINDOW = dict(gaussian_weights=True, sigma=1.5, use_sample_covariance=False)

# Her sonuçla birlikte summary.json'a yazılır: hangi ölçüt ayarıyla hesaplandığı kayıtlı kalsın.
PROTOCOL = {
    "color_space": "RGB",
    "data_range": DATA_RANGE,
    "psnr": "MSE tüm kanallar ve pikseller üzerinden",
    "ssim": {**SSIM_WINDOW, "channels": "R, G, B ayrı hesaplanıp ortalanır", "downsample": False},
}


def _to_rgb(img_bgr: np.ndarray) -> np.ndarray:
    """OpenCV'nin BGR düzenini protokoldeki RGB düzenine çevirir."""
    return cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)


def _check(pred: np.ndarray, ref: np.ndarray) -> None:
    """İki görüntünün aynı boyutta ve uint8 olduğunu doğrular."""
    if pred.shape != ref.shape or pred.dtype != np.uint8 or ref.dtype != np.uint8:
        raise ValueError(f"Uyumsuz görüntüler: {pred.shape}/{pred.dtype} vs {ref.shape}/{ref.dtype}")


def psnr(pred_bgr: np.ndarray, ref_bgr: np.ndarray) -> float:
    """PSNR (dB) = 10 * log10(255^2 / MSE).

    MSE, R, G, B kanallarının tüm pikselleri üzerinden tek bir ortalama olarak alınır.
    """
    _check(pred_bgr, ref_bgr)
    return float(peak_signal_noise_ratio(_to_rgb(ref_bgr), _to_rgb(pred_bgr), data_range=DATA_RANGE))


def ssim(pred_bgr: np.ndarray, ref_bgr: np.ndarray) -> float:
    """SSIM: R, G, B kanallarında ayrı ayrı hesaplanır, üç değerin ortalaması döner.

    SSIM her pencerede parlaklık (ortalama), kontrast (std) ve yapı (korelasyon)
    benzerliğini çarpar; sonuç tüm pencerelerin ortalamasıdır (1 = birebir aynı).
    """
    _check(pred_bgr, ref_bgr)
    # channel_axis=2: scikit-image her kanalı ayrı hesaplayıp ortalamasını alır.
    return float(structural_similarity(_to_rgb(ref_bgr), _to_rgb(pred_bgr), data_range=DATA_RANGE,
                                       channel_axis=2, **SSIM_WINDOW))
