#!/usr/bin/env python3
"""Kanvas baski dosyasi (KV, 19 Ara 2026; KARARLAR_20261219_2 / _5 / _6 / _19). Poster hattinin KAPILARDAN GECMIS teslim JPG'sinden
Printify bp 937 "Matte Canvas, Stretched, 0.75"" dosyasi uretir. Poster motoru ve poster kapilari DEGISMEZ; bu betik yalniz posterin
ciktisini okur. Yalniz numpy + Pillow + scipy (ndimage.label). Deger / isim basmaz (goruntu disinda girdi yok).

Yontem (renkten bagimsiz, 5 renk):
  1. Icerik kutusu: goruntu H_N = 2700 satira BOX ile indirilir (tasarim olcegi her olcude ayni: poster motoru tasarimi H / 10800 ile
     olcekler). Sapma D = max_kanal |goruntu - GaussianBlur(H_N / 67)|; D > ESIK_D baglantili bilesenler (8-komsu); en buyuk kenari
     >= E_ICERIK olanlar icerik (altin sembol, halka, isim, mesaj harfleri: olculen en kucuk ~40), kucukler zemin yildizi (olculen en
     buyuk 27; MB PISCES_SCORPIO 7200x10800, 19 Ara). Kutu her yanda PAY x H genisletilir (nokta, kuyruk harf payi).
  2. Olcek s: poster merkezde kalir; genisletilmis icerik kutusu kanvas kenarindan >= KENAR (1,5 in = 0,75 in sarim + 0,75 in on yuz
     guvenlik payi) iceride olacak en buyuk s (<= 1). s = 1 ise kanvas dosyasi posterin kendisidir (piksel ayni).
  3. s < 1: poster s ile kucultulur (LANCZOS), merkeze konur. Disari kalan alan posterin KENDI zemin bandindan kurulur: dusuk frekans
     (bant hucre ORTANCASI, kenar degeri disari uzatilir) + yuksek frekans doku (bant karolari, rastgele ayna, gren olcusunun 3 kati ile
     kirpilir: yildiz kopyalanmaz; tohum goruntu sha256'si, deterministik). Poster kenarindan iceri YUMUSAK gecis (yalniz zemin bandi icinde; icerige dokunmaz).
Kapilar (KAPI GEVSETME YASAGI; her biri bilinen PASS + bilinen FAIL ile test_otomatik.py K testlerinde):
  K1 boyut: cikti piksel = YER[olcu] (Printify yer tutucu = olcu x 300), 300 dpi, JPEG 4:4:4, dosya < 100 MB.
  K2 poster korunur: poster alani (gecis bandi haric) cozulmus cikti ile kucultulmus poster farki (kanal en buyugu) ortalama <= 1,0,
     p99,9 <= 10, en buyuk <= 12, 32x32 px blok ortalamasinin en buyugu <= 3 (yerel bozulma da yakalanir).
  K3 icerik payi: CIKTIDA ayni dedektorle icerik kutusu her kenardan >= KENAR (kanvas sarimina / on yuz payina icerik tasmaz).
  K4 dikis yok: poster kenari boyunca (her kenar 8 parca) parlaklik profilinin gecis bolgesindeki en buyuk adimi <= komsu x 1,5 + 0,6
     (kapi e formulu, siparis_kapi.py).
  K5 olcek: s >= S_MIN (icerik beklenenden cok kuculmesin; dedektor hatasini yakalar). Dayanak (inceleme B4, 19 Ara olcum, PISCES_SCORPIO
     8x10, 11 harfli isim + 35 karakter mesaj): en kucuk yazi (mesaj satiri x-yuksekligi) H_N'de ~40 px = tam cozunurlukte ~44 px = 3,7 mm;
     s = 0,75'te ~2,8 mm (okunur). Olculen s: MB 0,8964, PW 0,8929, CI 0,7567 ve WP 0,7576 (CI / WP yerlesiminde isim satiri kenara
     0,8 in; gercek geometri, dedektor hatasi degil).
  K6 uzatma temiz: uzatma alaninda D > ESIK_D piksel orani <= 2 x poster zemin bandindaki oran + 0,002 (karo / dolgu artefakti yok).
  K7 zemin rengi: her kenarda 8 parca; poster kenarinin icindeki serit (kucultulmus poster) ile ciktidaki gecis ve dis serit kanal
     ortancalari farki <= K7_ESIK (inceleme B1: yumusak renk kaymasi / cerceve K4 ve K6'dan gecer).
Dedektor ayrintilari: YATAY (inceleme B2) kucuk harf satirini tek bilesen yapar; doku modu (inceleme B3) yalniz dokulu zeminde (WP)
  acilir, bkz. DOKU_* sabitleri. JPEG_Q merdiveni (inceleme B8): dosya 100 MB'i asarsa bir alt kalite, K1 secilen kaliteyi yazar.
Kullanim: kanvas.py POSTER_JPG OLCU CIKTI_JPG KAPI_JSON  -> cikis 0 PASS (CIKTI yazilir), 1 FAIL (CIKTI silinir), 2 kullanim.
"""
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd

Image.MAX_IMAGE_PIXELS = None

# Printify bp 937 dikey yer tutucu (API v1 varyant listesi, 18 Ara; SwiftPOD 39 ve Jondo 105 ayni) = olcu x 300 px. 12x18 KAPALI
# (KARARLAR_20261219_19), 5x7 / A4 / A3 / A2 kanvasta yok (_6). ortak.KANVAS_OLCULER ile ayni anahtarlar (test esitligi denetler).
YER = {"8x10": (2400, 3000), "11x14": (3300, 4200), "12x16": (3600, 4800), "16x20": (4800, 6000), "16x24": (4800, 7200),
       "18x24": (5400, 7200), "20x30": (6000, 9000), "24x30": (7200, 9000), "24x36": (7200, 10800)}
KENAR = 450                 # 1,5 in @ 300 dpi
H_N = 2700                  # dedektor olcegi (satir)
ESIK_D = 30
E_ICERIK = 36               # H_N olceginde bilesen en buyuk kenari (yildiz <= 27, icerik harfi >= ~40)
YATAY = 13                  # satir birlestirme: H_N olceginde yatay bosluk (harf / kelime arasi <= 12 px birlesir)
PAY = 0.01                  # icerik kutusu genisletme (H orani)
S_MIN = 0.75
DOSYA_SINIRI = 100_000_000  # ortak.BOYUT_SINIRI["baski"] ile ayni
K2_ORT, K2_P999, K2_MAKS, K2_BLOK = 1.0, 10.0, 12, 3.0   # olculen (MB, q100): ort 0,24-0,44, p99,9 3, maks 4, 32 px blok 0,98
K4_KAT, K4_EK = 1.5, 0.6
K7_ESIK = 5.0               # olcum 19 Ara (8x10): gercek MB 1,0, PW 0,0; sentetik 5 renk 1-2; bilinen bozuk: K7 mutasyonu (+8) ve CI / WP
                            # kenar kopyalama seritleri (gercek CI 9,0, WP 25,0; gozle gorulen cizgiler) FAIL
# dokulu zemin (WP; inceleme B3, 19 Ara olcum: gercek PISCES_SCORPIO 8x10, 5 renk). Ham D'nin dis %5 cercevedeki p99'u DOKU_P99'u
# asarsa (WP 75; CI 16, MB 8, PW 0) kagit dokusu D > ESIK_D bilesenleri uretir (WP koselerde D p99,9 137 > yazi) ve kutu tum posteri
# kaplar (s 0,61, K5 FAIL). Doku modu: goruntu MedianFilter(DOKU_MED) sonrasi D > DOKU_T VE renk (r, g kromatiklik) murekkep
# rengine DOKU_RENK icinde; murekkep rengi merkezdeki (y %30-60, x %30-70) en guclu piksellerin (D >= merkez D'nin p{DOKU_MUR}'u ve > DOKU_T)
# ortancasi (sembol her posterde merkezde; gercek WP merkezinde doku zayif, vinyet kenarda). Olculen pencere (WP): DOKU_T 40-60 dogru kutu (CI kutusuyla ayni: 216, 323, 1942, 2388 H_N'de), 35'te doku girer, 65'te
# soldaki C harfi kaybolur (C harfi D max 79); 45 secildi (asiri bulma = K5 FAIL, kapali yonde). Mod girdi posterinde secilir, K3
# ciktida AYNI modla olcer.
DOKU_P99, DOKU_MED, DOKU_T, DOKU_MUR, DOKU_RENK = 40.0, 7, 45, 99, 0.05
JPEG_Q = (100, 97, 95)      # kalite merdiveni (inceleme B8): dosya DOSYA_SINIRI'ni asarsa bir alt kalite; K1 / K2 secilen kaliteyle olculur


def _norm(im):
    W, H = im.size
    k = H_N / H
    return im.resize((max(1, round(W * k)), H_N), Image.BOX), k


def sapma(im):
    """-> (D maskesi H_N olceginde, k)."""
    n, k = _norm(im)
    a = np.asarray(n, np.float32)
    b = np.asarray(n.filter(ImageFilter.GaussianBlur(H_N / 67)), np.float32)
    return np.abs(a - b).max(2) > ESIK_D, k


def doku_var(im):
    """Ham D'nin dis %5 cercevedeki p99'u > DOKU_P99 -> (True / False, p99)."""
    n, _ = _norm(im)
    a = np.asarray(n, np.float32)
    D = np.abs(a - np.asarray(n.filter(ImageFilter.GaussianBlur(H_N / 67)), np.float32)).max(2)
    h, w = D.shape
    e = max(1, int(0.05 * h))
    f = np.zeros((h, w), bool)
    f[:e] = f[-e:] = True
    f[:, :e] = f[:, -e:] = True
    p = float(np.percentile(D[f], 99))
    return p > DOKU_P99, p


def doku_maske(im):
    """Doku modu maskesi (H_N olceginde) ve k; murekkep rengi bulunamazsa (None, k)."""
    n, k = _norm(im)
    m = n.filter(ImageFilter.MedianFilter(DOKU_MED))
    a = np.asarray(m, np.float32)
    D = np.abs(a - np.asarray(m.filter(ImageFilter.GaussianBlur(H_N / 67)), np.float32)).max(2)
    t = a.sum(2) + 1
    r, g = a[..., 0] / t, a[..., 1] / t
    h, w = D.shape
    mer = (slice(int(0.3 * h), int(0.6 * h)), slice(int(0.3 * w), int(0.7 * w)))
    sec = np.zeros((h, w), bool)
    sec[mer] = True
    sec &= (D > DOKU_T) & (D >= np.percentile(D[mer], DOKU_MUR))
    if sec.sum() < 500:
        return None, k
    r0, g0 = float(np.median(r[sec])), float(np.median(g[sec]))
    return (D > DOKU_T) & (np.abs(r - r0) < DOKU_RENK) & (np.abs(g - g0) < DOKU_RENK), k


def icerik_kutusu(im, doku=False):
    """PIL RGB -> (x0, y0, x1, y1) tam cozunurlukte (genisletilmemis) ya da None (icerik bulunamadi). doku: doku_var() karari."""
    if doku:
        m, k = doku_maske(im)
        if m is None:
            return None
    else:
        m, k = sapma(im)
    # satir birlestirme (inceleme B2): yatay YATAY px'lik bosluklar kapatilarak etiketlenir, olcu yalniz gercek D piksellerinden alinir;
    # ayri ayri kucuk (x-yuksekligi < E_ICERIK) harfler kelime / satir olarak tek bilesen olur, tek yildiz kucuk kalir.
    lab, _ = nd.label(nd.binary_dilation(m, structure=np.ones((1, YATAY), bool)), structure=np.ones((3, 3), bool))
    lab[~m] = 0
    kut = [s for s in nd.find_objects(lab) if s is not None and max(s[0].stop - s[0].start, s[1].stop - s[1].start) >= E_ICERIK]
    if not kut:
        return None
    return (min(s[1].start for s in kut) / k, min(s[0].start for s in kut) / k, max(s[1].stop for s in kut) / k, max(s[0].stop for s in kut) / k)


def olcek(kutu, W, H):
    """Poster merkezde; genisletilmis kutu kenardan >= KENAR olacak en buyuk s (<= 1). -> (s, genisletilmis kutu)."""
    p = PAY * H
    x0, y0, x1, y1 = kutu[0] - p, kutu[1] - p, kutu[2] + p, kutu[3] + p
    s = 1.0
    for d, yarim in ((W / 2 - x0, W / 2), (x1 - W / 2, W / 2), (H / 2 - y0, H / 2), (y1 - H / 2, H / 2)):
        if d > 0:
            s = min(s, (yarim - KENAR) / d)
    return s, (x0, y0, x1, y1)


def _yumusak(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def uzat(P, s, gk):
    """P uint8 (H, W, 3), s < 1, gk genisletilmis icerik kutusu (poster koordinati). -> (cikti uint8, yerlesim dict)."""
    H, W = P.shape[:2]
    Ws, Hs = round(W * s), round(H * s)
    Ps = np.asarray(Image.fromarray(P).resize((Ws, Hs), Image.LANCZOS))
    ox, oy = (W - Ws) // 2, (H - Hs) // 2
    # zemin bandi: kucultulmus posterde kenar ile icerik kutusu arasi (her yanin en kucugu) x 0,8
    uz = min(gk[0] * s, gk[1] * s, Ws - gk[2] * s, Hs - gk[3] * s)
    b = int(0.8 * uz)
    if b < 8:
        raise ValueError("zemin bandi yok (icerik poster kenarina cok yakin)")
    f = max(4, b // 2)                                       # gecis genisligi (bant icinde)
    c = max(2, b // 4)                                       # dusuk frekans hucresi
    Pf = Ps.astype(np.float32)
    gy, gx = -(-Hs // c), -(-Ws // c)                        # hucre ORTANCASI (yildiz hucre ortalamasini disari tasimasin)
    Q = np.pad(Ps, ((0, gy * c - Hs), (0, gx * c - Ws), (0, 0)), mode="edge").reshape(gy, c, gx, c, 3)
    med = np.median(Q.transpose(0, 2, 4, 1, 3).reshape(gy, gx, 3, c * c), axis=3).astype(np.float32)
    del Q
    LFs = np.stack([np.asarray(Image.fromarray(med[..., i]).resize((Ws, Hs), Image.BILINEAR), np.float32) for i in range(3)], -1)
    LF = np.pad(LFs, ((oy, H - Hs - oy), (ox, W - Ws - ox), (0, 0)), mode="edge")
    R = Pf - LFs                                             # yuksek frekans (gren + yildiz)
    sig = 1.4826 * np.median(np.abs(R[:b]), axis=(0, 1)) + 1e-3   # gren olcusu (ust bant, kanal basina MAD)
    R = np.clip(R, -3 * sig, 3 * sig)                        # dolgu dokusu yalniz gren: yildiz kopyalanmaz (tekrar eden yildiz deseni yok)
    t = b                                                    # karo kenari
    rng = np.random.default_rng(int(hashlib.sha256(Ps.tobytes()).hexdigest()[:16], 16))
    # bant karolari: dort seritten (karo tamamen bant icinde)
    kaynak = []
    for _ in range(64):
        yan = rng.integers(4)
        if yan == 0:
            u, v = 0, int(rng.integers(0, Hs - t + 1))
        elif yan == 1:
            u, v = Ws - t, int(rng.integers(0, Hs - t + 1))
        elif yan == 2:
            u, v = int(rng.integers(0, Ws - t + 1)), 0
        else:
            u, v = int(rng.integers(0, Ws - t + 1)), Hs - t
        kaynak.append((u, v))
    HF = np.zeros((H, W, 3), np.float32)
    for yy in range(0, H, t):
        for xx in range(0, W, t):
            if oy + f <= yy and yy + t <= oy + Hs - f and ox + f <= xx and xx + t <= ox + Ws - f:
                continue                                     # tamamen poster ici: dolguya gerek yok
            u, v = kaynak[int(rng.integers(len(kaynak)))]
            K = R[v:v + t, u:u + t]
            if rng.integers(2):
                K = K[:, ::-1]
            if rng.integers(2):
                K = K[::-1]
            hh, ww = min(t, H - yy), min(t, W - xx)
            HF[yy:yy + hh, xx:xx + ww] = K[:hh, :ww]
    Z = LF + HF
    del LF, HF
    # alfa: poster kenarindan iceri f piksel yumusak gecis
    ax = np.zeros(W, np.float32)
    ay = np.zeros(H, np.float32)
    xs = np.arange(Ws, dtype=np.float32)
    ys = np.arange(Hs, dtype=np.float32)
    ax[ox:ox + Ws] = _yumusak(np.minimum(xs + 0.5, Ws - xs - 0.5) / f)
    ay[oy:oy + Hs] = _yumusak(np.minimum(ys + 0.5, Hs - ys - 0.5) / f)
    A = (ay[:, None] * ax[None, :])[:, :, None]
    Pk = np.zeros((H, W, 3), np.float32)
    Pk[oy:oy + Hs, ox:ox + Ws] = Pf
    out = np.clip(A * Pk + (1 - A) * Z + 0.5, 0, 255).astype(np.uint8)
    return out, dict(ox=ox, oy=oy, Ws=Ws, Hs=Hs, bant=b, gecis=f, Ps=Ps)


def k4_dikis(out, y):
    """Poster kenari boyunca dikis: her kenar 8 parca; profil = parca boyunca ORTANCA parlaklik (sigma 4 bulanik; yildiz profili bozmasin).
    adim = gecis bolgesindeki en buyuk |tureve|, komsu = poster icindeki (gecisten sonra) |tureve| ortancasi. -> (gecti, en kotu)."""
    ox, oy, Ws, Hs, f = y["ox"], y["oy"], y["Ws"], y["Hs"], y["gecis"]
    L = nd.gaussian_filter(out.astype(np.float32).mean(2), 4)     # yuzer (uint8 nicemleme 1,0'lik sahte adim vermesin)
    H, W = L.shape
    w = min(f, 60)
    kotu = []
    for yan in ("sol", "sag", "ust", "alt"):
        for i in range(8):
            if yan in ("sol", "sag"):
                a0, a1 = oy + f + i * (Hs - 2 * f) // 8, oy + f + (i + 1) * (Hs - 2 * f) // 8
                x = ox if yan == "sol" else ox + Ws
                lo, hi = max(0, x - w - f), min(W, x + 2 * f + w)
                p = np.median(L[a0:a1, lo:hi], axis=0)
                if yan == "sag":
                    p = p[::-1]
                    x0 = hi - x
                else:
                    x0 = x - lo
            else:
                a0, a1 = ox + f + i * (Ws - 2 * f) // 8, ox + f + (i + 1) * (Ws - 2 * f) // 8
                x = oy if yan == "ust" else oy + Hs
                lo, hi = max(0, x - w - f), min(H, x + 2 * f + w)
                p = np.median(L[lo:hi, a0:a1], axis=1)
                if yan == "alt":
                    p = p[::-1]
                    x0 = hi - x
                else:
                    x0 = x - lo
            d = np.abs(np.diff(p))
            gec = d[max(0, x0 - w):x0 + f]
            kom = d[x0 + f:]
            if not len(gec) or len(kom) < 8:
                continue
            adim, komsu = float(gec.max()), float(np.median(kom))
            kotu.append((adim - (komsu * K4_KAT + K4_EK), yan, i, round(adim, 3), round(komsu, 3)))
    kotu.sort(reverse=True)
    return (not kotu or kotu[0][0] <= 0), (kotu[0][1:] if kotu else None)


def k7_zemin(out, y):
    """Zemin rengi (inceleme B1): her kenar 8 parca; poster kenarinin ICINDEKI w px serit (kucultulmus poster Ps, karisim oncesi) ile
    ciktida poster kenarinin DISINDAKI w px serit (uzatma) ve kenar ICINDEKI gecis seridinin (karisim sonrasi) kanal basina ORTANCASI
    karsilastirilir (yildiz / gren ortancayi bozmaz). Dusuk frekansli renk kaymasi (cerceve) K4 rampasina takilmaz; bu kapi yakalar.
    -> (en buyuk |fark|, en kotu (yan, parca, tur))."""
    ox, oy, Ws, Hs, f, Ps = y["ox"], y["oy"], y["Ws"], y["Hs"], y["gecis"], y["Ps"]
    H, W = out.shape[:2]
    en, nerede = 0.0, None
    for yan in ("sol", "sag", "ust", "alt"):
        dis_gen = ox if yan in ("sol", "sag") else oy
        w = int(min(60, f, dis_gen))
        if w < 2:
            continue
        for i in range(8):
            if yan in ("sol", "sag"):
                a0, a1 = f + i * (Hs - 2 * f) // 8, f + (i + 1) * (Hs - 2 * f) // 8
                ref = Ps[a0:a1, :w] if yan == "sol" else Ps[a0:a1, Ws - w:]
                gec = out[oy + a0:oy + a1, ox:ox + w] if yan == "sol" else out[oy + a0:oy + a1, ox + Ws - w:ox + Ws]
                dis = out[oy + a0:oy + a1, ox - w:ox] if yan == "sol" else out[oy + a0:oy + a1, ox + Ws:ox + Ws + w]
            else:
                a0, a1 = f + i * (Ws - 2 * f) // 8, f + (i + 1) * (Ws - 2 * f) // 8
                ref = Ps[:w, a0:a1] if yan == "ust" else Ps[Hs - w:, a0:a1]
                gec = out[oy:oy + w, ox + a0:ox + a1] if yan == "ust" else out[oy + Hs - w:oy + Hs, ox + a0:ox + a1]
                dis = out[oy - w:oy, ox + a0:ox + a1] if yan == "ust" else out[oy + Hs:oy + Hs + w, ox + a0:ox + a1]
            r = np.median(ref.reshape(-1, 3).astype(np.float32), axis=0)
            for tur, b in (("dis", dis), ("gecis", gec)):
                d = float(np.abs(np.median(b.reshape(-1, 3).astype(np.float32), axis=0) - r).max())
                if d > en:
                    en, nerede = d, (yan, i, tur)
    return en, nerede


def donustur(poster, olcu, cikti, kapi_json):
    kayit = dict(olcu=olcu, PASS=False, kapi={})
    K = kayit["kapi"]

    def bitir(rc):
        if not kayit["PASS"] and os.path.exists(cikti):
            os.remove(cikti)
        with open(kapi_json, "w", encoding="utf-8") as fh:
            json.dump(kayit, fh, ensure_ascii=False, indent=1)
        print("KANVAS", json.dumps(dict(PASS=kayit["PASS"], **{k: v.get("gecti") for k, v in K.items()}), ensure_ascii=False), flush=True)
        return rc

    if olcu not in YER:
        kayit["sebep"] = "olcu kanvasta yok"
        return bitir(1)
    W, H = YER[olcu]
    im = Image.open(poster).convert("RGB")
    if im.size != (W, H):
        K["K1"] = dict(gecti=False, girdi=list(im.size), beklenen=[W, H])
        kayit["sebep"] = "poster piksel olcusu kanvas yer tutucusu degil"
        return bitir(1)
    doku, p99 = doku_var(im)
    kayit.update(doku=doku, cerceve_d_p99=round(p99, 1))
    kutu = icerik_kutusu(im, doku)
    if kutu is None:
        kayit["sebep"] = "posterde icerik bulunamadi"
        return bitir(1)
    s, gk = olcek(kutu, W, H)
    kayit.update(olcek=round(s, 4), icerik_kutusu=[round(v) for v in kutu], genis_kutu=[round(v) for v in gk])
    K["K5"] = dict(gecti=s >= S_MIN, s=round(s, 4), esik=S_MIN)
    if s < S_MIN:
        kayit["sebep"] = "olcek esigin altinda"
        return bitir(1)
    P = np.asarray(im)
    del im
    if s >= 1.0:
        out, y = P.copy(), None
    else:
        try:
            out, y = uzat(P, s, gk)
        except ValueError as e:
            kayit["sebep"] = str(e)
            return bitir(1)
        kayit["yerlesim"] = {k: v for k, v in y.items() if k != "Ps"}
    O = Image.fromarray(out)
    del out
    for q in JPEG_Q:
        O.save(cikti, "JPEG", quality=q, subsampling=0, dpi=(300, 300), optimize=True)
        if os.path.getsize(cikti) < DOSYA_SINIRI:
            break
    del O
    c = Image.open(cikti)
    dpi = tuple(round(float(v)) for v in (c.info.get("dpi") or (0, 0)))
    from PIL import JpegImagePlugin
    alt = JpegImagePlugin.get_sampling(c)
    boyut = os.path.getsize(cikti)
    K["K1"] = dict(gecti=c.size == (W, H) and dpi == (300, 300) and alt == 0 and boyut < DOSYA_SINIRI, piksel=list(c.size), dpi=list(dpi),
                   ornekleme_444=alt == 0, bayt=boyut, jpeg_kalite=q)
    C = np.asarray(c.convert("RGB"))
    if y is None:
        ref, ic = P, (slice(0, H), slice(0, W))
    else:
        f = y["gecis"]
        ref = y["Ps"][f:y["Hs"] - f, f:y["Ws"] - f]
        ic = (slice(y["oy"] + f, y["oy"] + y["Hs"] - f), slice(y["ox"] + f, y["ox"] + y["Ws"] - f))
    fark = np.abs(C[ic].astype(np.int16) - ref.astype(np.int16)).max(2)
    ort, p999, maks = float(fark.mean()), float(np.percentile(fark, 99.9)), int(fark.max())
    bh, bw = fark.shape[0] // 32, fark.shape[1] // 32
    blok = float(fark[:bh * 32, :bw * 32].reshape(bh, 32, bw, 32).mean((1, 3)).max()) if bh and bw else 0.0
    K["K2"] = dict(gecti=ort <= K2_ORT and p999 <= K2_P999 and maks <= K2_MAKS and blok <= K2_BLOK, ortalama=round(ort, 3), p999=round(p999, 2),
                   en_buyuk=maks, blok32=round(blok, 3), esik=[K2_ORT, K2_P999, K2_MAKS, K2_BLOK])
    del fark
    ck = icerik_kutusu(Image.fromarray(C), doku)
    pay = None if ck is None else min(ck[0], ck[1], W - ck[2], H - ck[3])
    K["K3"] = dict(gecti=pay is not None and pay >= KENAR, en_kucuk_pay_px=None if pay is None else round(pay), esik=KENAR)
    if y is None:
        K["K4"] = dict(gecti=True, not_="s = 1: uzatma yok, poster aynen")
        K["K6"] = dict(gecti=True, not_="s = 1: uzatma yok")
        K["K7"] = dict(gecti=True, not_="s = 1: uzatma yok")
    else:
        g4, en = k4_dikis(C, y)
        K["K4"] = dict(gecti=g4, en_kotu=en, formul=f"adim <= komsu x {K4_KAT} + {K4_EK}")
        m, k = sapma(Image.fromarray(C))
        uz = np.ones(m.shape, bool)
        x0, y0 = int(np.ceil(y["ox"] * k)), int(np.ceil(y["oy"] * k))
        x1, y1 = int((y["ox"] + y["Ws"]) * k), int((y["oy"] + y["Hs"]) * k)
        uz[y0:y1, x0:x1] = False
        bb = max(1, int(y["bant"] * k))
        bant = np.zeros(m.shape, bool)
        bant[y0:y1, x0:x1] = True
        bant[y0 + bb:y1 - bb, x0 + bb:x1 - bb] = False
        o_uz, o_b = float(m[uz].mean()) if uz.any() else 0.0, float(m[bant].mean()) if bant.any() else 0.0
        K["K6"] = dict(gecti=o_uz <= 2 * o_b + 0.002, uzatma_orani=round(o_uz, 5), bant_orani=round(o_b, 5))
        d7, n7 = k7_zemin(C, y)
        K["K7"] = dict(gecti=d7 <= K7_ESIK, en_buyuk_fark=round(d7, 2), en_kotu=n7, esik=K7_ESIK)
    kayit["PASS"] = all(v.get("gecti") for v in K.values())
    return bitir(0 if kayit["PASS"] else 1)


def main(a):
    if len(a) != 4:
        print(__doc__.strip().splitlines()[-1])
        return 2
    return donustur(*a)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
