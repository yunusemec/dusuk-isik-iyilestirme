"""Zero-DCE ağ mimarisi (enhance_net_nopool).

Kaynak:
    Guo vd., "Zero-Reference Deep Curve Estimation for Low-Light Image Enhancement",
    CVPR 2020.
    Resmî depo : https://github.com/Li-Chongyi/Zero-DCE
    Dosya      : Zero-DCE_code/model.py
    Commit     : e0f4adc54d0f23348c4a9b84acc08fe8778d5bfd

Kullanım koşulu (K-31):
    Resmî depo kodu ve hazır ağırlıkları YALNIZCA TİCARİ OLMAYAN KULLANIM içindir
    (Non-Commercial Use Only).

Ders bağlantısı (K-31, Ders 3 — Nokta İşlemleri):
    Zero-DCE, her pikselin yeni parlaklık değerini yalnızca kendi yoğunluğu x ∈ [0, 1]
    ve piksel başına tahmin edilen eğri parametresi α ∈ [-1, 1] ile hesaplar:

        LE(x) = x + α · x · (1 - x)

    Bu işlem her piksele bağımsız uygulanan, öğrenilmiş bir nokta işlemidir (Ders 3).
    Görüntüye bu eğri N = 8 kez yinelemeli uygulanarak yüksek dereceli dinamik aralık
    düzeltmesi elde edilir:

        LE_n(x) = LE_{n-1}(x) + α_n · LE_{n-1}(x) · (1 - LE_{n-1}(x))

    Özellikler:
    - x = 0 iken LE(0) = 0 (tamamen siyah pikseller sabit kalır).
    - x = 1 iken LE(1) = 1 (doymuş beyaz pikseller sabit kalır).
    - α ∈ [-1, 1] iken eğri [0, 1] aralığında tekdüze artandır ve taşma yapmaz.

    Resmî PyTorch gerçekleştiriminde ağın son tanh katmanı r = -α ∈ [-1, 1] çıktısı
    verir ve eğri `x + r * (x^2 - x) = x + (-r) * x * (1 - x)` biçiminde uygulanır.
    Hazır Epoch99.pth ağırlıklarıyla birebir uyumluluk için bu işaret düzeni ve
    katman adları aynen korunmuştur.
"""
from __future__ import annotations

import torch
import torch.nn as nn


class enhance_net_nopool(nn.Module):
    """Havuzlamasız 7 katmanlı simetrik evrişimli Zero-DCE eğri tahmin ağı (DCE-Net).

    Giriş olarak [0, 1] aralığında RGB tensörü (B, 3, H, W) alır; 8 yineleme için
    toplam 24 kanallı (8 × 3) eğri parametre haritası üretip yinelemeli eğriyi uygular.
    """

    def __init__(self, in_channels: int = 3, number_f: int = 32, n_iterations: int = 8) -> None:
        """Ağ katmanlarını hazır Epoch99.pth ağırlıklarıyla uyumlu adlarla kurar."""
        super().__init__()
        self.in_channels = in_channels
        self.n_iterations = n_iterations
        self.relu = nn.ReLU(inplace=True)

        # İlk 4 katman özellikleri çıkarır; sonraki 3 katman simetrik atlama bağlantılarıyla
        # (skip connections) birleştirerek her yineleme ve kanal için eğri haritalarını üretir.
        self.e_conv1 = nn.Conv2d(in_channels, number_f, 3, 1, 1, bias=True)
        self.e_conv2 = nn.Conv2d(number_f, number_f, 3, 1, 1, bias=True)
        self.e_conv3 = nn.Conv2d(number_f, number_f, 3, 1, 1, bias=True)
        self.e_conv4 = nn.Conv2d(number_f, number_f, 3, 1, 1, bias=True)
        self.e_conv5 = nn.Conv2d(number_f * 2, number_f, 3, 1, 1, bias=True)
        self.e_conv6 = nn.Conv2d(number_f * 2, number_f, 3, 1, 1, bias=True)
        self.e_conv7 = nn.Conv2d(number_f * 2, in_channels * n_iterations, 3, 1, 1, bias=True)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Eğri haritalarını tahmin eder ve 8 yinelemeli nokta işlemini uygular.

        Döndürür:
            (enhance_image_1, enhance_image, r):
                enhance_image_1: yarı yinelemedeki (4. adım) ara çıktı.
                enhance_image: 8. yineleme sonundaki nihai iyileştirilmiş görüntü.
                r: tüm yinelemelerin birleştirilmiş eğri parametre haritaları (B, 24, H, W).
        """
        x1 = self.relu(self.e_conv1(x))
        x2 = self.relu(self.e_conv2(x1))
        x3 = self.relu(self.e_conv3(x2))
        x4 = self.relu(self.e_conv4(x3))

        x5 = self.relu(self.e_conv5(torch.cat([x3, x4], dim=1)))
        x6 = self.relu(self.e_conv6(torch.cat([x2, x5], dim=1)))

        # tanh çıkışı r ∈ [-1, 1]; eğri denklemindeki α = -r parametresine karşılık gelir.
        x_r = torch.tanh(self.e_conv7(torch.cat([x1, x6], dim=1)))
        curves = torch.split(x_r, self.in_channels, dim=1)

        mid_step = self.n_iterations // 2
        enhance_image_1 = x
        for step, r_i in enumerate(curves, start=1):
            # Piksel başına yinelemeli eğri: LE(x) = x + αx(1 - x) = x + r(x^2 - x)
            x = x + r_i * (torch.pow(x, 2) - x)
            if step == mid_step:
                enhance_image_1 = x

        enhance_image = x
        return enhance_image_1, enhance_image, x_r
