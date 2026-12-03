"""Zero-DCE kontrol betiği: our485'in ilk N eşinde ortalama PSNR ve SSIM hesaplar.

Bu betik yalnızca akıl sağlığı / doğrulama amaçlıdır (K-08, K-14):
- eval15'i KESİNLİKLE kullanmaz; yalnızca our485 üzerinde çalışır.
- Süre ölçümü yapmaz (nihai süre ölçümleri yalnızca main dalında Claude Code tarafından yapılır).
- Her config için görüntü başına sonuçları ilgili output_dir altına metrics.csv ve summary.json
  olarak yazar; birden fazla config verildiğinde sonuçları yan yana tablo olarak raporlar.

Kullanım:
    python scripts/zero_dce_check.py
    python scripts/zero_dce_check.py --config configs/zero_dce_retrain.yaml
    python scripts/zero_dce_check.py --config configs/zero_dce.yaml configs/zero_dce_retrain.yaml
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from pathlib import Path

import numpy as np
import torch

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data import list_pairs, read_image  # noqa: E402
from src.methods import build_enhancer  # noqa: E402
from src.metrics import PROTOCOL, psnr, ssim  # noqa: E402
from src.utils import hardware_info, load_config, resolve, setup_console  # noqa: E402

DATA_CONFIG = "configs/data.yaml"
DEFAULT_CONFIG = "configs/zero_dce.yaml"


def set_seed(seed: int) -> None:
    """Tekrarlanabilirlik için Python, NumPy ve PyTorch tohumlarını sabitler (K-36)."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _resolve_check_cfg(cfg: dict, run_name: str) -> dict:
    """Config'te `check` bloğu yoksa varsayılan zero_dce.yaml ayarlarına düşer."""
    if "check" in cfg and cfg["check"]:
        return dict(cfg["check"])
    fallback = dict(load_config(DEFAULT_CONFIG)["check"])
    fallback["output_dir"] = f"results/{run_name}_check"
    return fallback


def run_check(cfg_path: str | Path) -> dict:
    """Config'teki our485 alt kümesinde Zero-DCE için PSNR/SSIM hesaplar ve kaydeder."""
    data_cfg = load_config(DATA_CONFIG)
    cfg = load_config(cfg_path)
    method = cfg["method"]
    run_name = str(cfg.get("run_name", method))
    check_cfg = _resolve_check_cfg(cfg, run_name)

    split = str(check_cfg["split"])
    if split == "eval15":
        raise ValueError("eval15 kontrol betiğinde kullanılamaz (K-08, K-14).")

    n_images = int(check_cfg["n_images"])
    seed = int(check_cfg["seed"])
    out_dir = resolve(check_cfg["output_dir"])
    set_seed(seed)

    pairs = list_pairs(data_cfg["root"], split)[:n_images]
    if len(pairs) < n_images:
        raise ValueError(f"{split} bölümünde beklenen {n_images} eş yok, bulunan: {len(pairs)}")

    params = cfg.get("params") or {}
    postfilter = cfg.get("postfilter")
    enhance = build_enhancer(method, params, postfilter)

    rows = []
    baseline_psnr = []
    baseline_ssim = []
    for pair in pairs:
        low = read_image(pair.low_path)
        high = read_image(pair.high_path)
        out = enhance(low)
        rows.append({"image": pair.name, "psnr": psnr(out, high), "ssim": ssim(out, high)})
        baseline_psnr.append(psnr(low, high))
        baseline_ssim.append(ssim(low, high))

    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "metrics.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["image", "psnr", "ssim"])
        writer.writeheader()
        for row in rows:
            writer.writerow({
                "image": row["image"],
                "psnr": f"{row['psnr']:.6f}",
                "ssim": f"{row['ssim']:.6f}",
            })

    psnr_vals = [r["psnr"] for r in rows]
    ssim_vals = [r["ssim"] for r in rows]
    summary = {
        "run_name": run_name,
        "method": method,
        "params": params,
        "postfilter": postfilter,
        "config": str(cfg_path),
        "split": split,
        "n_images": len(rows),
        "seed": seed,
        "mean": {"psnr": float(np.mean(psnr_vals)), "ssim": float(np.mean(ssim_vals))},
        "std": {"psnr": float(np.std(psnr_vals)), "ssim": float(np.std(ssim_vals))},
        "baseline_identity_mean": {
            "psnr": float(np.mean(baseline_psnr)),
            "ssim": float(np.mean(baseline_ssim)),
        },
        "baseline_identity_std": {
            "psnr": float(np.std(baseline_psnr)),
            "ssim": float(np.std(baseline_ssim)),
        },
        "timing": {"measured": False, "reason": "kontrol betiğinde süre ölçülmez (K-08, K-22)"},
        "metrics_protocol": PROTOCOL,
        "hardware": hardware_info(),
        "csv_path": csv_path.relative_to(REPO_ROOT).as_posix(),
    }
    with open(out_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return summary


def print_comparison_table(summaries: list[dict]) -> None:
    """Identity taban çizgisi ile verilen tüm config'lerin PSNR/SSIM değerlerini yan yana yazar."""
    first = summaries[0]
    bm, bs = first["baseline_identity_mean"], first["baseline_identity_std"]
    print(
        f"Bölüm: {first['split']} (ilk {first['n_images']} eş) | "
        f"Cihaz: {first['params'].get('device', 'cpu')}"
    )
    print(f"{'Çalıştırma':<20}{'Ağırlık':<36}{'PSNR (dB)':>18}{'SSIM':>18}")
    print("-" * 92)
    print(
        f"{'identity':<20}{'-':<36}"
        f"{bm['psnr']:>8.2f} ± {bs['psnr']:<7.2f}{bm['ssim']:>8.4f} ± {bs['ssim']:<7.4f}"
    )
    for summary in summaries:
        m, s = summary["mean"], summary["std"]
        weights_name = Path(str(summary["params"].get("weights", "-"))).name
        print(
            f"{summary['run_name']:<20}{weights_name:<36}"
            f"{m['psnr']:>8.2f} ± {s['psnr']:<7.2f}{m['ssim']:>8.4f} ± {s['ssim']:<7.4f}"
        )
    for summary in summaries:
        print(f"Kayıt ({summary['run_name']}): {summary['csv_path']}")


def main() -> int:
    """Kontrolü çalıştırır ve özet tabloyu yazdırır."""
    setup_console()
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--config",
        nargs="+",
        default=[DEFAULT_CONFIG],
        help="Bir veya daha fazla Zero-DCE config yolu (yan yana karşılaştırma için birden çok)",
    )
    args = parser.parse_args()

    summaries = [run_check(cfg_path) for cfg_path in args.config]
    print_comparison_table(summaries)
    return 0


if __name__ == "__main__":
    sys.exit(main())
