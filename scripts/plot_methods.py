"""Görsel karşılaştırma figürü (K-39): düşük | yöntemler | normal, altında aynı bölgeden yakın kesit.

Kullanım:
    python scripts/plot_methods.py <tarih-saat>            # o zaman damgalı nihai eval15 çalıştırması
    python scripts/plot_methods.py <tarih-saat> --suffix _filtered --methods gamma_filtered ...

Görüntüler results/<tarih-saat>_<run_name>/images/ altından okunur; yöntem yeniden çalıştırılmaz.
Çıktı: figures/visual_comparison<suffix>.png (300 dpi)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data import list_pairs, read_image  # noqa: E402
from src.methods.luminance import luminance_channel  # noqa: E402
from src.utils import load_config, resolve, setup_console  # noqa: E402

FIG_CONFIG = "configs/figures.yaml"
DATA_CONFIG = "configs/data.yaml"


def select_images(pairs) -> list:
    """Ortalama V'ye göre en karanlık, ortanca ve en aydınlık eşleri döndürür (K-39)."""
    scored = sorted(pairs, key=lambda p: luminance_channel(read_image(p.low_path), "hsv").mean())
    return [scored[0], scored[len(scored) // 2], scored[-1]]


def crop_box(shape, frac) -> tuple[int, int, int, int]:
    """Oransal kesiti piksel koordinatına çevirir: (y0, x0, h, w)."""
    h, w = shape[:2]
    return int(frac[0] * h), int(frac[1] * w), int(frac[2] * h), int(frac[3] * w)


def rgb(img_bgr: np.ndarray) -> np.ndarray:
    """Matplotlib için BGR -> RGB."""
    return cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)


def main() -> None:
    """Seçilen 3 görüntü için 2 satırlık (tam + kesit) blokları çizer."""
    setup_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("timestamp")
    ap.add_argument("--methods", nargs="*", help="run_name listesi (varsayılan configs/figures.yaml)")
    ap.add_argument("--suffix", default="")
    args = ap.parse_args()

    fc = load_config(FIG_CONFIG)
    methods = args.methods or fc["methods"]
    labels = fc["labels"]
    pairs = list_pairs(load_config(DATA_CONFIG)["root"], "eval15")
    chosen = select_images(pairs)
    titles = ["Düşük ışık"] + [labels.get(m.replace("_filtered", "").replace("_ycbcr", ""), m)
                               for m in methods] + ["Normal ışık (referans)"]
    ncol = len(titles)
    fig, axes = plt.subplots(2 * len(chosen), ncol, figsize=(1.9 * ncol, 2 * 1.35 * len(chosen) * 1.0),
                             gridspec_kw={"height_ratios": [1.5, 1] * len(chosen)})
    for r, pair in enumerate(chosen):
        imgs = [read_image(pair.low_path)]
        imgs += [read_image(resolve("results") / f"{args.timestamp}_{m}" / "images" / pair.name) for m in methods]
        imgs.append(read_image(pair.high_path))
        y0, x0, ch, cw = crop_box(imgs[0].shape, fc["crop"])
        for c, img in enumerate(imgs):
            top, bot = axes[2 * r, c], axes[2 * r + 1, c]
            top.imshow(rgb(img))
            top.add_patch(patches.Rectangle((x0, y0), cw, ch, fill=False, ec="#ffd400", lw=0.8))
            bot.imshow(rgb(img[y0:y0 + ch, x0:x0 + cw]), interpolation="nearest")
            for ax in (top, bot):
                ax.set_xticks([]), ax.set_yticks([])
            if r == 0:
                top.set_title(titles[c], fontsize=8)
            if c == 0:
                top.set_ylabel(pair.name, fontsize=8)
                bot.set_ylabel("kesit", fontsize=7)
    fig.tight_layout(pad=0.3, h_pad=0.2, w_pad=0.2)
    out = resolve("figures") / f"visual_comparison{args.suffix}.png"
    fig.savefig(out, dpi=fc["dpi"])
    print(f"Kayıt: {out.relative_to(REPO_ROOT).as_posix()} (görüntüler: {[p.name for p in chosen]})")


if __name__ == "__main__":
    main()
