"""Uclu set Y7 v4 (KARARLAR_20261219_40; Y7 v3 ONAYLI uzerine):
 1) yan yaylarin sivri ucundan sonra cember boyunca kalan soluk kil iz kaldirildi (set3_v2.YAY_IZ_DUZELT)
 2) ortadaki posterin mesaj satiri = canli cift poster motorunun tagline'i: EB Garamond Italic, wght 400, 372 u (7200 genislik),
    yazildigi gibi (buyuk harfe cevrilmez), harf araligi yok, ortada; sigmazsa 4 u adimla kuculur (KENAR 700)
    (alfa_leke_kontrol/motor_gpt/olustur_alfa_sablon.py:23-24,105-111). Ornek mesaj canli galeri ornegi:
    "It Began With a Kiss in the Rain" (u2/repo/docs/CL_GALERI_HATA_KAYDI_20260927.md:9,31).
    Yer: posterdeki taban (9271) 11x14 kirpimin altina dusuyor (panel alti 9376 poster birimi); bu yuzden taban yan panellerdeki
    isim satiri tabanina hizalanir (uclu sette tek satir cizgisi).
 3) 6 renk (KARARLAR_20261219_29 / _40): Midnight Blue (onayli zemin aynen), Deep Black, Pure White, Burgundy Night, Emerald Night,
    Light Cream. Zemin: onayli gece mavisi zeminin yumusak gradyani hedef renge (bg1 merkez .. bg2 kenar, TAKVIM ortak.py:54-64)
    tasinir; krem yildizlar yalniz koyu zeminlerde (takvim kurali). Altin ogeler her renkte ayni (canli poster ile ayni).
    Kontrast kapisi (takvim renk.py): altin/zemin WCAG >= 1.5.
 Altin katman zeminden bagimsiz: her panel bir kez boyanir, 6 zemine bindirilir; her renkte doku_esle + j kapisi + bilinen-FAIL ayri.
Kullanim: python y7_v4.py --isaret-dizin DIR [--surum bos,burc,isim] [--rol sol,orta,sag] [--renk MB,DB,PW,BN,EN,LC]
          [--isim1 OLIVIA --isim2 LIAM --b1 PISCES --b2 SCORPIO --mesaj "..."] | --pano
Depo kopyasi (scripts/uclu_set, KARARLAR_20261219_43): yollar yol.py (ortam degiskeni; varsayilan laptop duzeni). Siparis parametreleri
(isimler, burclar, mesaj) CLI'dan; varsayilanlar onayli ornek (OLIVIA / LIAM, PISCES / SCORPIO, canli galeri tagline'i). --b1/--b2:
sol / sag burc; cift sembolu <UCLU_KOK>/kaynak/<CIFT>_ana.png (CIFT alfabetik) ve motor renk haritasi o ciftten okunur; zemin
(deneme18/ara/zemin_yaysiz.png) ciftten bagimsiz kullanilir. CI: scripts/uclu_set/ci_y7.py (kisisel-pilot kosucusu)."""
import argparse, json, math, os, sys, time
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yol  # noqa: E402
yol.cift_argv(sys.argv)                               # --b1 / --b2: set3_deneme ana sembolu ice alirken yukler (once)
import set3_v2 as V  # noqa: E402

S3, DK, ortak, B2 = V.S3, V.DK, V.ortak, V.B2
AT, DE, EC = V.AT, V.DE, V.EC
CIK = yol.CIKTI_Y7
W, H = S3.POSTER_TG['11x14']
R_E = 2650
ISIM = ('OLIVIA', 'LIAM')
MESAJ = 'It Began With a Kiss in the Rain'
TAG_FONT = os.path.join(yol.MD, 'font', 'EBGaramond-Italic.ttf')     # yerelde ayni dosya (kod/../../eclips/motor_gpt/font)
TAG_PUNTO, TAG_WGHT, KENAR = 372, 400, 700
ISIM_CAP_H = 298                                      # Cinzel buyuk harf yuksekligi (poster, olustur_alfa_sablon.py:23)
ETIKET = {'bos': 'Yazısız', 'burc': 'Burç adları yazılı', 'isim': 'İsimler ve mesaj'}
# kod: (Ingilizce ad, Turkce etiket, bg1 merkez, bg2 kenar, koyu)
RENK = {'MB': ('Midnight Blue', 'Gece Mavisi', (18, 26, 60), (6, 10, 30), True),
        'DB': ('Deep Black', 'Derin Siyah', (20, 20, 22), (6, 6, 8), True),
        'PW': ('Pure White', 'Saf Beyaz', (252, 252, 252), (244, 244, 244), False),
        'BN': ('Burgundy Night', 'Bordo Gece', (84, 20, 38), (40, 5, 16), True),
        'EN': ('Emerald Night', 'Zümrüt Gece', (12, 56, 46), (2, 24, 20), True),
        'LC': ('Light Cream', 'Açık Krem', (250, 245, 233), (246, 239, 224), False)}
ALTIN_ORT = (214, 159, 56)                            # TAKVIM ortak.py:241 (ozgun sembol ortalamasi)
KONTRAST_ESIK = 1.5


# ---- eclips saat-3 dikisi (Merkez 19 Ara, TK2b bulgusu). Kaynak: TAKVIM_2027_ALTERNATIF_20261219/kod/k1v2.py:22-67 ve test_dikis.py
# (aynen alindi). Motor 'cember' kaynak alfasi aci 0'da basamak yapar (~2 px). Duzeltme yalniz bu surecte, bayrakla:
# centik='yumusak' + dikis satiri dogrusal ara deger; alfa dikis kapisi DIKIS_ESIK (poster px) + bilinen-FAIL (ozgun kaynak FAIL olmali);
# goruntu dikis kapisi: son JPEG'de sag uc ust/alt satir genislik farki <= GORUNTU_ESIK (eski v3 orta paneli bilinen-FAIL).
DIKIS_YUMUSAT = True
DIKIS_ESIK = 1.5
GORUNTU_ESIK = 0.8
_ec_kaynak_ozgun = EC.eclips_kaynak
DIKIS_OLCU = {}


def dikis_duzelt(a2, px2, py2, C, n=2):
    cx, cy, R = C['cx'] - px2, C['cy'] - py2, C['R']
    yc, x0 = int(math.floor(cy)), int(cx + R * 0.98)
    b = a2.astype(np.float32).copy(); up, dn = b[yc - n, x0:].copy(), b[yc + n, x0:].copy()
    for y in range(yc - n + 1, yc + n):
        w = (y - (yc - n)) / (2 * n); b[y, x0:] = up * (1 - w) + dn * w
    return np.clip(np.round(b), 0, 255).astype(np.uint8)


def dikis_adim(a2, px2, py2, C):
    cx, cy, R = C['cx'] - px2, C['cy'] - py2, C['R']; A = a2.astype(np.float32) / 255; out = []
    ds = np.arange(-30, 30, 0.25)
    for deg in np.arange(-4, 4.01, 0.25):
        t = math.radians(deg)
        xs = (cx + (R + ds) * math.cos(t) - 0.5).astype(np.float32); ys = (cy + (R + ds) * math.sin(t) - 0.5).astype(np.float32)
        out.append(float(cv2.remap(A, xs[None], ys[None], cv2.INTER_LINEAR)[0].sum() * 0.25))
    return float(np.abs(np.diff(out)).max())


def _ec_kaynak_yumusak(md, carpan):
    a1, px, py, C = _ec_kaynak_ozgun(md, 1.0)
    if carpan == 1.0:
        return a1, px, py, C
    a2, px2, py2 = AT.halka_kalinlastir(a1, px, py, C, carpan, centik='yumusak')
    a2 = dikis_duzelt(a2, px2, py2, C)
    adim = dikis_adim(a2, px2, py2, C)
    if adim > DIKIS_ESIK:
        raise SystemExit(f'DUR dikis kapisi FAIL: en buyuk adim {adim:.2f} > {DIKIS_ESIK}')
    DIKIS_OLCU['duzeltilmis_adim'] = round(adim, 3)
    return a2, px2, py2, C


def dikis_bilinen_fail():
    a1, px, py, C = _ec_kaynak_ozgun(V.MD, 1.0)
    a_oz, px2, py2 = AT.halka_kalinlastir(a1, px, py, C, V.CARPAN)
    d = dikis_adim(a_oz, px2, py2, C)
    DIKIS_OLCU['ozgun_adim_bilinen_fail'] = round(d, 3)
    if d <= DIKIS_ESIK:
        raise SystemExit(f'DUR dikis kapisi bilinen-FAIL yakalanmadi: ozgun adim {d:.2f} <= {DIKIS_ESIK}')


def _satir_gen(L, y, x0, x1):
    row = L[y, x0:x1].astype(np.float32); bg = np.median(np.r_[row[:6], row[-6:]]); pk = row.max()
    return float(np.clip((row - bg) / max(pk - bg, 1), 0, 1).sum())


def dikis_goruntu(yol, cx, cy, R):
    """son JPEG: sag uc (aci 0) ust/alt satir genislik farki; sol uc kontrol (test_dikis.py goruntu_adim)."""
    L = np.asarray(Image.open(yol).convert('L'))
    sonuc = {}
    for ad, xc in (('sag', cx + R), ('sol', cx - R)):
        x0, x1 = int(xc - 25), int(xc + 25)
        ust = np.mean([_satir_gen(L, y, x0, x1) for y in range(int(cy) - 8, int(cy) - 2)])
        alt = np.mean([_satir_gen(L, y, x0, x1) for y in range(int(cy) + 3, int(cy) + 9)])
        sonuc[ad] = round(abs(ust - alt), 2)
    sonuc['PASS'] = sonuc['sag'] <= GORUNTU_ESIK
    return sonuc


def dikis_goruntu_panel(yol):
    s = W / 7200
    return dikis_goruntu(yol, 3600 * s, S3.SEMBOL_Y * s, R_E * s)


def wcag(c1, c2):
    def L(c):
        v = [x / 255.0 for x in c]
        v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    a, b = sorted((L(c1), L(c2)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def zemin_renk(img, kod):
    """onayli gece mavisi panel zemini -> hedef renk. MB aynen. Yumusak gradyan (t: 1 merkez, 0 kenar) korunur; krem yildizlar
    (zemin - yumusak artik) yalniz koyu zeminde eklenir."""
    if kod == 'MB':
        return img.copy()
    _, _, bg1, bg2, koyu = RENK[kod]
    f = img.astype(np.float32)
    yum = cv2.GaussianBlur(f, (0, 0), 40)
    Ly = yum.mean(2)
    lo, hi = np.percentile(Ly, 0.5), np.percentile(Ly, 99.5)
    t = np.clip((Ly - lo) / max(hi - lo, 1e-6), 0, 1)[..., None]
    out = np.float32(bg2) + t * (np.float32(bg1) - np.float32(bg2))
    if koyu:
        art = np.clip(f - yum, 0, None)
        out = out + art
    rng = np.random.default_rng(7)
    out = out + rng.normal(0, 0.7, out.shape[:2]).astype(np.float32)[..., None]
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def tag_oge(ad, metin, taban_u, s):
    k = max(1, int(math.ceil(1.0 / s - 1e-9)))
    tp = TAG_PUNTO

    def yaz(tp):
        F = ImageFont.truetype(TAG_FONT, max(8, int(round(tp * s * k))))
        F.set_variation_by_axes([TAG_WGHT])
        b = F.getbbox(metin, anchor='ls')
        pad = 6 * k
        im = Image.new('L', (b[2] - b[0] + 2 * pad, b[3] - b[1] + 2 * pad), 0)
        ImageDraw.Draw(im).text((pad - b[0], pad - b[1]), metin, font=F, fill=255, anchor='ls')
        return np.asarray(im).astype(np.float32) / 255.0, pad - b[1]
    a, tb = yaz(tp)
    while True:
        ys, xs = np.nonzero(a > 0.5)
        if (xs.max() + 1 - xs.min()) / (s * k) <= 7200 - 2 * KENAR:
            break
        tp -= 4
        a, tb = yaz(tp)
    ys, xs = np.nonzero(a > 0.5)
    h_u = (ys.max() + 1 - ys.min()) / (s * k)
    cy_u = taban_u + ((ys.min() + ys.max() + 1) / 2.0 - tb) / (s * k)       # murekkep kutusu merkezi (taban referansli)
    o = B2.alfa_oge(ad, 'yazi', a, h_u * s, 3600 * s, cy_u * s, k)
    return o, dict(metin=metin, font='EBGaramond-Italic wght 400', punto_u=tp, taban_u=round(taban_u, 1), k=k)


class Panel3(V.Panel2):
    def mesaj(self, metin, taban_u):
        self.is_.append(('mesaj', (metin, taban_u)))

    def ogeler(self):
        tag = [ar for tur, ar in self.is_ if tur == 'mesaj']
        self.is_ = [(t, ar) for t, ar in self.is_ if t != 'mesaj']
        ogs, bil = super().ogeler()
        for i, ar in enumerate(tag):
            ad = 'mesaj' if i == 0 else f'mesaj{i + 1}'
            o, b = tag_oge(ad, ar[0], ar[1], self.s)
            o = V.kirp(o, self.W, self.H)
            if o is not None:
                ogs.append(o); bil[ad] = b
        return ogs, bil

    def bitir_cok(self, zeminler):
        """altin boyama bir kez; her zeminde bindir + doku_esle + j kapisi (+ eslemesiz bilinen-FAIL). -> {kod: (U, bilgi)}"""
        s = self.s
        mt, hr = V.Panel2.MT, V.Panel2.HR
        if self.sem is not None:
            ref = self.sem[0]
        else:
            olc = S3.ANA_H * s / S3.ANA_K.size[1]
            ref = S3.ANA_K.resize((max(1, round(S3.ANA_K.size[0] * olc)), max(1, round(S3.ANA_K.size[1] * olc))), Image.LANCZOS)
        r_np = np.asarray(ref).astype(np.float32)
        r_rgb, r_a = r_np[..., :3], r_np[..., 3] / 255.0
        Lana = np.median(EC.lab(r_rgb[r_a >= 0.9]), 0)
        D_ana = AT.yari_kal(r_a)
        T = DE.ana_tablo(r_rgb.copy(), {'ana': B2.a8(r_a)}, {'ana': (0, 0)})
        ogs, bil = self.ogeler()
        boya_l = AT.altin_ogeler(mt, ogs, hr['har'], hr['qa_goz'], Lana, D_ana)
        for o in ogs:
            o.pop('kaynak', None)
        for b_ in boya_l:
            b_['x'] += V.PADC; b_['y'] += V.PADC
        z, K = {}, {}
        for o in ogs + self.yap:
            A_, x_, y_ = o['A'], o['x'], o['y']
            c0, r0 = max(0, -x_), max(0, -y_)
            c1, r1 = min(A_.shape[1], self.W - x_), min(A_.shape[0], self.H - y_)
            if c1 <= c0 or r1 <= r0:
                continue
            z[o['ad']] = B2.a8(A_[r0:r1, c0:c1]); K[o['ad']] = (x_ + c0, y_ + r0)
        adlar = [o['ad'] for o in ogs + self.yap if o['ad'] in z]
        ince = {a for a in adlar if a.startswith('yay')}
        sonuc = {}
        for kod, img in zeminler.items():
            taban = cv2.copyMakeBorder(img, V.PADC, V.PADC, V.PADC, V.PADC, cv2.BORDER_REFLECT_101)

            def bindir(esle):
                tv = AT.boya(taban, boya_l)[V.PADC:V.PADC + self.H, V.PADC:V.PADC + self.W]
                ti = Image.fromarray(np.ascontiguousarray(tv))
                zz, KK = dict(z), dict(K)
                if self.sem is not None:
                    r, sx, sy = self.sem
                    ti.paste(r, (sx, sy), r)
                for o in self.yap:
                    ti.paste(o['img'], (o['x'], o['y']), o['img'])
                if self.sem is not None:
                    zz['ana'] = B2.a8(np.asarray(r)[..., 3] / 255.0); KK['ana'] = (sx, sy)
                P = np.asarray(ti.convert('RGB')).astype(np.float32)
                rap = DK.doku_esle(P, z, K, adlar, T) if esle else {}
                return np.clip(np.rint(P), 0, 255).astype(np.uint8), rap, zz, KK

            def kapi(U, zz, KK):
                Q = DK.jpeg_geri(U)
                if 'ana' in zz:
                    return DK.kapi_j(Q, zz, KK, adlar, ince)
                return DK.kapi_j_serit(Q, zz, KK, adlar, r_rgb, B2.a8(r_a), ince)

            U0, _, zz, KK = bindir(False)
            j0 = kapi(U0, zz, KK)
            del U0
            U, rap, zz, KK = bindir(True)
            j = kapi(U, zz, KK)
            _, _, bg1, bg2, _ = RENK[kod]
            kon = dict(altin_bg1=round(wcag(ALTIN_ORT, bg1), 2), altin_bg2=round(wcag(ALTIN_ORT, bg2), 2), esik=KONTRAST_ESIK)
            kon['PASS'] = min(kon['altin_bg1'], kon['altin_bg2']) >= KONTRAST_ESIK
            sonuc[kod] = (U, dict(ogeler=bil, doku_esleme=rap, j=j, j_doku_eslemesiz_bilinen_fail=j0, kontrast=kon,
                                  ref_sembol='panel' if self.sem is not None else 'serit ANA_H'))
        return sonuc


def Y7v4(surum, rol):
    p = Panel3(V.Panel2.ZEMIN, W, H)
    taban = S3.YAZI_Y + ISIM_CAP_H / 2.0               # yan isim satiri tabani (Cinzel buyuk harf ortasi YAZI_Y)
    if rol == 'orta':
        p.yay(3600, S3.SEMBOL_Y, R_E, 137.5, 402.5, 14)
        p.rgba(S3.ANA_K, 3600, S3.SEMBOL_Y, S3.ANA_H * 0.80, 'cift')
        if surum == 'burc':
            S3.ortak_yazi(p, 3600, S3.YAZI_Y)
        elif surum == 'isim':
            p.mesaj(MESAJ, taban)
    else:
        b = S3.B1 if rol == 'sol' else S3.B2
        if rol == 'sol':
            p.yay(4600, S3.SEMBOL_Y, 3700, 120, 240, 16, kal_R=R_E)
        else:
            p.yay(2600, S3.SEMBOL_Y, 3700, 300, 420, 16, kal_R=R_E)
        p.rgba(b, 3600, S3.SEMBOL_Y, S3.SIGN_H, b)
        if surum == 'burc':
            p.yazi(b, 3600, S3.YAZI_Y)
        elif surum == 'isim':
            p.yazi(ISIM[0] if rol == 'sol' else ISIM[1], 3600, S3.YAZI_Y)
    return p


def yol_panel(su, rol, kod):
    return os.path.join(CIK, 'panel', f'Y7_{su}_{rol}_{kod}.jpg')


def pano(surumler, renkler):
    import set3_pano as PN
    boy = PN.BOY['Y7']
    fb = ImageFont.truetype(yol.etiket_font(), 60)
    os.makedirs(os.path.join(CIK, 'oda'), exist_ok=True)
    oda = {}
    for su in surumler:
        for kod in renkler:
            yollar = [yol_panel(su, r, kod) for r in ('sol', 'orta', 'sag')]
            if not all(os.path.exists(y) for y in yollar):
                continue
            pin = [(np.asarray(Image.open(y).convert('RGB')), b[0], b[1]) for y, b in zip(yollar, boy)]
            dv, dz = PN.duvar_kare(pin, False), PN.duz(pin, False)
            Image.fromarray(dv).save(os.path.join(CIK, 'oda', f'Y7_{su}_{kod}_oda.jpg'), quality=92)
            Image.fromarray(dz).save(os.path.join(CIK, 'oda', f'Y7_{su}_{kod}_duz.jpg'), quality=92)
            oda[(su, kod)] = Image.fromarray(dv)
    cikan = []
    T, g, ust = 1100, 40, 110
    for su in surumler:                                # her surum: 6 renk, 3 x 2, oda gorunumu, Turkce etiket
        ks = [k for k in renkler if (su, k) in oda]
        if not ks:
            continue
        sut = 3
        sat = math.ceil(len(ks) / sut)
        c = Image.new('RGB', (sut * T + (sut + 1) * g, sat * (T + ust) + g), (245, 245, 245))
        d = ImageDraw.Draw(c)
        for i, kod in enumerate(ks):
            x, y = g + (i % sut) * (T + g), (i // sut) * (T + ust)
            d.text((x, y + 25), RENK[kod][1], font=fb, fill=(20, 20, 20))
            c.paste(oda[(su, kod)].resize((T, T), Image.LANCZOS), (x, y + ust - 10))
        yol = os.path.join(CIK, f'PANO_Y7_V4_RENK_{su}.jpg')
        c.save(yol, quality=90)
        cikan.append(yol)
    return cikan


def main():
    global ISIM, MESAJ
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--isaret-dizin')
    g.add_argument('--pano', action='store_true')
    ap.add_argument('--surum', default='bos,burc,isim')
    ap.add_argument('--rol', default='sol,orta,sag')
    ap.add_argument('--renk', default=','.join(RENK))
    ap.add_argument('--isim1', default=ISIM[0], help='sol panel ismi (isim surumu)')
    ap.add_argument('--isim2', default=ISIM[1], help='sag panel ismi (isim surumu)')
    ap.add_argument('--b1', default=S3.B1, help='sol burc (modul ice alinmadan once yol.cift_argv ile okunur)')
    ap.add_argument('--b2', default=S3.B2, help='sag burc')
    ap.add_argument('--mesaj', default=MESAJ, help='orta panel mesaj satiri (yazildigi gibi)')
    a = ap.parse_args()
    ISIM, MESAJ = (a.isim1, a.isim2), a.mesaj
    if (a.b1.upper(), a.b2.upper()) != (S3.B1, S3.B2):
        raise SystemExit(f'DUR burc ayari tutarsiz: {a.b1}/{a.b2} != {S3.B1}/{S3.B2}')
    os.makedirs(os.path.join(CIK, 'panel'), exist_ok=True)
    sec, roller, renkler = a.surum.split(','), a.rol.split(','), a.renk.split(',')
    if a.pano:
        print(pano(sec, renkler)); return 0
    S3.WGHT = 700
    V.SONSUZ_KAL = 0.3
    V.YAY_IZ_DUZELT = True
    if DIKIS_YUMUSAT:
        dikis_bilinen_fail()
        EC.eclips_kaynak = _ec_kaynak_yumusak          # yalniz bu surec; ortak varsayilan degismez
    t0 = time.time()
    V.kur(a.isaret_dizin)
    zem_mb = None
    jy = os.path.join(CIK, 'OLCUM_Y7_V4.json')
    K = json.load(open(jy, encoding='utf-8')) if os.path.exists(jy) else {}
    K['_tanim'] = dict(karar='KARARLAR_20261219_40 (+_25, _29)', eclips_R_u=R_E, yazi_wght=S3.WGHT, sonsuz_kal=V.SONSUZ_KAL,
                       yay_iz_duzelt=True, dikis_yumusat=DIKIS_YUMUSAT, dikis_esik=DIKIS_ESIK, dikis_goruntu_esik=GORUNTU_ESIK, isimler=ISIM, burclar=(S3.B1, S3.B2), mesaj=MESAJ, mesaj_stil='EBGaramond-Italic wght 400, 372 u, ortada (canli motor)',
                       renkler={k: v[0] for k, v in RENK.items()}, kontrast_esik=KONTRAST_ESIK, yildiz='KREM (yalniz koyu zemin)')
    PASS, n, top = True, 0, len(sec) * len(roller) * len(renkler)
    for su in sec:
        for rol in roller:
            p = Y7v4(su, rol)
            if zem_mb is None:
                zem_mb = p.img
                zem = {k: zemin_renk(zem_mb, k) for k in renkler}
            for kod, (U, bilgi) in p.bitir_cok(zem).items():
                yol = yol_panel(su, rol, kod)
                ortak.kaydet_jpg(U, yol)
                bilgi['kayit_fark_max'] = float(np.abs(np.asarray(Image.open(yol).convert('RGB')).astype(np.float32) - DK.jpeg_geri(U)).max())
                K[f'Y7_{su}_{rol}_{kod}'] = bilgi
                if rol == 'orta':
                    bilgi['dikis_goruntu'] = dikis_goruntu_panel(yol)
                    bilgi['dikis_alfa'] = dict(DIKIS_OLCU, esik=DIKIS_ESIK)
                ok = bool(bilgi['j']['PASS']) and bilgi['kayit_fark_max'] <= 0.5 and bilgi['kontrast']['PASS'] and bilgi.get('dikis_goruntu', {'PASS': True})['PASS']
                PASS = PASS and ok
                n += 1
                print(f"Y7 {su} {rol} {kod}: j {'PASS' if ok else 'FAIL'} { {x: v.get('PASS') for x, v in bilgi['j']['ogeler'].items()} } "
                      f"eslemesiz {'PASS' if bilgi['j_doku_eslemesiz_bilinen_fail']['PASS'] else 'FAIL'} kontrast {bilgi['kontrast']['altin_bg2']} "
                      f"| {n}/{top} {time.time() - t0:.0f} sn", flush=True)
                del U
                json.dump(K, open(jy, 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=float)
            del p
    print(pano(sec, renkler))
    print('SONUC', 'PASS' if PASS else 'FAIL', round(time.time() - t0), 'sn')
    return 0 if PASS else 1


if __name__ == '__main__':
    sys.exit(main())
