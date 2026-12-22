#!/usr/bin/env bash
# Codespaces kurulumu: CPU torch, bağımlılıklar, Zero-DCE ağırlıkları, LOL eval15 örnekleri.
set -euo pipefail
cd "$(dirname "$0")/.."

# opencv-python libGL ve glib ister
if ! ldconfig -p | grep -q libGL.so.1 || ! ldconfig -p | grep -q libgthread-2.0.so.0; then
  sudo apt-get update && sudo apt-get install -y libgl1 libglib2.0-0
fi

# torch CPU tekerleğinden, pyiqa bağımlılıksız kurulur (requirements.txt'teki notlar)
grep -vE '^(torch|pyiqa)==' requirements.txt > /tmp/req.txt
python -m pip install -r /tmp/req.txt
python -m pip install torch==2.14.1 torchvision --index-url https://download.pytorch.org/whl/cpu
python -m pip install --no-deps pyiqa==0.1.17
python -m pip install addict einops timm huggingface_hub safetensors future facexlib filterpy ftfy regex tqdm pandas

# Hazır ağırlık resmî depodan (SHA-256 doğrulamalı); our485 ağırlığı bu klasörden
python scripts/zero_dce_download.py
cp -n .devcontainer/our485_retrain.pth weights/zero_dce/ || true

# eval15 örnekleri Google Drive'dan; Drive kotası dolarsa arayüz yine çalışır, yalnızca örnek listesi boş kalır
python scripts/download_lol.py || echo "UYARI: LOL indirilemedi. Sonra yeniden deneyin: python scripts/download_lol.py"
rm -rf data/_download

echo "Kurulum bitti."
