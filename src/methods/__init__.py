"""Yöntem kaydı: config'teki `method` adını enhance fonksiyonuna bağlar.

Her yöntem aynı imzayı taşır: enhance(img_bgr, **params) -> img_bgr (uint8, aynı boyut).
"""
from src.methods import gamma, identity

METHODS = {
    "identity": identity.enhance,
    "gamma": gamma.enhance,
}


def get_method(name: str):
    """Adı verilen yöntemin enhance fonksiyonunu döndürür."""
    try:
        return METHODS[name]
    except KeyError:
        raise ValueError(f"Bilinmeyen yöntem '{name}'. Mevcut: {sorted(METHODS)}") from None
