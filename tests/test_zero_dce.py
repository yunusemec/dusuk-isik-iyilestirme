"""Zero-DCE yönteminin doğruluk testleri (K-36, K-37)."""
from __future__ import annotations

import random

import numpy as np
import pytest
import torch

from src.methods import get_method
from src.methods.zero_dce import resolve_device
from src.utils import load_config, resolve

CONFIG_PATH = "configs/zero_dce.yaml"
TEST_SHAPE = (40, 60, 3)


def _set_seed(seed: int) -> None:
    """Rastgelelik üreteçlerini sabit tohumla başlatır (K-36)."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


@pytest.fixture(scope="module")
def zero_dce_cfg() -> dict:
    """Zero-DCE config'ini okur; ağırlık dosyası yoksa testi atlar."""
    cfg = load_config(CONFIG_PATH)
    weights_path = resolve(cfg["params"]["weights"])
    if not weights_path.is_file():
        pytest.skip(f"Zero-DCE ağırlık dosyası bulunamadı: {weights_path}")
    return cfg


@pytest.fixture(scope="module")
def sample_dark_image(zero_dce_cfg: dict) -> np.ndarray:
    """Sabit tohumla üretilmiş karanlık sentetik BGR test görüntüsü."""
    seed = int(zero_dce_cfg["check"]["seed"])
    _set_seed(seed)
    rng = np.random.default_rng(seed)
    return (rng.random(TEST_SHAPE) ** 3 * 120).astype(np.uint8)


def test_contract(zero_dce_cfg: dict, sample_dark_image: np.ndarray) -> None:
    """Arayüz sözleşmesi: çıkış uint8, girişle aynı boyut ve giriş dizisi değişmez."""
    before = sample_dark_image.copy()
    out = get_method(zero_dce_cfg["method"])(sample_dark_image, **zero_dce_cfg["params"])
    assert out.dtype == np.uint8
    assert out.shape == sample_dark_image.shape
    assert np.array_equal(sample_dark_image, before)
    assert out.mean() > sample_dark_image.mean()


def test_deterministic(zero_dce_cfg: dict, sample_dark_image: np.ndarray) -> None:
    """Aynı girişe yapılan iki çağrı birebir aynı çıktıyı üretmelidir."""
    fn = get_method(zero_dce_cfg["method"])
    params = zero_dce_cfg["params"]
    out1 = fn(sample_dark_image, **params)
    out2 = fn(sample_dark_image, **params)
    assert np.array_equal(out1, out2)


def test_black_image_stays_black(zero_dce_cfg: dict) -> None:
    """Tamamen siyah girişte çıktı siyah kalır: LE(0) = 0 + α·0·(1 - 0) = 0."""
    black = np.zeros(TEST_SHAPE, dtype=np.uint8)
    out = get_method(zero_dce_cfg["method"])(black, **zero_dce_cfg["params"])
    assert out.dtype == np.uint8
    assert out.shape == black.shape
    assert np.all(out == 0)


def test_invalid_device_raises() -> None:
    """Tanımsız cihaz adı ValueError fırlatmalıdır."""
    with pytest.raises(ValueError):
        resolve_device("invalid_device")
