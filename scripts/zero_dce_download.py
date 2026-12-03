"""Zero-DCE hazır ağırlıklarını (Epoch99.pth) sabit commit'ten indirir ve SHA-256 doğrular.

Kaynak bilgileri (repo, sabit commit kimliği, dosya yolu, beklenen SHA-256) ve hedef yol
configs/zero_dce.yaml dosyasından okunur (K-31, K-34). İndirme yalnızca standart
kütüphane `urllib.request` ile yapılır; ağırlık dosyaları git'e girmez (.gitignore).

Kullanım:
    python scripts/zero_dce_download.py           # indir (yoksa/bozuksa) ve doğrula
    python scripts/zero_dce_download.py --verify  # indirmeden yalnızca SHA-256 doğrula
    python scripts/zero_dce_download.py --force   # dosya varsa bile yeniden indir
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.utils import load_config, resolve, setup_console  # noqa: E402

DEFAULT_CONFIG = "configs/zero_dce.yaml"
RAW_GITHUB_TEMPLATE = "https://raw.githubusercontent.com/{repo}/{commit}/{path}"
SHA1_HEX_RE = re.compile(r"^[0-9a-fA-F]{40}$")
CHUNK_SIZE = 64 * 1024
REQUEST_TIMEOUT_S = 60


class DownloadError(RuntimeError):
    """Ağırlık indirme veya SHA-256 doğrulama aşamasında oluşan hata."""


def sha256_file(path: Path) -> str:
    """Dosyanın SHA-256 özetini küçük harfli onaltılık dizge olarak hesaplar."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest().lower()


def build_raw_url(download_cfg: dict) -> str:
    """Config'teki repo, sabit commit kimliği ve yoldan ham GitHub URL'si oluşturur."""
    commit = str(download_cfg["commit"]).strip()
    if not SHA1_HEX_RE.match(commit):
        raise DownloadError(
            f"Commit kimliği 40 haneli sabit SHA-1 olmalı (dal adı kabul edilmez, K-31): {commit!r}"
        )
    repo = str(download_cfg["repo"]).strip().strip("/")
    remote_path = str(download_cfg["path"]).strip().lstrip("/")
    return RAW_GITHUB_TEMPLATE.format(repo=repo, commit=commit, path=remote_path)


def verify_weights(dest: Path, expected_sha256: str) -> str:
    """Mevcut ağırlık dosyasının SHA-256 özetini beklenen değerle karşılaştırır."""
    if not dest.is_file():
        raise DownloadError(f"Ağırlık dosyası bulunamadı: {dest}")
    actual = sha256_file(dest)
    expected = expected_sha256.strip().lower()
    if actual != expected:
        raise DownloadError(
            f"SHA-256 uyuşmazlığı ({dest}):\n  beklenen: {expected}\n  bulunan : {actual}"
        )
    return actual


def download_weights(url: str, dest: Path, expected_sha256: str) -> str:
    """Ağırlık dosyasını geçici dosyaya indirir, SHA-256 doğrular ve hedefe taşır."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "zero-dce-downloader/1.0"})

    print(f"İndiriliyor: {url}")
    print(f"Hedef     : {dest}")
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_S) as resp, open(tmp_path, "wb") as out:
            while True:
                chunk = resp.read(CHUNK_SIZE)
                if not chunk:
                    break
                out.write(chunk)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        tmp_path.unlink(missing_ok=True)
        raise DownloadError(f"İndirme başarısız: {type(exc).__name__}: {exc}") from exc

    try:
        actual = verify_weights(tmp_path, expected_sha256)
    except DownloadError:
        tmp_path.unlink(missing_ok=True)
        raise

    tmp_path.replace(dest)
    return actual


def main() -> int:
    """Config'i okur, ağırlıkları indirir/doğrular ve sonucu yazdırır."""
    setup_console()
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="Zero-DCE config yolu")
    parser.add_argument("--verify", action="store_true", help="indirmeden yalnızca SHA-256 doğrula")
    parser.add_argument("--force", action="store_true", help="dosya varsa bile yeniden indir")
    args = parser.parse_args()

    try:
        cfg = load_config(args.config)
        dest = resolve(cfg["params"]["weights"])
        dl_cfg = cfg["download"]
        expected_sha256 = str(dl_cfg["sha256"]).strip().lower()
        url = build_raw_url(dl_cfg)

        if args.verify:
            actual = verify_weights(dest, expected_sha256)
            print(f"Doğrulandı: {dest} (SHA-256: {actual})")
            return 0

        if not args.force and dest.is_file():
            try:
                actual = verify_weights(dest, expected_sha256)
                print(f"Ağırlık dosyası zaten var ve doğrulandı: {dest}")
                print(f"SHA-256: {actual}")
                return 0
            except DownloadError as exc:
                print(f"Uyarı: mevcut dosya doğrulanamadı, yeniden indiriliyor ({exc})")

        actual = download_weights(url, dest, expected_sha256)
        print(f"Tamam: {dest} indirildi ve doğrulandı ({dest.stat().st_size} bayt).")
        print(f"SHA-256: {actual}")
        return 0
    except (DownloadError, KeyError, OSError) as exc:
        print(f"\nHATA: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
