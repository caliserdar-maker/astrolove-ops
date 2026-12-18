# Kusur denemesi (18 Ara, Merkez gorevi B madde 4 + leke kapisi bilinen FAIL): uretim ciktisina olculu kusur ekler, kapi j yeniden kosulur.
# Kullanim: kusur_ekle.py IS_KLASORU SAYFA.jpg ALFA.npz MOD PARAM CIKTI.json
#   MOD kum  : tagline + cember cekirdeginde parlaklik grenu; PARAM = hedef ince doku carpani (deneme 1 kumlanmasi ~4x)
#   MOD leke : kalin ogelerde (kucuk1/2, sonsuz, isim1/2) 6 px Gauss leke alani; PARAM = genlik (L* birimi, std)
#   MOD La / Lb: PW L kapisi kolu (a: esleme oncesi sayfa, b: esleme sonrasi sayfa) icin kucuk1, isim1, cember'de oge ici (alfa > 127) duz 10 L* leke;
#                PARAM = kucuk (alan 1.2 x L esigi 0.5*kalinlik^2) | orta (4 x esik) | buyuk (oge ici alanin %20'si); merkez = alfa uzaklik en buyuk nokta
#   MOD tek  : (Merkez 18 Ara 1a) kalin ogeler + tagline + cemberde oge basina TEK leke (isaret ogeden ogeye -/+); PARAM = GENLIK_BOY_YER (orn. 8_kucuk_eksen; yer eksen | sirt | kenar):
#              kucuk = Gauss sigma 4, orta = Gauss sigma kalinlik/2, buyuk = oge ici alanin %20'si duz (2 px yumusak kenar); eksen = alfa uzaklik en buyuk nokta,
#              sirt = cizgi ortasinda ondan en uzak nokta, kenar = sirta en yakin cekirdek kenari
#   MOD kay  : (Merkez 18 Ara F1 sarti) kaydirma formul kapisi bilinen FAIL: 7 ogeye alfa agirlikli L* kaydirma bozulmasi; PARAM = +2 | -2 (L*) |
#              yok (renk_uyum kaydirmasi geri alinir: -a * d, d = doku_esle.girdi_beklenen(KUSUR_ONCE kaynak sayfa) formul kaydirmasi)
#   MOD yerel: kalin ogeler + cember cekirdeginde oge basina 3 tek leke (Gauss sigma 4 px, ~12 px cap; 2 koyu + 1 acik); PARAM = tepe genlik (L*)
# Sayfa yerinde yazilir (IS klasoru kopyadir). Kusur yalniz alfa > 0.5 icinde; JPEG kaynagin niceleme tablolariyla, 4:4:4.
import sys, os, json, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, os.environ['DE_YOL']); import doku_esle as de
IS, sayfa, alfa, mod, par, cikti = sys.argv[1:7]; par = par if mod in ('La', 'Lb', 'tek', 'kay') else float(par)
z = np.load(alfa); K = {str(n): (int(x), int(y)) for (x, y), n in zip(z['_konum'], z['_ad'])}
P = np.asarray(Image.open(sayfa).convert('RGB')).astype(np.float32)
rng = np.random.default_rng(20261218); rap = {}
if mod == 'kay' and par == 'yok': _dk = de.girdi_beklenen(np.asarray(Image.open(os.environ['KUSUR_ONCE']).convert('RGB')), z, K)[1]


def Lince(reg, a):
    Lr = de._Lharita(reg); return de.ince(Lr, de.cekirdek(a))


ogeler = ('kucuk1', 'isim1', 'cember') if mod in ('La', 'Lb') else ('kucuk1', 'kucuk2', 'sonsuz', 'isim1', 'isim2', 'tagline', 'cember') if mod in ('tek', 'kay') else ('tagline', 'cember') if mod == 'kum' else ('kucuk1', 'kucuk2', 'sonsuz', 'isim1', 'isim2') + (('cember',) if mod == 'yerel' else ())
for ad in ogeler:
    if ad not in K: continue
    x, y = K[ad]; a = np.asarray(z[ad]); h, w = a.shape; reg = P[y:y + h, x:x + w].copy(); m = (de._alfa01(a) > 0.5).astype(np.float32)
    if mod == 'kum':
        once = Lince(reg, a); N = rng.standard_normal((h, w)).astype(np.float32); lo, hi = 0.0, 60.0
        for _ in range(18):                                            # sigma ikili arama: ince(sonra) / ince(once) = par
            s_ = (lo + hi) / 2; r_ = np.clip(reg + (s_ * N * m)[..., None], 0, 255)
            lo, hi = (s_, hi) if Lince(r_, a) / once < par else (lo, s_)
        reg = np.clip(reg + (((lo + hi) / 2) * N * m)[..., None], 0, 255); rap[ad] = dict(sigma_rgb=round((lo + hi) / 2, 2), ince_once=round(once, 3), ince_sonra=round(Lince(reg, a), 3))
    elif mod in ('La', 'Lb'):
        mm = np.asarray(a) > 127; dt = cv2.distanceTransform(mm.astype(np.uint8), cv2.DIST_L2, 5); ic = dt > 3
        kal = float(np.median(dt[mm])) * 2; esik = 0.5 * kal * kal; hedef = dict(kucuk=1.2 * esik, orta=4 * esik, buyuk=0.2 * ic.sum())[par]
        cy, cx = np.unravel_index(np.argmax(dt), dt.shape); yy, xx = np.mgrid[0:h, 0:w]; d2 = (yy - cy) ** 2 + (xx - cx) ** 2; rr = 1.0
        while ((d2 <= rr * rr) & ic).sum() < hedef and rr < max(h, w): rr += 1
        Lr = de._Lharita(reg); Lr[..., 0] = np.clip(Lr[..., 0] + 10.0 * ((d2 <= rr * rr) & mm), 0, 100)
        reg = np.clip(cv2.cvtColor(Lr, cv2.COLOR_Lab2RGB) * 255, 0, 255)
        rap[ad] = dict(boy=par, alan_px=int(((d2 <= rr * rr) & ic).sum()), esik_px=int(esik), merkez=[int(cx), int(cy)], yaricap=rr)
    elif mod == 'tek':                                                 # Merkez 18 Ara (1a): esleme ciktisina oge basina TEK leke; PARAM = genlik_boy
        A_, boy, nerede = par.split('_'); A_ = float(A_); sg = -1.0 if ogeler.index(ad) % 2 == 0 else 1.0   # isaret ogeden ogeye degisir
        mm = np.asarray(a) > 127; dt = cv2.distanceTransform(mm.astype(np.uint8), cv2.DIST_L2, 5); kal = float(np.median(dt[mm])) * 2
        cz = de.cekirdek(a); cz = cz if cz.any() else mm; yy, xx = np.mgrid[0:h, 0:w]
        ey, ex = np.unravel_index(np.argmax(dt), dt.shape)                  # eksen: alfa uzakliginin en buyuk noktasi (bizotaj birlesimi)
        if nerede == 'eksen': cy, cx = ey, ex
        else:
            sirt = cz & (dt >= cv2.dilate(dt, np.ones((3, 3), np.uint8)) - 1e-3) & (dt >= 3)   # sirt: uzaklik donusumunun yerel en buyukleri
            sy, sx = np.nonzero(sirt)                                                         #   (cizgi ekseni); en kalin noktadan en uzak olan
            if len(sy) == 0: sy, sx = np.nonzero(cz)
            i_ = int(np.argmax((sy - ey) ** 2 + (sx - ex) ** 2)); cy, cx = int(sy[i_]), int(sx[i_])
            if nerede == 'kenar':                                                     # kenar: sirt noktasina en yakin, cekirdekte en ince yer
                ky, kx = np.nonzero(cz & (dt <= dt[cz].min() + 1.0)); i_ = int(np.argmin((ky - cy) ** 2 + (kx - cx) ** 2)); cy, cx = int(ky[i_]), int(kx[i_])
        d2 = ((yy - cy) ** 2 + (xx - cx) ** 2).astype(np.float32)
        if boy == 'kucuk': g = np.exp(-d2 / (2 * 4.0 ** 2)); rr = 4.0                       # ~12 px Gauss (sigma 4)
        elif boy == 'orta': rr = max(kal / 2, 4.0); g = np.exp(-d2 / (2 * rr ** 2))         # cizgi kalinligi olcegi (sigma = kalinlik / 2)
        else:                                                                                 # buyuk: oge ici alanin %20'si, 2 px yumusak kenarli duz leke
            ic = dt > 3; rr = 1.0
            while ((d2 <= rr * rr) & ic).sum() < 0.2 * ic.sum() and rr < max(h, w): rr += 1
            g = cv2.GaussianBlur((d2 <= rr * rr).astype(np.float32), (0, 0), 2.0)
        Lr = de._Lharita(reg); Lr[..., 0] = np.clip(Lr[..., 0] + sg * A_ * g.astype(np.float32) * m, 0, 100)
        reg = np.clip(cv2.cvtColor(Lr, cv2.COLOR_Lab2RGB) * 255, 0, 255); rap[ad] = dict(genlik_L=A_ * sg, boy=boy, yer=nerede, uzaklik=round(float(dt[cy, cx]), 1), merkez=[int(cx), int(cy)], olcek=round(float(rr), 1), kalinlik=round(kal, 1))
    elif mod == 'kay':                                                 # kaydirma bozulmasi (alfa agirlikli, renk_uyum ile ayni sec = a > 0.003)
        al = de._alfa01(a); sec = al > 0.003; Lr = de.lab(reg[sec])
        dd = -np.asarray(_dk[ad], np.float32) if par == 'yok' else np.array([float(par), 0, 0], np.float32)
        if par == 'yok' and ad not in _dk: rap[ad] = dict(atlandi='d yok'); continue
        Lr += dd[None] * al[sec][:, None]; reg[sec] = de.rgb(Lr); rap[ad] = dict(kaydirma_Lab=np.round(dd, 3).tolist())
    elif mod == 'yerel':
        Lr = de._Lharita(reg); dt = cv2.distanceTransform((de._alfa01(a) > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        ys, xs = np.nonzero(de.cekirdek(a) & (dt >= 8)); yy, xx = np.mgrid[0:h, 0:w]; yer = []
        if len(ys) == 0: rap[ad] = dict(atlandi='uygun yer yok'); continue
        for i_, sg in zip(rng.choice(len(ys), 3, replace=False), (-1, -1, 1)):
            cy, cx = int(ys[i_]), int(xs[i_]); yer.append([cx, cy, sg])
            Lr[..., 0] += sg * par * np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / (2 * 4.0 ** 2)).astype(np.float32) * m
        Lr[..., 0] = np.clip(Lr[..., 0], 0, 100)
        reg = np.clip(cv2.cvtColor(Lr, cv2.COLOR_Lab2RGB) * 255, 0, 255); rap[ad] = dict(genlik_L=par, yer=yer)
    else:
        F = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 6.0); F /= max(F.std(), 1e-6)
        Lr = de._Lharita(reg); lo_ = de.leke(reg, a)
        Lr[..., 0] = np.clip(Lr[..., 0] + par * F * m, 0, 100)
        reg = np.clip(cv2.cvtColor(Lr, cv2.COLOR_Lab2RGB) * 255, 0, 255); rap[ad] = dict(genlik_L=par, leke_once=round(lo_, 4), leke_sonra=round(de.leke(reg, a), 4))
    P[y:y + h, x:x + w] = reg
Q_ = Image.open(sayfa).quantization                                  # ayni niceleme tablolari (yeniden kodlama greni olcuyu bozmasin)
Image.fromarray(np.round(P).astype(np.uint8)).save(sayfa, qtables=Q_, subsampling=0)
json.dump(dict(mod=mod, param=par, ogeler=rap), open(cikti, 'w'), indent=1); print('KUSUR', mod, par, json.dumps(rap))
