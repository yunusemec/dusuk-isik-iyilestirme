# Düşük Işıklı Görüntü İyileştirme (YMH463 dönem projesi)

Klasik yöntemleri (gama düzeltme, histogram eşitleme, CLAHE, Retinex SSR/MSR) ve derin öğrenme tabanlı Zero-DCE'yi LOL veri setinde aynı protokolle karşılaştırıyoruz. Sonuçlar makale formatında bir rapora girecek; bu yüzden her sayı tekrar üretilebilir olmalı.

## Çalışma şekli
- Plan ve tasarım kararları ayrı bir sohbette veriliyor; görevler sana tanım olarak geliyor.
- Görev tanımında olmayan bir karar gerekirse (yeni yöntem, ölçüt/protokol değişikliği, veri bölme) kendin seçme: seçenekleri yaz ve sor.
- Kullanıcı kodun mantığını anlamak istiyor: yöntemlerin çekirdek adımlarını Türkçe yorumlarla açıkla.
- Yanıtlar ve özetler Türkçe.

## Ortam
- Python; OpenCV (cv2), NumPy, Matplotlib, scikit-image; derin öğrenme kısmı PyTorch.
- Kod yerelde çalışır. GPU gerektiren bir eğitim olursa repo Colab'da klonlanıp çalıştırılacak, kod buna hazır olsun: yollar göreli, cihaz (CPU/GPU) otomatik seçilir.
- Bağımlılıklar requirements.txt'te sabit sürümlerle.

## Klasör yapısı
- `src/methods/`: her yöntem ayrı dosyada
- `src/data.py`, `src/metrics.py`: veri yükleme ve ölçütler
- `scripts/`: çalıştırılabilir betikler (ör. değerlendirme)
- `configs/`: deney parametreleri
- `results/`, `figures/`: çıktılar
- `data/` ve `results/` git'e girmez.

## Veri
- LOL: `data/LOL/our485/{low,high}` ve `data/LOL/eval15/{low,high}`; eşler aynı dosya adıyla eşleşir.
- our485 parametre seçimi (ve gerekirse eğitim) içindir; eval15 yalnızca nihai ölçüm içindir. eval15'e bakarak parametre ayarlanmaz.

## Yöntem arayüzü
- Her yöntem aynı imzayı taşır: `enhance(img_bgr: np.ndarray, **params) -> np.ndarray`. Giriş ve çıkış uint8, BGR, aynı boyut.
- Klasik yöntemler yalnızca parlaklık kanalında çalışır (HSV'de V ya da YCbCr'de Y; renk uzayı da parametre), sonra BGR'ye geri döner.
- Zero-DCE doğrudan RGB üzerinde çalışır.
- Taban çizgisi `identity` yöntemidir (iyileştirmesiz); her sonuç tablosunun ilk satırıdır.

## Değerlendirme protokolü (sabit; değiştirmeden önce sor)
- Referanslı ölçütler: PSNR ve SSIM; RGB üzerinde, veri aralığı 0–255, SSIM kanal başına hesaplanıp ortalanır.
- SSIM: Gauss pencere (σ=1.5), popülasyon kovaryansı, küçültme (alt örnekleme) yok.
- Parametre seçimi: our485'te ortalama PSNR'a göre; eval15 yalnızca nihai ölçüm.
- Referanssız ölçüt: NIQE (sonra eklenecek).
- Süre: yöntem başına bir ısınma, sonra her görüntüde 10 tekrar; görüntünün süresi bu tekrarların medyanı, tabloda görüntüler üzerinden ortalaması. Renk dönüşümü dahil. Yalnızca nihai eval15 çalıştırmasında ölçülür, our485 ızgarasında ölçülmez (`configs/eval.yaml`). Donanım bilgisi sonuçla birlikte kaydedilir.
- Deney donanımı: Intel i5-10300H, 15,8 GB RAM.
- Tüm yöntemler aynı görüntülerde, aynı ölçüt koduyla değerlendirilir.

## Tekrarlanabilirlik
- Parametreler `configs/` altındaki dosyalarda durur; kodda sabit sayı gömülmez.
- Her çalıştırma `results/<tarih-saat>_<yöntem>/` altına çıktı görüntülerini, `metrics.csv`'yi ve kullanılan config'in kopyasını yazar.
- Rastgelelik varsa seed sabittir (random, numpy, torch).

## Kod ve görseller
- OpenCV BGR okur; Matplotlib'e vermeden önce RGB'ye çevir.
- Figürler (yan yana karşılaştırma, histogramlar) `figures/` altına kaydedilir.
- Fonksiyonlar kısa ve docstring'li.

## Görev sonu özeti
Her görevin sonunda: ne yapıldı, hangi dosyalar eklendi/değişti, çıkan sayılar (tablo halinde), açık sorular.
