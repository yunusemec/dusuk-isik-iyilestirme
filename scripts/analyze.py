"""Nihai eval15 çalıştırmasının ek analizleri (K-52). Yeni deney yapmaz; kayıtlı sonuçları okur.

Kullanım:
    python scripts/analyze.py <tarih-saat>

Üretilenler (figures/ ve figures/tables/):
    analiz_kalite_hiz.{png,pdf}     PSNR ve NIQE'nin süreye karşı konumu (log ölçekli süre)
    analiz_goruntu_basina.{png,pdf} görüntü başına PSNR/SSIM dağılımı (kutu + noktalar)
    analiz_histogram.{png,pdf}      bir görüntüde parlaklık (V) histogramları, yöntem başına
    tables/tablo_anlamlilik.{md,csv} en iyi yönteme karşı eşli Wilcoxon testi (Holm düzeltmeli)
    tables/tablo_kazanma.{md,csv}   her yöntemin kaç görüntüde en iyi olduğu

İstatistik notu: eval15'te yalnızca 15 görüntü var. Wilcoxon işaretli sıra testi dağılım varsaymaz
ve eşlidir (aynı görüntü iki yöntemde); çoklu karşılaştırma için Holm–Bonferroni uygulanır.
p < 0.05 'fark rastlantıyla açıklanamaz' demektir; p ≥ 0.05 'fark yok' değil, 'bu örneklemle
ayırt edilemedi' demektir.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.stats import wilcoxon  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data import list_pairs, read_image  # noqa: E402
from src.methods.luminance import luminance_channel  # noqa: E402
from src.utils import load_config, resolve, setup_console  # noqa: E402

METHODS = ["gamma", "he", "clahe", "ssr", "msr", "zero_dce", "zero_dce_retrain"]
DEEP = {"zero_dce", "zero_dce_retrain"}
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
CLASSIC_C, DEEP_C = "#257de0", "#f47230"   # kategorik palet 1. ve 2. yuva (iki aile)
HIGHER = {"psnr": True, "ssim": True, "niqe": False}


def read_metrics(ts: str, name: str) -> dict[str, dict[str, float]]:
    """results/<ts>_<name>/metrics.csv -> {görüntü: {ölçüt: değer}}."""
    out = {}
    with open(resolve("results") / f"{ts}_{name}" / "metrics.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[r["image"]] = {k: float(v) for k, v in r.items() if k != "image" and v != ""}
    return out


def style(ax) -> None:
    """Çekinik eksen ve ızgara."""
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bdbdbd")
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def save(fig, name: str) -> None:
    out = resolve("figures") / name
    fig.savefig(out.with_suffix(".png"), dpi=300, bbox_inches="tight")
    fig.savefig(out.with_suffix(".pdf"), bbox_inches="tight")
    plt.close(fig)
    print("Kayıt:", out.relative_to(REPO_ROOT).as_posix() + ".{png,pdf}")


def quality_speed(M: dict, labels: dict) -> None:
    """İki panel: PSNR–süre ve NIQE–süre. Her nokta bir yöntemin eval15 ortalaması."""
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
    for ax, k, title in zip(axes, ["psnr", "niqe"], ["PSNR (dB) ↑", "NIQE ↓"]):
        style(ax)
        for m in METHODS:
            t = np.mean([v["time_ms"] for v in M[m].values()])
            y = np.mean([v[k] for v in M[m].values()])
            c = DEEP_C if m in DEEP else CLASSIC_C
            ax.scatter(t, y, s=46, color=c, edgecolor="white", linewidth=1.5, zorder=3)
            dy = -11 if (k == "niqe" and m == "he") else 4   # NIQE'de HE ile CLAHE üst üste biniyor
            ax.annotate(labels[m], (t, y), xytext=(6, dy), textcoords="offset points", fontsize=8, color=INK)
        ax.set_xscale("log")
        ax.set_xlabel("Süre (ms, CPU, log ölçek)", fontsize=9, color=MUTED)
        ax.set_title(title, fontsize=10, color=INK, loc="left")
    axes[1].invert_yaxis()  # NIQE'de düşük iyi: iyi yönler iki panelde de yukarı
    handles = [plt.Line2D([], [], marker="o", ls="", color=CLASSIC_C, label="Klasik"),
               plt.Line2D([], [], marker="o", ls="", color=DEEP_C, label="Derin öğrenme")]
    fig.legend(handles=handles, loc="upper center", ncol=2, frameon=False, fontsize=8,
               bbox_to_anchor=(0.5, 1.04))
    fig.tight_layout()
    save(fig, "analiz_kalite_hiz")


def per_image(M: dict, ident: dict, labels: dict) -> None:
    """Görüntü başına PSNR ve SSIM: kutu grafiği + tek tek görüntüler (noktalar)."""
    names = ["identity"] + METHODS
    data = {"identity": ident, **M}
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    rng = np.random.default_rng(0)  # yalnızca noktaların yatay titreşimi için
    for ax, k, title in zip(axes, ["psnr", "ssim"], ["PSNR (dB) ↑", "SSIM ↑"]):
        style(ax)
        vals = [[v[k] for v in data[n].values()] for n in names]
        ax.boxplot(vals, widths=0.5, showfliers=False, patch_artist=True,
                   boxprops=dict(facecolor="#f2f2f2", edgecolor="#9a9a9a"),
                   medianprops=dict(color=INK, lw=1.5), whiskerprops=dict(color="#9a9a9a"),
                   capprops=dict(color="#9a9a9a"))
        for i, (n, v) in enumerate(zip(names, vals), 1):
            c = DEEP_C if n in DEEP else (MUTED if n == "identity" else CLASSIC_C)
            ax.scatter(i + rng.uniform(-0.12, 0.12, len(v)), v, s=12, color=c, alpha=0.8,
                       edgecolor="white", linewidth=0.5, zorder=3)
        ax.set_xticks(range(1, len(names) + 1), [labels[n].replace(" (our485 eğitimli)", "\n(our485)")
                                                  for n in names], fontsize=7.5, rotation=0)
        ax.set_title(title, fontsize=10, color=INK, loc="left")
    fig.tight_layout()
    save(fig, "analiz_goruntu_basina")


def holm(pvals: list[float]) -> list[float]:
    """Holm–Bonferroni düzeltmesi (sıralı, monoton)."""
    n = len(pvals)
    order = np.argsort(pvals)
    adj, running = [0.0] * n, 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (n - rank) * pvals[i]))
        adj[i] = running
    return adj


def write_table(name: str, header: list[str], rows: list[list[str]]) -> None:
    d = resolve("figures") / "tables"
    with open(d / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([header] + rows)
    md = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + ["| " + " | ".join(r) + " |" for r in rows]
    (d / f"{name}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n## {name}\n" + "\n".join(md))


def significance(M: dict, labels: dict) -> None:
    """Her ölçütte ortalaması en iyi yönteme karşı diğerleri: eşli Wilcoxon + Holm."""
    imgs = sorted(next(iter(M.values())))
    rows = []
    for k in ("psnr", "ssim", "niqe"):
        means = {m: np.mean([M[m][i][k] for i in imgs]) for m in METHODS}
        best = (max if HIGHER[k] else min)(means, key=means.get)
        others = [m for m in METHODS if m != best]
        raw = [wilcoxon([M[best][i][k] for i in imgs], [M[m][i][k] for i in imgs]).pvalue for m in others]
        for m, p, pa in zip(others, raw, holm(raw)):
            wins = sum((M[best][i][k] > M[m][i][k]) == HIGHER[k] for i in imgs)
            rows.append([k.upper(), labels[best], labels[m], f"{means[best] - means[m]:+.3f}",
                         f"{wins}/{len(imgs)}", f"{p:.4f}", f"{pa:.4f}", "evet" if pa < 0.05 else "hayır"])
    write_table("tablo_anlamlilik",
                ["Ölçüt", "En iyi", "Karşılaştırılan", "Ort. fark", "En iyinin üstün olduğu görüntü",
                 "p", "p (Holm)", "Anlamlı (α = 0.05)"], rows)


def wins(M: dict, labels: dict) -> None:
    """Her yöntem kaç görüntüde (ölçüt başına) en iyi sonucu verdi."""
    imgs = sorted(next(iter(M.values())))
    rows = []
    for m in METHODS:
        row = [labels[m]]
        for k in ("psnr", "ssim", "niqe"):
            pick = max if HIGHER[k] else min
            row.append(str(sum(pick(METHODS, key=lambda x: M[x][i][k]) == m for i in imgs)))
        rows.append(row)
    write_table("tablo_kazanma", ["Yöntem", "PSNR'da en iyi", "SSIM'de en iyi", "NIQE'de en iyi"], rows)


def histograms(ts: str, labels: dict) -> None:
    """Ortanca parlaklıktaki eval15 görüntüsü için V histogramları (küçük çoklu, ortak eksen)."""
    pairs = list_pairs(load_config("configs/data.yaml")["root"], "eval15")
    pairs = sorted(pairs, key=lambda p: luminance_channel(read_image(p.low_path), "hsv").mean())
    pair = pairs[len(pairs) // 2]
    panels = [("Düşük ışık", read_image(pair.low_path))]
    panels += [(labels[m], read_image(resolve("results") / f"{ts}_{m}" / "images" / pair.name)) for m in METHODS]
    panels += [("Normal ışık (referans)", read_image(pair.high_path))]
    # 8 düzeyli kutular (32 kutu): tek tek düzeylerdeki 'tarak' görüntüsü yerine dağılımın şekli.
    # HE/CLAHE'nin boş bıraktığı düzeyler (tarak) Ders 3'te tartışılır; burada şekil karşılaştırılıyor.
    edges = np.arange(0, 257, 8)
    hist = lambda img: np.histogram(luminance_channel(img, "hsv"), bins=edges)[0] / img[..., 0].size
    H = [hist(img) for _, img in panels]
    top = max(h.max() for h in H[1:]) * 1.08   # düşük ışık panelinin tepesi ölçeği bozmasın (kırpılır)
    fig, axes = plt.subplots(3, 3, figsize=(9, 6), sharex=True, sharey=True)
    centers = edges[:-1] + 4
    for idx, (ax, (title, img), h) in enumerate(zip(axes.ravel(), panels, H)):
        style(ax)
        is_ref = idx == len(panels) - 1
        if not is_ref:
            ax.bar(centers, H[-1], width=8, color="#d9d9d9", lw=0)
        c = "#7a7a7a" if is_ref or idx == 0 else (DEEP_C if title.startswith("Zero") else CLASSIC_C)
        ax.bar(centers, np.minimum(h, top), width=6, color=c, alpha=0.9, lw=0)
        if h.max() > top:
            title += "  (tepe kırpıldı)"
        ax.set_ylim(0, top)
        ax.set_yticks([])
        ax.set_title(title, fontsize=9, color=INK, loc="left")
    for ax in axes[-1]:
        ax.set_xlabel("V (0–255)", fontsize=8, color=MUTED)
    fig.suptitle(f"Parlaklık histogramları, eval15 {pair.name} (açık gri: referans)",
                 fontsize=10, color=INK, x=0.01, ha="left")
    fig.tight_layout()
    save(fig, "analiz_histogram")


def main() -> None:
    setup_console()
    ts = sys.argv[1]
    labels = load_config("configs/figures.yaml")["labels"]
    M = {m: read_metrics(ts, m) for m in METHODS}
    ident = read_metrics(ts, "identity")
    quality_speed(M, labels)
    per_image(M, ident, labels)
    histograms(ts, labels)
    significance(M, labels)
    wins(M, labels)


if __name__ == "__main__":
    main()
