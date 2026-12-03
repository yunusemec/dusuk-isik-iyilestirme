"""Yöntemleri bir LOL bölümünde (varsayılan eval15) PSNR, SSIM ve süre ile değerlendirir.

Kullanım:
    python scripts/evaluate.py                                   # identity + gamma, eval15
    python scripts/evaluate.py configs/identity.yaml configs/gamma.yaml --split eval15

identity (taban çizgisi) her tablonun ilk satırıdır; verilmezse otomatik eklenir.
Süre yalnızca configs/eval.yaml'daki measure_on bölümlerinde (nihai eval15) ölçülür;
diğer bölümlerde (ör. our485 parametre ızgarası) yalnızca PSNR ve SSIM hesaplanır.

Her yöntem için results/<tarih-saat>_<yöntem>/ altına yazılır:
    images/       iyileştirilmiş çıktı görüntüleri (PNG)
    metrics.csv   görüntü başına PSNR, SSIM (ve ölçüldüyse süre, ms)
    config.yaml   kullanılan yöntem config'inin birebir kopyası
    summary.json  ortalamalar, veri bölümü, ölçüt ve süre protokolü, donanım bilgisi
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data import Pair, list_pairs, read_image, write_image  # noqa: E402
from src.methods import build_enhancer  # noqa: E402
from src.postfilter import describe as describe_filter  # noqa: E402
from src.metrics import PROTOCOL, psnr, ssim  # noqa: E402
from src.niqe import niqe, protocol as niqe_protocol  # noqa: E402
from src.utils import hardware_info, load_config, power_state, resolve, setup_console, timestamp  # noqa: E402

DATA_CONFIG = "configs/data.yaml"
EVAL_CONFIG = "configs/eval.yaml"
BASELINE_CONFIG = "configs/identity.yaml"
DEFAULT_CONFIGS = [BASELINE_CONFIG, "configs/gamma.yaml"]
RESULTS_DIR = "results"


def make_run_dir(ts: str, method: str) -> Path:
    """results/<tarih-saat>_<yöntem>/ klasörünü oluşturur (aynı ad varsa sonuna sıra no ekler)."""
    base = resolve(RESULTS_DIR) / f"{ts}_{method}"
    run_dir, i = base, 2
    while run_dir.exists():
        run_dir, i = base.with_name(f"{base.name}_{i}"), i + 1
    (run_dir / "images").mkdir(parents=True)
    return run_dir


def display_path(path: Path) -> str:
    """Depo içindeki yolu göreli, dışındakini (ör. Colab'da Drive) mutlak yazar."""
    try:
        return path.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def check_output(out: np.ndarray, img: np.ndarray) -> None:
    """Yöntem arayüzü sözleşmesi: çıkış uint8 ve girişle aynı boyutta olmalı."""
    if out.dtype != np.uint8 or out.shape != img.shape:
        raise TypeError(f"Yöntem çıktısı uint8 ve {img.shape} olmalı, gelen {out.dtype} {out.shape}")


def timed_enhance(enhance, img: np.ndarray, repeats: int) -> tuple[np.ndarray, float]:
    """enhance'i `repeats` kez çalıştırır; çıktıyı ve sürelerin medyanını (ms) döndürür.

    Yalnızca enhance çağrısı ölçülür: renk dönüşümü (BGR <-> HSV/YCbCr) yöntemin içinde
    olduğundan dahildir; okuma/yazma ve ölçüt hesabı dahil değildir. Medyan, arka plandaki
    işlerin tek tük tekrarları uzatmasından ortalamaya göre çok daha az etkilenir.
    """
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        out = enhance(img)
        times.append((time.perf_counter() - t0) * 1000.0)
    return out, float(np.median(times))  # yöntemler deterministik: her tekrarın çıktısı aynı


def timing_summary(timing: dict | None, measure_on: list[str]) -> dict:
    """summary.json için süre protokolünün kaydı."""
    if timing is None:
        return {"measured": False, "reason": f"süre yalnızca {measure_on} bölümlerinde ölçülür"}
    return {"measured": True, **timing,
            "statistic": "görüntü başına tekrarların medyanı; ortalama bunların görüntüler üzerinden ortalaması",
            "includes": "yalnızca enhance() (renk dönüşümü dahil; okuma/yazma ve ölçüt hariç)"}


def evaluate_method(cfg_path: str, pairs: list[Pair], ts: str, split: str, hw: dict,
                    timing: dict | None, measure_on: list[str]) -> dict:
    """Bir yöntemi tüm eşlerde çalıştırır, çıktıları ve ölçütleri kaydeder, ortalamaları döndürür.

    timing None ise süre ölçülmez (ısınma da yapılmaz); her görüntü bir kez işlenir.
    """
    cfg = load_config(cfg_path)
    method, params = cfg["method"], cfg.get("params") or {}
    postfilter = cfg.get("postfilter")
    enhance = build_enhancer(method, params, postfilter)
    run_name = cfg.get("run_name", method)
    run_dir = make_run_dir(ts, run_name)
    shutil.copyfile(resolve(cfg_path), run_dir / "config.yaml")

    if timing:
        # Isınma: ilk çağrıdaki tek seferlik maliyetler (bellek ayırma, kütüphane yükleme,
        # önbellek) süreyi şişirmesin diye yöntem başına bir kez çalıştırılır, ölçülmez.
        warm_img = read_image(pairs[0].low_path)
        for _ in range(timing["warmup_runs"]):
            enhance(warm_img)

    rows = []
    for pair in pairs:
        low, high = read_image(pair.low_path), read_image(pair.high_path)
        if timing:
            out, ms = timed_enhance(enhance, low, timing["repeats"])
        else:
            out = enhance(low)
        check_output(out, low)
        write_image(run_dir / "images" / pair.name, out)
        row = {"image": pair.name, "psnr": psnr(out, high), "ssim": ssim(out, high), "niqe": niqe(out)}
        if timing:
            row["time_ms"] = ms
        rows.append(row)

    fields = ["image", "psnr", "ssim", "niqe"] + (["time_ms"] if timing else [])
    with open(run_dir / "metrics.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows({k: (f"{v:.6f}" if isinstance(v, float) else v) for k, v in r.items()} for r in rows)

    summary = {
        "method": method,
        "params": params,
        "postfilter": describe_filter(postfilter),
        "run_name": run_name,
        "config": str(cfg_path),
        "split": split,
        "n_images": len(rows),
        "mean": {k: float(np.mean([r[k] for r in rows])) for k in fields[1:]},
        "std": {k: float(np.std([r[k] for r in rows])) for k in fields[1:]},
        "timing": timing_summary(timing, measure_on),
        "metrics_protocol": {**PROTOCOL, "niqe": niqe_protocol()},
        "hardware": hw,
        "power": power_state(),
        "run_dir": display_path(run_dir),
    }
    with open(run_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return summary


def reference_niqe(pairs: list[Pair], ts: str, split: str) -> dict:
    """Normal ışıklı referans görüntülerin NIQE'si (K-21: tablolarda ayrı satır)."""
    run_dir = resolve(RESULTS_DIR) / f"{ts}_reference"
    run_dir.mkdir(parents=True, exist_ok=True)
    vals = [(p.name, niqe(read_image(p.high_path))) for p in pairs]
    with open(run_dir / "metrics.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["image", "niqe"])
        w.writerows((n, f"{v:.6f}") for n, v in vals)
    arr = np.array([v for _, v in vals])
    summary = {"method": "reference (normal ışık)", "split": split, "n_images": len(vals),
               "mean": {"niqe": float(arr.mean())}, "std": {"niqe": float(arr.std())},
               "niqe_protocol": niqe_protocol(), "run_dir": display_path(run_dir)}
    with open(run_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return summary


def print_table(summaries: list[dict]) -> None:
    """Yöntem başına ortalamaları hizalı bir tablo olarak yazdırır (süre ölçülmediyse '-')."""
    header = f"{'Yöntem':<14}{'Parametreler':<44}{'PSNR (dB)':>10}{'SSIM':>8}{'NIQE':>8}{'Süre (ms)':>11}"
    print(header)
    print("-" * len(header))
    for s in summaries:
        params = ", ".join(f"{k}={v}" for k, v in s["params"].items() if k != "color_space") or "-"
        if s.get("postfilter", "yok") != "yok":
            params += f" + {s['postfilter']}"
        m = s["mean"]
        time_col = f"{m['time_ms']:>11.3f}" if "time_ms" in m else f"{'-':>11}"
        print(f"{s['run_name']:<14}{params[:43]:<44}{m['psnr']:>10.2f}{m['ssim']:>8.4f}{m['niqe']:>8.3f}{time_col}")


def main() -> None:
    """Config'leri sırayla değerlendirir, sonuçları kaydeder ve özet tabloyu yazdırır."""
    setup_console()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("configs", nargs="*", default=DEFAULT_CONFIGS, help="yöntem config dosyaları")
    parser.add_argument("--split", default="eval15", help="LOL bölümü (eval15 ya da our485)")
    parser.add_argument("--allow-battery", action="store_true",
                        help="şarjda değilken de çalıştır (süreler rapora girmez)")
    args = parser.parse_args()

    # Taban çizgisi her tabloda ilk satır olsun.
    configs = [c for c in args.configs if resolve(c) != resolve(BASELINE_CONFIG)]
    configs.insert(0, BASELINE_CONFIG)

    timing_cfg = load_config(EVAL_CONFIG)["timing"]
    measure_on = timing_cfg["measure_on"]
    timing = timing_cfg if args.split in measure_on else None
    if timing and not power_state().get("on_ac", False) and not args.allow_battery:
        # K-22: bilgisayar şarjda değilse süre ölçülmez.
        sys.exit("Bilgisayar şarjda değil; süre ölçümü yapılmaz (K-22). Şarja takıp tekrar çalıştırın.")

    pairs = list_pairs(load_config(DATA_CONFIG)["root"], args.split)
    ts, hw = timestamp(), hardware_info()
    print(f"Bölüm: {args.split} ({len(pairs)} eş) | CPU: {hw['cpu']} | "
          f"{hw['logical_cores']} mantıksal çekirdek | RAM: {hw['ram_gb']} GB")
    print(f"Süre: {timing['warmup_runs']} ısınma + görüntü başına {timing['repeats']} tekrarın medyanı"
          if timing else f"Süre: ölçülmüyor (yalnızca {measure_on})")

    summaries = []
    for cfg_path in configs:
        summary = evaluate_method(cfg_path, pairs, ts, args.split, hw, timing, measure_on)
        print(f"  {summary['method']}: {summary['run_dir']}")
        summaries.append(summary)
    ref = reference_niqe(pairs, ts, args.split)
    print()
    print_table(summaries)
    print(f"Referans (normal ışık) NIQE: {ref['mean']['niqe']:.3f}")


if __name__ == "__main__":
    main()
