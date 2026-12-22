# Kararlar: Düşük Işıklı Görüntü İyileştirme (YMH463 dönem projesi)

Son güncelleme: 19.12.2026

Bu dosya projenin tek doğruluk kaynağıdır. Her ajan göreve başlamadan önce bu dosyayı baştan sona okur.

## Kullanım kuralları
- Ölçümleri, protokolü ya da diğer kolu etkileyebilecek bir karar gerekiyorsa ve burada yazmıyorsa uygulama: seçenekleri gerekçeleriyle yaz ve sor.
- Ajanlar bu dosyayı değiştirmez. Öneriler görev sonu özetinde "Karar önerisi" başlığıyla yazılır; dosyayı beyin günceller.
- Özetlerde ve commit mesajlarında kararlara numarasıyla atıf yapılır (ör. K-20).
- Ajana özel bir dosya (CLAUDE.md vb.) bu dosyayla çelişirse bu dosya geçerlidir.

## 1. Proje ve kapsam
- **K-01** Konu: "Düşük Işıklı Görüntülerin İyileştirilmesi: Klasik Yöntemler ile Derin Öğrenme Tabanlı Yaklaşımın Karşılaştırmalı Analizi". YMH463 Sayısal Görüntü İşleme dersi dönem projesi.
- **K-02** Yöntemler: gama düzeltme, histogram eşitleme (HE), CLAHE, Retinex (SSR ve MSR), Zero-DCE. Taban çizgisi: identity (iyileştirmesiz).
- **K-03** Kapsam dışı: MSRCR, BM3D, başka derin ağlar, LOL-v2 ve başka veri setleri.

## 2. Ekip, iş bölümü ve koordinasyon
- **K-04** Beyin: Yunus ve Claude (claude.ai projesi). Kararlar, görev tanımları, sonuçların yorumu ve rapor beyindedir.
- **K-05** Uygulayıcılar: Claude Code ve Gemini. Gemini, Antigravity'de çalışır ve talimat dosyası olarak `AGENTS.md`'yi okur. Claude Code, Gemini'ye görevi Antigravity CLI (`agy -p`) ile verir; görev tanımları ve özetler repo dışında `Desktop/gorevler/` klasöründedir. (Gemini CLI kişisel hesapla artık çalışmıyor.) İkisi de kod yazar, test ve deney çalıştırır, her görevin sonunda K-41'deki özeti verir.
- **K-06** Kollar ve yazma yetkisi:

  | Kol | Ajan | Yazabileceği yerler |
  |---|---|---|
  | Ortak çekirdek, klasik yöntemler, son işlem süzgeci, NIQE, tablolar, figürler | Claude Code | Gemini'nin yerleri ve beyin dosyaları dışında her yer; `requirements.txt` ve `src/methods/__init__.py` dahil |
  | Zero-DCE | Gemini | `src/methods/zero_dce/`, `configs/zero_dce.yaml`, `tests/test_zero_dce.py`, `scripts/zero_dce_*.py`, `results/zero_dce_*/` (kontrol çıktıları) |

  Gemini ortak dosyalara dokunmaz; gereken eklemeyi (paket, kayıt satırı) özetinde yazar, birleştirmede Claude Code ekler. Birleştirmeden sonra da her ajan yalnızca kendi kolunun dosyalarını değiştirir.

  Beyin dosyaları `kararlar.md`, `AGENTS.md` ve `GEMINI.md`'dir. Bunları beyin yazar, Claude Code `main`'e commit'ler; ajanlar içeriklerini değiştirmez. `AGENTS.md` bütün ajanlar için kısa bir yönlendirme dosyasıdır, `CLAUDE.md`'nin kopyası değildir; `GEMINI.md` yalnızca onu içe aktarır.
- **K-07** Dallar: Claude Code `main` dalında çalışır. Gemini `gemini/zero-dce` dalında, repo klasörünün yanındaki ayrı bir git worktree'de çalışır; aynı klasörde iki dal aynı anda açık olamaz. Antigravity'de çalışma alanı olarak bu worktree klasörü açılır, ana repo klasörü açılmaz. O worktree'deki `data/`, ana klasördeki veriye bağlantıdır (symlink ya da junction). Gemini her göreve `git merge main` ile başlar; `kararlar.md`'nin güncel hâli kendi dalına böyle gelir. Birleştirmeyi Yunus onaylar; Claude Code testler geçtikten sonra yapar. Uzak repo: `github.com/yunusemec/dusuk-isik-iyilestirme` (private); her ajan görev sonunda kendi dalını commit'leyip push'lar.
- **K-08** Nihai ölçümler: eval15 ölçümlerini ve bütün süre ölçümlerini yalnızca Claude Code, `main` dalında ve aynı makinede çalıştırır. Gemini eval15'i hiç kullanmaz.

## 3. Ortam
- **K-09** Kod yerelde çalışır: Python; OpenCV, NumPy, Matplotlib, scikit-image; derin öğrenme kısmı PyTorch. GPU gerektiren bir eğitim olursa repo Colab'da klonlanıp çalıştırılır. Yollar göreli, cihaz seçimi otomatik.
- **K-10** Bağımlılıklar `requirements.txt`'te sabit sürümlerle tutulur.
- **K-11** Deney donanımı: Intel i5-10300H, 15,8 GB RAM. Süreler bu makinede, CPU'da ölçülür.
- **K-12** Kod yorumları, özetler ve yanıtlar Türkçe. Fonksiyonlar kısa ve docstring'li.

## 4. Veri
- **K-13** LOL (Wei vd., BMVC 2018): 400×600 görüntüler; our485 (485 eş) ve eval15 (15 eş). Konum: `data/LOL/{our485,eval15}/{low,high}`. İndirme `scripts/download_lol.py`, kaynak bağlantısı `configs/data.yaml`. `data/` git'e girmez.
- **K-14** our485 yalnızca parametre seçimi (ve gerekirse eğitim) içindir; eval15 yalnızca nihai ölçüm içindir. eval15'e bakarak hiçbir parametre ya da tasarım seçilmez.
- **K-15** Yükleyici eşleri dosya adına göre eşler ve sayısal sırayla döndürür; eşi olmayan dosyada hata verir.

## 5. Ortak çekirdek (değiştirmeden önce sor)
- **K-16** Yöntem arayüzü: `enhance(img_bgr: np.ndarray, **params) -> np.ndarray`. Giriş ve çıkış uint8, BGR, aynı boyut. Parametreler `configs/<yöntem>.yaml`'dan gelir.
- **K-17** Klasik yöntemler yalnızca parlaklık kanalında çalışır; varsayılan HSV'nin V kanalı. Renk dönüşümleri float32'de yapılır: OpenCV'nin 8-bit HSV'si tonu 0–179'a sıkıştırdığı için gidiş-dönüş kayıplıdır. Sonuç kırpılıp yuvarlanarak uint8'e döner.
- **K-18** Zero-DCE RGB üzerinde çalışır; renk dönüşümü yapılmaz. Ağ eğriyi üç kanala ayrı ayrı uygular ve renk sapmasını kendi kayıp fonksiyonuyla sınırlar.

## 6. Değerlendirme protokolü (sabit)
- **K-19** PSNR: RGB üzerinde, `data_range=255`.
- **K-20** SSIM: scikit-image `structural_similarity`; `gaussian_weights=True`, `sigma=1.5`, `use_sample_covariance=False`, `data_range=255`; RGB kanal ortalaması; küçültme yok. Bu ayarlar Wang vd. (2004) uygulamasıyla eşleşir.
- **K-21** NIQE: referanssız ölçüt, düşük değer daha iyi. pyiqa ile hesaplanır; varyant A-3'te kesinleşir, sürüm ve ayar kaydedilir. Tablolarda normal ışıklı referans görüntülerin NIQE'si ayrı bir satır olarak verilir.
- **K-22** Süre: yöntem başına bir ısınma çalıştırmasından sonra her görüntüde 10 tekrar alınır; görüntünün süresi bu tekrarların medyanıdır. Tabloda bu medyanların ortalaması ± standart sapması verilir (K-23). Süre our485 ızgara aramasında ölçülmez. Raporlanan süreler, bütün yöntemler hazır olunca tek oturumda yapılan son eval15 çalıştırmasından alınır; ara eval15 çalıştırmalarındaki süreler geçicidir. Renk dönüşümleri dahil; dosya okuma/yazma ve model yükleme hariç; CPU'da. OpenCV ve PyTorch iş parçacığı sayıları varsayılan bırakılır ve kaydedilir. Ölçüm sırasında bilgisayar şarjda ve aynı güç modundadır. Güç durumu (şarj, güç planı) `summary.json`'a kaydedilir; bilgisayar şarjda değilse süre ölçülmez. GPU süresi ölçülürse ayrı sütunda ve etiketli verilir.
- **K-23** Raporlanan değer eval15'te ortalama ± standart sapmadır; görüntü başına değerler CSV'de saklanır. Identity her tablonun ilk satırıdır.

## 7. Parametre seçimi
- **K-24** Parametreli yöntemlerde parametre our485 üzerinde ızgara aramayla seçilir; ölçüt ortalama PSNR. En iyi değer ızgaranın ucuna düşerse aralık genişletilir. Seçilen değer config'e yazılır; eval15 yalnızca bu değerle çalıştırılır.
- **K-25** Her ızgara için our485'teki ortalama PSNR ve SSIM'in parametreye göre eğrisi (iki parametrede ısı haritası) `figures/` altına kaydedilir; raporda duyarlılık analizi olarak kullanılır.

## 8. Yöntemler
- **K-26** Gama: V kanalında çıkış = 255·(giriş/255)^γ, 256 elemanlı LUT ile. Izgara: γ = 0.10, 0.15, …, 1.00. Ders bağlantısı: nokta işlemi (Ders 3).
- **K-27** HE: V kanalında, ders sunumundaki formülle kendi NumPy gerçekleştirimimiz: h(v) = round((cdf(v) − cdf_min) / (M·N − cdf_min) · (L − 1)). Parametresiz. Test: sonuç `cv2.equalizeHist` ile aynı olmalı; fark çıkarsa bildirilir. Ders bağlantısı: Ders 3.
- **K-28** CLAHE: V kanalında `cv2.createCLAHE`. Izgara: clipLimit ∈ {1, 2, 3, 4, 6, 8}, tileGridSize ∈ {4×4, 8×8, 16×16}. Kaynak: Zuiderveld (1994). HE'nin yerel ve kırpmalı sürümüdür.
- **K-29** SSR: V kanalında (0–255 ölçeğinde) R = log(V + 1) − log(G_σ ∗ V + 1). G_σ toplamı 1 olan Gauss çevre işlevidir; kenar doldurma yansıtmadır. R, görüntü başına %1 ve %99 yüzdeliklerinden kırpılıp 0–255'e doğrusal gerilir. Izgara: σ ∈ {10, 15, 30, 50, 80, 120, 180, 250}. Ders bağlantısı: evrişim (Ders 4).
- **K-30** MSR: σ = 15, 80, 250 ölçekli üç SSR'nin gerilmeden önceki R değerlerinin eşit ağırlıklı ortalaması; son işlem SSR ile aynı. Ölçekler yaygın kullanılan değerlerdir, ayarlanmaz. Jobson vd. çevre işlevini exp(−r²/c²) biçiminde yazar; c = σ√2 ilişkisi raporda belirtilir.
- **K-31** Zero-DCE: Guo vd. (CVPR 2020) resmî PyTorch gerçekleştirimi (github.com/Li-Chongyi/Zero-DCE) ve hazır ağırlıkları (Epoch99.pth). Ağırlıklar repoya girmez; resmî depodan sabit bir commit'ten indirilir ve SHA-256 ile doğrulanır. Kod yalnızca ticari olmayan kullanıma açıktır; kaynağı dosya başında gösterilir. Ana sonuç hazır ağırlıklarla alınır. our485'in düşük ışıklı görüntüleriyle (GT kullanmadan) yeniden eğitim ek deneydir (A-4). Ders bağlantısı: ağın uyguladığı LE(x) = x + αx(1 − x) eğrisi, piksel başına öğrenilen bir nokta işlemidir (Ders 3).
- **K-32** Gürültü süzgeci (son işlem): Ana tablo süzgeçsizdir. Ek tabloda süzgeç, her yöntemin çıktısına (Zero-DCE dahil) V kanalında uygulanır. Adaylar: yok, ortanca 3×3, ortanca 5×5, Gauss 5×5 (σ = 1). Seçim our485'te iki aşamalıdır: önce yöntemin parametresi süzgeçsiz seçilir, sonra bu parametreyle süzgeç seçilir. Ders bağlantısı: Ders 4–5.
- **K-33** Ek deney (renk uzayı): Klasik yöntemler YCbCr'nin Y kanalında da çalıştırılır. Parametreler aynı protokolle yeniden seçilir; sonuç ayrı tabloda verilir.

## 9. Tekrarlanabilirlik ve test
- **K-34** Kodda sabit sayı gömülmez; parametreler `configs/` altındadır.
- **K-35** Her çalıştırma `results/<tarih-saat>_<yöntem>/` altına çıktı görüntülerini, `metrics.csv`'yi, config kopyasını ve `summary.json`'u yazar. `summary.json` commit kimliğini ve çalışma ağacının temiz olup olmadığını kaydeder. Sonuç üreten her çalıştırmadan önce kod commit'lenir. `git_commit` alanı boş olan ya da `src/`, `scripts/`, `configs/` altında commit'lenmemiş değişiklik varken üretilen sonuçlar rapora girmez. `results/` git'e girmez.
- **K-36** Rastgelelik varsa seed sabittir (random, numpy, torch).
- **K-37** Her yöntemin `tests/` altında pytest doğruluk testi vardır (ör. γ = 1'de çıktı = giriş; HE = `cv2.equalizeHist`; çıktı şekli ve dtype).

## 10. Çıktılar
- **K-38** Ana tablo: eval15'te yöntem başına PSNR, SSIM, NIQE ve süre (ortalama ± std).
- **K-39** Görsel karşılaştırma: eval15'ten, düşük ışıklı görüntünün ortalama V değerine göre en karanlık, ortanca ve en aydınlık 3 görüntü. Bu kural sonuçlara bakılmadan sabitlenmiştir. Sütunlar: düşük | gama | HE | CLAHE | SSR | MSR | Zero-DCE | normal. Her satıra gürültüyü gösteren, aynı bölgeden yakınlaştırılmış bir kesit eklenir.
- **K-40** Grafikler PDF ve PNG, görüntü karşılaştırmaları 300 dpi PNG olarak `figures/` altına kaydedilir. Etiketler rapor dili belli olana kadar Türkçedir (A-1).
- **K-41** Görev sonu özeti (her ajan, Türkçe): ne yapıldı; eklenen ve değişen dosyalar; çıkan sayılar (tablo halinde); açık sorular; karar önerileri.

## 11. Rapor
- **K-42** Makale formatı: Özet, Giriş, İlgili Çalışmalar, Yöntem, Deneysel Çalışma, Bulgular ve Tartışma, Sonuç, Kaynaklar. Yazarlar arasında Engin Hoca var. Raporu beyin yazar; ajanlar tablo ve figür üretir. (Bölüm düzeni K-55 ile değişti.)
- **K-43** Temel kaynaklar:
  - Wei vd., "Deep Retinex Decomposition for Low-Light Enhancement", BMVC 2018 (LOL)
  - Guo vd., "Zero-Reference Deep Curve Estimation for Low-Light Image Enhancement", CVPR 2020
  - Jobson, Rahman, Woodell, "Properties and Performance of a Center/Surround Retinex", IEEE TIP 1997 (SSR)
  - Jobson, Rahman, Woodell, "A Multiscale Retinex for Bridging the Gap Between Color Images and the Human Observation of Scenes", IEEE TIP 1997 (MSR)
  - Zuiderveld, "Contrast Limited Adaptive Histogram Equalization", Graphics Gems IV, 1994
  - Wang vd., "Image Quality Assessment: From Error Visibility to Structural Similarity", IEEE TIP 2004 (SSIM)
  - Mittal, Soundararajan, Bovik, "Making a 'Completely Blind' Image Quality Analyzer", IEEE SPL 2013 (NIQE)
- **K-45** NIQE varyantı (A-3 kapandı): pyiqa 0.1.17 `niqe_matlab`, CPU'da. MATLAB `niqe()` ile uyumlu olduğu için literatürdeki tablolarla karşılaştırılabilir. Kod: `src/niqe.py`.
- **K-46** Seçilen parametreler (our485, ort. PSNR): γ = 0.25 (15.60 dB); CLAHE clipLimit = 16, karo 1×1 (15.57 dB); SSR σ = 1000 (15.99 dB). CLAHE ve SSR'de en iyi değer K-28/K-29 ızgaralarının ucuna düştüğü için ızgaralar genişletildi (clipLimit ≤ 48, karo 1–16; σ ≤ 1500). Gözlem: PSNR ölçütü küresel parlaklık artışını ödüllendirdiği için CLAHE tek karoya (kırpmalı küresel HE), SSR ise çok büyük σ'ya (σ ≈ 500'den sonra eğri düz; çevre işlevi görüntü ortalamasına yaklaşır) gidiyor. Bu, raporda tartışılır; yerel en iyi CLAHE (clipLimit = 8, 4×4: 13.08 dB) duyarlılık analizinde gösterilir.
- **K-47** Zero-DCE yeniden eğitimi (A-4 kapandı): yapılır, ek deney olarak. Yalnızca our485'in düşük ışıklı görüntüleri, GT'siz; resmî hiperparametreler, sıfırdan eğitim, son epoch'un ağırlıkları (doğrulama yok). GPU'da (GTX 1650 Ti) eğitilir; süre ölçümü yine CPU'da. Sonuç ana tabloda hazır ağırlıklı Zero-DCE'nin altında ayrı satır olarak verilir. Gemini görevi: `gorevler/gorev3_zero_dce_retrain.md`.
- **K-48** Dallar (K-07 güncellemesi): 03.12.2026'dan itibaren Claude Code `dev` dalında çalışır; `main` yalnızca bitmiş, testleri geçen hâli tutar ve `dev`'den birleştirilir. Gemini `gemini/zero-dce`'de kalır ve `git merge dev` ile güncellenir.
- **K-49** Makalenin İlgili Çalışmalar bölümü Yunus'la birlikte Consensus vb. araçlarla yapılacak literatür taramasıyla yazılır; diğer bölümler sonuçlardan taslaklanır. (K-55 ile ilgili çalışmalar Giriş'e taşındı.)
- **K-50** Zero-DCE CPU çıkarımında `torch.set_flush_denormal(True)` kullanılır. Gerekçe: alt-normal sayılar hazır ağırlıklarla çıkarımı 29 kat yavaşlatıyordu (8,7 s/imge); bu bir gerçekleştirim yapaylığıdır, yöntemin maliyeti değildir. Çıktı birebir aynıdır. 03.12 gecesi alınan eval15 süreleri bu yüzden geçersizdir; bütün yöntemler tek oturumda yeniden ölçülür (K-22).
- **K-44** Rapor dili Türkçe; kapsam bir öğrenci dönem projesi raporudur (yayın iddiası yok). Hoca bir şablon vermedi; K-42'deki makale bölümleriyle sade, tek sütunlu bir düzen kullanılır (19.12.2026'da hoca örnek rapor verdi, bkz. K-55). Figür ve tablo etiketleri Türkçe (K-40 kesinleşti).
- **K-51** Etkileşimli arayüz (05.12.2026, Yunus'un isteği): `app/server.py` (Starlette + uvicorn) ve `app/static/` altında sade, sohbet tarzı bir web arayüzü. Kullanıcı düşük ışıklı imge yükler (isteğe bağlı referansla) ya da eval15 örneği seçer; seçilen yöntemler `build_enhancer` ve configs/ altındaki our485'te seçilmiş parametrelerle çalışır (HSV-V/YCbCr-Y ve süzgeç seçilebilir). Kartlarda öncesi/sonrası kaydırıcısı, PSNR/SSIM (referans varsa), NIQE, süre ve parlaklık histogramı gösterilir. Arayüz bir tanıtım aracıdır, deney değildir: süre 1 ısınma + 3 tekrarın medyanıdır, uzun kenarı 1024'ü aşan imgeler küçültülür; rapordaki sayıların kaynağı yine `scripts/evaluate.py`'dir (K-22). İstekler tek bir işçi iş parçacığında sırayla çalışır, çünkü `torch.set_flush_denormal` iş parçacığına özgüdür (K-50).
- **K-52** Ek analizler (`scripts/analyze.py`, yeni deney yok; nihai eval15 çalıştırması 20261204-065603'ün kayıtlı sonuçları): kalite–hız grafiği (PSNR ve NIQE'ye karşı log ölçekli süre), görüntü başına PSNR/SSIM dağılımı, ortanca parlaklıktaki görüntüde V histogramları, her ölçütte ortalaması en iyi yönteme karşı eşli Wilcoxon işaretli sıra testi (Holm–Bonferroni düzeltmeli, α = 0,05) ve görüntü başına "en iyi" sayımları. Sonuç: PSNR'da gamanın klasik yöntemlere üstünlüğü anlamlı değil (yalnızca hazır Zero-DCE'ye karşı anlamlı, p_Holm = 0,040); SSIM ve NIQE'de hazır Zero-DCE bütün klasik yöntemlerden anlamlı biçimde iyi (p_Holm < 0,001), yeniden eğitilmiş Zero-DCE'den ise anlamlı farkı yok. 15 görüntü küçük bir örneklem olduğu için "anlamlı değil" sonucu "eşit" diye yorumlanmaz.
- **K-53** GitHub Actions (`.github/workflows/tests.yml`): `main` ve `dev`'e her push'ta Ubuntu + Python 3.13 + CPU torch ile `pytest`. Veri seti ve ağırlık gerektiren testler kendiliğinden atlanır.
- **K-54** Eşlik defteri `notebooks/yontemler_adim_adim.ipynb`: yöntemler derste olduğu gibi 5x5 elle örnek → iç içe `for` döngüsü → NumPy sırasıyla anlatılır, iki sürümün aynı sonucu verdiği ve hız farkı gösterilir. Defterdeki sayılar tek görüntüye aittir; rapor sayılarının yerine geçmez.
- **K-55** Rapor formatı (19.12.2026, Yunus onayladı; K-42'nin bölüm düzeninin ve K-44'ün şablon kısmının yerine): Hocanın verdiği örnek proje raporu (`Desktop/gorevler/ornek_rapor_hoca.docx`) şablondur. Bölümler: Öz ve anahtar kelimeler; 1. Giriş (ilgili çalışmalar Giriş'in içinde, ayrı bölüm yok); 2. Materyal ve Metot (2.1 Veri Seti, 2.2 Yöntemler, 2.3 Performans Metrikleri); 3. Deneysel Bulgular (3.1 Deneysel Kurulumlar, 3.2 Bulgular); 4. Tartışma ve Sonuçlar; Kaynaklar. Biçim örnekteki gibidir: A4, tek sütun, Times New Roman, gövde 12 pt iki yana yaslı, başlık 18 pt kalın; şekil ve tablo yazıları nesnenin altında, kalın ve ortalı; denklemler Word denklemi ve sağda (n) numaralı. Kaynakça IEEE biçimindedir, metin içinde [n]; DOI'si olan kaynakta DOI verilir. Literatür üç bağımsız taramanın (Claude, Gemini CLI, Gemini uygulaması) Crossref'le doğrulanmış birleşiminden gelir (`Desktop/gorevler/gorev4_literatur_birlesik.md`); mevcut 23 kaynağa 14 öncelikli kaynak eklenir. Yazarlar Yunus Emeç ve Prof. Dr. Engin Avcı; iletişim adresi Yunus'un okul e-postası, ORCID yok. Teslim dosyası Word'dür (`rapor/` altında); Claude Doc aynı yapıda çalışma taslağı olarak tutulur.
- **K-56** Sunum için canlı yayın (22.12.2026, Yunus onayladı): depo public yapıldı. Canlı arayüz GitHub Codespaces'te çalışır (`.devcontainer/`: Python 3.13, CPU torch; port 8000 sunumdan önce elle public yapılır). our485'te eğitilen Zero-DCE ağırlığı kurulum için `.devcontainer/our485_retrain.pth` olarak depoya kondu (K-31'e istisna; resmî Epoch99.pth yine betikle indirilir). B planı `gh-pages` dalındaki sunucusuz sürümdür: eval15 sonuçları `app/server.py` koduyla önceden hesaplanmıştır, süreler tek örnekte ölçülmüştür, yeni imge yüklenemez.

## 12. Açık kararlar
- **A-2** Teslim ve sunum tarihleri.

## Karar geçmişi
| Tarih | Eklenen ya da güncellenen kararlar |
|---|---|
| 12.10.2026 | K-01, K-02, K-13, K-42 |
| 23.10.2026 | K-04, K-09–K-12, K-14–K-20, K-24, K-26, K-34–K-37 |
| 24.11.2026 | K-03, K-05–K-08, K-21–K-23, K-25, K-27–K-33, K-35, K-38–K-41, K-43 |
| 03.12.2026 | K-05, K-44 (A-1 kapandı), K-45 (A-3 kapandı), K-46, K-47 (A-4 kapandı), K-48, K-49, K-50 |
| 05.12.2026 | K-51, K-52, K-53, K-54 |
| 19.12.2026 | K-55 (K-42, K-44 ve K-49'a işaretçi eklendi) |
| 22.12.2026 | K-56 (K-31'e istisna) |
