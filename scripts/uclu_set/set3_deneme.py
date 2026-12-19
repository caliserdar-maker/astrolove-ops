"""Set of 3 tasarim denemesi (18 Ara 2026, Merkez gorevi; tasarim denemesi). AI yok, ucretli arac yok, Etsy/Printify yok.
Altin kurali (KARARLAR_20261218_32): her altin oge (isaret, yay, yazi, sonsuz, yildiz) ozgun sembolun altinina esitlenir.
Yontem poster uretim otomasyonunun altin katmani ile ayni ilke (repo scripts/siparis_onizle/halka_yama/renk_uyum.py):
ogenin cekirdek piksellerindeki Lab ortancasi ana sembolun Lab ortancasina kaydirilir (golge/doku korunur), hedef dE00 <= 1.
Yazilar: siparis motorunun isim yazisi Cinzel wght 500, punto 405 (poster 7200 px koordinati; siparis_kapi.py:142), buyuk harf.
Yazi yuzeyi: keski (chisel) egimli kabartma; parlaklik SIRASI ana sembolun kendi altin dagilimina eslenir (altin_pilot.py yontemi),
yani yazinin renk ve parlaklik dagilimi sembolunkiyle ayni. Sonsuz: posterdeki magaza sonsuzu (motor ciktisi), pikselleri kesilir.
Kullanim: python set3_deneme.py   (cikti ../deneme18/)"""
import os, json, math, time
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import ortak
import yol

Image.MAX_IMAGE_PIXELS = None
KOK = ortak.KOK
OUT = os.path.join(KOK, 'deneme18')
os.makedirs(os.path.join(OUT, 'panel'), exist_ok=True)
os.makedirs(os.path.join(OUT, 'ara'), exist_ok=True)
FONT = os.path.join(yol.FONT_DIZIN, 'Cinzel.ttf')
PUNTO, WGHT = 405, 500
B1, B2 = yol.B1, yol.B2                    # varsayilan PISCES, SCORPIO (yol.py; --b1 / --b2)
POSTER_TG = {'8x10': (2418, 3018), '11x14': (3318, 4218), '16x20': (4818, 6018)}
YAY_C, YAY_R = (3598.2, 4387.5), 2835.7     # posterdeki yay (olculdu: daire uydurma)
SONSUZ_KUTU = (3300, 7740, 4160, 8150)       # poster: x0, y0, x1, y1 (cekirdek 3410..4041 x 7848..8042, parlama dahil)
LW = np.array([0.299, 0.587, 0.114], np.float32)
OLCUM = {}


# ---------------- renk ----------------
def lab(rgb):
    return cv2.cvtColor((np.asarray(rgb, np.float32).reshape(-1, 1, 3) / 255), cv2.COLOR_RGB2Lab).reshape(-1, 3)


def rgb(L):
    return np.clip(cv2.cvtColor(np.asarray(L, np.float32).reshape(-1, 1, 3), cv2.COLOR_Lab2RGB).reshape(-1, 3) * 255, 0, 255)


def de00(L1, L2):
    L1, a1, b1 = L1; L2, a2, b2 = L2
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2); Cm = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cm ** 7 / (Cm ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p, h2p = np.degrees(np.arctan2(b1, a1p)) % 360, np.degrees(np.arctan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    dh = h2p - h1p
    if C1p * C2p == 0: dh = 0
    elif dh > 180: dh -= 360
    elif dh < -180: dh += 360
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2))
    Lpm, Cpm = (L1 + L2) / 2, (C1p + C2p) / 2
    hs = h1p + h2p
    if C1p * C2p == 0: hpm = hs
    elif abs(h1p - h2p) <= 180: hpm = hs / 2
    else: hpm = (hs + 360) / 2 if hs < 360 else (hs - 360) / 2
    T = 1 - 0.17 * np.cos(np.radians(hpm - 30)) + 0.24 * np.cos(np.radians(2 * hpm)) + 0.32 * np.cos(np.radians(3 * hpm + 6)) - 0.20 * np.cos(np.radians(4 * hpm - 63))
    dth = 30 * np.exp(-((hpm - 275) / 25) ** 2)
    Rc = 2 * np.sqrt(Cpm ** 7 / (Cpm ** 7 + 25 ** 7))
    SL = 1 + 0.015 * (Lpm - 50) ** 2 / np.sqrt(20 + (Lpm - 50) ** 2)
    SC = 1 + 0.045 * Cpm; SH = 1 + 0.015 * Cpm * T
    RT = -np.sin(np.radians(2 * dth)) * Rc
    return float(np.sqrt((dLp / SL) ** 2 + (dCp / SC) ** 2 + (dHp / SH) ** 2 + RT * (dCp / SC) * (dHp / SH)))


def cekirdek(a8):
    return cv2.erode((a8 > 242).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0


# ---------------- ana sembol altini ----------------
ANA = Image.open(ortak.ANA).convert('RGBA')
_ana = np.asarray(ANA)
_m = cekirdek(_ana[..., 3])
ANA_PIX = _ana[..., :3][_m].astype(np.float32)
ANA_LAB = np.median(lab(ANA_PIX), 0)
ANA_L = np.sort(lab(ANA_PIX)[:, 0])
# parlaklik sirasi -> renk tablosu (altin_pilot.pin_tablo ile ayni kurulum: 40 dilim ortalamasi)
_Ly = ANA_PIX @ LW
_q = np.percentile(_Ly, np.linspace(1, 99, 41))
TAB = np.array([ANA_PIX[(_Ly >= _q[i]) & (_Ly < _q[i + 1])].mean(0) for i in range(40)])
TAB_T = np.linspace(0, 1, 40)


def tablo_renk(t):
    t = np.clip(t, 0, 1)
    return np.stack([np.interp(t, TAB_T, TAB[:, c]) for c in range(3)], -1)


def kaydir_rgba(rgba_np):
    """RGBA katmanin cekirdek Lab ortancasini ana sembole kaydir (renk_uyum.py ile ayni; kenarda alfa kadar)."""
    a = rgba_np[..., 3].astype(np.float32) / 255
    m = cekirdek(rgba_np[..., 3])
    d = ANA_LAB - np.median(lab(rgba_np[..., :3][m]), 0)
    sec = a > 0.003
    L = lab(rgba_np[..., :3][sec]) + d[None] * a[sec][:, None]
    out = rgba_np.copy()
    out[..., :3][sec] = np.rint(rgb(L)).astype(np.uint8)
    return out, d


# ---------------- ogeler ----------------
def bbox_kirp(rgba, pad=8):
    x0, y0, x1, y1 = ortak.alfa_bbox(rgba)
    return rgba.crop((max(0, x0 - pad), max(0, y0 - pad), min(rgba.size[0], x1 + pad), min(rgba.size[1], y1 + pad))), (y1 - y0)


def isaret_katman(b):
    im = Image.open(os.path.join(ortak.KAYNAK, f'{b}.png')).convert('RGBA')
    k, h = bbox_kirp(im)
    once = de00(ANA_LAB, np.median(lab(np.asarray(k)[..., :3][cekirdek(np.asarray(k)[..., 3])]), 0))
    yeni, d = kaydir_rgba(np.asarray(k))
    OLCUM[f'isaret_{b}_kaynak_dE00'] = round(once, 2)
    return Image.fromarray(yeni), h


ANA_K, ANA_H = bbox_kirp(ANA)


def sonsuz_delta():
    """posterdeki magaza sonsuzu: zemin cikarilmis renk farki (parlama dahil) + cekirdek maskesi, ana altinina kaydirilmis."""
    P = ortak.poster()
    x0, y0, x1, y1 = SONSUZ_KUTU
    r = P[y0:y1, x0:x1].astype(np.float32)
    kenar = np.concatenate([r[:12].reshape(-1, 3), r[-12:].reshape(-1, 3), r[:, :12].reshape(-1, 3), r[:, -12:].reshape(-1, 3)])
    bg = np.median(kenar, 0)
    core = ((r[..., 0] - r[..., 2] > 60) & (r[..., 0] > 90))
    cm = cv2.erode(core.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    once = de00(ANA_LAB, np.median(lab(r[cm]), 0))
    # yalniz altin piksellerde Lab kaydirma (parlama farki korunur)
    w = np.clip((r[..., 0] - r[..., 2] - 20) / 60, 0, 1)
    d = ANA_LAB - np.median(lab(r[cm]), 0)
    L = lab(r.reshape(-1, 3)) + d[None] * w.reshape(-1, 1)
    r2 = rgb(L).reshape(r.shape)
    sonra = de00(ANA_LAB, np.median(lab(r2[cm]), 0))
    OLCUM['sonsuz_kaynak_dE00'] = round(once, 2); OLCUM['sonsuz_kaydirma_sonrasi_dE00'] = round(sonra, 2)
    delta = r2 - bg[None, None]
    # kutu kenarina dogru sifira yumusat (kesik kenar olmasin)
    h, wd = core.shape
    yy, xx = np.mgrid[0:h, 0:wd]
    kn = np.minimum(np.minimum(yy, h - 1 - yy), np.minimum(xx, wd - 1 - xx)).astype(np.float32)
    delta *= np.clip(kn / 25, 0, 1)[..., None]
    alfa = np.clip((r[..., 0] - bg[0]) / 150, 0, 1)
    return delta, alfa, ((x0 + x1) / 2, (y0 + y1) / 2)


def yay_profil():
    """posterdeki yayin enine kesiti (ustteki 200..340 derece): renk + alfa, d = -16..16 (poster px)."""
    P = ortak.poster().astype(np.float32)
    ds = np.arange(-18, 18.01, 0.5)
    cs = []
    for ang in range(200, 341, 2):
        t = math.radians(ang)
        cs.append([P[int(round(YAY_C[1] + (YAY_R + d) * math.sin(t))), int(round(YAY_C[0] + (YAY_R + d) * math.cos(t)))] for d in ds])
    cs = np.median(np.array(cs), 0)
    bg = (cs[:3].mean(0) + cs[-3:].mean(0)) / 2
    a = np.clip((cs[:, 0] - bg[0]) / (np.max(cs[:, 0]) - bg[0]) * 1.15, 0, 1)
    col = (cs - (1 - a[:, None]) * bg[None]) / np.maximum(a[:, None], 1e-3)
    col = np.where(a[:, None] > 0.05, col, cs.max(0))
    core = a > 0.9
    once = de00(ANA_LAB, np.median(lab(np.clip(col[core], 0, 255)), 0))
    d = ANA_LAB - np.median(lab(np.clip(col[core], 0, 255)), 0)
    col2 = rgb(lab(np.clip(col, 0, 255)) + d[None])
    OLCUM['yay_kaynak_dE00'] = round(once, 2)
    return ds, a, col2


def yazi_katman(metin, s):
    """Cinzel 500 alfa (punto 405 * s, 2x ust ornekleme) + keski egim golgesi + ana altin sira eslemesi + parlama. RGBA ve parlama."""
    ss = 2
    F = ImageFont.truetype(FONT, max(8, int(round(PUNTO * s * ss))))
    F.set_variation_by_axes([WGHT])
    bb = F.getbbox(metin)
    pad = int(90 * s * ss) + 4
    W, H = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    im = Image.new('L', (W, H), 0)
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), metin, font=F, fill=255)
    a = np.asarray(im).astype(np.float32) / 255
    d = cv2.distanceTransform((a > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    h = cv2.GaussianBlur(d, (0, 0), 0.6 * ss)
    gy, gx = np.gradient(h)
    n = np.dstack([-gx, -gy, np.full_like(gx, 0.9)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    l = np.array([-0.55, -0.65, 0.52]); l /= np.linalg.norm(l)
    dif = np.clip((n * l).sum(2), 0, 1)
    hv = l + np.array([0, 0, 1]); hv /= np.linalg.norm(hv)
    spe = np.clip((n * hv).sum(2), 0, 1) ** 24
    sh = 0.25 + 0.75 * dif + 0.5 * spe
    m = a > 0.5
    # parlaklik sirasi -> ana sembol altin dagilimi (sira esleme)
    t = np.zeros_like(sh)
    v = sh[m]
    t[m] = np.searchsorted(np.sort(v), v) / max(1, v.size - 1)
    col = tablo_renk(t)
    # kucult
    a2 = cv2.resize(a, (W // ss, H // ss), interpolation=cv2.INTER_AREA)
    c2 = cv2.resize(col * a[..., None], (W // ss, H // ss), interpolation=cv2.INTER_AREA) / np.maximum(a2[..., None], 1e-4)
    # parlama: poster isimlerinden olculdu (d 1-10 px: +21,+11,-2; 27 px ~%55; 47 px ~%20; 80 px 0), poster px -> s
    dd = cv2.distanceTransform((a2 < 0.5).astype(np.uint8), cv2.DIST_L2, 5) / s
    f = np.exp(-(np.maximum(dd - 6, 0) / 30) ** 2) * (a2 < 0.5)
    glow = f[..., None] * np.array([21, 11.5, -2], np.float32)
    rgba = np.dstack([np.clip(c2, 0, 255), a2 * 255]).astype(np.float32)
    return rgba, glow


# ---------------- tuval ----------------
ZEMIN_YAYSIZ = os.path.join(OUT, 'ara', 'zemin_yaysiz.png')


def zemin_yaysiz():
    if os.path.exists(ZEMIN_YAYSIZ):
        return np.asarray(Image.open(ZEMIN_YAYSIZ).convert('RGB'))
    P = ortak.poster()
    lab_, ad = ortak.bilesenler(P)
    z = ortak.temiz_zemin(P, lab_, ad, ['yay', 'cift', 'isaret_sol', 'isaret_sag', 'isim_sol', 'isim_sag', 'sonsuz', 'slogan'])
    # yildizlar: altin tonlu kucuk parilti pikselleri ana altinina kaydir (Lab, agirlik = sari fazlasi)
    zf = z.astype(np.float32)
    w = np.clip((zf[..., 0] - zf[..., 2] - 10) / 60, 0, 1)
    sel = w > 0
    core = (zf[..., 0] - zf[..., 2] > 70) & (zf[..., 0] > 120)
    if core.sum() > 20:
        once = de00(ANA_LAB, np.median(lab(zf[core]), 0))
        dlt = ANA_LAB - np.median(lab(zf[core]), 0)
        L = lab(zf[sel]) + dlt[None] * w[sel][:, None]
        zf[sel] = rgb(L)
        OLCUM['yildiz_kaynak_dE00'] = round(once, 2)
        OLCUM['yildiz_sonra_dE00'] = round(de00(ANA_LAB, np.median(lab(zf[core]), 0)), 2)
        OLCUM['yildiz_cekirdek_px'] = int(core.sum())
    z = np.clip(np.rint(zf), 0, 255).astype(np.uint8)
    Image.fromarray(z).save(ZEMIN_YAYSIZ)
    return z


class Panel:
    """Panel birimi u: genislik 7200 u (poster genisligi). Zemin posterin 4:5 kirpimi (y merkez 4800)."""
    def __init__(self, zemin, W, H):
        self.W, self.H, self.s = W, H, W / 7200
        rh = 7200 * H / W
        self.ya = int(round(4800 - rh / 2))
        self.Hu = rh
        bol = zemin[self.ya:self.ya + int(round(rh))]
        self.img = cv2.resize(bol, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
        self.olc = []

    def px(self, x, y):
        return x * self.s, y * self.s

    def rgba(self, rgba_img, cx, cy, h_u, ad):
        k = rgba_img
        olc = h_u * self.s / k.size[1]
        r = k.resize((max(1, round(k.size[0] * olc)), max(1, round(k.size[1] * olc))), Image.LANCZOS)
        X, Y = self.px(cx, cy)
        self._bindir(np.asarray(r).astype(np.float32), X, Y)
        self.olc.append(dict(oge=ad, buyutme=round(olc, 3), etkin_dpi=round(300 / olc) if olc > 1 else 300))

    def _bindir(self, r, X, Y, glow=None):
        h, w = r.shape[:2]
        x0, y0 = int(round(X - w / 2)), int(round(Y - h / 2))
        sx0, sy0 = max(0, -x0), max(0, -y0)
        dx0, dy0 = max(0, x0), max(0, y0)
        dx1, dy1 = min(self.W, x0 + w), min(self.H, y0 + h)
        if dx1 <= dx0 or dy1 <= dy0:
            return
        reg = self.img[dy0:dy1, dx0:dx1]
        rr = r[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]
        if glow is not None:
            reg += glow[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]
        a = rr[..., 3:4] / 255
        reg[:] = reg * (1 - a) + rr[..., :3] * a

    def yazi(self, metin, cx, cy):
        rgba, glow = yazi_katman(metin, self.s)
        X, Y = self.px(cx, cy)
        self._bindir(rgba, X, Y, glow)
        return rgba.shape[1] / self.s

    def sonsuz(self, cx, cy):
        delta, alfa, _ = SONSUZ
        h, w = alfa.shape
        nw, nh = max(1, round(w * self.s)), max(1, round(h * self.s))
        d = cv2.resize(delta, (nw, nh), interpolation=cv2.INTER_AREA)
        X, Y = self.px(cx, cy)
        x0, y0 = int(round(X - nw / 2)), int(round(Y - nh / 2))
        reg = self.img[y0:y0 + nh, x0:x0 + nw]
        reg += d[:reg.shape[0], :reg.shape[1]]

    def yay(self, cx, cy, R, a0=0, a1=360, uc=14):
        """daire yayi (u): aci goruntu koordinatinda (y asagi), a0 -> a1 derece; uclarda uc derece sonumle."""
        ds, a, col = YAY
        s = self.s
        X, Y, Rp = cx * s, cy * s, R * s
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        dist = (np.hypot(xx - X, yy - Y) - Rp) / s
        m = np.abs(dist) < ds[-1]
        if not m.any():
            return
        dv = dist[m]
        aa = np.interp(dv, ds, a)
        cc = np.stack([np.interp(dv, ds, col[:, c]) for c in range(3)], -1)
        # ince cizgi kucuk olcekte: alan ortalamasi icin profili s'ye gore genislet degil, alfa olcekte ayni (ince cizgi incelir)
        if not (a0 == 0 and a1 == 360):
            ang = (np.degrees(np.arctan2(yy[m] - Y, xx[m] - X)) - a0) % 360
            span = (a1 - a0) % 360 or 360
            f = np.clip(np.minimum(ang, span - ang) / uc, 0, 1) * (ang <= span)
            aa = aa * f
        # ust ornekleme yerine: s < 1 iken ince cizgi icin alfa yumusatma (alan ortalamasi yaklasimi)
        if s < 0.9:
            tam = np.zeros((self.H, self.W), np.float32); tam[m] = aa
            tam = cv2.GaussianBlur(tam, (0, 0), 0.35)
            aa = tam[m]
        reg = self.img[m]
        self.img[m] = reg * (1 - aa[:, None]) + cc * aa[:, None]

    def bitir(self):
        rs = np.random.default_rng(5)
        t = rs.random(self.img.shape, dtype=np.float32) - rs.random(self.img.shape, dtype=np.float32)
        return np.clip(np.rint(self.img + t), 0, 255).astype(np.uint8)


# ---------------- yerlesimler ----------------
SIGN_H = 2070
YAZI_Y = 7695          # poster isim satiri (7919) - kirpim ust (224)
SEMBOL_Y = 4080        # cift sembolu merkezi (4304 - 224)
YAY_Y = YAY_C[1] - 224


def ortak_yazi(p, cx, cy):
    """orta panel: 'PISCES  oo  SCORPIO'; aralik posterdeki gibi (isim - sonsuz arasi ~465 u)."""
    r1, _ = yazi_katman(B1, p.s); r2, _ = yazi_katman(B2, p.s)
    pad = 2 * (int(90 * p.s * 2) + 4) / 2 / p.s
    w1 = r1.shape[1] / p.s - pad; w2 = r2.shape[1] / p.s - pad
    wi = 631; g = 465
    top = w1 + g + wi + g + w2
    if top > 6600:     # sigmazsa birlikte kucult yok; aralik daralt
        g = max(250, (6600 - w1 - w2 - wi) / 2); top = w1 + g + wi + g + w2
    x = cx - top / 2
    p.yazi(B1, x + w1 / 2, cy)
    p.sonsuz(x + w1 + g + wi / 2, cy + 26)
    p.yazi(B2, x + w1 + g + wi + g + w2 / 2, cy)


def Y1(z, W, H, yazili):
    """mevcut yerlesim: her panelde posterdeki yay; yanlarda buyuk isaret, ortada cift sembolu."""
    out = []
    for rol in ('sol', 'orta', 'sag'):
        p = Panel(z, W, H)
        p.yay(YAY_C[0], YAY_Y, YAY_R, 137.5, 402.5, 14)
        if rol == 'orta':
            p.rgba(ANA_K, 3600, SEMBOL_Y, ANA_H, 'cift')
            if yazili: ortak_yazi(p, 3600, YAZI_Y)
        else:
            b = B1 if rol == 'sol' else B2
            p.rgba(ISARET[b][0], 3600, SEMBOL_Y, SIGN_H, b)
            if yazili: p.yazi(b, 3600, YAZI_Y)
        out.append(p)
    return out


def Y2(z, W, H, yazili):
    """tek buyuk yay: uc panele yayilan tek gokkusagi yay (uc panel yan yana, bosluk yok sayilir)."""
    Cx, Cy, R = 10800, 12200, 11600
    out = []
    for i, rol in enumerate(('sol', 'orta', 'sag')):
        p = Panel(z, W, H)
        p.yay(Cx - 7200 * i, Cy, R, 180, 360, 1)
        if rol == 'orta':
            p.rgba(ANA_K, 3600, 4300, ANA_H * 0.92, 'cift')
            if yazili: ortak_yazi(p, 3600, YAZI_Y)
        else:
            b = B1 if rol == 'sol' else B2
            p.rgba(ISARET[b][0], 3600, 5200, SIGN_H, b)
            if yazili: p.yazi(b, 3600, YAZI_Y)
        out.append(p)
    return out


def Y4(z, W, H, yazili):
    """madalyon: ogeler yukarida tam ince halka icinde, yazi altta."""
    out = []
    for rol in ('sol', 'orta', 'sag'):
        p = Panel(z, W, H)
        if rol == 'orta':
            p.yay(3600, 3500, 2500)
            p.rgba(ANA_K, 3600, 3500, ANA_H * 0.62, 'cift')
            if yazili: ortak_yazi(p, 3600, 7150)
        else:
            b = B1 if rol == 'sol' else B2
            p.yay(3600, 3500, 2500)
            p.rgba(ISARET[b][0], 3600, 3500, SIGN_H * 0.85, b)
            if yazili: p.yazi(b, 3600, 7150)
        out.append(p)
    return out


def Y6(z, W, H, yazili):
    """sembol + yay yalniz ortada; yanlarda yalniz buyuk isaret (yay yok), biraz daha buyuk."""
    out = []
    for rol in ('sol', 'orta', 'sag'):
        p = Panel(z, W, H)
        if rol == 'orta':
            p.yay(YAY_C[0], YAY_Y, YAY_R, 137.5, 402.5, 14)
            p.rgba(ANA_K, 3600, SEMBOL_Y, ANA_H, 'cift')
            if yazili: ortak_yazi(p, 3600, YAZI_Y)
        else:
            b = B1 if rol == 'sol' else B2
            p.rgba(ISARET[b][0], 3600, SEMBOL_Y, SIGN_H * 1.15, b)
            if yazili: p.yazi(b, 3600, YAZI_Y)
        out.append(p)
    return out


def Y7(z, W, H, yazili):
    """kucaklayan yaylar (oneri): solda '(' yayi, sagda ')' yayi, ortada tam halka; uc baski birlikte tek parantez gibi."""
    out = []
    for rol in ('sol', 'orta', 'sag'):
        p = Panel(z, W, H)
        if rol == 'orta':
            p.yay(3600, SEMBOL_Y, 2650)
            p.rgba(ANA_K, 3600, SEMBOL_Y, ANA_H * 0.80, 'cift')
            if yazili: ortak_yazi(p, 3600, YAZI_Y)
        else:
            b = B1 if rol == 'sol' else B2
            if rol == 'sol':
                p.yay(4600, SEMBOL_Y, 3700, 120, 240, 16)
            else:
                p.yay(2600, SEMBOL_Y, 3700, 300, 420, 16)
            p.rgba(ISARET[b][0], 3600, SEMBOL_Y, SIGN_H, b)
            if yazili: p.yazi(b, 3600, YAZI_Y)
        out.append(p)
    return out


def Y5(z, yazili):
    """dikey: uc yatay (14x11) baski alt alta; ustte sol burc + adi, ortada cift + ortak yazi, altta sag burc + adi."""
    W, H = 4218, 3318
    out = []
    for rol in ('sol', 'orta', 'sag'):
        p = PanelYatay(z, W, H)
        if rol == 'orta':
            p.yay(3600, 2650, 2100, 140, 400, 14)
            p.rgba(ANA_K, 3600, 2650, ANA_H * 0.62, 'cift')
            if yazili: ortak_yazi(p, 3600, 5000)
        else:
            b = B1 if rol == 'sol' else B2
            p.rgba(ISARET[b][0], 3600 if not yazili else 2300, 2830, SIGN_H * 0.8, b)
            if yazili: p.yazi(b, 5000, 2830)
        out.append(p)
    return out


class PanelYatay(Panel):
    def __init__(self, zemin, W, H):
        self.W, self.H, self.s = W, H, W / 7200
        rh = 7200 * H / W
        self.ya = int(round(4400 - rh / 2))
        self.Hu = rh
        bol = zemin[self.ya:self.ya + int(round(rh))]
        self.img = cv2.resize(bol, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
        self.olc = []


# ---------------- olcum ----------------
def olc_panel(ad, img):
    """paneldeki altin cekirdek pikseller: bilesen bazinda Lab ortancasi vs ana; dE00 listesi."""
    f = img.astype(np.float32)
    core = ((f[..., 0] - f[..., 2] > 60) & (f[..., 0] > 90)).astype(np.uint8)
    core = cv2.erode(core, np.ones((3, 3), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(core, 8)
    sonuc = []
    for i in range(1, n):
        if st[i, 4] < 150:
            continue
        L = np.median(lab(f[lb == i]), 0)
        sonuc.append(dict(kutu=[int(v) for v in st[i, :4]], px=int(st[i, 4]), dE00=round(de00(ANA_LAB, L), 2)))
    return sonuc


# ---------------- duvar / pano ----------------
def duvar(paneller_in, ad, W=2400, H=1800, dikey=False, basamak=False):
    """paneller_in: [(np, gen_in, yuk_in)]; acik duvar, ince golge, cercevesiz."""
    import mockup
    img = mockup.duvar(W, H)
    if dikey:
        px_in = H * 0.78 / sum(p[2] for p in paneller_in) / 1.06
        g = 0.9 * px_in
        toph = sum(p[2] for p in paneller_in) * px_in + g * 2
        y = (H - toph) / 2
        kut = []
        for im, gi, yi in paneller_in:
            w, h = gi * px_in, yi * px_in
            kut.append((int(W / 2 - w / 2), int(y), int(W / 2 + w / 2), int(y + h))); y += h + g
    else:
        px_in = W * 0.80 / (sum(p[1] for p in paneller_in) + 2 * 2.0)
        g = 2.0 * px_in
        topw = sum(p[1] for p in paneller_in) * px_in + g * 2
        x = (W - topw) / 2
        kut = []
        for i, (im, gi, yi) in enumerate(paneller_in):
            w, h = gi * px_in, yi * px_in
            yc = H * 0.47 + ((i - 1) * 0.12 * H if basamak else 0)
            kut.append((int(x), int(yc - h / 2), int(x + w), int(yc + h / 2))); x += w + g
    img *= mockup.golge(W, H, kut, kayma=(8, 12), blur=14, guc=0.35)[..., None]
    for (x0, y0, x1, y1), (im, _, _) in zip(kut, paneller_in):
        img[y0:y1, x0:x1] = np.asarray(Image.fromarray(im).resize((x1 - x0, y1 - y0), Image.LANCZOS)).astype(np.float32)
    return np.clip(np.rint(img), 0, 255).astype(np.uint8)


def duz_uclu(paneller_in, dikey=False, yuk=900):
    """duz uclu (duvarsiz): koyu ayrac ile yan yana / alt alta, ayni inc olcegi."""
    if dikey:
        px_in = yuk / 11
        ims = [np.asarray(Image.fromarray(im).resize((int(gi * px_in), int(yi * px_in)), Image.LANCZOS)) for im, gi, yi in paneller_in]
        g = 24; Wt = max(i.shape[1] for i in ims) + 2 * g; Ht = sum(i.shape[0] for i in ims) + g * 4
        c = np.full((Ht, Wt, 3), 245, np.uint8); y = g
        for i in ims:
            x = (Wt - i.shape[1]) // 2; c[y:y + i.shape[0], x:x + i.shape[1]] = i; y += i.shape[0] + g
        return c
    px_in = yuk / 14
    ims = [np.asarray(Image.fromarray(im).resize((int(gi * px_in), int(yi * px_in)), Image.LANCZOS)) for im, gi, yi in paneller_in]
    g = 24; Ht = max(i.shape[0] for i in ims) + 2 * g; Wt = sum(i.shape[1] for i in ims) + g * 4
    c = np.full((Ht, Wt, 3), 245, np.uint8); x = g
    for i in ims:
        y = (Ht - i.shape[0]) // 2; c[y:y + i.shape[0], x:x + i.shape[1]] = i; x += i.shape[1] + g
    return c


def birlestir(duvar_np, duz_np, baslik=None):
    """Y?_x.jpg: ustte duvar gorunumu (kare degil), altta duz uclu."""
    W = duvar_np.shape[1]
    d = np.asarray(Image.fromarray(duz_np).resize((W, int(duz_np.shape[0] * W / duz_np.shape[1])), Image.LANCZOS))
    return np.vstack([duvar_np, np.full((12, W, 3), 255, np.uint8), d])


if __name__ == '__main__':
    t0 = time.time()
    Z = zemin_yaysiz()
    ISARET = {b: isaret_katman(b) for b in (B1, B2)}
    for b in (B1, B2):
        a = np.asarray(ISARET[b][0])
        OLCUM[f'isaret_{b}_kaydirma_sonrasi_dE00'] = round(de00(ANA_LAB, np.median(lab(a[..., :3][cekirdek(a[..., 3])]), 0)), 2)
    SONSUZ = sonsuz_delta()
    YAY = yay_profil()
    W, H = POSTER_TG['11x14']
    W8, H8 = POSTER_TG['8x10']
    KAYIT = {}
    tanim = {
        'Y1': ('Mevcut yerlesim: her baskida poster yayi; yanlarda burc isareti, ortada cift sembolu.', lambda y: Y1(Z, W, H, y), [(11, 14)] * 3, {}),
        'Y2': ('Tek buyuk yay: uc baskiya yayilan tek altin yay; isaretler yayin altinda.', lambda y: Y2(Z, W, H, y), [(11, 14)] * 3, {}),
        'Y3': ('Orta buyuk, yanlar kucuk: orta 11x14 (sembol), yanlar 8x10 (isaret).', None, [(8, 10), (11, 14), (8, 10)], {}),
        'Y4': ('Madalyon: ogeler ustte ince tam halka icinde, yazi altta.', lambda y: Y4(Z, W, H, y), [(11, 14)] * 3, {}),
        'Y5': ('Dikey: uc yatay 14x11 baski alt alta (dar duvar, koridor).', lambda y: Y5(Z, y), [(14, 11)] * 3, dict(dikey=True)),
        'Y6': ('Yay yalniz ortada: orta sembol + yay; yanlarda yalniz buyuk isaret.', lambda y: Y6(Z, W, H, y), [(11, 14)] * 3, {}),
        'Y7': ('Kucaklayan yaylar (oneri): solda "(", sagda ")", ortada tam halka; uc baski tek butun.', lambda y: Y7(Z, W, H, y), [(11, 14)] * 3, {}),
    }

    def Y3(y):
        sol = Y1(Z, W8, H8, y)[0]; sag = Y1(Z, W8, H8, y)[2]; orta = Y1(Z, W, H, y)[1]
        return [sol, orta, sag]
    tanim['Y3'] = (tanim['Y3'][0], Y3, tanim['Y3'][2], {})

    import sys
    sec = sys.argv[1].split(',') if len(sys.argv) > 1 else list(tanim)
    jy = os.path.join(OUT, 'OLCUM.json')
    if os.path.exists(jy):
        KAYIT.update(json.load(open(jy, encoding='utf-8')))
    for k in sec:
        acik, fn, boy, ops = tanim[k]
        for yazili in ((False, True) if len(sys.argv) < 3 else [sys.argv[2] == 'yazili']):
            ek = 'yazili' if yazili else 'bos'
            ps = fn(yazili)
            for rol, p in zip(('sol', 'orta', 'sag'), ps):
                im = p.bitir()
                Image.fromarray(im).save(os.path.join(OUT, 'panel', f'{k}_{ek}_{rol}.png'))
                KAYIT[f'{k}_{ek}_{rol}'] = dict(boyut=list(im.shape[1::-1]), ogeler=p.olc, altin_dE00=olc_panel(k, im))
            print(k, ek, round(time.time() - t0), 'sn', flush=True)
            KAYIT['_olcum'] = OLCUM
            json.dump(KAYIT, open(jy, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    KAYIT['_olcum'] = OLCUM
    KAYIT['_ana_lab'] = [round(float(v), 2) for v in ANA_LAB]
    json.dump(KAYIT, open(os.path.join(OUT, 'OLCUM.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('OLCUM', OLCUM, 'sure', round(time.time() - t0))
