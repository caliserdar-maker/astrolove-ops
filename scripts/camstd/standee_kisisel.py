#!/usr/bin/env python3
"""STANDEE (Printify 2770, O1_v18) kisisel siparis dosyasi. Etsy/Printify/fal'a istek YOK; yalniz dosya.
Duzen = standee/o1_v18_yap.py (A: zemin, katmanlar k=0,6, 3 mm kose kesimi; C: isim/mesaj motor yolu egim_tup -> /6 -> renk_uyum).
Farklar: halka/sembol/burc katmanlari ciftin kendi katmani (Actions standee-katman78 kosusu, 78/78 PASS); renk hedefi ciftin sembolu;
burc isareti x = yeni isim merkezi (poster kurali), y = kendi posteri. Girdi dogrulama siparis_cam_std.kapilar('standee', ...) ile ayni.

Kapilar (10 Ara, bagimsiz inceleme bulgulari 3-5, 8 sonrasi; hepsi KAYDEDILIP YENIDEN OKUNAN dosyadan):
  S1 dosya: 1200x1800 RGBA, kose kesimi seffaf, govde opak.
  S3 kenar: isim ve mesaj satirlarinda zeminden farkli piksel yatayda 116..1084 disinda yok (motor KENAR 700 / 6, 1 px pay).
  Q1 renk: oge cekirdegi medyan Lab vs ciftin sembolu dE00 <= 3.0.   Q2 kenar: tahmini kaplama vs keskin font alfasi <= 0.035.
  Q3 doku: harf ici 1 px yuksek geciren std >= 2.0 (oge ve havuz).   Q4 blok (C4): havuz (eski kapi) <= 0.5 VE sutun ortalamasi (sutunda en az 2 cift) <= 0.36.
  Esikler: scripts/camstd/olcum_q.py (12 temiz siparis yolu ornegi + 10 bozulma; cikti OLCUM_Q.json), ilk kesif scripts/camstd/olcum_kayit/.
  Siparis modu: receipt JSON'da zorunlu ve --receipt ile ayni; kapi FAIL'de STD_ dosyasi yazilmaz (FAIL_aday_ adiyla kalir).
  Kontrol modu (S4): motor yolu EMILY/JAMES + pilot mesaji -> Q kapilari PASS, onayli O1_v18 ile bolge rengi dE00 <= 3.0;
     bilinen FAIL: 10 bozulmanin her biri Q kapilarinda, renk kaydirmasi S4a'da yakalanmali.
Kullanim:
  standee_kisisel.py --motor M --katman KAT/<CIFT> --pilot standee_varlik --girdi girdi.json --receipt <no> --out OUT
  standee_kisisel.py --motor M --katman KAT/CANCER_LIBRA --pilot standee_varlik --kontrol O1_v18_poster.png --out OUT
"""
import argparse, json, os, re, sys
from functools import lru_cache
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
DPI = 300; PXMM = DPI / 25.4; W, H = 1200, 1800; k = W / 2000; MO = 6.0
KUCUK_Y, TABAN_ISIM, CAP_H, SONSUZ_Y, BOSLUK, TABAN_TAG, TAG_PUNTO, ORTA = 7078.5, 8062, 298, 7945.5, 465, 9271, 372, 3600
KENAR, ISIM_PUNTO, WM = 700, 405, 7200
DE_ESIK = 3.0
KENAR_PX = KENAR / MO
# Motor alfasi yumusak kenarla (egim_tup + kenar_yum) murekkep sinirinin (alfa>127) ~9 motor px disina tasar; 10 Ara olcumu: 11+11 harfli
# satir (MAXIMILIANO/ALEXANDRINA) O1'de x=115'e degdi, S3 (116..1084) FAIL. Sigdirma hedefi her yandan TASMA kadar daraltilir (en cok %0,4 kucultme).
TASMA = 12
SATIR_HEDEF = WM - 2 * KENAR - 2 * TASMA


class Kapi(Exception):
    pass


# ---------------------------------------------------------------- A: zemin, katman, kesim (o1_v18_yap.py ile ayni)
def zemin_rgba():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.clip(np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H * .4) / (H * .75)) ** 2), 0, 1)[..., None]
    c = np.array([2, 15, 60], np.float32) * (1 - d) + np.array([1, 2, 10], np.float32) * d
    return Image.fromarray(np.concatenate([c, np.full((H, W, 1), 255, np.float32)], 2).astype(np.uint8), "RGBA")


def kes_maske():
    r = int(3 * PXMM); m = np.zeros((H, W), np.uint8)
    cv2.rectangle(m, (r, 0), (W - 1 - r, H - 1), 1, -1); cv2.rectangle(m, (0, r), (W - 1, H - 1 - r), 1, -1)
    for cx, cy in [(r, r), (W - 1 - r, r), (r, H - 1 - r), (W - 1 - r, H - 1 - r)]: cv2.circle(m, (cx, cy), r, 1, -1)
    return m


def kes(im):
    return Image.fromarray(np.where(kes_maske()[..., None] > 0, np.array(im), 0).astype(np.uint8))


def kat(yol):
    L = Image.open(yol); return L.resize((round(L.width * k), round(L.height * k)), Image.LANCZOS)


# ---------------------------------------------------------------- B: isim/mesaj olcusu (motor kurali)
class Motor:
    def __init__(self, mot):
        self.MOT = mot; self.FONT = os.path.join(mot, 'font') + os.sep
        a = np.asarray(Image.open(os.path.join(mot, 'girdi', 'LOGO_1.png')).convert('L'))[192:388, 760:1396].astype(np.float32)
        self.LG = kirp(a)

    def yaz(self, metin, fontad, wght, punto):
        F = ImageFont.truetype(self.FONT + fontad, punto); F.set_variation_by_axes([wght])
        b = F.getbbox(metin, anchor='ls')
        im_ = Image.new('L', (b[2] - b[0] + 40, b[3] - b[1] + 40), 0)
        ImageDraw.Draw(im_).text((20 - b[0], 20 - b[1]), metin, font=F, fill=255, anchor='ls')
        a = np.asarray(im_); ys, xs = np.nonzero(a > 127)
        return a, xs.min(), xs.max() + 1, 20 - b[1]

    def satir(self, i1, i2, olc):
        p = int(round(ISIM_PUNTO * olc)); r1 = self.yaz(i1.upper(), 'Cinzel.ttf', 500, p); r2 = self.yaz(i2.upper(), 'Cinzel.ttf', 500, p)
        lg = cv2.resize(self.LG, None, fx=0.994 * olc, fy=0.994 * olc, interpolation=cv2.INTER_AREA)
        w1, w2 = r1[2] - r1[1], r2[2] - r2[1]
        return p, r1, r2, lg, w1, w2, w1 + w2 + lg.shape[1] + 2 * BOSLUK * olc

    def isim_kur(self, i1, i2):
        olc = 1.0; s = self.satir(i1, i2, olc)
        if s[-1] > SATIR_HEDEF: olc = SATIR_HEDEF / s[-1]; s = self.satir(i1, i2, olc)
        return olc, s

    def tag_kur(self, tag):
        tp = TAG_PUNTO; r = self.yaz(tag, 'EBGaramond-Italic.ttf', 400, tp)
        while r[2] - r[1] > SATIR_HEDEF and tp > 200: tp -= 4; r = self.yaz(tag, 'EBGaramond-Italic.ttf', 400, tp)
        return tp, r


def kirp(a):
    ys, xs = np.nonzero(a > 8); return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


# ---------------------------------------------------------------- C: motor yolu yuzey (o1_v18_yap.py C bolumu aynen)
class Yuzey:
    def __init__(self, mot):
        KIL = json.load(open(os.path.join(mot, "KILIT_GPTGIRDI.json"), encoding="utf-8"))
        for a_, v in KIL["ortam"].items(): os.environ[a_] = v
        sys.path.insert(0, mot); import golge_motor as gm
        self.gm = gm
        P = dict(pah=0.6, k=0.8, karisim=0.0, poz=1.0, pah_px=0.0, kubbe=0.0, egim_max=0.0, pah_oran_max=0.0, yansima=0.0, kenar_yum=0.0, esit='goz', harita='sira')
        P.update(KIL["AYAR"]); self.P = P
        self.K = gm.kure_yukle(os.path.join(mot, "kure", P["kure"] + ".exr"))
        z = np.load(os.path.join(mot, "alfa_ogeler.npz")); ana = z["ana"].astype(np.float32) / 255
        Ya, Aa = self.golgele(ana)
        pk = np.asarray(Image.open(os.path.join(mot, "palet", "chatgpt_altin.png")).convert("RGB")).astype(np.float32) / 255
        hk = cv2.cvtColor(pk, cv2.COLOR_RGB2HSV); mk = ((hk[..., 1] > 0.45) & (hk[..., 2] > 0.42)).astype(np.uint8)
        ref_ana = pk[cv2.erode(mk, np.ones((3, 3), np.uint8)) > 0]
        cm = cv2.erode((Aa > 0.99).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        self.har = gm.renk_haritasi_dogrusal(Ya[cm], ref_ana); self.qa50 = float(np.percentile(cekY(Ya, Aa), 50)); del Ya, Aa, ana, z
        Z = json.load(open(os.path.join(mot, "zemin_profil.json"))); s_ = WM / Z['olcek']; self.rr = np.array(Z['r'], np.float32) * s_
        self.cxm, self.cym = Z['cx'] * s_, Z['cy'] * s_; LIN = [np.array(Z['lin'][c], np.float32) for c in range(3)]
        Ly = 0.2126 * LIN[0] + 0.7152 * LIN[1] + 0.0722 * LIN[2]; Ly = np.minimum.accumulate(Ly)
        Ly = cv2.GaussianBlur(np.r_[np.full(60, Ly[0]), Ly, np.full(60, Ly[-1])].reshape(-1, 1).astype(np.float32), (1, 0), sigmaX=0.1, sigmaY=25).ravel()[60:-60]
        Ly = np.minimum.accumulate(Ly); oran = [LIN[c] / np.maximum(Ly * 0 + 0.2126 * LIN[0] + 0.7152 * LIN[1] + 0.0722 * LIN[2], 1e-6) for c in range(3)]
        renk = [float(np.median(o[:80])) for o in oran]; renk2 = [float(np.median(o[-80:])) for o in oran]; tt = np.linspace(0, 1, len(Ly)).astype(np.float32)
        self.LIN = [(Ly * (renk[c] * (1 - tt) + renk2[c] * tt)).astype(np.float32) for c in range(3)]
        src_ = open(os.path.join(mot, "renk_uyum.py"), encoding="utf-8").read(); g = {'np': np, 'cv2': cv2}
        exec(src_[src_.index("def de00"):src_.index("lab = lambda")], g); self.de00 = g['de00']

    def golgele(self, A, KR=1024, PD=128):
        gm, P = self.gm, self.P
        h, w = A.shape; Yt = np.zeros((h, w), np.float32); At = np.zeros((h, w), np.float32)
        for y0 in range(0, h, KR):
            for x0 in range(0, w, KR):
                ya, xa = max(0, y0 - PD), max(0, x0 - PD); yb, xb = min(h, y0 + KR + PD), min(w, x0 + KR + PD)
                Ak = A[ya:yb, xa:xb]
                if Ak.max() == 0: continue
                Ak = np.pad(Ak, 16); gm.egim_tup.kv = None; gm.egim_tup.H = None; gm.egim_tup.yon = None
                gx, gy, Al = gm.egim_tup(Ak, P['k'], pah=P['pah'], karisim=P['karisim'], pah_px=P['pah_px'], kubbe=P['kubbe'], egim_max=P['egim_max'], pah_oran_max=P['pah_oran_max'])
                gx, gy, Al = gx[16:-16, 16:-16], gy[16:-16, 16:-16], Al[16:-16, 16:-16]
                Y = gm.luma(gm.golgele_g(gx, gy, self.K))
                sr = getattr(gm.egim_tup, 'sirt', None)
                if sr is not None:
                    sr = sr[16:-16, 16:-16] if sr.shape != Y.shape else sr
                    Y = np.where(sr, cv2.GaussianBlur(Y, (0, 0), 0.7), Y).astype(np.float32); gm.egim_tup.sirt = None
                ia, ib, ja, jb = y0 - ya, min(KR, h - y0) + (y0 - ya), x0 - xa, min(KR, w - x0) + (x0 - xa)
                Yt[y0:y0 + ib - ia, x0:x0 + jb - ja] = Y[ia:ib, ja:jb]; At[y0:y0 + ib - ia, x0:x0 + jb - ja] = Al[ia:ib, ja:jb]
        return Yt, At

    def zem(self, x, y, h, w):
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); r = np.hypot(xx + x - self.cxm, yy + y - self.cym)
        return np.dstack([np.interp(r, self.rr, self.LIN[c]) for c in range(3)]).astype(np.float32)

    def yuzeyle(self, al, x, y):
        """al: 0-255 alfa (motor olcegi), x,y motor sol-ust. Donus O1 olceginde (rgb 0-1, alfa, x, y)."""
        gm, P = self.gm, self.P
        q = 6 - (x % 6); al = np.pad(al, ((6 - (y % 6), 6), (q, 6))); x, y = x - q, y - (6 - (y % 6))
        pad = (-al.shape[0]) % 6, (-al.shape[1]) % 6; al = np.pad(al, ((0, pad[0]), (0, pad[1])))
        A0 = al.astype(np.float32) / 255; Y, A = self.golgele(A0)
        Y = (Y * (self.qa50 / max(np.percentile(cekY(Y, A), 50), 1e-6))).astype(np.float32)
        rgb = gm.lineer(gm.uygula_harita2(Y, self.har)) * P['poz']
        zr = cv2.GaussianBlur(self.zem(x, y, *A.shape), (0, 0), 25)
        yk = np.clip(1 - gm.luma(rgb) / max(float(np.percentile(gm.luma(rgb)[A > 0.9], 90)), 1e-4), 0, 1)[..., None]
        rgb = rgb * (1 - P['yansima'] * yk) + zr * 6.0 * P['yansima'] * yk
        A = cv2.GaussianBlur(A, (0, 0), P['kenar_yum'])
        f = 1 / MO; pm = cv2.resize(rgb * A[..., None], None, fx=f, fy=f, interpolation=cv2.INTER_AREA); a1 = cv2.resize(A, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        return np.clip(gm.srgb(pm / np.maximum(a1, 1e-4)[..., None]), 0, 1), np.clip(a1, 0, 1), x // 6, y // 6


def cekY(Y, A):
    return Y[cv2.erode((A > 0.99).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0]


def lab(c):
    return cv2.cvtColor(np.ascontiguousarray(c, np.float32), cv2.COLOR_RGB2Lab)


def icm(a):
    return cv2.erode((a > 0.95).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0


def sonsuz(pilot):
    """Pilot isimler katmaninin orta parcasi (sonsuz isareti), o1_v18_yap.py ile ayni."""
    KI = np.asarray(Image.open(os.path.join(pilot, "KATMAN_isimler.png"))).astype(np.float32)
    lb, n = ndi.label(cv2.dilate((KI[..., 3] > 128).astype(np.uint8), np.ones((3, 3), np.uint8)))
    cxs = [((s[1].start + s[1].stop) / 2, i + 1, s) for i, s in enumerate(ndi.find_objects(lb))]
    _, si, ss = min(cxs, key=lambda t: abs(t[0] - KI.shape[1] / 2))
    SON = KI[ss[0], ss[1]].copy(); SON[..., 3] *= ((lb[ss[0], ss[1]] == si) | (KI[ss[0], ss[1], 3] < 128))
    SON[..., 3] *= (ndi.binary_dilation(lb[ss[0], ss[1]] == si, iterations=3)).astype(np.float32)
    return SON


# ---------------------------------------------------------------- uretim
def yerlesim(M, i1, i2, tag):
    """Isim/mesaj ogeleri motor olceginde: (olc, tp, [(ad, alfa 0-255, x0, y0)], c1, c2, xs_son, lg)."""
    olc, (p, r1, r2, lg, w1, w2, top) = M.isim_kur(i1, i2); tp, rt = M.tag_kur(tag)
    x = ORTA - top / 2; ogeler = []
    ogeler.append(("isim1", r1[0], int(round(x - r1[1])), int(round(TABAN_ISIM - r1[3])))); c1 = x + w1 / 2
    x += w1 + BOSLUK * olc; xs_son = x; x += lg.shape[1] + BOSLUK * olc
    ogeler.append(("isim2", r2[0], int(round(x - r2[1])), int(round(TABAN_ISIM - r2[3])))); c2 = x + w2 / 2
    ogeler.append(("mesaj", rt[0], int(round(ORTA - (rt[2] - rt[1]) / 2 - rt[1])), int(round(TABAN_TAG - rt[3]))))
    return olc, tp, ogeler, c1, c2, xs_son, lg


def ref_alfa(al, x, y):
    """Yuzey.yuzeyle ile ayni hizalama ve 1/6 INTER_AREA kucultme, golgesiz: ogenin olmasi gereken keskin alfasi (O1 olcegi)."""
    q = 6 - (x % 6); al = np.pad(al, ((6 - (y % 6), 6), (q, 6))); x, y = x - q, y - (6 - (y % 6))
    pad = (-al.shape[0]) % 6, (-al.shape[1]) % 6; al = np.pad(al, ((0, pad[0]), (0, pad[1])))
    a1 = cv2.resize(al.astype(np.float32) / 255, None, fx=1 / MO, fy=1 / MO, interpolation=cv2.INTER_AREA)
    return np.clip(a1, 0, 1), x // 6, y // 6


def uret(M, Yz, katman, pilot, i1, i2, tag, renk_kay=None):
    """Donus: (RGBA Image, olcum). renk_kay: test icin isim/mesaj rengine eklenen kayma (bilinen FAIL)."""
    bil = json.load(open(os.path.join(katman, 'KATMAN_BILGI.json')))
    olc, tp, ogeler, c1, c2, xs_son, lg = yerlesim(M, i1, i2, tag)
    out = zemin_rgba(); olcum = dict(isim_olc=round(olc, 3), mesaj_punto=tp, ogeler={})
    for a_ in ["halka", "sembol"]:
        o = bil[a_]["ofset"]; out.alpha_composite(kat(os.path.join(katman, f'KATMAN_{a_}.png')), (round(o[0] * k), round(o[1] * k)))
    for a_, cx in (("burc_a", c1), ("burc_b", c2)):                       # poster kurali: kucuk sembol x = isim merkezi
        L_ = kat(os.path.join(katman, f'KATMAN_{a_}.png')); kp = bil[a_]["kutu_poster"]; ofs = bil[a_]["ofset"]
        icx = (kp[0] + kp[2] / 2 - ofs[0]) * k
        out.alpha_composite(L_, (round(cx / MO - icx), round(ofs[1] * k)))
    SON = sonsuz(pilot)
    S_ = Image.fromarray(SON.astype(np.uint8), "RGBA"); S_ = S_.resize((max(1, round(S_.width * k * olc)), max(1, round(S_.height * k * olc))), Image.LANCZOS)
    out.alpha_composite(S_, (round(xs_son / MO + (lg.shape[1] / MO - S_.width) / 2), round(SONSUZ_Y / MO - S_.height / 2)))
    sa = np.asarray(kat(os.path.join(katman, 'KATMAN_sembol.png'))).astype(np.float32) / 255
    Lsem = np.median(lab(sa[..., :3])[icm(sa[..., 3])], 0)
    for a_, al, x0, y0 in ogeler:
        c, a, xx, yy = Yz.yuzeyle(al, x0, y0)
        L = lab(c); m = icm(a); d0 = Yz.de00(Lsem, np.median(L[m], 0)); L += Lsem - np.median(L[m], 0)
        c = np.clip(cv2.cvtColor(L, cv2.COLOR_Lab2RGB), 0, 1)
        if renk_kay is not None: c = np.clip(c + np.float32(renk_kay), 0, 1)
        d1 = Yz.de00(Lsem, np.median(lab(c)[m], 0))
        ys, xs = np.nonzero(a > 8 / 255)
        olcum['ogeler'][a_] = dict(dE00_once=round(float(d0), 2), dE00_sonra=round(float(d1), 2),
                                   x_min=int(xx + xs.min()), x_max=int(xx + xs.max()), y_min=int(yy + ys.min()), y_max=int(yy + ys.max()))
        L_ = Image.fromarray(np.dstack([np.round(c * 255), np.round(a * 255)]).astype(np.uint8), "RGBA"); out.alpha_composite(L_, (int(xx), int(yy)))
    return kes(out), olcum


# ---------------------------------------------------------------- Q: dosyadan kalite olcumu (siparis + kontrol modu)
# Olcum dosyanin kendisinden (kaydedilip yeniden okunan PNG) yapilir; ogenin olmasi gereken yeri ref_alfa (golgesiz font alfasi) verir.
# Esikler 10 Ara olcumu: 12 temiz siparis yolu ornegi (36 oge) + 8 bozulma (olcum_kayit/metrik_kesif.json; olcum_q.py -> OLCUM_Q.json).
Q_ESIK = dict(Q1_dE=DE_ESIK,      # renk: oge cekirdegi medyan Lab vs sembol; temiz en cok 0.30
              Q2_kenar=0.035,     # kenar hatasi (tahmini kaplama vs keskin alfa); temiz en cok 0.0243, bulanik/olcek/kayma en az 0.0545
              Q3_doku=2.0,        # harf ici ince doku (alfa>0.9, normallestirilmis 1 px yuksek geciren std); temiz en az 2.698, ic bulanik (1.5) en cok 1.470
              Q4_blok=0.36,       # piksel tekrari EK SART (q4_blok sutun ortalamasi, sutunda en az Q4_SUTUN_MIN cift). Merkez karari C4 (#115 10 Ara);
                                  # uretim olcumu (CI raqm 0.11.0, kosu 48558224482, deney_q4.py): 155 temiz kisa isim ciftinde eski kapidan
                                  # gecenlerin en buyugu 0.267 (I-Christopher; pay 0.093); 1586 bozulmada eskinin kacirdigi 11'ini yakalar.
              Q4_blok_eski=0.5)   # piksel tekrari ESKI KAPI AYNEN (havuz: 2/3 adimli esit komsu orani farki). BILINEN TEMIZ FAIL: tek harf 'T'
                                  # 3 cift (Q4_TEMIZ_FAIL_BILINEN; T,T 0.599, T-Christopher 0.592, T-Alexander 0.5005; guvenli yon, elle bakilir).
                                  # Eski kapinin kendi paylari kirilgan (temiz PASS en cok 0.470, yakaladigi bozulmada en az 0.508): #115 kapsami disi.


S3_SOL, S3_SAG = int(np.ceil(KENAR_PX - 1)), int(np.floor(W - KENAR_PX + 1))   # 116, 1084


Q_CEKIRDEK_MIN = 8      # Q1 icin en az cekirdek pikseli ('i' tek harf mesaj: 13 px)
Q3_MIN_PX = 150         # ogede tek basina Q3 icin en az ic piksel


def _zemin_lab():
    if '_ZL' not in globals():
        globals()['_ZL'] = lab(_zemin_np().astype(np.float32)[..., :3] / 255)
    return globals()['_ZL']


def oge_alfalari(M, i1, i2, tag):
    out = {}
    for ad, al, x0, y0 in yerlesim(M, i1, i2, tag)[2]:
        a, x, y = ref_alfa(al, x0, y0); A = np.zeros((H, W), np.float32)
        ya, xa = max(0, y), max(0, x); yb, xb = min(H, y + a.shape[0]), min(W, x + a.shape[1])
        A[ya:yb, xa:xb] = a[ya - y:yb - y, xa - x:xb - x]; out[ad] = A
    return out


def kalite_olc(rgb, A, Lsem, de00):
    """rgb: dosyadan float 0-1 (H,W,3); A: ogenin keskin referans alfasi. Donus: olcu sozlugu."""
    ys, xs = np.nonzero(A > 0.02)
    y0, y1, x0, x1 = max(0, ys.min() - 3), min(H, ys.max() + 4), max(0, xs.min() - 3), min(W, xs.max() + 4)
    L3 = lab(rgb[y0:y1, x0:x1]); Lb = L3[..., 0]; Lz = _zemin_lab()[y0:y1, x0:x1, 0]; a = A[y0:y1, x0:x1]
    cek = cv2.erode((a > 0.98).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    if cek.sum() < Q_CEKIRDEK_MIN: raise Kapi(f'Q0 oge cekirdegi olculemeyecek kadar kucuk ({int(cek.sum())} px)')
    q1 = float(de00(Lsem, np.median(L3[cek], 0)))
    kap = (Lb - Lz) / max(float(np.median(Lb[cek]) - Lz.mean()), 1e-3)
    kenar = (a > 0.1) & (a < 0.9); halka = (cv2.dilate((a > 0.02).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & (a <= 0.02)
    q2 = float(np.abs(np.clip(kap, 0, 1.2) - a)[kenar | halka].mean())
    ic = a > 0.9; cm = ic.astype(np.float32)
    bl = cv2.GaussianBlur(Lb * cm, (0, 0), 1.0) / np.maximum(cv2.GaussianBlur(cm, (0, 0), 1.0), 1e-3)
    art = (Lb - bl)[ic]; q3 = float(art.std()) if ic.sum() >= Q3_MIN_PX else None   # kucuk ogede tek basina guvenilmez: havuzda olculur
    R = np.round(rgb[y0:y1, x0:x1] * 255).astype(np.int16)
    q4, q4e = q4_blok(R, a)
    return dict(Q1_dE=round(q1, 3), Q2_kenar=round(q2, 4), Q3_doku=None if q3 is None else round(q3, 3), Q4_blok=round(float(q4), 4),
                Q4_blok_eski=round(float(q4e), 4), ic_px=int(ic.sum())), art


Q4_SUTUN_MIN = 2        # Q4 ek sart: faz ortalamasina giren sutunda (dikeyde satirda) en az bu kadar oge ici komsu cift (C4, 10 Ara)
Q4_TEMIZ_FAIL_BILINEN = {('T', 'T'), ('T', 'Christopher'), ('T', 'Alexander')}   # uretimde temizken Q4 FAIL (tek harf T, eski kapi); kucultulmez


def q4_blok(R, a):
    """Piksel tekrari (2x / 3x en yakin komsu buyutme): esit komsu oraninin faz (konum mod f) farki, yatay ve dikey, f = 2, 3.
    Oran her sutun (dikey eksende her satir) icin ayri hesaplanir, fazin degeri o fazdaki sutun oranlarinin ortalamasi
    (#115 kok neden 10 Ara: piksel havuzunda dar dikey sap, ornegin 'T', butun satirlarini tek sutun fazina yigiyordu; sap
    piksel izgarasina oturunca 0.59, 1/6 px kayinca 0.33). Gercek tekrar her sutunda ayni fazda gorulur, etkisi degismez.
    Donus: (sutun ortalamasi, havuz degeri). Kapi (Merkez karari C4) IKISINI de ister: havuz <= Q4_blok_eski (eski kapi aynen) VE
    sutun ortalamasi <= Q4_blok (ek sart). Dar sap 'T' havuzda temizken FAIL kalir (Q4_TEMIZ_FAIL_BILINEN)."""
    q4 = q4e = 0.0
    for eks in (1, 0):
        if eks: eq = np.all(R[:, 1:] == R[:, :-1], 2); m = (a[:, :-1] > 0.5) & (a[:, 1:] > 0.5)
        else: eq = np.all(R[1:] == R[:-1], 2).T; m = ((a[:-1] > 0.5) & (a[1:] > 0.5)).T
        e, n = (eq & m).sum(0), m.sum(0); ok = n >= Q4_SUTUN_MIN; poz = np.arange(len(n))
        for f in (2, 3):
            r = [float((e[ok & (poz % f == p)] / n[ok & (poz % f == p)]).mean()) if (ok & (poz % f == p)).any() else 0.0 for p in range(f)]
            q4 = max(q4, max(r) - min(r))
            rh = [e[p::f].sum() / max(n[p::f].sum(), 1) for p in range(f)]
            q4e = max(q4e, max(rh) - min(rh))
    return q4, q4e


def kalite_kapisi(olc):
    return dict(Q1=olc['Q1_dE'] <= Q_ESIK['Q1_dE'], Q2=olc['Q2_kenar'] <= Q_ESIK['Q2_kenar'],
                Q3=olc['Q3_doku'] is None or olc['Q3_doku'] >= Q_ESIK['Q3_doku'], Q4=olc['Q4_blok'] <= Q_ESIK['Q4_blok'] and olc['Q4_blok_eski'] <= Q_ESIK['Q4_blok_eski'])


@lru_cache(maxsize=16)
def _zemin_np():
    return np.asarray(kes(zemin_rgba()))


def _zemin_int():
    return _zemin_np().astype(np.int16)[..., :3]


@lru_cache(maxsize=128)
def sembol_lab(katman):
    sa = np.asarray(kat(os.path.join(katman, 'KATMAN_sembol.png'))).astype(np.float32) / 255
    return np.median(lab(sa[..., :3])[icm(sa[..., 3])], 0)


def dosya_kalitesi(yol, M, katman, i1, i2, tag, de00, AL=None):
    """Kaydedilmis PNG'yi yeniden okur; S1, S3 (dosyadan) ve her ogede Q1-Q4. Donus: (kapilar, olcumler)."""
    im = Image.open(yol); im.load()
    a = np.asarray(im.convert('RGBA')); km = kes_maske() > 0
    s1 = im.mode == 'RGBA' and im.size == (W, H) and bool((a[..., 3][~km] == 0).all()) and bool((a[..., 3][km] == 255).all())
    rgb = a[..., :3].astype(np.float32) / 255; Lsem = sembol_lab(katman); olcum = {}; kap = dict(S1=s1); havuz = []
    zem = _zemin_int()
    for ad, A in (AL if AL is not None else oge_alfalari(M, i1, i2, tag)).items():
        o, art = kalite_olc(rgb, A, Lsem, de00); q = kalite_kapisi(o); havuz.append(art)
        ys = np.nonzero((A > 0.02).any(1))[0]; band = a[ys.min():ys.max() + 1, :, :3].astype(np.int16) - zem[ys.min():ys.max() + 1]
        fark = np.abs(band).max(2) > 8; xs = np.nonzero(fark.any(0))[0]
        disari = int(fark[:, :S3_SOL].sum() + fark[:, S3_SAG + 1:].sum())       # S3 eski olcuyle ayni: x_min >= KENAR_PX-1, x_max <= W-KENAR_PX+1
        o.update(dosya_x_min=int(xs.min()) if xs.size else None, dosya_x_max=int(xs.max()) if xs.size else None, kenar_disi_px=disari)
        olcum[ad] = o
        for kk, v in q.items(): kap[f'{kk}_{ad}'] = v
        kap[f'S3_{ad}'] = disari == 0
    hv = float(np.concatenate(havuz).std()); olcum['havuz'] = dict(Q3_doku=round(hv, 3))
    kap['Q3_havuz'] = hv >= Q_ESIK['Q3_doku']                       # tum ogelerin harf ici dokusu birlikte
    return kap, olcum


def renk_p50(a, y0, y1):
    """S4 renk: bolgedeki altin pikselleri (L>35) medyan Lab (onayli poster ile ayni bolge)."""
    a = a[y0:y1, :, :3].astype(np.float32) / 255; L3 = lab(a); m = L3[..., 0] > 35
    return np.median(L3[m], 0)


def kontrol_renk(uretilen, onayli, bil, de00):
    """S4a: isim ve mesaj bolgesinde motor yolu ciktisinin medyan rengi onayli O1_v18 ile dE00 <= DE_ESIK."""
    out = {}
    for b in ("isimler", "mesaj"):
        kp = bil[b]["kutu_poster"]; y0, y1 = round(kp[1] * k) - 5, round((kp[1] + kp[3]) * k) + 5
        d = float(de00(renk_p50(np.asarray(uretilen), y0, y1), renk_p50(np.asarray(onayli), y0, y1)))
        out[b] = dict(dE00_p50=round(d, 2), PASS=bool(d <= DE_ESIK))
    return out


# ---------------------------------------------------------------- bozulmalar (bilinen FAIL; kontrol modu + olcum_q.py + testler)
def boz(rgb, AL, tur):
    """rgb float 0-1; AL: oge -> keskin referans alfa. Gercekci uretim hatalari."""
    r = rgb.copy(); Z = _zemin_np().astype(np.float32)[..., :3] / 255
    if tur.startswith('blur'): return cv2.GaussianBlur(r, (0, 0), float(tur[4:]))
    if tur == 'pixel2': return cv2.resize(cv2.resize(r, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), (W, H), interpolation=cv2.INTER_NEAREST)
    if tur == 'dikey2':                                # yalniz dikey 2x en yakin komsu (satir tekrari; #115 inceleme 2. tur madde 3)
        return cv2.resize(cv2.resize(r, (W, H // 2), interpolation=cv2.INTER_AREA), (W, H), interpolation=cv2.INTER_NEAREST)
    if tur == 'bilin2': return cv2.resize(cv2.resize(r, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), (W, H), interpolation=cv2.INTER_LINEAR)
    if tur == 'duz':                                   # dokusuz (duz renk) isim/mesaj, ayni kaplama
        for A in AL.values():
            c = np.median(r[A > 0.98], 0); w = A[..., None]; r = r * (1 - w) + (Z * (1 - w) + c * w) * w
        return r
    if tur.startswith('ic_bulanik'):                   # bulanik yuzey: kenar keskin, harf ici golge bulanik
        sg = float(tur[10:])
        for A in AL.values():
            cm = (A > 0.5).astype(np.float32)
            b = cv2.GaussianBlur(r * cm[..., None], (0, 0), sg) / np.maximum(cv2.GaussianBlur(cm, (0, 0), sg), 1e-3)[..., None]
            w = np.clip((A - 0.5) * 2, 0, 1)[..., None]; r = r * (1 - w) + b * w
        return r
    if tur == 'olcek1.04':                             # isim1 yatayda %4 bozuk olcek
        ys, xs = np.nonzero(AL['isim1'] > 0.02); y0, y1, x0, x1 = ys.min() - 4, ys.max() + 5, xs.min() - 30, xs.max() + 31
        blok = r[y0:y1, x0:x1]; h, w = blok.shape[:2]; s = cv2.resize(blok, (round(w * 1.04), h), interpolation=cv2.INTER_LINEAR)
        d = (s.shape[1] - w) // 2; r[y0:y1, x0:x1] = s[:, d:d + w]; return r
    if tur == 'kayma2px_mesaj':
        ys, _ = np.nonzero(AL['mesaj'] > 0.02); y0, y1 = ys.min() - 4, ys.max() + 5
        r[y0:y1] = np.roll(r[y0:y1], 2, axis=1); return r
    if tur == 'renk_mavi':
        for A in AL.values(): r = r + np.float32([0, 0, 0.10]) * A[..., None]
        return r
    raise ValueError(tur)


BOZULMALAR = ['blur0.7', 'blur1.0', 'pixel2', 'bilin2', 'duz', 'ic_bulanik1.5', 'ic_bulanik3', 'olcek1.04', 'kayma2px_mesaj', 'renk_mavi']


def bozuk_kaydet(yol_kaynak, yol_hedef, AL, tur):
    ham = np.asarray(Image.open(yol_kaynak).convert('RGBA')); rgb = ham[..., :3].astype(np.float32) / 255
    a = np.dstack([np.clip(np.round(boz(rgb, AL, tur) * 255), 0, 255), ham[..., 3]]).astype(np.uint8)
    Image.fromarray(a, 'RGBA').save(yol_hedef)


def de00_yukle(mot):
    src_ = open(os.path.join(mot, "renk_uyum.py"), encoding="utf-8").read(); g = {'np': np, 'cv2': cv2}
    exec(src_[src_.index("def de00"):src_.index("lab = lambda")], g); return g['de00']


def _rapor(out, r):
    json.dump(r, open(os.path.join(out, 'kapi_rapor.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


def siparis(a, M, Yz, S):
    try:
        g = json.load(open(a.girdi, encoding='utf-8'))
    except Exception as e:
        _rapor(a.out, dict(durum='FAIL', neden=f'G0 girdi okunamadi: {type(e).__name__}')); return 2
    rc = g.get('receipt')
    if not isinstance(rc, str) or not re.fullmatch(r'[0-9]{1,20}', rc) or rc != a.receipt:   # bulgu 5: receipt zorunlu ve dispatch ile ayni
        _rapor(a.out, dict(durum='FAIL', neden='G0 receipt yok, gecersiz ya da dispatch receipt ile ayni degil')); return 2
    try:
        if g.get('urun') != 'standee': raise S.Kapi(f"G0 urun standee degil: {g.get('urun')!r}")
        r = S.kapilar('standee', g['ilan_cift'], g['alanlar'])
        kc = r['burc1'] + '_' + r['burc2']
        if os.path.basename(os.path.normpath(a.katman)) != kc: raise S.Kapi(f'G1 katman klasoru {kc} degil')
    except (S.Kapi, KeyError, TypeError, AttributeError) as e:
        _rapor(a.out, dict(durum='FAIL', neden=str(e) if isinstance(e, S.Kapi) else f'G0 girdi bicimi: {type(e).__name__}')); return 2
    im, olc = uret(M, Yz, a.katman, a.pilot, r['isim1'], r['isim2'], r['mesaj'])
    gecici = os.path.join(a.out, f'_aday_{rc}.png'); im.save(gecici, dpi=(DPI, DPI))
    kap, q = dosya_kalitesi(gecici, M, a.katman, r['isim1'], r['isim2'], r['mesaj'], Yz.de00)   # dosyadan, yeniden okuyarak
    r.update(olcum=olc, kalite=q, kapilar=kap, esik=Q_ESIK)
    if all(kap.values()):
        os.replace(gecici, os.path.join(a.out, f'STD_{rc}.png'))
        z = Image.new('RGBA', im.size, (255, 255, 255, 255)); z.alpha_composite(im); z.convert('RGB').save(os.path.join(a.out, f'ONIZLEME_{rc}.jpg'), quality=92)
        r.update(dosya=f'STD_{rc}.png', durum='PASS')
    else:
        os.replace(gecici, os.path.join(a.out, f'FAIL_aday_{rc}.png')); r['durum'] = 'FAIL'
    _rapor(a.out, r); print(json.dumps(dict(durum=r['durum'], kapilar=kap)))
    return 0 if r['durum'] == 'PASS' else 2


def kontrol_sonuc(kap, s4a, fail, s4f):
    """Kontrol modu karari: motor yolu tum kapilardan gecer, S4a renk PASS, her bozulma (BOZULMALAR'in hepsi) yakalanir,
    renk kaymasi S4a'da FAIL. Bos sozluk PASS sayilmaz."""
    return bool(kap) and all(kap.values()) and bool(s4a) and all(v['PASS'] for v in s4a.values()) \
        and set(fail) == set(BOZULMALAR) and all(v['yakalandi'] for v in fail.values()) \
        and bool(s4f) and not all(v['PASS'] for v in s4f.values())


def kontrol(a, M, Yz):
    """S4: motor yolu (EMILY/JAMES + pilot mesaji) -> Q kapilari (dosyadan) + onayli O1_v18 ile renk; bilinen FAIL'ler yakalanmali."""
    bil = json.load(open(os.path.join(a.pilot, 'KATMAN_BILGI.json'))); onayli = Image.open(a.kontrol).convert('RGBA')
    I1, I2, T = 'EMILY', 'JAMES', 'It Began With a Kiss in the Rain'
    im, olc = uret(M, Yz, a.katman, a.pilot, I1, I2, T); y = os.path.join(a.out, 'KONTROL_motor_yolu.png'); im.save(y, dpi=(DPI, DPI))
    kap, q = dosya_kalitesi(y, M, a.katman, I1, I2, T, Yz.de00); s4a = kontrol_renk(im, onayli, bil, Yz.de00)
    AL = oge_alfalari(M, I1, I2, T); fail = {}
    for tur in BOZULMALAR:
        yb = os.path.join(a.out, f'_bozuk_{tur}.png'); bozuk_kaydet(y, yb, AL, tur)
        kb, _ = dosya_kalitesi(yb, M, a.katman, I1, I2, T, Yz.de00, AL=AL); os.remove(yb)
        fail[tur] = dict(yakalandi=not all(kb.values()), dusen=sorted(kk for kk, v in kb.items() if not v))
    imf, _ = uret(M, Yz, a.katman, a.pilot, I1, I2, T, renk_kay=(0.0, 0.0, 0.25))
    s4f = kontrol_renk(imf, onayli, bil, Yz.de00)
    tamam = kontrol_sonuc(kap, s4a, fail, s4f)
    r = dict(kapilar=kap, kalite=q, S4a_renk=s4a, S4a_bilinen_fail=s4f, bozulma=fail, olcum=olc, esik=Q_ESIK, sonuc='PASS' if tamam else 'FAIL')
    json.dump(r, open(os.path.join(a.out, 'KONTROL.json'), 'w', encoding='utf-8'), indent=1); print('KONTROL', r['sonuc'])
    return 0 if tamam else 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--motor', required=True); ap.add_argument('--katman', required=True); ap.add_argument('--pilot', required=True)
    ap.add_argument('--girdi'); ap.add_argument('--receipt'); ap.add_argument('--kontrol'); ap.add_argument('--out', required=True)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    if bool(a.girdi) == bool(a.kontrol): ap.error('--girdi ya da --kontrol (yalniz biri)')
    if a.girdi and not a.receipt: ap.error('--girdi ile --receipt zorunlu')
    os.environ['MOTOR_KOK'] = a.motor
    sys.path.insert(0, HERE); import siparis_cam_std as S
    try:
        M = Motor(a.motor); Yz = Yuzey(a.motor)
        return kontrol(a, M, Yz) if a.kontrol else siparis(a, M, Yz, S)
    except Exception as e:                             # bulgu 8: beklenmeyen hata da rapor yazar (dosya uretilmez)
        _rapor(a.out, dict(durum='HATA', neden=f'{type(e).__name__}', yer=__import__('traceback').format_exc().splitlines()[-3:-1]))
        raise


if __name__ == '__main__':
    sys.exit(main())
