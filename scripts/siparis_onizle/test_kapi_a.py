#!/usr/bin/env python3
"""Kapi a HALKA_DUZELT=1 yolu testi (4 Ara 2026, Kapi-A-3A; Serdar "Evet", KARARLAR_20261204_186 / _187). Ag kapali, sentetik goruntu (gercek
poster / siparis verisi YOK). Gercek kod kosar:
  1) siparis_kapi.py kapi a blogu KAYNAKTAN ayiklanir (def kutu .. # b), test_halka_yama sk_kos deseni) ve 7200x10800 (siparis_kapi sabit)
     sentetik isle exec edilir: bayrak kapali -> 880bec9a kapi a'si ile AYNI dict; bayrak acik temiz -> PASS, jpeg_a == bayrak kapali sonuc,
     P (b-i'nin okudugu ana kopya JPEG) ayni nesne ve degismemis; PNG yok -> FAIL (sebep); PNG boyutu yanlis -> FAIL; JPEG'e +1 kanal kaymasi ->
     kodlayici FAIL (karo); JPEG'de sifir ortalamali yerel blok (kume_esik'ten buyuk) -> kodlayici FAIL.
     v2 (4 Ara, KARARLAR_20261204_216): kodlayici = karo_max <= 1.0 + ana_p999 <= 10 + p999 <= 10 + kume; tum goruntu kanal ortalamasi bilgi.
     v3 (4 Ara, KARARLAR_20261204_222; kapi tanimi AYNEN): temiz ve kusur sahneleri DOKULU altinla (parlakliga bagli renk + gurultu, gercek
     MB render egrisi; kayan nokta girdi, uretimdeki gibi). Duz altin halka sahnesi (tek renk) tam boyda kalir: beklenen kod_PASS False
     (bilinen yanlis FAIL: duz kromali ogede 8 bit YCbCr yuvarlamasi karo ~1.01; o tasarimda siparis durur).
  2) kapi_a.py kucuk goruntude (H / W yamali): her kodlayici olcutu tek basina FAIL verir; bozuk kodlayici (gercek halka_kodla metni, Cb +0.7
     ya da Cr satiri %3) -> kodlayici FAIL; kapi a PNG'den olcer (JPEG'den degil); yuzdelik ==
     np.percentile. Mutasyon: olcutlerden biri kaldirilinca / PNG yokken JPEG'e donulunce / boyut kontrolu kalkinca / b-i PNG okuyunca test FAIL.
     5 Ara (R-K3A-1/-2, sinir_durumlari): karo 1.0195 ve ana_p999 11 FAIL, karo 0.9805 ve ana_p999 10 PASS; esik 1.0 -> 1.04 ve 10 -> 12 / 11
     gevsetmeleri mutasyonda yakalanir (kapi degerleri DEGISMEDI).
  3) renk_uyum.py HALKA_DUZELT=1: ana kopya JPEG ve onizleme, kaynak_yaz satirlari cikarilmis metinle BAYT AYNI; _REF.png yazilir.
     Mutasyon: kaynak_yaz rng tuketirse bayt ayni testi FAIL.
  4) PNG musteriye / Drive teslim klasorune gitmez: siparis-giris.yml Drive adimi --include desenleri ve siparis-yardimci.yml /tmp/yuk kopyalari
     _REF.png'ye uymaz. Mutasyon: '--include "*.png"' eklenince FAIL.
Kullanim: python3 scripts/siparis_onizle/test_kapi_a.py   (cikis 0 = PASS; bellek ~5 GB, 7200x10800: CI 47362283803 TEPE_RSS 5170 MB; v3 kayan
nokta F kusurlar icin tutulur, blok ad alanlari silinir)"""
import fnmatch, importlib.util, json, os, re, socket, subprocess, sys, tempfile, time
from pathlib import Path

import numpy as np


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok; socket.create_connection = _ag_yok
KOK = Path(__file__).resolve().parents[2]; YAMA = KOK / "scripts/siparis_onizle/halka_yama"; REF_C = "880bec9ae8eed47559df3a2b5d4765fedbb01090"
sys.path.insert(0, str(YAMA))
import cv2  # noqa: E402
from PIL import Image  # noqa: E402
import halka_kodla as KD  # noqa: E402
Image.MAX_IMAGE_PIXELS = None
HATA = []
AGSIZ = ("import socket\ndef _ag(*a, **k):\n    raise AssertionError('gercek ag acilmaya calisildi')\n"
         "socket.socket.connect = _ag; socket.create_connection = _ag\n")
T0 = time.time()


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""), flush=True)
    if not kosul:
        HATA.append(ad)


def modul(kaynak, ad="kapi_a"):
    sp = importlib.util.spec_from_loader(ad, loader=None); m = importlib.util.module_from_spec(sp); m.__file__ = str(YAMA / "kapi_a.py")
    exec(compile(kaynak, str(YAMA / "kapi_a.py"), "exec"), m.__dict__); return m


KA_SRC = (YAMA / "kapi_a.py").read_text(encoding="utf-8")


# dokulu altin (v3): gercek MB render (instagram cl_ornek_20261003 Midnight Blue 4x5, 6000x4800) altin piksellerinde parlaklik Y -> RGB ortalama
# egrisi (Y 130..230; 110 uzatma). Y = 176 + 44 tanh(28 * dusuk frekans / 44) (40 px hucre; render Y p10-p90 132-221) + 4 * ince gurultu (render
# altin ici, maske 2-8 px asindirilmis: yerel std 2.4-6.6; kenar dahil 12.5 kenardan gelir). Sert kirpma YOK (inceleme v3 Y2: np.clip uclarinda tek
# renkli lekeler = duz altin hatasi, tam olcekte karo 0.93); tanh ile 4 Ara yerel tam olcek halka kirpimi, 6 tohum: karo 0.40-0.46 (uc orani ~1e-5).
ALTIN_Y = np.array([110, 130, 150, 170, 190, 210, 230], np.float32)
ALTIN_RGB = np.array([[160, 106, 22], [181.8, 125.2, 29], [205.8, 145.2, 37.5], [228.5, 164.4, 44.6], [247.6, 187.4, 58.5], [250.2, 212, 93],
                      [251.7, 231.2, 141.3]], np.float32)


def altin(h, w, rng, hucre=40):
    lo = rng.standard_normal((max(2, h // hucre), max(2, w // hucre))).astype(np.float32)
    lo = cv2.resize(lo, (w, h), interpolation=cv2.INTER_CUBIC); lo /= lo.std() + 1e-6
    Y = 176 + 44 * np.tanh(28 * lo / 44) + 4 * rng.standard_normal((h, w), dtype=np.float32); del lo
    return np.stack([np.interp(Y, ALTIN_Y, ALTIN_RGB[:, c]).astype(np.float32) for c in range(3)], -1)


# --- sentetik sahne: koyu mavi zemin + gren, ana = altin halka (kalinlik t; doku=True dokulu altin, False duz (205,162,64)), oge kutulari murekkepsiz ---
def sahne(H, W, t, doku=True):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = (yy / H + xx / W) / 2; del yy, xx
    F = np.empty((H, W, 3), np.float32); F[..., 0] = 14 + 8 * g; F[..., 1] = 20 + 8 * g; F[..., 2] = 52 + 22 * g; del g
    F += np.random.default_rng(3).standard_normal((H, W, 1), dtype=np.float32) * 1.2        # ortak gren (motor greni gibi)
    bw = W // 2; ax, ay = W // 4, int(H * 0.3)
    v, u = np.mgrid[0:bw, 0:bw].astype(np.float32); r = np.hypot(u - bw / 2, v - bw / 2); del u, v
    ana = (np.clip(t / 2 + 0.5 - np.abs(r - bw * 0.35), 0, 1) * 255).astype(np.uint8); del r
    a3 = (ana.astype(np.float32) / 255)[..., None]
    renk = altin(bw, bw, np.random.default_rng(21)) if doku else np.array([205, 162, 64], np.float32)
    F[ay:ay + bw, ax:ax + bw] = F[ay:ay + bw, ax:ax + bw] * (1 - a3) + renk * a3; del a3, renk
    ad = ['ana', 'isim1', 'isim2', 'sonsuz', 'kucuk1', 'kucuk2', 'tagline']; s = W / 7200
    kon = [(ax, ay)] + [(int(x * s), int(y * s)) for x, y in ((900, 8800), (4900, 8800), (3400, 8700), (1000, 8300), (5000, 8300), (1500, 9800))]
    z = dict(_konum=np.array(kon), _ad=np.array(ad), ana=ana)
    for n in ad[1:]:
        z[n] = np.zeros((max(4, int(120 * s)), max(4, int(600 * s))), np.uint8)
    return F, z


def kutu_f(z):
    K = {str(a): (int(x), int(y)) for (x, y), a in zip(z['_konum'], z['_ad'])}

    def kutu(ad, pay=0):
        x, y = K[ad]; h, w = z[ad].shape; return max(0, y - pay), min(10800, y + h + pay), max(0, x - pay), min(7200, x + w + pay)
    return K, kutu


def zemin(shape, z):
    bg = np.ones(shape[:2], np.float32)
    for (x, y), a in zip(z['_konum'], z['_ad']):
        m = z[str(a)]; bg[y:y + m.shape[0], x:x + m.shape[1]] *= (m == 0)
    return bg


def jpeg_yaz(F, yol, z, kd=None):
    (kd or KD).ycc_kaydet(F, str(yol), np.random.default_rng(11), agirlik=zemin(F.shape, z))
    return np.asarray(Image.open(yol).convert("RGB")).astype(np.int16)


def bozuk_kodlayici(cb=0.0, cr_k=1.0):
    """GERCEK halka_kodla.py metni, tek hata: Cb'ye sabit +cb (yuvarlamadan once) ya da YCC Cr satiri x cr_k (cozucu standart; kodlayicinin
    kendi kaymasi). Dokulu altinda kodlayici kontrolu FAIL vermeli (duz altinda Cr %3 gorunmez: 4 Ara yerel olcum)."""
    src = (YAMA / "halka_kodla.py").read_text(encoding="utf-8"); a = "s = rgb[y0:y0 + 1200].astype(np.float32) @ YCC.T; s[..., 1:] += 128"
    assert src.count(a) == 1, "halka_kodla YCC satiri degisti"
    sp = importlib.util.spec_from_loader("kd_bozuk", loader=None); m = importlib.util.module_from_spec(sp)
    exec(compile(src.replace(a, a + f"; s[..., 1] += {float(cb)!r}"), "kd_bozuk", "exec"), m.__dict__)
    m.YCC = m.YCC.copy(); m.YCC[2] *= np.float32(cr_k)
    return m


def blok_yeri(z, s):
    """ana kutusu icinde zemin (alfa 0) s x s kare: sol ust (y, x) mutlak."""
    (ax, ay) = z['_konum'][0]; a = z['ana'] > 0; ii = np.pad(a.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    for yy in range(0, a.shape[0] - s, 4):
        for xx in range(0, a.shape[1] - s, 4):
            if ii[yy + s, xx + s] - ii[yy, xx + s] - ii[yy + s, xx] + ii[yy, xx] == 0 and yy > 8 and xx > 8:
                return int(ay + yy), int(ax + xx)
    raise AssertionError("blok yeri yok")


def blok_ekle(F, z, s, gen=20.0):
    """sifir ortalamali yerel blok: ust yari +gen, alt yari -gen (her kanal)."""
    y, x = blok_yeri(z, s); G = F.copy() if F.shape[0] < 2000 else F
    G[y:y + s // 2, x:x + s] += gen; G[y + s // 2:y + 2 * (s // 2), x:x + s] -= gen
    return G


# ======================= 1) siparis_kapi kapi a blogu (kaynaktan), 7200x10800 =======================
SK = (YAMA / "siparis_kapi.py").read_text(encoding="utf-8")


def blok(kaynak):
    sat = kaynak.splitlines(); b = next(i for i, x in enumerate(sat) if x.startswith("def kutu(")); e = sat.index("# b)")
    return "\n".join(sat[b:e])


class _OS:
    path = os.path

    def __init__(self, env):
        self.environ = env


def blok_kos(kod, P, IS, c, REF, z, bayrak, ka=None):
    K = {str(a): (int(x), int(y)) for (x, y), a in zip(z['_konum'], z['_ad'])}
    ns = dict(P=P, IS=str(IS), c=c, REF=str(REF), z=z, K=K, sonuc={}, np=np, cv2=cv2, Image=Image, sys=sys, os=_OS({"HALKA_DUZELT": "1"} if bayrak else {}),
              __file__=str(YAMA / "siparis_kapi.py"))
    eski = sys.modules.get("kapi_a")
    if ka is not None:
        sys.modules["kapi_a"] = ka
    try:
        exec(compile(kod, "siparis_kapi_a_blogu", "exec"), ns)
    finally:
        if ka is not None:
            if eski is None:
                sys.modules.pop("kapi_a", None)
            else:
                sys.modules["kapi_a"] = eski
    return ns


def tam_hazirla(IS, c, doku):
    H, W = 10800, 7200
    F, z = sahne(H, W, 80, doku=doku)
    REF = IS / "ref.png"
    Rr = np.empty(F.shape, np.uint8); rg = np.random.default_rng(5)                     # referans = ayni sahne + kucuk gurultu (seritler: bellek)
    for y0 in range(0, H, 1200):
        Rr[y0:y0 + 1200] = np.clip(np.rint(F[y0:y0 + 1200] + rg.standard_normal(F[y0:y0 + 1200].shape, dtype=np.float32) * 0.6), 0, 255)
    Image.fromarray(Rr).save(REF, compress_level=1); del Rr
    KD.kaynak_yaz(F, str(IS / "son" / c / f"{c}_7200x10800.jpg"))
    P = jpeg_yaz(F, IS / "ana.jpg", z)                                                # JPEG kayan nokta F'den (uretim: renk_uyum P), PNG = rint(F)
    return P, z, REF, F


def tam_boy():
    c = "LEO_LEO"
    with tempfile.TemporaryDirectory() as t:
        IS = Path(t); (IS / "son" / c).mkdir(parents=True)
        png = IS / "son" / c / f"{c}_7200x10800_REF.png"
        kod = blok(SK)
        # v3: duz altin halka (tek renk ogesi) -> bilinen yanlis FAIL (CI 47362283803, Pillow 12.3.0 / numpy 2.5.3: kod_karo_max 1.0146; yerel
        # Pillow 13.0 kirpim 1.0137). Tamamen altin karolarda kayma tam 1 seviye (1.0 = PASS); 1.0'in ustu halka kenari karolarindan: surum degisirse
        # 1.0'a dusebilir (o zaman bu kontrol FAIL verir, beklenti yeniden olculur). Kapi tanimi aynen; bu tasarimda siparis durur.
        P, z, REF, F = tam_hazirla(IS, c, False); del F
        ad_ = blok_kos(kod, P, IS, c, REF, z, True)["sonuc"]["a"]; del P
        print(f"[{time.time() - T0:5.0f}s] duz altin a: {json.dumps({k: v for k, v in ad_.items() if k != 'jpeg_a'})}", flush=True)
        kontrol("DUZ altin halka (bilinen yanlis FAIL): kapi a PNG PASS, kodlayici FAIL yalniz karo (1.0 < kod_karo_max < 1.1), siparis durur",
                ad_.get("a_png_PASS") is True and ad_.get("kod_PASS") is False and ad_.get("PASS") is False and 1.0 < ad_["kod_karo_max"] < 1.1
                and ad_["kod_ana_p999"] <= 10 and ad_["kod_p999"] <= 10 and ad_["kod_kume_px"] <= ad_["kume_esik"],
                str({k: ad_.get(k) for k in ("kod_karo_max", "kod_ana_p999", "kod_p999", "kod_kume_px", "a_png_PASS", "PASS")}))
        P, z, REF, F = tam_hazirla(IS, c, True)
        print(f"[{time.time() - T0:5.0f}s] tam boy dokulu sahne hazir", flush=True)
        # bayrak kapali (bugunku yol) ve 880bec9a kapi a'si
        ns0 = blok_kos(kod, P, IS, c, REF, z, False); a_off = ns0["sonuc"]["a"]
        r = subprocess.run(["git", "-C", str(KOK), "show", f"{REF_C}:motor_gpt/siparis_kapi.py"], capture_output=True)
        if r.returncode == 0:
            a_eski = blok_kos(blok(r.stdout.decode()), P, IS, c, REF, z, False)["sonuc"]["a"]
            kontrol("bayrak KAPALI kapi a = 880bec9a kapi a'si (ayni dict)", a_off == a_eski, f"{a_off} != {a_eski}")
        else:
            kontrol("880bec9a okunamadi (git fetch 880bec9a gerekli)", False, r.stderr.decode()[-200:])
        kontrol("bayrak KAPALI: kapi a alanlari bugunku gibi (kod_ / jpeg_a / kaynak YOK)", not any(k.startswith(("kod_", "jpeg_a", "kaynak")) for k in a_off), str(list(a_off)))
        del ns0                                                           # v3 inceleme 2. tur ORTA 3: blok ad alani (R, fark dizileri) bellekte kalmasin
        # bayrak acik temiz
        P0 = P.copy()
        ns1 = blok_kos(kod, P, IS, c, REF, z, True); a1 = ns1["sonuc"]["a"]
        print(f"[{time.time() - T0:5.0f}s] temiz a: {json.dumps({k: v for k, v in a1.items() if k != 'jpeg_a'})}", flush=True)
        kontrol("HALKA_DUZELT=1 temiz (dokulu altin): kapi a PASS (PNG) ve kodlayici PASS", a1.get("PASS") is True and a1.get("kod_PASS") is True and a1.get("a_png_PASS") is True, str(a1))
        kontrol("HALKA_DUZELT=1 temiz (dokulu altin): kod_karo_max <= 0.8 (gercek 78 poster 0.67-0.76; sahne duze kayarsa FAIL)", a1.get("kod_karo_max", 9) <= 0.8,
                str(a1.get("kod_karo_max")))
        kontrol("HALKA_DUZELT=1: jpeg_a = bayrak kapali kapi a (bugunku kapi a, JPEG)", a1.get("jpeg_a") == a_off, f"{a1.get('jpeg_a')} != {a_off}")
        kontrol("HALKA_DUZELT=1: kapi a PNG'den (ana_ort JPEG'den kucuk, kaynak png)", a1.get("kaynak") == "png" and a1["ana_ort"] < a_off["ana_ort"], f"{a1.get('ana_ort')} {a_off['ana_ort']}")
        kontrol("HALKA_DUZELT=1: b-i'nin okudugu P ayni nesne ve degismedi (ana kopya JPEG)", ns1["P"] is P and np.array_equal(P, P0))
        del ns1
        kontrol("HALKA_DUZELT=1: KAPI.json alanlari kod_karo_max, kod_ana_p999, kod_p999, kod_kume_px, bilgi_kod_ort_R/G/B, jpeg_a",
                all(k in a1 for k in ("kod_karo_max", "kod_ana_p999", "kod_p999", "kod_kume_px", "bilgi_kod_ort_R", "bilgi_kod_ort_G", "bilgi_kod_ort_B", "jpeg_a"))
                and json.dumps(a1) is not None)
        del P0
        # +1 kanal kaymasi (yalniz JPEG)
        F[..., 0] += 1                                                    # v3: kayan nokta F + kusur (bellek: yerinde, sonra geri)
        P1 = jpeg_yaz(F, IS / "ana1.jpg", z); F[..., 0] -= 1
        a2 = blok_kos(kod, P1, IS, c, REF, z, True)["sonuc"]["a"]; del P1
        kontrol("JPEG'e +1 kanal kaymasi: kodlayici FAIL (kod_karo_max > 1.0), kapi a PNG PASS, kapi a FAIL",
                a2["PASS"] is False and a2["kod_PASS"] is False and a2["a_png_PASS"] is True and a2["kod_karo_max"] > 1.0,
                str({k: a2.get(k) for k in ("kod_karo_max", "bilgi_kod_ort_R", "kod_p999", "kod_kume_px", "PASS")}))
        # sifir ortalamali yerel blok (yalniz JPEG), kenar ceil(sqrt(2 * kume_esik))
        s = int(np.ceil(np.sqrt(2 * a1["kume_esik"]))); s += s % 2
        F = blok_ekle(F, z, s)                                            # tam boyda yerinde (blok_ekle: H >= 2000 kopyalamaz)
        P2 = jpeg_yaz(F, IS / "ana2.jpg", z); del F
        a3 = blok_kos(kod, P2, IS, c, REF, z, True)["sonuc"]["a"]; del P2
        kontrol(f"JPEG'de sifir ortalamali {s}x{s} blok: kodlayici FAIL (kume {a3.get('kod_kume_px')} > esik {a3.get('kume_esik')})",
                a3["PASS"] is False and a3["kod_PASS"] is False and a3["kod_kume_px"] > a3["kume_esik"] and max(abs(a3[f"bilgi_kod_ort_{k}"]) for k in "RGB") <= 0.25,
                str({k: a3.get(k) for k in ("bilgi_kod_ort_R", "kod_karo_max", "kod_p999", "kod_kume_px", "kume_esik")}))
        # PNG boyutu yanlis / PNG yok
        os.replace(png, IS / "sakla.png")
        Image.new("RGB", (7200, 10799)).save(png)
        a4 = blok_kos(kod, P, IS, c, REF, z, True)["sonuc"]["a"]
        kontrol("PNG boyutu 7200x10799: kapi a FAIL (sebep), JPEG'e donus yok", a4.get("PASS") is False and "boyut" in str(a4.get("sebep")) and "ana_ort" not in a4, str(a4)[:200])
        os.remove(png)
        a5 = blok_kos(kod, P, IS, c, REF, z, True)["sonuc"]["a"]
        kontrol("PNG yok: kapi a FAIL (sebep), JPEG'e donus yok, jpeg_a bilgi", a5.get("PASS") is False and "PNG yok" in str(a5.get("sebep")) and "ana_ort" not in a5
                and a5.get("jpeg_a") == a_off, str(a5)[:200])
        print(f"[{time.time() - T0:5.0f}s] tam boy bitti", flush=True)
        return a1


# ======================= 2) kapi_a.py kucuk goruntu + mutasyon =======================
def kucuk_durumlar(ka):
    """Doner {durum: (beklenen, gercek_PASS ya da istisna)}; kucuk boy (1080x720)."""
    H, W = 1080, 720; ka.H, ka.W = H, W; c = "LEO_LEO"; out = {}
    with tempfile.TemporaryDirectory() as t:
        IS = Path(t); (IS / "son" / c).mkdir(parents=True)
        F, z = sahne(H, W, 24); K, kutu = kutu_f(z)
        R = np.clip(np.rint(F + np.random.default_rng(5).standard_normal(F.shape, dtype=np.float32) * 0.6), 0, 255).astype(np.int16)
        png = IS / "son" / c / f"{c}_7200x10800_REF.png"; KD.kaynak_yaz(F, str(png)[:-8] + ".jpg")
        Q = np.asarray(Image.open(png)).astype(np.float32)
        P = jpeg_yaz(F, IS / "a.jpg", z)                                  # v3: JPEG kayan nokta F'den (uretim gibi), PNG = rint(F); kusurlar F + kusur

        def kos(ad, bek, J, yol=png, kontrol_fn=None, ref=None):
            try:
                a = ka.kapi(J, str(yol), R if ref is None else ref, z, kutu)
                ok_ = (a["PASS"] is bek) and (kontrol_fn(a) if kontrol_fn else True)
                out[ad] = (ok_, {k: v for k, v in a.items() if k != "jpeg_a"})
            except Exception as e:                                       # mutasyonda cokus da yakalanmis sayilir
                out[ad] = (False, f"istisna {type(e).__name__}: {e}")
        a_png = ka.olc(np.asarray(Image.open(png)).astype(np.int16), R, z, kutu)
        kos("temiz PASS; ana_ort PNG'den", True, P, kontrol_fn=lambda a: a["ana_ort"] == a_png["ana_ort"] and a["jpeg_a"]["ana_ort"] != a_png["ana_ort"]
            and a["kod_PASS"] is True)
        kos("temiz: kod_karo_max <= 0.8, kod_ana_p999 <= 10, bilgi_kod_ort var", True, P,
            kontrol_fn=lambda a: a["kod_karo_max"] <= 0.8 and a["kod_ana_p999"] <= 10 and all(f"bilgi_kod_ort_{k}" in a for k in "RGB") and "kod_ort_R" not in a)
        # bilinen PASS (kosu 47332414657 durumu): lacivert zemin R ~ 0-2 -> kodlayici 0'da tek yonlu kirpar, tum goruntu R ortalamasi > 0.25; v2 PASS.
        # v3: zemin R = 0.8 + 0.6 gurultu (PNG R 0/1/2 orani 0.31/0.57/0.12; gercek MB render zemini 0.28/0.44/0.20/0.06, yerel std 0-1). Eski
        # R x 0.03 (grensiz, sabit ~0.42) kayan nokta girdiyle karo 1.041 veriyordu: gercekte gorulmeyen desen (78 poster en cok 0.764), rapor v3.
        F2 = F.copy(); F2[..., 0] = np.where(zemin(F.shape, z) > 0, 0.8 + np.random.default_rng(17).standard_normal((H, W), dtype=np.float32) * 0.6, F[..., 0])
        R2 = np.clip(np.rint(F2 + np.random.default_rng(5).standard_normal(F2.shape, dtype=np.float32) * 0.6), 0, 255).astype(np.int16)
        KD.kaynak_yaz(F2, str(IS / "lac.jpg")); Q2 = np.asarray(Image.open(IS / "lac_REF.png")).astype(np.float32)
        kos("lacivert R~0 temiz (kirpma sapmasi) -> PASS; bilgi_kod_ort_R > 0.25 (eski (i) FAIL olurdu)", True, jpeg_yaz(F2, IS / "lac_a.jpg", z), yol=IS / "lac_REF.png",
            ref=R2, kontrol_fn=lambda a: a["kod_PASS"] is True and a["bilgi_kod_ort_R"] > 0.25)
        del F2, R2, Q2
        # v3 (inceleme D7): grensiz sabit R ~0.42 zemin (eski sahne R x 0.03) -> bilinen yanlis FAIL (yerel 1.041); gercek zeminde gorulmez, kayitta kalir
        F3 = F * np.array([0.03, 1, 1], np.float32); KD.kaynak_yaz(F3, str(IS / "lg.jpg"))
        R3 = np.clip(np.rint(F3 + np.random.default_rng(5).standard_normal(F3.shape, dtype=np.float32) * 0.6), 0, 255).astype(np.int16)
        kos("grensiz lacivert R~0.42 (bilinen yanlis FAIL): kapi a PNG PASS, kodlayici FAIL yalniz karo (1.0 < karo < 1.1)", False, jpeg_yaz(F3, IS / "lg_a.jpg", z),
            yol=IS / "lg_REF.png", ref=R3, kontrol_fn=lambda a: a["a_png_PASS"] is True and 1.0 < a["kod_karo_max"] < 1.1 and a["kod_ana_p999"] <= 10 and a["kod_p999"] <= 10)
        del F3, R3
        G = F.copy(); G[..., 1] += 1
        kos("JPEG +1 G kanali -> kod_karo FAIL (yalniz)", False, jpeg_yaz(G, IS / "b.jpg", z), kontrol_fn=lambda a: a["kod_karo_max"] > 1.0 and a["kod_p999"] <= 10
            and a["kod_ana_p999"] <= 10 and a["kod_kume_px"] <= a["kume_esik"] and a["a_png_PASS"] is True)
        G = F.copy(); G[..., 2] -= 1
        kos("JPEG -1 B kanali -> kod_karo FAIL (isaretli ortalamanin mutlagi)", False, jpeg_yaz(G, IS / "b2.jpg", z), kontrol_fn=lambda a: a["kod_karo_max"] > 1.0
            and a["bilgi_kod_ort_B"] < -0.25)
        ya0, ya1, xa0, xa1 = kutu("ana"); disari = np.ones((H, W), bool); disari[ya0:ya1, xa0:xa1] = False
        G = F.copy(); rr = np.random.default_rng(9); m = (rr.random((H, W)) < 0.003) & disari; G[m] += np.where(rr.random(int(m.sum())) < 0.5, -30, 30)[:, None]
        kos("JPEG dagink +-30 gurultu %0.3 (ana kutusu disi) -> kod_p999 FAIL (yalniz)", False, jpeg_yaz(G, IS / "c.jpg", z),
            kontrol_fn=lambda a: a["kod_p999"] > 10 and a["kod_kume_px"] <= a["kume_esik"] and a["kod_karo_max"] <= 1.0 and a["kod_ana_p999"] <= 10)
        e = int(0.5 * a_png["kalinlik"] ** 2); s = int(np.ceil(np.sqrt(2 * max(e, 1)))); s += s % 2
        kos(f"JPEG sifir ortalamali {s}x{s} blok (ana icinde) -> kod_kume FAIL", False, jpeg_yaz(blok_ekle(F, z, s), IS / "d.jpg", z),
            kontrol_fn=lambda a: a["kod_kume_px"] > a["kume_esik"] and a["kod_p999"] <= 10)
        # yalniz kume: ana kutusu disinda zeminde s x s dama tahtasi +-20 (karo ortalamasi ~0, piksel orani < %0.1)
        G = F.copy(); dy, dx = 150, 40; assert disari[dy:dy + s, dx:dx + s].all()
        G[dy:dy + s, dx:dx + s] += np.where((np.add.outer(np.arange(s), np.arange(s)) % 2) == 0, 20.0, -20.0)[..., None]
        kos(f"JPEG {s}x{s} dama +-20 (ana disi) -> kod_kume FAIL (yalniz)", False, jpeg_yaz(G, IS / "d2.jpg", z),
            kontrol_fn=lambda a: a["kod_kume_px"] > a["kume_esik"] and a["kod_p999"] <= 10 and a["kod_ana_p999"] <= 10 and a["kod_karo_max"] <= 1.0)
        G = F.copy(); y0, y1, x0, x1 = kutu("ana"); al = (z["ana"].astype(np.float32) / 255)[..., None]; G[y0:y1, x0:x1] -= 12 * al
        Image.fromarray(np.clip(np.rint(G), 0, 255).astype(np.uint8)).save(IS / "e_REF.png")
        kos("sembol koyulasmasi PNG + JPEG'de -> kapi a (PNG) FAIL", False, jpeg_yaz(G, IS / "e.jpg", z), yol=IS / "e_REF.png",
            kontrol_fn=lambda a: a["a_png_PASS"] is False and a["kod_PASS"] is True)
        # esik siniri: koyulasma miktari, DEGISMEMIS modulle ana_ort 0.51-0.59 araligina dusecek sekilde secilir (0.5 esiginin hemen ustu)
        ra = modul(KA_SRC); ra.H, ra.W = H, W; lo, hi = 0.0, 12.0
        for _ in range(30):
            k_ = (lo + hi) / 2; G = F.copy(); G[y0:y1, x0:x1] -= k_ * al
            v = ra.olc(np.clip(np.rint(G), 0, 255).astype(np.int16), R, z, kutu)["ana_ort"]
            if 0.51 <= v <= 0.59:
                break
            lo, hi = (k_, hi) if v < 0.51 else (lo, k_)
        Image.fromarray(np.clip(np.rint(G), 0, 255).astype(np.uint8)).save(IS / "s_REF.png")
        kos(f"esik siniri: PNG ana_ort {v} (0.5 ustu) -> kapi a FAIL", False, jpeg_yaz(G, IS / "s.jpg", z), yol=IS / "s_REF.png",
            kontrol_fn=lambda a: 0.5 < a["ana_ort"] < 0.6 and a["a_png_PASS"] is False)
        # v2 (inceleme 4 Ara YUKSEK 1 kapandi): yalniz JPEG'de yerel < 10 kusurlar
        G = F.copy(); G[y0:y1, x0:x1] += 4 * al
        Jg = jpeg_yaz(G, IS / "g.jpg", z)
        kos("JPEG-only sembol +4 -> kod_karo FAIL (p999 / kume PASS)", False, Jg,
            kontrol_fn=lambda a: a["kod_karo_max"] > 1.0 and a["kod_p999"] <= 10 and a["kod_kume_px"] <= a["kume_esik"] and a["a_png_PASS"] is True)
        G = F.copy(); rr = np.random.default_rng(13); ma = rr.random((y1 - y0, x1 - x0)) < 0.004
        G[y0:y1, x0:x1][ma] += np.where(rr.random(int(ma.sum())) < 0.5, -30, 30)[:, None]
        Jh = jpeg_yaz(G, IS / "h.jpg", z)
        kos("JPEG-only ana kutusu %0.4 +-30 -> kod_ana_p999 FAIL (tum goruntu p999 / karo / kume PASS)", False, Jh,
            kontrol_fn=lambda a: a["kod_ana_p999"] > 10 and a["kod_p999"] <= 10 and a["kod_karo_max"] <= 1.0 and a["kod_kume_px"] <= a["kume_esik"])
        # serit siniri (inceleme v2 ORTA 1): kucuk boy tek seritte kalir; serit=64 ile ana kutusu (y 324-684) 6 seride bolunur -> ayni sonuc
        try:
            Qi8 = Q.astype(np.int16); e_ = a_png["kume_esik"]
            r_tek = ka.kodlayici(Jh, Qi8, e_, ana=kutu("ana")); r_64 = ka.kodlayici(Jh, Qi8, e_, serit=64, ana=kutu("ana"))
            t_tek = ka.kodlayici(P, Qi8, e_, ana=kutu("ana")); t_64 = ka.kodlayici(P, Qi8, e_, serit=64, ana=kutu("ana"))
            # v3 (inceleme Y1): karo > 1 ilk seridin (y < 64) DISINDA (sembol +4, halka y 324-684): iki yol da ayni ve FAIL (esitlik tesadufu degil)
            g_tek = ka.kodlayici(Jg, Qi8, e_, ana=kutu("ana")); g_64 = ka.kodlayici(Jg, Qi8, e_, serit=64, ana=kutu("ana"))
            g_ilk = ka.kodlayici(Jg[:64], Qi8[:64], e_, ana=(0, 64, 0, W))
            out["serit=64 (ana kutusu seritlere bolunur) = tek serit; ana +-30 FAIL, temiz PASS"] = (
                r_tek == r_64 and t_tek == t_64 and r_64["kod_ana_p999"] > 10 and r_64["kod_PASS"] is False and t_64["kod_PASS"] is True, f"{r_tek} {r_64}")
            out["serit=64: sembol +4 karo > 1 ilk serit disinda; tek serit = serit 64, ikisi FAIL"] = (
                g_tek == g_64 and g_64["kod_karo_max"] > 1.0 and g_64["kod_PASS"] is False and g_ilk["kod_karo_max"] <= 1.0, f"{g_tek} {g_64} ilk {g_ilk['kod_karo_max']}")
        except Exception as e:
            out["serit=64 (ana kutusu seritlere bolunur) = tek serit; ana +-30 FAIL, temiz PASS"] = (False, f"istisna {type(e).__name__}: {e}")
            out["serit=64: sembol +4 karo > 1 ilk serit disinda; tek serit = serit 64, ikisi FAIL"] = (False, f"istisna {type(e).__name__}: {e}")
        # karo esik siniri: zeminde 96x96 alan (karo hizali) yalniz JPEG'de G + k; k, DEGISMEMIS modulle kod_karo_max 1.1-1.4 olacak sekilde
        Qi = Q.astype(np.int16); lo, hi = 0.0, 3.0
        for _ in range(30):
            k_ = (lo + hi) / 2; G = F.copy(); G[32:128, 32:128, 1] += k_
            v = ra.kodlayici(jpeg_yaz(G, IS / "k.jpg", z), Qi, 10 ** 6, ana=kutu("ana"))["kod_karo_max"]
            if 1.1 <= v <= 1.4:
                break
            lo, hi = (k_, hi) if v < 1.1 else (lo, k_)
        kos(f"karo esik siniri: kod_karo_max {v} (1.0 ustu) -> kodlayici FAIL", False, jpeg_yaz(G, IS / "k.jpg", z),
            kontrol_fn=lambda a: 1.0 < a["kod_karo_max"] < 1.5 and a["kod_p999"] <= 10 and a["kod_ana_p999"] <= 10)
        # v3: bozuk kodlayici (gercek halka_kodla metni + tek hata), kayan nokta F'den (uretim gibi); PNG temiz
        kos("bozuk kodlayici Cb +0.7 -> kod_karo FAIL (kapi a PNG PASS)", False, jpeg_yaz(F, IS / "cb.jpg", z, bozuk_kodlayici(cb=0.7)),
            kontrol_fn=lambda a: a["kod_karo_max"] > 1.0 and a["a_png_PASS"] is True and a["bilgi_kod_ort_B"] > 1.0)
        kos("bozuk kodlayici Cr satiri %3 -> kod_karo FAIL (dokulu altin; kapi a PNG PASS)", False, jpeg_yaz(F, IS / "cr.jpg", z, bozuk_kodlayici(cr_k=1.03)),
            kontrol_fn=lambda a: a["kod_karo_max"] > 1.0 and a["a_png_PASS"] is True and a["kod_p999"] <= 10 and a["kod_ana_p999"] <= 10)
        # v3 (inceleme O4): t=24 < 32 karo, tamamen altin karo yok -> kucuk boy duz kromali oge hatasini goremez. Kalin halka t=72 dokulu -> PASS,
        # karo <= 0.8. Duz altin beklenen FAIL yalniz TAM BOYDA (CI); kucuk boyda kenar / gren yuzunden kirilgan: kalin halka duz (230,194,51) 1.002
        # olculdu (4 Ara yerel; 96x96 duz karoda ~1.2), esigin hemen ustu -> KARARLAR_20261204_230 ile cikarildi.
        try:
            Fk, zk = sahne(H, W, 72); _, kutuk = kutu_f(zk)
            rk = ka.kodlayici(jpeg_yaz(Fk, IS / "kal.jpg", zk), np.clip(np.rint(Fk), 0, 255).astype(np.int16), 10 ** 6, ana=kutuk("ana")); del Fk
            out["kalin halka t=72 dokulu -> kodlayici PASS, karo <= 0.8"] = (rk["kod_PASS"] is True and rk["kod_karo_max"] <= 0.8, str(rk)[:200])
        except Exception as e:
            out["kalin halka t=72 dokulu -> kodlayici PASS, karo <= 0.8"] = (False, f"istisna {type(e).__name__}: {e}")
        kos("PNG yok -> FAIL sebep", False, P, yol=IS / "yok_REF.png", kontrol_fn=lambda a: "PNG yok" in str(a.get("sebep")))
        Image.new("RGB", (W, H - 1)).save(IS / "f_REF.png")
        kos("PNG boyutu yanlis -> FAIL sebep", False, P, yol=IS / "f_REF.png", kontrol_fn=lambda a: "boyut" in str(a.get("sebep")))
        # siparis_kapi blogu kucuk boyda (yalniz bayrak acik kol; kapi_a yamali modul): b-i P'yi (JPEG) okur
        Image.fromarray(R.astype(np.uint8)).save(IS / "ref_k.png")
        ns = blok_kos(BLOK_KOD[0], P, IS, c, IS / "ref_k.png", z, True, ka=ka)
        out["siparis_kapi blogu: P (b-i) degismedi, a PNG'den"] = (ns["P"] is P and ns["sonuc"]["a"].get("ana_ort") == a_png["ana_ort"], str(ns["sonuc"]["a"])[:160])
    out.update(sinir_durumlari(ka))
    return out


def sinir_durumlari(ka):
    """5 Ara 2026 (Siparis-Hatti-Kusursuz, R-K3A-1 / R-K3A-2; kapi degerleri DEGISMEZ): esigin hemen ustu FAIL, hemen alti PASS. Sentetik
    tamsayi diziler (640x640, ana kutusu 64x64), yalniz kodlayici. Karo 1.0 -> 1.04 ve ana_p999 10 -> 12 gevsetmesi bu durumlarda PASS'e doner
    (eski test grensiz lacivert karo 1.041 ve ana %0.4 +-30 = 32 ile bu araligi gormuyordu)."""
    out = {}
    N, A = 640, (64, 128, 64, 128)                                       # ana kutusu y0, y1, x0, x1

    def kod(ad, bek, J, Q, fn):
        try:
            r = ka.kodlayici(J, Q, 200, ana=A)
            out[ad] = (r.get("kod_PASS") is bek and fn(r), str(r)[:220])
        except Exception as e:
            out[ad] = (False, f"istisna {type(e).__name__}: {e}")
    Q = np.full((N, N, 3), 100, np.int16)
    for ek, bek, ad in ((20, False, "karo 1.0195 (esigin hemen ustu, <= 1.04) -> kodlayici FAIL"),
                        (-20, True, "karo 0.9805 (esigin hemen alti) -> kodlayici PASS")):
        J = Q.copy(); J[256:288, 256:288, 1] += 1                         # tek 32x32 karo, G +1 (1024 px)
        if ek > 0:
            J[256, 256:256 + ek, 1] += 1                                 # 20 px +2: karo ortalamasi (1024 + 20) / 1024 = 1.0195
        else:
            J[256, 256:256 - ek, 1] -= 1                                 # 20 px 0: (1024 - 20) / 1024 = 0.9805
        kod(ad, bek, J, Q, lambda r, b=bek: (r["kod_karo_max"] > 1.0) is (not b) and r["kod_karo_max"] < 1.04 and r["kod_ana_p999"] <= 10
            and r["kod_p999"] <= 10)
    for d, bek, ad in ((11, False, "ana_p999 11 (esigin hemen ustu, < 12) -> kodlayici FAIL"), (10, True, "ana_p999 10 (esik) -> kodlayici PASS")):
        J = Q.copy()
        for i in range(10):                                              # 20 seyrek piksel (ana kutusunun %0.49), +d / -d ciftleri: karo ~0, kume 1
            y, x = A[0] + 4 + 6 * i, A[2] + 4 + 5 * (i % 10)
            J[y, x, 0] += d; J[y, x + 2, 0] -= d
        kod(ad, bek, J, Q, lambda r, d=d: r["kod_ana_p999"] == d and r["kod_p999"] <= 10 and r["kod_karo_max"] <= 1.0 and r["kod_kume_px"] <= 200)
    return out


BLOK_KOD = [blok(SK)]


def yuzdelik_testi(ka):
    rr = np.random.default_rng(1); ok_ = True
    for n in (1, 2, 7, 1000, 99991):
        v = rr.integers(0, 256, n); h = np.bincount(v, minlength=256)
        ok_ &= abs(ka.yuzdelik(h, 99.9) - float(np.percentile(v, 99.9))) < 1e-9
    return ok_


# ======================= 3) renk_uyum bayt ayni =======================
def renk_kos(kaynak, td, ad):
    """renk_uyum.py'yi verilen metinle HALKA_DUZELT=1 ayri surecte kosar (kucuk sentetik TB); (ana kopya bayt, onizleme bayt, REF.png var mi)."""
    k = td / f"m_{ad}"; k.mkdir()
    (k / "renk_uyum.py").write_text(kaynak, encoding="utf-8")
    for f in ("halka_kodla.py", "teslim_jpg.py", "olcu.py"):
        (k / f).write_bytes((YAMA / f).read_bytes())
    tb = td / "tb"; c = "LEO_LEO"
    if not (tb / f"{c}_alfa.npz").exists():
        (tb / c).mkdir(parents=True)
        F, z = sahne(1080, 720, 24)
        z = dict(z); z["_ad"] = np.array(list(z["_ad"]) + ["cember"]); z["_konum"] = np.array(list(z["_konum"]) + [[40, 40]])
        for n in ("isim1", "isim2", "sonsuz", "kucuk1", "kucuk2", "tagline", "cember"):
            a = np.zeros((40, 80), np.uint8); a[8:32, 10:70] = 255; z[n] = a
        for (x, y), n in zip(z["_konum"], z["_ad"]):
            if str(n) != "ana":
                F[y:y + 40, x:x + 80][z[str(n)] > 0] = (190, 150, 70)
        np.savez(tb / f"{c}_alfa.npz", **z)
        Image.fromarray(np.clip(np.rint(F), 0, 255).astype(np.uint8)).save(tb / c / f"{c}_GPT_7200x10800.png")
    od = td / f"o_{ad}"
    env = {x: v for x, v in os.environ.items() if x not in ("TESLIM_JPG", "AMP_JSON", "TITRESIM_YALNIZ_DEGISEN")}; env["HALKA_DUZELT"] = "1"
    r = subprocess.run([sys.executable, "-I", "-c", AGSIZ + f"import sys, runpy; sys.argv = ['renk_uyum.py', {c!r}, {str(tb)!r}, {str(od)!r}]; "
                        f"sys.path.insert(0, {str(k)!r}); runpy.run_path({str(k / 'renk_uyum.py')!r}, run_name='__main__')"], capture_output=True, text=True, env=env, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    o = od / c
    return (o / f"{c}_7200x10800.jpg").read_bytes(), (o / f"{c}_2000.jpg").read_bytes(), (o / f"{c}_7200x10800_REF.png"), r.stdout


def renk_testi():
    yeni = (YAMA / "renk_uyum.py").read_text(encoding="utf-8")
    sat = yeni.splitlines(); ek = [x for x in sat if "kaynak_yaz(" in x or "'kapi a kaynagi PNG'" in x]
    eski = "\n".join(x for x in sat if x not in ek) + ("\n" if yeni.endswith("\n") else "")
    kontrol("renk_uyum: Kapi-A-3A eki tam 2 satir ve bayrak blogunda (girinti 4)", len(ek) == 2 and all(x.startswith("    ") and not x.startswith("     ") for x in ek), str(ek))
    with tempfile.TemporaryDirectory() as t:
        td = Path(t)
        a = renk_kos(eski, td, "eski"); b = renk_kos(yeni, td, "yeni")
        kontrol("renk_uyum HALKA_DUZELT=1: ana kopya JPEG eki cikarilmis metinle BAYT AYNI", a[0] == b[0], f"{len(a[0])} {len(b[0])}")
        kontrol("renk_uyum HALKA_DUZELT=1: onizleme (_2000) BAYT AYNI", a[1] == b[1])
        kontrol("renk_uyum HALKA_DUZELT=1: _REF.png yazildi (eskisinde yok), boyut ayni, kodlayici PASS", b[2].exists() and not a[2].exists() and _png_kod(b[2], td / "o_yeni"),
                b[3][-300:])
        bozuk = yeni.replace("_t = time.time(); halka_kodla.kaynak_yaz(P,", "_t = time.time(); rs.random(1); halka_kodla.kaynak_yaz(P,")
        kontrol("bilinen FAIL (mutasyon): kaynak_yaz rng tuketirse bayt ayni testi FAIL", bozuk != yeni and renk_kos(bozuk, td, "bozuk")[0] != a[0])


def _png_kod(png, od):
    c = "LEO_LEO"; J = np.asarray(Image.open(od / c / f"{c}_7200x10800.jpg").convert("RGB")).astype(np.int16)
    Q = np.asarray(Image.open(png).convert("RGB")).astype(np.int16)
    ka = modul(KA_SRC); return J.shape == Q.shape and ka.kodlayici(J, Q, 200, ana=(0, J.shape[0], 0, J.shape[1]))["kod_PASS"]   # ana = tum goruntu (en siki)


# ======================= 4) PNG teslim edilmez =======================
def teslim_testi(giris, yardimci):
    import yaml
    png_ad = "LEO_LEO_7200x10800_REF.png"; png_yol = "/tmp/is/son/LEO_LEO/" + png_ad
    d = yaml.safe_load(giris); st = [s for s in d["jobs"]["yeni"]["steps"] if s.get("name") == "Drive'a yaz"]
    if not st:
        return False, "siparis-giris Drive'a yaz adimi yok"
    inc = re.findall(r'--include "([^"]+)"', st[0]["run"])
    if not inc or "AstroLoveArt_*.jpg" not in inc:
        return False, f"include listesi beklenmedik: {inc}"
    if any(fnmatch.fnmatch(png_ad, p) or fnmatch.fnmatch("son/LEO_LEO/" + png_ad, p) for p in inc):
        return False, f"PNG bir include desenine uyuyor: {inc}"
    y = yaml.safe_load(yardimci); st = [s for s in y["jobs"]["siparis_v2"]["steps"] if s.get("name") == "Gizli V2 klasorune yaz + dogrula"]
    if not st:
        return False, "siparis-yardimci gizli V2 adimi yok"
    kopya = [tok.strip('"') for sat in st[0]["run"].splitlines() if re.search(r"\bcp\b", sat) or "for f in" in sat for tok in sat.split() if tok.startswith(("/tmp/is/", "/tmp/out/"))]
    desen = [k.replace('"${OLCU}"', "11x14").replace("${OLCU}", "11x14").strip('";') for k in kopya]
    if not desen:
        return False, "kopya deseni bulunamadi"
    if any(fnmatch.fnmatch(png_yol, p) or p.endswith(".png") or "*.png" in p for p in desen):
        return False, f"PNG /tmp/yuk'a kopyalaniyor: {desen}"
    return True, f"{len(inc)} include, {len(desen)} kopya deseni"


# ======================= ana =======================
def main():
    giris = (KOK / ".github/workflows/siparis-giris.yml").read_text(encoding="utf-8")
    yardimci = (KOK / ".github/workflows/siparis-yardimci.yml").read_text(encoding="utf-8")
    ok_, m = teslim_testi(giris, yardimci); kontrol("PNG musteriye / Drive teslim klasorune gitmez (siparis-giris :270, siparis-yardimci :379 / :390)", ok_, m)
    ok2, _ = teslim_testi(giris.replace('--include "AstroLoveArt_*.jpg" --include "KAPI.json"', '--include "AstroLoveArt_*.jpg" --include "*.png" --include "KAPI.json"', 1), yardimci)
    kontrol("bilinen FAIL (mutasyon): Drive adimina --include \"*.png\" eklenince teslim testi FAIL", not ok2)
    ok3, _ = teslim_testi(giris, yardimci.replace('/tmp/is/siparis.json /tmp/out/KESIT_1x1_*.jpg /tmp/yuk/', '/tmp/is/siparis.json /tmp/is/son/*/*_REF.png /tmp/out/KESIT_1x1_*.jpg /tmp/yuk/', 1))
    kontrol("bilinen FAIL (mutasyon): /tmp/yuk'a _REF.png kopyasi eklenince teslim testi FAIL", not ok3)

    ka = modul(KA_SRC)
    kontrol("kapi_a.yuzdelik == np.percentile (dogrusal)", yuzdelik_testi(ka))
    d = kucuk_durumlar(ka)
    for ad, (k, ek) in d.items():
        kontrol(f"kucuk boy: {ad}", k, str(ek)[:300])
    MUT = [
        ("kod_PASS PASS'e girmiyor", "a['PASS'] = bool(a['a_png_PASS'] and a['kod_PASS'])", "a['PASS'] = bool(a['a_png_PASS'])"),
        ("kod_karo olcutu yok", "r['kod_PASS'] = bool(karo <= KOD_KARO and ", "r['kod_PASS'] = bool("),
        ("karo esik 1.0 -> 1.5 (gevsetme)", "KOD_KARO = 1.0 ", "KOD_KARO = 1.5 "),
        ("kod_ana_p999 sarti yok", "ana_p999 is not None and ana_p999 <= KOD_ANA_P999 and ", ""),
        ("karo esik 1.0 -> 1.04 (gevsetme, R-K3A-1)", "KOD_KARO = 1.0 ", "KOD_KARO = 1.04 "),
        ("ana_p999 esik 10 -> 12 (gevsetme, R-K3A-2)", "KOD_ANA_P999 = 10 ", "KOD_ANA_P999 = 12 "),
        ("ana_p999 esik 10 -> 11 (gevsetme)", "KOD_ANA_P999 = 10 ", "KOD_ANA_P999 = 11 "),
        ("ana kesiti serit sinirinda yanlis", "a0, a1 = max(ana[0], y0) - y0, min(ana[1], y0 + f.shape[0]) - y0", "a0, a1 = ana[0], ana[1]"),
        ("karo yalniz ilk seritte", "                karo = max(karo, float(np.abs(g[:, :wk]", "                karo = karo if y0 else max(karo, float(np.abs(g[:, :wk]"),
        ("karo mutlak farkin ortalamasi (isaretli degil)", "g = f[k0:k0 + KARO].astype(np.float32)", "g = np.abs(f[k0:k0 + KARO]).astype(np.float32)"),
        ("eski (i) geri: tum goruntu ortalamasi <= 0.25", "r['kod_PASS'] = bool(karo <= KOD_KARO and ",
         "r['kod_PASS'] = bool(all(abs(float(x)) <= 0.25 for x in ort) and karo <= KOD_KARO and "),
        ("kod_p999 olcutu yok", "and p999 <= KOD_P999 and kume", "and kume"),
        ("kod_kume olcutu yok", "and kume <= int(kume_esik))", ")"),
        ("kapi a JPEG'den", "a = olc(PA, R, z, kutu, ref_alfa); t3", "a = olc(P, R, z, kutu, ref_alfa); t3"),
        ("PNG yokken JPEG'e donus", "    if sebep:\n        return dict(PASS=False, sebep=sebep, kaynak='png', jpeg_a=jpeg_a)", "    if sebep:\n        PA = P"),
        ("boyut kontrolu yok", "        if im.size != (W, H):", "        if False:"),
        ("esik 0.5 -> 0.6 (gevsetme)", "a['PASS'] = bool(a['ana_ort'] <= 0.5 and", "a['PASS'] = bool(a['ana_ort'] <= 0.6 and"),
    ]
    yak = 0
    for ad, eski, yeni in MUT:
        assert KA_SRC.count(eski) == 1, f"mutasyon deseni yok / tekrar: {ad}"
        dm = kucuk_durumlar(modul(KA_SRC.replace(eski, yeni)))
        if not all(k for k, _ in dm.values()):
            yak += 1; print(f"PASS mutasyon yakalandi: {ad}: {[a for a, (k, _) in dm.items() if not k][:2]}", flush=True)
        else:
            print(f"FAIL mutasyon YAKALANMADI: {ad}", flush=True); HATA.append(f"mutasyon {ad}")
    # siparis_kapi blogu mutasyonu: b-i PNG okursa
    sk_b = BLOK_KOD[0].replace("        sonuc['a'] = _ka.kapi(P, _ka.png_yolu(IS, c), R, z, kutu, os.environ.get('REF_ALFA'))\n",
                               "        sonuc['a'] = _ka.kapi(P, _ka.png_yolu(IS, c), R, z, kutu, os.environ.get('REF_ALFA'))\n        P = _ka.png_oku(_ka.png_yolu(IS, c))[0]\n")
    assert sk_b != BLOK_KOD[0], "blok mutasyon deseni yok"
    BLOK_KOD[0], kay = sk_b, BLOK_KOD[0]
    dm = kucuk_durumlar(modul(KA_SRC)); BLOK_KOD[0] = kay
    k_ = not dm["siparis_kapi blogu: P (b-i) degismedi, a PNG'den"][0]
    print(("PASS mutasyon yakalandi" if k_ else "FAIL mutasyon YAKALANMADI") + ": siparis_kapi blogu P'yi PNG yapiyor (b-i PNG okur)", flush=True)
    yak += k_
    if not k_:
        HATA.append("mutasyon b-i PNG")
    kontrol(f"mutasyonlar: {yak}/{len(MUT) + 1} yakalandi", yak == len(MUT) + 1)
    print(f"[{time.time() - T0:5.0f}s] kucuk boy + mutasyon bitti", flush=True)

    renk_testi()
    print(f"[{time.time() - T0:5.0f}s] renk_uyum bitti", flush=True)
    if os.environ.get("KAPI_A_TAM", "1") == "1":
        tam_boy()
    else:
        kontrol("tam boy (7200x10800) testi ATLANDI (KAPI_A_TAM=0)", False)
    rss = ""
    try:                                                                 # Linux: tepe RSS (KB); Windows'ta resource yok. CI tail -1 gorsun diye son satirda
        import resource
        rss = f" | TEPE_RSS_MB {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} (test sureci, 7200x10800 dahil) | sure {time.time() - T0:.0f} sn"
    except ImportError:
        pass
    print(f"test_kapi_a: {len(HATA)} FAIL" + (f" {HATA}" if HATA else "") + rss)
    return 1 if HATA else 0


if __name__ == "__main__":
    sys.exit(main())
