"""Zero-DCE yöntem arayüzü (K-16, K-18, K-22, K-31).

Giriş uint8 BGR görüntüyü renk uzayı dönüşümü yapmadan (K-18) doğrudan RGB float32 [0, 1]
tensörüne çevirir, önbelleğe alınmış enhance_net_nopool ağından geçirir ve çıktıyı
kırpıp yuvarlayarak uint8 BGR olarak döndürür.

Model ilk çağrıda ağırlık dosyasından yüklenip önbelleğe alınır; böylece değerlendirme
protokolündeki (K-22) ısınma çalıştırması model yükleme maliyetini karşılar ve ağırlık
yükleme süresi çıkarım süresine girmez.
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import torch

from src.methods.zero_dce.model import enhance_net_nopool
from src.utils import resolve

VALID_DEVICES = ("auto", "cpu", "cuda")

# (mutlak ağırlık yolu, çözümlenmiş cihaz) -> eval modundaki model
_MODEL_CACHE: dict[tuple[Path, str], enhance_net_nopool] = {}


def resolve_device(device: str) -> str:
    """Cihaz seçicisini ('auto', 'cpu', 'cuda') PyTorch cihaz adına çevirir."""
    if device not in VALID_DEVICES:
        raise ValueError(f"Geçersiz cihaz '{device}'. Seçenekler: {list(VALID_DEVICES)}")
    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("device='cuda' istendi ancak bu ortamda CUDA kullanılamıyor.")
    return device


def _get_model(weights: str | Path, device: str) -> enhance_net_nopool:
    """Ağırlıkları ilk çağrıda yükleyip önbelleğe alır; sonraki çağrılarda önbellekten verir."""
    weights_path = resolve(weights)
    key = (weights_path, device)
    model = _MODEL_CACHE.get(key)
    if model is not None:
        return model

    if not weights_path.is_file():
        raise FileNotFoundError(
            f"Zero-DCE ağırlık dosyası bulunamadı: {weights_path}. "
            "Önce `python scripts/zero_dce_download.py` komutunu çalıştırın."
        )

    # Alt-normal (denormal) kayan noktalı sayılar CPU'da çok yavaş işlenir. Hazır ağırlıklarla
    # ara aktivasyonlarda bunlar oluşuyor ve çıkarımı ~29 kat yavaşlatıyordu (8,7 s -> 0,30 s);
    # sıfıra yuvarlamak çıktıyı değiştirmiyor (eval15'te piksel farkı 0). Bkz. K-50.
    torch.set_flush_denormal(True)
    model = enhance_net_nopool().to(device)
    state_dict = torch.load(weights_path, map_location=device, weights_only=True)
    model.load_state_dict(state_dict)
    model.eval()
    _MODEL_CACHE[key] = model
    return model


def clear_cache() -> None:
    """Önbellekteki yüklü Zero-DCE modellerini temizler."""
    _MODEL_CACHE.clear()


def enhance(img_bgr: np.ndarray, *, weights: str | Path, device: str = "cpu") -> np.ndarray:
    """Zero-DCE ile düşük ışıklı görüntüyü RGB üzerinde iyileştirir (K-16, K-18).

    Parametreler:
        img_bgr: (H, W, 3) biçiminde uint8 BGR giriş görüntüsü (değiştirilmez).
        weights: Epoch99.pth ağırlık dosyasının depo köküne göreli veya mutlak yolu.
        device: 'auto', 'cpu' veya 'cuda' (K-22 süre ölçümleri için varsayılan 'cpu').

    Döndürür:
        Girişle aynı boyutta uint8 BGR iyileştirilmiş görüntü.
    """
    if img_bgr.ndim != 3 or img_bgr.shape[2] != 3 or img_bgr.dtype != np.uint8:
        raise ValueError(
            f"Zero-DCE (H, W, 3) uint8 BGR görüntü bekler, gelen: {img_bgr.shape}/{img_bgr.dtype}"
        )

    target_device = resolve_device(device)
    model = _get_model(weights, target_device)

    # K-18: renk uzayı dönüşümü yok; yalnızca BGR -> RGB ve [0, 1] ölçekleme.
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    tensor = torch.from_numpy(rgb).permute(2, 0, 1).unsqueeze(0).to(target_device)

    with torch.no_grad():
        _, enhance_image, _ = model(tensor)

    out_rgb = enhance_image.squeeze(0).permute(1, 2, 0).detach().cpu().numpy()
    out_rgb_u8 = np.clip(np.round(out_rgb * 255.0), 0, 255).astype(np.uint8)
    return cv2.cvtColor(out_rgb_u8, cv2.COLOR_RGB2BGR)


__all__ = ["enhance", "enhance_net_nopool", "resolve_device", "clear_cache"]
