#!/usr/bin/env python3
"""Y1 kusur enjeksiyonu (4 Ara 2026, O2; plan PLAN_HAT_KANIT_20261204_taslak13 K2; Merkez KARARLAR_20261204_217). YALNIZ siparis-yardimci
mod=sahte_ornek, receipt BOS iken, Uret ile Kapilar arasinda: uretilen dosyalara katalogdaki (data/pod/sahte_kusur.json) TEK kusur uygulanir,
sonra GERCEK kapilar (siparis_kapi, kesit_olcum, halka_kapi) olcer. Kapi kodu, esik ve uretim kodu DEGISMEZ; bu betik yalniz uretim klasorundeki
dosyalari degistirir. Tohum sabit (TOHUM): ayni girdi -> ayni kusur.
Hedef dosyalar (kapinin OKUDUGU dosya; kusur baska kapida dusmesin diye):
  son    : 2:3 ana kopya AstroLoveArt_<B1>_<B2>.jpg (kapi a, b, e, f okur); q100 4:4:4 300 dpi ile yeniden yazilir (renk_uyum ile ayni ayar).
           HALKA_DUZELT=1 kapi a (main #81, halka_yama/kapi_a.py) kodlama ONCESI son/<CIFT>/<CIFT>_7200x10800_REF.png'de olcer ve JPEG - PNG
           kodlayici kontrolu yapar: kusur uretimde kodlamadan once olusmus sayilir, AYNI piksel farki iki dosyaya da eklenir (son_yaz / a_yaz);
           kodlayici farki yalniz JPEG'in q100 yeniden kodlamasi ve 0 / 255 kirpmasi kadar degisir (K00 ile ayni). Yalniz A5 farki JPEG'e
           (kodlama SONRASI) yazar: kodlayici kontrolunun bilinen FAIL'i.
  kayit  : uretimin alfa kaydi <CIFT>_alfa.npz ve siparis.json (kapi c, d, g halka, h, i kaydi okur; goruntuyu degil: bulgu R1).
  teslim : teslim dosyasinin KODLAMA ONCESI kaynagi son/<CIFT>_teslim_REF.png degistirilir, sonra uretimin AYNI kodlamasi (olcu._yaz_halka:
           halka_kodla.kaynak_yaz + ycc_kaydet(teslim_tablolari) + onizleme, tohum [11, 1119], agirlik = olcu.donustur'un oge maskesi) teslim ve
           onizlemeyi yeniden uretir (kesit, kirmizi nokta, halka; halka kapisi kodlama farki yuzunden dusmesin).
  olcum  : h / i icin uretimin GERCEK olcum fonksiyonu (olcu.donustur h, olcu.kapi_dikis) kusurlu girdiyle yeniden kosar, sonucu siparis.json
           kaydina yazilir (kapi h / i kaydi okur).
Sinir kusurlari (katalogda sinir=true) olcutu esigin hemen ustune (ya da altina) ayarlanir; ayar icin kapinin AYNI formulu burada da hesaplanir,
karari yine gercek kapi verir (test_kusur_kapi.py olcer).
Kullanim: kusur_uygula.py URETIM_DIR KUSUR_ID [--ref REF_POSTER.jpg] [--ref-alfa STD_ALFA.npz]
Ortam: OLCU, TESLIM_TUR, HALKA_DUZELT=1 (uretimle ayni), MOTOR_KOK (varsayilan /home/claude/blender). Cikis 0 = uygulandi, 1 = hata / reddedildi.
Guvenlik: MOD=sahte_ornek degilse ya da receipt (GITHUB_EVENT_PATH .inputs.receipt) doluysa HICBIR dosyaya dokunmadan cikis 1."""
import json
import os
import re
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
KOK = Path(__file__).resolve().parents[2]
KATALOG = KOK / "data" / "pod" / "sahte_kusur.json"
TOHUM = 20261204
KIMLIK = re.compile(r"^[A-Z]{1,2}[0-9]{1,2}$")
B = os.environ.get("MOTOR_KOK", "/home/claude/blender") + "/"


def mod_kapisi(ortam=None):
    """Sahte mod disinda ya da receipt doluyken '' disi hata metni (hicbir dosyaya dokunulmaz)."""
    o = os.environ if ortam is None else ortam
    if o.get("MOD", "") != "sahte_ornek":
        return "kusur yalniz MOD=sahte_ornek"
    ev = o.get("GITHUB_EVENT_PATH", "")
    if ev:
        try:
            rc = str(((json.load(open(ev, encoding="utf-8")) or {}).get("inputs") or {}).get("receipt") or "")
        except (OSError, ValueError):
            return "olay dosyasi okunamadi"
        if rc:
            return "kusur ile receipt verilmez"
    return ""


def katalog(yol=KATALOG):
    return json.loads(Path(yol).read_text(encoding="utf-8"))["kusurlar"]


# ---------------------------------------------------------------- uretim klasoru
class Is:
    def __init__(self, d, ref=None, ref_alfa=None):
        self.d = Path(d)
        self.s = json.loads((self.d / "siparis.json").read_text(encoding="utf-8"))
        self.c = self.s["cift"]; self.b1, self.b2 = self.c.split("_")
        self.ad = f"AstroLoveArt_{self.b1.capitalize()}_{self.b2.capitalize()}"
        self.olcu = self.s["olcu"]
        self.son = self.d / f"{self.ad}.jpg"
        self.teslim = self.d / f"{self.ad}_{self.olcu}.jpg"
        self.oni = self.d / f"{self.ad}_{self.olcu}_Preview.jpg"
        self.npz = self.d / f"{self.c}_alfa.npz"
        self.k_teslim = self.d / "son" / f"{self.c}_teslim_REF.png"
        self.k_oni = self.d / "son" / f"{self.c}_teslim_Preview_REF.png"
        self.png = self.d / "son" / self.c / f"{self.c}_7200x10800_REF.png"   # halka_yama/kapi_a.py png_yolu ile ayni
        self.a_png = os.environ.get("HALKA_DUZELT") == "1" and self.png.exists()   # kapi a bu yolda PNG'de olcer (siparis_kapi.py HALKA_DUZELT=1)
        self.ref, self.ref_alfa = ref, ref_alfa
        z = np.load(self.npz); self.z = {k: z[k] for k in z.files}
        self.K = {str(a): (int(x), int(y)) for (x, y), a in zip(self.z["_konum"], self.z["_ad"])}

    # --- son (2:3)
    def son_oku(self):
        return np.asarray(Image.open(self.son).convert("RGB")).copy()

    def son_yaz(self, P, kodlama_sonrasi=False):
        """son JPEG'e P yazilir. Kodlama oncesi PNG varsa (ve kodlama_sonrasi degilse) diskteki son JPEG'den P'ye olan piksel farki PNG'ye de
        eklenir: kusur iki dosyada ayni, JPEG - PNG kodlayici farki degismez."""
        P8 = np.clip(P, 0, 255).astype(np.uint8)
        if self.png.exists() and not kodlama_sonrasi:
            Image.fromarray(fark_ekle(self.png_oku(), P8, self.son_oku())).save(self.png, compress_level=1)
        Image.fromarray(P8).save(self.son, quality=100, subsampling=0, dpi=(300, 300))

    def png_oku(self):
        return np.asarray(Image.open(self.png).convert("RGB")).copy()

    def a_oku(self):
        """kapi a'nin olctugu goruntu: HALKA_DUZELT=1 ise kodlama oncesi PNG (yoksa kusur reddedilir; kapi a o durumda zaten FAIL), degilse son JPEG."""
        if os.environ.get("HALKA_DUZELT") == "1" and not self.png.exists():
            raise SystemExit(f"kusur: HALKA_DUZELT=1 ama kapi a kaynagi PNG yok ({self.png.name}); kusur uygulanmadi")
        return self.png_oku() if self.a_png else self.son_oku()

    def a_yaz(self, Q):
        """Q = a_oku()'dan turetilmis goruntu. PNG yolunda PNG = Q, son JPEG'e ayni fark eklenir; JPEG yolunda son_yaz."""
        if not self.a_png:
            return self.son_yaz(Q)
        Q8 = np.clip(Q, 0, 255).astype(np.uint8)
        Image.fromarray(fark_ekle(self.son_oku(), Q8, self.png_oku())).save(self.son, quality=100, subsampling=0, dpi=(300, 300))
        Image.fromarray(Q8).save(self.png, compress_level=1)

    def kutu(self, ad, pay=0):
        x, y = self.K[ad]; h, w = self.z[ad].shape
        return max(0, y - pay), min(10800, y + h + pay), max(0, x - pay), min(7200, x + w + pay)

    def ref_oku(self):
        return np.asarray(Image.open(self.ref).convert("RGB")) if self.ref else None

    # --- kayit
    def npz_yaz(self):
        np.savez_compressed(self.npz, **self.z)

    def siparis_yaz(self):
        (self.d / "siparis.json").write_text(json.dumps(self.s, indent=1, ensure_ascii=False), encoding="utf-8")

    # --- teslim (uretimin kodlamasi)
    def ekler(self):
        a = self.d / "amp.json"
        return [(q["x"], q["y"], np.load(q["alfa"])) for q in json.loads(a.read_text())] if a.exists() else []

    def donustur(self, M_ek=None):
        sys.path.insert(0, B); import olcu, teslim_jpg  # noqa: E401
        P = self.son_oku().astype(np.float32)
        M = (~teslim_jpg.zemin_maskesi(P.shape, self.z, self.ekler())).astype(np.uint8)
        if M_ek is not None:
            M |= M_ek
        P2, M2, b = olcu.donustur(P, M, self.olcu, "B"); del P, P2
        return M2, b

    def kaynak_oku(self):
        return np.asarray(Image.open(self.k_teslim).convert("RGB")).astype(np.float32)

    def yeniden_kodla(self, M2, kt, et=None, ko=None, eo=None):
        """olcu._yaz_halka ile AYNI kodlama: kaynak _REF.png (kt) + ycc_kaydet(teslim_tablolari) + dpi + onizleme (ayni rng [11, 1119] sirasi).
        kt: teslim kaynagi (yazilan _REF.png), et: teslimde KODLANAN (varsayilan kt); ko: onizleme kaynagi (varsayilan kt), eo: onizlemede
        kodlanan (varsayilan ko). Yalniz halka kusurlari et / eo'yu ayirir (kodlamanin ekledigi halka)."""
        sys.path.insert(0, B); import halka_kodla, teslim_jpg  # noqa: E401
        et = kt if et is None else et; ko = kt if ko is None else ko; eo = ko if eo is None else eo
        bg = M2 == 0
        Image.fromarray(np.clip(np.rint(kt), 0, 255).astype(np.uint8)).save(self.k_teslim, compress_level=1)
        gec = self.d / "son" / f"{self.c}_teslim.jpg"; geci = self.d / "son" / f"{self.c}_teslim_Preview.jpg"
        rk = np.random.default_rng([11, 1119])
        halka_kodla.ycc_kaydet(et, str(gec), rk, agirlik=bg, qtables=halka_kodla.teslim_tablolari(self.olcu)); teslim_jpg.dpi_yaz(str(gec))
        if eo is ko:
            halka_kodla.onizleme(ko, str(geci), rk, agirlik=bg, kaynak=True)
        else:
            halka_kodla.onizleme(eo, str(geci), rk, agirlik=bg, kaynak=False); _oni_kaynak(ko, self.k_oni)
        teslim_jpg.dpi_yaz(str(geci))
        os.replace(gec, self.teslim); os.replace(geci, self.oni)


def fark_ekle(H, yeni, taban):
    """H + (yeni - taban), [0, 255] kirpili uint8; yalniz farkin sinir kutusunda (bellek). Fark yoksa H aynen."""
    ys, xs = np.nonzero((yeni != taban).any(2))
    if not len(ys):
        return H
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    H = H.copy(); d = yeni[y0:y1, x0:x1].astype(np.int16) - taban[y0:y1, x0:x1].astype(np.int16)
    H[y0:y1, x0:x1] = np.clip(H[y0:y1, x0:x1].astype(np.int16) + d, 0, 255).astype(np.uint8); return H


def _oni_kaynak(F, yol, uzun=2000):
    """halka_kodla.onizleme(kaynak=True) ile ayni kucultme (LANCZOS kanal basina), kodlama oncesi _REF.png."""
    H, W = F.shape[:2]; f = uzun / max(H, W); hw = (round(W * f), round(H * f))
    kan = [np.asarray(Image.fromarray(np.ascontiguousarray(F[..., c], dtype=np.float32), "F").resize(hw, Image.LANCZOS)) for c in range(3)]
    Image.fromarray(np.clip(np.rint(np.stack(kan, -1)), 0, 255).astype(np.uint8)).save(yol, compress_level=1)


# ---------------------------------------------------------------- olcum yardimcilari (kapi formullerinin kopyasi; karar gercek kapida)
def de00_yukle():
    src = open(B + "renk_uyum.py").read(); ns = {}
    exec("import numpy as np\n" + src[src.index("def de00"):src.index("lab = lambda")], ns)
    return ns["de00"]


def lab(x):
    return cv2.cvtColor((x.reshape(-1, 1, 3) / 255).astype(np.float32), cv2.COLOR_RGB2Lab).reshape(-1, 3)


def ortanca(P, I, ad, a=None):
    x, y = I.K[ad]; a = I.z[ad] if a is None else a
    m = cv2.erode((a > 242).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    return np.median(lab(P[y:y + a.shape[0], x:x + a.shape[1]].astype(np.float32)[m]), 0)


def renk_kaydir(P, I, ad, hedef_de, de00, sabit_maske=None, kutu=None):
    """Oge (ya da verilen kutu + maske) piksellerini Lab b* ekseninde kaydir: ana ortancasiyla dE00 = hedef_de (ikili arama)."""
    La = ortanca(P, I, "ana")
    if kutu is None:
        x, y = I.K[ad]; a = I.z[ad]; y0, y1, x0, x1 = y, y + a.shape[0], x, x + a.shape[1]; m = a > 0
    else:
        y0, y1, x0, x1 = kutu; m = sabit_maske
    blok = P[y0:y1, x0:x1].astype(np.float32); L = cv2.cvtColor(blok / 255, cv2.COLOR_RGB2Lab)
    def uygula(t):
        L2 = L.copy(); L2[..., 2] += t * m; L2[..., 1] += 0.5 * t * m
        return np.clip(cv2.cvtColor(L2, cv2.COLOR_Lab2RGB) * 255, 0, 255)
    def olc(t):
        Q = P.copy(); Q[y0:y1, x0:x1] = np.rint(uygula(t)).astype(np.uint8)
        if kutu is None:
            return de00(La, ortanca(Q, I, ad)), Q
        mm = cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        return de00(La, np.median(lab(Q[y0:y1, x0:x1].astype(np.float32)[mm]), 0)), Q
    lo, hi = 0.0, 40.0
    for _ in range(22):
        t = (lo + hi) / 2; d, _ = olc(t)
        if d < hedef_de:
            lo = t
        else:
            hi = t
    d, Q = olc(hi)
    return Q, round(float(d), 3)


def zemin_bolge(I, pay_kenar=12, dil=61):
    """ana kutusu icinde, kenardan pay_kenar px icerde, hicbir ogenin (genisletilmis) alfasina degmeyen pikseller."""
    y0, y1, x0, x1 = I.kutu("ana")
    oge = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for ad in I.K:
        if ad.startswith("_"):
            continue
        x, y = I.K[ad]; a = (I.z[ad] > 0).astype(np.uint8); h, w = a.shape
        ya, yb, xa, xb = max(y, y0), min(y + h, y1), max(x, x0), min(x + w, x1)
        if ya < yb and xa < xb:
            oge[ya - y0:yb - y0, xa - x0:xb - x0] |= a[ya - y:yb - y, xa - x:xb - x]
    oge = cv2.dilate(oge, np.ones((dil, dil), np.uint8))
    m = oge == 0; m[:pay_kenar] = m[-pay_kenar:] = False; m[:, :pay_kenar] = m[:, -pay_kenar:] = False
    return (y0, y1, x0, x1), m


def a_olc(P, R, I):
    """siparis_kapi.py a ile ayni olcutler (ana_ort, ana_p999, kume_px, kume_esik, dis_p999); serbest bolge REF_ALFA'siz + varsa ref_alfa."""
    y0, y1, x0, x1 = I.kutu("ana"); P16, R16 = P.astype(np.int16), R.astype(np.int16)
    d = np.abs(P16[y0:y1, x0:x1] - R16[y0:y1, x0:x1]).max(2)
    am = I.z["ana"] > 127
    kal = float(np.median(cv2.distanceTransform(am.astype(np.uint8), cv2.DIST_L2, 5)[am])) * 2
    n_, _, st_, _ = cv2.connectedComponentsWithStats((d > 10).astype(np.uint8), 8)
    kume = int(st_[1:, cv2.CC_STAT_AREA].max()) if n_ > 1 else 0
    db = np.zeros((y1 - y0, x1 - x0), np.float32)
    for ch in range(3):                                               # ana kutusu + 3 sigma pay ile bulanik fark (kenar etkisi kapidakiyle ayni)
        pa = 8; ya, yb, xa, xb = max(0, y0 - pa), min(10800, y1 + pa), max(0, x0 - pa), min(7200, x1 + pa)
        g = np.abs(cv2.GaussianBlur((P16[ya:yb, xa:xb, ch] - R16[ya:yb, xa:xb, ch]).astype(np.float32), (0, 0), 2))
        db = np.maximum(db, g[y0 - ya:y0 - ya + (y1 - y0), x0 - xa:x0 - xa + (x1 - x0)])
    return dict(ana_ort=float(db.mean()), ana_p999=int(np.percentile(d, 99.9)), kume_px=kume, kume_esik=int(0.5 * kal * kal))


def serbest_maske(I):
    s = np.zeros((10800, 7200), bool)
    for ad in ("isim1", "isim2", "sonsuz", "kucuk1", "kucuk2", "tagline"):
        a, b_, c_, d_ = I.kutu(ad, 200); s[a:b_, c_:d_] = True
    if I.ref_alfa:
        zr = np.load(I.ref_alfa); Kr = {str(a): (int(x), int(y)) for (x, y), a in zip(zr["_konum"], zr["_ad"])}
        for ad in ("isim1", "isim2", "sonsuz", "kucuk1", "kucuk2", "tagline"):
            x, y = Kr[ad]; h, w = zr[ad].shape; s[max(0, y - 200):y + h + 200, max(0, x - 200):x + w + 200] = True
    return s


# ---------------------------------------------------------------- kusurlar
def k00(I, r):
    """Kontrol: kusursuz yeniden yazim (son q100 + teslim / onizleme ayni kodlama). Butun kapilar PASS beklenir."""
    I.son_yaz(I.son_oku()); M2, _ = I.donustur(); I.yeniden_kodla(M2, I.kaynak_oku())
    return {}


def jpeg_gidis(Q, kutu, pay=16):
    """son_yaz ile ayni kodlama (q100, 4:4:4) yalniz kutuyu kapsayan 8 px hizali kesitte: taban JPEG'de bloklar bagimsiz nicemlenir (DC farki
    kayipsiz), kesitin pikselleri tam goruntu kodlamasiyla ayni. Ayar olcumu yazimdan sonraki duruma esit olsun diye."""
    import io
    y0, y1, x0, x1 = kutu; ya, xa = max(0, (y0 - pay) // 8 * 8), max(0, (x0 - pay) // 8 * 8)
    yb, xb = min(Q.shape[0], -(-(y1 + pay) // 8) * 8), min(Q.shape[1], -(-(x1 + pay) // 8) * 8)
    b = io.BytesIO(); Image.fromarray(np.ascontiguousarray(Q[ya:yb, xa:xb])).save(b, "JPEG", quality=100, subsampling=0)
    Q2 = Q.copy(); Q2[ya:yb, xa:xb] = np.asarray(Image.open(b).convert("RGB")); return Q2


def a1(I, r):
    """ana_ort esigin hemen ustu (0.5 < ana_ort <= 0.56): ana kutusu zemininde duzgun +6 (ust satirdan baslayan bant, yukseklik ikili arama;
    JPEG yolunda her adim yazimla ayni JPEG gidis-donusunden sonra olculur; PNG yolunda (HALKA_DUZELT=1) PNG kayipsiz, dogrudan)."""
    P = I.a_oku(); R = I.ref_oku() if I.ref else P.copy()
    gidis = (lambda Q, k: Q) if I.a_png else jpeg_gidis
    (y0, y1, x0, x1), m = zemin_bolge(I)
    t = a_olc(P, R, I)                                                  # inceleme 2. tur ORTA 2: kusursuz taban a'yi zaten gecmeli
    if not (t["ana_ort"] <= 0.5 and t["ana_p999"] <= 10 and t["kume_px"] <= t["kume_esik"]):
        raise SystemExit(f"kusur a1: kusursuz taban kapi a'yi gecmiyor (ana_ort {t['ana_ort']:.3f}); kusur uygulanmadi")
    def yap(n):
        Q = P.copy(); mm = m.copy(); mm[n:] = False
        blok = Q[y0:y1, x0:x1].astype(np.int16); blok[mm] += 6; Q[y0:y1, x0:x1] = np.clip(blok, 0, 255).astype(np.uint8); return Q
    lo, hi = 0, y1 - y0
    for _ in range(16):
        n = (lo + hi) // 2; o = a_olc(gidis(yap(n), (y0, y1, x0, x1)), R, I)
        if o["ana_ort"] < 0.525:
            lo = n + 1
        else:
            hi = n
    if hi == 0:                                                         # inceleme ORTA 9: taban zaten esik ustu -> kusur 0 satir olurdu
        raise SystemExit("kusur a1: taban ana_ort zaten >= 0.525 (kusursuz koşu a FAIL); kusur uygulanmadi")
    Q = yap(hi); I.a_yaz(Q); o = a_olc(I.a_oku(), R, I)
    if o["ana_p999"] > 10 or o["kume_px"] > o["kume_esik"]:            # inceleme ORTA 2: A1 yalniz ana_ort asmali (YALNIZ_KONTROL yolu)
        raise SystemExit(f"kusur a1: ana_ort disi a olcutu de asildi (ana_p999 {o['ana_p999']}, kume {o['kume_px']}/{o['kume_esik']})")
    return dict(satir=hi, ana_ort=round(o["ana_ort"], 3), ana_p999=o["ana_p999"], kume_px=o["kume_px"], kaynak="png" if I.a_png else "jpeg")


def yk3(I, r):
    """No Names eksi ornegi: A1 (yalniz ana_ort) + G3 (kayit halka 0.1001): a disinda bir kapi da FAIL -> YALNIZ_KONTROL YOK."""
    o = a1(I, r); g3(I, r); return o


def a2(I, r):
    """yerel kume esigin hemen ustu: ana zemininde fark 16 kare yama, alan = kume_esik x 1.05."""
    P = I.a_oku(); R = I.ref_oku() if I.ref else P.copy()
    (y0, y1, x0, x1), m = zemin_bolge(I)
    o = a_olc(P, R, I); hedef = int(o["kume_esik"] * 1.05) + 1; k = int(np.ceil(np.sqrt(hedef)))
    yy, xx = _kare_yer(m, k)
    Q = P.copy(); blok = R[y0 + yy:y0 + yy + k, x0 + xx:x0 + xx + k].astype(np.int16) + 16
    w_ = int(np.ceil(hedef / k)); Q[y0 + yy:y0 + yy + w_, x0 + xx:x0 + xx + k] = np.clip(blok[:w_], 0, 255).astype(np.uint8)
    I.a_yaz(Q); o2 = a_olc(I.a_oku(), R, I)
    return dict(kume_esik=o["kume_esik"], kume_px=o2["kume_px"], ana_ort=round(o2["ana_ort"], 3))


def _kare_yer(m, k):
    """m icinde kxk tamamen zemin olan ilk yer (merkeze yakin)."""
    ii = cv2.integral(m.astype(np.uint8))
    s = ii[k:, k:] - ii[:-k, k:] - ii[k:, :-k] + ii[:-k, :-k]
    yy, xx = np.nonzero(s == k * k)
    if not len(yy):
        raise SystemExit("kusur: zeminde yer yok")
    cy, cx = m.shape[0] / 2, m.shape[1] / 2; i = int(np.argmin((yy - cy) ** 2 + (xx - cx) ** 2))
    return int(yy[i]), int(xx[i])


def a3(I, r):
    """dis_p999 esigin hemen ustu: ana kutusu ve serbest bolge DISINDA, ogesiz zeminde fark 12 bloklar, dis piksellerinin %0.12'si."""
    P = I.a_oku(); R = I.ref_oku() if I.ref else P.copy()
    s = serbest_maske(I); y0, y1, x0, x1 = I.kutu("ana"); s[y0:y1, x0:x1] = True
    dis_n = int((~serbest_maske(I)).sum()); hedef = int(dis_n * 0.0012) + 1
    oge = np.zeros((10800, 7200), np.uint8)
    for ad in I.K:
        if ad.startswith("_"):
            continue
        x, y = I.K[ad]; a = (I.z[ad] > 0).astype(np.uint8); oge[y:y + a.shape[0], x:x + a.shape[1]] |= a
    uygun = (~s) & (cv2.dilate(oge, np.ones((121, 121), np.uint8)) == 0)
    uygun[:40] = uygun[-40:] = False; uygun[:, :40] = uygun[:, -40:] = False
    Q = P.copy(); kalan = hedef; k = 200
    ii = cv2.integral(uygun.astype(np.uint8)); s_ = ii[k:, k:] - ii[:-k, k:] - ii[k:, :-k] + ii[:-k, :-k]
    yy, xx = np.nonzero(s_[::k, ::k] == k * k); dolu = []
    for y_, x_ in zip(yy * k, xx * k):
        if kalan <= 0:
            break
        n = min(kalan, k * k); h_ = int(np.ceil(n / k))
        Q[y_:y_ + h_, x_:x_ + k] = np.clip(R[y_:y_ + h_, x_:x_ + k].astype(np.int16) + 12, 0, 255).astype(np.uint8); kalan -= h_ * k; dolu.append((int(y_), int(x_)))
    if kalan > 0:
        raise SystemExit("kusur a3: yer yetmedi")
    I.a_yaz(Q)
    return dict(dis_piksel=dis_n, kusurlu_piksel=hedef, blok=len(dolu))


def a4(I, r):
    """Bilinen FAIL: ana sembol uzerinde 160x160 parlak leke (+45)."""
    P = I.a_oku(); x, y = I.K["ana"]; a = I.z["ana"]; ys, xs = np.nonzero(a > 242)
    i = len(ys) // 2; cy, cx = y + int(ys[i]), x + int(xs[i])
    blok = P[cy - 80:cy + 80, cx - 80:cx + 80].astype(np.int16) + 45; P[cy - 80:cy + 80, cx - 80:cx + 80] = np.clip(blok, 0, 255).astype(np.uint8)
    I.a_yaz(P); return dict(merkez=[cx, cy])


def a5(I, r):
    """Bilinen FAIL (HALKA_DUZELT=1 kapi a kodlayici kontrolu): YALNIZ son JPEG'de (kodlama SONRASI) ana zemininde 96x96 +16 yama; kodlama
    oncesi PNG degismez -> kapi a PNG olcutleri PASS, kodlayici kontrolu (karo ortalamasi, kume) FAIL."""
    if not I.a_png:
        raise SystemExit("kusur a5: kodlama oncesi PNG yok (HALKA_DUZELT=1 yolu gerekir); kusur uygulanmadi")
    P = I.son_oku(); (y0, y1, x0, x1), m = zemin_bolge(I); k = 96; yy, xx = _kare_yer(m, k)
    blok = P[y0 + yy:y0 + yy + k, x0 + xx:x0 + xx + k].astype(np.int16) + 16
    P[y0 + yy:y0 + yy + k, x0 + xx:x0 + xx + k] = np.clip(blok, 0, 255).astype(np.uint8)
    I.son_yaz(P, kodlama_sonrasi=True); return dict(yama=[int(x0 + xx), int(y0 + yy), k])


def _b(ad, hedef):
    def f(I, r):
        de00 = de00_yukle(); Q, d = renk_kaydir(I.son_oku(), I, ad, hedef, de00); I.son_yaz(Q)
        return dict(oge=ad, dE00_hedef=hedef, dE00_yazim_oncesi=d)
    return f


def c1(I, r):
    """kucuk1 / kucuk2 alfa ve konum takasi (kayit): kucuk1 ikinci burcun sembolu."""
    ad = [str(a) for a in I.z["_ad"]]; i1, i2 = ad.index("kucuk1"), ad.index("kucuk2")
    I.z["kucuk1"], I.z["kucuk2"] = I.z["kucuk2"].copy(), I.z["kucuk1"].copy()
    kon = I.z["_konum"].copy(); kon[[i1, i2]] = kon[[i2, i1]]; I.z["_konum"] = kon; I.npz_yaz(); return {}


def c2(I, r):
    """kucuk1 merkezi isim1 merkezinden TAM 60 px uzak (kapi < 60 ister; sinir). Murekkep yerinde kalir: alfa bir yandan bos sutunla
    genisletilir (kirp sembolu degistirmez, b ayni pikselleri okur), konum ayni oranda kaydirilir."""
    ad = [str(a) for a in I.z["_ad"]]; i = ad.index("kucuk1")
    x_i1 = I.K["isim1"][0] + I.z["isim1"].shape[1] / 2; x, y = I.K["kucuk1"]; w = I.z["kucuk1"].shape[1]; x_k1 = x + w / 2
    hedef = x_i1 + (60 if x_k1 >= x_i1 else -60); fark = hedef - x_k1          # merkez kaymasi = p / 2
    p = int(round(abs(fark) * 2)); a = I.z["kucuk1"]
    if fark > 0:
        I.z["kucuk1"] = np.pad(a, ((0, 0), (0, p)))
    else:
        I.z["kucuk1"] = np.pad(a, ((0, 0), (p, 0))); kon = I.z["_konum"].copy(); kon[i][0] -= p; I.z["_konum"] = kon
    I.npz_yaz(); I.K = {str(a_): (int(x_), int(y_)) for (x_, y_), a_ in zip(I.z["_konum"], I.z["_ad"])}
    x_k1b = I.K["kucuk1"][0] + I.z["kucuk1"].shape[1] / 2
    return dict(uzaklik=round(abs(x_k1b - x_i1), 2))


def c3(I, r):
    """isim1 / isim2 KONUM takasi (kayit; alfalar yerinde): isim1 sagda."""
    ad = [str(a) for a in I.z["_ad"]]; i1, i2 = ad.index("isim1"), ad.index("isim2")
    kon = I.z["_konum"].copy(); kon[[i1, i2]] = kon[[i2, i1]]; I.z["_konum"] = kon; I.npz_yaz(); return {}


def _d_fonk(I):
    """siparis_kapi.py d blogundaki kirp / ciz / iou / en_iyi (kaynaktan; ayni font)."""
    src = open(B + "siparis_kapi.py").read()
    ns = dict(np=np, cv2=cv2, Image=Image, z=I.z, FONT=os.environ.get("FONT_KOK", "/home/claude/motor_klon/motor/font/"))
    from PIL import ImageDraw, ImageFont
    ns.update(ImageDraw=ImageDraw, ImageFont=ImageFont)
    exec(src[src.index("def kirp(a):"):src.index("def benzer(")], ns)
    exec(src[src.index("def ciz("):src.index("d = {}")], ns)
    return ns


def d1(I, r):
    """isim1 alfasinin IC pikselleri (kenardan > 2 px, sinir kutusu degismez) merkez sutundan baslayarak silinir: IoU esigin hemen alti
    (0.975 <= IoU < 0.985); silinen piksel sayisi ikili arama, her adim kapinin en_iyi / iou fonksiyonuyla."""
    ns = _d_fonk(I); a0 = I.z["isim1"].copy(); isim = I.s["isim1"].upper()
    ic = cv2.distanceTransform((a0 > 127).astype(np.uint8), cv2.DIST_L2, 5) > 2
    ys, xs = np.nonzero(ic); xm = (xs.min() + xs.max()) / 2; sira = np.argsort(np.abs(xs - xm), kind="stable")
    def yap(k):
        a = a0.copy(); a[ys[sira[:k]], xs[sira[:k]]] = 0; return a
    def olc(a):
        ns["z"] = dict(I.z, isim1=a); v, _ = ns["en_iyi"]("isim1", isim, "Cinzel.ttf", 500, 405); return v
    lo, hi = 0, len(ys)
    for _ in range(20):
        k = (lo + hi) // 2
        if olc(yap(k)) >= 0.98:
            lo = k + 1
        else:
            hi = k
    a = yap(hi); v = olc(a); I.z["isim1"] = a; I.npz_yaz()
    return dict(iou=round(float(v), 4), silinen_px=int(hi), iou_once=round(float(olc(a0)), 4))


def d2(I, r):
    """tagline alfasinin ortasindan bir harf genisliginde dikey serit silinir (kayit)."""
    a = I.z["tagline"].copy(); ys, xs = np.nonzero(a > 127); xm = (xs.min() + xs.max()) // 2; a[:, xm - 60:xm + 60] = 0
    I.z["tagline"] = a; I.npz_yaz(); return {}


def d3(I, r):
    """isim2 alfasi baska metinle (son harf degisik) ayni punto ve yerde cizilir (kayit)."""
    ns = _d_fonk(I); isim = I.s["isim2"].upper(); baska = isim[:-1] + ("C" if isim[-1] != "C" else "D")
    v, p = ns["en_iyi"]("isim2", isim, "Cinzel.ttf", 500, 405); b = ns["ciz"](baska, "Cinzel.ttf", 500, p)
    a = np.zeros_like(I.z["isim2"]); ys, xs = np.nonzero(I.z["isim2"] > 127); y0, x0 = ys.min(), xs.min()
    h, w = min(b.shape[0], a.shape[0] - y0), min(b.shape[1], a.shape[1] - x0); a[y0:y0 + h, x0:x0 + w] = b[:h, :w]
    I.z["isim2"] = a; I.npz_yaz(); return dict(punto=p)


def _e_olc(P, I, ad_):
    y0, y1, x0, x1 = I.kutu("ana"); Pf = P.astype(np.float32).mean(2)
    zem = cv2.dilate((I.z["ana"] > 0).astype(np.uint8), np.ones((41, 41), np.uint8)) == 0
    ic, dis_, yon = {"ust": (y0, y0 - 1, 1), "alt": (y1 - 1, y1, -1), "sol": (x0, x0 - 1, 1), "sag": (x1 - 1, x1, -1)}[ad_]
    if ad_ in ("ust", "alt"):
        m = zem[0 if ad_ == "ust" else -1, :]
        return float(np.abs(Pf[ic, x0:x1] - Pf[dis_, x0:x1])[m].mean()), float(np.abs(Pf[ic + 5 * yon, x0:x1] - Pf[dis_ + 5 * yon, x0:x1])[m].mean())
    m = zem[:, 0 if ad_ == "sol" else -1]
    return float(np.abs(Pf[y0:y1, ic] - Pf[y0:y1, dis_])[m].mean()), float(np.abs(Pf[y0:y1, ic + 5 * yon] - Pf[y0:y1, dis_ + 5 * yon])[m].mean())


def _e_bant(P, I, ad_, delta, oran=1.0, kalinlik=24):
    """ana kutusunun ad_ kenarinda, kutu ICINDE kalinlik px bant: zemin sutun / satirlarinin `oran`'ina +delta."""
    y0, y1, x0, x1 = I.kutu("ana"); Q = P.astype(np.int16).copy()
    zem = cv2.dilate((I.z["ana"] > 0).astype(np.uint8), np.ones((41, 41), np.uint8)) == 0
    if ad_ in ("ust", "alt"):
        m = zem[0 if ad_ == "ust" else -1, :].copy(); idx = np.nonzero(m)[0]; m[idx[int(len(idx) * oran):]] = False
        ys = slice(y0, y0 + kalinlik) if ad_ == "ust" else slice(y1 - kalinlik, y1)
        Q[ys, x0:x1][:, m] += delta
    else:
        m = zem[:, 0 if ad_ == "sol" else -1].copy(); idx = np.nonzero(m)[0]; m[idx[int(len(idx) * oran):]] = False
        xs = slice(x0, x0 + kalinlik) if ad_ == "sol" else slice(x1 - kalinlik, x1)
        Q[y0:y1, xs][m, :] += delta
    return np.clip(Q, 0, 255).astype(np.uint8)


def e1(I, r):
    """ust kenar basamagi esigin hemen ustu: adim = komsu x 1.5 + 0.6 + ~0.1 (delta 3, sutun orani ikili arama, yazimdan sonra olculur)."""
    P = I.son_oku(); lo, hi = 0.0, 1.0
    for _ in range(14):
        f = (lo + hi) / 2; adim, komsu = _e_olc(_e_bant(P, I, "ust", 3, f), I, "ust")
        if adim <= komsu * 1.5 + 0.7:
            lo = f
        else:
            hi = f
    I.son_yaz(_e_bant(P, I, "ust", 3, hi)); adim, komsu = _e_olc(I.son_oku(), I, "ust")
    return dict(oran=round(hi, 4), adim=round(adim, 3), esik=round(komsu * 1.5 + 0.6, 3))


def e2(I, r):
    I.son_yaz(_e_bant(I.son_oku(), I, "sol", 4)); return {}


def e3(I, r):
    P = I.son_oku()
    for k in ("ust", "alt", "sol", "sag"):
        P = _e_bant(P, I, k, 5)                                       # 8 -> 5: PNG yolunda +8 bant kapi a ana_p999 da asiyordu (b-tam 4 Ara)
    I.son_yaz(P); return {}


def _amp(I):
    kon = (I.s.get("amp") or {}).get("konum") or []
    if not kon:
        raise SystemExit("kusur: & yok (senaryo C06 gerekir)")
    return kon[0]


def f1(I, r):
    """& silinir: & kutusu, kutunun cevresindeki zeminin ortancasiyla doldurulur."""
    x, y, h, w = _amp(I); P = I.son_oku(); pa = 30
    cerc = np.concatenate([P[y - pa:y, x:x + w].reshape(-1, 3), P[y + h:y + h + pa, x:x + w].reshape(-1, 3)])
    P[y:y + h, x:x + w] = np.median(cerc, 0).astype(np.uint8); I.son_yaz(P); return {}


def f2(I, r):
    """& uzerinde leke: & ic bolgesinde L +12 kume, alan = leke_esik x 1.05 (sinir)."""
    x, y, h, w = _amp(I); P = I.son_oku()
    AA = np.asarray(Image.open(B + "amp/AMP_ALFA.png")).astype(np.float32) / 65535
    a8 = (cv2.resize(AA, (w, h), interpolation=cv2.INTER_AREA) * 255).astype(np.uint8); m = a8 > 127
    icm = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) > 3
    kal = float(np.median(cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5)[m])) * 2; esik = int(0.5 * kal * kal)
    hedef = int(esik * 1.05) + 1
    ys, xs = np.nonzero(icm); cy, cx = int(np.median(ys)), int(np.median(xs))
    d = cv2.distanceTransform((~((np.arange(h)[:, None] == cy) & (np.arange(w)[None] == cx))).astype(np.uint8), cv2.DIST_L2, 5)
    sira = np.argsort(np.where(icm, d, 1e9).ravel())[:hedef]; sec = np.zeros(h * w, bool); sec[sira] = True; sec = sec.reshape(h, w)
    blok = P[y:y + h, x:x + w].astype(np.float32) / 255; L = cv2.cvtColor(blok, cv2.COLOR_RGB2Lab); L[..., 0] += 12 * sec
    P[y:y + h, x:x + w] = np.clip(np.rint(cv2.cvtColor(L, cv2.COLOR_Lab2RGB) * 255), 0, 255).astype(np.uint8)
    I.son_yaz(P); return dict(leke_esik=esik, leke_px=int(sec.sum()))


def f3(I, r):
    """& rengi: & ic pikselleri b* kaydirma, dE00 (ana ile) = 1.05 (sinir)."""
    x, y, h, w = _amp(I); de00 = de00_yukle()
    AA = np.asarray(Image.open(B + "amp/AMP_ALFA.png")).astype(np.float32) / 65535
    a8 = (cv2.resize(AA, (w, h), interpolation=cv2.INTER_AREA) * 255).astype(np.uint8)
    Q, d = renk_kaydir(I.son_oku(), I, None, 1.05, de00, sabit_maske=(a8 > 242), kutu=(y, y + h, x, x + w))
    I.son_yaz(Q); return dict(dE00_yazim_oncesi=d)


def g1(I, r):
    """teslim JFIF dpi 299 (yerinde, piksel ayni; sinir: 300 ister)."""
    sys.path.insert(0, B); import teslim_jpg
    teslim_jpg.dpi_yaz(str(I.teslim), 299); return {}


def g2(I, r):
    """teslim dosyasi TAM sinir bayt (EOI sonrasi sifir dolgu; kapi 'kucuktur' ister; sinir)."""
    sinir = 100_000_000 if os.environ.get("TESLIM_TUR") == "baski" else 20_000_000
    n = I.teslim.stat().st_size
    if n >= sinir:
        raise SystemExit("kusur g2: dosya zaten sinirda")
    with open(I.teslim, "ab") as f:
        f.write(b"\0" * (sinir - n))
    return dict(bayt=sinir)


def g3(I, r):
    """kayit: teslim halka 0.1001 (esik 0.10; sinir)."""
    I.s["renk"]["teslim"]["halka"] = 0.1001; I.siparis_yaz(); return {}


def g4(I, r):
    """teslim 4:2:0 ornekleme ile yeniden kodlanir (q100 Pillow; 4:4:4 ister)."""
    sys.path.insert(0, B); import teslim_jpg
    Image.open(I.teslim).convert("RGB").save(I.teslim, quality=100, subsampling=2); teslim_jpg.dpi_yaz(str(I.teslim)); return {}


def h1(I, r):
    I.s["renk"]["teslim"]["h"]["PASS"] = False; I.siparis_yaz(); return {}


def _h_olcum(I, bosluk):
    """uretimin h olcumu (olcu.donustur) ust kenara `bosluk` px (7200 tuval olcegi) uzakta 40x40 ek oge ile yeniden kosar; h kaydi guncellenir."""
    sys.path.insert(0, B); import olcu
    _, b = I.donustur()
    if str(b.get("yontem", "")).startswith("B"):
        s_ = b["olcek"]; y_ = int(np.floor((bosluk - 0.5) / s_))
        while round(y_ * s_) < bosluk:
            y_ += 1
        while y_ > 0 and round((y_ - 1) * s_) >= bosluk:
            y_ -= 1
    else:
        y_ = bosluk + int((b.get("pencere_y") or [0])[0])
    ek = np.zeros((10800, 7200), np.uint8); ek[y_:y_ + 40, 3580:3620] = 1
    _, b2 = I.donustur(M_ek=ek); b2.pop("_kutu", None)
    if b2["bosluk_7200"]["ust"] != bosluk:
        raise SystemExit(f"kusur h: ust bosluk {b2['bosluk_7200']['ust']} != {bosluk}")
    I.s["renk"]["teslim"]["h"] = b2["h"]; I.s["renk"]["teslim"]["bosluk_7200"] = b2["bosluk_7200"]; I.siparis_yaz()
    return dict(h=b2["h"], bosluk_7200=b2["bosluk_7200"], esik=olcu.BOSLUK, ek_oge_y=y_)


def h2(I, r):
    """olcum, sinir: ek oge sol kenardan 299 px (7200 tuval; esik BOSLUK 300)."""
    sys.path.insert(0, B); import olcu
    return _h_olcum(I, olcu.BOSLUK - 1)


def h3(I, r):
    return _h_olcum(I, 100)


def i1(I, r):
    I.s["renk"]["teslim"]["dikis"]["PASS"] = False; I.siparis_yaz(); return {}


def _i_olcum(I, sinir):
    """teslim kaynaginda sol dikis cizgisinde basamak; uretimin olcu.kapi_dikis'i yeniden kosar, dikis kaydi guncellenir, teslim yeniden kodlanir."""
    sys.path.insert(0, B); import olcu
    M2, b = I.donustur()
    if not str(b.get("yontem", "")).startswith("B") or not b.get("yan_serit_px"):
        raise SystemExit("kusur i: olcude yan serit yok (B yontemi gerekir, or. 11x14)")
    F = I.kaynak_oku(); w = b["hedef_px"][0]; f = w / 7200; ox = b["yan_serit_px"][0]; xc = int(round(ox * f))
    satir = ~M2[:, max(0, xc - 40):xc + 40].astype(bool).any(1)
    def yap(dl):
        G = F.copy(); G[satir, :xc] += dl; return np.clip(G, 0, 255)
    def olc(G):
        return olcu.kapi_dikis(G, M2, b)
    if sinir:
        lo, hi = 0.0, 6.0
        for _ in range(16):
            dl = (lo + hi) / 2; o = olc(yap(dl))["sol"]
            if o["sapma"] <= 1.5 * o["referans"] + 0.6 + 0.05:
                lo = dl
            else:
                hi = dl
        dl = hi
    else:
        dl = 6.0
    for _ in range(6):                                                  # kodlama sonrasi olcum esigi gecmeli (sinir: hemen ustu)
        G = yap(dl); I.yeniden_kodla(M2, G)
        Y = np.asarray(Image.open(I.teslim).convert("RGB")).astype(np.float32); dk = olc(Y)
        if not sinir or not dk["sol"]["PASS"]:
            break
        dl *= 1.03
    I.s["renk"]["teslim"]["dikis"] = dict(dk, serit=I.s["renk"]["teslim"]["dikis"].get("serit", dict(uygulanmaz=True, PASS=True))); I.siparis_yaz()
    return dict(delta=round(dl, 3), dikis_sol=dk["sol"])


def i2(I, r):
    return _i_olcum(I, True)


def i3(I, r):
    return _i_olcum(I, False)


# --- teslim kaynagi (kesit / kirmizi / halka)
def _gold(F):
    return (F[..., 0] - F[..., 2]) > 60


def _bantlar(F):
    """kesit_olcum.bantlar ile ayni murekkep bantlari (teslim kaynagi)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent)); import kesit_olcum as KO
    return KO.bantlar(_gold(F))


def _kumeler(F, y0, y1):
    """bant satirlarinda altin murekkebin yatay kumeleri (bosluk >= W/50 ayirir): [(x0, x1)]."""
    W = F.shape[1]; pr = _gold(F[y0:y1]).sum(0) > 0; xs = np.nonzero(pr)[0]; out = []
    if not len(xs):
        return out
    bas = xs[0]; on = xs[0]
    for x in xs[1:]:
        if x - on > W // 50:
            out.append((int(bas), int(on) + 1)); bas = x
        on = x
    out.append((int(bas), int(on) + 1)); return out


def _bant_sec(F, sira):
    """sira: 0 ana, 1 kucuk sembol satiri, 2 isim satiri, 3 mesaj (kesit_olcum beklenen sira)."""
    bt = _bantlar(F)
    if len(bt) < 4:
        raise SystemExit("kusur: 4 bant bulunamadi")
    return bt[sira]


def _teslim_kusur(I, fn):
    M2, _ = I.donustur(); F = I.kaynak_oku(); G = fn(F, M2); I.yeniden_kodla(M2, G)


def _zemin_doldur(F, y0, y1, x0, x1):
    """kutuyu ayni satirlarin kutu disi (sol / sag 60 px) ortancasiyla doldur."""
    sol = F[y0:y1, max(0, x0 - 60):x0]; sag = F[y0:y1, x1:x1 + 60]
    ref = np.concatenate([sol, sag], 1); F[y0:y1, x0:x1] = np.median(ref, 1, keepdims=True)


def _en_buyuk_kume(F, b):
    ks = _kumeler(F, b[0], b[1]); m = _gold(F[b[0]:b[1]])
    return max(ks, key=lambda k: int(m[:, k[0]:k[1]].sum()))


def _tasi(F, G, y0, y1, x0, x1, dx):
    """[y0:y1, x0:x1] murekkebini dx kaydir; eski yer ayni satirlarin zemin ortancasiyla doldurulur."""
    blok = F[y0:y1, x0:x1].copy(); _zemin_doldur(G, y0, y1, x0, x1)
    nx0 = max(0, x0 + dx); nx1 = min(G.shape[1], x1 + dx); G[y0:y1, nx0:nx1] = blok[:, nx0 - (x0 + dx):nx0 - (x0 + dx) + (nx1 - nx0)]


def k1(I, r):
    """mesaj MUREKKEBI (en buyuk kume) yatay kaydirilir: murekkep merkezi 0.16 W saga (kesit esigi 0.15 W). Kesit olcusu bant sinir
    kutusundan (kesit_olcum.py:278); ayni satirdaki baska oge / leke olcuyu sabitleyebilir: olcumle yazilir."""
    def fn(F, M2):
        b = _bant_sec(F, 3); W = F.shape[1]; xa, xb = _en_buyuk_kume(F, b)
        dx = int(round(W / 2 + 0.16 * W - (xa + xb) / 2)); G = F.copy(); _tasi(F, G, b[0] - 20, b[1] + 20, xa - 10, xb + 10, dx)
        ya, yb = _en_buyuk_kume(G, b); out.update(murekkep_merkez_sapma_W=round(abs((ya + yb) / 2 - W / 2) / W, 3), kayma_px=dx); return G
    out = {}; _teslim_kusur(I, fn); return out


def k4(I, r):
    """kucuk2 sembolunun murekkep merkezi W/2'nin 1 px soluna (kesit: kk[-1] merkezi > W/2 ister; sinir)."""
    out = {}
    def fn(F, M2):
        b = _bant_sec(F, 1); W = F.shape[1]; ks = _kumeler(F, b[0], b[1]); xa, xb = ks[-1]
        dx = int(round((W / 2 - 1) - (xa + xb) / 2)); G = F.copy(); _tasi(F, G, b[0] - 20, b[1] + 20, xa - 10, xb + 10, dx)
        k2 = _kumeler(G, b[0], b[1]); out.update(kucuk2_merkez=(k2[-1][0] + k2[-1][1]) / 2, yarim_W=W / 2); return G
    _teslim_kusur(I, fn); return out


def _sil(sira, hangi):
    def f(I, r):
        def fn(F, M2):
            b = _bant_sec(F, sira); ks = _kumeler(F, b[0], b[1]); x0, x1 = ks[hangi]; G = F.copy()
            _zemin_doldur(G, b[0] - 30, b[1] + 30, x0 - 20, x1 + 20); return G
        _teslim_kusur(I, fn); return {}
    return f


def _takas(sira, baska=False):
    def f(I, r):
        def fn(F, M2):
            b = _bant_sec(F, sira); ks = _kumeler(F, b[0], b[1])
            (a0, a1), (c0, c1) = ks[0], ks[-1]; w = max(a1 - a0, c1 - c0) + 40; y0, y1 = b[0] - 20, b[1] + 20
            ma, mc = (a0 + a1) // 2, (c0 + c1) // 2; G = F.copy()
            A = F[y0:y1, ma - w // 2:ma - w // 2 + w].copy(); C = F[y0:y1, mc - w // 2:mc - w // 2 + w].copy()
            if baska:                                                  # isim2 yerine isim1'in murekkebi: ayni metin iki kez
                G[y0:y1, mc - w // 2:mc - w // 2 + w] = A
            else:
                G[y0:y1, ma - w // 2:ma - w // 2 + w] = C; G[y0:y1, mc - w // 2:mc - w // 2 + w] = A
            out.update(sol=[int(a0), int(a1)], sag=[int(c0), int(c1)], kume=len(ks), degisen_px=int((np.abs(G - F) > 8).any(2).sum())); return G
        out = {}; _teslim_kusur(I, fn); return out
    return f


def _kirmizi(noktalar, renk):
    def f(I, r):
        def fn(F, M2):
            G = F.copy(); H, W = G.shape[:2]
            for (x, y) in noktalar(W, H):
                G[y, x] = renk
            return G
        _teslim_kusur(I, fn); return {}
    return f


def _halka_desen(H, W, cx, cy, genlik, dalga=40.0):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); rr = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    return (genlik * np.sin(2 * np.pi * rr / dalga)).astype(np.float32)


def _halka_merkez(I, W):
    sys.path.insert(0, str(Path(__file__).resolve().parent)); import zemin_duzelt as Z
    cx, cy, _ = Z.merkez(I.olcu); k = W / Z.OLCU[I.olcu][0]; return cx * k, cy * k


def _halka_olc(I, tur):
    sys.path.insert(0, str(Path(__file__).resolve().parent)); import halka_kapi as HK, tempfile
    yol, kyn = (I.teslim, I.k_teslim) if tur == "baski" else (I.oni, I.k_oni)
    with tempfile.TemporaryDirectory() as t:
        o = HK.kapi(str(yol), I.olcu, t, tur, kaynak=str(kyn))
    return o


def hl_kodlama(tur, sinir):
    """kodlamanin ekledigi halka: kaynak F, kodlanan F + halka deseni (yalniz zemin; tur=baski teslim, tur=onizleme onizleme).
    sinir: kodlama_bant = esik x (1, 1.06] (genlik ikili arama, her adimda gercek halka_kapi olcumu)."""
    def f(I, r):
        M2, _ = I.donustur(); F = I.kaynak_oku(); H, W = F.shape[:2]; cx, cy = _halka_merkez(I, W); bg = (M2 == 0).astype(np.float32)
        D = _halka_desen(H, W, cx, cy, 1.0)[..., None] * bg[..., None]
        def kos(g):
            G = np.clip(F + g * D, 0, 255)
            if tur == "baski":
                I.yeniden_kodla(M2, F, et=G, ko=F, eo=F)
            else:
                I.yeniden_kodla(M2, F, et=F, ko=F, eo=G)
            return _halka_olc(I, tur)
        if not sinir:
            o = kos(3.0); return dict(kodlama_bant=o.get("kodlama_bant"), esik=o.get("kodlama_esik"))
        esik = kos(0.0)["kodlama_esik"]; lo, hi = 0.0, 4.0
        for _ in range(8):
            g = (lo + hi) / 2; o = kos(g)
            if (o.get("kodlama_bant") or 0) <= esik * 1.03:
                lo = g
            else:
                hi = g
        o = kos(hi); return dict(genlik=round(hi, 4), kodlama_bant=o.get("kodlama_bant"), esik=esik)
    return f


def hl2(I, r):
    """Bilinen FAIL: teslim Pillow q97 standart tablolarla (4:4:4) kodlanir (halka_kapi yorumu: q97 0.030-0.048)."""
    sys.path.insert(0, B); import teslim_jpg
    M2, _ = I.donustur(); F = I.kaynak_oku(); I.yeniden_kodla(M2, F)
    Image.fromarray(np.clip(np.rint(F), 0, 255).astype(np.uint8)).save(I.teslim, quality=97, subsampling=0); teslim_jpg.dpi_yaz(str(I.teslim))
    return {}


def hl3(I, r):
    """kaynakta halka (kodlama oncesi): mutlak bant tavani (0.10) asilir; kodlama farki yok."""
    M2, _ = I.donustur(); F = I.kaynak_oku(); H, W = F.shape[:2]; cx, cy = _halka_merkez(I, W); bg = (M2 == 0).astype(np.float32)
    G = np.clip(F + _halka_desen(H, W, cx, cy, 3.0)[..., None] * bg[..., None], 0, 255); I.yeniden_kodla(M2, G, ko=F)
    o = _halka_olc(I, "baski"); return dict(halka_bant=o.get("halka_bant"), tavan=o.get("tavan"))


KUSURLAR = {
    "K00": k00,
    "A1": a1, "A2": a2, "A3": a3, "A4": a4, "A5": a5,
    "B1": _b("kucuk1", 1.05), "B2": _b("isim1", 3.0), "B3": _b("sonsuz", 3.0),
    "C1": c1, "C2": c2, "C3": c3,
    "D1": d1, "D2": d2, "D3": d3,
    "E1": e1, "E2": e2, "E3": e3,
    "F1": f1, "F2": f2, "F3": f3,
    "G1": g1, "G2": g2, "G3": g3, "G4": g4,
    "H1": h1, "H2": h2, "H3": h3,
    "I1": i1, "I2": i2, "I3": i3,
    "K1": k1, "K2": _sil(2, -1), "K3": _sil(1, 0), "K4": k4,
    "TC1": _takas(2), "TC2": _takas(1), "TC3": _takas(2, baska=True),
    "R1": _kirmizi(lambda W, H: [(3, H // 2)], (104, 40, 40)),
    "R2": _kirmizi(lambda W, H: [(W - 4 + dx, H // 3 + dy) for dx in range(3) for dy in range(2)], (220, 30, 30)),
    "R3": _kirmizi(lambda W, H: [(W // 2 + 400, H // 2 + 900), (W // 2 + 401, H // 2 + 900), (W // 2 + 400, H // 2 + 901)], (170, 40, 38)),
    "HL1": hl_kodlama("baski", True), "HL2": hl2, "HL3": hl3, "HL4": hl_kodlama("onizleme", True),
    "YK1": a1, "YK2": a2, "YK3": yk3,
}


def main(a):
    if len(a) < 2:
        print(__doc__, file=sys.stderr); return 1
    d, kimlik = a[0], a[1]
    ref = a[a.index("--ref") + 1] if "--ref" in a else None
    ref_alfa = a[a.index("--ref-alfa") + 1] if "--ref-alfa" in a else None
    h = mod_kapisi()
    if h:
        print(f"::error::kusur_uygula: {h}", file=sys.stderr); return 1
    if not KIMLIK.match(kimlik or "") or kimlik not in KUSURLAR:
        print(f"::error::kusur_uygula: kimlik gecersiz {kimlik!r}", file=sys.stderr); return 1
    kat = katalog()
    if kimlik not in kat:
        print(f"::error::kusur_uygula: {kimlik} katalogda yok", file=sys.stderr); return 1
    I = Is(d, ref, ref_alfa)
    g = kat[kimlik].get("gerekli") or {}
    if g.get("tagline_amp") and "&" not in I.s.get("tagline", ""):
        print(f"::error::kusur_uygula: {kimlik} & iceren mesaj ister (senaryo C06)", file=sys.stderr); return 1
    if g.get("teslim_tur") and os.environ.get("TESLIM_TUR") != g["teslim_tur"]:
        print(f"::error::kusur_uygula: {kimlik} TESLIM_TUR={g['teslim_tur']} ister", file=sys.stderr); return 1
    if g.get("no_names") and I.s.get("isim1") != I.b1:
        print(f"::error::kusur_uygula: {kimlik} Digital, No Names uretimi ister (senaryo N00)", file=sys.stderr); return 1
    if I.olcu == "24x36":
        print("::error::kusur_uygula: 24x36 teslim yolu (teslim_jpg) desteklenmez", file=sys.stderr); return 1
    np.random.seed(TOHUM)
    o = KUSURLAR[kimlik](I, np.random.default_rng(TOHUM))
    print("KUSUR", kimlik, json.dumps(o, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
