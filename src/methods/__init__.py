"""Yöntem kaydı: config'teki `method` adını enhance fonksiyonuna bağlar.

Her yöntem aynı imzayı taşır: enhance(img_bgr, **params) -> img_bgr (uint8, aynı boyut).
Zero-DCE PyTorch gerektirdiği için ilk kullanıldığında içe aktarılır.
"""
from __future__ import annotations

from functools import partial

from src.methods import clahe, gamma, he, identity, retinex
from src.postfilter import apply_postfilter

METHODS = {
    "identity": identity.enhance,
    "gamma": gamma.enhance,
    "he": he.enhance,
    "clahe": clahe.enhance,
    "ssr": retinex.enhance_ssr,
    "msr": retinex.enhance_msr,
}


def get_method(name: str):
    """Adı verilen yöntemin enhance fonksiyonunu döndürür."""
    if name == "zero_dce" and name not in METHODS:
        from src.methods import zero_dce  # torch yalnızca gerektiğinde yüklenir
        METHODS[name] = zero_dce.enhance
    try:
        return METHODS[name]
    except KeyError:
        raise ValueError(f"Bilinmeyen yöntem '{name}'. Mevcut: {sorted(METHODS) + ['zero_dce']}") from None


def _pipeline(img, *, enhance, params, postfilter, filter_space):
    """Yöntemi, sonra (varsa) gürültü süzgecini uygular. Süre ölçümü ikisini birlikte kapsar."""
    return apply_postfilter(enhance(img, **params), postfilter, filter_space)


def build_enhancer(method: str, params: dict, postfilter: dict | None = None):
    """Tek argümanlı (img_bgr -> img_bgr) bir iyileştirici döndürür.

    Süzgeç, yöntemin renk uzayının parlaklık kanalına uygulanır; renk uzayı olmayan
    yöntemlerde (Zero-DCE, identity) HSV'nin V kanalı kullanılır (K-17, K-32).
    """
    filter_space = params.get("color_space", "hsv")
    return partial(_pipeline, enhance=get_method(method), params=params,
                   postfilter=postfilter, filter_space=filter_space)
