#!/usr/bin/env python3
"""Tek burc DIJITAL siparis paketi (23 Ara 2026): ilanin soz verdigi dosyalar, Etsy'ye konacak 5 dosya halinde (Etsy siniri: 5 dosya, her biri 20 MB).
Girdi istek.json (girdi.py): cift (tek burc, or. SCORPIO), isim1, mesaj, renk (MB BN EN DB LC PW). TASARIM: tasarim paketi + yeni altin paketi acilmis klasor. EK: tek burc dijital paketi (zemin_sabit/ + kilavuz.pdf). Ucu de Drive'da.
Cikti: 1 kilavuz PDF + 4 ZIP (2:3, 3:4, 4:5, 11x14 + A serisi). Her ZIP'te secilen renk JPG + PDF ve beyaz kopya JPG + PDF.
- Cizim: tek_uret (yeni altin), 300 dpi, her oran en buyuk boyunda ayrica cizilir (birbirinden kirpilmaz).
- Koyu zemin: puruzsuz.hazirla; son dosya zemin_kontrol kapisindan gecer, gecmezse DUR.
- PDF: JPG'nin baytlari oldugu gibi gomulur (yeniden sikistirma yok).
Kullanim: tek_dijital_uret.py ISTEK.json TASARIM EK CIKTI_KLASORU   (~5 dk, en cok 2 cizim ayni anda)   |   --onizleme CIKTI_KLASORU: 4:5 dosyalardan kucuk kontrol goruntusu"""
import hashlib, io, json, os, shutil, subprocess, sys, tempfile, time, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

RENK = dict(MB="Midnight_Blue", DB="Deep_Black", PW="Pure_White", BN="Burgundy_Night", EN="Emerald_Night", LC="Light_Cream")
ORAN = {"24x36": "2x3_ratio_up_to_24x36in", "18x24": "3x4_ratio_up_to_18x24in", "16x20": "4x5_ratio_up_to_16x20in", "11x14": "11x14in", "A3": "A-Series_up_to_A3"}
ZIPLER = [("2_Print_Files_2x3_Ratio", ["24x36"]), ("3_Print_Files_3x4_Ratio", ["18x24"]), ("4_Print_Files_4x5_Ratio", ["16x20"]), ("5_Print_Files_11x14_and_A-Series", ["11x14", "A3"])]
SINIR = 19_850_000                                       # Etsy 20 MB; pay 150 KB
BURC = "ARIES TAURUS GEMINI CANCER LEO VIRGO LIBRA SCORPIO SAGITTARIUS CAPRICORN AQUARIUS PISCES".split()
# JPG adimlari (parlaklik, renk): ince ayrinti sirasi; ZIP'e sigan ilki. Renk adimi ince yazinin altin sapmasini belirler (olculdu, Oglak, ince not, 23 Ara; sinir 1.5):
# 24x36'da renk (6,12,20) 1.51, (5,8,12) 1.38, ustelik daha kucuk dosya
KADEME = [((1, 3, 6), (1, 3, 6)), ((2, 4, 8), (2, 4, 8)), ((3, 6, 10), (3, 6, 10)), ((4, 8, 12), (3, 6, 10)), ((4, 8, 12), (4, 7, 12)), ((5, 9, 14), (4, 7, 12)), ((6, 9, 12), (5, 8, 12)), ((8, 12, 18), (5, 8, 12)), ((4, 8, 12), (8, 14, 20))]


ILK = {"24x36": 4, "18x24": 1}                          # koyu isikli zeminde bundan ince kademeler ZIP'e sigmaz (olculdu): bosuna yazilmaz


# zemin araci: ortak puruzsuz.py'nin olculen, dondurulmus surumu (4): ortak dosya degisince uretim kirilmasin / habersiz degismesin
ZEMIN_SHA = {"puruzsuz.py": "d65b314197cba48109e4bbf39eb6897b07d88efd26b5ed2a7552fc1a3177001c", "zemin_kontrol.py": "d25b9b4bd11cd82083ab1ce9c1c919d20e4d005ef8223bba34d6c7c07e2ad3eb"}


def zemin_denetle(ZEMIN):
    for ad, s in ZEMIN_SHA.items():
        if hashlib.sha256((ZEMIN / ad).read_bytes()).hexdigest() != s:
            raise SystemExit("DUR: ZEMIN_ARACI_DEGISMIS")


def hata_kodu(e):
    """yazi hatasinin metni musteri adini tasir: loga yalniz sabit kod yazilir"""
    son = (e.strip().splitlines() or [""])[-1]
    for a, k in (("karakter, sinir", "YAZI_UZUN"), ("yazi tipinde olmayan harf", "HARF_YOK"), ("gorunmez", "GORUNMEZ_KARAKTER"), ("20 MB", "BOYUT")):
        if a in son:
            return k
    return "ZEMIN_KAPISI" if not son else "HATA_" + son.split(":")[0].split()[0][:40]


def tablo(x):
    return [x[0] if i // 8 + i % 8 < 4 else x[1] if i // 8 + i % 8 < 8 else x[2] for i in range(64)]


def isaretsiz(b):
    """JPG aciklama satirini (araclarin ic isareti) siler; goruntu baytlari aynen kalir"""
    o, p = bytearray(b[:2]), 2
    while b[p + 1] != 0xDA:
        n = 2 + int.from_bytes(b[p + 2:p + 4], "big")
        if b[p + 1] != 0xFE:
            o += b[p:p + n]
        p += n
    return bytes(o + b[p:])


def pdf(jpg, baslik):
    import img2pdf
    return img2pdf.convert(jpg, layout_fun=img2pdf.get_fixed_dpi_layout_fun((300, 300)), title=baslik, author="AstroLoveArt", creator="AstroLoveArt", producer="AstroLoveArt")


def tam_poster(P):
    """puruzsuz.py'yi degistirmeden: dosyanin tamami tek poster oldugu icin (a) doku payi her yerde 1, (b) altin cizgiyle kapanan zemin parcasi (Boga halkasinin ici)
    'tek renk obek' sayilip dokusuz birakilmaz. (b) disindaki her kosul gecis_alani'ndakiyle ayni; kapi (zemin_kontrol) aynen kosar."""
    import cv2, numpy as np
    def alan(a):
        def aralik(k):
            c = np.ones((k, k), np.uint8)
            return cv2.subtract(cv2.dilate(a, c), cv2.erode(a, c)).max(2)
        m = ((aralik(7) <= 6) & (cv2.blur(a, (7, 7)).max(2) < P.KOYU)).astype(np.uint8)
        m &= 1 - cv2.dilate((aralik(25) == 0).astype(np.uint8), np.ones((25, 25), np.uint8))
        m &= P.doygun(P.yumusak(a, m, 2.5))
        _, e, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
        return np.where(st[:, cv2.CC_STAT_AREA] >= 600, 1, 0).astype(np.uint8)[e] * m
    P.gecis_alani, P.poster_payi = alan, lambda m: np.ones(m.shape, np.float32)


def ciz(istek, T, ZEMIN, KUR, renk, boy, cikti):
    """ayri islem: bir posteri cizer, koyu zemini hazirlar, kademe kademe JPG yazar"""
    os.environ.update(KUR=f"{KUR}/w", OGE=f"{KUR}/oge", PROJE=f"{T}/")
    sys.path[:0] = [f"{T}/uretici", f"{T}/standart/ALTIN2", str(ZEMIN)]
    import cift_hazirla as C, cift_ciz as CC
    b = istek["cift"]
    if not os.path.exists(f"{KUR}/oge/_{b}.pkl"):                       # ilk cizim tek basina kosar, sonrakiler hazir dosyayi okur
        C.cift(f"{b}_{b}"), C.tek(b)
    CC.sec(f"{b}_{b}")                    # siparis paketinde cift simgeleri yer tutucudur; bos simge altin boyamasini durdurur
    import yeni_altin as YA, tek_uret as U, puruzsuz as P
    tam_poster(P)
    import kova_sembol
    (kova_sembol.uygula if istek.get("kova") else kova_sembol.geri_al)(U)      # ayni surecte onceki siparisten kalmasin
    im = P.hazirla(YA.tek_poster(istek["cift"], renk, *U.BOY[boy], istek["isim1"], istek["mesaj"]))
    for n, (y, c) in enumerate(KADEME):
        if renk in ("MB", "BN", "EN") and n < ILK.get(boy, 0):
            continue
        b = io.BytesIO()
        im.save(b, "JPEG", qtables=[tablo(y), tablo(c)], subsampling=0, optimize=True, dpi=(300, 300), icc_profile=P.ICC, comment=im.info["Zemin"].encode())
        Path(f"{cikti}/{renk}_{boy}_{n}.jpg").write_bytes(b.getvalue())


def kapi(yol, ZEMIN):
    sys.path.insert(0, ZEMIN)
    from PIL import Image
    import zemin_kontrol as Z
    Image.MAX_IMAGE_PIXELS = None
    s = Z.kontrol(Image.open(yol))
    print(json.dumps(s))
    return 0 if s["gecti"] else 1


def onizleme(K):
    """Serdar'in bakacagi kucuk goruntu: 4:5 ZIP'indeki dosyalardan. Musteriye gitmez (ad _Preview.jpg: teslim linkine girmez)."""
    import uret
    z = zipfile.ZipFile(next(K.glob("*_4_Print_Files_4x5_Ratio.zip")))
    for ad in [n for n in z.namelist() if n.endswith(".jpg")]:
        with tempfile.NamedTemporaryFile(suffix=".jpg") as f:
            f.write(z.read(ad)), f.flush()
            uret.onizleme_yap(f.name, K / f"{ad[:-4]}_Preview.jpg")


def main(a):
    t0 = time.time()
    istek, T, EK, K = json.loads(Path(a[0]).read_text(encoding="utf-8")), str(Path(a[1]).resolve()), Path(a[2]).resolve(), Path(a[3])
    kilavuz, ZEMIN = EK / "kilavuz.pdf", EK / "zemin_sabit"
    os.umask(0o077)
    b, renk = istek["cift"], istek["renk"]
    if b not in BURC or renk not in RENK:
        raise SystemExit("DUR: tek burc ve alti renkten biri olmali")
    zemin_denetle(ZEMIN)
    import uret
    uret.sembol_denetle(Path(T), b)
    uret.harf_denetle(dict(istek, isim2=""), Path(T))
    uret.altin_ac(Path(T) / "standart/ALTIN2", f"{b}_{b}")
    if kilavuz.read_bytes()[:5] != b"%PDF-":
        raise SystemExit("DUR: kilavuz")
    K.mkdir(parents=True, exist_ok=True)
    if any(K.iterdir()):
        raise SystemExit("DUR: cikti klasoru bos degil")
    B, renkler = b.capitalize(), list(dict.fromkeys([renk, "PW"]))        # beyaz secildiyse ikinci kopya zaten aynisi: bir kez
    ben, py, oz = str(Path(__file__).resolve()), sys.executable, {}
    with tempfile.TemporaryDirectory(prefix="paket_") as g:
        subprocess.run(["bash", f"{T}/standart/SON/kod/kur.sh", g], check=True, stdout=subprocess.DEVNULL)
        def calis(*x):
            r = subprocess.run([py, ben, *x], capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(f"DUR: {x[0]} {[y for y in x[-3:] if len(y) < 9]} {'ISLEM_OLDURULDU' if r.returncode < 0 else hata_kodu(r.stderr)}")
            return r.stdout
        isler = [(renk, o) for o in ORAN] + [(r, o) for o in reversed(ORAN) for r in renkler[1:]]
        G = Path(g) / "cikti"
        G.mkdir()
        c = lambda i: calis("--ciz", a[0], T, str(ZEMIN), g, *i, g)
        c((renk, "11x14"))                                              # ilki tek basina: ortak onbellek dolar
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(c, [i for i in isler if i != (renk, "11x14")]))
        for zad, boylar in ZIPLER:
            boyut = lambda n: 1e12 if not all(os.path.exists(f"{g}/{r}_{o}_{n}.jpg") for r in renkler for o in boylar) else 2 * sum(os.path.getsize(f"{g}/{r}_{o}_{n}.jpg") + 5000 for r in renkler for o in boylar)
            n = next((n for n in range(len(KADEME)) if boyut(n) < SINIR), None)
            if n is None:
                raise SystemExit(f"DUR: {zad} 20 MB altina sigmiyor")
            yollar = [(r, o, f"{g}/{r}_{o}_{n}.jpg") for o in boylar for r in renkler]
            with ThreadPoolExecutor(4) as ex:
                olcum = list(ex.map(lambda y: json.loads(calis("--kapi", y[2], str(ZEMIN))), yollar))
            y = G / f"AstroLoveArt_{B}_{zad}.zip"
            with zipfile.ZipFile(y, "w", zipfile.ZIP_STORED) as z:
                for (r, o, f), s in zip(yollar, olcum):
                    j = isaretsiz(Path(f).read_bytes())
                    ad = f"AstroLoveArt_{B}_{RENK[r]}_{ORAN[o]}"
                    for uz, v in (("jpg", j), ("pdf", pdf(j, f"AstroLoveArt {B} Zodiac Print"))):
                        i = zipfile.ZipInfo(f"{ad}.{uz}", time.localtime()[:6]); i.external_attr = 0o644 << 16
                        z.writestr(i, v)
                    oz[ad] = dict(kademe=n, MB=round(len(j) / 1e6, 2), zemin={k: s[k] for k in ("gecti", "halka", "leke", "kum")})
            if y.stat().st_size >= SINIR + 50_000:
                raise SystemExit(f"DUR: {y.name} buyuk")
        for p in sorted(G.iterdir()):                                   # hepsi gectikten sonra tasinir: yarim klasor kalmaz
            shutil.copyfile(p, K / p.name)
    (K / "AstroLoveArt_1_START_HERE_Print_and_Framing_Guide.pdf").write_bytes(kilavuz.read_bytes())
    d = {p.name: round(p.stat().st_size / 1e6, 2) for p in sorted(K.iterdir())}
    if len(d) != 5 or max(d.values()) >= 20:
        raise SystemExit("DUR: 5 dosya / 20 MB")
    print("PAKET", json.dumps(d), f"{time.time() - t0:.0f} sn")
    return 0


if __name__ == "__main__":
    if sys.argv[1] == "--ciz":
        ciz(json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")), *sys.argv[3:9])
    elif sys.argv[1] == "--onizleme":
        onizleme(Path(sys.argv[2]))
    elif sys.argv[1] == "--kapi":
        sys.exit(kapi(*sys.argv[2:4]))
    else:
        sys.exit(main(sys.argv[1:]))
