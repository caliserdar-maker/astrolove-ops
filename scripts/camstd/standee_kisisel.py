#!/usr/bin/env python3
"""STANDEE (Printify 2770, O1_v18) kisisel siparis dosyasi. Etsy/Printify/fal'a istek YOK; yalniz dosya.
Duzen = standee/o1_v18_yap.py (A: zemin, katmanlar k=0,6, 3 mm kose kesimi; C: isim/mesaj motor yolu egim_tup -> /6 -> renk_uyum).
Farklar: halka/sembol/burc katmanlari ciftin kendi katmani (Actions standee-katman78 kosusu, 78/78 PASS); renk hedefi ciftin sembolu;
burc isareti x = yeni isim merkezi (poster kurali), y = kendi posteri. Girdi dogrulama siparis_cam_std.kapilar('standee', ...) ile ayni.

Kapilar:
  S1 dosya: 1200x1800 RGBA, kose kesimi seffaf, govde opak.
  S2 renk: isim1/isim2/mesaj renk uyumu sonrasi dE00 (sembole) <= DE_ESIK (3.0 = standee G3 esigi).
  S3 kenar: isim ve mesaj ogelerinin gorunur pikselleri yatayda kenar payinin icinde (motor KENAR 700 / 6 = 116 px).
  S4 kontrol (--kontrol): CANCER_LIBRA + EMILY/JAMES + pilot mesaji motor yoluyla uretilir; isim ve mesaj bolgesi onayli
     O1_v18_poster.png ile: dE00_p50 <= DE_ESIK ve ince doku std orani DOKU_ARALIK icinde. Bilinen FAIL: rengi kaydirilmis kopya.
Kullanim:
  standee_kisisel.py --motor M --katman KAT/<CIFT> --pilot standee_varlik --girdi girdi.json --out OUT
  standee_kisisel.py --motor M --katman KAT/CANCER_LIBRA --pilot standee_varlik --kontrol O1_v18_poster.png --out OUT
"""
import argparse, json, os, re, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
DPI = 300; PXMM = DPI / 25.4; W, H = 1200, 1800; k = W / 2000; MO = 6.0
KUCUK_Y, TABAN_ISIM, CAP_H, SONSUZ_Y, BOSLUK, TABAN_TAG, TAG_PUNTO, ORTA = 7078.5, 8062, 298, 7945.5, 465, 9271, 372, 3600
KENAR, ISIM_PUNTO, WM = 700, 405, 7200
DE_ESIK = 3.0
DOKU_ARALIK = (0.75, 1.33)
KENAR_PX = KENAR / MO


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
        if s[-1] > WM - 2 * KENAR: olc = (WM - 2 * KENAR) / s[-1]; s = self.satir(i1, i2, olc)
        return olc, s

    def tag_kur(self, tag):
        tp = TAG_PUNTO; r = self.yaz(tag, 'EBGaramond-Italic.ttf', 400, tp)
        while r[2] - r[1] > WM - 2 * KENAR and tp > 200: tp -= 4; r = self.yaz(tag, 'EBGaramond-Italic.ttf', 400, tp)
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
def uret(M, Yz, katman, pilot, i1, i2, tag, renk_kay=None):
    """Donus: (RGBA Image, olcum). renk_kay: test icin isim/mesaj rengine eklenen kayma (bilinen FAIL)."""
    bil = json.load(open(os.path.join(katman, 'KATMAN_BILGI.json')))
    olc, (p, r1, r2, lg, w1, w2, top) = M.isim_kur(i1, i2); tp, rt = M.tag_kur(tag)
    x = ORTA - top / 2; ogeler = []
    ogeler.append(("isim1", r1[0], int(round(x - r1[1])), int(round(TABAN_ISIM - r1[3])))); c1 = x + w1 / 2
    x += w1 + BOSLUK * olc; xs_son = x; x += lg.shape[1] + BOSLUK * olc
    ogeler.append(("isim2", r2[0], int(round(x - r2[1])), int(round(TABAN_ISIM - r2[3])))); c2 = x + w2 / 2
    ogeler.append(("mesaj", rt[0], int(round(ORTA - (rt[2] - rt[1]) / 2 - rt[1])), int(round(TABAN_TAG - rt[3]))))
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
                                   x_min=int(xx + xs.min()), x_max=int(xx + xs.max()))
        L_ = Image.fromarray(np.dstack([np.round(c * 255), np.round(a * 255)]).astype(np.uint8), "RGBA"); out.alpha_composite(L_, (int(xx), int(yy)))
    return kes(out), olcum


def kapilar_dosya(im, olcum):
    """S1-S3. Donus: kapi sozlugu (True = PASS)."""
    a = np.asarray(im); km = kes_maske() > 0
    s1 = im.mode == 'RGBA' and im.size == (W, H) and bool((a[..., 3][~km] == 0).all()) and bool((a[..., 3][km] == 255).all())
    s2 = all(v['dE00_sonra'] <= DE_ESIK for v in olcum['ogeler'].values())
    s3 = all(v['x_min'] >= KENAR_PX - 1 and v['x_max'] <= W - KENAR_PX + 1 for v in olcum['ogeler'].values())
    return dict(S1=s1, S2=s2, S3=s3)


def bolge_olc(a, y0, y1, de00):
    a = a[y0:y1, :, :3].astype(np.float32) / 255
    L = lab(a)[..., 0]; m = L > 35; hp = L - cv2.GaussianBlur(L, (0, 0), 1.5)
    return dict(L_p50=float(np.median(L[m])), doku=float(hp[m].std()), Lab_p50=np.median(lab(a)[m], 0))


def kontrol_olc(uretilen, onayli, bil, de00):
    """S4: isim ve mesaj bolgelerinde onayli poster katmanli O1_v18 ile karsilastirma."""
    out = {}
    for b in ("isimler", "mesaj"):
        kp = bil[b]["kutu_poster"]; y0, y1 = round(kp[1] * k) - 5, round((kp[1] + kp[3]) * k) + 5
        u, o = bolge_olc(np.asarray(uretilen), y0, y1, de00), bolge_olc(np.asarray(onayli), y0, y1, de00)
        d = float(de00(u['Lab_p50'], o['Lab_p50'])); oran = u['doku'] / max(o['doku'], 1e-6)
        out[b] = dict(dE00_p50=round(d, 2), doku_orani=round(oran, 3), PASS=bool(d <= DE_ESIK and DOKU_ARALIK[0] <= oran <= DOKU_ARALIK[1]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--motor', required=True); ap.add_argument('--katman', required=True); ap.add_argument('--pilot', required=True)
    ap.add_argument('--girdi'); ap.add_argument('--kontrol'); ap.add_argument('--out', required=True)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    os.environ['MOTOR_KOK'] = a.motor
    sys.path.insert(0, HERE); import siparis_cam_std as S
    M = Motor(a.motor); Yz = Yuzey(a.motor)
    if a.kontrol:
        # S4 bilinen PASS (motor yolu, EMILY/JAMES + pilot mesaji) + bilinen FAIL (renk kaydirilmis kopya)
        bil = json.load(open(os.path.join(a.pilot, 'KATMAN_BILGI.json')))
        onayli = Image.open(a.kontrol).convert('RGBA')
        im, olc = uret(M, Yz, a.katman, a.pilot, 'EMILY', 'JAMES', 'It Began With a Kiss in the Rain')
        imf, olcf = uret(M, Yz, a.katman, a.pilot, 'EMILY', 'JAMES', 'It Began With a Kiss in the Rain', renk_kay=(0.0, 0.0, 0.25))
        im.save(os.path.join(a.out, 'KONTROL_motor_yolu.png'), dpi=(DPI, DPI))
        s4, s4f = kontrol_olc(im, onayli, bil, Yz.de00), kontrol_olc(imf, onayli, bil, Yz.de00)
        kd, kdf = kapilar_dosya(im, olc), kapilar_dosya(imf, olcf)
        r = dict(S4=s4, S4_bilinen_fail=s4f, kapilar=kd, kapilar_bilinen_fail=kdf, olcum=olc,
                 sonuc='PASS' if all(v['PASS'] for v in s4.values()) and all(kd.values()) and not all(v['PASS'] for v in s4f.values()) and not kdf['S2'] else 'FAIL')
        json.dump(r, open(os.path.join(a.out, 'KONTROL.json'), 'w'), indent=1); print('KONTROL', json.dumps(r)); return 0 if r['sonuc'] == 'PASS' else 3
    g = json.load(open(a.girdi, encoding='utf-8'))
    rc = str(g.get('receipt', 'TEST'))
    if not re.fullmatch(r'[0-9A-Za-z_-]{1,32}', rc): raise SystemExit('G0 receipt gecersiz')
    try:
        r = S.kapilar('standee', g['ilan_cift'], g['alanlar'])
    except S.Kapi as e:
        json.dump(dict(durum='FAIL', neden=str(e)), open(os.path.join(a.out, 'kapi_rapor.json'), 'w'), indent=1, ensure_ascii=False); print('FAIL', e); return 2
    if os.path.basename(os.path.normpath(a.katman)) != g['ilan_cift']: raise SystemExit('katman klasoru ilan ciftiyle ayni degil')
    im, olc = uret(M, Yz, a.katman, a.pilot, r['isim1'], r['isim2'], r['mesaj'])
    kd = kapilar_dosya(im, olc); r.update(olcum=olc, kapilar=kd)
    if all(kd.values()):
        im.save(os.path.join(a.out, f'STD_{rc}.png'), dpi=(DPI, DPI))
        z = Image.new('RGBA', im.size, (255, 255, 255, 255)); z.alpha_composite(im); z.convert('RGB').save(os.path.join(a.out, f'ONIZLEME_{rc}.jpg'), quality=92)
        r.update(dosya=f'STD_{rc}.png', durum='PASS')
    else:
        r['durum'] = 'FAIL'
    json.dump(r, open(os.path.join(a.out, 'kapi_rapor.json'), 'w'), indent=1, ensure_ascii=False); print(json.dumps(r, ensure_ascii=False))
    return 0 if r['durum'] == 'PASS' else 2


if __name__ == '__main__':
    sys.exit(main())
