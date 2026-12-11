"""W06 "Choose Your Color" karti: alt satiri fiziksel metinle degistirir (Merkez 11 Ara, ASKIDA_1A madde 7 ve 9).

Canli / kaynak W06 karti (3000x2250) aynen korunur; yalniz alt not bandi (y 2000-2140, kart_sablon NOT_Y = 0.905 * H) zemin
rengiyle kapatilip yeni satir ayni stille (Manrope 400, 58 px, #2B2220, ortali, ust kenar NOT_Y) yazilir. Etsy YOK.
Yeni bant bant_ciz() ile ayri bir tuvalde cizilir ve karta yapistirilir; kapilar ayni cizimi beklenen olarak kullanir.

Kapilar (biri tutmazsa DUR, cikti yazilmaz; PR #128 inceleme 1. tur sonrasi):
  k0 ortam: Pillow 11.0.0 + numpy 2.1.3 (CLAUDE.md PILLOW; wa-kart-v11 ortami), Manrope.ttf sha256 = FONT_SHA, metin IZINLI
     listesinde ve bant_ciz(REF_ZEMIN, metin) sha256'si sabitlenen REF degeriyle ayni (font / boy / agirlik / renk / yerlesim
     degisirse DUR);
  k1 boyut 3000x2250;
  k2 bant kapisi: bant komsulugunda (y 1925-2000 ve 2140-2250) murekkep yok; bant icindeki eski satir ESKI_METIN: kelime kutulari
     (murekkep sutunlari, bosluk > 12 px) ESKI_KELIME ile ayni sayida ve her kenar +- KUTU_PAY, dikey kutu ESKI_DIKEY +- KUTU_PAY
     (eski satir raqm ile cizilmis; yerel cizim birebir tutmaz, bu yuzden olculmus parmak izi). Baska kart (or. "Every size ...")
     ya da banttaki baska oge varsa DUR;
  k3 yeni metin yasak kelime icermez (yerel YASAK + etsy_common metin_yasak_kapisi ENGEL modu, KESIN liste);
  k4 bant disi pikseller giristekiyle birebir ayni (JPEG kaydindan once);
  k5 yeni satir murekkep kutusu var, yatayda ortali (|merkez - 1500| <= 3 px), dikeyde eski satirla +-6 px, genislik / yukseklik
     beklenen cizimin kutusuyla +- KUTU_PAY;
  k6 JPEG kaydindan sonra bant disi fark p99.9 <= 12 ve max <= 45 (CLAUDE.md GALERI kurali, eski78_gorsel_uret.py esigi);
  k7 JPEG kaydindan sonra bant ~ beklenen bant (bant_ciz(zemin, metin)): p99.9 <= 12 ve max <= 45 (k6 ile ayni JPEG payi) VE
     murekkepsiz bant pikselleri ortalamasi zeminden kanal basina <= ZEMIN_PAY (dolgu kaymasi);
  k8 dolgu ~ ust komsu (PR #128 inceleme 2. tur ORTA-1): zemin alt komsudan (y 2140-2250) olculur; JPEG sonrasi murekkepsiz bant
     pikselleri ortalamasi, giristeki ust komsunun (y 1925-2000) murekkepsiz ortalamasindan kanal basina <= UST_PAY (alt ve ust
     komsu farkli renkteyse y 2000'de dikis gorunur). Olcum 11 Ara: 78 cikti kartta ust komsu ~ dolgu farki max kanal
     min 0,054 / medyan 0,054 / max 0,065; UST_PAY = ZEMIN_PAY = 1,5 (6 birimlik zemin kaymasi FAIL).
Metinde rakam yok, raqm gerekmez.
Cikti: <out>/<ad>.jpg (q95, 4:4:4) + <out>/W06_ALT_SATIR_OZET.csv (ad, durum, neden, giris_sha256, cikti_sha256, kapilar). --out
girdi klasorlerinden biri olamaz. Toplu iste bir kart DUR verirse o kartin ciktisi yazilmaz, OZET satirinda durum DUR + neden olur,
oteki kartlar islenir, OZET yine yazilir ve cikis kodu 1 olur.
"""
import argparse, csv, hashlib, io, re, sys
from pathlib import Path

import numpy as np
import PIL
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "etsy"))
FONT = HERE.parent / "kapak78" / "yd_kart" / "fonts" / "Manrope.ttf"
FONT_SHA = "3ae11c49db0455a3cc33e37d380f20fdb8c7f8b41dc07625c177e3d87a9d6ae6"
SURUM = ("11.0.0", "2.1.3")
W, H = 3000, 2250
NOT_Y = 0.905 * H            # kart_sablon / yd_kart_ornek NOT_Y
BOY, AGIRLIK, MUREKKEP = 58, 400, (0x2B, 0x22, 0x20)
BANT = (2000, 2140)
KOMSU = ((1925, 2000), (2140, 2250))
ESKI_SATIR = (2030, 2100)
ESIK = 40                    # zeminden fark (murekkep)
YASAK = re.compile(r"digital|download|printable|\bfile\b|\bpdf\b|instant", re.I)
VARSAYILAN = "Every color printed to order and shipped unframed"
ALTERNATIF = "Every color printed to order and shipped to your door"   # Merkez 11 Ara karar 1: cerceveli secenek varsa
ESKI_METIN = "Every color as a print or a digital file"
REF_ZEMIN = (244, 239, 233)  # 78 kartin 77'sinde olculen zemin (11 Ara)
REF = {                      # bant_ciz(REF_ZEMIN, metin) sha256 (Pillow 11.0.0 / numpy 2.1.3; 11 Ara olcumu)
    VARSAYILAN: "3c1130ec839aebb6f90f3a62daea378b6ae6383f30f953671e943a0781592a1a",
    ALTERNATIF: "b860a6d4c1efb0e1a9a02d20837e0753dc6e6a7425d73a1fde36e126b1c31be2",
}
# eski satir parmak izi (11 Ara olcumu: 10 Ara canli W06 CDN kopyalarindan her 8.si (10 kart) + PR #93 AQUARIUS_CAPRICORN karti:
# 11/11 ayni; 78 kartin hepsinde eski satir kutusu [1039, 2036, 1962, 2093])
ESKI_KELIME = ((1039, 1180), (1195, 1326), (1341, 1398), (1415, 1441), (1461, 1580), (1597, 1649), (1664, 1690), (1708, 1865),
               (1883, 1962))
ESKI_DIKEY = (2036, 2093)
KUTU_PAY = 2
ZEMIN_PAY = 1.5
UST = (1925, 2000)           # k8 ust komsu
UST_PAY = 1.5                # k8: 78 kart olcumu max 0,065 (11 Ara); 6 birimlik kayma FAIL
JPEG_P999, JPEG_MAX = 12, 45


def murekkep(a, zemin):
    return np.abs(a.astype(int) - np.asarray(zemin, dtype=int)).max(axis=2) > ESIK


def satir_kutusu(m):
    ys, xs = np.nonzero(m)
    return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(ys) else None


def bant_ciz(zemin, metin):
    """beklenen bant (BANT yuksekliginde, W genisliginde RGB uint8): zemin dolgusu + ortali satir"""
    z = tuple(int(round(v)) for v in zemin)
    im = Image.new("RGB", (W, BANT[1] - BANT[0]), z)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(str(FONT), BOY, layout_engine=ImageFont.Layout.BASIC); f.set_variation_by_axes([AGIRLIK])
    tw = f.getlength(metin)
    if tw > W - 2 * 0.07 * W:
        raise SystemExit(f"DUR: metin sigmiyor ({tw:.0f} px)")
    ink = f.getbbox("Hg")
    yy = NOT_Y + (BOY - (ink[3] - ink[1])) / 2 - ink[1]
    d.text((W / 2 - tw / 2, yy - BANT[0]), metin, font=f, fill=MUREKKEP)
    return np.asarray(im)


def kelimeler(m, bosluk=12):
    """murekkep maskesinden kelime kutulari (sutun araliklari; bosluk > bosluk px)"""
    xs = np.nonzero(m.any(axis=0))[0]
    if not len(xs):
        return []
    out, s, p = [], xs[0], xs[0]
    for x in xs[1:]:
        if x - p > bosluk:
            out.append((int(s), int(p))); s = x
        p = x
    out.append((int(s), int(p)))
    return out


def bant_sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def fark(a, b):
    f = np.abs(a.astype(int) - b.astype(int)).max(axis=-1)
    return float(np.percentile(f, 99.9)), int(f.max())


def ortam(metin):
    if (PIL.__version__, np.__version__) != SURUM:
        raise SystemExit(f"DUR k0: Pillow {PIL.__version__} / numpy {np.__version__} (gerekli {SURUM[0]} / {SURUM[1]})")
    if hashlib.sha256(FONT.read_bytes()).hexdigest() != FONT_SHA:
        raise SystemExit("DUR k0: Manrope.ttf sha256 farkli")
    if metin not in REF:
        raise SystemExit(f"DUR k0: metin izinli listede degil: {metin!r}")
    if bant_sha(bant_ciz(REF_ZEMIN, metin)) != REF[metin]:
        raise SystemExit(f"DUR k0: referans cizim degisti ({metin!r}; font / boy / agirlik / renk / yerlesim / raqm)")


def yasak_kapisi(metin):
    if YASAK.search(metin):
        raise SystemExit(f"DUR k3: yasak kelime: {metin!r}")
    from etsy_common import metin_yasak_kapisi
    metin_yasak_kapisi("POST", "/w06_alt_satir", {"metin": metin}, mod="ENGEL")


def ciz(im, zemin, metin):
    """karta yeni bandi yapistirir (test bu adimi bozarak k4 / k5 / k7'yi dener)"""
    yeni = im.copy()
    yeni.paste(Image.fromarray(bant_ciz(zemin, metin)), (0, BANT[0]))
    return yeni


def kaydet(im):
    out = io.BytesIO(); im.save(out, "JPEG", quality=95, subsampling=0)
    return out.getvalue()


def isle(giris, metin):
    ortam(metin)
    im = Image.open(giris).convert("RGB")
    if im.size != (W, H):
        raise SystemExit(f"DUR k1: {giris.name} {im.size}")
    a = np.asarray(im)
    zemin = np.median(a[KOMSU[1][0]:KOMSU[1][1], 100:W - 100].reshape(-1, 3), axis=0)
    for y0, y1 in KOMSU:
        if murekkep(a[y0:y1, 40:W - 40], zemin).any():
            raise SystemExit(f"DUR k2: {giris.name} bant komsulugunda murekkep (y {y0}-{y1})")
    eski = satir_kutusu(murekkep(a[BANT[0]:BANT[1]], zemin))
    if not eski or not (ESKI_SATIR[0] <= eski[1] + BANT[0] and eski[3] + BANT[0] <= ESKI_SATIR[1]):
        raise SystemExit(f"DUR k2: {giris.name} eski satir beklenen yerde degil ({eski})")
    kl = kelimeler(murekkep(a[BANT[0]:BANT[1]], zemin))
    dk = (eski[1] + BANT[0], eski[3] + BANT[0])
    if (len(kl) != len(ESKI_KELIME) or max(abs(u - v) for p, q in zip(kl, ESKI_KELIME) for u, v in zip(p, q)) > KUTU_PAY
            or max(abs(u - v) for u, v in zip(dk, ESKI_DIKEY)) > KUTU_PAY):
        raise SystemExit(f"DUR k2: {giris.name} eski satir '{ESKI_METIN}' degil (kelime {kl}, dikey {dk})")
    yasak_kapisi(metin)
    yeni = ciz(im, zemin, metin)
    b = np.asarray(yeni)
    dis = np.ones(H, bool); dis[BANT[0]:BANT[1]] = False
    if not np.array_equal(a[dis], b[dis]):
        raise SystemExit(f"DUR k4: {giris.name} bant disi degisti")
    beklenen = bant_ciz(zemin, metin)
    bk = satir_kutusu(murekkep(beklenen, zemin))
    k = satir_kutusu(murekkep(b[BANT[0]:BANT[1]], zemin))
    if not k:
        raise SystemExit(f"DUR k5: {giris.name} yeni satir cizilmedi")
    merkez = (k[0] + k[2]) / 2
    dy = abs((k[1] + k[3]) / 2 - (eski[1] + eski[3]) / 2)
    if abs(merkez - W / 2) > 3 or dy > 6:
        raise SystemExit(f"DUR k5: {giris.name} merkez {merkez:.1f}, dikey fark {dy:.1f}")
    if abs((k[2] - k[0]) - (bk[2] - bk[0])) > KUTU_PAY or abs((k[3] - k[1]) - (bk[3] - bk[1])) > KUTU_PAY:
        raise SystemExit(f"DUR k5: {giris.name} satir kutusu {k} beklenen {bk} (+-{KUTU_PAY})")
    jb = kaydet(yeni)
    c = np.asarray(Image.open(io.BytesIO(jb)).convert("RGB"))
    p999, mx = fark(c[dis], a[dis])
    if p999 > JPEG_P999 or mx > JPEG_MAX:
        raise SystemExit(f"DUR k6: {giris.name} bant disi JPEG farki p99.9 {p999:.1f} max {mx} (esik {JPEG_P999} / {JPEG_MAX})")
    bp, bm = fark(c[BANT[0]:BANT[1]], beklenen)
    bos = ~murekkep(beklenen, zemin)
    kayma = np.abs(c[BANT[0]:BANT[1]][bos].astype(float).mean(axis=0) - np.asarray(zemin, float)).max()
    if bp > JPEG_P999 or bm > JPEG_MAX or kayma > ZEMIN_PAY:
        raise SystemExit(f"DUR k7: {giris.name} bant beklenen cizimden farkli (p99.9 {bp:.1f} max {bm}, zemin kaymasi {kayma:.2f})")
    ust = a[UST[0]:UST[1], 40:W - 40]
    ust_ort = ust[~murekkep(ust, zemin)].astype(float).mean(axis=0)
    dolgu_ort = c[BANT[0]:BANT[1]][bos].astype(float).mean(axis=0)
    ust_fark = float(np.abs(dolgu_ort - ust_ort).max())
    if not ust_fark <= UST_PAY:
        raise SystemExit(f"DUR k8: {giris.name} dolgu ust komsudan farkli (max kanal {ust_fark:.2f} > {UST_PAY}; ust "
                         f"{np.round(ust_ort, 1).tolist()}, dolgu {np.round(dolgu_ort, 1).tolist()})")
    return jb, dict(dis_p999=round(p999, 1), dis_max=mx, bant_p999=round(bp, 1), bant_max=bm, zemin_kayma=round(float(kayma), 2), ust_fark=round(ust_fark, 3),
                    eski_kutu=[eski[0], eski[1] + BANT[0], eski[2], eski[3] + BANT[0]],
                    yeni_kutu=[k[0], k[1] + BANT[0], k[2], k[3] + BANT[0]], merkez=round(merkez, 1), dy=round(dy, 1),
                    zemin=[int(round(v)) for v in zemin])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("girdiler", nargs="+", help="W06 jpg dosyalari (ad = cikti adi)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--metin", default=VARSAYILAN, choices=[VARSAYILAN, ALTERNATIF])
    a = ap.parse_args(argv)
    out = Path(a.out).resolve()
    if any(Path(g).resolve().parent == out for g in a.girdiler):
        raise SystemExit("DUR: --out girdi klasorlerinden biri (girdi ezilir)")
    out.mkdir(parents=True, exist_ok=True)
    sat, dur = [], 0
    for g in map(Path, a.girdiler):
        gs = hashlib.sha256(g.read_bytes()).hexdigest() if g.is_file() else ""
        try:
            b, r = isle(g, a.metin)
        except SystemExit as e:   # DUSUK-1: DUR olan kart OZET'e yazilir, cikti yok, cikis 1
            dur += 1
            sat.append(dict(ad=g.name, durum="DUR", neden=str(e.code)[:300], giris_sha256=gs, cikti_sha256="", metin=a.metin))
            print(f"DUR {g.name}: {str(e.code)[:200]}")
            continue
        (out / g.name).write_bytes(b)
        sat.append(dict(ad=g.name, durum="PASS", neden="", giris_sha256=gs, cikti_sha256=hashlib.sha256(b).hexdigest(),
                        metin=a.metin, **{k: str(v) for k, v in r.items()}))
        print(f"PASS {g.name} merkez {r['merkez']} dy {r['dy']} bant {r['bant_p999']}/{r['bant_max']} ust {r['ust_fark']}")
    alan = []
    for x in sat:
        alan += [k for k in x if k not in alan]
    with open(out / "W06_ALT_SATIR_OZET.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=alan, restval=""); w.writeheader(); w.writerows(sat)
    if dur:
        print(f"DUR: {dur}/{len(sat)} kart (OZET'te durum DUR)")
    return 1 if dur else 0


if __name__ == "__main__":
    sys.exit(main())
