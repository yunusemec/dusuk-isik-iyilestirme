# Düşük Işıklı Görüntülerin İyileştirilmesi

![testler](https://github.com/yunusemec/dusuk-isik-iyilestirme/actions/workflows/tests.yml/badge.svg)

YMH463 Sayısal Görüntü İşleme dönem projesi: gama düzeltme, histogram eşitleme (HE), CLAHE,
Retinex (SSR/MSR) ve Zero-DCE'nin LOL veri setinde aynı protokolle karşılaştırılması.
Bütün tasarım kararları `kararlar.md`'de.

## Kurulum
```
python -m pip install -r requirements.txt   # torch ve pyiqa için dosyadaki notlara bakın
python scripts/download_lol.py
python scripts/zero_dce_download.py
```

## Arayüz
```
python app/server.py
```
Tarayıcıda http://127.0.0.1:8000 açılır. Karanlık bir imge yükleyin (isteğe bağlı olarak
normal ışıklı referansıyla) ya da soldan bir LOL eval15 örneği seçin; seçilen yöntemlerin
sonuçları öncesi/sonrası kaydırıcısı, PSNR/SSIM/NIQE, süre ve parlaklık histogramıyla gelir.
Parametreler `configs/` altındaki, our485'te seçilmiş değerlerdir (K-51).

Kurulum yapmadan: [Codespaces'te çalıştır](https://codespaces.new/yunusemec/dusuk-isik-iyilestirme/tree/dev) (gerçek arayüz) ya da
[önceden hesaplanmış örnekler](https://yunusemec.github.io/dusuk-isik-iyilestirme/) (sunucusuz, K-56).

## Yöntemler adım adım
`notebooks/yontemler_adim_adim.ipynb`: gama, HE, CLAHE, SSR/MSR, Zero-DCE'nin eğrisi, süzgeç ve PSNR;
her biri önce 5x5 elle örnek, sonra iç içe `for` döngüsü, sonra NumPy ile ve hız karşılaştırmasıyla.
Colab'da da tek başına çalışır (veri seti yoksa örnek fotoğrafı yapay olarak karartır).

## Deneyler
```
python scripts/grid_search.py configs/gamma.yaml        # our485'te parametre seçimi
python scripts/evaluate.py configs/gamma.yaml           # eval15 nihai ölçüm
python scripts/make_tables.py <tarih-saat>              # rapor tabloları
python scripts/plot_methods.py <tarih-saat>             # görsel karşılaştırma
python scripts/analyze.py <tarih-saat>                  # kalite-hız, dağılım, Wilcoxon, histogram
python -m pytest -q
```

## Rapor
`rapor/makale.docx`, hocanın örnek rapor şablonundan üretilir (K-55). Metin, tablolar, denklemler ve
kaynakça `rapor/icerik.py`'dedir; atıf, şekil, tablo ve denklem numaralarını betik verir.
```
python rapor/sekil_akis.py                              # Şekil 1: işlem akışı şeması
python rapor/docx_olustur.py --sablon ../gorevler/ornek_rapor_hoca.docx --cikti rapor/makale.docx
```
