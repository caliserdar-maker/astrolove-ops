#!/usr/bin/env python3
"""GECICI YARDIMCI (main'e alinmaz; 18 Kas: dal claude/upbeat-hopper-fjsaii, gecici/kesit-yardimci 330970c8 tabanli): poster teslim dosyasindan 1:1 kesit. YALNIZ KESER: teslim dosyasi ve uretim kodu degismez
(dosya salt okunur acilir, sha256 once / sonra karsilastirilir). Bant SABIT DEGIL, goruntuden OLCULUR: altin murekkep (R - B > 60)
satir profilinden anlamli bantlar bulunur; beklenen sira ana sembol, kucuk semboller, isim satiri, mesaj. Kesit = kucuk semboller
ustunden mesaj altina, pay ile, tam genislik, olcekleme yok.
Ek kapilar (deger YAZILMAZ, yalniz True / False ve sayi): uretim girdisi (siparis.json) Etsy okumasiyla (KISISEL.json) harf harf ayni;
dosya adi, piksel, dpi, 4:4:4, < 20 MB; uretim kapilari (KAPI.json).
18 Kas (Merkez STEP 2, siparis baski): Format "Print" kabul (Digital File da); kirmizi nokta taramasi: teslim dosyasinin 4 kenarinda 10 px serit,
R - G > 60 ve R - B > 60 olan piksel varsa FAIL (13 Kas Deep Black sag kenar 3x2 px nokta dersi). 21 Kas: tum goruntude ayrica ton < ESIK_TON
olcutu karar verir (MB altini R - G > 60 olabildigi icin eski olcut ic bolgede kordu).
Kullanim: kesit_olcum.py URETIM_DIR KISISEL.json CIKTI_DIR   -> cikis 0 = hepsi PASS, 1 = FAIL (kesit yine yazilir, OZET'te neden)"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, JpegImagePlugin

Image.MAX_IMAGE_PIXELS = None
ESIK_RB = 60            # altin: R - B > 60 (zemin mavi: R < B; beyaz yildiz: R ~ B). Ornek olcum: yazi bandi >= 32e-4 W^2, leke <= 0.7e-4 W^2
ESIK_MUREKKEP = 3e-4    # bant murekkebi / W^2
KENAR_PX = 10           # kirmizi nokta taramasi: kenar seridi genisligi (px)
ESIK_KIRMIZI = 60       # kirmizi: R - G > 60 ve R - B > 60
ESIK_TON_KUME = 3       # 21 Kas: karar = en az 3 px bitisik (8 komsu) ton kumesi. ONAY BEKLER (Serdar): ayni gun konan "tek piksel" kuralina gore
                        # gevsetmedir; 4 sahte dijital uctan uca kosuda A3 yalniz tekil piksel (5), 16x20 / 18x24 / 20x30 ise kroma adimi 3-4
                        # kodlamasinda yildiz kenarinda 3-5 px koyu kirmizi kume verdi (FAIL). 1-2 px ic nokta kor alan (raporda).
ESIK_TON = 8.0          # 21 Kas (GOREV SIPARIS_HATTI_DIJITAL 2): tum goruntu karari icin ek ton siniri (derece, 60*(G-B)/(R-B)). Midnight Blue
                        # altininda R - G > 60 olan piksel cok (olculdu: altinin yaklasik yarisi); olcum (sahte MB 11x14 onizleme): altin
                        # tonu p0.01 13.98, R - G > 60 olan altinda en dusuk 10.5; ton < 8 temiz goruntude 0 piksel, gomulu kirmizi noktalarin hepsi
                        # (1x1 dahil, altina degen dahil) yakalanir. Turuncu-kirmizi (ton >= 8) altindan ayrilamaz: kor alan (raporda).
sys.path.insert(0, str(Path(__file__).resolve().parent))
from siparis_v2_on_denetim import BASKI as BASKI_FORMATLAR, DIJITAL as DIJITAL_FORMATLAR, FORMATLAR  # noqa: E402,F401
# 5 Ara 2026 (KARARLAR_20261205_21): format adlari TEK KAYNAK siparis_v2_on_denetim.py. Gecmis: 4 Ara Personalized Print = baski (Serdar);
#   4 Ara gece canli Etsy Format "Personalized Digital" = dijital teslim; 2 Ara No Names dijital teslim (20 MB, kirmizi nokta dijital kurali).
#   Yeni adlar "Digital, Your Names" (= Personalized Digital) ve "Printed, Your Names" (= Personalized Print) eklendi, eski adlar duruyor.
NONAME_FMT = "Digital, No Names"
NONAME_MESAJ = "Two Signs, One Story"                           # siparis_v2_girdi.NONAME_MESAJ ile ayni (test esitligi denetler)
LR_ALANLAR = ("Left name", "Right name")                        # 4 Ara envanter: ayni burclu 12 ilanin isim alanlari (pod_listing_create.py:232)


_ISIM_ETIKET = re.compile(r"name under ([a-z]+)(?: \((left|right)\))?", re.I)


def isim_etiketi_kanonik(ad, cift):
    """10 Ara 2026 (KARARLAR_20261210 madde 43): Etsy isim kutusu etiketi -> hattin ic adi. Yeni canli etiketler galeri kart 03 ile ayni:
    farkli burclu ciftte "Name Under <Burc>" -> "Name under <Burc>"; ayni burclu ciftte "Name Under <Burc> (Left)" / "(Right)" ->
    "Left name" / "Right name". Eski etiketler ("Name under <Burc>", "Left name", "Right name") ayni ic ada iner. Karsilastirma
    buyuk / kucuk harf ve bosluk duyarsiz. Burc ilanin ciftinde degilse, yan (Left / Right) farkli burclu ciftte verildiyse, ayni burclu
    ciftte yan yoksa ya da cift bilinmiyorsa etiket AYNEN doner (sonraki kapilar FAIL verir: fail-closed)."""
    n = re.sub(r"\s+", " ", str(ad or "")).strip()
    if n.casefold() in ("left name", "right name"):
        return LR_ALANLAR[0] if n.casefold() == "left name" else LR_ALANLAR[1]
    m = _ISIM_ETIKET.fullmatch(n)
    if not m or not cift or cift.count("_") != 1:
        return ad
    burc, yan = m.group(1).upper(), (m.group(2) or "").lower()
    b1, b2 = cift.upper().split("_")
    if yan:
        return (LR_ALANLAR[0] if yan == "left" else LR_ALANLAR[1]) if b1 == b2 == burc else ad
    return f"Name under {burc.capitalize()}" if b1 != b2 and burc in (b1, b2) else ad


def alan_tekrarli(kalem):
    """10 Ara: kalemde ayni (kanonik) alan adi iki kez var mi (or. ayni burclu ilanda iki ozdes "Name Under Leo": sol / sag belirsiz;
    kanonik_varyasyon sozlugu birini sessizce ezerdi) YA DA eski ve yeni isim etiketi karisik mi (or. "Name Under Leo (Left)" +
    "Right name"; #126 inceleme madde 7: karisik bicim her durumda FAIL; bir ilan tek bicim sorar). True = FAIL."""
    cift = ilan_cifti(kalem.get("listing_id"))
    hamlar = [re.sub(r"\s+", " ", str(x.get("ad") or "")).strip() for x in kalem.get("varyasyon") or []]
    adlar = [isim_etiketi_kanonik(x.get("ad"), cift) for x in kalem.get("varyasyon") or []]
    eski = any(h.casefold() in ("left name", "right name") for h in hamlar)
    yeni = any((m := _ISIM_ETIKET.fullmatch(h)) and m.group(2) for h in hamlar)
    return len(adlar) != len(set(adlar)) or (eski and yeni)


def isim_alanlari(b1, b2):
    """Etsy isim alan adlari (sol, sag): ayni burclu cift 'Left name' / 'Right name', degilse 'Name under <Burc>' (alfabetik sira)."""
    return LR_ALANLAR if b1.upper() == b2.upper() else (f"Name under {b1.capitalize()}", f"Name under {b2.capitalize()}")


def isim_alani_mi(ad, b1, b2):
    """Isim alani mi: ayni burclu ciftte yalniz 'Left name' / 'Right name'; farkli burclu ciftte yalniz 'Name under ...' (inceleme D2 DUSUK 2).
    9 Ara A4 bu fonksiyonu DEGISTIRMEDI (No Names dali aynen): farkli burcta Left / Right yalniz kisisel dalda isim_degerleri ile kabul."""
    return ad in LR_ALANLAR if b1.upper() == b2.upper() else ad.startswith("Name under ")


def isim_degerleri(v, b1, b2):
    """Etsy varyasyonlarindan (isim1, isim2, alan_ok, alan_say); isim1 = alfabetik ilk burc (posterde sol).
    Ayni burclu cift: yalniz Left name / Right name. Farkli burclu cift: ya 'Name under <Burc>' ikilisi ya da (9 Ara 2026 A4, Merkez
    onayi; 66 farkli burclu poster + 66 dijital ilanda baslik sirasi ve kapakta soldaki sembol alfabetik ilk burc, salt okuma
    48342087841 / 48343866131) Left name = isim1, Right name = isim2. Iki bicim birlikte (karisik) ya da eksik alan: alan_ok False (fail-closed)."""
    b1, b2 = b1.upper(), b2.upper()
    nu = {ad[len("Name under "):].strip().upper(): d for ad, d in v.items() if ad.startswith("Name under ")}
    lr = {ad: d for ad, d in v.items() if ad in LR_ALANLAR}
    if lr and not nu:
        return lr.get(LR_ALANLAR[0], ""), lr.get(LR_ALANLAR[1], ""), set(lr) == set(LR_ALANLAR), len(lr)
    if nu and not lr and b1 != b2:
        return nu.get(b1, ""), nu.get(b2, ""), set(nu) == {b1, b2}, len(nu)
    return "", "", False, len(nu) + len(lr)
ILANLAR = Path(__file__).resolve().parents[2] / "data" / "pod" / "pod78_ids.csv"   # No Names: cift Etsy ilanindan (listing_id) dogrulanir


DIJITAL_ILANLAR = ILANLAR.parent / "dijital78_ids.csv"         # 9 Ara A1: 78 dijital ilan (Format varyasyonu yok; Color / Size kisisellestirme)
DIJITAL_ILAN_FMT = "Digital, Your Names"                        # 9 Ara A1: dijital ilanda Format yok -> teslim dijital, kisisel (No Names secenegi yok)
FORMAT_KANONIK = {"Printed": "Printed, Your Names",              # 9 Ara A2: poster ilaninda Etsy Format "Printed" = baski (Merkez karari)
                  "Paper Print": "Printed, Your Names"}          # 19 Ara KV (KARARLAR_20261219_2): "Printed" yerine "Paper Print" = kagit poster baski.
#   "Canvas Print" BURADA YOK: kanvas poster yoluna kanonik adla dusmez; yalniz otomatik_girdi.karar kanvas yoluna alir (siparis_v2_on_denetim.KANVAS).


def _tablo_cifti(yol, lid):
    import csv
    for r in csv.DictReader(open(yol, encoding="utf-8")):
        if str(r["listing_id"]).strip() == str(lid or "").strip():
            return r["cift"].strip().upper()
    return ""


def ilan_cifti(lid):
    """listing_id -> cift: once pod78_ids.csv (78 poster ilani), sonra (9 Ara A1) dijital78_ids.csv (78 dijital ilan); yoksa ''
    (siparis_v2_girdi.ilan_cifti ile ayni; test esitligi denetler)."""
    return _tablo_cifti(ILANLAR, lid) or _tablo_cifti(DIJITAL_ILANLAR, lid)


def dijital_ilan_mi(lid):
    return bool(str(lid or "").strip()) and bool(_tablo_cifti(DIJITAL_ILANLAR, lid))


def kanonik_varyasyon(kalem):
    """KISISEL.json kalemi -> {ad: deger}, Format kanonik adla (9 Ara 2026 A1 / A2; tum okuyucular ayni fonksiyonu kullanir).
    Dijital ilanda (dijital78_ids.csv) Format alani YOKSA "Digital, Your Names"; dijital ilanda Format varsa dokunulmaz (beklenmeyen:
    sonraki kapilar karar verir). Poster ilaninda Format "Printed" -> "Printed, Your Names". Baska her deger aynen (fail-closed korunur).
    10 Ara: isim kutusu etiketleri isim_etiketi_kanonik ile ic ada iner (yeni "Name Under <Burc>" ve eski adlar). Sozluk ayni adi ezer:
    tekrar denetimi alan_tekrarli (siparis_v2_girdi alan_tekrar_yok)."""
    cift = ilan_cifti(kalem.get("listing_id"))                   # 10 Ara: isim kutusu etiketi ilanin ciftine gore ic ada (isim_etiketi_kanonik)
    v = {isim_etiketi_kanonik(x.get("ad"), cift): (x.get("deger") or "") for x in kalem.get("varyasyon") or []}
    if dijital_ilan_mi(kalem.get("listing_id")):
        if "Format" not in v:
            v["Format"] = DIJITAL_ILAN_FMT
    elif v.get("Format") in FORMAT_KANONIK:
        v["Format"] = FORMAT_KANONIK[v["Format"]]
    return v
BEKLENEN_FORMAT = os.environ.get("BEKLENEN_FORMAT", "Print")   # siparis turu: Etsy Format bu degere AYNEN esit olmali (inceleme LOW 6; 4 Ara Personalized Print)
URETIM_KOSU = os.environ.get("URETIM_KOSU", "")                # verilirse SURE.json kosu no ayni olmali (eski klasor dosyasi karismasin)


def boyut_siniri(fmt):
    """19 Kas Serdar karar 1: baski (BASKI_FORMATLAR: Print, Personalized Print, Printed, Your Names) dosyasi < 100 MB (Printful JPEG/PNG siniri), dijital teslim < 20 MB (Etsy). Bilinmeyen = 20 MB."""
    return 100_000_000 if fmt in BASKI_FORMATLAR else 20_000_000


def olcu_oku(deger):
    """Etsy Size degeri -> '11x14' (11x14 in, 11″ × 14″, 11 x 14 ... bicimleri); bulunmazsa ''."""
    m = re.match(r"\s*(A\d)\b", deger or "")
    if m:
        return m.group(1)
    m = re.search(r"(?<![\d.])(\d+)\s*[″\"]?\s*[x×X]\s*(\d+)(?![\d.])", deger or "")
    return f"{m.group(1)}x{m.group(2)}" if m else ""
# 21 Kas: BAGIMSIZ piksel hedefi (uretimin tablosundan DEGIL; inceleme ORTA: kapi kendi kaynagini dogrulamasin). Inc x 300 ve ISO A mm / 25.4
# x 300 (yuvarlama). Eski INC sozlugunde A4/A3/A2 YOKTU (KeyError). test_olcu_tablo: bu tablo == halka_yama/olcu.py OLCU.
INC = {"5x7": (5, 7), "8x10": (8, 10), "11x14": (11, 14), "12x16": (12, 16), "12x18": (12, 18), "16x20": (16, 20), "16x24": (16, 24),
       "18x24": (18, 24), "20x30": (20, 30), "24x30": (24, 30), "24x36": (24, 36)}
ISO_MM = {"A4": (210, 297), "A3": (297, 420), "A2": (420, 594)}
PX = {**{o: (w * 300, h * 300) for o, (w, h) in INC.items()}, **{o: (round(w / 25.4 * 300), round(h / 25.4 * 300)) for o, (w, h) in ISO_MM.items()}}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def bantlar(m):
    """Altin maskesinden anlamli yatay bantlar: [(y0, y1, murekkep, x0, x1)] yukaridan asagi."""
    H, W = m.shape
    satir = m.sum(1)
    ham, bas = [], None
    for y in range(H):
        if satir[y] and bas is None:
            bas = y
        if not satir[y] and bas is not None:
            ham.append([bas, y]); bas = None
    if bas is not None:
        ham.append([bas, H])
    bir = []
    for b0, b1 in ham:                                    # bitisik parcalar (bosluk < W/250) tek bant
        if bir and b0 - bir[-1][1] < max(4, W // 250):
            bir[-1][1] = b1
        else:
            bir.append([b0, b1])
    out = []
    for b0, b1 in bir:
        blok = m[b0:b1]
        mu = int(blok.sum())
        if mu >= ESIK_MUREKKEP * W * W and b1 - b0 >= W // 100:
            xs = np.where(blok.any(0))[0]
            out.append((b0, b1, mu, int(xs.min()), int(xs.max()) + 1))
    return out


def kirmizi_maske(a, ton=None):
    """a: HxWx3 int16. Eski kenar olcutu (R - G > 60 ve R - B > 60); ton verilirse ayrica ton < ton derece (altin disi)."""
    m = ((a[..., 0] - a[..., 1]) > ESIK_KIRMIZI) & ((a[..., 0] - a[..., 2]) > ESIK_KIRMIZI)
    if ton is not None:
        r_b = np.maximum(a[..., 0] - a[..., 2], 1).astype(np.float32)
        m &= (60.0 * (a[..., 1] - a[..., 2]) / r_b) < ton
    return m


ESIK_SACAK_PX = 5        # 21 Kas Serdar karari (KARARLAR_20261121_119, secenek a): DIJITAL dosyada yildiz / altin oge kenarina bitisik (<= SACAK_MESAFE
SACAK_MESAFE = 2         # px), <= 5 px KOYU kirmizi kume (kroma adimi 3-4 kodlama sacagi) KUSUR SAYILMAZ (bilgi). Oge kenarina degmeyen, > 5 px ya da
                         # parlak (R > SACAK_MAX_R) kume FAIL kalir. BASKI yolunda tum goruntu sayimi zaten yalniz bilgi (P1, 22 Kas).
SACAK_MAX_R = 130        # koyu: kumenin en parlak R'si; uctan uca sacak ornekleri R 75-108 (3 kosu, KESIT_OZET ton_ornek); parlak kirmizi (220,40,40) FAIL


def oge_maskesi(a):
    """Parlak oge: altin (R > 120, R - B > 40, ton >= 20 derece) ya da beyaz / acik yildiz (uc kanal > 120). Kirmizi nokta (ton < 8) oge sayilmaz.
    22 Kas Serdar karari B' (KARARLAR_20261122_7): ton >= 28 surumu 20x30 sahte dosyada yanlis FAIL verdi (altin kenar pikselleri ton 20-28,
    teshis kosusu 44985451703). BILINEN KOR ALAN: kendi turuncu halkasi (ton >= 20) icindeki KOYU kirmizi ic nokta sacak sayilabilir."""
    R, G, B = (a[..., i].astype(np.float32) for i in range(3))
    ton = 60.0 * (G - B) / np.maximum(R - B, 1)
    altin = (R > 120) & ((R - B) > 40) & (ton >= 20)                    # B' (Serdar 22 Kas): 20; parlak kirmizi SACAK_MAX_R ile FAIL kalir
    beyaz = (R > 120) & (G > 120) & (B > 120)
    return altin | beyaz


def kirmizi_tara(im, dijital=False):
    """Kirmizi nokta: 4 kenar seridinde (KENAR_PX) eski olcut (13 Kas dersi) + 21 Kas: TUM GORUNTUDE ton < ESIK_TON pikselleri, karar >= ESIK_TON_KUME px
    bitisik kume. dijital=True: parlak oge kenarina (SACAK_MESAFE px) bitisik ve <= ESIK_SACAK_PX kume sacak sayilir (bilgi, karar vermez).
    22 Kas Serdar karari (KARARLAR_20261122_36, P1): BASKI (dijital=False) karari main ile ayni: yalniz 4 kenar seridi; tum goruntu ton sayimi
    baskida yalniz BILGI (ton_kume_bilgi; karar vermez). Neden: 24x36 / 20x30 sahte baskida altin kenari koyu sacak kumeleri (6-13 px) kodlama
    ONCESI kaynakta var (kosu 45000199318, rapor 20261122_1058). DIJITAL: kenar 0 ve sayilan buyuk kume 0 (B' + 3 px)."""
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    H, W = a.shape[:2]
    m = kirmizi_maske(a)
    k = KENAR_PX
    seritler = {"sol": (0, 0, k, H), "sag": (W - k, 0, W, H), "ust": (0, 0, W, k), "alt": (0, H - k, W, H)}
    o = {"serit_px": k, "esik": ESIK_KIRMIZI, "ton_esik": ESIK_TON}
    toplam = 0
    for ad, (x0, y0, x1, y1) in seritler.items():
        s = m[y0:y1, x0:x1]
        n = int(s.sum()); toplam += n
        kutu = None
        if n:
            ys, xs = np.nonzero(s)
            kutu = [int(xs.min()) + x0, int(ys.min()) + y0, int(xs.max()) + x0 + 1, int(ys.max()) + y0 + 1]
        o[ad] = dict(piksel=n, kutu=kutu)
    o["tum_goruntu_piksel"] = int(m.sum())          # bilgi: eski olcut tum goruntu (MB altininda yuksek; karar vermez)
    mt = kirmizi_maske(a, ESIK_TON)
    o["tum_goruntu_ton_piksel"] = int(mt.sum())
    o["ton_kume_esik_px"] = ESIK_TON_KUME
    o["ton_kume_buyuk"] = 0
    if mt.any():
        ys, xs = np.nonzero(mt)
        o["tum_goruntu_ton_kutu"] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        o["ton_ornek"] = [[int(x), int(y), *[int(c) for c in a[y, x]]] for y, x in list(zip(ys, xs))[:20]]   # tani: x, y, R, G, B (sahte/gizli klasor)
        import cv2
        n, lab, st, _ = cv2.connectedComponentsWithStats(mt.astype(np.uint8), connectivity=8)
        alan = sorted((int(v) for v in st[1:, 4]), reverse=True)
        o["ton_kume_alanlari"] = alan[:15]
        o["dijital_sacak_istisnasi"] = bool(dijital)
        if dijital:
            yakin = cv2.dilate(oge_maskesi(a).astype(np.uint8), np.ones((2 * SACAK_MESAFE + 1, 2 * SACAK_MESAFE + 1), np.uint8)) > 0
            sacak = buyuk = 0
            for i in range(1, n):
                ar = int(st[i, 4])
                if ar < ESIK_TON_KUME:
                    continue
                x, y, w, h = (int(v) for v in st[i, :4])
                kume = lab[y:y + h, x:x + w] == i
                kenarda = bool((yakin[y:y + h, x:x + w] & kume).any())
                koyu = int(a[y:y + h, x:x + w, 0][kume].max()) <= SACAK_MAX_R
                if kenarda and koyu and ar <= ESIK_SACAK_PX:
                    sacak += 1
                else:
                    buyuk += 1
            o["ton_sacak_bilgi"] = sacak                 # Serdar 21 Kas (a): kusur sayilmaz, sayi raporlanir
            o["ton_kume_buyuk"] = buyuk
        else:
            o["ton_kume_bilgi"] = sum(1 for v in alan if v >= ESIK_TON_KUME)     # BASKI: yalniz bilgi (P1, Serdar 22 Kas); ton_kume_buyuk 0 kalir
    o["tum_goruntu_karar"] = bool(dijital)
    o["PASS"] = toplam == 0 and (o["ton_kume_buyuk"] == 0 if dijital else True)
    return o


def kumeler_(m, bt, W):
    """bandin yatay kumeleri (bosluk >= W/50 ayirir), yildiz lekesi sayilmaz (olc() ile ayni kural)."""
    dolu = m[bt[0]:bt[1]].any(0)
    out, bas, son = [], None, None
    for x in np.where(dolu)[0]:
        if bas is None:
            bas = son = x
        elif x - son >= W // 50:
            out.append((int(bas), int(son) + 1)); bas = son = x
        else:
            son = x
    if bas is not None:
        out.append((int(bas), int(son) + 1))
    return [k for k in out if m[bt[0]:bt[1], k[0]:k[1]].sum() >= ESIK_MUREKKEP * W * W / 10]


def mesaj_sapma(m, mesaj, W, o):
    """Mesaj merkez sapmasi / W (9 Ara 2026, saglik testi). Mesajin x araligi bandin YATAY KUMELERINDEN alinir: yildiz lekesi
    (murekkep < ESIK_MUREKKEP * W^2 / 10) kucuk sembol ve isim satirindaki AYNI kuralla sayilmaz. Eskiden bandin tum altin pikselleri
    (x0, x1) kullaniliyordu: mesaj satirina dusen tek yildiz merkezi kaydiriyordu (8 Ara AQUARIUS_PISCES MB 16x24: gercek sapma 0.000,
    olculen 0.159 > 0.15, 381 px yildiz x 4488-4512). Esik 0.15 AYNEN. Kume yoksa eski olcum (bandin tamami) kullanilir."""
    k = kumeler_(m, mesaj, W)
    x0, x1 = (k[0][0], k[-1][1]) if k else (mesaj[3], mesaj[4])
    o["mesaj_x"] = [int(x0), int(x1)]
    o["mesaj_bant_x"] = [int(mesaj[3]), int(mesaj[4])]
    return round(abs((x0 + x1) / 2 - W / 2) / W, 3)


def olc_b(m, b, o, H, W):
    """ISIM_DUZEN B: 3 bant (ana, satir, mesaj); satirda 3 kume, ortadaki (sonsuz) merkezde (<= 0.02 W), ilk solda, son sagda; mesaj ortali."""
    o["isim_duzen"] = "B"
    if len(b) != 3:
        o["hata"] = "B: beklenen 3 bant (ana, sembol satiri, mesaj) bulunamadi"; o["PASS"] = False
        return None, o
    ana, satir, mesaj = b
    sk = kumeler_(m, satir, W)
    pay = max(20, round(W * 0.03))
    y0 = max(satir[0] - pay, (ana[1] + satir[0]) // 2); y1 = min(H, mesaj[1] + pay)
    o.update(satir_kume=len(sk), sonsuz_ortada=bool(len(sk) == 3 and abs((sk[1][0] + sk[1][1]) / 2 - W / 2) <= 0.02 * W),
             semboller_iki_yanda=bool(len(sk) == 3 and (sk[0][0] + sk[0][1]) / 2 < W / 2 < (sk[2][0] + sk[2][1]) / 2),
             mesaj_merkez_sapma_W=mesaj_sapma(m, mesaj, W, o),
             ana_en_buyuk=bool(ana[1] - ana[0] > 3 * max(satir[1] - satir[0], mesaj[1] - mesaj[0])), kutu=[0, int(y0), W, int(y1)], pay_px=pay)
    o["kesit_isim_ve_mesaji_kapsiyor"] = bool(y0 <= satir[0] and y1 >= mesaj[1] and y0 >= ana[1])
    o["PASS"] = bool(o["sonsuz_ortada"] and o["semboller_iki_yanda"] and o["mesaj_merkez_sapma_W"] <= 0.15 and o["ana_en_buyuk"]
                     and o["kesit_isim_ve_mesaji_kapsiyor"])
    return (0, int(y0), W, int(y1)), o


def olc(im, isim_duzen=""):
    """-> (kesit kutusu ya da None, olcum sozlugu). isim_duzen "A" (2 Ara, isim yazisi yok): isim satirinda TEK kume (sonsuz), ortada."""
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    H, W = a.shape[:2]
    m = (a[..., 0] - a[..., 2]) > ESIK_RB
    b = bantlar(m)
    o = {"bant_sayisi": len(b), "bantlar": [dict(y0=x[0], y1=x[1], yukseklik=x[1] - x[0], murekkep_e4W2=round(x[2] / W / W * 1e4, 2)) for x in b]}
    if isim_duzen == "B":                                 # 2 Ara (Serdar KARARLAR_20261202_137): ana, tek satir (kucuk1 sonsuz kucuk2), mesaj
        return olc_b(m, b, o, H, W)
    if len(b) != 4:
        o["hata"] = "beklenen 4 bant (ana, kucuk semboller, isim satiri, mesaj) bulunamadi"
        return None, o
    ana, kucuk, isim, mesaj = b
    def kumeler(bt):                                      # bandin yatay kumeleri (bosluk >= W/50 ayirir): [(x0, x1)]
        dolu = m[bt[0]:bt[1]].any(0)
        out, bas, son = [], None, None
        for x in np.where(dolu)[0]:
            if bas is None:
                bas = son = x
            elif x - son >= W // 50:
                out.append((int(bas), int(son) + 1)); bas = son = x
            else:
                son = x
        if bas is not None:
            out.append((int(bas), int(son) + 1))
        return [k for k in out if m[bt[0]:bt[1], k[0]:k[1]].sum() >= ESIK_MUREKKEP * W * W / 10]      # yildiz lekesi kume sayilmaz
    kk, ik = kumeler(kucuk), kumeler(isim)
    pay = max(20, round(W * 0.03))
    y0 = max(kucuk[0] - pay, (ana[1] + kucuk[0]) // 2)   # ana sembole tasma
    y1 = min(H, mesaj[1] + pay)
    o.update(kucuk_kume=len(kk), isim_kume=len(ik),
             kucuk_iki_yanda=bool(len(kk) >= 2 and (kk[0][0] + kk[0][1]) / 2 < W / 2 < (kk[-1][0] + kk[-1][1]) / 2),   # sembol parcali olabilir
             isim_iki_yanda=bool(len(ik) >= 3 and (ik[0][0] + ik[0][1]) / 2 < W / 2 < (ik[-1][0] + ik[-1][1]) / 2),   # isim1, sonsuz, isim2
             mesaj_merkez_sapma_W=mesaj_sapma(m, mesaj, W, o),
             ana_en_buyuk=bool(ana[1] - ana[0] > 3 * max(kucuk[1] - kucuk[0], isim[1] - isim[0], mesaj[1] - mesaj[0])),
             kutu=[0, int(y0), W, int(y1)], pay_px=pay)
    o["kesit_isim_ve_mesaji_kapsiyor"] = bool(y0 <= kucuk[0] and y0 <= isim[0] and y1 >= mesaj[1] and y0 >= ana[1])
    if isim_duzen:                                        # 2 Ara: yalniz A; isim satiri = yalniz sonsuz, merkez sapmasi <= 0.02 W
        o.update(isim_duzen=isim_duzen, isim_tek_sonsuz_ortada=bool(isim_duzen == "A" and len(ik) == 1
                                                                     and abs((ik[0][0] + ik[0][1]) / 2 - W / 2) <= 0.02 * W))
        o["isim_iki_yanda"] = o["isim_tek_sonsuz_ortada"]
    o["PASS"] = bool(o["kucuk_iki_yanda"] and o["isim_iki_yanda"] and o["mesaj_merkez_sapma_W"] <= 0.15 and o["ana_en_buyuk"]
                     and o["kesit_isim_ve_mesaji_kapsiyor"])
    return (0, int(y0), W, int(y1)), o


def onizleme_yap(teslim, mo, uzun=2000, seed=7):
    """Musteri onizlemesi (18 Kas V2B): 8 bit LANCZOS + q92 kucultme koyu mavi zeminde es merkezli kuantalama halkasi yapiyordu
    (olculdu: duzeltilmis 11x14'ten bile). Kayan noktada alan ortalamasi (BOX, kanal basina) + TPDF + Gauss sigma 1.0 titresim, sonra
    JPEG luma q95 tablosu, kroma tablosu tum 1 (kroma nicemlemesi mavi halka yapiyordu), 4:4:4, 300 dpi."""
    with Image.open(teslim) as it:
        rgb = it.convert("RGB"); tw, th = rgb.size; k = uzun / max(tw, th); hw = (round(tw * k), round(th * k))
        kan = [np.asarray(c.convert("F").resize(hw, Image.BOX), np.float32) for c in rgb.split()]
    F = np.stack(kan, -1); r = np.random.default_rng(seed)
    n = r.random(F.shape, dtype=np.float32) - r.random(F.shape, dtype=np.float32) + r.standard_normal(F.shape, dtype=np.float32)
    U = Image.fromarray(np.clip(np.round(F + n), 0, 255).astype(np.uint8))
    import io
    b = io.BytesIO(); U.save(b, "JPEG", quality=95, subsampling=0); luma = list(Image.open(b).quantization[0])
    U.save(mo, "JPEG", qtables=[luma, [1] * 64], subsampling=0, dpi=(300, 300), optimize=True)


def onizleme_denetle(teslim, mo, esik=4.0):
    """Musteri onizlemesi denetimi (18 Kas V2B; ORTA bulgu: onceki denetim kendi urettigi dosyayi olcuyordu, dusemezdi). Bagimsiz olcu:
    uzun kenar 2000, en-boy orani teslimle ayni (0.002), ICERIK: teslim dosyasi onizleme boyutuna BOX ile indirilip ortalama mutlak fark
    (0-255) < esik. Yanlis kaynak (2:3 ana kopya, baska poster), yanlis boy ya da bos dosya FAIL verir."""
    with Image.open(teslim) as a, Image.open(mo) as b:
        tw, th = a.size; pb = list(b.size)
        oran = abs(pb[0] / pb[1] - tw / th) < 0.002
        fark = None
        if oran:
            ref = np.asarray(a.convert("RGB").resize(tuple(pb), Image.BOX), np.float32)
            fark = round(float(np.abs(ref - np.asarray(b.convert("RGB"), np.float32)).mean()), 3)
    d = dict(musteri=Path(mo).name, musteri_boyut=pb, musteri_kaynak="teslim", musteri_oran_ayni=oran, musteri_uzun_kenar=max(pb),
             musteri_icerik_fark=fark, musteri_icerik_esik=esik)
    d["musteri_PASS"] = bool(oran and max(pb) == 2000 and fark is not None and fark < esik)
    return d


def main():
    ur, kis, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    s = json.load(open(ur / "siparis.json", encoding="utf-8"))
    b1, b2 = s["cift"].split("_")
    rs_ = str(s.get("renk_secim") or "")                                # 4 Ara (Seçenek A, PW): varsayilan MIDNIGHT_BLUE YOK; renk_secim
    renk = "_".join(x.capitalize() for x in rs_.split("_")) if rs_ else "RENK_YOK"   # yoksa teslim adi bulunmaz -> teslim / girdi FAIL
    kok = f"AstroLoveArt_{b1.capitalize()}_{b2.capitalize()}_{renk}"
    teslim = ur / f"{kok}_{s['olcu']}.jpg"
    oz = {"kok": kok, "olcu": s["olcu"], "dosyalar": sorted(p.name for p in ur.iterdir())}
    # 1) uretim girdisi == Etsy okumasi (harf harf; degerler yazilmaz)
    k = json.load(open(kis, encoding="utf-8"))["kalemler"]
    v = kanonik_varyasyon(k[0])                                         # 9 Ara A1 / A2: Format kanonik ad
    A1, A2 = isim_alanlari(b1, b2)                                      # 4 Ara: ayni burclu cift Left / Right name (No Names dali)
    e1, e2, e_ok, _ = isim_degerleri(v, b1, b2)                         # 9 Ara A4: farkli burcta Name under ya da Left / Right; karisik FAIL
    oz["girdi"] = dict(kalem_sayisi=len(k), cift_alfabetik=[b1, b2] == sorted([b1, b2]),
                       **(dict(isim1_ayni=e_ok and s["isim1"].strip() == e1.strip() != "",
                               isim2_ayni=e_ok and s["isim2"].strip() == e2.strip() != "",
                               mesaj_ayni=s["tagline"].strip() == v.get("Your message", "").strip() != "",
                               ilan_cift=bool(k) and ilan_cifti(k[0].get("listing_id")) == f"{b1}_{b2}")   # 5 Ara R-O4-1: TUM ciftlerde
                          if BEKLENEN_FORMAT != NONAME_FMT else          # 2 Ara No Names: Etsy alanlari bos, uretim = burc adlari + standart mesaj
                          dict(isim1_ayni=s["isim1"] == b1 and not v.get(A1, "").strip(),
                               isim2_ayni=s["isim2"] == b2 and not v.get(A2, "").strip(),
                               mesaj_ayni=s["tagline"] == NONAME_MESAJ and not v.get("Your message", "").strip(),
                               bilinmeyen_alan_yok=all(a in ("Color", "Size", "Format", "Your message") or isim_alani_mi(a, b1, b2) for a in v),
                               dolu_isim_alani_yok=not any(str(d_ or "").strip() for a, d_ in v.items() if isim_alani_mi(a, b1, b2)),
                               ilan_cift=bool(k) and ilan_cifti(k[0].get("listing_id")) == f"{b1}_{b2}")),
                       renk_ayni=v.get("Color", "").strip().upper().replace(" ", "_") == s.get("renk_secim"),
                       olcu_ayni=olcu_oku(v.get("Size", "")) == s["olcu"],
                       format_gecerli=v.get("Format") in FORMATLAR and v.get("Format") == BEKLENEN_FORMAT)
    f_ = v.get("Format"); oz["girdi"]["format"] = "baski" if f_ in BASKI_FORMATLAR else ("dijital" if f_ in DIJITAL_FORMATLAR else "bilinmiyor")
    oz["girdi"]["PASS"] = bool(oz["girdi"]["kalem_sayisi"] == 1 and all(x for q, x in oz["girdi"].items() if q not in ("kalem_sayisi", "format")))
    # 2) teslim dosyasi: ad, piksel, dpi, 4:4:4, bayt
    d = {"var": teslim.exists(), "ad": teslim.name}
    kutu = None
    if teslim.exists():
        h0 = sha(teslim)
        im = Image.open(teslim)
        w, h = PX[s["olcu"]]
        d.update(boyut=list(im.size), hedef=[w, h], dpi=[round(float(x)) for x in im.info.get("dpi", (0, 0))],
                 ornekleme_444=JpegImagePlugin.get_sampling(im) == 0, bayt=teslim.stat().st_size, bicim=im.format)
        d["sinir_bayt"] = boyut_siniri(BEKLENEN_FORMAT)
        d["PASS"] = bool(d["boyut"] == d["hedef"] and d["dpi"] == [300, 300] and d["ornekleme_444"] and d["bayt"] < d["sinir_bayt"] and d["bicim"] == "JPEG")
        oz["kirmizi_nokta"] = kirmizi_tara(im, dijital=BEKLENEN_FORMAT in DIJITAL_FORMATLAR)
        kutu, oz["kesit"] = olc(im, s.get("isim_duzen", ""))
        if kutu:
            kes = im.convert("RGB").crop(kutu)
            kes.save(out / f"KESIT_1x1_{kok}_{s['olcu']}.jpg", quality=95, subsampling=0, dpi=(300, 300))
            oz["kesit"]["dosya"] = f"KESIT_1x1_{kok}_{s['olcu']}.jpg"
            oz["kesit"]["boyut"] = list(kes.size)
            oz["kesit"]["olcek"] = "1:1 (olcekleme yok)"
        im.close()
        d["sha256_degismedi"] = sha(teslim) == h0
        d["PASS"] = bool(d["PASS"] and d["sha256_degismedi"])
    else:
        d["PASS"] = False
        oz["kesit"] = {"PASS": False, "hata": "teslim dosyasi yok"}
        oz["kirmizi_nokta"] = {"PASS": False, "hata": "teslim dosyasi yok"}
    oz["teslim"] = d
    # 3) uretim kapilari (KAPI.json) + onizleme dosyasi
    kp = json.load(open(ur / "KAPI.json", encoding="utf-8")) if (ur / "KAPI.json").exists() else {}
    oz["uretim_kapilari"] = {a: bool(x.get("PASS")) for a, x in kp.items() if isinstance(x, dict)}
    g = kp.get("g") if isinstance(kp.get("g"), dict) else {}
    su = json.load(open(ur / "SURE.json", encoding="utf-8")) if (ur / "SURE.json").exists() else {}
    oz["uretim_kapilari"]["kapi_bu_dosyanin"] = bool(teslim.exists() and g.get("bayt") == teslim.stat().st_size and g.get("olcu") == s["olcu"])
    oz["uretim_kapilari"]["kosu_ayni"] = (str(su.get("kosu")) == URETIM_KOSU) if URETIM_KOSU else None
    oz["uretim_kapilari"]["PASS"] = bool(kp.get("PASS") is True and oz["uretim_kapilari"]["kapi_bu_dosyanin"]
                                         and oz["uretim_kapilari"]["kosu_ayni"] is not False)
    oni = ur / f"{kok}_2000.jpg"
    oz["onizleme"] = {"ad": oni.name, "var": oni.exists(), "boyut": list(Image.open(oni).size) if oni.exists() else None}
    # 18 Kas (Merkez REAL GO): musteri onizlemesi 11x14 TESLIM dosyasindan, uzun kenar 2000 px (2:3 ana kopyadan degil)
    mo = out / f"{kok}_{s['olcu']}_Preview.jpg"
    hazir = ur / mo.name                                                 # 19 Kas: uretim (HALKA_DUZELT) onizlemeyi kendisi yazar; varsa o kullanilir
    if teslim.exists() and hazir.exists():
        import shutil
        shutil.copy2(hazir, mo); oz["onizleme"]["musteri_kaynagi"] = "uretim"
    if teslim.exists():
        if not hazir.exists():
            onizleme_yap(teslim, mo)
        oz["onizleme"].update(onizleme_denetle(teslim, mo))
        oz["onizleme"]["PASS"] = bool(oni.exists() and oz["onizleme"]["musteri_PASS"])
    else:
        oz["onizleme"]["PASS"] = False
    oz["PASS"] = bool(all(oz[a].get("PASS") for a in ("girdi", "teslim", "kesit", "kirmizi_nokta", "uretim_kapilari", "onizleme")))
    json.dump(oz, open(out / "KESIT_OZET.json", "w", encoding="utf-8"), indent=1)
    print("KESIT:", json.dumps(oz))
    return 0 if oz["PASS"] else 1


if __name__ == "__main__":
    sys.exit(main())
