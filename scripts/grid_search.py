"""our485 üzerinde ızgara arama: parametre seçimi (K-24) ve gürültü süzgeci seçimi (K-32).

Kullanım:
    python scripts/grid_search.py configs/gamma.yaml                     # 1. aşama: yöntem parametresi
    python scripts/grid_search.py configs/gamma.yaml --stage filter      # 2. aşama: süzgeç (parametre sabit)
    python scripts/grid_search.py configs/gamma.yaml --set color_space=ycbcr   # K-33 ek deneyi

1. aşamada config'teki `grid:` sözlüğünün kartezyen çarpımı denenir (süzgeçsiz).
2. aşamada config'teki params sabit tutulur, configs/postfilter.yaml'daki adaylar denenir.
Seçim ölçütü ortalama PSNR'dır; SSIM yalnızca raporlanır. Süre ölçülmez (K-22).

Çıktılar:
    results/<tarih-saat>_grid_<ad>/grid.csv      görüntü x aday başına PSNR, SSIM
    results/<tarih-saat>_grid_<ad>/summary.json  aday başına ortalamalar, en iyi aday, uç uyarısı
    figures/grid_<ad>.{png,pdf}                  duyarlılık eğrisi ya da ısı haritası (K-25)
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data import list_pairs, read_image  # noqa: E402
from src.methods import build_enhancer  # noqa: E402
from src.metrics import PROTOCOL, psnr, ssim  # noqa: E402
from src.postfilter import describe as describe_filter  # noqa: E402
from src.utils import hardware_info, load_config, power_state, resolve, setup_console, timestamp  # noqa: E402

DATA_CONFIG = "configs/data.yaml"
FILTER_CONFIG = "configs/postfilter.yaml"
SPLIT = "our485"  # K-14: parametre seçimi yalnızca our485'te


def parse_value(text: str):
    """--set değerini YAML kuralıyla çevirir (ör. '0.5' -> 0.5, 'ycbcr' -> 'ycbcr')."""
    return yaml.safe_load(text)


def make_candidates(cfg: dict, stage: str, params: dict) -> list[dict]:
    """Denenecek adayları {'params':..., 'postfilter':..., 'label':...} listesi olarak üretir."""
    if stage == "params":
        grid = cfg.get("grid") or {}
        if not grid:
            raise SystemExit("Config'te 'grid:' yok; bu yöntemde ayarlanacak parametre yok.")
        keys = list(grid)
        cands = []
        for values in itertools.product(*(grid[k] for k in keys)):
            p = {**params, **dict(zip(keys, values))}
            cands.append({"params": p, "postfilter": None, "grid": dict(zip(keys, values)),
                          "label": ", ".join(f"{k}={v}" for k, v in zip(keys, values))})
        return cands
    filters = load_config(FILTER_CONFIG)["candidates"]
    return [{"params": params, "postfilter": f, "grid": {"postfilter": describe_filter(f)},
             "label": describe_filter(f)} for f in filters]


def _init_worker() -> None:
    """Alt süreçte OpenCV'yi tek iş parçacığına indirir: süreçler zaten paralel, iç içe
    iş parçacıkları çekirdekleri boğar. Süre ölçülmediği için sonuçları etkilemez."""
    import cv2
    cv2.setNumThreads(1)


def score_image(args) -> list[dict]:
    """Bir eşte bütün adayları çalıştırıp PSNR/SSIM satırlarını döndürür (alt süreçte çalışır)."""
    name, low_path, high_path, method, cands = args
    low, high = read_image(low_path), read_image(high_path)
    rows = []
    for i, c in enumerate(cands):
        out = build_enhancer(method, c["params"], c["postfilter"])(low)
        rows.append({"image": name, "candidate": i, "psnr": psnr(out, high), "ssim": ssim(out, high)})
    return rows


def edge_warnings(cands: list[dict], best: dict, grid: dict) -> list[str]:
    """En iyi değer ızgaranın ucundaysa uyarı üretir (K-24: aralık genişletilmeli)."""
    warns = []
    for k, values in grid.items():
        if len(values) > 1 and best["grid"][k] in (values[0], values[-1]):
            warns.append(f"{k}={best['grid'][k]} ızgaranın ucunda; aralığı genişletin (K-24)")
    return warns


def plot_grid(cands, means, grid, title, out_stem: Path) -> None:
    """Tek parametrede PSNR/SSIM eğrisi, iki parametrede iki ısı haritası, süzgeçte çubuk grafik."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, muted, c1, c2 = "#0b0b0b", "#52514e", "#2a78d6", "#d0702a"
    keys = list(grid)
    if len(keys) == 2:
        a, b = keys
        fig, axes = plt.subplots(1, 2, figsize=(10, 4))
        for ax, metric, cmap in zip(axes, ["psnr", "ssim"], ["Blues", "Oranges"]):
            mat = np.array([[means[next(i for i, c in enumerate(cands)
                                        if c["grid"][a] == va and c["grid"][b] == vb)][metric]
                             for vb in grid[b]] for va in grid[a]])
            im = ax.imshow(mat, cmap=cmap, aspect="auto")
            ax.set_xticks(range(len(grid[b])), grid[b])
            ax.set_yticks(range(len(grid[a])), grid[a])
            ax.set_xlabel(b), ax.set_ylabel(a)
            ax.set_title(f"Ortalama {metric.upper()}", color=ink)
            for (r, q), v in np.ndenumerate(mat):
                ax.text(q, r, f"{v:.2f}" if metric == "psnr" else f"{v:.3f}", ha="center", va="center",
                        fontsize=8, color="white" if v > mat.min() + 0.6 * (mat.max() - mat.min()) else ink)
            fig.colorbar(im, ax=ax)
    else:
        labels = [c["label"] for c in cands]
        x = np.arange(len(cands))
        fig, ax = plt.subplots(figsize=(7, 4))
        p = [m["psnr"] for m in means]
        s = [m["ssim"] for m in means]
        numeric = len(keys) == 1 and keys[0] != "postfilter"
        if numeric:
            xv = grid[keys[0]]
            ax.plot(xv, p, "-o", color=c1, ms=4)
            ax.set_xlabel(keys[0])
        else:
            ax.bar(x - 0.2, p, 0.4, color=c1)
            ax.set_xticks(x, labels, rotation=20, ha="right")
        ax.set_ylabel("Ortalama PSNR (dB)", color=c1)
        ax2 = ax.twinx()
        if numeric:
            ax2.plot(xv, s, "-s", color=c2, ms=4)
        else:
            ax2.bar(x + 0.2, s, 0.4, color=c2)
            ax.set_ylim(min(p) - 1, max(p) + 0.5)
            ax2.set_ylim(min(s) - 0.05, max(s) + 0.02)
        ax2.set_ylabel("Ortalama SSIM", color=c2)
        ax.grid(alpha=0.3)
    fig.suptitle(title, color=ink)
    fig.tight_layout()
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_stem.with_suffix(".png"), dpi=300)
    fig.savefig(out_stem.with_suffix(".pdf"))
    plt.close(fig)


def main() -> None:
    """Izgarayı çalıştırır, sonuçları kaydeder, en iyi adayı yazdırır."""
    setup_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("--stage", choices=["params", "filter"], default="params")
    ap.add_argument("--set", action="append", default=[], metavar="ANAHTAR=DEĞER",
                    help="params'taki bir değeri geçersiz kılar (ör. color_space=ycbcr)")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    args = ap.parse_args()

    cfg = load_config(args.config)
    method = cfg["method"]
    params = dict(cfg.get("params") or {})
    for item in args.set:
        k, v = item.split("=", 1)
        params[k] = parse_value(v)
    cands = make_candidates(cfg, args.stage, params)
    grid = (cfg["grid"] if args.stage == "params"
            else {"postfilter": [c["label"] for c in cands]})

    space = params.get("color_space", "")
    run_name = f"{cfg.get('run_name', method)}_{args.stage}" + (f"_{space}" if space and space != "hsv" else "")
    pairs = list_pairs(load_config(DATA_CONFIG)["root"], SPLIT)
    print(f"{run_name}: {len(cands)} aday x {len(pairs)} görüntü ({args.workers} süreç)")

    jobs = [(p.name, p.low_path, p.high_path, method, cands) for p in pairs]
    rows = []
    with ProcessPoolExecutor(args.workers, initializer=_init_worker) as ex:
        for i, r in enumerate(ex.map(score_image, jobs, chunksize=4), 1):
            rows.extend(r)
            if i % 50 == 0:
                print(f"  {i}/{len(pairs)}")

    means = []
    for i in range(len(cands)):
        sel = [r for r in rows if r["candidate"] == i]
        means.append({k: float(np.mean([r[k] for r in sel])) for k in ("psnr", "ssim")})
    best_i = int(np.argmax([m["psnr"] for m in means]))
    best = cands[best_i]
    warns = edge_warnings(cands, best, cfg["grid"]) if args.stage == "params" else []

    run_dir = resolve("results") / f"{timestamp()}_grid_{run_name}"
    run_dir.mkdir(parents=True)
    with open(run_dir / "grid.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["image", "candidate", "label", "psnr", "ssim"])
        for r in rows:
            w.writerow([r["image"], r["candidate"], cands[r["candidate"]]["label"],
                        f"{r['psnr']:.6f}", f"{r['ssim']:.6f}"])
    summary = {
        "method": method, "stage": args.stage, "split": SPLIT, "n_images": len(pairs),
        "base_params": params, "config": args.config,
        "candidates": [{"label": c["label"], "params": c["params"],
                        "postfilter": c["postfilter"], **means[i]} for i, c in enumerate(cands)],
        "best": {"label": best["label"], "params": best["params"], "postfilter": best["postfilter"],
                 **means[best_i]},
        "selection_metric": "ortalama PSNR", "edge_warnings": warns,
        "metrics_protocol": PROTOCOL, "hardware": hardware_info(), "power": power_state(),
    }
    with open(run_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    title = {"params": "Parametre duyarlılığı", "filter": "Gürültü süzgeci seçimi"}[args.stage]
    plot_grid(cands, means, grid, f"{method.upper()}: {title} (our485)", resolve("figures") / f"grid_{run_name}")

    for c, m in sorted(zip(cands, means), key=lambda t: -t[1]["psnr"])[:5]:
        print(f"  {c['label']:<40} PSNR {m['psnr']:.3f}  SSIM {m['ssim']:.4f}")
    print(f"En iyi: {best['label']}  (PSNR {means[best_i]['psnr']:.3f}, SSIM {means[best_i]['ssim']:.4f})")
    for w in warns:
        print("UYARI:", w)
    print(f"Kayıt: {run_dir.relative_to(REPO_ROOT).as_posix()}")


if __name__ == "__main__":
    main()
