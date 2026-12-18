# -*- coding: utf-8 -*-
"""G1/G2 dijital urunler icin ortak yardimcilar (U2 pilot, 18 Ara 2026; depoya tasima 18 Ara).

Parametre: cift adi (ornek PISCES_SCORPIO). 78 ciftin hepsi ayni kodla uretilir.
Kaynak: elle cizilmis altin sembol PNG'si (Drive ANA_SEMBOL78_KATMAN_20261008/<CIFT>_ana.png).

Sembol ONBELLEGI (kirpilmis 1500 / 480 px PNG + _ONBELLEK.json manifest) once `sembol_onbellek.py` ile hazirlanir.
Uretim Drive'a CIKMAZ: onbellekte cift yoksa ya da dosya manifestle uyusmazsa OnbellekHatasi (sessiz yavaslama / yarim PDF yok).
Onbellek dizini: ANY_SIGN_SEMBOL_ONBELLEK ortam degiskeni (yoksa bu klasorde _onbellek/, git'e girmez).
Fontlar: depodaki OFL degisken fontlardan (scripts/kapak78/yd_kart/fonts/CormorantGaramond*.ttf, assets/fonts/Montserrat[wght].ttf)
statik kesit, <onbellek>/fonts/ altina; head.modified onayli setle ayni sabit (bayt bayt ayni PDF), sha256 FONT_SHA ile dogrulanir.
"""
import hashlib
import json
import os
import math

from PIL import Image, ImageDraw, ImageFilter
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab import rl_config

rl_config.useA85 = 0  # gorsel akislari ikili (ASCII85 yok): daha hizli ve daha kucuk PDF

KOK = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(KOK, "..", "..", ".."))
VARSAYILAN_ONBELLEK = os.path.join(KOK, "_onbellek")
MANIFEST = "_ONBELLEK.json"
BUYUK_PX, KUCUK_PX = 1500, 480


class OnbellekHatasi(RuntimeError):
    """Sembol onbellegi yok / eksik / bozuk ya da font dogrulanamadi. Uretim yapilmaz."""


class SurumHatasi(RuntimeError):
    """Kurulu Pillow / reportlab / fontTools surumu requirements.txt pinlerinden farkli: PDF bayti onayli setten kayabilir, uretim yok."""


REQUIREMENTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements.txt")
# PDF baytini etkileyen paketler (pypdfium2 yalniz ilan gorseli / test render'i icin, PDF'e girmez)
SURUM_PAKET = ("pillow", "reportlab", "fonttools")


def pinler(yol=REQUIREMENTS):
    out = {}
    with open(yol, encoding="utf-8") as f:
        for s in f:
            s = s.split("#", 1)[0].strip()
            if "==" in s:
                ad, v = s.split("==", 1)
                out[ad.strip().lower()] = v.strip()
    return out


def kurulu_surumler():
    import PIL
    import reportlab
    import fontTools
    return {"pillow": PIL.__version__, "reportlab": reportlab.Version, "fonttools": fontTools.version}


def surum_kontrol(kurulu=None, pin=None):
    """Kurulu surumler requirements.txt pinleriyle birebir ayni olmali; degilse SurumHatasi (adaptor -> UretimHatasi -> akista UYARI)."""
    kurulu = kurulu_surumler() if kurulu is None else kurulu
    pin = pinler() if pin is None else pin
    fark = [f"{a} {kurulu.get(a)} != {pin.get(a)}" for a in SURUM_PAKET if kurulu.get(a) != pin.get(a)]
    if fark:
        raise SurumHatasi("kutuphane surumu pinle uyusmuyor (dijital_g1g2/requirements.txt venv'i, ANY_SIGN_PYTHON): " + "; ".join(fark))


def onbellek_dizini(dizin=None):
    return os.path.abspath(dizin or os.environ.get("ANY_SIGN_SEMBOL_ONBELLEK") or VARSAYILAN_ONBELLEK)

MAGAZA_URL = "https://www.etsy.com/shop/AstroLoveArt"  # depoda dogrulandi (pages/media_app/privacy.html)
MAGAZA_METIN = "www.etsy.com/shop/AstroLoveArt"

SAYFALAR = {"Letter": letter, "A4": A4}

# Renkler: magaza dili (Midnight Blue + altin + krem)
LACIVERT = HexColor("#16213E")
LACIVERT_PIL = (22, 33, 62)
ALTIN = HexColor("#A8812F")
ALTIN_ACIK = HexColor("#C9A85A")
KREM = HexColor("#FBF7EE")
MUREKKEP = HexColor("#1E2A4A")
GRI_KESIM = HexColor("#9A9A9A")
CIZGI = HexColor("#C8B48A")

BURC_AD = {
    "ARIES": "Aries", "TAURUS": "Taurus", "GEMINI": "Gemini", "CANCER": "Cancer",
    "LEO": "Leo", "VIRGO": "Virgo", "LIBRA": "Libra", "SCORPIO": "Scorpio",
    "SAGITTARIUS": "Sagittarius", "CAPRICORN": "Capricorn", "AQUARIUS": "Aquarius",
    "PISCES": "Pisces",
}


# ---------------------------------------------------------------- yardimci
def sha256(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def atomik_yaz(yol, yaz):
    """yaz(gecici_yol) -> gecici dosya; sonra os.replace (yarim dosya kalmaz)."""
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    tmp = f"{yol}.{os.getpid()}.tmp"
    try:
        yaz(tmp)
        os.replace(tmp, yol)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return yol


def bayt_yaz(yol, veri):
    def yaz(t):
        with open(t, "wb") as f:
            f.write(veri)
    return atomik_yaz(yol, yaz)


# ---------------------------------------------------------------- fontlar
# ad -> (depo kaynak yolu, statik dosya, wght, head.modified, beklenen sha256). head.modified ve sha onayli setin
# (U2 pilot 18 Ara, Serdar goz kontrolu) fontlarindan olculdu: fontTools 4.69.1 ile ayni bayt. Farkli fontTools surumu
# farkli bayt verirse OnbellekHatasi (onaylanmamis PDF uretilmez; requirements.txt pinleri).
_YD = ("scripts", "kapak78", "yd_kart", "fonts")
_MONT = ("assets", "fonts", "Montserrat[wght].ttf")
FONTLAR = {
    "Corm-SB": (_YD + ("CormorantGaramond.ttf",), "CormorantGaramond-SemiBold.ttf", 600, 3880394220,
                "19738f86a9c25c4e75768bfd39f5553b46dea0e750165bade97fe51af85b92e7"),
    "Corm-B": (_YD + ("CormorantGaramond.ttf",), "CormorantGaramond-Bold.ttf", 700, 3880394235,
               "dadd29ed83421394625b0d1cc3b5e2f17ca4e7fc8ed1efee11a2bf3b299cf1bd"),
    "Corm-SBI": (_YD + ("CormorantGaramond-Italic.ttf",), "CormorantGaramond-SemiBoldItalic.ttf", 600, 3880394243,
                 "15db11e1c5671c3bd6d92be003830e433895277c324a379f28e8b13853816535"),
    "Mont-M": (_MONT, "Montserrat-Medium.ttf", 500, 3880394278,
               "45f5a1f00d0a4d0872f374c6e2da8a37fd457e55d72ef2b468aa6ef3ec89521b"),
    "Mont-SB": (_MONT, "Montserrat-SemiBold.ttf", 600, 3880394315,
                "7309e4a656925ff4b47f3519556f09dfb42277823eaa1edac48acac4aaaa2e14"),
    "Mont-R": (_MONT, "Montserrat-Regular.ttf", 400, 3880394350,
               "e06bed4542b9c7ce7e63fa55d09c33f7c8754be00e8e7bd7794f3eab14019d38"),
}


def _statik_font(kaynak, hedef, wght, zaman, beklenen):
    if not (os.path.exists(hedef) and sha256(hedef) == beklenen):
        from fontTools.ttLib import TTFont as FTFont
        from fontTools.varLib import instancer
        s = instancer.instantiateVariableFont(FTFont(kaynak), {"wght": wght})
        s["head"].modified = zaman
        s.recalcTimestamp = False
        atomik_yaz(hedef, lambda t: s.save(t))
    if sha256(hedef) != beklenen:
        raise OnbellekHatasi(f"font dogrulanamadi: {os.path.basename(hedef)} (fontTools surumu? requirements.txt)")
    return hedef


def fontlari_hazirla(onbellek=None):
    """Depodaki OFL lisansli degisken fontlardan statik kesitler (<onbellek>/fonts) uretir, dogrular ve kaydeder."""
    fd = os.path.join(onbellek_dizini(onbellek), "fonts")
    out = {}
    for ad, (kay, dosya, w, zaman, beklenen) in FONTLAR.items():
        yol = _statik_font(os.path.join(REPO, *kay), os.path.join(fd, dosya), w, zaman, beklenen)
        pdfmetrics.registerFont(TTFont(ad, yol))
        out[ad] = yol
    return out


# ---------------------------------------------------------------- cift
def cift_listesi():
    """78 cift anahtari (alfabetik burc sirasi; Drive ANA_SEMBOL78 adlariyla ayni, 18 Ara olculdu)."""
    b = sorted(BURC_AD)
    return sorted(f"{x}_{y}" for i, x in enumerate(b) for y in b[i:])


def cift_ad(cift, sira=None):
    """Gorunen ad. sira=(BURC1, BURC2) verilirse o sirayla yazilir (alicinin yazdigi sira)."""
    a, b = sira if sira else cift.split("_")
    return f"{BURC_AD[a]} & {BURC_AD[b]}", f"{BURC_AD[a]} and {BURC_AD[b]}"


def cift_coz(burc1, burc2=None):
    """'PISCES_SCORPIO', 'SCORPIO_PISCES' ya da ('Scorpio', 'Pisces') -> (dosya anahtari, gorunen sira).
    Yalniz temel bicim (buyuk harf, bosluk). Yazim hatasi duzeltme ayri isin konusu (burc_normalize.py)."""
    if burc2 is None:
        p = str(burc1).strip().upper().replace(" ", "").split("_")
        if len(p) != 2:
            raise ValueError(f"Cift bicimi gecersiz: {burc1!r}")
        a, b = p
    else:
        a, b = str(burc1).strip().upper(), str(burc2).strip().upper()
    for x in (a, b):
        if x not in BURC_AD:
            raise ValueError(f"Bilinmeyen burc: {x}")
    anahtar = "_".join(sorted([a, b]))
    return anahtar, (a, b)


def sembol_kirp(kaynak, buyuk, kucuk):
    """Sembolu alfa kutusuna kirpar; buyuk (kapak, 1500 px) ve kucuk (etiket, 480 px) PNG yazar (onbellek hazirligi)."""
    im = Image.open(kaynak).convert("RGBA")
    kutu = im.getchannel("A").getbbox()
    if kutu is None:
        raise OnbellekHatasi(f"sembol bos (saydam): {os.path.basename(kaynak)}")
    im = im.crop(kutu)
    oran = im.width / im.height
    atomik_yaz(buyuk, lambda t: im.resize((BUYUK_PX, round(BUYUK_PX / oran)), Image.LANCZOS).save(t, "PNG", optimize=True))
    atomik_yaz(kucuk, lambda t: im.resize((KUCUK_PX, round(KUCUK_PX / oran)), Image.LANCZOS).save(t, "PNG", optimize=True))


def manifest_oku(onbellek=None):
    y = os.path.join(onbellek_dizini(onbellek), MANIFEST)
    if not os.path.isfile(y):
        raise OnbellekHatasi(f"sembol onbellegi yok ({y}): once `python sembol_onbellek.py` "
                             "(ANY_SIGN_SEMBOL_ONBELLEK / --onbellek)")
    try:
        with open(y, encoding="utf-8") as f:
            m = json.load(f)
        return m["ciftler"]
    except (ValueError, KeyError, TypeError) as e:
        raise OnbellekHatasi(f"onbellek manifesti bozuk: {type(e).__name__}")


def sembol_varliklari(cift, onbellek=None):
    """Onbellekteki kirpilmis sembol: (buyuk_yol, kucuk_yol, en/boy orani, None).
    Drive'a CIKMAZ: cift manifestte yoksa ya da dosya sha256'si uyusmazsa OnbellekHatasi."""
    d = onbellek_dizini(onbellek)
    k = manifest_oku(d).get(cift)
    if not k:
        raise OnbellekHatasi(f"onbellekte cift yok: {cift} (sembol_onbellek.py --cift {cift})")
    yollar = []
    for ad, px in (("buyuk", BUYUK_PX), ("kucuk", KUCUK_PX)):
        if k.get(ad) != f"{cift}_sym_{px}.png":                     # manifestten gelen ad yol olarak kullanilmaz ('/', '..' yok)
            raise OnbellekHatasi(f"onbellek manifestinde gecersiz dosya adi: {cift} {ad}")
        y = os.path.join(d, k[ad])
        if not os.path.isfile(y) or sha256(y) != k[ad + "_sha256"]:
            raise OnbellekHatasi(f"onbellek dosyasi eksik ya da bozuk: {k[ad]}")
        yollar.append(y)
    buyuk, kucuk = yollar
    with Image.open(buyuk) as b:
        oran = b.width / b.height
    return buyuk, kucuk, oran, None


def sembol_ciz(c, yol, oran, cx, cy, yukseklik=None, genislik=None):
    """Sembolu merkez (cx, cy) etrafina oranini koruyarak cizer."""
    if yukseklik is None:
        yukseklik = genislik / oran
    if genislik is None:
        genislik = yukseklik * oran
    if genislik / oran > yukseklik:
        genislik = yukseklik * oran
    else:
        yukseklik = genislik / oran
    c.drawImage(_okuyucu(yol), cx - genislik / 2, cy - yukseklik / 2, genislik, yukseklik, mask="auto")
    return genislik, yukseklik


_OKUYUCU = {}


def _okuyucu(yol):
    """Ayni PNG icin tek ImageReader: reportlab gorseli bir kez cozer/sikistirir (hiz), PDF'e bir kez gomer."""
    from reportlab.lib.utils import ImageReader
    if yol not in _OKUYUCU:
        _OKUYUCU[yol] = ImageReader(yol)
    return _OKUYUCU[yol]


# ---------------------------------------------------------------- metin
def sar(metin, font, boy, maxw):
    kelimeler = metin.split()
    satirlar, cur = [], ""
    for k in kelimeler:
        dene = (cur + " " + k).strip()
        if pdfmetrics.stringWidth(dene, font, boy) <= maxw or not cur:
            cur = dene
        else:
            satirlar.append(cur)
            cur = k
    if cur:
        satirlar.append(cur)
    return satirlar


def dengeli_sar(metin, font, boy, maxw):
    """Ayni satir sayisinda en dengeli kirilim (tek kelime yetim kalmasin)."""
    from itertools import combinations
    ilk = sar(metin, font, boy, maxw)
    n = len(ilk)
    k = metin.split()
    if n <= 1 or len(k) > 14:
        return ilk
    en_iyi, en_iyi_w = ilk, max(pdfmetrics.stringWidth(x, font, boy) for x in ilk)
    for kir in combinations(range(1, len(k)), n - 1):
        b = (0,) + kir + (len(k),)
        satir = [" ".join(k[b[i]:b[i + 1]]) for i in range(n)]
        w = max(pdfmetrics.stringWidth(x, font, boy) for x in satir)
        if w <= maxw and w < en_iyi_w - 0.01:
            en_iyi, en_iyi_w = satir, w
    return en_iyi


OLCUM = []  # (etiket, metin, secilen boy) rapor icin


def sigdir(metin, font, maxw, maxh, bas=18, min_boy=9, max_satir=3, satir_k=1.12, etiket=""):
    """Metni kutuya sigacak en buyuk boyu ve satirlari bulur. Sigmazsa hata verir."""
    boy = bas
    while boy >= min_boy:
        s = dengeli_sar(metin, font, boy, maxw)
        genis_ok = all(pdfmetrics.stringWidth(x, font, boy) <= maxw for x in s)
        if len(s) <= max_satir and genis_ok and len(s) * boy * satir_k <= maxh:
            OLCUM.append((etiket, metin, round(boy, 1), len(s)))
            return boy, s
        boy -= 0.25
    raise ValueError(f"Metin sigmadi: {metin!r}")


def satirlari_ciz(c, satirlar, font, boy, cx, ust_y, satir_k=1.12, renk=None):
    if renk is not None:
        c.setFillColor(renk)
    c.setFont(font, boy)
    y = ust_y - boy * 0.82
    for s in satirlar:
        c.drawCentredString(cx, y, s)
        y -= boy * satir_k
    return y


def aralikli(c, metin, font, boy, cx, y, aralik=1.6, renk=None):
    """Harf aralikli tek satir (buyuk harf basliklar)."""
    if renk is not None:
        c.setFillColor(renk)
    w = pdfmetrics.stringWidth(metin, font, boy) + aralik * (len(metin) - 1)
    t = c.beginText()
    t.setTextOrigin(cx - w / 2, y)
    t.setFont(font, boy)
    t.setCharSpace(aralik)
    t.textOut(metin)
    t.setCharSpace(0)  # Tc grafik durumunda kalir; sifirlanmazsa sonraki metin tasar
    c.drawText(t)
    return w


# ---------------------------------------------------------------- kesim
def kesim_izgarasi(c, x0, y0, sutun, satir, w, h, uzanti=0.18 * inch):
    """Bitisik kartlar icin ortak kesik kesim cizgileri + kenar uzantilari."""
    c.saveState()
    c.setStrokeColor(GRI_KESIM)
    c.setLineWidth(0.5)
    c.setDash(3, 3)
    for i in range(sutun + 1):
        x = x0 + i * w
        c.line(x, y0 - uzanti, x, y0 + satir * h + uzanti)
    for j in range(satir + 1):
        y = y0 + j * h
        c.line(x0 - uzanti, y, x0 + sutun * w + uzanti, y)
    c.restoreState()


def makas(c, x, y, boy=9):
    """Kucuk vektor makas isareti (font gerektirmez)."""
    c.saveState()
    c.setStrokeColor(GRI_KESIM)
    c.setLineWidth(0.8)
    r = boy * 0.2
    c.circle(x + r, y + boy * 0.75, r, stroke=1, fill=0)
    c.circle(x + r, y + boy * 0.05, r, stroke=1, fill=0)
    c.line(x + 2 * r, y + boy * 0.65, x + boy * 1.15, y + boy * 0.25)
    c.line(x + 2 * r, y + boy * 0.15, x + boy * 1.15, y + boy * 0.55)
    c.restoreState()


# ---------------------------------------------------------------- ortak sayfalar
def sayfa_zemin(c, W, H, renk):
    c.setFillColor(renk)
    c.rect(0, 0, W, H, stroke=0, fill=1)


def kapak_sayfasi(c, W, H, sym, oran, baslik, alt_baslik, cift_gorunen):
    """Lacivert kapak: buyuk altin sembol + baslik."""
    sayfa_zemin(c, W, H, LACIVERT)
    # ince altin cerceve
    c.setStrokeColor(ALTIN_ACIK)
    c.setLineWidth(0.8)
    m = 0.45 * inch
    c.rect(m, m, W - 2 * m, H - 2 * m, stroke=1, fill=0)
    c.setLineWidth(0.4)
    c.rect(m + 5, m + 5, W - 2 * m - 10, H - 2 * m - 10, stroke=1, fill=0)
    sembol_ciz(c, sym, oran, W / 2, H * 0.58, yukseklik=H * 0.42, genislik=W * 0.62)
    c.setFillColor(HexColor("#F3E7C8"))
    c.setFont("Corm-SB", 40)
    c.drawCentredString(W / 2, H * 0.245, baslik)
    aralikli(c, alt_baslik.upper(), "Mont-M", 10.5, W / 2, H * 0.205, aralik=2.4, renk=ALTIN_ACIK)
    aralikli(c, cift_gorunen.upper(), "Mont-M", 9, W / 2, H * 0.135, aralik=2.6, renk=HexColor("#D9C79A"))


def nasil_sayfasi(c, W, H, sym_k, oran, baslik, maddeler, notlar):
    sayfa_zemin(c, W, H, HexColor("#FFFFFF"))
    sembol_ciz(c, sym_k, oran, W / 2, H - 1.25 * inch, yukseklik=0.95 * inch)
    c.setFillColor(MUREKKEP)
    c.setFont("Corm-SB", 30)
    c.drawCentredString(W / 2, H - 2.25 * inch, baslik)
    c.setStrokeColor(CIZGI)
    c.setLineWidth(0.6)
    c.line(W / 2 - 1.2 * inch, H - 2.45 * inch, W / 2 + 1.2 * inch, H - 2.45 * inch)
    x_no = 1.25 * inch
    x_t = 1.6 * inch
    maxw = W - x_t - 1.1 * inch
    y = H - 3.0 * inch
    for i, m in enumerate(maddeler, 1):
        c.setFillColor(ALTIN)
        c.setFont("Mont-SB", 12)
        c.drawString(x_no, y, f"{i}")
        satirlar = sar(m, "Mont-R", 11.5, maxw)
        c.setFillColor(MUREKKEP)
        c.setFont("Mont-R", 11.5)
        for s in satirlar:
            c.drawString(x_t, y, s)
            y -= 17
        y -= 9
    y -= 10
    c.setStrokeColor(CIZGI)
    c.line(x_no, y + 8, W - 1.1 * inch, y + 8)
    y -= 12
    for n in notlar:
        satirlar = sar(n, "Mont-R", 9.5, W - x_no - 1.1 * inch)
        c.setFillColor(HexColor("#4A5470"))
        c.setFont("Mont-R", 9.5)
        for s in satirlar:
            c.drawString(x_no, y, s)
            y -= 14
        y -= 4
    if y < 0.8 * inch:
        raise ValueError("Nasil kullanilir sayfasi tasti")


def tesekkur_sayfasi(c, W, H, sym_k, oran):
    """Notr tesekkur: puan istemez, tesvik yok, yalniz Etsy ici baglanti."""
    sayfa_zemin(c, W, H, HexColor("#FFFFFF"))
    sembol_ciz(c, sym_k, oran, W / 2, H * 0.64, yukseklik=1.5 * inch)
    c.setFillColor(MUREKKEP)
    c.setFont("Corm-SB", 30)
    c.drawCentredString(W / 2, H * 0.50, "Thank you for your order.")
    c.setFont("Mont-R", 11.5)
    c.setFillColor(HexColor("#3A4566"))
    c.drawCentredString(W / 2, H * 0.455, "You can leave a review from your Purchases page on Etsy.")
    c.setStrokeColor(CIZGI)
    c.setLineWidth(0.6)
    c.line(W / 2 - 1.0 * inch, H * 0.42, W / 2 + 1.0 * inch, H * 0.42)
    aralikli(c, "ASTROLOVEART", "Mont-SB", 10, W / 2, H * 0.385, aralik=2.4, renk=ALTIN)
    c.setFont("Mont-R", 10.5)
    c.setFillColor(MUREKKEP)
    c.drawCentredString(W / 2, H * 0.355, MAGAZA_METIN)
    tw = pdfmetrics.stringWidth(MAGAZA_METIN, "Mont-R", 10.5)
    c.linkURL(MAGAZA_URL, (W / 2 - tw / 2, H * 0.355 - 3, W / 2 + tw / 2, H * 0.355 + 11), relative=0)


# ---------------------------------------------------------------- render
def pdf_sayfa_render(pdf_yolu, dpi=300, sayfalar=None):
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(pdf_yolu)
    out = []
    for i in range(len(doc)):
        if sayfalar is not None and i not in sayfalar:
            continue
        pg = doc[i]
        bmp = pg.render(scale=dpi / 72.0)
        out.append(bmp.to_pil().convert("RGB"))
    doc.close()
    return out


def tek_parca_pdf(yol, w, h, ciz):
    """Tek bir etiket/kuponu kendi boyunda PDF'e cizer (ilan gorseli icin)."""
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(yol, pagesize=(w, h))
    ciz(c, 0, 0)
    c.showPage()
    c.save()
    return yol


def golge_yapistir(zemin, parca, x, y, aci=0.0, golge=28, ofset=(14, 22), opak=120):
    """Parcayi hafif donmus ve yumusak golgeli yapistirir (duz yerlesim)."""
    p = parca.convert("RGBA")
    if aci:
        p = p.rotate(aci, resample=Image.BICUBIC, expand=True)
    alfa = p.getchannel("A")
    g = Image.new("RGBA", (p.width + golge * 4, p.height + golge * 4), (0, 0, 0, 0))
    gm = Image.new("L", g.size, 0)
    gm.paste(alfa, (golge * 2, golge * 2))
    gm = gm.filter(ImageFilter.GaussianBlur(golge))
    gm = gm.point(lambda v: v * opak // 255)
    siyah = Image.new("RGBA", g.size, (5, 8, 20, 255))
    siyah.putalpha(gm)
    zemin.alpha_composite(siyah, (int(x - golge * 2 + ofset[0]), int(y - golge * 2 + ofset[1])))
    zemin.alpha_composite(p, (int(x), int(y)))


def doku_zemin(boyut, renk, tohum=7, genlik=6):
    """Duz renk zemine cok hafif kumas/kagit dokusu (gurultu)."""
    import random
    random.seed(tohum)
    w, h = boyut
    kucuk = Image.new("L", (w // 8, h // 8))
    kucuk.putdata([128 + random.randint(-genlik, genlik) for _ in range((w // 8) * (h // 8))])
    kucuk = kucuk.resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))
    taban = Image.new("RGB", (w, h), renk)
    r, g, b = taban.split()
    from PIL import ImageChops
    ekle = lambda ch: ImageChops.add(ch, kucuk, 1, -128)
    return Image.merge("RGB", (ekle(r), ekle(g), ekle(b))).convert("RGBA")


def jpeg_kaydet(im, yol, kalite=90):
    im.convert("RGB").save(yol, "JPEG", quality=kalite, optimize=True, progressive=True, dpi=(300, 300))
    return yol


def mb(yol):
    return os.path.getsize(yol) / (1024 * 1024)


def sayfa_onizleme(sayfa_imler, boyut=3000, zemin=(233, 228, 218), bosluk=0.06, aci=None):
    """Sayfa render'larini kare onizlemede yan yana yerlestirir (ek yazi yok)."""
    n = len(sayfa_imler)
    Z = doku_zemin((boyut, boyut), zemin, genlik=3)
    kenar = int(boyut * bosluk)
    ara = int(boyut * 0.035)
    alan_w = boyut - 2 * kenar - (n - 1) * ara
    alan_h = boyut - 2 * kenar
    oran = sayfa_imler[0].width / sayfa_imler[0].height
    h = min(alan_h, int(alan_w / n / oran))
    w = int(h * oran)
    toplam = n * w + (n - 1) * ara
    x = (boyut - toplam) // 2
    y = (boyut - h) // 2
    for i, s in enumerate(sayfa_imler):
        p = s.resize((w, h), Image.LANCZOS)
        a = 0 if aci is None else aci[i]
        golge_yapistir(Z, p, x, y, aci=a, golge=22, ofset=(10, 16), opak=90)
        x += w + ara
    return Z


def izgara_onizleme(sayfa_imler, sutun, boyut=3000, zemin=(22, 33, 62)):
    """Tum sayfalarin kucuk izgarasi ('icerik' gorseli)."""
    n = len(sayfa_imler)
    satir = math.ceil(n / sutun)
    Z = doku_zemin((boyut, boyut), zemin, genlik=3)
    kenar = int(boyut * 0.05)
    ara = int(boyut * 0.03)
    oran = sayfa_imler[0].width / sayfa_imler[0].height
    w = (boyut - 2 * kenar - (sutun - 1) * ara) // sutun
    h = int(w / oran)
    if satir * h + (satir - 1) * ara > boyut - 2 * kenar:
        h = (boyut - 2 * kenar - (satir - 1) * ara) // satir
        w = int(h * oran)
    tw = sutun * w + (sutun - 1) * ara
    th = satir * h + (satir - 1) * ara
    x0 = (boyut - tw) // 2
    y0 = (boyut - th) // 2
    for i, s in enumerate(sayfa_imler):
        r, k = divmod(i, sutun)
        # son satir ortalanir
        bu_satir = min(sutun, n - r * sutun)
        xs = (boyut - (bu_satir * w + (bu_satir - 1) * ara)) // 2
        p = s.resize((w, h), Image.LANCZOS)
        golge_yapistir(Z, p, xs + k * (w + ara), y0 + r * (h + ara), golge=16, ofset=(8, 12), opak=140)
    return Z


def zarf(w, h, renk=(196, 160, 116)):
    """Kraft zarf arka yuzu (kapak flap cizgileriyle), PIL ile duz cizim."""
    im = Image.new("RGBA", (w, h), renk + (255,))
    d = ImageDraw.Draw(im)
    koyu = tuple(max(0, v - 22) for v in renk) + (255,)
    acik = tuple(min(255, v + 10) for v in renk) + (255,)
    # yan kanatlar
    d.polygon([(0, 0), (int(w * 0.46), int(h * 0.55)), (0, h)], fill=acik)
    d.polygon([(w, 0), (int(w * 0.54), int(h * 0.55)), (w, h)], fill=acik)
    # alt kanat
    d.polygon([(0, h), (w // 2, int(h * 0.42)), (w, h)], fill=renk + (255,))
    # ust kapak
    d.polygon([(0, 0), (w // 2, int(h * 0.58)), (w, 0)], fill=tuple(max(0, v - 8) for v in renk) + (255,))
    d.line([(0, 0), (w // 2, int(h * 0.58)), (w, 0)], fill=koyu, width=max(2, w // 400))
    d.line([(0, h), (w // 2, int(h * 0.42))], fill=koyu, width=max(1, w // 600))
    d.line([(w, h), (w // 2, int(h * 0.42))], fill=koyu, width=max(1, w // 600))
    return im


def yuvarlak_maske(im, r):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], r, fill=255)
    im = im.convert("RGBA")
    im.putalpha(m)
    return im
