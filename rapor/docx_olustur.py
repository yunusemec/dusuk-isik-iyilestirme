"""Makaleyi hocanın örnek raporunu şablon alarak Word (.docx) olarak üretir (K-55).

Şablondan sayfa düzeni (A4, kenar boşlukları), tema, yazı tipi tablosu ve stiller alınır;
gövde icerik.py'deki bloklardan baştan yazılır. Şablondaki öğrenci bilgileri ve görseller
çıktıya taşınmaz.

Çalıştırma (repo kökünden):
    python rapor/docx_olustur.py --sablon ../gorevler/ornek_rapor_hoca.docx --cikti rapor/makale.docx
"""
import argparse
import datetime as dt
import io
import re
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import icerik  # noqa: E402

KOK = Path(__file__).resolve().parents[1]

# Sayfa: A4, sol/sağ kenar 1134 twip (2 cm) -> metin genişliği 9638 twip
METIN_GENISLIGI = 11906 - 2 * 1134
EMU_CM = 360000
TWIP_CM = 567
GORSEL_EN_FAZLA_PX = 2400  # çok büyük PNG'ler bu genişliğe küçültülür

# ---------------------------------------------------------------------------
# Türkçe ek seçimi (Tablo 2'de, Şekil 3'te, Denklem (6)'daki ...)
# ---------------------------------------------------------------------------
_BIRLER = {1: "bir", 2: "iki", 3: "üç", 4: "dört", 5: "beş", 6: "altı", 7: "yedi", 8: "sekiz", 9: "dokuz"}
_ONLAR = {10: "on", 20: "yirmi", 30: "otuz", 40: "kırk", 50: "elli", 60: "altmış", 70: "yetmiş",
          80: "seksen", 90: "doksan"}
_INCE, _KALIN, _SERT = set("eiöü"), set("aıou"), set("çfhkpsşt")

_EK_KALIP = re.compile(r"'(nin|nın|nun|nün|yi|yı|yu|yü|ye|ya|den|dan|ten|tan|de|da|te|ta|"
                       r"in|ın|un|ün|i|ı|u|ü|e|a)(ki)?")
_EK_TURU = {}
for _tur, _bicimler in {"de": "de da te ta", "den": "den dan ten tan", "e": "e a ye ya",
                        "i": "i ı u ü yi yı yu yü", "in": "in ın un ün nin nın nun nün"}.items():
    for _b in _bicimler.split():
        _EK_TURU[_b] = _tur


def _son_kelime(n):
    """Sayının okunuşundaki son kelime (ek uyumu buna göre)."""
    if n == 0:
        return "sıfır"
    if n % 10:
        return _BIRLER[n % 10]
    if n % 100:
        return _ONLAR[n % 100]
    return "yüz"


def ek(n, tur):
    """n sayısına gelen Türkçe ek: tur in {de, den, e, i, in}."""
    kelime = _son_kelime(n)
    unlu = [c for c in kelime if c in _INCE | _KALIN][-1]
    ince = unlu in _INCE
    son = kelime[-1]
    unluyle_biter = son in _INCE | _KALIN
    if tur in ("de", "den"):
        sonuc = ("t" if son in _SERT else "d") + ("e" if ince else "a")
        return sonuc + ("n" if tur == "den" else "")
    if tur == "e":
        return ("y" if unluyle_biter else "") + ("e" if ince else "a")
    dortlu = {"e": "i", "i": "i", "a": "ı", "ı": "ı", "o": "u", "u": "u", "ö": "ü", "ü": "ü"}[unlu]
    if tur == "i":
        return ("y" if unluyle_biter else "") + dortlu
    if tur == "in":
        return ("n" if unluyle_biter else "") + dortlu + "n"
    raise ValueError(tur)


# ---------------------------------------------------------------------------
# Numaralandırma ön geçişi
# ---------------------------------------------------------------------------
class Numaralar:
    """Başlık, şekil, tablo, denklem ve kaynak numaralarını blok sırasına göre belirler."""

    def __init__(self, bloklar, kaynaklar):
        self.bolum, self.sekil, self.tablo, self.denklem = {}, {}, {}, {}
        self.baslik_no = {}
        self.kaynak = {}
        sayac = [0, 0, 0]
        for blok in bloklar:
            tur = blok[0]
            if tur in ("h1", "h2", "h3"):
                duzey = int(tur[1]) - 1
                sayac[duzey] += 1
                for i in range(duzey + 1, 3):
                    sayac[i] = 0
                no = ".".join(str(s) for s in sayac[:duzey + 1])
                self.bolum[blok[1]] = no
                self.baslik_no[id(blok)] = no
            elif tur == "sekil":
                self.sekil[blok[1]] = len(self.sekil) + 1
            elif tur == "tablo":
                self.tablo[blok[1]] = len(self.tablo) + 1
            elif tur == "denklem":
                self.denklem[blok[1]] = len(self.denklem) + 1
        # Kaynaklar: metindeki ilk geçiş sırasıyla (başlık ve yazı alanları dahil)
        for metin in self._metinler(bloklar):
            for grup in re.findall(r"\{([a-z0-9_,]+)\}", metin):
                for anahtar in grup.split(","):
                    if anahtar not in kaynaklar:
                        raise KeyError(f"Kaynakçada olmayan atıf: {anahtar}")
                    self.kaynak.setdefault(anahtar, len(self.kaynak) + 1)
        kullanilmayan = set(kaynaklar) - set(self.kaynak)
        if kullanilmayan:
            raise ValueError(f"Metinde atıf yapılmayan kaynaklar: {sorted(kullanilmayan)}")

    @staticmethod
    def _metinler(bloklar):
        for blok in bloklar:
            tur = blok[0]
            if tur in ("p", "anahtar"):
                yield blok[1]
            elif tur == "madde":
                yield from blok[1]
            elif tur in ("sekil",):
                yield blok[4]
            elif tur == "tablo":
                yield blok[2]


def atif_metni(numaralar):
    """[1], [2] ya da [3]–[5] biçiminde IEEE atıfı."""
    numaralar = sorted(set(numaralar))
    parcalar, i = [], 0
    while i < len(numaralar):
        j = i
        while j + 1 < len(numaralar) and numaralar[j + 1] == numaralar[j] + 1:
            j += 1
        if j - i >= 2:
            parcalar.append(f"[{numaralar[i]}]–[{numaralar[j]}]")
        else:
            parcalar.extend(f"[{n}]" for n in numaralar[i:j + 1])
        i = j + 1
    return ", ".join(parcalar)


BOLUNMEZ = {"HSV-V": "HSV\u2011V", "YCbCr-Y": "YCbCr\u2011Y"}


def coz(metin, no):
    """Atıfları ve çapraz başvuruları numaralara çevirir."""
    for eski, yeni in BOLUNMEZ.items():
        metin = metin.replace(eski, yeni)
    metin = re.sub(r"\{([a-z0-9_,]+)\}",
                   lambda m: atif_metni(no.kaynak[k] for k in m.group(1).split(",")), metin)

    def capraz(m):
        tur, etiket = m.group(1), m.group(2)
        if tur == "bolum":
            deger = no.bolum[etiket]
            son = int(deger.split(".")[-1])
            gosterim = deger
        else:
            sozluk = {"sekil": no.sekil, "tablo": no.tablo, "denklem": no.denklem}[tur]
            if etiket not in sozluk:
                raise KeyError(f"Bilinmeyen etiket: {tur}:{etiket}")
            son = sozluk[etiket]
            gosterim = f"({son})" if tur == "denklem" else str(son)
        ek_m = _EK_KALIP.match(metin, m.end())
        if ek_m:
            capraz.atla = ek_m.end() - m.end()
            return gosterim + "'" + ek(son, _EK_TURU[ek_m.group(1)]) + (ek_m.group(2) or "")
        capraz.atla = 0
        return gosterim

    # Çapraz başvuruları ekleriyle birlikte tek tek değiştir
    sonuc, konum = [], 0
    for m in re.finditer(r"@(sekil|tablo|denklem|bolum):([a-z0-9_]+)", metin):
        if m.start() < konum:
            continue
        sonuc.append(metin[konum:m.start()])
        sonuc.append(capraz(m))
        konum = m.end() + capraz.atla
    sonuc.append(metin[konum:])
    return "".join(sonuc)


# ---------------------------------------------------------------------------
# WordprocessingML yardımcıları
# ---------------------------------------------------------------------------
def kosu(metin, kalin=False, italik=False, dikey=None):
    rpr = ""
    if kalin:
        rpr += "<w:b/><w:bCs/>"
    if italik:
        rpr += "<w:i/><w:iCs/>"
    if dikey:
        rpr += f'<w:vertAlign w:val="{dikey}"/>'
    rpr = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
    # U+2011 (bölünmez kısa çizgi) Word'ün kendi öğesiyle yazılır: "HSV-V" satır sonunda bölünmez
    govde = '</w:t><w:noBreakHyphen/><w:t xml:space="preserve">'.join(escape(p) for p in metin.split("\u2011"))
    return f'<w:r>{rpr}<w:t xml:space="preserve">{govde}</w:t></w:r>'


def satir_ici(metin, kalin=False):
    """<b>, <i>, <sub>, <sup> etiketli metni koşulara (run) çevirir."""
    durum = {"b": kalin, "i": False, "sub": False, "sup": False}
    cikti = []
    for parca in re.split(r"(</?(?:b|i|sub|sup)>)", metin):
        if not parca:
            continue
        m = re.fullmatch(r"<(/?)(b|i|sub|sup)>", parca)
        if m:
            durum[m.group(2)] = m.group(1) == ""
            continue
        dikey = "subscript" if durum["sub"] else ("superscript" if durum["sup"] else None)
        cikti.append(kosu(parca, durum["b"], durum["i"], dikey))
    return "".join(cikti)


def paragraf(icerik_xml, stil=None, ek_ppr=""):
    ppr = (f'<w:pStyle w:val="{stil}"/>' if stil else "") + ek_ppr
    ppr = f"<w:pPr>{ppr}</w:pPr>" if ppr else ""
    return f"<w:p>{ppr}{icerik_xml}</w:p>"


def gorsel_kosusu(rid, kimlik, ad, en_emu, boy_emu, aciklama):
    return (
        '<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{en_emu}" cy="{boy_emu}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:docPr id="{kimlik}" name="Resim {kimlik}" descr="{escape(aciklama, {chr(34): "&quot;"})}"/>'
        '<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:nvPicPr><pic:cNvPr id="{kimlik}" name="{escape(ad)}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{en_emu}" cy="{boy_emu}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
        '</wp:inline></w:drawing></w:r>')


def yazi(tur, numara, metin, no):
    """Şekil/Tablo yazısı, nesnenin altında. Örnek rapordaki gibi şekilde yalnızca "Şekil n." kalın,
    tabloda bütün yazı kalındır; numara Word'ün SEQ alanıdır."""
    etiket = "Şekil" if tur == "sekil" else "Tablo"
    kalin = "<w:rPr><w:b/><w:bCs/></w:rPr>"
    alan = (f'<w:r>{kalin}<w:fldChar w:fldCharType="begin"/></w:r>'
            f'<w:r>{kalin}<w:instrText xml:space="preserve"> SEQ {etiket} \\* ARABIC </w:instrText></w:r>'
            f'<w:r>{kalin}<w:fldChar w:fldCharType="separate"/></w:r>'
            f'<w:r><w:rPr><w:b/><w:bCs/><w:noProof/></w:rPr><w:t>{numara}</w:t></w:r>'
            f'<w:r>{kalin}<w:fldChar w:fldCharType="end"/></w:r>')
    ek_ppr = '<w:spacing w:before="120"/>' if tur == "tablo" else ""
    return paragraf(kosu(f"{etiket} ", kalin=True) + alan + kosu(". ", kalin=True)
                    + satir_ici(coz(metin, no), kalin=(tur == "tablo")), "ResimYazs", ek_ppr)


# ---------------------------------------------------------------------------
# Stiller ve numaralandırma
# ---------------------------------------------------------------------------
_TNR = ('<w:rFonts w:ascii="Times New Roman" w:eastAsia="Times New Roman" w:hAnsi="Times New Roman" '
        'w:cs="Times New Roman"/>')


def _stil(kimlik, ad, ppr, rpr, temel="Normal", sonraki=None, ozel=True, ana_hat=None):
    ozel_ozn = ' w:customStyle="1"' if ozel else ""
    sonraki_xml = f'<w:next w:val="{sonraki}"/>' if sonraki else ""
    if ana_hat is not None:
        ppr = ppr + f'<w:outlineLvl w:val="{ana_hat}"/>'
    return (f'<w:style w:type="paragraph"{ozel_ozn} w:styleId="{kimlik}"><w:name w:val="{ad}"/>'
            f'<w:basedOn w:val="{temel}"/>{sonraki_xml}<w:qFormat/>'
            f"<w:pPr>{ppr}</w:pPr><w:rPr>{_TNR}{rpr}</w:rPr></w:style>")


YENI_STILLER = [
    _stil("RaporGovde", "Rapor Gövde", '<w:spacing w:after="240" w:line="240" w:lineRule="auto"/><w:jc w:val="both"/>',
          '<w:sz w:val="24"/><w:szCs w:val="24"/>'),
    _stil("RaporBaslik", "Rapor Başlık", '<w:keepNext/><w:spacing w:after="240"/><w:jc w:val="center"/>',
          '<w:b/><w:bCs/><w:sz w:val="36"/><w:szCs w:val="36"/>'),
    _stil("RaporYazar", "Rapor Yazar", '<w:keepNext/><w:spacing w:after="120"/><w:jc w:val="center"/>',
          '<w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="24"/>'),
    _stil("RaporKurum", "Rapor Kurum", '<w:keepNext/><w:spacing w:after="0"/><w:jc w:val="center"/>',
          '<w:b/><w:bCs/><w:sz w:val="18"/><w:szCs w:val="18"/>'),
    _stil("RaporEposta", "Rapor E-posta", '<w:spacing w:after="360"/><w:jc w:val="center"/>',
          '<w:sz w:val="18"/><w:szCs w:val="18"/>'),
    _stil("RaporOzBaslik", "Rapor Öz Başlık",
          '<w:keepNext/><w:keepLines/><w:spacing w:before="120" w:after="120"/><w:jc w:val="both"/>',
          '<w:b/><w:bCs/><w:sz w:val="28"/><w:szCs w:val="28"/>', sonraki="RaporGovde"),
    _stil("Balk1", "heading 1",
          '<w:keepNext/><w:keepLines/><w:spacing w:before="360" w:after="120"/>',
          '<w:b/><w:bCs/><w:sz w:val="28"/><w:szCs w:val="28"/>', sonraki="RaporGovde", ozel=False, ana_hat=0),
    _stil("Balk2", "heading 2",
          '<w:keepNext/><w:keepLines/><w:spacing w:before="240" w:after="120"/>',
          '<w:b/><w:bCs/><w:sz w:val="28"/><w:szCs w:val="28"/>', sonraki="RaporGovde", ozel=False, ana_hat=1),
    _stil("Balk3", "heading 3",
          '<w:keepNext/><w:keepLines/><w:spacing w:before="200" w:after="120"/>',
          '<w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="24"/>', sonraki="RaporGovde", ozel=False, ana_hat=2),
    _stil("ResimYazs", "caption", '<w:keepLines/><w:spacing w:before="60" w:after="240"/><w:jc w:val="center"/>',
          '<w:color w:val="000000"/><w:sz w:val="18"/><w:szCs w:val="18"/>', ozel=False),
    _stil("RaporSekil", "Rapor Şekil", '<w:keepNext/><w:spacing w:before="120" w:after="60"/><w:jc w:val="center"/>',
          ""),
    _stil("RaporDenklem", "Rapor Denklem",
          '<w:keepLines/><w:spacing w:before="40" w:after="80" w:line="240" w:lineRule="auto"/>',
          '<w:sz w:val="24"/><w:szCs w:val="24"/>'),
    _stil("RaporMadde", "Rapor Madde",
          '<w:numPr><w:numId w:val="900"/></w:numPr><w:spacing w:after="60"/><w:ind w:left="567" w:hanging="283"/>'
          '<w:jc w:val="both"/>',
          '<w:sz w:val="24"/><w:szCs w:val="24"/>', temel="RaporGovde"),
    _stil("RaporTablo", "Rapor Tablo", '<w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto"/>'
          '<w:jc w:val="center"/>', '<w:sz w:val="20"/><w:szCs w:val="20"/>'),
    _stil("RaporKaynakcaBaslik", "Rapor Kaynakça Başlık",
          '<w:keepNext/><w:spacing w:before="360" w:after="120"/><w:jc w:val="both"/>',
          '<w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="24"/>'),
    _stil("RaporKaynak", "Rapor Kaynak",
          '<w:tabs><w:tab w:val="left" w:pos="567"/></w:tabs><w:spacing w:after="80"/>'
          '<w:ind w:left="567" w:hanging="567"/><w:jc w:val="left"/>',
          '<w:sz w:val="24"/><w:szCs w:val="24"/>'),
]

MADDE_NUMARASI = (
    '<w:abstractNum w:abstractNumId="900"><w:multiLevelType w:val="singleLevel"/>'
    '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/>'
    '<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="567" w:hanging="283"/></w:pPr>'
    '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:hint="default"/></w:rPr></w:lvl>'
    "</w:abstractNum>")


def stilleri_duzenle(stiller_xml):
    """Varsayılan yazı tipini Times New Roman yapar ve rapor stillerini ekler."""
    stiller_xml = re.sub(r"<w:rPrDefault><w:rPr><w:rFonts [^>]*/>",
                         f"<w:rPrDefault><w:rPr>{_TNR}", stiller_xml, count=1)
    for kimlik in ("Balk1", "Balk2", "Balk3", "ResimYazs"):
        stiller_xml = re.sub(r'<w:style [^>]*w:styleId="%s"[^>]*>.*?</w:style>' % kimlik, "", stiller_xml,
                             flags=re.S)
    return stiller_xml.replace("</w:styles>", "".join(YENI_STILLER) + "</w:styles>")


def numaralandirmayi_duzenle(numara_xml):
    """Madde işaretli liste tanımı (abstractNum 900, num 900) ekler."""
    ilk_num = numara_xml.index("<w:num ")
    numara_xml = numara_xml[:ilk_num] + MADDE_NUMARASI + numara_xml[ilk_num:]
    return numara_xml.replace("</w:numbering>",
                              '<w:num w:numId="900"><w:abstractNumId w:val="900"/></w:num></w:numbering>')


# ---------------------------------------------------------------------------
# Gövde
# ---------------------------------------------------------------------------
class Govde:
    def __init__(self, no):
        self.no = no
        self.parcalar = []
        self.gorseller = []  # (rid, hedef_ad, bayt)
        self.kimlik = 100

    def ekle(self, xml):
        self.parcalar.append(xml)

    def gorsel(self, yol, en_cm, aciklama):
        yol = KOK / yol
        im = Image.open(yol)
        im.load()
        if im.width > GORSEL_EN_FAZLA_PX:
            yeni_boy = round(im.height * GORSEL_EN_FAZLA_PX / im.width)
            im = im.convert("RGB").resize((GORSEL_EN_FAZLA_PX, yeni_boy), Image.LANCZOS)
        tampon = io.BytesIO()
        im.save(tampon, format="PNG", optimize=True, dpi=(300, 300))
        self.kimlik += 1
        rid = f"rId{self.kimlik}"
        hedef = f"image{len(self.gorseller) + 1}.png"
        self.gorseller.append((rid, hedef, tampon.getvalue()))
        en_emu = round(en_cm * EMU_CM)
        boy_emu = round(en_emu * im.height / im.width)
        return gorsel_kosusu(rid, self.kimlik, hedef, en_emu, boy_emu, aciklama)

    def denklem_tablosu(self, etiketler):
        """Ardışık denklemleri kenarlıksız bir tabloya koyar: her satırda ortada denklem, sağda (n).
        Denklem paragrafta tek başına olduğundan Word onu görüntü kipinde dizer (kesirler tam boy)."""
        yan, orta = 851, METIN_GENISLIGI - 2 * 851
        satirlar = []
        for sira, etiket in enumerate(etiketler):
            # Satırın üç hücresi aynı aralığı alır ki (n) denklemle aynı hizada kalsın
            aralik = '<w:spacing w:after="240"/>' if sira == len(etiketler) - 1 else ""
            denklem = icerik.DENKLEMLER[etiket].replace("<m:oMath>", "", 1)
            assert denklem.endswith("</m:oMath>")
            denklem = denklem[: -len("</m:oMath>")]
            hucreler = (
                f'<w:tc><w:tcPr><w:tcW w:w="{yan}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
                f'<w:p><w:pPr><w:pStyle w:val="RaporDenklem"/>{aralik}</w:pPr></w:p></w:tc>'
                f'<w:tc><w:tcPr><w:tcW w:w="{orta}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
                f'<w:p><w:pPr><w:pStyle w:val="RaporDenklem"/>{aralik}<w:jc w:val="center"/></w:pPr>'
                '<m:oMathPara><m:oMathParaPr><m:jc m:val="center"/></m:oMathParaPr>'
                f"<m:oMath>{denklem}</m:oMath></m:oMathPara></w:p></w:tc>"
                f'<w:tc><w:tcPr><w:tcW w:w="{yan}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
                f'<w:p><w:pPr><w:pStyle w:val="RaporDenklem"/>{aralik}<w:jc w:val="right"/></w:pPr>'
                f"<w:r><w:t>({self.no.denklem[etiket]})</w:t></w:r></w:p></w:tc>")
            satirlar.append(f"<w:tr><w:trPr><w:cantSplit/></w:trPr>{hucreler}</w:tr>")
        kenar = "".join(f'<w:{k} w:val="nil"/>' for k in ("top", "left", "bottom", "right", "insideH", "insideV"))
        self.ekle(
            "<w:tbl><w:tblPr>"
            f'<w:tblW w:w="{METIN_GENISLIGI}" w:type="dxa"/><w:jc w:val="center"/>'
            f"<w:tblBorders>{kenar}</w:tblBorders><w:tblLayout w:type=\"fixed\"/>"
            '<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="0" w:type="dxa"/>'
            '<w:bottom w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar>'
            '<w:tblLook w:val="0000" w:firstRow="0" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" '
            'w:noHBand="1" w:noVBand="1"/></w:tblPr>'
            f'<w:tblGrid><w:gridCol w:w="{yan}"/><w:gridCol w:w="{orta}"/><w:gridCol w:w="{yan}"/></w:tblGrid>'
            + "".join(satirlar) + "</w:tbl>")

    def tablo(self, etiket, yazi_metni):
        tanim = icerik.TABLOLAR[etiket]
        genislikler = [round(g * TWIP_CM) for g in tanim["genislik"]]
        fazla = sum(genislikler) - METIN_GENISLIGI
        if fazla > 0:  # cm -> twip yuvarlaması birkaç twip taşırabilir; en geniş sütundan düş
            if fazla > 20:
                raise ValueError(f"Tablo {etiket} metin genişliğini aşıyor: {sum(genislikler)} > {METIN_GENISLIGI}")
            genislikler[genislikler.index(max(genislikler))] -= fazla
        toplam = sum(genislikler)
        hiza = {"sol": "left", "orta": "center", "sag": "right"}

        def hucre(metin, g, h, kalin):
            ppr = f'<w:keepNext/><w:jc w:val="{hiza[h]}"/>'
            return (f'<w:tc><w:tcPr><w:tcW w:w="{g}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
                    f"{paragraf(satir_ici(coz(metin, self.no), kalin=kalin), 'RaporTablo', ppr)}</w:tc>")

        satirlar = []
        baslik = "".join(hucre(m, g, "orta", True) for m, g in zip(tanim["baslik"], genislikler))
        satirlar.append(f'<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>{baslik}</w:tr>')
        for satir in tanim["satirlar"]:
            hucreler = "".join(hucre(m, g, h, False) for m, g, h in zip(satir, genislikler, tanim["hiza"]))
            satirlar.append(f"<w:tr><w:trPr><w:cantSplit/></w:trPr>{hucreler}</w:tr>")
        izgara = "".join(f'<w:gridCol w:w="{g}"/>' for g in genislikler)
        tablo_xml = (
            '<w:tbl><w:tblPr><w:tblStyle w:val="TabloKlavuzu"/>'
            f'<w:tblW w:w="{toplam}" w:type="dxa"/><w:jc w:val="center"/><w:tblLayout w:type="fixed"/>'
            '<w:tblCellMar><w:left w:w="70" w:type="dxa"/><w:right w:w="70" w:type="dxa"/></w:tblCellMar>'
            '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" '
            'w:noHBand="0" w:noVBand="1"/></w:tblPr>'
            f"<w:tblGrid>{izgara}</w:tblGrid>{''.join(satirlar)}</w:tbl>")
        self.ekle(tablo_xml)
        self.ekle(yazi("tablo", self.no.tablo[etiket], yazi_metni, self.no))

    def olustur(self, bloklar):
        self.ekle(paragraf(kosu(icerik.BASLIK), "RaporBaslik"))
        self.ekle(paragraf(kosu(icerik.YAZARLAR), "RaporYazar"))
        self.ekle(paragraf(kosu(icerik.KURUM), "RaporKurum"))
        self.ekle(paragraf(kosu(icerik.EPOSTA), "RaporEposta"))
        bekleyen_denklemler = []
        for i, blok in enumerate(bloklar):
            tur = blok[0]
            sonraki = bloklar[i + 1] if i + 1 < len(bloklar) else None
            if tur == "ozbaslik":
                self.ekle(paragraf(kosu(blok[1]), "RaporOzBaslik"))
            elif tur in ("p", "anahtar"):
                self.ekle(paragraf(satir_ici(coz(blok[1], self.no)), "RaporGovde"))
            elif tur in ("h1", "h2", "h3"):
                no_metni = self.no.baslik_no[id(blok)] + "."
                stil = {"h1": "Balk1", "h2": "Balk2", "h3": "Balk3"}[tur]
                self.ekle(paragraf(kosu(f"{no_metni} {blok[2]}"), stil))
            elif tur == "madde":
                for i, madde in enumerate(blok[1]):
                    son = i == len(blok[1]) - 1
                    ek_ppr = '<w:spacing w:after="240"/>' if son else ""
                    self.ekle(paragraf(satir_ici(coz(madde, self.no)), "RaporMadde", ek_ppr))
            elif tur == "denklem":
                bekleyen_denklemler.append(blok[1])
                if sonraki is None or sonraki[0] != "denklem":
                    self.denklem_tablosu(bekleyen_denklemler)
                    bekleyen_denklemler = []
            elif tur == "sekil":
                _, etiket, yol, en_cm, yazi_metni = blok
                aciklama = f"Şekil {self.no.sekil[etiket]}"
                self.ekle(paragraf(self.gorsel(yol, en_cm, aciklama), "RaporSekil"))
                self.ekle(yazi("sekil", self.no.sekil[etiket], yazi_metni, self.no))
            elif tur == "tablo":
                self.tablo(blok[1], blok[2])
            elif tur == "kaynakca":
                self.ekle(paragraf(kosu(blok[1]), "RaporKaynakcaBaslik"))
                for anahtar, n in sorted(self.no.kaynak.items(), key=lambda kv: kv[1]):
                    self.ekle(paragraf(kosu(f"[{n}]") + "<w:r><w:tab/></w:r>" + satir_ici(icerik.KAYNAKLAR[anahtar]),
                                       "RaporKaynak"))
            else:
                raise ValueError(f"Bilinmeyen blok türü: {tur}")
        return "".join(self.parcalar)


# ---------------------------------------------------------------------------
# Paket
# ---------------------------------------------------------------------------
def paketle(sablon, cikti):
    no = Numaralar(icerik.BLOKLAR, icerik.KAYNAKLAR)
    with zipfile.ZipFile(sablon) as z:
        sablon_dosyalari = {ad: z.read(ad) for ad in z.namelist()}
    belge = sablon_dosyalari["word/document.xml"].decode("utf-8")
    kok_etiketi = re.match(r'<\?xml[^>]*\?>\s*(<w:document[^>]*>)', belge).group(1)
    bolum = re.search(r"<w:sectPr\b.*?</w:sectPr>", belge, re.S).group(0)
    bolum = re.sub(r' w:rsid\w*="[^"]*"', "", bolum)

    govde = Govde(no)
    govde_xml = govde.olustur(icerik.BLOKLAR)
    belge_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                 f"{kok_etiketi}<w:body>{govde_xml}{bolum}</w:body></w:document>")

    iliskiler = [
        ("rId1", "numbering", "numbering.xml"), ("rId2", "styles", "styles.xml"),
        ("rId3", "settings", "settings.xml"), ("rId4", "webSettings", "webSettings.xml"),
        ("rId5", "fontTable", "fontTable.xml"), ("rId6", "theme", "theme/theme1.xml"),
    ]
    tur_kok = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
    rels = "".join(f'<Relationship Id="{i}" Type="{tur_kok}{t}" Target="{h}"/>' for i, t, h in iliskiler)
    rels += "".join(f'<Relationship Id="{rid}" Type="{tur_kok}image" Target="media/{ad}"/>'
                    for rid, ad, _ in govde.gorseller)
    belge_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                  '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                  f"{rels}</Relationships>")

    icerik_turleri = sablon_dosyalari["[Content_Types].xml"].decode("utf-8")
    icerik_turleri = re.sub(r'<Override PartName="/docProps/custom.xml"[^>]*/>', "", icerik_turleri)

    paket_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
        'extended-properties" Target="docProps/app.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/'
        'core-properties" Target="docProps/core.xml"/>'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
        'officeDocument" Target="word/document.xml"/></Relationships>')

    simdi = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cekirdek = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        f"<dc:title>{escape(icerik.BASLIK)}</dc:title><dc:creator>Yunus Emeç</dc:creator>"
        "<cp:lastModifiedBy>Yunus Emeç</cp:lastModifiedBy><cp:revision>1</cp:revision>"
        f'<dcterms:created xsi:type="dcterms:W3CDTF">{simdi}</dcterms:created>'
        f'<dcterms:modified xsi:type="dcterms:W3CDTF">{simdi}</dcterms:modified></cp:coreProperties>')
    uygulama = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
        "<Template>Normal.dotm</Template><Application>Microsoft Office Word</Application>"
        "<DocSecurity>0</DocSecurity><ScaleCrop>false</ScaleCrop><LinksUpToDate>false</LinksUpToDate>"
        "<SharedDoc>false</SharedDoc><HyperlinksChanged>false</HyperlinksChanged><AppVersion>16.0000</AppVersion>"
        "</Properties>")

    dosyalar = [
        ("[Content_Types].xml", icerik_turleri.encode("utf-8")),
        ("_rels/.rels", paket_rels.encode("utf-8")),
        ("docProps/core.xml", cekirdek.encode("utf-8")),
        ("docProps/app.xml", uygulama.encode("utf-8")),
        ("word/document.xml", belge_xml.encode("utf-8")),
        ("word/_rels/document.xml.rels", belge_rels.encode("utf-8")),
        ("word/styles.xml", stilleri_duzenle(sablon_dosyalari["word/styles.xml"].decode("utf-8")).encode("utf-8")),
        ("word/numbering.xml",
         numaralandirmayi_duzenle(sablon_dosyalari["word/numbering.xml"].decode("utf-8")).encode("utf-8")),
        ("word/settings.xml", sablon_dosyalari["word/settings.xml"]),
        ("word/webSettings.xml", sablon_dosyalari["word/webSettings.xml"]),
        ("word/fontTable.xml", sablon_dosyalari["word/fontTable.xml"]),
        ("word/theme/theme1.xml", sablon_dosyalari["word/theme/theme1.xml"]),
    ] + [(f"word/media/{ad}", bayt) for _, ad, bayt in govde.gorseller]

    cikti = Path(cikti)
    cikti.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(cikti, "w", zipfile.ZIP_DEFLATED) as z:
        for ad, bayt in dosyalar:
            z.writestr(ad, bayt)
    print(f"Yazıldı: {cikti}  ({cikti.stat().st_size // 1024} KB)")
    print(f"Başlık: {len(no.bolum)}, şekil: {len(no.sekil)}, tablo: {len(no.tablo)}, "
          f"denklem: {len(no.denklem)}, kaynak: {len(no.kaynak)}")
    return no


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sablon", default=str(KOK.parent / "gorevler" / "ornek_rapor_hoca.docx"))
    ap.add_argument("--cikti", default=str(KOK / "rapor" / "makale.docx"))
    args = ap.parse_args()
    paketle(args.sablon, args.cikti)


if __name__ == "__main__":
    main()
