"""LOL veri setini resmi kaynaktan indirir, data/LOL altına açar ve doğrular.

Kaynak: https://daooshee.github.io/BMVC2018website/ -> "LOw Light paired dataset (LOL)",
Google Drive bağlantısı (dosya kimliği configs/data.yaml içinde).

Beklenen sonuç:
    data/LOL/our485/{low,high}   485 eş
    data/LOL/eval15/{low,high}    15 eş
    tüm görüntüler 400x600 (yükseklik x genişlik)

İndirme başarısız olursa ya da arşivdeki klasör yapısı beklenenden farklıysa betik
data/LOL'a hiçbir şey taşımadan durur ve sıfırdan farklı çıkış koduyla biter.

Kullanım:
    python scripts/download_lol.py            # indir + aç + doğrula
    python scripts/download_lol.py --verify   # yalnızca mevcut data/LOL'u doğrula
"""
from __future__ import annotations

import argparse
import shutil
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data import list_pairs, read_image  # noqa: E402
from src.utils import load_config, resolve, setup_console  # noqa: E402

DATA_CONFIG = "configs/data.yaml"
DOWNLOAD_DIR = "data/_download"   # zip ve geçici açma klasörü (git'e girmez)
ZIP_NAME = "LOLdataset.zip"


class DatasetError(RuntimeError):
    """İndirme, açma ya da doğrulama adımında beklenmeyen durum."""


def download_zip(gdrive_id: str, zip_path: Path) -> None:
    """Google Drive'dan zip'i gdown ile indirir.

    Geçerli bir zip zaten varsa yeniden indirmez; yarıda kesilmiş bir indirme
    (<zip adı>*.part) varsa resume=True ile kaldığı bayttan sürdürür.
    """
    if zip_path.exists() and zipfile.is_zipfile(zip_path):
        print(f"Zip zaten var, yeniden indirilmiyor: {zip_path}")
        return
    import gdown

    zip_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"İndiriliyor: Google Drive id={gdrive_id} -> {zip_path}")
    try:
        out = gdown.download(id=gdrive_id, output=str(zip_path), quiet=False, resume=True)
    except Exception as e:  # gdown ağ/izin/kota hatalarında farklı istisnalar fırlatabiliyor
        raise DatasetError(f"İndirme başarısız: {type(e).__name__}: {e}") from e
    if out is None or not zip_path.exists():
        raise DatasetError("İndirme başarısız: gdown dosya döndürmedi.")
    if not zipfile.is_zipfile(zip_path):
        # Drive kota/izin sorunu olduğunda zip yerine bir HTML sayfası inebiliyor.
        raise DatasetError(f"İnen dosya geçerli bir zip değil ({zip_path.stat().st_size} bayt). "
                           "Drive kota ya da izin sayfası inmiş olabilir.")


def extract_zip(zip_path: Path, dest: Path) -> None:
    """Zip'i boş bir geçici klasöre açar (önceki yarım açma varsa silinir)."""
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    print(f"Açılıyor: {zip_path.name} -> {dest}")
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(dest)  # zipfile mutlak yolları ve '..' bileşenlerini temizler


def tree(root: Path, depth: int = 3) -> str:
    """Bilgilendirme için klasör ağacının ilk birkaç düzeyini (dosya sayılarıyla) yazar."""
    lines = []
    for d in sorted(p for p in root.rglob("*") if p.is_dir()):
        rel = d.relative_to(root)
        if len(rel.parts) <= depth:
            n_files = sum(1 for f in d.iterdir() if f.is_file())
            lines.append(f"  {rel.as_posix()}/  ({n_files} dosya)")
    return "\n".join(lines) or "  (boş)"


def locate_splits(extracted: Path, splits: list[str]) -> dict[str, Path]:
    """Açılan arşivde her bölüm için tek bir <bölüm>/{low,high} klasörü bulur.

    Arşivin üstünde bir sarmalayıcı klasör (ör. LOLdataset/) olabilir; bölümler adla aranır.
    Bir bölüm bulunamazsa, birden fazla bulunursa ya da low/high içermezse hata verir.
    """
    found = {}
    for split in splits:
        candidates = [d for d in extracted.rglob(split)
                      if d.is_dir() and "__MACOSX" not in d.parts]
        valid = [d for d in candidates if (d / "low").is_dir() and (d / "high").is_dir()]
        if len(valid) != 1:
            raise DatasetError(
                f"Beklenen '{split}/{{low,high}}' yapısı bulunamadı "
                f"({len(candidates)} aday, {len(valid)} geçerli). Arşivin içeriği:\n{tree(extracted)}")
        found[split] = valid[0]
    return found


def install_splits(found: dict[str, Path], root: Path) -> None:
    """Bulunan bölüm klasörlerini data/LOL/<bölüm> konumuna taşır."""
    root.mkdir(parents=True, exist_ok=True)
    for split, src in found.items():
        dst = root / split
        if dst.exists():
            raise DatasetError(f"Hedef zaten var, üzerine yazılmıyor: {dst}")
        shutil.move(str(src), str(dst))
        print(f"Taşındı: {split} -> {dst}")


def verify(root: Path, expected_pairs: dict[str, int], image_size: list[int]) -> None:
    """Her bölümde eş sayısını, ad eşleşmesini ve tüm görüntülerin boyutunu denetler."""
    h, w = image_size
    problems = []
    for split, n_expected in expected_pairs.items():
        pairs = list_pairs(root, split)  # ad eşleşmesi tutmazsa burada hata verir
        if len(pairs) != n_expected:
            problems.append(f"{split}: {len(pairs)} eş bulundu, beklenen {n_expected}")
        bad_sizes = []
        for pair in pairs:
            for path in (pair.low_path, pair.high_path):
                shape = read_image(path).shape
                if shape != (h, w, 3):
                    bad_sizes.append(f"{path.parent.name}/{path.name}: {shape}")
        if bad_sizes:
            problems.append(f"{split}: {len(bad_sizes)} görüntü {h}x{w}x3 değil, ör. {bad_sizes[:5]}")
        print(f"  {split}: {len(pairs)} eş (beklenen {n_expected}), "
              f"{2 * len(pairs) - len(bad_sizes)}/{2 * len(pairs)} görüntü {h}x{w}")
    if problems:
        raise DatasetError("Doğrulama başarısız:\n  " + "\n  ".join(problems))


def main() -> int:
    """İndir -> aç -> yapıyı bul -> data/LOL'a taşı -> doğrula."""
    setup_console()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--verify", action="store_true", help="indirmeden yalnızca doğrula")
    args = parser.parse_args()

    cfg = load_config(DATA_CONFIG)
    root = resolve(cfg["root"])
    expected, size = cfg["expected_pairs"], cfg["image_size"]
    try:
        if args.verify or root.exists():
            if not args.verify:
                print(f"{root} zaten var; indirme atlanıyor, yalnızca doğrulanıyor.")
        else:
            download_dir = resolve(DOWNLOAD_DIR)
            zip_path = download_dir / ZIP_NAME
            extracted = download_dir / "extracted"
            download_zip(cfg["gdrive_id"], zip_path)
            extract_zip(zip_path, extracted)
            install_splits(locate_splits(extracted, list(expected)), root)
            leftovers = [p.relative_to(extracted).as_posix() for p in extracted.rglob("*") if p.is_file()]
            if leftovers:
                print(f"Arşivde bölümler dışında kalan {len(leftovers)} dosya atlandı: {leftovers[:10]}")
            shutil.rmtree(extracted)
        print("Doğrulanıyor:")
        verify(root, expected, size)
    except (DatasetError, OSError, ValueError) as e:  # list_pairs/read_image hataları da dahil
        print(f"\nHATA: {e}", file=sys.stderr)
        return 1
    print("Tamam: LOL veri seti hazır ve doğrulandı.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
