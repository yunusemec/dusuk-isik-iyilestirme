# Düşük Işıklı Görüntülerin İyileştirilmesi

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

## Deneyler
```
python scripts/grid_search.py configs/gamma.yaml        # our485'te parametre seçimi
python scripts/evaluate.py configs/gamma.yaml           # eval15 nihai ölçüm
python scripts/make_tables.py <tarih-saat>              # rapor tabloları
python scripts/plot_methods.py <tarih-saat>             # görsel karşılaştırma
python -m pytest -q
```
