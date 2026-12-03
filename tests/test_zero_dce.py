"""Zero-DCE yönteminin ve kayıp fonksiyonlarının doğruluk testleri (K-36, K-37)."""
from __future__ import annotations

import random

import numpy as np
import pytest
import torch

from scripts.zero_dce_train import list_lowlight_images, train_one_epoch, weights_init
from src.methods import get_method
from src.methods.zero_dce import enhance_net_nopool, resolve_device
from src.methods.zero_dce.losses import L_TV, L_color, L_exp, L_spa
from src.utils import load_config, resolve

CONFIG_PATH = "configs/zero_dce.yaml"
RETRAIN_CONFIG_PATH = "configs/zero_dce_retrain.yaml"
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
def zero_dce_retrain_cfg() -> dict:
    """Yeniden eğitilmiş Zero-DCE config'ini okur; ağırlık dosyası yoksa testi atlar."""
    cfg = load_config(RETRAIN_CONFIG_PATH)
    weights_path = resolve(cfg["params"]["weights"])
    if not weights_path.is_file():
        pytest.skip(f"Yeniden eğitilmiş ağırlık dosyası bulunamadı: {weights_path}")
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


def test_retrain_contract(zero_dce_retrain_cfg: dict, sample_dark_image: np.ndarray) -> None:
    """Yeniden eğitilmiş ağırlıklar arayüz sözleşmesini sağlar ve karanlık görüntüyü aydınlatır."""
    before = sample_dark_image.copy()
    out = get_method(zero_dce_retrain_cfg["method"])(
        sample_dark_image, **zero_dce_retrain_cfg["params"]
    )
    assert out.dtype == np.uint8
    assert out.shape == sample_dark_image.shape
    assert np.array_equal(sample_dark_image, before)
    assert out.mean() > sample_dark_image.mean()


def test_loss_spa_identity_and_sensitivity() -> None:
    """L_spa özdeş görüntülerde 0, yerel kontrast değiştiğinde pozitif olmalıdır."""
    loss_fn = L_spa(pool_size=4)
    _set_seed(0)
    org = torch.rand(2, 3, 32, 32)
    assert torch.allclose(loss_fn(org, org), torch.zeros(1), atol=1e-7)

    flipped = torch.flip(org, dims=[3])
    assert float(torch.mean(loss_fn(org, flipped))) > 0.0


def test_loss_exp_target_exposure() -> None:
    """L_exp tüm pikseller hedef E=0.6 değerindeyken 0, uzaklaştığında pozitif olmalıdır."""
    loss_fn = L_exp(patch_size=16, mean_val=0.6)
    well_exposed = torch.full((2, 3, 32, 32), 0.6)
    dark = torch.full((2, 3, 32, 32), 0.1)
    assert float(loss_fn(well_exposed)) == pytest.approx(0.0, abs=1e-7)
    assert float(loss_fn(dark)) == pytest.approx(0.25, abs=1e-6)


def test_loss_color_neutral_and_cast_grad() -> None:
    """L_color nötr gride ~0 ve sonlu gradyanlı, renk kaymasında pozitif olmalıdır."""
    loss_fn = L_color(eps=1e-12)
    gray = torch.full((2, 3, 16, 16), 0.5, requires_grad=True)
    val = torch.mean(loss_fn(gray))
    val.backward()
    assert float(val.detach()) < 1e-5
    assert torch.isfinite(gray.grad).all()

    red_cast = torch.zeros(1, 3, 16, 16)
    red_cast[:, 0] = 0.8
    assert float(torch.mean(loss_fn(red_cast))) > 0.1


def test_loss_tv_constant_and_varying() -> None:
    """L_TV sabit eğri haritasında 0, uzamsal değişimde resmî formülle eşleşmelidir."""
    loss_fn = L_TV()
    const = torch.full((2, 24, 16, 16), 0.25)
    assert float(loss_fn(const)) == pytest.approx(0.0, abs=1e-7)

    ramp = torch.linspace(0.0, 1.0, 16).view(1, 1, 1, 16).expand(1, 2, 8, 16)
    h_diff = 0.0
    w_step = (1.0 / 15.0) ** 2
    # 2 kanal, 8 satır, 15 yatay fark -> toplam 2 * 8 * 15 * w_step; count_w = 8 * 15
    expected = 2.0 * (h_diff + (2 * 8 * 15 * w_step) / (8 * 15)) / 1.0
    assert float(loss_fn(ramp)) == pytest.approx(expected, rel=1e-5)


def test_weights_init_conv_std() -> None:
    """Resmî weights_init Conv2d ağırlıklarını N(0, 0.02) ile başlatmalıdır."""
    _set_seed(0)
    net = enhance_net_nopool()
    net.apply(weights_init)
    all_w = torch.cat([m.weight.detach().flatten() for m in net.modules() if isinstance(m, torch.nn.Conv2d)])
    assert abs(float(all_w.mean())) < 0.005
    assert 0.015 < float(all_w.std()) < 0.025


def test_train_rejects_eval15_and_high() -> None:
    """Eğitim veri yükleyicisi eval15 ve high/GT yollarını reddetmelidir (K-14, K-47)."""
    with pytest.raises(ValueError):
        list_lowlight_images("data/LOL/eval15/low")
    with pytest.raises(ValueError):
        list_lowlight_images("data/LOL/our485/high")


def test_grad_accum_matches_full_batch() -> None:
    """micro_batch_size=2 ile gradyan biriktirme tam batch_size=8 ile özdeş güncelleme yapmalıdır."""
    _set_seed(7)
    batch = torch.rand(8, 3, 32, 32)
    loader = [batch]
    losses = {"tv": L_TV(), "spa": L_spa(4), "col": L_color(1e-12), "exp": L_exp(16, 0.6)}
    weights = {"tv": 200.0, "spa": 1.0, "col": 5.0, "exp": 10.0}

    m_full = enhance_net_nopool()
    m_full.apply(weights_init)
    m_acc = enhance_net_nopool()
    m_acc.load_state_dict(m_full.state_dict())

    opt_full = torch.optim.Adam(m_full.parameters(), lr=1e-4, weight_decay=1e-4)
    opt_acc = torch.optim.Adam(m_acc.parameters(), lr=1e-4, weight_decay=1e-4)

    res_full = train_one_epoch(m_full, loader, opt_full, losses, weights, 0.1, "cpu", micro_batch_size=8)
    res_acc = train_one_epoch(m_acc, loader, opt_acc, losses, weights, 0.1, "cpu", micro_batch_size=2)

    assert res_full["total_loss"] == pytest.approx(res_acc["total_loss"], rel=1e-5)
    for p1, p2 in zip(m_full.parameters(), m_acc.parameters()):
        assert torch.allclose(p1, p2, atol=1e-6)
