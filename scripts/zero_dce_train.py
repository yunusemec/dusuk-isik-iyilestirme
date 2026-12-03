"""Zero-DCE yeniden eğitim betiği: our485 düşük ışıklı görüntüleriyle sıfırdan eğitim.

Kaynak:
    Guo vd., "Zero-Reference Deep Curve Estimation for Low-Light Image Enhancement",
    CVPR 2020.
    Resmî depo : https://github.com/Li-Chongyi/Zero-DCE
    Dosyalar   : Zero-DCE_code/lowlight_train.py, Zero-DCE_code/dataloader.py
    Commit     : e0f4adc54d0f23348c4a9b84acc08fe8778d5bfd

Kullanım koşulu (K-31):
    Resmî depo kodu YALNIZCA TİCARİ OLMAYAN KULLANIM içindir (Non-Commercial Use Only).

Protokol kısıtları (K-14, K-34, K-36, K-47):
    - Eğitim verisi YALNIZCA data/LOL/our485/low (normal ışıklı GT/high ve eval15 HİÇ
      kullanılmaz).
    - Ağırlıklar hazır Epoch99.pth'den başlatılmaz; resmî weights_init ile sıfırdan eğitilir.
    - Model seçimi için doğrulama yapılmaz; SON epoch'un ağırlıkları kaydedilir.
    - Bütün hiperparametreler configs/zero_dce_train.yaml dosyasından okunur.

Kullanım:
    python scripts/zero_dce_train.py
    python scripts/zero_dce_train.py --config configs/zero_dce_train.yaml
"""
from __future__ import annotations

import argparse
import csv
import functools
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from torch.utils.data import DataLoader, Dataset

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data import IMAGE_EXTS, _sort_key  # noqa: E402
from src.methods.zero_dce import resolve_device  # noqa: E402
from src.methods.zero_dce.losses import L_TV, L_color, L_exp, L_spa  # noqa: E402
from src.methods.zero_dce.model import enhance_net_nopool  # noqa: E402
from src.utils import hardware_info, load_config, resolve, setup_console  # noqa: E402

DEFAULT_CONFIG = "configs/zero_dce_train.yaml"
FORBIDDEN_PATH_PARTS = {"eval15", "high"}
CSV_FIELDS = ["epoch", "total_loss", "loss_tv", "loss_spa", "loss_col", "loss_exp", "epoch_time_s"]


def set_seed(seed: int) -> None:
    """Tekrarlanabilirlik için Python, NumPy ve PyTorch tohumlarını sabitler (K-36)."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)


def weights_init(module: nn.Module, init_std: float = 0.02) -> None:
    """Resmî Zero-DCE ağırlık ilklendirmesi (lowlight_train.py): Conv ~ N(0, 0.02)."""
    classname = module.__class__.__name__
    if "Conv" in classname:
        nn.init.normal_(module.weight.data, 0.0, init_std)
    elif "BatchNorm" in classname:
        nn.init.normal_(module.weight.data, 1.0, init_std)
        nn.init.constant_(module.bias.data, 0.0)


def list_lowlight_images(lowlight_dir: str | Path) -> list[Path]:
    """Yalnızca izin verilen düşük ışıklı eğitim klasöründeki görüntü yollarını döndürür.

    eval15 veya high/GT içeren herhangi bir yol K-14 ve K-47 gereği reddedilir.
    """
    folder = resolve(lowlight_dir)
    lower_parts = {part.lower() for part in folder.parts}
    forbidden = lower_parts & FORBIDDEN_PATH_PARTS
    if forbidden:
        raise ValueError(
            f"Yasaklı eğitim klasörü ({sorted(forbidden)}): {folder}. "
            "Yalnızca data/LOL/our485/low kullanılabilir (K-14, K-47)."
        )
    if not folder.is_dir():
        raise FileNotFoundError(f"Eğitim klasörü bulunamadı: {folder}")

    paths = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS]
    paths.sort(key=lambda p: _sort_key(p.name))
    if not paths:
        raise ValueError(f"Eğitim klasöründe desteklenen görüntü bulunamadı: {folder}")
    return paths


def _load_resized_rgb(path: Path, image_size: int) -> np.ndarray:
    """Görüntüyü RGB olarak okur ve LANCZOS (resmî ANTIALIAS) ile yeniden boyutlandırır."""
    with Image.open(path) as img:
        rgb = img.convert("RGB").resize((image_size, image_size), Image.Resampling.LANCZOS)
        return np.asarray(rgb, dtype=np.uint8)


class LowLightDataset(Dataset):
    """Yalnızca düşük ışıklı görüntüleri yükleyen referanssız PyTorch veri kümesi."""

    def __init__(self, image_paths: list[Path], image_size: int, cache_in_ram: bool = True) -> None:
        self.image_paths = image_paths
        self.image_size = int(image_size)
        self.cache_in_ram = bool(cache_in_ram)
        self._cache: list[np.ndarray] | None = (
            [_load_resized_rgb(p, self.image_size) for p in self.image_paths]
            if self.cache_in_ram
            else None
        )

    def __len__(self) -> int:
        return len(self.image_paths)

    def __getitem__(self, index: int) -> torch.Tensor:
        arr = self._cache[index] if self._cache is not None else _load_resized_rgb(
            self.image_paths[index], self.image_size
        )
        tensor = torch.from_numpy(arr.astype(np.float32) / 255.0)
        return tensor.permute(2, 0, 1)


def _sync_if_cuda(device: str) -> None:
    """CUDA zamanlaması öncesi GPU işlemlerinin tamamlanmasını bekler."""
    if device == "cuda" and torch.cuda.is_available():
        torch.cuda.synchronize()


def train_one_epoch(
    model: enhance_net_nopool,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    losses: dict[str, nn.Module],
    weights: dict[str, float],
    grad_clip_norm: float,
    device: str,
    micro_batch_size: int | None = None,
) -> dict[str, float]:
    """Tek bir eğitim epoch'unu çalıştırır ve örnek sayısına göre ağırlıklı ortalama kayıpları döndürür.

    `micro_batch_size < batch_size` verildiğinde gradyan biriktirme uygulanır; enhance_net_nopool'da
    BatchNorm olmadığı ve tüm kayıplar yığın üzerinde doğrusal ortalandığı için gradyanlar
    tam yığınla matematiksel olarak özdeştir, ancak 4 GB VRAM sınırına sığar.
    """
    model.train()
    sums = {"total_loss": 0.0, "loss_tv": 0.0, "loss_spa": 0.0, "loss_col": 0.0, "loss_exp": 0.0}
    total_samples = 0

    _sync_if_cuda(device)
    t0 = time.perf_counter()

    for img_lowlight in loader:
        batch_n = img_lowlight.size(0)
        chunk_size = batch_n if not micro_batch_size or micro_batch_size >= batch_n else micro_batch_size

        optimizer.zero_grad()
        for start in range(0, batch_n, chunk_size):
            chunk = img_lowlight[start : start + chunk_size].to(
                device, non_blocking=(device == "cuda")
            )
            chunk_n = chunk.size(0)
            scale = chunk_n / batch_n

            _, enhanced_image, curve_params = model(chunk)

            loss_tv = weights["tv"] * losses["tv"](curve_params)
            loss_spa = weights["spa"] * torch.mean(losses["spa"](enhanced_image, chunk))
            loss_col = weights["col"] * torch.mean(losses["col"](enhanced_image))
            loss_exp = weights["exp"] * torch.mean(losses["exp"](enhanced_image))
            loss = loss_tv + loss_spa + loss_col + loss_exp

            (loss * scale).backward()

            sums["total_loss"] += float(loss.item()) * chunk_n
            sums["loss_tv"] += float(loss_tv.item()) * chunk_n
            sums["loss_spa"] += float(loss_spa.item()) * chunk_n
            sums["loss_col"] += float(loss_col.item()) * chunk_n
            sums["loss_exp"] += float(loss_exp.item()) * chunk_n

        torch.nn.utils.clip_grad_norm_(model.parameters(), grad_clip_norm)
        optimizer.step()
        total_samples += batch_n

    _sync_if_cuda(device)
    elapsed = time.perf_counter() - t0
    return {k: v / total_samples for k, v in sums.items()} | {"epoch_time_s": elapsed}


def train(cfg_path: str | Path = DEFAULT_CONFIG, epochs_override: int | None = None) -> dict:
    """Zero-DCE ağını YAML ayarlarıyla our485/low üzerinde sıfırdan eğitir."""
    cfg = load_config(cfg_path)
    data_cfg = cfg["data"]
    model_cfg = cfg["model"]
    loss_cfg = cfg["loss"]
    train_cfg = cfg["training"]
    out_cfg = cfg["output"]

    seed = int(train_cfg["seed"])
    set_seed(seed)

    device = resolve_device(str(train_cfg["device"]))
    image_paths = list_lowlight_images(data_cfg["lowlight_dir"])
    dataset = LowLightDataset(
        image_paths,
        image_size=int(data_cfg["image_size"]),
        cache_in_ram=bool(data_cfg.get("cache_in_ram", True)),
    )

    gen = torch.Generator()
    gen.manual_seed(seed)
    loader = DataLoader(
        dataset,
        batch_size=int(train_cfg["batch_size"]),
        shuffle=True,
        num_workers=int(train_cfg["num_workers"]),
        pin_memory=(device == "cuda"),
        generator=gen,
    )

    # Sıfırdan başlatma (hazır Epoch99.pth KULLANILMAZ, K-47).
    model = enhance_net_nopool(
        in_channels=int(model_cfg["in_channels"]),
        number_f=int(model_cfg["number_f"]),
        n_iterations=int(model_cfg["n_iterations"]),
    ).to(device)
    model.apply(functools.partial(weights_init, init_std=float(model_cfg["init_std"])))

    losses: dict[str, nn.Module] = {
        "tv": L_TV().to(device),
        "spa": L_spa(pool_size=int(loss_cfg["spa_pool_size"])).to(device),
        "col": L_color(eps=float(loss_cfg["color_eps"])).to(device),
        "exp": L_exp(
            patch_size=int(loss_cfg["exp_patch_size"]),
            mean_val=float(loss_cfg["exp_mean_val"]),
        ).to(device),
    }
    loss_weights = {
        "tv": float(loss_cfg["weight_tv"]),
        "spa": float(loss_cfg["weight_spa"]),
        "col": float(loss_cfg["weight_col"]),
        "exp": float(loss_cfg["weight_exp"]),
    }

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=float(train_cfg["lr"]),
        weight_decay=float(train_cfg["weight_decay"]),
    )
    grad_clip_norm = float(train_cfg["grad_clip_norm"])
    batch_size = int(train_cfg["batch_size"])
    micro_batch_size = int(train_cfg.get("micro_batch_size", batch_size))

    requested_epochs = int(epochs_override if epochs_override is not None else train_cfg["epochs"])
    fallback_epochs = int(train_cfg["fallback_epochs"])
    max_total_s = float(train_cfg["max_total_hours"]) * 3600.0
    display_every = max(1, int(train_cfg.get("display_every_epoch", 10)))

    weights_path = resolve(out_cfg["weights_path"])
    log_dir = resolve(out_cfg["log_dir"])
    loss_csv = resolve(out_cfg["loss_csv"])
    weights_path.parent.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)

    gpu_name = torch.cuda.get_device_name(0) if device == "cuda" else None
    print(
        f"Zero-DCE eğitimi başlıyor | Görüntü: {len(dataset)} ({data_cfg['lowlight_dir']}) | "
        f"Boyut: {data_cfg['image_size']}×{data_cfg['image_size']} | "
        f"Cihaz: {device}{f' ({gpu_name})' if gpu_name else ''} | Seed: {seed}"
    )

    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()

    target_epochs = requested_epochs
    epochs_adjusted = False
    epoch1_time_s = 0.0
    history: list[dict[str, float]] = []
    train_start = time.perf_counter()

    with open(loss_csv, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        csv_file.flush()

        epoch = 1
        while epoch <= target_epochs:
            metrics = train_one_epoch(
                model,
                loader,
                optimizer,
                losses,
                loss_weights,
                grad_clip_norm,
                device,
                micro_batch_size=micro_batch_size,
            )
            row = {"epoch": epoch, **metrics}
            history.append(row)
            writer.writerow({
                "epoch": epoch,
                "total_loss": f"{metrics['total_loss']:.6f}",
                "loss_tv": f"{metrics['loss_tv']:.6f}",
                "loss_spa": f"{metrics['loss_spa']:.6f}",
                "loss_col": f"{metrics['loss_col']:.6f}",
                "loss_exp": f"{metrics['loss_exp']:.6f}",
                "epoch_time_s": f"{metrics['epoch_time_s']:.3f}",
            })
            csv_file.flush()

            if epoch == 1:
                epoch1_time_s = metrics["epoch_time_s"]
                est_total_s = epoch1_time_s * target_epochs
                print(
                    f"Epoch 1/{target_epochs} | kayıp={metrics['total_loss']:.5f} "
                    f"(TV={metrics['loss_tv']:.5f}, spa={metrics['loss_spa']:.5f}, "
                    f"col={metrics['loss_col']:.5f}, exp={metrics['loss_exp']:.5f}) | "
                    f"süre={epoch1_time_s:.2f} sn (kestirim: {est_total_s / 60.0:.1f} dk)"
                )
                if epochs_override is None and est_total_s > max_total_s and target_epochs > fallback_epochs:
                    target_epochs = fallback_epochs
                    epochs_adjusted = True
                    print(
                        f"Uyarı: {requested_epochs} epoch kestirimi ({est_total_s / 3600.0:.2f} saat) "
                        f"{train_cfg['max_total_hours']:.1f} saat sınırını aşıyor; "
                        f"epoch sayısı {target_epochs} olarak güncellendi."
                    )
            elif epoch % display_every == 0 or epoch == target_epochs:
                print(
                    f"Epoch {epoch}/{target_epochs} | kayıp={metrics['total_loss']:.5f} "
                    f"(TV={metrics['loss_tv']:.5f}, spa={metrics['loss_spa']:.5f}, "
                    f"col={metrics['loss_col']:.5f}, exp={metrics['loss_exp']:.5f}) | "
                    f"süre={metrics['epoch_time_s']:.2f} sn"
                )
            epoch += 1

    total_time_s = time.perf_counter() - train_start
    peak_vram_mb = (
        round(torch.cuda.max_memory_allocated() / (1024 ** 2), 1) if device == "cuda" else None
    )

    # Doğrulama seçimi yok: SON epoch ağırlıkları kaydedilir (K-14, K-47).
    cpu_state = {k: v.detach().cpu() for k, v in model.state_dict().items()}
    torch.save(cpu_state, weights_path)

    summary = {
        "config": str(cfg_path),
        "data_dir": str(data_cfg["lowlight_dir"]),
        "n_images": len(dataset),
        "image_size": int(data_cfg["image_size"]),
        "seed": seed,
        "device": device,
        "gpu": gpu_name,
        "peak_vram_mb": peak_vram_mb,
        "requested_epochs": requested_epochs,
        "completed_epochs": target_epochs,
        "epochs_adjusted": epochs_adjusted,
        "epoch1_time_s": round(epoch1_time_s, 3),
        "total_time_s": round(total_time_s, 3),
        "total_time_min": round(total_time_s / 60.0, 2),
        "initial_loss": history[0],
        "final_loss": history[-1],
        "weights_path": weights_path.relative_to(REPO_ROOT).as_posix(),
        "loss_csv": loss_csv.relative_to(REPO_ROOT).as_posix(),
        "hyperparameters": {
            "batch_size": batch_size,
            "micro_batch_size": micro_batch_size,
            "lr": float(train_cfg["lr"]),
            "weight_decay": float(train_cfg["weight_decay"]),
            "grad_clip_norm": grad_clip_norm,
            "loss_weights": loss_weights,
            "exp_patch_size": int(loss_cfg["exp_patch_size"]),
            "exp_mean_val": float(loss_cfg["exp_mean_val"]),
            "init_std": float(model_cfg["init_std"]),
        },
        "hardware": hardware_info(),
    }
    with open(log_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(
        f"Eğitim tamamlandı: {target_epochs} epoch, toplam {total_time_s:.1f} sn "
        f"({total_time_s / 60.0:.2f} dk). Ağırlıklar: {summary['weights_path']}"
    )
    return summary


def main() -> int:
    """Komut satırından Zero-DCE yeniden eğitimini başlatır."""
    setup_console()
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="Eğitim config YAML yolu")
    parser.add_argument(
        "--epochs",
        type=int,
        default=None,
        help="İsteğe bağlı epoch sayısı geçersiz kılma (varsayılan config'teki değer)",
    )
    args = parser.parse_args()
    train(args.config, epochs_override=args.epochs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
