#!/usr/bin/env python3
"""ozel_kapi.py testi (24 Ara 2026): gercek uretim + bilinen hatali dosyalar. GitHub'da KOSMAZ: tasarim paketleri ister (yerel).
Ortam: Kullanim: test_ozel_kapi.py [urun ...]. TASARIM = tasarim + yeni altin + urun paketi acilmis klasor (urun basina ayri) (semboller78 / semboller12 dahil). ONCEKI: uretilmis dosyalarin saklandigi klasor (varsa yeniden uretmez). Cikis 0 = PASS."""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

S = Path(__file__).resolve().parent
sys.path.insert(0, str(S))
import girdi as G  # noqa: E402
import ozel as O  # noqa: E402

T = Path(os.environ["TASARIM"]).resolve()
D = Path(os.environ.get("ONCEKI") or tempfile.mkdtemp(prefix="ozel_kapi_"))
hata = []


def uret(ad, u, c):
    d = D / ad
    if not (d / "o").is_dir() or json.loads((d / "k.json").read_text()) != {"receipt_id": 1, "kaynak": "sahte", "kalemler": [O.kalem(u, c)]}:
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        k = {"receipt_id": 1, "kaynak": "sahte", "kalemler": [O.kalem(u, c)]}
        (d / "k.json").write_text(json.dumps(k))
        (d / "i.json").write_text(json.dumps(G.oku(k)))
        subprocess.run([sys.executable, str(S / "ozel_uret.py"), str(d / "i.json"), str(T), str(d / "o")], check=True)
    return d


def kapi(d, o=None, k=None, i=None):
    r = subprocess.run([sys.executable, str(S / "ozel_kapi.py"), str(i or d / "i.json"), str(T), str(o or d / "o"), str(D / "r.json"), str(k or d / "k.json")], capture_output=True, text=True)
    try:
        h = json.loads((D / "r.json").read_text())["hata"]
    except FileNotFoundError:
        h = [r.stderr[-300:]]
    (D / "r.json").unlink(missing_ok=True)
    return r.returncode, h


def t(ad, kosul, ek=""):
    print("ok  " if kosul else "HATA", ad, "" if kosul else ek, flush=True)
    if not kosul:
        hata.append(ad)


def kotu(ad, d, beklenen, boz):
    """d'nin kopyasini boz(klasor) ile bozar; kapi beklenen kontrolde KALMALI"""
    k = Path(tempfile.mkdtemp(prefix="ozel_kotu_"))
    for p in (d / "o").iterdir():
        shutil.copy(p, k / p.name)
    boz(k)
    rc, h = kapi(d, k)
    t(f"HATALI {ad} -> kalir ({beklenen})", rc == 1 and any(beklenen in x for x in h), (rc, h))
    shutil.rmtree(k)


def ciz(p, f):
    """goruntuyu acar, f(dizi) uygular, ayni ayarla kaydeder"""
    im = Image.open(p)
    a = f(np.asarray(im.convert("RGB")).copy())
    b = io.BytesIO()
    Image.fromarray(a).save(b, "JPEG", quality=95, subsampling=0, icc_profile=im.info.get("icc_profile"), dpi=(300, 300))
    p.write_bytes(b.getvalue())


def ikitelefon():
    A = uret("a", "ikitelefon", ["Virgo", "Liam", "Taurus", "Olivia", "Midnight Blue"])
    B = uret("b", "ikitelefon", ["Leo", "Zoé Ann", "Leo", "Christopher", "Pure White"])
    C = uret("c", "ikitelefon", ["Scorpio", "Al", "Pisces", "Maximiliana", "Emerald Night"])
    E = uret("e", "ikitelefon", ["Virgo", "Lian", "Taurus", "Olivia", "Midnight Blue"])           # bir harf farkli
    F = uret("f", "ikitelefon", ["Aries", "Liam", "Virgo", "Olivia", "Midnight Blue"])           # birlesme cizgisini yatik kesen sembol
    H1 = uret("g", "ikitelefon", ["Gemini", "Al", "Virgo", "Mo", "Midnight Blue"])                # ince cizgili sembol + kisa isim: altinin yalniz parlak sirti olculur
    H2 = uret("h", "ikitelefon", ["Leo", "Al", "Libra", "Bo", "Deep Black"])                      # birlesme cizgisi elle secildi (30 Ara)
    H3 = uret("i", "ikitelefon", ["Cancer", "José", "Libra", "Max", "Emerald Night"])             # sag isim koyu altin (28 Ara'da yanlis alarm)
    for n, d in zip("abcefghi", (A, B, C, E, F, H1, H2, H3)):
        t(f"iki telefon {n}: dogru dosyalar gecer", kapi(d)[0] == 0, kapi(d))
    f = lambda k, x: next(k.glob(f"*{x}*"))
    L, R, H = "Screen_Left", "Screen_Right", "Home"
    gecir = lambda x, d, y=None: lambda k: shutil.copy(next((d / "o").glob(f"*{y or x}*")), f(k, x))
    t("bir harf farkli isim -> kalir", "sag: isim" in kapi(E, A / "o", E / "k.json")[1], kapi(E, A / "o"))
    t("istek siparisle ayni degil -> kalir", "istek siparisle ayni" in kapi(A, k=E / "k.json")[1])

    def yer(k):
        a, b = f(k, L).read_bytes(), f(k, R).read_bytes()
        f(k, L).write_bytes(b), f(k, R).write_bytes(a)
    kotu("sol ve sag yer degismis", A, "sol: isim", yer)
    kotu("ayni burcta sol ve sag yer degismis", B, "sag: isim", yer)
    kotu("baska ciftin sol ekrani", A, "buyuk sembol", gecir(L, C))
    kotu("baska ciftin ana ekrani", A, "ana: sembol", gecir(H, C))
    kotu("baska renk", A, "zemin secilen renk", gecir(H, B))
    kotu("dosya eksik", A, "dosya sayisi", lambda k: f(k, H).unlink())
    kotu("fazla dosya", A, "dosya sayisi", lambda k: (k / "AstroLoveArt_x.jpg").write_bytes(b"x"))
    kotu("kilavuz degismis", A, "kilavuz", lambda k: f(k, "Read_Me").write_bytes(b"%PDF-1.4"))
    kotu("birlesme 8 px kaymis", A, "dikis", lambda k: ciz(f(k, R), lambda a: np.roll(a, 8, 0)))
    kotu("kucuk sembol silinmis", C, "sol: kucuk sembol", lambda k: ciz(f(k, L), lambda a: (a.__setitem__((slice(2200, 2480), slice(560, 880)), a[600:880, 560:880]), a)[1]))
    kotu("birlesme 4 px kaymis", F, "dikis", lambda k: ciz(f(k, R), lambda a: np.roll(a, 4, 0)))

    def boya(y0, y1, fn):
        def g(a):
            p = a[y0:y1].astype(np.float32)
            m = (p.max(2) > 90)[..., None]
            a[y0:y1] = np.where(m, fn(p), p).clip(0, 255).astype(np.uint8)
            return a
        return g
    gri, koyu = (lambda p: np.repeat(p.mean(2, keepdims=True), 3, 2)), (lambda p: p * .8)
    for n, d in (("ikizler + basak", H1), ("aslan + terazi", H2), ("yengec + terazi", H3)):
        kotu(f"{n}: isim altini gri", d, "sol: isim rengi", lambda k: ciz(f(k, L), boya(2560, 2700, gri)))
        kotu(f"{n}: isim altini beste bir koyu", d, "sag: isim rengi", lambda k: ciz(f(k, R), boya(2560, 2700, koyu)))
        kotu(f"{n}: kucuk sembol gri", d, "sol: kucuk sembol rengi", lambda k: ciz(f(k, L), boya(2180, 2500, gri)))
        kotu(f"{n}: kucuk sembol beste bir koyu", d, "sag: kucuk sembol rengi", lambda k: ciz(f(k, R), boya(2180, 2500, koyu)))
    SOL = np.asarray(Image.open(f(B / "o", L)).convert("RGB"))
    kotu("fazladan ikinci isim", B, "baska iz yok", lambda k: ciz(f(k, L), lambda a: (a.__setitem__((slice(2980, 3180), slice(100, 1340)), SOL[2510:2710, 100:1340]), a)[1]))

    def yaysiz(a):
        y, x = np.mgrid[:3700, :1440]
        a[(abs(np.hypot(x - 1440, y - 2697) - 1470) < 45) & (x < 1400)] = 255
        return a
    kotu("buyuk yay birlesme disinda silinmis", B, "buyuk yay", lambda k: ciz(f(k, L), yaysiz))

    def yarim(a):
        s = np.asarray(Image.fromarray(SOL[2510:2710, 100:1340]).resize((620, 100)))
        a[2510:2710, 100:1340] = 255
        a[2560:2660, 110:730] = s
        return a
    kotu("isim yari boy, sola yapisik", B, "sol: isim yeri", lambda k: ciz(f(k, L), yarim))
    kotu("isim 20 px asagida", B, "sol: isim yeri", lambda k: ciz(f(k, L), lambda a: (a.__setitem__((slice(2510, 2710), slice(100, 1340)), SOL[2490:2690, 100:1340]), a)[1]))
    kotu("isim kirmizi", B, "sol: isim rengi", lambda k: ciz(f(k, L), lambda a: (a[2510:2710, 100:1340].__setitem__(SOL[2510:2710, 100:1340].min(2) < 200, (230, 40, 40)), a)[1]))
    kotu("isimsiz", C, "sol: isim", lambda k: ciz(f(k, L), lambda a: (a.__setitem__((slice(2520, 2700), slice(200, 1240)), a[600:780, 200:1240]), a)[1]))
    kotu("ana ekranda isim", A, "ana: isim yok, baska iz yok", lambda k: ciz(f(k, H), lambda a: (a.__setitem__((slice(2650, 2830), slice(200, 1240)), np.asarray(Image.open(f(k, L)))[2510:2690, 200:1240]), a)[1]))
    kotu("eni boyu degismis", A, "1440 x 3700", lambda k: ciz(f(k, H), lambda a: a[:-1]))
    kotu("ic not kalmis", A, "ic not yok", lambda k: Image.open(f(k, H)).save(f(k, H), "JPEG", quality=95, subsampling=0, icc_profile=Image.open(f(k, H)).info["icc_profile"], comment=b"x"))


def pdfler(u, siparisler, kotuler):
    """PDF urunleri: ilk siparis dogru gecer; ayni dosyalar bir alani farkli siparisle kalir (yanlis musteriye yanlis dosya); bozuk dosyalar kalir"""
    c, farkli = siparisler
    d = uret(f"{u}_a", u, c)
    r = kapi(d)
    t(f"{u}: dogru dosyalar gecer", r[0] == 0, r)
    for n, (ad, beklenen, *y) in enumerate(farkli):
        s = {"receipt_id": 1, "kaynak": "sahte", "kalemler": [O.kalem(u, y[0])]}
        (D / "k2.json").write_text(json.dumps(s))
        (D / "i2.json").write_text(json.dumps(G.oku(s)))
        rc, h = kapi(d, k=D / "k2.json", i=D / "i2.json")
        t(f"{u}: {ad} -> kalir ({beklenen})", rc == 1 and any(beklenen in x for x in h), (rc, h))
    for ad, beklenen, boz in kotuler:
        kotu(f"{u}: {ad}", d, beklenen, boz)


def pdf(son, f):
    """klasordeki (ya da "zip adi/icindeki ad") PDF'i f(pdf) ile degistirir"""
    import zipfile

    import pikepdf

    def cevir(b):
        with pikepdf.open(io.BytesIO(b)) as q:
            f(q)
            o = io.BytesIO()
            q.save(o)
        return o.getvalue()

    def boz(k):
        z, _, ic = son.partition("/")
        p = next(k.glob(f"*{z}"))
        if not ic:
            return p.write_bytes(cevir(p.read_bytes()))
        with zipfile.ZipFile(p) as q:
            L = {n: q.read(n) for n in q.namelist()}
        with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as q:
            for n, b in L.items():
                q.writestr(n, cevir(b) if n.endswith(ic) else b)
    return boz


def sayfa_sil(q):
    del q.pages[-1]


def baslik(q):
    q.docinfo["/Title"] = "Liam and Olivia"


def script(q):
    import pikepdf
    q.Root.OpenAction = pikepdf.Dictionary(S=pikepdf.Name.JavaScript, JS="1")


def bos_sayfa(n):
    def f(q):
        q.pages[n].Contents = q.make_stream(b"")
    return f


def resim_boya(n, kutu, renk):
    """n. sayfanin en buyuk resminde bir kutuyu boyar (kutu: sol, ust, sag, alt orani)"""
    def f(q):
        import pikepdf
        r = max((v for v in q.pages[n].Resources.XObject.values() if v.get("/Subtype") == "/Image"), key=lambda v: int(v.Width) * int(v.Height))
        im = pikepdf.PdfImage(r).as_pil_image().convert("RGB")
        a = np.asarray(im).copy()
        H, W = a.shape[:2]
        a[round(kutu[1] * H):round(kutu[3] * H), round(kutu[0] * W):round(kutu[2] * W)] = renk
        b = io.BytesIO()                                   # JPEG: dosya boyu siniri asilmasin, kapida denenen ariza bu degil
        Image.fromarray(a).save(b, "JPEG", quality=92)
        r.write(b.getvalue(), filter=pikepdf.Name.DCTDecode)
        r.ColorSpace, r.BitsPerComponent = pikepdf.Name.DeviceRGB, 8
        if "/DecodeParms" in r:
            del r.DecodeParms
    return f


def ust_ciz(n, kutu):
    """n. sayfada bir kutuyu beyazla ortur (kutu: sol, alt, sag, ust orani)"""
    def f(q):
        g = q.pages[n]
        x0, y0, x1, y1 = (float(v) for v in g.MediaBox)
        g.contents_add(b"q", prepend=True)
        g.contents_add(f"Q q 1 1 1 rg {x0 + kutu[0] * (x1 - x0)} {y0 + kutu[1] * (y1 - y0)} {(kutu[2] - kutu[0]) * (x1 - x0)} {(kutu[3] - kutu[1]) * (y1 - y0)} re f Q".encode())
    return f


def bulusma():
    c = ["Midnight Blue", "Liam, March 8", "Olivia, October 28", "Liam Pisces, Olivia Scorpio", "June 14 / the café on Main Street / Perfect"]
    y = lambda n, d: [*c[:n], d, *c[n + 1:]]
    pdfler("bulusma", (c, [("bir harf farkli isim", "dosyalar", ["Midnight Blue", "Lian, March 8", c[2], "Pisces, Scorpio", c[4]]), ("isimler yer degismis", "dosyalar", ["Midnight Blue", "Olivia, March 8", "Liam, October 28", "Pisces, Scorpio", c[4]]), ("baska renk", "zemin", y(0, "Emerald Night")), ("baska burc", "sembol", ["Midnight Blue", "Liam, August 8", c[2], "Leo, Scorpio", c[4]]),
                           ("baska dogum gunu", "iki dogum gunu", y(1, "Liam, March 12")), ("baska ozel gun", "ozel gun", y(4, "June 15 / the café on Main Street / Perfect")), ("baska yer", "yer", y(4, "June 14 / Rome / Perfect")), ("sarki yok", "sarki", y(4, "June 14 / the café on Main Street / none"))]),
           [("sayfa eksik", "sayfa sayisi", pdf("Deck_Letter.pdf", sayfa_sil)), ("baslik", "baslik dogru", pdf("Phone.pdf", baslik)), ("calisan kod", "calisan kod yok", pdf("Phone.pdf", script)), ("bos sayfa", "bos sayfa yok", pdf("Extras.zip/Extras_A4.pdf", bos_sayfa(1))),
            ("sirttaki isim silinmis", "isim1", pdf("Deck_A4.pdf", resim_boya(1, (.1, .69, .9, .78), (1, 12, 40)))), ("telefon kapaginda sembol yarim", "sembol", pdf("Phone.pdf", resim_boya(0, (.5, .2, .85, .5), (1, 20, 60)))), ("dosya eksik", "dosya", lambda k: next(k.glob("*Phone.pdf")).unlink())])


def onikiev():
    c = ["Scorpio", "Olivia", "Pisces", "Liam", "Midnight Blue"]
    y = lambda n, d: [*c[:n], d, *c[n + 1:]]

    def baska_kapak(q):
        import pikepdf
        with pikepdf.open(next((uret("onikiev_b", "onikiev", ["Cancer", "Christopher", "Libra", "Al", "Midnight Blue"]) / "o").glob("*Letter_print.pdf"))) as b:
            q.pages[0] = b.pages[0]
    pdfler("onikiev", (c, [("bir harf farkli isim", "isim", y(3, "Lian")), ("isimler yer degismis", "kendi burcu", ["Scorpio", "Liam", "Pisces", "Olivia", "Midnight Blue"]), ("baska renk", "zemin", y(4, "Deep Black")), ("ayni dosya adi, baska renk", "isim1", y(4, "Pure White")), ("baska burc", "dosyalar", y(0, "Leo"))]),
           [("sayfa eksik", "sayfa sayisi", pdf("Scorpio_Letter.pdf", sayfa_sil)), ("baslik", "baslik dogru", pdf("By_Moonlight.pdf", baslik)), ("bos sayfa", "bos sayfa yok", pdf("A4_print.pdf", bos_sayfa(7))), ("By Moonlight sayfasi eksik", "By_Moonlight", pdf("By_Moonlight.pdf", sayfa_sil)),
            ("kapakta isim silinmis", "isim2", pdf("Scorpio_A4.pdf", resim_boya(0, (.55, .65, .9, .7), (0, 8, 30)))), ("kapakta burc isareti silinmis", "burc isareti1", pdf("Scorpio_Letter.pdf", resim_boya(0, (.1, .56, .45, .63), (0, 12, 40)))),
            ("kapakta sembol yarim", "sembol", pdf("Scorpio_Letter.pdf", resim_boya(0, (.5, .2, .75, .46), (1, 20, 60)))), ("beyaz kopyada baska yazi", "yazilari ayni", pdf("Letter_print.pdf", lambda q: q.pages.insert(8, q.pages[9]))),
            ("beyaz kopyada baska siparisin kapagi", "kapaktaki isimler", pdf("Letter_print.pdf", baska_kapak)), ("beyaz kopyanin kapaginda sembol yarim", "kapaktaki sembol", pdf("A4_print.pdf", ust_ciz(0, (.5, .55, .75, .9))))])


def gelinoyun():
    c = ["Olivia, October 28", "Liam, March 8", "Bridal Shower", "Scorpio and Pisces", "1. At a friend's rooftop party 2. He said \"hi\" first 3. A taco truck \u2014 by the lake 4. 3 - 4 years Tie-breaker: On June 14, 2022."]
    y = lambda n, d: [*c[:n], d, *c[n + 1:]]

    def foto(k):
        import zipfile
        p = next(k.glob("*Emerald_Night.zip"))
        with zipfile.ZipFile(p) as q:
            L = {n: q.read(n) for n in q.namelist()}
        a, b = (next(n for n in L if s in n) for s in ("Card_04", "Card_05"))
        L[a] = L[b]
        with zipfile.ZipFile(p, "w") as q:
            [q.writestr(*x) for x in L.items()]

    def foto_renk(k):                                      # yesil paketin fotograflari bordo: yazilar ve cizimler ayni, yalniz renk baska
        import zipfile
        with zipfile.ZipFile(next(k.glob("*Burgundy_Night.zip"))) as q:
            B = {Path(n).name: q.read(n) for n in q.namelist() if n.endswith(".jpg")}
        p = next(k.glob("*Emerald_Night.zip"))
        with zipfile.ZipFile(p) as q:
            L = {n: B.get(Path(n).name) or q.read(n) for n in q.namelist()}
        with zipfile.ZipFile(p, "w") as q:
            [q.writestr(*x) for x in L.items()]
    pdfler("gelinoyun", (c, [("bir harf farkli isim", "iki isim", y(1, "Lian, March 8")), ("isimler yer degismis", "iki isim", [c[1], c[0], *c[2:]]), ("baska etkinlik", "dosyalar", y(2, "Wedding Shower")), ("burclar yer degismis", "isim-burc", ["Olivia, March 8", "Liam, October 28", "Bridal Shower", "Pisces and Scorpio", c[4]]),
                             ("baska cevap", "cevap", y(4, c[4].replace("taco", "food"))), ("bos birakilan cevabin yeri dolu", "yedinci oyunun cevaplari", y(4, c[4].replace(" 4. 3 - 4 years", ""))), ("bos birakilan tarihin yeri dolu", "tanisma tarihi", y(4, c[4].split(" Tie")[0])), ("baska dogum ayi", "yedinci oyun", y(0, "Olivia, November 5"))]),
           [("sayfa eksik", "sayfa sayisi", pdf("Midnight_Blue.zip/Blue_Letter.pdf", sayfa_sil)), ("soru sayfasinda baska cevap", "cevap kutulari", pdf("Couple.pdf", lambda q: q.Root.AcroForm.Fields[13].__setitem__("/V", "x"))), ("fotograf baska kart", "fotograflar", foto), ("fotograflar baska renk", "fotograflar", foto_renk),
            ("kapak kartinda zemin baska renk", "kart zemini", pdf("Emerald_Night.zip/with_Bleed.pdf", resim_boya(12, (0, 0, 1, 1), (60, 5, 12)))), ("ZIP eksik", "dosya", lambda k: next(k.glob("*Emerald_Night.zip")).unlink())])


def dogumraporu():
    c = ["Olivia", "October 28, 1996, 7:42 PM", "Chicago, Illinois, USA", "Midnight Blue", "For Olivia,\nso you can see what I have always seen in you.\nWith love, Mom"]
    y = lambda n, d: [*c[:n], d, *c[n + 1:]]
    tablet, tel = "Report_Tablet_or_Print_Olivia.pdf", "Report_for_Phone_Olivia.pdf"
    pdfler("dogumraporu", (c, [("bir harf farkli isim", "dosyalar", y(0, "Olivie")), ("baska gun", "gezegen tablosu", y(1, "October 27, 1996, 7:42 PM")), ("20 dakika farkli saat", "gezegen tablosu", y(1, "October 28, 1996, 8:02 PM")), ("saatsiz", "sayfa sayisi", y(1, "October 28, 1996, unknown")),
                               ("baska sehir", "kapakta yer", y(2, "Evanston, Illinois, USA")), ("baska renk", "kapak zemini", y(3, "Emerald Night")), ("baska ithaf", "ithaf", y(4, c[4].replace("Mom", "Dad"))), ("ithafsiz", "sayfa sayisi", y(4, "none"))]),
           [("sayfa eksik", "sayfa sayisi", pdf(tablet, sayfa_sil)), ("baslik", "baslik dogru", pdf(tel, baslik)), ("bos sayfa", "bos sayfa yok", pdf(tablet, bos_sayfa(9))), ("calisan kod", "calisan kod yok", pdf(tel, script)),
            ("kapakta isim yarim", "kapakta isim", pdf(tablet, resim_boya(0, (.5, .68, .9, .745), (1, 10, 40)))), ("kapakta burc yarim", "kapakta Gunes burcu", pdf(tel, resim_boya(0, (.5, .2, .8, .45), (1, 20, 60))))])


TAKVIM = ["Maximiliana, September 9", "Christopher, March 14", "Virgo, Pisces", "Burgundy Night", "1) June 4, 2012\n2) May 3: First kiss\n3) Fifteen years, three apartments, one very patient cat. Thank you for every ordinary Tuesday.\n4) Our Fifteenth Year"]
TAKVIM_FARKLI = [("bir harf farkli isim", "isim", (0, "Maximilians, September 9")), ("isimler yer degismis", "isim", (0, "Christopher, September 9", 1, "Maximiliana, March 14")), ("baska dogum gunu", "ozel gunler", (0, "Maximiliana, September 10")),
                 ("dogum gunu yok", "ozel gunler", (1, "Christopher")), ("baska tarih", "ozel gunler", (4, TAKVIM[4].replace("June 4", "June 5"))), ("baska yil", "gunun yazisi", (4, TAKVIM[4].replace("2012", "2013"))), ("baska ozel gun adi", "gunun yazisi", (4, TAKVIM[4].replace("First kiss", "Moving day"))),
                 ("baska mesaj", "mesaj", (4, TAKVIM[4].replace("patient", "naughty"))), ("baska kapak satiri", "kapak satiri", (4, TAKVIM[4].replace("Fifteenth", "Sixteenth"))), ("baska renk", "dosyalar", (3, "Emerald Night"))]


def takvim_farkli():
    for ad, bek, d in TAKVIM_FARKLI:
        c = list(TAKVIM)
        for n, v in zip(d[::2], d[1::2]):
            c[n] = v
        yield ad, bek, c


def takvim_d():
    son = "Burgundy_Night_US_Letter.pdf"

    def ay_degis(q):
        a, b = q.pages[5], q.pages[6]
        q.pages[5], q.pages[6] = b, a
    pdfler("takvim", (TAKVIM, list(takvim_farkli())),
           [("sayfa eksik", "20 sayfa", pdf(son, sayfa_sil)), ("iki ay yer degismis", "ayin adi", pdf(son, ay_degis)), ("dosya eksik", "dosya", lambda k: next(k.glob("*Cream_A4.pdf")).unlink()),
            ("kapakta sembol yarim", "cift sembolu", pdf(son, resim_boya(0, (.5, .2, .75, .45), (40, 4, 12))))])


def takvim_b():
    def degis(a, b):
        def f(k):
            x, y = next(k.glob(f"*{a}.png")), next(k.glob(f"*{b}.png"))
            x.rename(k / "ara")
            y.rename(x)
            (k / "ara").rename(y)
        return f

    def boya(son, kutu):
        def f(k):
            p = next(k.glob(f"*{son}.png"))
            im = Image.open(p)
            a = np.asarray(im).copy()
            H, W = a.shape[:2]
            a[int(kutu[1] * H):int(kutu[3] * H), int(kutu[0] * W):int(kutu[2] * W)] = (40, 4, 12)
            Image.fromarray(a).save(p, dpi=(300, 300), compress_level=1)
        return f
    pdfler("takvim_basili", (TAKVIM, list(takvim_farkli())),
           [("iki ay yer degismis", "ayin adi", degis("03_March_Bottom", "04_April_Bottom")), ("ust ve alt yer degismis", "izgara", degis("03_March_Bottom", "03_March_Top")), ("sayfa eksik", "dosya", lambda k: next(k.glob("*Back_Cover.png")).unlink()),
            ("kapakta sembol yarim", "cift sembolu", boya("Front_Cover", (.5, .2, .62, .5))), ("bir ayda sembol silinmis", "cift ayni", boya("07_July_Top", (.05, .05, .36, .4)))])


URUN = {"dogumraporu": dogumraporu, "takvim": takvim_d, "takvim_basili": takvim_b, "ikitelefon": ikitelefon, "bulusma": bulusma, "onikiev": onikiev, "gelinoyun": gelinoyun}
for u in sys.argv[1:] or URUN:
    URUN[u]()
print("test_ozel_kapi", "FAIL" if hata else "PASS")
sys.exit(1 if hata else 0)
