"""Zero-DCE referanssız kayıp fonksiyonları (L_spa, L_exp, L_color, L_TV).

Kaynak:
    Guo vd., "Zero-Reference Deep Curve Estimation for Low-Light Image Enhancement",
    CVPR 2020.
    Resmî depo : https://github.com/Li-Chongyi/Zero-DCE
    Dosya      : Zero-DCE_code/Myloss.py
    Commit     : e0f4adc54d0f23348c4a9b84acc08fe8778d5bfd

Kullanım koşulu (K-31):
    Resmî depo kodu YALNIZCA TİCARİ OLMAYAN KULLANIM içindir (Non-Commercial Use Only).

Not:
    Resmî Myloss.py içindeki sabit `.cuda()` çağrıları kaldırılarak tüm kayıp sınıfları
    cihazdan bağımsız (CPU/CUDA otomatik, K-09) hâle getirilmiştir; matematiksel formüller
    resmî gerçekleştirimle birebir aynıdır.
"""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


class L_color(nn.Module):
    """Renk Sabitliği Kaybı (Color Constancy Loss).

    Neyi cezalandırır:
        Gri Dünya (Gray-World) hipotezine dayanarak iyileştirilmiş görüntüdeki R, G ve B
        kanallarının küresel ortalamaları arasındaki farkları cezalandırır. Böylece
        iyileştirme sırasında ortaya çıkabilecek baskın renk kaymalarını (color cast)
        sınırlar.
    """

    def __init__(self, eps: float = 1e-12) -> None:
        super().__init__()
        self.eps = float(eps)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Giriş RGB tensörü (B, 3, H, W) için görüntü başına renk sapma kaybını döndürür."""
        mean_rgb = torch.mean(x, dim=(2, 3), keepdim=True)
        mr, mg, mb = torch.split(mean_rgb, 1, dim=1)
        d_rg = torch.pow(mr - mg, 2)
        d_rb = torch.pow(mr - mb, 2)
        d_gb = torch.pow(mb - mg, 2)
        # Resmî Myloss.py formülü; eps > 0 nötr gri görüntülerde sqrt(0) gradyan taşmasını önler.
        return torch.pow(torch.pow(d_rg, 2) + torch.pow(d_rb, 2) + torch.pow(d_gb, 2) + self.eps, 0.5)


class L_spa(nn.Module):
    """Uzamsal Tutarlılık Kaybı (Spatial Consistency Loss).

    Neyi cezalandırır:
        Giriş (düşük ışıklı) ve iyileştirilmiş görüntülerin ortalama havuzlanmış
        (varsayılan 4×4) yerel parlaklık haritalarında dört komşu yön (sol, sağ, yukarı,
        aşağı) arasındaki farkların değişmesini cezalandırır. Böylece yerel kontrast
        ilişkileri ve yapısal ayrıntılar korunur.
    """

    def __init__(self, pool_size: int = 4) -> None:
        super().__init__()
        kernel_left = torch.tensor([[[[0.0, 0.0, 0.0], [-1.0, 1.0, 0.0], [0.0, 0.0, 0.0]]]])
        kernel_right = torch.tensor([[[[0.0, 0.0, 0.0], [0.0, 1.0, -1.0], [0.0, 0.0, 0.0]]]])
        kernel_up = torch.tensor([[[[0.0, -1.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 0.0]]]])
        kernel_down = torch.tensor([[[[0.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, -1.0, 0.0]]]])
        self.register_buffer("weight_left", kernel_left)
        self.register_buffer("weight_right", kernel_right)
        self.register_buffer("weight_up", kernel_up)
        self.register_buffer("weight_down", kernel_down)
        self.pool = nn.AvgPool2d(pool_size)

    def forward(self, org: torch.Tensor, enhance: torch.Tensor) -> torch.Tensor:
        """İki RGB tensörü (B, 3, H, W) arasında piksel-bölge düzeyinde uzamsal fark kaybı."""
        org_pool = self.pool(torch.mean(org, dim=1, keepdim=True))
        enhance_pool = self.pool(torch.mean(enhance, dim=1, keepdim=True))

        w_left = self.weight_left.to(device=org.device, dtype=org.dtype)
        w_right = self.weight_right.to(device=org.device, dtype=org.dtype)
        w_up = self.weight_up.to(device=org.device, dtype=org.dtype)
        w_down = self.weight_down.to(device=org.device, dtype=org.dtype)

        d_org_left = F.conv2d(org_pool, w_left, padding=1)
        d_org_right = F.conv2d(org_pool, w_right, padding=1)
        d_org_up = F.conv2d(org_pool, w_up, padding=1)
        d_org_down = F.conv2d(org_pool, w_down, padding=1)

        d_enh_left = F.conv2d(enhance_pool, w_left, padding=1)
        d_enh_right = F.conv2d(enhance_pool, w_right, padding=1)
        d_enh_up = F.conv2d(enhance_pool, w_up, padding=1)
        d_enh_down = F.conv2d(enhance_pool, w_down, padding=1)

        d_left = torch.pow(d_org_left - d_enh_left, 2)
        d_right = torch.pow(d_org_right - d_enh_right, 2)
        d_up = torch.pow(d_org_up - d_enh_up, 2)
        d_down = torch.pow(d_org_down - d_enh_down, 2)
        return d_left + d_right + d_up + d_down


class L_exp(nn.Module):
    """Pozlama Kontrol Kaybı (Exposure Control Loss).

    Neyi cezalandırır:
        İyileştirilmiş görüntüyü örtüşmeyen `patch_size × patch_size` (resmî 16×16)
        yamalara böler ve her yamanın ortalama parlaklık değerinin önceden belirlenmiş
        iyi pozlama düzeyinden (`mean_val`, resmî E = 0.6) sapmasını karesel olarak
        cezalandırır. Hem karanlık kalmayı (az pozlama) hem de beyaza patlamayı
        (aşırı pozlama) engeller.
    """

    def __init__(self, patch_size: int = 16, mean_val: float = 0.6) -> None:
        super().__init__()
        self.pool = nn.AvgPool2d(patch_size)
        self.mean_val = float(mean_val)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Giriş RGB tensörü (B, 3, H, W) için skaler pozlama kaybını döndürür."""
        gray = torch.mean(x, dim=1, keepdim=True)
        mean = self.pool(gray)
        return torch.mean(torch.pow(mean - self.mean_val, 2))


class L_TV(nn.Module):
    """Aydınlanma Düzgünlüğü Kaybı (Illumination Smoothness / Total Variation Loss).

    Neyi cezalandırır:
        Ağın tahmin ettiği eğri parametre haritası `A` (B, 24, H, W) üzerindeki yatay
        ve dikey komşu piksel farklarının karesel toplamını cezalandırır. Komşu piksellere
        uygulanan eğri katsayılarının ani sıçramalar yapmasını önleyerek uzamsal düzgünlük
        ve tekdüze geçişler sağlar.
    """

    def __init__(self, tv_loss_weight: float = 1.0) -> None:
        super().__init__()
        self.tv_loss_weight = float(tv_loss_weight)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Eğri parametre haritası (B, C, H, W) için skaler TV kaybını döndürür."""
        batch_size, _, h_x, w_x = x.shape
        count_h = (h_x - 1) * w_x
        count_w = h_x * (w_x - 1)
        h_tv = torch.pow(x[:, :, 1:, :] - x[:, :, : h_x - 1, :], 2).sum()
        w_tv = torch.pow(x[:, :, :, 1:] - x[:, :, :, : w_x - 1], 2).sum()
        return self.tv_loss_weight * 2.0 * (h_tv / count_h + w_tv / count_w) / batch_size


__all__ = ["L_color", "L_spa", "L_exp", "L_TV"]
