"""w06_alt_satir.py testleri (ag yok). Her kapi bilinen PASS + bilinen FAIL ile (PR #128 inceleme 1. tur YUKSEK-2).
Kart: sentetik W06 (ust icerik + eski satir) JPEG q95 ve Etsy CDN benzeri JPEG q85 (gercek JPEG kodlamasi; 4:2:0). Bozma testleri
cizim / kayit adimini (M.ciz, M.kaydet) ya da sabitleri degistirir; kapi kapatilirsa (or. `if False`) ilgili test FAIL verir.
Gercek kart: W06_GERCEK=<klasor> verilirse klasordeki her *.jpg bilinen PASS olarak da kosar (10 Ara canli W06 kopyalari; depoda yok).
Kosu: python scripts/galeri_duzeltme/test_w06_alt_satir.py  (Pillow 11.0.0 + numpy 2.1.3 + requests: etsy_common)"""
import glob, os, socket, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import w06_alt_satir as M  # noqa: E402
import etsy_common  # noqa: E402,F401  (requests / ssl ag kapatilmadan once yuklenir)


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok   # ag kapali (emsal scripts/sosyal/test_metricool_yedek.py:19-25)
socket.create_connection = _ag_yok

ZEMIN = (0xF4, 0xEF, 0xE9)


def kart(eski=True, komsu=False, boyut=(3000, 2250), metin=M.ESKI_METIN, alt_kayma=0):
    im = Image.new("RGB", boyut, ZEMIN); d = ImageDraw.Draw(im)
    if alt_kayma:   # alt komsu (zemin olcusu) ust komsudan farkli renk: dolgu alt komsuya uyar, y 2000'de dikis
        d.rectangle([0, M.BANT[1], boyut[0], boyut[1]], fill=tuple(v + alt_kayma for v in ZEMIN))
    d.rectangle([600, 400, 2400, 1800], fill=(20, 20, 60))           # ust icerik
    if eski:
        f = ImageFont.truetype(str(M.FONT), 58, layout_engine=ImageFont.Layout.BASIC); f.set_variation_by_axes([400])
        w = f.getlength(metin)
        ink = f.getbbox("Hg"); yy = M.NOT_Y + (58 - (ink[3] - ink[1])) / 2 - ink[1]
        d.text((1500 - w / 2, yy), metin, font=f, fill=M.MUREKKEP)
    if komsu:
        d.rectangle([1400, 1950, 1600, 1990], fill=(0, 0, 0))
    return im


def kos(im, metin=M.VARSAYILAN, q=95, ss=0):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "X.jpg"; im.save(p, "JPEG", quality=q, subsampling=ss)
        try:
            b, r = M.isle(p, metin)
            return "PASS", r
        except SystemExit as e:
            return str(e), None


def bozuk(ad, f, **degis):
    """M'nin bir adimini / sabitini gecici degistirip kosar"""
    eski = {k: getattr(M, k) for k in degis}
    for k, v in degis.items():
        setattr(M, k, v)
    try:
        return f()
    finally:
        for k, v in eski.items():
            setattr(M, k, v)


def ciz_ile(bant_f):
    """karta bant_f(zemin, metin) bandini yapistiran bozuk ciz"""
    def c(im, zemin, metin):
        y = im.copy(); y.paste(Image.fromarray(bant_f(zemin, metin)), (0, M.BANT[0])); return y
    return c


def bant_font(f_al, renk=M.MUREKKEP, dolgu=0):
    def b(zemin, metin):
        z = tuple(int(round(v)) + dolgu for v in zemin)
        im = Image.new("RGB", (M.W, M.BANT[1] - M.BANT[0]), z); d = ImageDraw.Draw(im); f = f_al()
        tw = f.getlength(metin); ink = f.getbbox("Hg"); yy = M.NOT_Y + (M.BOY - (ink[3] - ink[1])) / 2 - ink[1]
        d.text((M.W / 2 - tw / 2, yy - M.BANT[0]), metin, font=f, fill=renk)
        return np.asarray(im)
    return b


def manrope(boy=58, agirlik=400):
    def f():
        x = ImageFont.truetype(str(M.FONT), boy, layout_engine=ImageFont.Layout.BASIC); x.set_variation_by_axes([agirlik]); return x
    return f


def main():
    T = []
    def t(ad, s, bekle):
        ok = s == "PASS" if bekle == "PASS" else any(s.startswith(b) for b in bekle)
        T.append((ad, ok, s))
    s, r = kos(kart()); t("bilinen PASS (q95)", s if (r and abs(r["merkez"] - 1500) <= 3) else "x", "PASS")
    s, _ = kos(kart(), q=85, ss=2); t("bilinen PASS (Etsy benzeri q85 4:2:0)", s, "PASS")
    s, _ = kos(kart(), M.ALTERNATIF); t("bilinen PASS (alternatif metin)", s, "PASS")
    # k0
    s, _ = kos(kart(), "Every color as a digital file"); t("k0 izinsiz metin FAIL", s, ("DUR k0",))
    s, _ = bozuk("", lambda: kos(kart()), SURUM=("12.3.0", "2.1.3")); t("k0 Pillow surumu FAIL", s, ("DUR k0",))
    s, _ = bozuk("", lambda: kos(kart()), BOY=60); t("k0 boy 60 FAIL", s, ("DUR k0",))
    s, _ = bozuk("", lambda: kos(kart()), MUREKKEP=(0, 0, 0)); t("k0 renk siyah FAIL", s, ("DUR k0",))
    s, _ = bozuk("", lambda: kos(kart()), AGIRLIK=700); t("k0 agirlik 700 FAIL", s, ("DUR k0",))
    s, _ = bozuk("", lambda: kos(kart()), FONT_SHA="0" * 64); t("k0 font sha FAIL", s, ("DUR k0",))
    # k1, k2
    s, _ = kos(kart(boyut=(2000, 1500))); t("k1 boyut FAIL", s, ("DUR k1",))
    s, _ = kos(kart(komsu=True)); t("k2 komsu FAIL", s, ("DUR k2",))
    s, _ = kos(kart(eski=False)); t("k2 eski satir yok FAIL", s, ("DUR k2",))
    s, _ = kos(kart(metin="Every size as a print or a digital file")); t("k2 yanlis kart (Every size) FAIL", s, ("DUR k2",))
    s, _ = kos(kart(metin="Every color as a print or a digital fil")); t("k2 eksik harf FAIL", s, ("DUR k2",))
    # k3
    for m in ("Every color as a digital file", "Every color printable"):
        try:
            M.yasak_kapisi(m); s = "PASS"
        except SystemExit as e:
            s = str(e)
        t(f"k3 yerel yasak FAIL ({m})", s, ("DUR k3",))
    try:
        M.yasak_kapisi("Every color on premium paper"); s = "PASS"
    except SystemExit as e:
        s = str(e)
    t("k3 etsy_common KESIN (premium) FAIL", s, ("DUR: metin yasak",))
    # k4
    def ciz_k4(im, zemin, metin):
        y = M.__dict__["_ciz0"](im, zemin, metin); ImageDraw.Draw(y).point((10, 10), fill=(0, 0, 0)); return y
    M._ciz0 = M.ciz
    s, _ = bozuk("", lambda: kos(kart()), ciz=ciz_k4); t("k4 bant disi degisim FAIL", s, ("DUR k4",))
    # k5 / k7 (cizim bozmalari)
    kay = lambda dx: (lambda z, m: np.roll(M.bant_ciz(z, m), dx, axis=1))  # noqa: E731
    s, _ = bozuk("", lambda: kos(kart()), ciz=ciz_ile(kay(20))); t("k5 yatay kayma 20 px FAIL", s, ("DUR k5",))
    s, _ = bozuk("", lambda: kos(kart()), ciz=ciz_ile(lambda z, m: np.roll(M.bant_ciz(z, m), 12, axis=0))); t("k5 dikey kayma 12 px FAIL", s, ("DUR k5",))
    s, _ = bozuk("", lambda: kos(kart()), ciz=lambda im, z, m: im.copy()); t("k5/k7 eski metin kaldi FAIL", s, ("DUR k5", "DUR k7"))
    def yarim(im, z, m):
        y = im.copy(); y.paste(Image.fromarray(M.bant_ciz(z, m)[:, :1500]), (0, M.BANT[0])); return y
    s, _ = bozuk("", lambda: kos(kart()), ciz=yarim); t("k5/k7 bandin yarisi FAIL", s, ("DUR k5", "DUR k7"))
    s, _ = bozuk("", lambda: kos(kart()), ciz=lambda im, z, m: (lambda y: (y.paste(Image.new("RGB", (M.W, 140), tuple(int(v) for v in z)), (0, M.BANT[0])), y)[1])(im.copy()))
    t("k5 yeni satir cizilmedi FAIL", s, ("DUR k5",))
    s, _ = bozuk("", lambda: kos(kart()), ciz=ciz_ile(bant_font(manrope(70, 700)))); t("k5/k7 Manrope 700 70 px FAIL", s, ("DUR k5", "DUR k7"))
    s, _ = bozuk("", lambda: kos(kart()), ciz=ciz_ile(bant_font(lambda: ImageFont.load_default(58)))); t("k5/k7 baska font FAIL", s, ("DUR k5", "DUR k7"))
    s, _ = bozuk("", lambda: kos(kart()), ciz=ciz_ile(bant_font(manrope(), renk=(0, 0, 0)))); t("k7 yazi siyah FAIL", s, ("DUR k7",))
    s, _ = bozuk("", lambda: kos(kart()), ciz=ciz_ile(bant_font(manrope(), renk=(150, 150, 150)))); t("k7 yazi gri 150 FAIL", s, ("DUR k5", "DUR k7"))
    for dl in (-10, -30):
        s, _ = bozuk("", lambda: kos(kart()), ciz=ciz_ile(bant_font(manrope(), dolgu=dl))); t(f"k7 dolgu zeminden {dl} FAIL", s, ("DUR k7",))
    s, _ = bozuk("", lambda: kos(kart()), ciz=ciz_ile(bant_font(manrope(), dolgu=-2))); t("k7 dolgu zeminden -2 FAIL", s, ("DUR k7",))
    # k8 dolgu ~ ust komsu (ORTA-1, 2. tur)
    for ak in (6, -6):
        s, _ = kos(kart(alt_kayma=ak)); t(f"k8 zemin {ak:+d} birim kaymis (alt komsu) FAIL", s, ("DUR k8",))
    s, r = kos(kart(alt_kayma=1)); t("k8 bilinen PASS (alt komsu +1, olcum payi icinde)", s if (r and r["ust_fark"] <= M.UST_PAY) else str(s), "PASS")
    # k6
    def kaydet_dusuk(im):
        import io
        o = io.BytesIO(); im.save(o, "JPEG", quality=20); return o.getvalue()
    s, _ = bozuk("", lambda: kos(kart()), kaydet=kaydet_dusuk); t("k6 JPEG q20 FAIL", s, ("DUR k6",))
    # main: --out girdi klasoru
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "X.jpg"; kart().save(p, "JPEG", quality=95)
        try:
            M.main([str(p), "--out", td]); s = "PASS"
        except SystemExit as e:
            s = str(e)
        t("--out = girdi klasoru FAIL", s, ("DUR: --out",))
        o = Path(td) / "o"
        rc = M.main([str(p), "--out", str(o)])
        t("main bilinen PASS (cikti + OZET)", "PASS" if rc == 0 and (o / "X.jpg").is_file() and (o / "W06_ALT_SATIR_OZET.csv").is_file() else "x", "PASS")
    # DUSUK-1: toplu iste bir kart DUR -> OZET yine yazilir (DUR satiri + neden), DUR kartin ciktisi yok, cikis 1
    import csv
    with tempfile.TemporaryDirectory() as td:
        pa, pb = Path(td) / "A.jpg", Path(td) / "B.jpg"
        kart().save(pa, "JPEG", quality=95); kart(komsu=True).save(pb, "JPEG", quality=95)
        o = Path(td) / "o"
        rc = M.main([str(pb), str(pa), "--out", str(o)])
        oz = o / "W06_ALT_SATIR_OZET.csv"
        rows = list(csv.DictReader(open(oz, encoding="utf-8"))) if oz.is_file() else []
        d = {x["ad"]: x for x in rows}
        ok = (rc == 1 and len(rows) == 2 and d.get("B.jpg", {}).get("durum") == "DUR" and d["B.jpg"]["neden"].startswith("DUR k2")
              and d["B.jpg"]["cikti_sha256"] == "" and d.get("A.jpg", {}).get("durum") == "PASS" and len(d["A.jpg"]["cikti_sha256"]) == 64
              and (o / "A.jpg").is_file() and not (o / "B.jpg").exists())
        t("toplu: DUR kart OZET'te (durum + neden), PASS kart cikti, rc 1", "PASS" if ok else f"rc {rc} rows {rows}", "PASS")
    # gercek kartlar (istege bagli)
    g = os.environ.get("W06_GERCEK")
    if g:
        for f in sorted(glob.glob(os.path.join(g, "*.jpg"))):
            try:
                M.isle(Path(f), M.VARSAYILAN); s = "PASS"
            except SystemExit as e:
                s = str(e)
            t(f"gercek kart {os.path.basename(f)}", s, "PASS")
    for ad, ok, s in T:
        print(("PASS " if ok else "FAIL ") + ad + ("" if ok else f"  -> {s[:140]}"))
    print(f"{sum(ok for _, ok, _ in T)}/{len(T)}")
    return 0 if all(ok for _, ok, _ in T) else 1


if __name__ == "__main__":
    sys.exit(main())
