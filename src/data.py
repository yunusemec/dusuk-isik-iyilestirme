"""LOL veri seti yükleyicisi: düşük/normal ışık eşlerini dosya adına göre eşleştirir.

Klasör düzeni: <root>/<bölüm>/low/<ad>.png ve <root>/<bölüm>/high/<ad>.png
(bölüm: our485 ya da eval15). Aynı adı taşıyan iki dosya bir eş oluşturur.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterator, NamedTuple

import cv2
import numpy as np

from src.utils import resolve

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp"}


class Pair(NamedTuple):
    """Bir düşük/normal ışık eşinin adı ve dosya yolları."""
    name: str
    low_path: Path
    high_path: Path


def read_image(path: str | Path) -> np.ndarray:
    """Görüntüyü uint8 BGR olarak okur.

    cv2.imread Windows'ta ASCII olmayan yollarda başarısız olabildiği için dosya
    önce bayt olarak okunur, sonra cv2.imdecode ile çözülür.
    """
    img = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise IOError(f"Görüntü okunamadı: {path}")
    return img


def write_image(path: str | Path, img_bgr: np.ndarray) -> None:
    """BGR görüntüyü uzantısına göre kodlayıp yazar (read_image ile aynı nedenle imencode)."""
    path = Path(path)
    ok, buf = cv2.imencode(path.suffix, img_bgr)
    if not ok:
        raise IOError(f"Görüntü kodlanamadı: {path}")
    buf.tofile(str(path))


def _sort_key(name: str) -> tuple:
    """Sayısal adları sayı olarak sıralar (1, 22, 111; metin sırasıyla 1, 111, 22 olurdu)."""
    stem = Path(name).stem
    return (0, int(stem), name) if stem.isdigit() else (1, 0, name)


def _image_files(folder: Path) -> dict[str, Path]:
    """Klasördeki görüntü dosyalarını {dosya adı: yol} olarak döndürür."""
    if not folder.is_dir():
        raise FileNotFoundError(f"Klasör yok: {folder} (önce scripts/download_lol.py çalıştırın)")
    return {p.name: p for p in folder.iterdir() if p.suffix.lower() in IMAGE_EXTS}


def list_pairs(root: str | Path, split: str = "eval15") -> list[Pair]:
    """<root>/<split>/{low,high} altındaki aynı adlı dosyaları eşleyip sıralı liste döndürür.

    Eşi olmayan dosya varsa hata verir: sessizce atlamak, yöntemlerin farklı
    görüntü kümelerinde ölçülmesine yol açabilir.
    """
    split_dir = resolve(root) / split
    low = _image_files(split_dir / "low")
    high = _image_files(split_dir / "high")
    if low.keys() != high.keys():
        only_low = sorted(low.keys() - high.keys())
        only_high = sorted(high.keys() - low.keys())
        raise ValueError(f"{split_dir}: eşleşmeyen dosyalar var. "
                         f"Yalnızca low'da: {only_low}; yalnızca high'da: {only_high}")
    return [Pair(n, low[n], high[n]) for n in sorted(low, key=_sort_key)]


def load_pairs(root: str | Path, split: str = "eval15") -> Iterator[tuple[str, np.ndarray, np.ndarray]]:
    """Eşleri sırayla (ad, düşük_bgr, normal_bgr) olarak okur; hepsini birden bellekte tutmaz."""
    for pair in list_pairs(root, split):
        yield pair.name, read_image(pair.low_path), read_image(pair.high_path)
