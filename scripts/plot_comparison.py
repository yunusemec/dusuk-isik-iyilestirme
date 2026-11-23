"""Bir eş için karşılaştırma figürü: düşük | yöntem çıktısı | normal, altlarında V kanalı histogramı.

Kullanım:
    python scripts/plot_comparison.py                                  # gamma, eval15, ilk eş
    python scripts/plot_comparison.py configs/gamma.yaml --image 22.png --split eval15

Çıktı: figures/comparison_<yöntem>_<bölüm>_<görüntü>.png
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")  # ekran gerektirmeyen arka uç (yerel/Colab aynı davranır)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data import list_pairs, read_image  # noqa: E402
from src.methods import get_method  # noqa: E402
from src.methods.luminance import luminance_channel  # noqa: E402
from src.metrics import psnr, ssim  # noqa: E402
from src.utils import load_config, resolve, setup_console  # noqa: E402

DATA_CONFIG = "configs/data.yaml"
FIGURES_DIR = "figures"
DPI = 200

# Görünüm: tek seri histogram -> tek renk; metinler nötr mürekkep, ızgara/eksen geri planda.
SERIES_COLOR = "#2a78d6"
INK, INK_MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"

METHOD_NAMES = {"identity": "İyileştirmesiz", "gamma": "Gama düzeltme"}
PARAM_SYMBOLS = {"gamma": "γ"}
LUMA_NAMES = {"hsv": "V", "ycbcr": "Y"}


def method_title(method: str, params: dict) -> str:
    """Panel başlığı, ör. 'Gama düzeltme (γ = 0.5, V kanalı)'."""
    parts = [f"{PARAM_SYMBOLS.get(k, k)} = {v}" for k, v in params.items() if k != "color_space"]
    if "color_space" in params:
        parts.append(f"{LUMA_NAMES[params['color_space']]} kanalı")
    name = METHOD_NAMES.get(method, method)
    return f"{name} ({', '.join(parts)})" if parts else name


def v_histogram(img_bgr: np.ndarray) -> np.ndarray:
    """HSV V kanalının 256 kutulu histogramı, piksel yüzdesi olarak."""
    v = luminance_channel(img_bgr, "hsv")
    return np.bincount(v.ravel(), minlength=256) / v.size * 100.0


def draw_histogram(ax, hist: np.ndarray, mean_v: float) -> None:
    """Histogramı ince basamak çizgisi + açık dolgu olarak çizer, ortalama V'yi işaretler."""
    levels = np.arange(256)
    ax.fill_between(levels, hist, step="mid", color=SERIES_COLOR, alpha=0.25, linewidth=0)
    ax.step(levels, hist, where="mid", color=SERIES_COLOR, linewidth=1.0)
    ax.axvline(mean_v, color=INK_MUTED, linewidth=1.0, linestyle="--")
    ax.annotate(f"ort. V = {mean_v:.0f}", xy=(mean_v, 1.0), xycoords=("data", "axes fraction"),
                xytext=(4, -4), textcoords="offset points", ha="left", va="top",
                fontsize=8, color=INK_MUTED)
    ax.set_xlim(0, 255)
    ax.set_xticks([0, 64, 128, 192, 255])
    ax.set_xlabel("V değeri", fontsize=8, color=INK_MUTED)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(INK_MUTED)
    ax.tick_params(labelsize=8, colors=INK_MUTED)


def make_figure(low: np.ndarray, out: np.ndarray, high: np.ndarray, out_title: str, caption: str):
    """2x3 figür: üst sıra görüntüler, alt sıra aynı y ölçeğinde V histogramları."""
    panels = [
        ("Düşük ışık (giriş)", low, f"PSNR {psnr(low, high):.2f} dB · SSIM {ssim(low, high):.3f}"),
        (out_title, out, f"PSNR {psnr(out, high):.2f} dB · SSIM {ssim(out, high):.3f}"),
        ("Normal ışık", high, "referans (ölçütler buna göre)"),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(12, 5.6), gridspec_kw={"height_ratios": [2.0, 1.0]})
    hist_axes = axes[1]
    for col, (title, img, metrics_text) in enumerate(panels):
        ax_img, ax_hist = axes[0, col], hist_axes[col]
        ax_img.imshow(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))  # Matplotlib RGB bekler
        ax_img.set_axis_off()
        ax_img.set_title(f"{title}\n{metrics_text}", fontsize=9, color=INK)
        draw_histogram(ax_hist, v_histogram(img), float(luminance_channel(img, "hsv").mean()))
    # Histogramlar aynı y ölçeğinde: paneller arası yükseklik farkı doğrudan karşılaştırılabilir.
    y_max = max(ax.get_ylim()[1] for ax in hist_axes)
    for ax in hist_axes:
        ax.set_ylim(0, y_max)
    hist_axes[0].set_ylabel("piksel oranı (%)", fontsize=8, color=INK_MUTED)
    fig.suptitle(caption, fontsize=9, color=INK_MUTED, y=0.995)
    fig.tight_layout()
    return fig


def main() -> None:
    """Config'teki yöntemi seçilen eşe uygular ve figürü figures/ altına kaydeder."""
    setup_console()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("config", nargs="?", default="configs/gamma.yaml", help="yöntem config dosyası")
    parser.add_argument("--split", default="eval15", help="LOL bölümü")
    parser.add_argument("--image", default=None, help="görüntü adı (ör. 1.png); verilmezse ilk eş")
    args = parser.parse_args()

    cfg = load_config(args.config)
    method, params = cfg["method"], cfg.get("params") or {}
    pairs = list_pairs(load_config(DATA_CONFIG)["root"], args.split)
    pair = pairs[0] if args.image is None else next((p for p in pairs if p.name == args.image), None)
    if pair is None:
        raise SystemExit(f"'{args.image}' {args.split} içinde yok. Mevcut: {[p.name for p in pairs]}")

    low, high = read_image(pair.low_path), read_image(pair.high_path)
    out = get_method(method)(low, **params)
    caption = f"LOL {args.split} · {pair.name}"
    fig = make_figure(low, out, high, method_title(method, params), caption)

    out_dir = resolve(FIGURES_DIR)
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"comparison_{method}_{args.split}_{Path(pair.name).stem}.png"
    fig.savefig(out_path, dpi=DPI, bbox_inches="tight", facecolor="white")
    print(f"Kaydedildi: {out_path.relative_to(REPO_ROOT).as_posix()}")


if __name__ == "__main__":
    main()
