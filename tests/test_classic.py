"""Klasik yöntemlerin doğruluk testleri (K-37)."""
import cv2
import numpy as np
import pytest

from src.methods import build_enhancer, get_method
from src.methods.he import equalize
from src.methods.luminance import luminance_channel
from src.methods.retinex import ssr_response, stretch

RNG = np.random.default_rng(0)
IMG = (RNG.random((40, 60, 3)) ** 3 * 120).astype(np.uint8)  # karanlık, gürültülü test görüntüsü

CASES = {
    "identity": {},
    "gamma": {"gamma": 0.5, "color_space": "hsv"},
    "he": {"color_space": "hsv"},
    "clahe": {"clip_limit": 2.0, "tile_grid": 4, "color_space": "hsv"},
    "ssr": {"sigma": 15, "low_pct": 1, "high_pct": 99, "color_space": "hsv"},
    "msr": {"sigmas": [15, 80, 250], "low_pct": 1, "high_pct": 99, "color_space": "ycbcr"},
}


@pytest.mark.parametrize("name", CASES)
def test_contract(name):
    """Arayüz sözleşmesi: çıkış uint8, girişle aynı boyut, giriş değişmez."""
    before = IMG.copy()
    out = get_method(name)(IMG, **CASES[name])
    assert out.dtype == np.uint8 and out.shape == IMG.shape
    assert np.array_equal(IMG, before)


def test_gamma_one_is_identity():
    """γ = 1'de çıktı girişle aynı olmalı (float32 renk dönüşümü kayıpsız)."""
    for space in ("hsv", "ycbcr"):
        out = get_method("gamma")(IMG, gamma=1.0, color_space=space)
        assert np.abs(out.astype(int) - IMG).max() <= (0 if space == "hsv" else 1)


def test_he_matches_opencv():
    """Kendi HE gerçekleştirimimiz cv2.equalizeHist ile aynı sonucu vermeli (K-27)."""
    ch = (RNG.random((100, 120)) ** 2 * 200).astype(np.uint8)
    diff = np.abs(equalize(ch).astype(int) - cv2.equalizeHist(ch))
    assert diff.max() <= 1, f"en büyük fark {diff.max()}"
    assert (diff > 0).mean() < 0.01


def test_he_constant_image():
    """Tek renkli görüntüde HE sıfıra bölmeden görüntüyü korur."""
    ch = np.full((10, 10), 37, np.uint8)
    assert np.array_equal(equalize(ch), ch)


def test_clahe_changes_only_luminance():
    """CLAHE sonrası HSV tonu (H) pratikte korunmalı: yalnızca parlaklık değişir."""
    img = cv2.cvtColor(np.full((32, 32, 3), (100, 200, 120), np.uint8), cv2.COLOR_HSV2BGR)
    out = get_method("clahe")(img, clip_limit=2.0, tile_grid=4, color_space="hsv")
    h_in = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[..., 0].astype(int)
    h_out = cv2.cvtColor(out, cv2.COLOR_BGR2HSV)[..., 0].astype(int)
    assert np.abs(h_in - h_out).max() <= 2


def test_ssr_flat_illumination():
    """Düz (sabit) görüntüde Retinex yanıtı her yerde 0'dır: aydınlanma tamamen çıkarılır."""
    v = np.full((30, 30), 80.0, np.float32)
    assert np.allclose(ssr_response(v, 15), 0, atol=1e-5)


def test_stretch_range():
    """Germe sonrası değerler 0-255'i kaplar."""
    r = RNG.normal(size=(50, 50)).astype(np.float32)
    out = stretch(r, 1, 99)
    assert out.min() == 0 and out.max() == 255


def test_postfilter_none_is_noop_and_median_reduces_noise():
    """Süzgeçsiz boru hattı yöntemle aynı; ortanca süzgeç parlaklık değişintisini azaltır."""
    p = CASES["gamma"]
    plain = get_method("gamma")(IMG, **p)
    assert np.array_equal(build_enhancer("gamma", p, None)(IMG), plain)
    filt = build_enhancer("gamma", p, {"type": "median", "ksize": 3})(IMG)
    assert luminance_channel(filt, "hsv").var() < luminance_channel(plain, "hsv").var()
