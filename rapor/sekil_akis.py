"""Makaledeki işlem akışı şemasını çizer (figures/akis_diyagrami.png, 400 dpi, 17 cm).

Çalıştırma (repo kökünden): python rapor/sekil_akis.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

KOK = Path(__file__).resolve().parents[1]
CIKTI = KOK / "figures" / "akis_diyagrami.png"

# Renkler diğer figürlerle uyumlu: mavi klasik, turuncu Zero-DCE, gri ortak adımlar
MAVI = ("#dbe8f6", "#3b6ea8")
TURUNCU = ("#fde5cf", "#c96f1d")
GRI = ("#eeeeee", "#5f5f5f")


def kutu(ax, x0, y0, x1, y1, metin, renk, boyut=8):
    """Köşeleri yuvarlatılmış, ortasında metin olan bir kutu çizer."""
    dolgu, kenar = renk
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0,
                                boxstyle="round,pad=0,rounding_size=1.2",
                                fc=dolgu, ec=kenar, lw=1.0))
    ax.text((x0 + x1) / 2, (y0 + y1) / 2, metin, ha="center", va="center",
            fontsize=boyut, linespacing=1.25)


def ok(ax, a, b, renk="#333333"):
    """a noktasından b noktasına ok çizer."""
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=9,
                                 lw=1.0, color=renk, shrinkA=0, shrinkB=0))


def ciz():
    plt.rcParams["font.family"] = "Times New Roman"
    # Tuval 110 x 42 birim; şekil 17 cm genişlikte, eksen bütün şekli kaplar (ölçek bozulmaz)
    genislik_cm = 17.0
    fig = plt.figure(figsize=(genislik_cm / 2.54, genislik_cm * 42 / 110 / 2.54), dpi=400)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 110)
    ax.set_ylim(0, 42)
    ax.axis("off")

    # Giriş
    kutu(ax, 0.3, 16, 11, 26, "Düşük ışıklı\nimge (BGR)", GRI)
    # Klasik kol (üst)
    kutu(ax, 14, 27, 33, 37, "Renk dönüşümü\nBGR → HSV / YCbCr", MAVI)
    kutu(ax, 36, 27, 47, 37, "Parlaklık\nkanalı V / Y", MAVI)
    kutu(ax, 50, 27, 67, 37, "Gama, HE, CLAHE,\nSSR, MSR", MAVI)
    kutu(ax, 70, 27, 83, 37, "Kanal yerine\nkonur → BGR", MAVI)
    # Zero-DCE kolu (alt)
    kutu(ax, 14, 5, 83, 15,
         "Zero-DCE (RGB): DCE-Net her piksel ve kanal için α üretir;\n"
         "LE(x) = x + αx(1 − x) eğrisi 8 kez uygulanır", TURUNCU)
    # Ortak son adımlar
    kutu(ax, 85.5, 16, 95.5, 26, "Son işlem\nsüzgeci\n(ek deney)", GRI)
    kutu(ax, 98, 16, 109.7, 26, "PSNR, SSIM,\nNIQE, süre", GRI)
    kutu(ax, 98, 31, 109.7, 39, "Normal ışıklı\nreferans", GRI)

    # Oklar
    ok(ax, (11, 22.5), (14, 32))
    ok(ax, (11, 19.5), (14, 10))
    ok(ax, (33, 32), (36, 32))
    ok(ax, (47, 32), (50, 32))
    ok(ax, (67, 32), (70, 32))
    ok(ax, (83, 32), (85.5, 22.5))
    ok(ax, (83, 10), (85.5, 19.5))
    ok(ax, (95.5, 21), (98, 21))
    ok(ax, (103.85, 31), (103.85, 26))

    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(CIKTI, dpi=400, facecolor="white")
    plt.close(fig)
    print(f"Kaydedildi: {CIKTI}")


if __name__ == "__main__":
    ciz()
