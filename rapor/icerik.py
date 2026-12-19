# -*- coding: utf-8 -*-
"""Makalenin içeriği (K-55): metin blokları, denklemler, şekiller, tablolar ve kaynakça.

Satır içi biçim: <b>..</b>, <i>..</i>, <sub>..</sub>, <sup>..</sup>
Atıf: {anahtar} ya da {a1,a2}; ilk geçiş sırasına göre [n] olarak numaralanır.
Çapraz başvuru: @sekil:etiket, @tablo:etiket, @denklem:etiket, @bolum:etiket.
  Türkçe ek, sayıya göre seçilir: @tablo:ana'de -> 2'de, @sekil:hiz'de -> 6'da,
  @bolum:anlamlilik'deki -> 3.2.7'deki. Ek biçimleri: de, den, e, i, in (+ isteğe bağlı ki).
Sayılar, sonuç tablolarından (figures/tables/*.md, nihai çalıştırma 20261204-065603) alınmıştır.
"""
from omml import (alt, altust, denklem, islev, kesir, kok, parantez, t, toplam,
                  ust, v)

BASLIK = ("Düşük Işıklı Görüntülerin İyileştirilmesi: Klasik Yöntemler ile Derin Öğrenme "
          "Tabanlı Yaklaşımın Karşılaştırmalı Analizi")
YAZARLAR = "Yunus EMEÇ, Prof. Dr. Engin AVCI"
KURUM = "Fırat Üniversitesi Teknoloji Fakültesi Yazılım Mühendisliği Bölümü"
EPOSTA = "235541044@firat.edu.tr"

# Denklemlerde sık kullanılan (x, y) parçası
_XY = parantez(v("x") + t(",") + v("y"))


def _ln(indis):
    """LE_{indis}(x)"""
    return alt(v("LE"), indis) + parantez(v("x"))


DENKLEMLER = {
    "renk_v": denklem(v("V"), t("="), islev(t("max"), parantez(v("R") + t(",") + v("G") + t(",") + v("B")))),
    "renk_y": denklem(v("Y"), t("=0,299"), v("R"), t("+0,587"), v("G"), t("+0,114"), v("B")),
    "gama": denklem(v("s"), t("=255"), ust(parantez(kesir(v("r"), t("255"))), v("γ"))),
    "he": denklem(
        v("h"), parantez(v("v")), t("="),
        islev(t("round"), parantez(
            kesir(t("cdf") + parantez(v("v")) + t("−") + alt(t("cdf"), t("min")),
                  v("M") + v("N") + t("−") + alt(t("cdf"), t("min")))
            + t("·") + parantez(v("L") + t("−1"))))),
    "retinex": denklem(v("S"), _XY, t("="), v("R"), _XY, t("·"), v("L"), _XY),
    "ssr": denklem(
        alt(v("R"), v("σ")), _XY, t("="),
        islev(t("log"), parantez(v("V") + _XY + t("+1"))), t("−"),
        islev(t("log"), parantez(parantez(alt(v("G"), v("σ")) + t("∗") + v("V")) + _XY + t("+1")))),
    "gauss": denklem(
        alt(v("G"), v("σ")), _XY, t("="), v("K"),
        islev(t("exp"), parantez(t("−") + kesir(ust(v("x"), t("2")) + t("+") + ust(v("y"), t("2")),
                                                 t("2") + ust(v("σ"), t("2"))))),
        t(", "), toplam(v("x") + t(",") + v("y"), None, alt(v("G"), v("σ")) + _XY), t("=1")),
    "msr": denklem(
        alt(v("R"), t("MSR")), _XY, t("="), kesir(t("1"), t("3")),
        toplam(v("n") + t("=1"), t("3"), alt(v("R"), alt(v("σ"), v("n"))) + _XY)),
    "zdce": denklem(
        _ln(v("n")), t("="), _ln(v("n") + t("−1")), t("+"), alt(v("α"), v("n")), parantez(v("x")),
        _ln(v("n") + t("−1")), parantez(t("1−") + _ln(v("n") + t("−1")))),
    "mse": denklem(
        t("MSE"), t("="), kesir(t("1"), t("3") + v("M") + v("N")),
        toplam(v("c") + t("∈") + parantez(v("R") + t(",") + v("G") + t(",") + v("B"), "{", "}"), None,
               toplam(v("x") + t("=1"), v("M"),
                      toplam(v("y") + t("=1"), v("N"),
                             ust(parantez(alt(v("I"), v("c")) + _XY + t("−") + alt(v("K"), v("c")) + _XY),
                                 t("2")))))),
    "psnr": denklem(t("PSNR"), t("=10"),
                    islev(alt(t("log"), t("10")), parantez(kesir(ust(t("255"), t("2")), t("MSE"))))),
    "ssim": denklem(
        t("SSIM"), parantez(v("x") + t(",") + v("y")), t("="),
        kesir(parantez(t("2") + alt(v("μ"), v("x")) + alt(v("μ"), v("y")) + t("+") + alt(v("C"), t("1")))
              + parantez(t("2") + alt(v("σ"), v("xy")) + t("+") + alt(v("C"), t("2"))),
              parantez(altust(v("μ"), v("x"), t("2")) + t("+") + altust(v("μ"), v("y"), t("2")) + t("+")
                       + alt(v("C"), t("1")))
              + parantez(altust(v("σ"), v("x"), t("2")) + t("+") + altust(v("σ"), v("y"), t("2")) + t("+")
                         + alt(v("C"), t("2"))))),
    "niqe": denklem(
        v("D"), parantez(alt(v("ν"), t("1")) + t(",") + alt(v("ν"), t("2")) + t(",")
                         + alt(t("Σ"), t("1")) + t(",") + alt(t("Σ"), t("2"))), t("="),
        kok(ust(parantez(alt(v("ν"), t("1")) + t("−") + alt(v("ν"), t("2"))), t("T"))
            + ust(parantez(kesir(alt(t("Σ"), t("1")) + t("+") + alt(t("Σ"), t("2")), t("2"))), t("−1"))
            + parantez(alt(v("ν"), t("1")) + t("−") + alt(v("ν"), t("2"))))),
}

# ---------------------------------------------------------------------------
# Tablolar: (sütun genişlikleri cm, başlık satırı, satırlar, hizalar)
# ---------------------------------------------------------------------------
TABLOLAR = {
    "param": dict(
        genislik=[3.4, 4.4, 2.6, 2.0, 2.6, 2.0],
        hiza=["sol", "sol", "orta", "orta", "orta", "orta"],
        baslik=["Yöntem", "Denenen değerler", "Seçilen (HSV-V)", "our485 PSNR (dB)",
                "Seçilen (YCbCr-Y)", "Seçilen süzgeç"],
        satirlar=[
            ["Gama", "γ = 0,10; 0,15; …; 1,00", "γ = 0,25", "15,60", "γ = 0,25", "yok"],
            ["HE", "parametresiz", "–", "–", "–", "Gauss 5×5"],
            ["CLAHE", "clipLimit 1–48 (11 değer) × karo 1×1–16×16 (5 değer)", "clip = 16, karo 1×1",
             "15,57", "clip = 12, karo 1×1", "Gauss 5×5"],
            ["SSR", "σ = 10–1500 (13 değer)", "σ = 1000", "15,99", "σ = 1500", "Gauss 5×5"],
            ["MSR", "σ = 15, 80, 250 (sabit)", "–", "–", "–", "Gauss 5×5"],
            ["Zero-DCE (hazır ağırlık)", "–", "–", "14,14", "–", "yok"],
            ["Zero-DCE (our485 eğitimli)", "–", "–", "14,99", "–", "Gauss 5×5"],
        ]),
    "ana": dict(
        genislik=[4.0, 2.9, 2.6, 2.6, 2.3, 2.6],
        hiza=["sol", "sol", "orta", "orta", "orta", "orta"],
        baslik=["Yöntem", "Parametre", "PSNR (dB) ↑", "SSIM ↑", "NIQE ↓", "Süre (ms, CPU) ↓"],
        satirlar=[
            ["İyileştirmesiz", "–", "7,77 ± 2,53", "0,195 ± 0,092", "5,72 ± 0,61", "< 0,1"],
            ["Gama", "γ = 0,25", "<b>16,88 ± 3,03</b>", "0,475 ± 0,100", "9,86 ± 1,14", "7,7 ± 0,3"],
            ["HE", "–", "15,58 ± 1,64", "0,388 ± 0,090", "9,48 ± 1,29", "9,0 ± 0,5"],
            ["CLAHE", "clip = 16, karo 1×1", "16,01 ± 1,99", "0,402 ± 0,089", "9,45 ± 1,35", "8,1 ± 0,2"],
            ["SSR", "σ = 1000", "16,60 ± 2,63", "0,429 ± 0,113", "9,89 ± 1,15", "370,9 ± 1,3"],
            ["MSR", "σ = 15, 80, 250", "15,77 ± 2,82", "0,409 ± 0,111", "9,62 ± 1,12", "139,6 ± 1,2"],
            ["Zero-DCE", "hazır ağırlık", "14,86 ± 4,27", "<b>0,559 ± 0,125</b>", "<b>8,22 ± 1,13</b>",
             "296,3 ± 7,4"],
            ["Zero-DCE", "our485 eğitimli", "15,00 ± 2,94", "0,501 ± 0,109", "8,41 ± 1,22", "303,5 ± 8,0"],
            ["Normal ışık (referans)", "–", "–", "–", "4,26 ± 0,84", "–"],
        ]),
    "suzgec": dict(
        genislik=[4.0, 2.9, 2.6, 2.6, 2.3, 2.6],
        hiza=["sol", "sol", "orta", "orta", "orta", "orta"],
        baslik=["Yöntem", "Süzgeç", "PSNR (dB) ↑", "SSIM ↑", "NIQE ↓", "Süre (ms, CPU) ↓"],
        satirlar=[
            ["Gama", "yok", "16,88 ± 3,03", "0,475 ± 0,100", "9,86 ± 1,14", "7,5 ± 0,4"],
            ["HE", "Gauss 5×5", "15,98 ± 1,69", "0,462 ± 0,100", "8,90 ± 1,34", "16,2 ± 0,4"],
            ["CLAHE", "Gauss 5×5", "16,38 ± 2,01", "0,471 ± 0,098", "8,95 ± 1,31", "15,6 ± 0,3"],
            ["SSR", "Gauss 5×5", "16,73 ± 2,69", "0,422 ± 0,115", "10,61 ± 1,14", "378,1 ± 4,2"],
            ["MSR", "Gauss 5×5", "16,00 ± 3,01", "0,409 ± 0,111", "10,42 ± 1,08", "147,0 ± 0,8"],
            ["Zero-DCE (hazır)", "yok", "14,86 ± 4,27", "0,559 ± 0,125", "8,22 ± 1,13", "294,6 ± 7,9"],
            ["Zero-DCE (our485)", "Gauss 5×5", "15,23 ± 3,03", "0,518 ± 0,099", "9,46 ± 1,08", "307,6 ± 9,2"],
        ]),
    "ycbcr": dict(
        genislik=[4.0, 2.9, 2.6, 2.6, 2.3, 2.6],
        hiza=["sol", "sol", "orta", "orta", "orta", "orta"],
        baslik=["Yöntem", "Parametre", "PSNR (dB) ↑", "SSIM ↑", "NIQE ↓", "Süre (ms, CPU) ↓"],
        satirlar=[
            ["Gama", "γ = 0,25", "16,35 ± 2,65", "<b>0,673 ± 0,103</b>", "<b>7,17 ± 1,01</b>", "7,4 ± 0,4"],
            ["HE", "–", "14,24 ± 3,03", "0,420 ± 0,098", "9,11 ± 1,17", "8,5 ± 0,4"],
            ["CLAHE", "clip = 12, karo 1×1", "16,06 ± 2,16", "0,481 ± 0,070", "9,09 ± 1,05", "8,4 ± 0,3"],
            ["SSR", "σ = 1500", "14,09 ± 4,26", "0,556 ± 0,115", "8,43 ± 1,07", "550,3 ± 2,1"],
            ["MSR", "σ = 15, 80, 250", "12,87 ± 3,70", "0,510 ± 0,120", "8,77 ± 1,08", "140,0 ± 1,3"],
        ]),
    "wilcoxon": dict(
        genislik=[4.0, 4.4, 4.3, 4.3],
        hiza=["sol", "orta", "orta", "orta"],
        baslik=["Karşılaştırılan", "PSNR: Gama − yöntem (dB)", "SSIM: Zero-DCE − yöntem",
                "NIQE: Zero-DCE − yöntem"],
        satirlar=[
            ["Gama", "–", "+0,084 (14/15; < 0,001)", "−1,63 (14/15; < 0,001)"],
            ["HE", "+1,30 (9/15; 0,938)", "+0,171 (15/15; < 0,001)", "−1,25 (15/15; < 0,001)"],
            ["CLAHE", "+0,86 (9/15; 1,000)", "+0,157 (14/15; < 0,001)", "−1,22 (15/15; < 0,001)"],
            ["SSR", "+0,28 (8/15; 1,000)", "+0,130 (15/15; < 0,001)", "−1,66 (14/15; < 0,001)"],
            ["MSR", "+1,11 (9/15; 1,000)", "+0,150 (15/15; < 0,001)", "−1,39 (15/15; < 0,001)"],
            ["Zero-DCE (hazır)", "+2,02 (13/15; 0,040)", "–", "–"],
            ["Zero-DCE (our485)", "+1,87 (9/15; 1,000)", "+0,058 (10/15; 0,064)", "−0,19 (10/15; 0,188)"],
        ]),
}

# ---------------------------------------------------------------------------
# Metin blokları (sırayla)
# ---------------------------------------------------------------------------
BLOKLAR = [
    ("ozbaslik", "Öz"),
    ("p", "Düşük ışıkta çekilen imgeler karanlık, düşük karşıtlıklı ve gürültülüdür. Bu çalışmada beş "
          "klasik iyileştirme yöntemi (gama düzeltme, histogram eşitleme, CLAHE, tek ve çok ölçekli "
          "Retinex) ile derin öğrenme tabanlı Zero-DCE, LOL veri setinde aynı protokolle karşılaştırıldı. "
          "Klasik yöntemler renk bozulmasını önlemek için yalnızca parlaklık kanalına uygulandı; "
          "parametreler eğitim bölümünde ızgara aramayla seçildi ve yöntemler test bölümünde PSNR, SSIM, "
          "NIQE ve CPU işlem süresiyle değerlendirildi. PSNR'da en yüksek değeri en basit yöntem olan "
          "gama düzeltme verdi (16,88 dB); SSIM ve NIQE'de Zero-DCE öne çıktı (0,559 ve 8,22). Klasik "
          "yöntemlerin HSV yerine YCbCr'nin Y kanalında çalıştırılması renkli gürültüyü azalttı ve gama "
          "düzeltmenin SSIM'ini 0,673'e çıkararak Zero-DCE'nin önüne geçirdi. Basit bir Gauss süzgeci "
          "histogram tabanlı yöntemlerde SSIM'i yaklaşık 0,07 artırdı. Eşli Wilcoxon testleri, "
          "Zero-DCE'nin SSIM ve NIQE üstünlüğünün bütün klasik yöntemlere karşı anlamlı olduğunu "
          "(p < 0,001), klasik yöntemler arasındaki PSNR farklarının ise anlamlı olmadığını gösterdi. "
          "Sonuçlar, PSNR'a dayalı parametre seçiminin yerel yöntemleri küresel davranışa ittiğini ve tek "
          "bir ölçütün yöntemleri sıralamak için yetersiz kaldığını göstermektedir."),
    ("anahtar", "<b>Anahtar Kelimeler:</b> Düşük ışıklı imge iyileştirme, histogram eşitleme, CLAHE, "
                "Retinex, Zero-DCE, LOL veri seti."),

    # ------------------------------------------------------------------ 1. Giriş
    ("h1", "giris", "Giriş"),
    ("p", "Gece, iç mekân ya da arka aydınlatmalı sahnelerde sensöre yeterli ışık ulaşmaz. Ortaya çıkan "
          "imge karanlıktır, karşıtlığı düşüktür ve sensör gürültüsü sinyale göre belirginleşir. Bu "
          "imgeler hem insan için zor okunur hem de karanlıkta yüz algılama ya da gece sürüşü gibi "
          "uygulamalarda bilgisayarlı görü sistemlerinin işini zorlaştırır {li2022survey,han2023}. Düşük "
          "ışıklı imge iyileştirme (low-light image enhancement) bu nedenle hem klasik imge işlemenin hem "
          "de derin öğrenmenin uzun süredir çalıştığı bir problemdir."),
    ("p", "Klasik yöntemlerin en yaygın grubu histogram tabanlıdır. Histogram eşitleme (HE), birikimli "
          "histogramı dönüşüm eğrisi olarak kullanarak parlaklık düzeylerini bütün aralığa yayar "
          "{gonzalez2018}. Küresel bir işlem olduğu için baskın düzeyleri aşırı gerer, imgenin ortalama "
          "parlaklığını değiştirir ve düz bölgelerdeki gürültüyü büyütür. Kim, imgeyi ortalama "
          "parlaklığına göre iki alt imgeye ayırıp her birini ayrı ayrı eşitleyerek ortalama parlaklığı "
          "koruyan BBHE yöntemini önermiştir {kim1997}. Uyarlamalı histogram eşitleme (AHE) imgeyi "
          "bölgelere ayırıp her bölgeyi kendi histogramıyla eşitler ve yerel karşıtlığı artırır "
          "{pizer1987}. CLAHE, her bölgenin histogramını bir sınırda kırparak gürültünün aşırı büyümesini "
          "engeller ve bölgeler arasını aradeğerlemeyle birleştirir {zuiderveld1994}. CLAHE'nin başarımı "
          "kırpma sınırına duyarlı olduğundan Chang vd. bu sınırı imge istatistiğinden otomatik seçmiş ve "
          "yöntemi çift gama düzeltmesiyle birleştirmiştir {chang2018}."),
    ("p", "Gama düzeltme ise her pikseli yalnızca kendi değerine bağlı bir üstel eğriyle dönüştüren bir "
          "nokta işlemidir {gonzalez2018}. Tek bir sabit γ her imgeye uymadığından uyarlamalı sürümler "
          "önerilmiştir. AGCWD, gama düzeltmeyi parlaklık piksellerinin olasılık dağılımıyla birleştirerek "
          "karanlık imgelerin parlaklığını otomatik olarak artırır {huang2013}. Rahman vd. imgeleri "
          "istatistiklerine göre sınıflara ayırmış, gama parametresini imge bilgisine göre dinamik olarak "
          "belirlemiş ve dönüşümü HSV renk uzayının V kanalına uygulamıştır {rahman2016}. Han vd. ise "
          "HE'nin kenarları bulanıklaştırmasını ve MSR'de parametre seçiminin belirsizliğini gidermek için "
          "iki yöntemi birleştirmiş ve sonucu bu çalışmanınkine çok yakın bir kümeyle (HE, CLAHE, MSR ve "
          "gama düzeltme) karşılaştırmıştır {han2023}."),
    ("p", "Retinex kuramı, insan görme sisteminin aydınlanma değişse de nesnelerin rengini sabit "
          "algılamasını açıklamak için önerilmiştir {land1971}. Kurama göre imge, aydınlanma ile "
          "yansıtırlığın çarpımıdır. Jobson vd. bu fikri merkez/çevre biçiminde tek ölçekli Retinex (SSR) "
          "olarak gerçekleştirmiş {jobson1997a} ve farklı ölçeklerin ortalamasını alan çok ölçekli "
          "Retinex'i (MSR) önermiştir {jobson1997b}. Retinex tabanlı yöntemler detayları etkili biçimde "
          "artırır, ancak aydınlanmayı atmayı varsayılan tercih saydıkları için düzgün aydınlatılmamış "
          "imgelerde doğallığı koruyamayabilirler. NPE bu sorunu, imgeyi parlak geçiren (bright-pass) bir "
          "süzgeçle yansıtırlık ve aydınlanmaya ayırıp aydınlanmayı çift logaritmik bir dönüşümle "
          "eşleyerek detay ile doğallık arasında denge kurarak ele alır {wang2013npe}. SRIE, yansıtırlık ve "
          "aydınlanmayı ağırlıklı bir varyasyonel modelle birlikte kestirir ve gürültüyü bir ölçüde "
          "bastırır; renkli imgelerde HSV'nin V kanalında çalışır {fu2016srie}. LIME, her pikselin "
          "aydınlanmasını renk kanallarının en büyüğüyle kestirip bu haritayı yapısal bir önselle "
          "iyileştirir; iyileştirmenin karanlık bölgelerdeki gürültüyü de büyüttüğünü belirterek "
          "gürültüyü YCbCr'nin Y kanalında BM3D ile giderir {guo2017lime}. Li vd. Retinex modeline açık "
          "bir gürültü terimi ekleyerek iyileştirme sırasında gürültünün büyümesini bastırmıştır "
          "{li2018robust}. Retinex yöntemlerinin farklı veri setlerindeki genellemesi ve hesap maliyeti "
          "Rasheed vd. tarafından {rasheed2022}, on Retinex tabanlı yöntemin beş ölçütle karşılaştırması "
          "ise Türkçe literatürde Katırcıoğlu tarafından {katircioglu2021} incelenmiştir."),
    ("p", "Derin öğrenme tabanlı yöntemler iyileştirmeyi veriden öğrenir. LLNet, yapay olarak karartılıp "
          "gürültü eklenmiş imgelerle eğitilen yığınlı bir oto kodlayıcıyla iyileştirme ve gürültü "
          "gidermeyi birlikte öğrenir {lore2017}. Wei vd. gerçek düşük ışık / normal ışık eşlerinden "
          "oluşan LOL veri setini yayımlamış ve Retinex ayrıştırmasını bir ağla öğrenen RetinexNet'i "
          "önermiştir {wei2018}. KinD, Retinex kuramından esinlenerek imgeyi iki bileşene ayırır: "
          "aydınlanma bileşeni ışığı ayarlar, yansıtırlık bileşeni ise gürültü ve renk bozulması gibi "
          "kusurları giderir; yazarlar karanlık bölgeleri yalnızca aydınlatmanın gizli kusurları "
          "kaçınılmaz olarak büyüteceğini vurgular {zhang2019kind}. Eşli verinin toplanması zor olduğundan "
          "sonraki çalışmalar eşli veri gerektirmeyen yöntemlere yönelmiştir. EnlightenGAN eşleşmemiş "
          "düşük ve normal ışıklı imgelerle çekişmeli bir ağ eğitir {jiang2021}. Zero-DCE, eşli ya da "
          "eşleşmemiş referans imge kullanmadan, dört referanssız kayıpla eğitilen hafif bir eğri kestirim "
          "ağıdır {guo2020zdce}; geliştirilmiş sürümü Zero-DCE++ parametre sayısını yaklaşık 10 bine "
          "indirerek çıkarımı hızlandırır {li2022zdcepp}. RUAS, Retinex kuralına dayanan optimizasyon "
          "adımlarını açarak ağ yapısına dönüştürür ve hafif bir mimariyi referanssız bir öğrenme "
          "stratejisiyle arar {liu2021ruas}. SCI, eğitimde ağırlık paylaşımlı basamaklı bir aydınlanma "
          "öğrenimi kullanır, çıkarımda ise tek bir temel blokla çalışarak hesap maliyetini büyük ölçüde "
          "düşürür {ma2022sci}. Retinexformer Retinex ayrıştırmasını tek aşamalı bir Transformer ağına "
          "taşımıştır {cai2023retinexformer}. Yan vd. ise imgeyi HSV renk uzayına çevirmenin parlaklık "
          "sorununu çözmeye yardım etse de belirgin kırmızı ve siyah gürültü yapaylıkları getirdiğini "
          "belirtmiş ve düşük ışıklı imgeler için yeni bir renk uzayı (HVI) önermiştir {yan2025hvi}. Bu "
          "çalışmalar, iyileştirmenin hangi renk uzayında yapıldığının da sonucu etkilediğine işaret "
          "etmektedir."),
    ("p", "Yöntemleri karşılaştırmak da kolay değildir. Wang vd. deneye dayalı derlemelerinde yöntemleri "
          "yedi sınıfa (gri düzey dönüşümü, histogram eşitleme, Retinex, frekans uzayı, füzyon, sis modeli "
          "ve öğrenme tabanlı) ayırıp kalite ölçütlerini karşılaştırmıştır {wang2020review}. Guo vd. "
          "klasik yöntemleri gri düzey dönüşümü, histogram eşitleme ve Retinex olarak gruplayıp öğrenme "
          "tabanlı yöntemlerle MSE, PSNR, SSIM ve NIQE üzerinden karşılaştırmıştır {guo2023heliyon}. Liu vd. "
          "kapsamlı karşılaştırmalarında tam referanslı ve referanssız ölçütlerin yöntemleri farklı "
          "sıralayabildiğini göstermiştir {liu2021bench}. Derin öğrenme tabanlı yöntemler ağ yapısı, "
          "eğitim verisi ve ölçütler açısından ayrıca derlenmiştir {tian2023,li2022survey}. Eğitim ve "
          "değerlendirme verileri de farklıdır: LOL gerçek düşük ışık / normal ışık eşleri içerirken "
          "{wei2018}, SICE çok pozlamalı dizilerden ve bu dizilerden on üç füzyon ve HDR algoritmasıyla "
          "üretilip öznel deneylerle seçilen referans imgelerden oluşur {cai2018sice}. Zero-DCE'nin "
          "yazarları ağı SICE'ın Part1 alt kümesindeki farklı pozlama düzeylerinden imgelerle eğitmiştir "
          "{guo2020zdce}. Yöntemlerin farklı veri setleri, ölçütler ve donanımlarla raporlanması, "
          "sonuçların doğrudan karşılaştırılmasını zorlaştırmaktadır."),
    ("p", "Bu çalışmanın amacı, Sayısal Görüntü İşleme dersinde işlenen klasik yöntemleri bir derin "
          "öğrenme yöntemiyle aynı koşullarda karşılaştırmaktır. Zero-DCE'nin seçilmesinin nedeni, ağın "
          "uyguladığı eğrinin dersin nokta işlemleriyle doğrudan bağlantılı olması ve ağın eşli veri "
          "olmadan yeniden eğitilebilmesidir. Çalışmanın katkıları şunlardır:"),
    ("madde", [
        "Altı yöntem aynı veri bölümleri, aynı ölçüt kodu ve aynı donanımla değerlendirildi; parametreler "
        "yalnızca eğitim bölümünde seçildi ve bütün deneyler tekrarlanabilir biçimde kaydedildi.",
        "Referanslı (PSNR, SSIM) ve referanssız (NIQE) ölçütlerin yöntemleri farklı sıraladığı gösterildi "
        "ve bunun nedeni görsel karşılaştırmayla açıklandı.",
        "Parlaklık kanalı seçiminin (HSV-V ve YCbCr-Y) ve gürültü süzgecinin etkisi ek deneylerle ölçüldü.",
        "Zero-DCE, hazır ağırlıklarının yanında LOL'ün eğitim bölümünde referanssız olarak yeniden eğitildi.",
    ]),
    ("p", "Bölüm 2'de veri seti, yöntemler ve performans ölçütleri; Bölüm 3'te deney düzeni ve bulgular; "
          "Bölüm 4'te tartışma ve sonuçlar verilmiştir."),

    # ------------------------------------------------------------------ 2. Materyal ve Metot
    ("h1", "materyal", "Materyal ve Metot"),
    ("h2", "veri", "Veri Seti"),
    ("p", "LOL veri seti {wei2018} gerçek sahnelerde pozlama süresi ve ISO değiştirilerek çekilmiş 500 "
          "düşük ışık / normal ışık imge eşinden oluşur; imgeler 400×600 piksel boyutundadır. Veri seti "
          "our485 (485 eş) ve eval15 (15 eş) olmak üzere iki bölüm hâlinde dağıtılır. Bu çalışmada our485 "
          "yalnızca parametre seçimi ve Zero-DCE'nin ek eğitimi için, eval15 ise yalnızca nihai ölçüm için "
          "kullanıldı; test bölümü seçilen parametrelerle yalnızca bir kez çalıştırıldı. LOL'ün seçilme "
          "nedeni, gerçek ve eşli olması sayesinde referanslı ölçütlerin (PSNR, SSIM) "
          "hesaplanabilmesidir."),
    ("h2", "yontemler", "Yöntemler"),
    ("p", "Altı iyileştirme yöntemi aynı arayüzle gerçekleştirildi: her yöntem 8 bitlik bir BGR imgeyi "
          "alır ve aynı boyutta 8 bitlik bir imge döndürür. Beş klasik yöntem yalnızca parlaklık kanalında "
          "çalışır; Zero-DCE ise RGB üzerinde çalışan öğrenilmiş bir eğri uygular. Taban çizgisi olarak "
          "iyileştirmesiz imge kullanıldı. İşlem akışı Şekil @sekil:akis'de özetlenmiştir."),
    ("sekil", "akis", "figures/akis_diyagrami.png", 17.0,
     "Çalışmanın işlem akışı. Klasik yöntemler yalnızca parlaklık kanalında (HSV-V ya da ek deneyde "
     "YCbCr-Y) çalışır; Zero-DCE RGB imgeye piksel başına eğri uygular. Son işlem süzgeci yalnızca ek "
     "deneyde kullanıldı."),
    ("h3", "kanal", "Parlaklık Kanalında İşlem"),
    ("p", "Klasik yöntemler imgeyi önce HSV renk uzayına çevirir, yalnızca V kanalını değiştirir ve imgeyi "
          "BGR'ye geri döndürür. V, Denklem @denklem:renk_v'deki gibi üç renk kanalının en büyüğüdür. Ton "
          "(H) ve doygunluk (S) korunduğu için renk kayması oluşmaz; parlaklık kanalında çalışma, SRIE ve "
          "uyarlamalı gama gibi yöntemlerde de kullanılır {fu2016srie,rahman2016}. Dönüşümler 32 bitlik "
          "kayan noktalı sayılarla yapıldı; OpenCV'nin 8 bitlik HSV gösterimi tonu 0–179 aralığına "
          "sıkıştırdığından gidiş-dönüş tek başına renk kaybı yaratır."),
    ("denklem", "renk_v"),
    ("p", "Ek deneyde aynı yöntemler YCbCr renk uzayının Y kanalında (Denklem @denklem:renk_y) da "
          "çalıştırıldı. LIME'ın gürültü giderme adımını uyguladığı kanal da budur {guo2017lime}."),
    ("denklem", "renk_y"),
    ("h3", "gama", "Gama Düzeltme"),
    ("p", "Gama düzeltme bir nokta işlemidir: her piksel değeri yalnızca kendi değerine bağlı bir eğriyle "
          "dönüştürülür (Denklem @denklem:gama). Burada r giriş, s çıkış parlaklığıdır. γ < 1 karanlık "
          "tonları açar (γ = 0,5'te 64 → 128), 0 ve 255 yerinde kalır. 8 bitlik kanalın 256 olası değeri "
          "olduğundan eğri bir kez 256 elemanlı bir arama tablosuna (LUT) yazılır."),
    ("denklem", "gama"),
    ("h3", "he", "Histogram Eşitleme"),
    ("p", "HE, birikimli histogramı (cdf) dönüşüm eğrisi olarak kullanıp parlaklık değerlerini 0–255 "
          "aralığına yayar {gonzalez2018}. Ders sunumundaki formül (Denklem @denklem:he) NumPy ile "
          "gerçekleştirildi; M×N piksel sayısı, L = 256 düzey sayısı ve cdf<sub>min</sub> sıfır olmayan en "
          "küçük cdf değeridir. Gerçekleştirimimiz LOL imgelerinde OpenCV'nin equalizeHist işleviyle "
          "piksel piksel aynı sonucu verdi."),
    ("denklem", "he"),
    ("h3", "clahe", "CLAHE"),
    ("p", "Karşıtlık sınırlamalı uyarlamalı histogram eşitleme (CLAHE) {zuiderveld1994} imgeyi karolara "
          "böler ve her karoda histogramı, kırpma sınırını (clipLimit) aşan kısmı bütün düzeylere eşit "
          "dağıtarak eşitler. Karo sınırlarında dikiş oluşmaması için her piksel komşu dört karonun "
          "dönüşümlerinden çift doğrusal aradeğerlemeyle hesaplanır. Kırpma, HE'nin düz bölgelerde "
          "gürültüyü aşırı büyütmesini sınırlar. OpenCV'nin createCLAHE gerçekleştirimi kullanıldı."),
    ("h3", "retinex", "Retinex: SSR ve MSR"),
    ("p", "Retinex kuramına göre gözlenen imge S, yansıtırlık R ile aydınlanma L'nin çarpımıdır "
          "(Denklem @denklem:retinex). Aydınlanma yavaş değiştiği için büyük ölçekli bir Gauss "
          "yumuşatması aydınlanmanın kaba bir kestirimidir; logaritmada çarpım farka döner {jobson1997a}. "
          "Tek ölçekli Retinex (SSR) yanıtı, yansıtırlığın logaritmik bir kestirimi olarak Denklem "
          "@denklem:ssr'deki gibi hesaplanır. Burada ∗ evrişim (konvolüsyon) işlemi, G<sub>σ</sub> Denklem "
          "@denklem:gauss'teki Gauss çevre işlevidir ve K, işlevin toplamını 1 yapan sabittir; kenarlarda "
          "yansıtmalı doldurma kullanıldı."),
    ("denklem", "retinex"),
    ("denklem", "ssr"),
    ("denklem", "gauss"),
    ("p", "R<sub>σ</sub>, imge başına %1 ve %99 yüzdeliklerinden kırpılıp 0–255 aralığına doğrusal olarak "
          "gerildi. Çok ölçekli Retinex (MSR) {jobson1997b}, σ = 15, 80 ve 250 ölçekli üç SSR yanıtının "
          "gerilmeden önceki eşit ağırlıklı ortalamasıdır (Denklem @denklem:msr); son işlem SSR ile "
          "aynıdır. Jobson vd. çevre işlevini exp(−r²/c²) biçiminde yazar; burada kullanılan Gauss için "
          "c = σ√2'dir."),
    ("denklem", "msr"),
    ("h3", "zerodce", "Zero-DCE"),
    ("p", "Zero-DCE {guo2020zdce} iyileştirmeyi imgeden imgeye bir dönüşüm yerine piksel başına bir eğri "
          "kestirimi olarak ele alır. Yedi evrişim katmanlı küçük bir ağ (DCE-Net, 79 416 parametre) her "
          "piksel ve her renk kanalı için α ∈ [−1, 1] parametreleri üretir ve Denklem @denklem:zdce'deki "
          "ikinci dereceden eğri sekiz kez yinelemeli olarak uygulanır (n = 1, …, 8; LE<sub>0</sub> giriş "
          "imgesidir). Eğri 0 ve 1'i sabit tutar ve tekdüze artandır; bu yüzden piksel başına öğrenilmiş "
          "bir nokta işlemi olarak görülebilir."),
    ("denklem", "zdce"),
    ("p", "Ağ, referans imge gerektirmeyen dört kayıpla eğitilir: uzamsal tutarlılık, pozlama (hedef "
          "ortalama parlaklık 0,6), renk sabitliği ve parametre haritasının yumuşaklığı. Ana deneyde "
          "yazarların resmî PyTorch gerçekleştirimi ve hazır ağırlıkları (Epoch99.pth) kullanıldı. Ek "
          "deneyde ağ, aynı kayıplar ve resmî hiperparametrelerle yalnızca LOL our485 bölümünün düşük "
          "ışıklı imgeleri üzerinde (normal ışıklı eşler kullanılmadan) sıfırdan 100 epoch eğitildi."),
    ("h3", "suzgec", "Gürültü Süzgeci"),
    ("p", "İyileştirme karanlık bölgelerdeki gürültüyü de büyütür {zhang2019kind,guo2017lime}. Bu etkiyi "
          "incelemek için ek bir deneyde her yöntemin çıktısının parlaklık kanalına bir son işlem süzgeci "
          "uygulandı. Adaylar süzgeçsiz, 3×3 ve 5×5 ortanca süzgeç (medyan süzgeç, median filter) ve 5×5 "
          "Gauss süzgeçtir (σ = 1). Ortanca süzgeç aykırı pikselleri, Gauss süzgeç ise ince taneli "
          "gürültüyü yumuşatır."),
    ("h2", "metrikler", "Performans Metrikleri"),
    ("p", "Yöntemler iki referanslı (PSNR, SSIM) ve bir referanssız (NIQE) ölçütle ve işlem süresiyle "
          "değerlendirildi. Referanslı ölçütler iyileştirilmiş imgeyi (K) normal ışıklı referansla (I) "
          "karşılaştırır. PSNR (dB, yüksek değer iyi), piksel düzeyindeki ortalama karesel hatadan (MSE) "
          "hesaplanır (Denklem @denklem:mse ve @denklem:psnr). MSE, RGB'nin üç kanalı ve bütün pikseller "
          "üzerinden tek bir ortalama olarak alındı; veri aralığı 0–255'tir."),
    ("denklem", "mse"),
    ("denklem", "psnr"),
    ("p", "SSIM (yüksek değer iyi) iki imgenin yerel parlaklık, karşıtlık ve yapı benzerliğini birlikte "
          "ölçer {wang2004ssim}. Denklem @denklem:ssim'de x ve y aynı konumdaki iki pencereyi; μ "
          "ortalamaları, σ<sup>2</sup> değişintileri, σ<sub>xy</sub> ortak değişintiyi, C<sub>1</sub> ve "
          "C<sub>2</sub> ise küçük sabitleri gösterir. SSIM her renk kanalında ayrı hesaplanıp ortalandı; "
          "σ = 1,5 Gauss ağırlıklı pencere ve popülasyon kovaryansı kullanıldı, alt örnekleme yapılmadı "
          "(scikit-image 0.26). PSNR ile SSIM arasındaki ilişki çeşitli bozulma türleri için incelenmiş ve "
          "iki ölçütün benzer ve farklı yönleri ortaya konmuştur {hore2010}."),
    ("denklem", "ssim"),
    ("p", "Gerçek kullanımda referans imge bulunmadığından referanssız bir ölçüt de kullanıldı. NIQE "
          "(düşük değer iyi), doğal imgelerin yerel istatistiklerinden öğrenilmiş çok değişkenli Gauss "
          "modeli (ν<sub>1</sub>, Σ<sub>1</sub>) ile test imgesinden kestirilen model (ν<sub>2</sub>, "
          "Σ<sub>2</sub>) arasındaki uzaklığı Denklem @denklem:niqe'deki gibi hesaplar {mittal2013niqe}. "
          "pyiqa 0.1.17 kütüphanesinin MATLAB uyumlu niqe_matlab sürümü kullanıldı; karşılaştırma için "
          "normal ışıklı referans imgelerin NIQE değeri de verildi."),
    ("denklem", "niqe"),
    ("p", "İşlem süresi (ms, düşük değer iyi), yöntem başına bir ısınma çalıştırmasından sonra her imgede "
          "10 tekrarın medyanıdır; renk dönüşümleri dahil, dosya okuma/yazma ve model yükleme hariçtir. "
          "Bütün süreler, Zero-DCE dahil, CPU'da ve tek oturumda ölçüldü. Ortalamalar arasındaki "
          "farkların rastlantıyla açıklanıp açıklanamayacağını görmek için her ölçütte ortalaması en iyi "
          "olan yöntem diğerleriyle eşli Wilcoxon işaretli sıra testiyle karşılaştırıldı. Test eşlidir "
          "(iki yöntem aynı imgelerde ölçülür) ve dağılım varsaymaz; her ölçütte altı karşılaştırma "
          "yapıldığı için p değerleri Holm–Bonferroni yöntemiyle düzeltildi (α = 0,05)."),

    # ------------------------------------------------------------------ 3. Deneysel Bulgular
    ("h1", "bulgular_ana", "Deneysel Bulgular"),
    ("p", "Bu bölümde önce deney düzeni ve parametre seçimi, ardından eval15 üzerindeki sonuçlar "
          "verilmiştir. Tablolarda eval15 üzerindeki ortalama ± standart sapma verilmiştir; imge başına "
          "değerler CSV dosyalarında saklandı."),
    ("h2", "kurulum", "Deneysel Kurulumlar"),
    ("p", "Bütün yöntemler aynı veri bölümleri, aynı ölçüt kodu ve aynı donanımla değerlendirildi. "
          "Parametreli yöntemlerde parametre, our485 üzerinde ızgara aramayla ortalama PSNR'ı en yüksek "
          "yapan değer olarak seçildi; en iyi değer ızgaranın ucuna düştüğünde aralık genişletildi. "
          "Gürültü süzgeci, yöntemin parametresi süzgeçsiz seçildikten sonra ikinci bir aşamada aynı "
          "ölçütle seçildi. YCbCr ek deneyinde parametreler aynı yolla yeniden seçildi. Denenen ve seçilen "
          "değerler Tablo @tablo:param'de verilmiştir."),
    ("tablo", "param",
     "Parametre seçimi: our485 üzerinde ızgara aramayla denenen ve seçilen değerler (ölçüt: ortalama "
     "PSNR)."),
    ("p", "Kod Python 3.13 ile yazıldı; OpenCV 5.0, NumPy 2.5, scikit-image 0.26 ve PyTorch 2.14 "
          "kullanıldı. Deneyler Intel Core i5-10300H işlemcili (4 çekirdek, 8 iş parçacığı), 15,8 GB "
          "RAM'li bir dizüstü bilgisayarda, şarjda ve yüksek performans güç planında yapıldı. Zero-DCE'nin "
          "ek eğitimi NVIDIA GTX 1650 Ti (4 GB) GPU'da 85 dakika sürdü (512×512'ye boyutlandırılmış "
          "imgeler, yığın boyutu 8, Adam, öğrenme oranı 10<sup>−4</sup>, 100 epoch). Zero-DCE için "
          "yazarların resmî gerçekleştirimi (github.com/Li-Chongyi/Zero-DCE, commit e0f4adc; yalnızca "
          "ticari olmayan kullanım), NIQE için pyiqa 0.1.17 kullanıldı."),
    ("p", "Her sonuç, kodun hangi git sürümüyle üretildiğini kaydeder. Kod ve yapılandırma dosyaları "
          "GitHub deposunda (github.com/yunusemec/dusuk-isik-iyilestirme) tutuldu ve her güncellemede "
          "GitHub Actions üzerinde otomatik birim testlerinden geçti. Bunlara ek olarak yöntemleri "
          "etkileşimli denemek için bir web arayüzü (yüklenen imgede seçilen yöntemleri öncesi/sonrası "
          "olarak yan yana gösterir; ölçütleri ve parlaklık histogramını hesaplar) ve yöntemleri derste "
          "olduğu gibi küçük bir sayısal örnek, döngülü ve vektörel gerçekleştirimle anlatan bir Jupyter "
          "defteri hazırlandı. İkisi de rapordaki sayıları üretmek için kullanılmadı."),
    ("h2", "bulgular", "Bulgular"),
    ("h3", "anasonuc", "Ana Sonuçlar"),
    ("p", "Tablo @tablo:ana, süzgeçsiz ve HSV-V kanalında çalışan yöntemlerin eval15 sonuçlarını verir. "
          "Referanslı ölçütlerde iki farklı kazanan çıktı: PSNR'da en basit yöntem olan gama düzeltme "
          "(16,88 dB), SSIM ve NIQE'de ise Zero-DCE (0,559 ve 8,22) öndedir. Klasik yöntemler imgeyi "
          "referansa yakın bir parlaklığa taşımakta ama gürültüyü de büyütmektedir; Zero-DCE gürültüyü "
          "daha az büyütmekte ama imgeyi referanstan daha karanlık bırakmaktadır."),
    ("tablo", "ana",
     "eval15 sonuçları (15 imge, ortalama ± standart sapma; süzgeçsiz, HSV-V kanalı). ↑ yüksek, ↓ düşük "
     "değer daha iyidir; her ölçütte en iyi değer kalın yazılmıştır."),
    ("p", "Bütün yöntemler PSNR'ı taban çizgisine göre 7–9 dB, SSIM'i 0,19'dan 0,39–0,56'ya yükseltti. "
          "Klasik yöntemler arasındaki PSNR farkı 1,3 dB'yi geçmemektedir. Bu fark eval15'teki imgeler "
          "arası standart sapmanın (2–3 dB) yarısından küçüktür; yani 15 imgelik test kümesinde sıralama "
          "kesin değildir (Bölüm @bolum:anlamlilik'deki eşli testler bunu doğrulamaktadır). Zero-DCE'nin "
          "PSNR'ı düşük ama standart sapması en yüksektir (4,27 dB): bazı imgelerde çok iyi, en karanlık "
          "imgelerde ise yetersiz parlaklık nedeniyle zayıftır."),
    ("p", "NIQE'de iyileştirmesiz imge (5,72) bütün yöntemlerden daha iyi görünmektedir. Bu bir ölçüt "
          "yapaylığıdır: neredeyse siyah bir imgede yerel istatistikler düzdür ve NIQE'nin doğal imge "
          "modeline yakın düşer. Bu yüzden NIQE yalnızca iyileştirilmiş imgeler arasında karşılaştırma "
          "için yorumlandı."),
    ("h3", "gorsel", "Görsel Karşılaştırma"),
    ("p", "Şekil @sekil:gorsel, eval15'ten ortalama parlaklığa göre en karanlık (493), ortanca (547) ve en "
          "aydınlık (1) imgeyi gösterir; seçim kuralı sonuçlara bakılmadan sabitlendi. Her imgenin altında "
          "aynı bölgeden büyütülmüş bir kesit yer alır."),
    ("p", "Kesitlerde klasik yöntemlerin hepsinde renkli, ince taneli gürültü belirgindir; en çok gama ve "
          "HE'de görülür. Zero-DCE'nin çıktısı daha temiz ama referanstan daha karanlık ve daha az "
          "doygundur. Bu gözlem tablodaki durumu açıklar: piksel düzeyinde hata ölçen PSNR, parlaklığı "
          "referansa yaklaştıran klasik yöntemleri ödüllendirir; yapısal benzerliği ölçen SSIM ve "
          "doğallığı ölçen NIQE ise gürültüyü daha az büyüten Zero-DCE'yi."),
    ("sekil", "gorsel", "figures/visual_comparison.png", 17.0,
     "eval15'te görsel karşılaştırma. Soldan sağa: düşük ışıklı giriş, gama, HE, CLAHE, SSR, MSR, Zero-DCE "
     "(hazır ağırlık) ve normal ışıklı referans. Satırlar: en karanlık (493), ortanca (547) ve en aydınlık "
     "(1) imge; her imgenin altında sarı kutudaki bölgenin büyütülmüş kesiti."),
    ("p", "Şekil @sekil:hist, ortanca imgede (547) her yöntemin parlaklık (V) histogramını referansın "
          "histogramıyla üst üste gösterir. Gama dağılımı 100–150 aralığına sıkıştırmakta; HE ve CLAHE "
          "düzgüne yakın bir dağılım üretmekte; SSR ve MSR ise dağılımı referanstan belirgin biçimde "
          "parlak bir tepeye (≈ 200) taşımaktadır. Hazır ağırlıklı Zero-DCE'nin dağılımı şekil olarak "
          "referansa en yakın olanıdır ama biraz soldadır, yani daha karanlıktır; our485'te yeniden "
          "eğitilen model ise ≈ 180'de dar ve aşırı parlak bir tepe üretmektedir. Ortalama parlaklığı "
          "tutturmak PSNR'ı, dağılımın şeklini korumak ise SSIM'i belirlemektedir."),
    ("sekil", "hist", "figures/analiz_histogram.png", 14.0,
     "eval15'teki ortanca parlaklıklı imgede (547) parlaklık histogramları (8 düzeylik kutular). Açık gri: "
     "normal ışıklı referansın histogramı; düşük ışık panelinin tepesi ölçeğe sığması için kırpıldı."),
    ("h3", "suzgecetkisi", "Gürültü Süzgecinin Etkisi"),
    ("p", "Tablo @tablo:suzgec, our485'te seçilen son işlem süzgeciyle elde edilen eval15 sonuçlarını "
          "verir. Süzgeç en çok histogram tabanlı yöntemlere yaradı: HE ve CLAHE'de SSIM 0,07 arttı, NIQE "
          "0,5 iyileşti ve maliyet imge başına yalnızca 7 ms oldu. Retinex yöntemlerinde PSNR biraz arttı "
          "ama NIQE kötüleşti; Retinex çıktısı zaten düşük karşıtlıklı olduğundan yumuşatma imgeyi "
          "doğallıktan daha da uzaklaştırmaktadır. Gamada ve hazır ağırlıklı Zero-DCE'de hiçbir süzgeç "
          "PSNR'ı artırmadı. Süzgeç seçilen beş yöntemin hepsinde Gauss süzgecin ortanca süzgeçten iyi "
          "çıkması, gürültünün tuz-biber tipi ayrık piksellerden değil, ince taneli sensör gürültüsünden "
          "oluştuğunu göstermektedir."),
    ("tablo", "suzgec",
     "Seçilen son işlem süzgeciyle eval15 sonuçları. Süzgeç our485'te seçildi; gama ve hazır ağırlıklı "
     "Zero-DCE için süzgeçsiz seçenek seçildiğinden kalite değerleri Tablo @tablo:ana ile aynıdır, süreler "
     "ayrı bir ölçümden gelir."),
    ("h3", "renkuzayi", "Renk Uzayının Etkisi"),
    ("p", "Tablo @tablo:ycbcr, klasik yöntemlerin YCbCr'nin Y kanalında çalıştırıldığı ek deneyin "
          "sonuçlarını verir. Y kanalında çalışmak bütün klasik yöntemlerde SSIM'i ve NIQE'yi iyileştirdi; "
          "en büyük kazanç gamadadır (SSIM 0,475 → 0,673, NIQE 9,86 → 7,17). YCbCr'de çalışan gama "
          "düzeltme, SSIM ve NIQE'de Zero-DCE'yi de geçti. Olası açıklama şudur: HSV'de V artarken "
          "doygunluk sabit kaldığından renk kanallarındaki gürültü de aynı oranda büyür; YCbCr'de ise Cb "
          "ve Cr sabit kaldığından parlaklık artınca renk farkları göreli olarak küçülür ve renkli gürültü "
          "bastırılır. Buna karşılık PSNR, HE, SSR ve MSR'de 1,3–2,9 dB düştü; bu yöntemlerde imge "
          "referanstan daha soluk kaldı."),
    ("tablo", "ycbcr",
     "Klasik yöntemlerin YCbCr'nin Y kanalında çalıştırıldığı ek deney (parametreler our485'te yeniden "
     "seçildi; süzgeçsiz)."),
    ("h3", "parametre", "Parametre Seçimine Dair Gözlemler"),
    ("p", "PSNR'a göre yapılan seçim yerel yöntemleri küresel davranışa itti. CLAHE'de en iyi karo düzeni "
          "1×1 çıktı (Şekil @sekil:clahe); bu, karo yapısını ortadan kaldırıp CLAHE'yi kırpmalı bir "
          "küresel HE'ye dönüştürür (en iyi yerel ayar olan clip = 8 ve 4×4, our485'te 2,5 dB daha düşük "
          "kaldı). SSR'de PSNR σ arttıkça yükseldi ve σ ≈ 500'den sonra düzleşti (Şekil @sekil:ssr); bu "
          "ölçekte Gauss çevre işlevi imge ortalamasına yaklaşır ve SSR fiilen bir logaritmik germeye "
          "dönüşür. Her iki sonuç da LOL'deki normal ışıklı referansların düşük ışıklı imgeden esas olarak "
          "küresel parlaklıkla ayrıldığını, PSNR'ın da bu küresel farkı ödüllendirdiğini göstermektedir. "
          "Yerel karşıtlık artışı görsel olarak değerli olsa bile PSNR'da cezalandırılmaktadır."),
    ("sekil", "clahe", "figures/grid_clahe_params.png", 16.0,
     "CLAHE'nin our485 üzerindeki ortalama PSNR (sol) ve SSIM (sağ) değerleri; satırlar clipLimit, "
     "sütunlar karo sayısı. PSNR'ın en iyisi clip = 16 ve 1×1 karoda, SSIM'in en iyisi clip = 4 ve 1×1 "
     "karodadır; iki ölçüt de karo sayısı arttıkça düşmektedir."),
    ("sekil", "ssr", "figures/grid_ssr_params.png", 12.0,
     "SSR'nin our485 üzerindeki ortalama PSNR ve SSIM değerlerinin Gauss ölçeği σ'ya göre değişimi. İki "
     "ölçüt de σ ≈ 500'den sonra sabitlenmektedir."),
    ("h3", "sure", "İşlem Süresi"),
    ("p", "Nokta işlemleri ve histogram tabanlı yöntemler imge başına 8–9 ms'de çalıştı; bu, 400×600 "
          "imgelerde saniyede 100'den fazla kare demektir. MSR 140 ms, SSR 371 ms sürdü; SSR'nin süresini "
          "seçilen çok büyük σ'nın gerektirdiği geniş Gauss çekirdeği belirlemektedir. Zero-DCE CPU'da "
          "yaklaşık 300 ms sürdü. Şekil @sekil:hiz kaliteyi ve hızı birlikte göstermektedir."),
    ("sekil", "hiz", "figures/analiz_kalite_hiz.png", 15.0,
     "Yöntemlerin eval15 ortalama PSNR (sol) ve NIQE (sağ) değerleri ile CPU işlem süresi (log ölçek). "
     "NIQE ekseni ters çevrildi; iki panelde de yukarı daha iyi, sol daha hızlı demektir. Mavi: klasik "
     "yöntemler, turuncu: Zero-DCE."),
    ("p", "Gama hem en hızlı yöntem hem de PSNR'da en üsttedir; Zero-DCE NIQE'de en iyidir ama gamadan "
          "yaklaşık 40 kat yavaştır. Retinex yöntemleri ise iki eksende de baskın değildir: Zero-DCE kadar "
          "yavaştırlar ve nokta işlemlerinden daha iyi değildirler. Ölçüm sırasında PyTorch'ta alt-normal "
          "kayan noktalı sayıların çıkarımı 29 kat yavaşlattığı (8,7 s) fark edildi; bunlar sıfıra "
          "yuvarlanınca çıktı piksel düzeyinde değişmeden süre 0,3 s'ye indi. Raporlanan süreler bu "
          "düzeltmeyle alındı."),
    ("h3", "anlamlilik", "İstatistiksel Anlamlılık"),
    ("p", "Tablo @tablo:wilcoxon, her ölçütte ortalaması en iyi olan yöntemin diğerleriyle eşli Wilcoxon "
          "testi sonuçlarını verir. Analiz yeni bir deney değildir; Tablo @tablo:ana'yi üreten "
          "çalıştırmanın imge başına sonuçlarından hesaplandı."),
    ("tablo", "wilcoxon",
     "Her ölçütte en iyi yöntem ile diğerleri arasındaki ortalama fark; parantez içinde en iyi yöntemin "
     "üstün olduğu imge sayısı ve Holm düzeltmeli p değeri. p < 0,05 olan farklar anlamlıdır."),
    ("p", "Sonuç iki yönlüdür. Zero-DCE'nin SSIM ve NIQE'deki üstünlüğü bütün klasik yöntemlere karşı "
          "anlamlıdır: SSIM'de ve NIQE'de 15 imgenin en az 14'ünde klasik yöntemlerden iyidir. Buna "
          "karşılık gamanın PSNR'daki önceliği yalnızca hazır ağırlıklı Zero-DCE'ye karşı anlamlıdır; "
          "klasik yöntemler arasındaki PSNR sıralaması bu test kümesiyle ayırt edilememektedir. İmge "
          "başına en iyi yöntem sayıldığında da aynı tablo görülür: SSIM'de 15 imgenin 10'unda, NIQE'de "
          "9'unda en iyi sonuç hazır Zero-DCE'den gelirken PSNR'da hiçbir yöntem çoğunluğu alamamaktadır "
          "(gama 5, SSR 3 imge). Şekil @sekil:dagilim imge başına dağılımları gösterir: yöntemler "
          "arasındaki fark, aynı yöntemin farklı imgelerdeki değişkenliğinden küçüktür. Burada “anlamlı "
          "değil”, farkın sıfır olduğu anlamına gelmez; 15 imgelik örneklemle ayırt edilemediği anlamına "
          "gelir."),
    ("sekil", "dagilim", "figures/analiz_goruntu_basina.png", 16.0,
     "eval15'te imge başına PSNR (sol) ve SSIM (sağ) dağılımı. Kutular çeyrekler arası aralığı, kalın "
     "çizgi ortancayı, noktalar tek tek imgeleri gösterir."),

    # ------------------------------------------------------------------ 4. Tartışma ve Sonuçlar
    ("h1", "tartisma", "Tartışma ve Sonuçlar"),
    ("p", "LOL veri setinde beş klasik yöntem ve Zero-DCE aynı protokolle karşılaştırıldı. PSNR'da gama "
          "düzeltme (16,88 dB), SSIM ve NIQE'de Zero-DCE (0,559 ve 8,22) en iyi sonucu verdi; yani tek bir "
          "ölçüt yöntemleri sıralamaya yetmemektedir. Bu ayrışma beklenmedik değildir: Blau ve Michaeli, "
          "bozulma ölçütleriyle (ör. PSNR, SSIM) ölçülen sadakat ile algısal kalitenin birbiriyle "
          "çeliştiğini, ortalama bozulma azaldıkça çıktının gerçek imgelerden ayırt edilme olasılığının "
          "arttığını matematiksel olarak göstermiştir {blau2018}. Bulgularımız bu ödünleşimle uyumludur: "
          "piksel hatasını en aza indiren gama düzeltme, doğallığı ölçen NIQE'de Zero-DCE'nin gerisinde "
          "kaldı. Eşli testler, Zero-DCE'nin yapısal benzerlik ve doğallıktaki üstünlüğünün anlamlı, "
          "klasik yöntemler arasındaki PSNR farklarının ise anlamsız olduğunu gösterdi."),
    ("p", "En çarpıcı bulgu, işlemin hangi parlaklık kanalında yapıldığının yöntem seçimi kadar önemli "
          "olmasıdır: YCbCr'nin Y kanalına uygulanan gama düzeltme, imge başına 7 ms'lik maliyetle SSIM ve "
          "NIQE'de Zero-DCE'yi geçti. Bu bulgu literatürle de uyumludur: Yan vd. HSV'ye geçişin belirgin "
          "kırmızı ve siyah gürültü yapaylıkları getirdiğini belirtmiştir {yan2025hvi}; LIME de gürültüyü "
          "YCbCr'nin Y kanalında giderir {guo2017lime}. Klasik yöntemlerin temel zayıflığı gürültünün "
          "büyümesidir; basit bir Gauss süzgeci histogram tabanlı yöntemlerde SSIM'i yaklaşık 0,07 "
          "artırdı. Bu, KinD ve LIME gibi yöntemlerin gürültüyü iyileştirmenin ayrılmaz bir parçası olarak "
          "ele almasıyla örtüşmektedir {zhang2019kind,guo2017lime}. Ayrıca PSNR'a göre yapılan parametre "
          "seçimi CLAHE'yi ve SSR'yi yerel olmaktan çıkarıp küresel düzeltmeye dönüştürdü; tek bir "
          "referanslı ölçüte göre yapılan ayar yöntemin karakterini değiştirebilmektedir."),
    ("p", "Çalışmanın sınırlılıkları da vardır. Test kümesi 15 imgedir ve klasik yöntemler arasındaki PSNR "
          "farkları eşli testlerde anlamlı çıkmadı. Parametreler yalnızca PSNR'a göre seçildi; SSIM ya da "
          "algısal bir ölçütle seçim farklı ayarlar verebilirdi. Tek veri seti (LOL) kullanıldığından "
          "sonuçlar başka sensörlere ve sahnelere genellenmeyebilir. NIQE çok karanlık imgelerde güvenilir "
          "değildir. Zero-DCE'nin ek eğitimi kaynak sınırı nedeniyle 200 yerine 100 epoch sürdü."),
    ("p", "Gelecek çalışmada parametrelerin SSIM ya da algısal bir ölçütle seçilmesi, farklı sensörlerle "
          "çekilmiş daha büyük test kümeleri kullanılması ve iyileştirme ile gürültü gidermenin birlikte "
          "ele alınması önerilir."),

    ("kaynakca", "KAYNAKLAR"),
]

# ---------------------------------------------------------------------------
# Kaynakça (IEEE). Künyeler Crossref kayıtlarıyla doğrulandı (gorev4_literatur_birlesik.md).
# ---------------------------------------------------------------------------
_CVPR = "<i>Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR)</i>"
_TIP = "<i>IEEE Trans. Image Process.</i>"

KAYNAKLAR = {
    "gonzalez2018": "R. C. Gonzalez and R. E. Woods, <i>Digital Image Processing</i>, 4th ed. New York, NY, "
                    "USA: Pearson, 2018.",
    "pizer1987": "S. M. Pizer et al., “Adaptive histogram equalization and its variations,” <i>Comput. "
                 "Vis. Graph. Image Process.</i>, vol. 39, no. 3, pp. 355–368, 1987, "
                 "doi: 10.1016/S0734-189X(87)80186-X.",
    "zuiderveld1994": "K. Zuiderveld, “Contrast limited adaptive histogram equalization,” in <i>Graphics "
                      "Gems IV</i>, P. S. Heckbert, Ed. San Diego, CA, USA: Academic Press, 1994, "
                      "pp. 474–485, doi: 10.1016/B978-0-12-336156-1.50061-6.",
    "kim1997": "Y.-T. Kim, “Contrast enhancement using brightness preserving bi-histogram equalization,” "
               "<i>IEEE Trans. Consum. Electron.</i>, vol. 43, no. 1, pp. 1–8, 1997, "
               "doi: 10.1109/30.580378.",
    "chang2018": "Y. Chang, C. Jung, P. Ke, H. Song, and J. Hwang, “Automatic contrast-limited adaptive "
                 "histogram equalization with dual gamma correction,” <i>IEEE Access</i>, vol. 6, "
                 "pp. 11782–11792, 2018, doi: 10.1109/ACCESS.2018.2797872.",
    "huang2013": "S.-C. Huang, F.-C. Cheng, and Y.-S. Chiu, “Efficient contrast enhancement using adaptive "
                 "gamma correction with weighting distribution,” " + _TIP + ", vol. 22, no. 3, "
                 "pp. 1032–1041, 2013, doi: 10.1109/TIP.2012.2226047.",
    "rahman2016": "S. Rahman, M. M. Rahman, M. Abdullah-Al-Wadud, G. D. Al-Quaderi, and M. Shoyaib, “An "
                  "adaptive gamma correction for image enhancement,” <i>EURASIP J. Image Video "
                  "Process.</i>, vol. 2016, no. 1, Art. no. 35, 2016, doi: 10.1186/s13640-016-0138-1.",
    "han2023": "Y. Han et al., “Low-illumination road image enhancement by fusing Retinex theory and "
               "histogram equalization,” <i>Electronics</i>, vol. 12, no. 4, Art. no. 990, 2023, "
               "doi: 10.3390/electronics12040990.",
    "land1971": "E. H. Land and J. J. McCann, “Lightness and retinex theory,” <i>J. Opt. Soc. Am.</i>, "
                "vol. 61, no. 1, pp. 1–11, 1971, doi: 10.1364/JOSA.61.000001.",
    "jobson1997a": "D. J. Jobson, Z. Rahman, and G. A. Woodell, “Properties and performance of a "
                   "center/surround retinex,” " + _TIP + ", vol. 6, no. 3, pp. 451–462, 1997, "
                   "doi: 10.1109/83.557356.",
    "jobson1997b": "D. J. Jobson, Z. Rahman, and G. A. Woodell, “A multiscale retinex for bridging the gap "
                   "between color images and the human observation of scenes,” " + _TIP + ", vol. 6, "
                   "no. 7, pp. 965–976, 1997, doi: 10.1109/83.597272.",
    "wang2013npe": "S. Wang, J. Zheng, H.-M. Hu, and B. Li, “Naturalness preserved enhancement algorithm "
                   "for non-uniform illumination images,” " + _TIP + ", vol. 22, no. 9, "
                   "pp. 3538–3548, 2013, doi: 10.1109/TIP.2013.2261309.",
    "fu2016srie": "X. Fu, D. Zeng, Y. Huang, X.-P. Zhang, and X. Ding, “A weighted variational model for "
                  "simultaneous reflectance and illumination estimation,” in <i>Proc. IEEE Conf. "
                  "Comput. Vis. Pattern Recognit. (CVPR)</i>, 2016, pp. 2782–2790, "
                  "doi: 10.1109/CVPR.2016.304.",
    "guo2017lime": "X. Guo, Y. Li, and H. Ling, “LIME: Low-light image enhancement via illumination map "
                   "estimation,” " + _TIP + ", vol. 26, no. 2, pp. 982–993, 2017, "
                   "doi: 10.1109/TIP.2016.2639450.",
    "li2018robust": "M. Li, J. Liu, W. Yang, X. Sun, and Z. Guo, “Structure-revealing low-light image "
                    "enhancement via robust Retinex model,” " + _TIP + ", vol. 27, no. 6, "
                    "pp. 2828–2841, 2018, doi: 10.1109/TIP.2018.2810539.",
    "rasheed2022": "M. T. Rasheed, G. Guo, D. Shi, H. Khan, and X. Cheng, “An empirical study on Retinex "
                   "methods for low-light image enhancement,” <i>Remote Sens.</i>, vol. 14, no. 18, "
                   "Art. no. 4608, 2022, doi: 10.3390/rs14184608.",
    "katircioglu2021": "F. Katırcıoğlu, “Düşük-ışıklı renkli görüntülerin iyileştirilmesinde kullanılan "
                       "Retineks algoritmalarının karşılaştırmalı analizi,” <i>Mühendislik Bilimleri ve "
                       "Araştırmaları Dergisi</i>, vol. 3, no. 2, pp. 188–206, 2021, "
                       "doi: 10.46387/bjesr.955356.",
    "lore2017": "K. G. Lore, A. Akintayo, and S. Sarkar, “LLNet: A deep autoencoder approach to natural "
                "low-light image enhancement,” <i>Pattern Recognit.</i>, vol. 61, pp. 650–662, 2017, "
                "doi: 10.1016/j.patcog.2016.06.008.",
    "wei2018": "C. Wei, W. Wang, W. Yang, and J. Liu, “Deep Retinex decomposition for low-light "
               "enhancement,” in <i>Proc. Brit. Mach. Vis. Conf. (BMVC)</i>, 2018. [Online]. Available: "
               "https://arxiv.org/abs/1808.04560",
    "zhang2019kind": "Y. Zhang, J. Zhang, and X. Guo, “Kindling the darkness: A practical low-light image "
                     "enhancer,” in <i>Proc. 27th ACM Int. Conf. Multimedia (MM)</i>, 2019, "
                     "pp. 1632–1640, doi: 10.1145/3343031.3350926.",
    "jiang2021": "Y. Jiang et al., “EnlightenGAN: Deep light enhancement without paired supervision,” "
                 + _TIP + ", vol. 30, pp. 2340–2349, 2021, doi: 10.1109/TIP.2021.3051462.",
    "guo2020zdce": "C. Guo et al., “Zero-reference deep curve estimation for low-light image "
                   "enhancement,” in " + _CVPR + ", 2020, pp. 1777–1786, "
                   "doi: 10.1109/CVPR42600.2020.00185.",
    "li2022zdcepp": "C. Li, C. Guo, and C. C. Loy, “Learning to enhance low-light image via "
                    "zero-reference deep curve estimation,” <i>IEEE Trans. Pattern Anal. Mach. "
                    "Intell.</i>, vol. 44, no. 8, pp. 4225–4238, 2022, doi: 10.1109/TPAMI.2021.3063604.",
    "liu2021ruas": "R. Liu, L. Ma, J. Zhang, X. Fan, and Z. Luo, “Retinex-inspired unrolling with "
                   "cooperative prior architecture search for low-light image enhancement,” in " + _CVPR
                   + ", 2021, pp. 10556–10565, doi: 10.1109/CVPR46437.2021.01042.",
    "ma2022sci": "L. Ma, T. Ma, R. Liu, X. Fan, and Z. Luo, “Toward fast, flexible, and robust low-light "
                 "image enhancement,” in " + _CVPR + ", 2022, pp. 5627–5636, "
                 "doi: 10.1109/CVPR52688.2022.00555.",
    "cai2023retinexformer": "Y. Cai, H. Bian, J. Lin, H. Wang, R. Timofte, and Y. Zhang, “Retinexformer: "
                            "One-stage Retinex-based transformer for low-light image enhancement,” in "
                            "<i>Proc. IEEE/CVF Int. Conf. Comput. Vis. (ICCV)</i>, 2023, pp. 12470–12479, "
                            "doi: 10.1109/ICCV51070.2023.01149.",
    "yan2025hvi": "Q. Yan et al., “HVI: A new color space for low-light image enhancement,” in "
                  + _CVPR + ", 2025, pp. 5678–5687, doi: 10.1109/CVPR52734.2025.00533.",
    "cai2018sice": "J. Cai, S. Gu, and L. Zhang, “Learning a deep single image contrast enhancer from "
                   "multi-exposure images,” " + _TIP + ", vol. 27, no. 4, pp. 2049–2062, 2018, "
                   "doi: 10.1109/TIP.2018.2794218.",
    "wang2020review": "W. Wang, X. Wu, X. Yuan, and Z. Gao, “An experiment-based review of low-light "
                      "image enhancement methods,” <i>IEEE Access</i>, vol. 8, pp. 87884–87917, 2020, "
                      "doi: 10.1109/ACCESS.2020.2992749.",
    "liu2021bench": "J. Liu, D. Xu, W. Yang, M. Fan, and H. Huang, “Benchmarking low-light image "
                    "enhancement and beyond,” <i>Int. J. Comput. Vis.</i>, vol. 129, no. 4, "
                    "pp. 1153–1184, 2021, doi: 10.1007/s11263-020-01418-8.",
    "guo2023heliyon": "J. Guo, J. Ma, Á. F. García-Fernández, Y. Zhang, and H. Liang, “A survey "
                      "on image enhancement for low-light images,” <i>Heliyon</i>, vol. 9, no. 4, "
                      "Art. no. e14558, 2023, doi: 10.1016/j.heliyon.2023.e14558.",
    "tian2023": "Z. Tian et al., “A survey of deep learning-based low-light image enhancement,” "
                "<i>Sensors</i>, vol. 23, no. 18, Art. no. 7763, 2023, doi: 10.3390/s23187763.",
    "li2022survey": "C. Li et al., “Low-light image and video enhancement using deep learning: A "
                    "survey,” <i>IEEE Trans. Pattern Anal. Mach. Intell.</i>, vol. 44, no. 12, "
                    "pp. 9396–9416, 2022, doi: 10.1109/TPAMI.2021.3126387.",
    "wang2004ssim": "Z. Wang, A. C. Bovik, H. R. Sheikh, and E. P. Simoncelli, “Image quality assessment: "
                    "From error visibility to structural similarity,” " + _TIP + ", vol. 13, no. 4, "
                    "pp. 600–612, 2004, doi: 10.1109/TIP.2003.819861.",
    "mittal2013niqe": "A. Mittal, R. Soundararajan, and A. C. Bovik, “Making a ‘completely blind’ "
                      "image quality analyzer,” <i>IEEE Signal Process. Lett.</i>, vol. 20, no. 3, "
                      "pp. 209–212, 2013, doi: 10.1109/LSP.2012.2227726.",
    "hore2010": "A. Horé and D. Ziou, “Image quality metrics: PSNR vs. SSIM,” in <i>Proc. 20th Int. "
                "Conf. Pattern Recognit. (ICPR)</i>, 2010, pp. 2366–2369, doi: 10.1109/ICPR.2010.579.",
    "blau2018": "Y. Blau and T. Michaeli, “The perception-distortion tradeoff,” in " + _CVPR + ", 2018, "
                "pp. 6228–6237, doi: 10.1109/CVPR.2018.00652.",
}
