# -*- coding: utf-8 -*-
"""Tekil burc isaretleri (altin, S4 ISARETLER_HR kaynagi) + cift sembolunun yaninda yerlesim alternatifleri.
Serdar karari KARARLAR_20261219_12 (Merkez 19 Ara): ozgun cift sembolunun tek durdugu sayfalara iki tekil burc isareti eklenir.

Kaynak: Drive ISARETLER_HR (<BURC>.png, duz bordo zemin (40, 0, 0) uzerinde altin kabartma). hazirla() zemini ayirir,
kirpar ve RGBA onbellege yazar (kaynak ve hedef sha256 _ISARET.json'da). Onbellek dizini: ANY_SIGN_ISARET_ONBELLEK.

Cizim (ciz): altin_kayit.KAYIT'a tur="isaret" (burc, boy) yazilir; MASKE modunda isaret yerine oge kimlik renginde siluet
cizilir -> j kapisi isareti diger altin ogeler gibi tek tek olcer (sembolden farkli olarak isaret olculur).
Kimlik kapisi (kimlik_kapisi): normal PDF'te her isaret kutusundaki altin siluet beklenen burcun siluetiyle IoU >= ESIK ve
onbellekteki diger burclardan daha yakin olmali; ayrica sayfadaki isaretler ciftin iki burcu olmali. Siluet referansi cizilen
onbellek dosyasidir: kaynagin dogru burc oldugu ONAYLI_KAYNAK (goz kontrolu yapilmis kaynak sha256) ile baglanir; listede
olmayan kaynak hazirla()'da durur (inceleme bulgusu 3: kimlik kendi kaynagini dogruluyordu)."""
import hashlib
import json
import os
import tempfile

import numpy as np
from PIL import Image

import altin_kayit as AK
import g1g2_ortak as O

ZEMIN = (40, 0, 0)          # 19 Ara olcum: PISCES / SCORPIO / ARIES kose pikselleri (40, 0, 0), std < 0.4
ESIK_G = 40                  # altin piksel: G kanali > 40 (zemin G = 0)
PX = 1200                    # onbellek: uzun kenar piksel
IOU_ESIK = 0.80             # 19 Ara olcum (olcum_boy_j, 300 dpi, 0.55-1.25 in, adaylar 4 burc): dogru 0.921-0.994, diger <= 0.143
KIMLIK_DPI = 300
ISARET_MIN_PT = 0.55 * 72   # 19 Ara j olcumu (olcum_boy_j, krem + lacivert): 0.55 in ve ustu PASS; SCORPIO 0.50 in FAIL (dP90 -4.72)
CIZME = False               # yer kapisi icin: isaret kutusu hesaplanir, cizilmez (zemin bos mu olculur)
# Goz kontrolu (19 Ara, bu oturumda goruntulendi: dogru burc isareti, duz bordo zemin) yapilmis ISARETLER_HR kaynaklari.
# DejaVu vektor gliflerine otomatik siniflama guvenilir degil (19 Ara olcum: SCORPIO / VIRGO payi 1.08, VIRGO yanlis siniflandi);
# bu yuzden kaynak-burc baglantisi insan onayli sha256 ile kurulur. Yeni burc eklenirken once goz kontrolu, sonra bu liste.
ONAYLI_KAYNAK = {
    "PISCES": "6c7847f69aedba0751016a2bb66488957b79603038b0c1249bb7b0670737b7bb",
    "SCORPIO": "be161343f6fe21808749e6d52ced58feceb0589e1fec04996747ac6e5dad86a6",
    "ARIES": "dac830bec6c10f12ebb47ab36b5d26ee5b1ddede120d580582e85c9707f9a7bc",
    "VIRGO": "d3f007d93ca5b335def936337b0907386850de996352d1ed2c27c33914ab8861",
}
_OKU, _SIL = {}, {}


def dizin(d=None):
    d = d or os.environ.get("ANY_SIGN_ISARET_ONBELLEK")
    if not d:
        raise O.OnbellekHatasi("isaret onbellegi yok: ANY_SIGN_ISARET_ONBELLEK (isaret_altin.hazirla)")
    return d


def _sha(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def hazirla(kaynak_dizin, hedef_dizin, burclar, px=PX, onayli=None):
    """<kaynak>/<BURC>.png -> <hedef>/<BURC>_isaret.png (RGBA, kirpik, uzun kenar px). Zemin ayirma: G > ESIK_G ikili maske
    tam cozunurlukte, kucultmede alfa yumusar (alfa onceden carpilmis yeniden ornekleme: kenarda bordo sacak kalmaz)."""
    os.makedirs(hedef_dizin, exist_ok=True)
    man_yol = os.path.join(hedef_dizin, "_ISARET.json")
    man = json.load(open(man_yol)) if os.path.exists(man_yol) else {}
    onayli = ONAYLI_KAYNAK if onayli is None else onayli
    for b in burclar:
        k = os.path.join(kaynak_dizin, f"{b}.png")
        if onayli.get(b) != _sha(k):
            raise ValueError(f"{b}: kaynak onayli listede yok (sha256 {_sha(k)[:12]}): once goz kontrolu, sonra ONAYLI_KAYNAK")
        a = np.asarray(Image.open(k).convert("RGB"))
        kose = a[[2, 2, -3, -3], [2, -3, 2, -3]].astype(int)
        if np.abs(kose - np.array(ZEMIN)).max() > 3:
            raise ValueError(f"{b}: zemin beklenen (40, 0, 0) degil: {kose.tolist()}")
        m = a[..., 1].astype(int) > ESIK_G
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        rgba = np.dstack([a[y0:y1, x0:x1], (m[y0:y1, x0:x1] * 255).astype(np.uint8)])
        im = Image.fromarray(rgba, "RGBA")
        s = px / max(im.size)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS, reducing_gap=3.0)
        h = os.path.join(hedef_dizin, f"{b}_isaret.png")
        im.save(h, optimize=False)
        man[b] = dict(kaynak_sha256=_sha(k), hedef=os.path.basename(h), hedef_sha256=_sha(h), boyut=list(im.size))
    json.dump(man, open(man_yol, "w"), indent=1, sort_keys=True)
    return man


def yol(burc, d=None):
    d = dizin(d)
    y = os.path.join(d, f"{burc}_isaret.png")
    man = json.load(open(os.path.join(d, "_ISARET.json")))
    if burc not in man or _sha(y) != man[burc]["hedef_sha256"]:
        raise O.OnbellekHatasi(f"isaret onbellegi dogrulanamadi: {burc}")
    return y


def oran(burc):
    w, h = Image.open(yol(burc)).size
    return w / h


def _okuyucu(y):
    from reportlab.lib.utils import ImageReader
    if y not in _OKU:
        _OKU[y] = ImageReader(y)
    return _OKU[y]


def _siluet(y, i):
    k = (y, i)
    if k not in _SIL:
        im = Image.open(y).convert("RGBA")
        s = Image.new("RGBA", im.size, AK.id_renk(i) + (255,))
        s.putalpha(im.getchannel("A"))
        h = os.path.join(tempfile.gettempdir(), f"v6_isaret_{i}_" + os.path.basename(y))
        s.save(h)
        _SIL[k] = _okuyucu(h)
    return _SIL[k]


def ciz(c, burc, cx, cy, yukseklik):
    """Isareti (cx, cy) merkezli, yukseklik pt boyunda cizer; genislik orandan. Donus (genislik, yukseklik)."""
    y = yol(burc)
    w = yukseklik * oran(burc)
    x0, y0 = cx - w / 2, cy - yukseklik / 2
    kutu = AK._kutu(c, x0, y0, x0 + w, y0 + yukseklik)
    if CIZME:
        return w, yukseklik
    i = AK._yeni(c, "isaret", kutu, boy=round(yukseklik, 3), burc=burc)
    c.drawImage(_siluet(y, i) if AK.MASKE else _okuyucu(y), x0, y0, w, yukseklik, mask="auto")
    return w, yukseklik


# ---------------------------------------------------------------- yerlesim alternatifleri
# A, C, D: grup sembolun onayli kutusunun YUKSEKLIGINE sigar (genislik kutuyu asabilir); B: sembol %66, isaretler yanda (grup
# genisligi kutuyu asar). Isaret en az ISARET_MIN_PT, sembol gerekirse kuculur ama isaretten kucuk olmaz. Sembol kutunun %40'indan
# ya da isaretten kucuk kalacaksa her duzende ortak kucuk yerlesim (sembol ayni boy, isaretler iki yanda). Isaretin ve sonsuz
# isaretinin baska bir seyin ustune binmedigini yer kapisi olcer.
DUZENLER = {
    "A": "Altta yan yana: iki isaret sembolun altinda yan yana; grup sembolun eski kutusuna sigar",
    "B": "Iki yanda: sembol kuculur, isaretler sembolun solunda ve saginda, dikey ortada",
    "C": "Ustte: iki isaret sembolun ustunde yan yana; grup sembolun eski kutusuna sigar",
    "D": "Sonsuzluk ile: altta 'isaret ∞ isaret' satiri (∞ altin yazi); grup sembolun eski kutusuna sigar",
}
HI_ORAN = dict(A=0.22, B=0.28, C=0.18, D=0.22)
ARA_MIN = 6.0           # isaret ile sembol arasi en az 6 pt: yer kapisi payi 4 pt (inceleme bulgusu 1: 3.46 pt aralik yer FAIL verdi)
SEMBOL_EN_AZ = 0.40


def _kucuk(a, b, cx, cy, gw, gh, ra, rb):
    hi, ara = ISARET_MIN_PT, 0.1 * 72
    return (cx, cy, gw, gh), [(a, cx - gw / 2 - ara - hi * ra / 2, cy, hi), (b, cx + gw / 2 + ara + hi * rb / 2, cy, hi)], None


def yerlesim(duzen, a, b, cx, cy, gw, gh):
    """Donus: (sembol (cx, cy, gw, gh), [(burc, cx, cy, h)], sonsuz (x, y, boy) | None). Sol isaret a (cift adindaki ilk burc)."""
    ra, rb = oran(a), oran(b)
    oran_s = gw / gh
    hi = max(gh * HI_ORAN[duzen], ISARET_MIN_PT)
    if duzen == "B":
        sh = gh * 0.66
        if sh < hi:                                   # sembol isaretten kucuk kalmaz (inceleme bulgusu 8)
            return _kucuk(a, b, cx, cy, gw, gh, ra, rb)
        sw, ara = sh * oran_s, max(gh * 0.07, ARA_MIN)
        return (cx, cy, sw, sh), [(a, cx - sw / 2 - ara - hi * ra / 2, cy, hi), (b, cx + sw / 2 + ara + hi * rb / 2, cy, hi)], None
    ara = max(gh * 0.04, ARA_MIN)
    sh = min(gh * (0.78 if duzen == "C" else 0.74), gh - ara - hi)
    if sh < gh * SEMBOL_EN_AZ or sh < hi:
        return _kucuk(a, b, cx, cy, gw, gh, ra, rb)
    sw = sh * oran_s
    if duzen == "C":
        sy = cy - gh / 2 + sh / 2
        iy = sy + sh / 2 + ara + hi / 2
    else:
        sy = cy + gh / 2 - sh / 2
        iy = sy - sh / 2 - ara - hi / 2
    if duzen == "D":
        sboy = hi * 0.9
        d = hi * max(ra, rb) / 2 + sboy * 0.62
        return (cx, sy, sw, sh), [(a, cx - d, iy, hi), (b, cx + d, iy, hi)], (cx, iy, sboy)
    d = hi * max(ra, rb) / 2 + max(gh * 0.05, 4)
    return (cx, sy, sw, sh), [(a, cx - d, iy, hi), (b, cx + d, iy, hi)], None


def sembol_ve_isaret(c, sym, oran_s, cx, cy, yukseklik, genislik, duzen, a, b, sym_k=None):
    """Onayli sembol cizimini (altin_kayit.sembol_ciz) duzene gore kucultup isaretleri ekler."""
    import zengin_ortak as Z
    if yukseklik is None:
        yukseklik = genislik / oran_s
    if genislik is None:
        genislik = yukseklik * oran_s
    gw, gh = (yukseklik * oran_s, yukseklik) if genislik / oran_s > yukseklik else (genislik, genislik / oran_s)
    (sx, sy, sw, sh), isr, son = yerlesim(duzen, a, b, cx, cy, gw, gh)
    AK.sembol_ciz(c, sym, oran_s, sx, sy, yukseklik=sh, genislik=sw)
    for burc, x, y, h in isr:
        ciz(c, burc, x, y, h)
    if son and not CIZME:
        x, y, boy = son
        from reportlab.pdfbase import pdfmetrics
        asc, desc = pdfmetrics.getAscent("Corm-SB", boy), pdfmetrics.getDescent("Corm-SB", boy)
        n = len(AK.KAYIT)
        Z.altin_yazi(c, sym_k or sym, "\u221e", "Corm-SB", boy, x, y - (asc + desc) / 2)
        if len(AK.KAYIT) == n + 1:
            AK.KAYIT[-1]["sonsuz"] = True               # yer kapisi bu kutuyu da olcer
    return isr


# ---------------------------------------------------------------- kimlik kapisi (K8 / cift eslemesi isaretleri de denetler)
def _maske_beklenen(burc, w, h):
    im = Image.open(yol(burc)).getchannel("A").resize((w, h), Image.BILINEAR)
    return np.asarray(im) > 127


def kimlik_kapisi(pdf_yol, kayit, a, b, dpi=KIMLIK_DPI, adaylar=None):
    """Her isaret kaydi: normal render'da kutudaki altin siluet (R - B > 60 ve R > 110) ile beklenen burc siluetinin IoU'su
    >= IOU_ESIK ve onbellekteki her baska burcun IoU'sundan buyuk; kayittaki burc ciftte olmali; isaret olan her sayfada
    ciftin iki burcu da bulunmali."""
    import pypdfium2 as pdfium
    adaylar = adaylar or sorted(json.load(open(os.path.join(dizin(), "_ISARET.json"))))
    d = pdfium.PdfDocument(pdf_yol)
    s = dpi / 72.0
    hata, olcum, sayfa_burc = [], [], {}
    render = {}
    for r in [k for k in kayit if k["tur"] == "isaret"]:
        p = r["sayfa"]
        sayfa_burc.setdefault(p, set()).add(r["burc"])
        if r["burc"] not in (a, b):
            hata.append(dict(sayfa=p, neden=f"ciftte olmayan isaret {r['burc']}"))
        if p not in render:
            render[p] = np.asarray(d[p - 1].render(scale=s).to_pil().convert("RGB")).astype(int)
        P = render[p]
        H = P.shape[0]
        x0, y0, x1, y1 = r["kutu"]
        c0, c1, r0, r1 = int(round(x0 * s)), int(round(x1 * s)), int(round(H - y1 * s)), int(round(H - y0 * s))
        reg = P[r0:r1, c0:c1]
        g = ((reg[..., 0] - reg[..., 2]) > 60) & (reg[..., 0] > 110)
        hh, ww = g.shape
        iou = {}
        for z in adaylar:
            e = _maske_beklenen(z, ww, hh)
            iou[z] = float((g & e).sum() / max(1, (g | e).sum()))
        en = max(iou, key=iou.get)
        ok = iou.get(r["burc"], 0) >= IOU_ESIK and en == r["burc"]
        diger = max((v for z, v in iou.items() if z != r["burc"]), default=0.0)
        olcum.append(dict(sayfa=p, burc=r["burc"], iou=round(iou.get(r["burc"], 0), 3), en_yakin=en,
                          en_yakin_diger=round(diger, 3), PASS=ok))
        if not ok:
            hata.append(dict(sayfa=p, neden=f"isaret {r['burc']} siluete uymuyor (en yakin {en}, IoU {iou.get(r['burc'], 0):.2f})"))
    for p, bs in sayfa_burc.items():
        if bs != {a, b}:
            hata.append(dict(sayfa=p, neden=f"sayfada isaretler {sorted(bs)} (beklenen {a} ve {b})"))
    d.close()
    return dict(PASS=not hata and bool(olcum), hata=hata, hata_n=len(hata), n=len(olcum), adaylar=adaylar,
                en_dusuk_iou=min((o["iou"] for o in olcum), default=None),
                en_yuksek_diger=max((o["en_yakin_diger"] for o in olcum), default=None), olcum=olcum)


def bagla(duzen, a, b, sayfalar):
    """O.sembol_ciz -> sembol + isaret (duzen), YALNIZ sayfalar[PDF basligi] kumesindeki sayfalarda (kapsam: sembolun lacivert
    isaretsiz durdugu sayfalar; isaretli_sayfa_kapsami). Diger sayfalarda onayli sembol aynen. Sayfa kodu degismez."""
    def ciz_(c, sym, oran_s, cx, cy, yukseklik=None, genislik=None):
        if c.getPageNumber() in sayfalar.get(c._doc.info.title, ()):
            return sembol_ve_isaret(c, sym, oran_s, cx, cy, yukseklik, genislik, duzen, a, b)
        return AK.sembol_ciz(c, sym, oran_s, cx, cy, yukseklik=yukseklik, genislik=genislik)
    O.sembol_ciz = ciz_


def isaretli_sayfa_kapsami(uret, a, b):
    """Bir uretim (uret() cagrisi) boyunca sayfa basina sembol ve lacivert isaret (sayfa_ortak.isaret_ciz) cagrilarini sayar.
    Donus: {PDF basligi: {"tek": [sembollu, isaretsiz sayfalar], "kismi": [sembollu, isaret var ama iki burcun ikisi yok ya da
    isaret sayisi < 2 x sembol sayisi], "sayi": {sayfa: (sembol, isaret)}}}."""
    import sayfa_ortak as S
    from collections import defaultdict
    sem, isr, bur = defaultdict(int), defaultdict(int), defaultdict(set)
    asil_i, asil_s = S.isaret_ciz, O.sembol_ciz

    def i_(c, burc, *x, **k):
        key = (c._doc.info.title, c.getPageNumber())
        isr[key] += 1
        bur[key].add(burc)
        return asil_i(c, burc, *x, **k)

    def s_(c, *x, **k):
        sem[(c._doc.info.title, c.getPageNumber())] += 1
        return asil_s(c, *x, **k)
    S.isaret_ciz, O.sembol_ciz = i_, s_
    try:
        uret()
    finally:
        S.isaret_ciz, O.sembol_ciz = asil_i, asil_s
    out = {}
    for (t, p), n in sorted(sem.items()):
        d = out.setdefault(t, dict(tek=[], kismi=[], sayi={}))
        d["sayi"][p] = (n, isr[(t, p)])
        if isr[(t, p)] == 0:
            d["tek"].append(p)
        elif bur[(t, p)] != {a, b} or isr[(t, p)] < 2 * n:
            d["kismi"].append(p)
    return out


def yer_kapisi(taban_pdf, yer, dpi=100, pay_pt=4, esik=12, oran_esik=0.001):
    """Isaretsiz cizilen (CIZME=True) sayfada her isaret kutusu (pay_pt genisletilmis) yalniz zeminden olusmali: kutudaki
    piksellerin ortanca renge uzakligi > esik olanlarin orani <= oran_esik. Isaretin baska bir seyin ustune binmesini yakalar."""
    import pypdfium2 as pdfium
    d = pdfium.PdfDocument(taban_pdf)
    s = dpi / 72.0
    hata, olc, rnd = [], [], {}
    for p, (x0, y0, x1, y1) in yer:
        if p not in rnd:
            rnd[p] = np.asarray(d[p - 1].render(scale=s).to_pil().convert("RGB")).astype(int)
        P = rnd[p]
        H, Wp = P.shape[:2]
        r0, r1 = max(0, int((H - (y1 + pay_pt) * s))), min(H, int(H - (y0 - pay_pt) * s) + 1)
        c0, c1 = max(0, int((x0 - pay_pt) * s)), min(Wp, int((x1 + pay_pt) * s) + 1)
        reg = P[r0:r1, c0:c1].reshape(-1, 3)
        med = np.median(reg, 0)
        o = float((np.abs(reg - med).max(1) > esik).mean())
        disari = x0 - pay_pt < 0 or y0 - pay_pt < 0 or x1 + pay_pt > Wp / s or y1 + pay_pt > H / s
        olc.append(dict(sayfa=p, oran=round(o, 5)))
        if o > oran_esik or disari:
            hata.append(dict(sayfa=p, oran=round(o, 4), disari=disari))
    d.close()
    return dict(PASS=not hata, hata=hata[:20], hata_n=len(hata), n=len(olc), en_kotu=max((x["oran"] for x in olc), default=None))
