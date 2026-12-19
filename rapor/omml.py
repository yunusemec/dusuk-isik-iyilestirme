"""Word denklemleri (OMML) için küçük yardımcılar.

Her işlev bir OMML parçası (str) döndürür; `denklem` bunları <m:oMath> içine alır.
v(): italik değişken, t(): dik metin (sayı, işleç, işlev adı).
"""
from xml.sax.saxutils import escape

_YAZITIPI = '<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/></w:rPr>'


def v(metin):
    """İtalik değişken."""
    return f'<m:r>{_YAZITIPI}<m:t xml:space="preserve">{escape(metin)}</m:t></m:r>'


def t(metin):
    """Dik metin: sayı, işleç, işlev adı."""
    return (f'<m:r><m:rPr><m:sty m:val="p"/></m:rPr>{_YAZITIPI}'
            f'<m:t xml:space="preserve">{escape(metin)}</m:t></m:r>')


def kesir(pay, payda):
    return f"<m:f><m:num>{pay}</m:num><m:den>{payda}</m:den></m:f>"


def ust(taban, us):
    return f"<m:sSup><m:e>{taban}</m:e><m:sup>{us}</m:sup></m:sSup>"


def alt(taban, alt_indis):
    return f"<m:sSub><m:e>{taban}</m:e><m:sub>{alt_indis}</m:sub></m:sSub>"


def altust(taban, alt_indis, us):
    return (f"<m:sSubSup><m:e>{taban}</m:e><m:sub>{alt_indis}</m:sub>"
            f"<m:sup>{us}</m:sup></m:sSubSup>")


def parantez(icerik, ac="(", kapa=")"):
    return (f'<m:d><m:dPr><m:begChr m:val="{escape(ac)}"/><m:endChr m:val="{escape(kapa)}"/>'
            f"</m:dPr><m:e>{icerik}</m:e></m:d>")


def toplam(alt_sinir, ust_sinir, govde, isaret="∑"):
    """Büyük işleç (toplam). Sınır verilmezse gizlenir."""
    pr = f'<m:naryPr><m:chr m:val="{isaret}"/><m:limLoc m:val="undOvr"/>'
    if not alt_sinir:
        pr += '<m:subHide m:val="1"/>'
    if not ust_sinir:
        pr += '<m:supHide m:val="1"/>'
    pr += "</m:naryPr>"
    alt_ = f"<m:sub>{alt_sinir}</m:sub>" if alt_sinir else "<m:sub/>"
    ust_ = f"<m:sup>{ust_sinir}</m:sup>" if ust_sinir else "<m:sup/>"
    return f"<m:nary>{pr}{alt_}{ust_}<m:e>{govde}</m:e></m:nary>"


def kok(icerik):
    """Karekök."""
    return f'<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>{icerik}</m:e></m:rad>'


def islev(ad, arguman):
    """log, max gibi işlev uygulaması; ad bir OMML parçasıdır."""
    return f"<m:func><m:fName>{ad}</m:fName><m:e>{arguman}</m:e></m:func>"


def denklem(*parcalar):
    return "<m:oMath>" + "".join(parcalar) + "</m:oMath>"
