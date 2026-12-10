#!/usr/bin/env python3
"""78 cift standee katmani toplu uretim + kapilar + temas sayfasi + manifest (Merkez 9 Ara, secenek A).
Kapilar (cift basina): G1 sembol dogru cift (onayli ana sembol alfasi motor_gpt/girdi78/ana/<burc1>_<burc2>_alfa.png ile alfa IoU: kendi cifti 78 icinde en yuksek),
G2 burc dogru burc (kucuk burc alfasi, ayni burcun diger ciftlerdeki ortanca sablonuna en yakin), G3 altin tutarliligi (ayni ciftin dort katmaninin Lab ortancasi sembolle dE2000 <= DE_ESIK; esik pilot katmanlar arasi en buyuk
farktan turetilir; posterler arasi ton farki onayli posterlerin kendi tonu oldugundan yalniz bilgi olarak yazilir), G3b altin = AYNI
ciftin onayli posteri (gorunur piksellerin Lab ortancasi dE00 <= pilot katman-pilot poster farki + pay), G4 kenar alfa
(kirpma cercevesinin dis halkasinda alfa <= 15; olcum: 18 cift en buyuk 12, pilot 9),
G5 sembol kenari (Merkez 10 Ara; scripts/common/sembol_alfa.py): katman sembol kutusunun sol/ust/sag kenari motor tasarim kutusundan
(yerlesim78.json + cember.json, 7200 px) en cok 60 px sapar; alt sinanmaz. Bilinen 3 FAIL (ARIES_LEO, GEMINI_VIRGO, LEO_SCORPIO)
data/standee/sembol_kenar_kabul.json'dan okunur: kayitli olcume uyarsa sonuc KABUL; kabul disi FAIL ya da sapma -> kosu FAIL (DUR).
Pilot kapisi P0: CANCER_LIBRA ciktisi onayli pilot katmanla (--pilot) piksel karsilastirmasi (maks fark <= P0_ESIK).
Kullanim: standee_toplu.py --posterler DIR --ana DIR --pilot DIR --out DIR [--motor MOTOR_GPT] [--kabul JSON] [--yalniz-pilot]
(--motor verilmezse --ana klasorunun iki ustu: _sg/motor_gpt/girdi78/ana -> _sg/motor_gpt)"""
import argparse, csv, hashlib, json, os, sys
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import standee_katman as K
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'common'))
import sembol_alfa as SA

KOK = K.KOK
P0_ESIK = 4          # JPEG cozucu surum farki icin; yerel olcum 0 (9 Ara), ayni surumlerle beklenen 0
KENAR_ESIK = 15         # olcum (9 Ara, yerel): 18 ciftte kenar alfa en buyuk 12, onayli pilot 9; kucuk pay (Merkez 9 Ara)
G3B_PAY = 1.0           # G3b esigi = onayli pilot (pilot katman - pilot poster) en buyuk dE00 + pay; olcum 9 Ara: pilot 0.0, 18 cift 0.0
PILOT = 'CANCER_LIBRA'
BEKLENEN = 78


def ciftler():
    return [r['cift'] for r in csv.DictReader(open(os.path.join(KOK, 'data', 'pod', 'pod78_ids.csv'), encoding='utf-8'))]


def maske(im, boy=128):
    """alfa>128 (gri gorselde deger>128) maskesi, sinir kutusuna kirpilip boy x boy'a olceklenir."""
    a = np.array(im.convert('RGBA'))[..., 3] > 128 if im.mode == 'RGBA' else np.array(im.convert('L')) > 128
    ys, xs = np.nonzero(a)
    if not len(ys):
        return np.zeros((boy, boy), bool)
    c = Image.fromarray((a[ys.min():ys.max() + 1, xs.min():xs.max() + 1] * 255).astype(np.uint8)).resize((boy, boy), Image.BILINEAR)
    return np.array(c) > 127


def referans_temizle(im):
    """Referans alfadaki 1-29 px'lik lekeleri siler: lekeler sinir kutusunu buyutup IoU'yu bozuyordu (AQUARIUS_TAURUS 0.145 -> 0.887).
    Kural ortak: scripts/common/sembol_alfa.leke_sil (4-komsu, alan < 100 px; cam da bu fonksiyonu kullanmali)."""
    return Image.fromarray(SA.leke_sil(np.array(im.convert('L'))))


def iou(a, b):
    return float((a & b).sum()) / max(int((a | b).sum()), 1)


def lab_ortanca(im):
    import cv2
    a = np.array(im.convert('RGBA')).astype(np.float32) / 255
    m = a[..., 3] > 0.9
    L = cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2Lab)
    return np.median(L[m], 0)


def de00(a, b):
    L1, a1, b1 = map(float, a); L2, a2, b2 = map(float, b)
    C1 = (a1 * a1 + b1 * b1) ** .5; C2 = (a2 * a2 + b2 * b2) ** .5; Cm = (C1 + C2) / 2
    G = .5 * (1 - (Cm ** 7 / (Cm ** 7 + 25 ** 7)) ** .5)
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = (a1p ** 2 + b1 ** 2) ** .5, (a2p ** 2 + b2 ** 2) ** .5
    h1, h2 = np.degrees(np.arctan2(b1, a1p)) % 360, np.degrees(np.arctan2(b2, a2p)) % 360
    dL, dC = L2 - L1, C2p - C1p
    dh = h2 - h1
    if C1p * C2p == 0: dh = 0
    elif dh > 180: dh -= 360
    elif dh < -180: dh += 360
    dH = 2 * (C1p * C2p) ** .5 * np.sin(np.radians(dh) / 2)
    Lm, Cpm = (L1 + L2) / 2, (C1p + C2p) / 2
    if C1p * C2p == 0: hm = h1 + h2
    elif abs(h1 - h2) <= 180: hm = (h1 + h2) / 2
    elif h1 + h2 < 360: hm = (h1 + h2 + 360) / 2
    else: hm = (h1 + h2 - 360) / 2
    T = 1 - .17 * np.cos(np.radians(hm - 30)) + .24 * np.cos(np.radians(2 * hm)) + .32 * np.cos(np.radians(3 * hm + 6)) - .2 * np.cos(np.radians(4 * hm - 63))
    dt = 30 * np.exp(-((hm - 275) / 25) ** 2); RC = 2 * (Cpm ** 7 / (Cpm ** 7 + 25 ** 7)) ** .5
    SL = 1 + .015 * (Lm - 50) ** 2 / (20 + (Lm - 50) ** 2) ** .5; SC = 1 + .045 * Cpm; SH = 1 + .015 * Cpm * T
    RT = -np.sin(np.radians(2 * dt)) * RC
    return float(((dL / SL) ** 2 + (dC / SC) ** 2 + (dH / SH) ** 2 + RT * (dC / SC) * (dH / SH)) ** .5)


def poster_de(katman, bilgi, poster):
    """G3b: katmanin gorunur pikselleri ile AYNI ciftin onayli posterindeki ayni piksellerin Lab ortancasi dE00 (katman basina)."""
    P = Image.open(poster).convert('RGB'); out = {}
    for ad, im in katman.items():
        x, y = bilgi[ad]['ofset']
        c = np.array(P.crop((x, y, x + im.width, y + im.height)).convert('RGBA')); c[..., 3] = np.array(im.convert('RGBA'))[..., 3]
        out[ad] = round(de00(lab_ortanca(im), lab_ortanca(Image.fromarray(c))), 2)
    return out


def kenar_alfa(im):
    a = np.array(im.convert('RGBA'))[..., 3]
    return int(max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()))


def pilot_kiyas(katman, pilot_dir):
    out = {}
    for ad, im in katman.items():
        ref = np.array(Image.open(os.path.join(pilot_dir, f'KATMAN_{ad}.png')).convert('RGBA')).astype(int)
        x = np.array(im).astype(int)
        out[ad] = None if ref.shape != x.shape else int(np.abs(ref - x).max())
    return out, all(v is not None and v <= P0_ESIK for v in out.values())


def pilot_esikleri(pilot_dir):
    """Onayli pilot katmanlarindan: altin renk esigi (katmanlar arasi en buyuk dE00, 1 ust birime yuvarlanip +2) ve kenar alfa."""
    ims = {ad: Image.open(os.path.join(pilot_dir, f'KATMAN_{ad}.png')) for ad in K.PARCALAR}
    labs = {ad: lab_ortanca(im) for ad, im in ims.items()}
    enb = max(de00(labs[a], labs[b]) for a in labs for b in labs)
    return dict(de_esik=float(int(enb) + 3), pilot_en_buyuk_de=round(enb, 2), referans_lab=[float(v) for v in labs['sembol']],
                pilot_kenar={ad: kenar_alfa(im) for ad, im in ims.items()})


def kapilar(c, maskeler, olcum, ana, tum, sablon, burclar, es, kabul=None):
    """Bir ciftin kapi karari: G1 sembol kimligi, G2 kucuk burc kimligi, G3 cift ici altin, G3b kaynak poster, G4 kenar alfa,
    G5 sembol kenari (olcum['g5'] = sembol_alfa.kenar_farki). Sonuc PASS | KABUL (yalniz G5 FAIL ve kabul listesindeki
    kayitli olcume uyuyor) | FAIL."""
    kabul = SA.BOS_KABUL if kabul is None else kabul
    sk = {k: iou(maskeler['sembol'], ana[k]) for k in tum}
    en = max(sk, key=sk.get)
    r = dict(g1=dict(kendi=round(sk[c], 3), en_iyi=en, en_iyi_iou=round(sk[en], 3)), g2={})
    for ad, burc in zip(('burc_a', 'burc_b'), c.split('_')):
        sc = {s: iou(maskeler[ad], sablon(s, c)) for s in burclar if sablon(s, c) is not None}
        e = max(sc, key=sc.get)
        r['g2'][ad] = dict(beklenen=burc, bulunan=e, iou=round(sc[e], 3))
    kapi = dict(G1=en == c,
                G2=all(v['bulunan'] == v['beklenen'] for v in r['g2'].values()),
                G3=all(v <= es['de_esik'] for v in olcum['g3'].values()),
                G3b=all(v <= es['g3b_esik'] for v in olcum['g3b'].values()),
                G4=all(v <= KENAR_ESIK for v in olcum['g4'].values()))
    g5 = SA.degerlendir({c: olcum['g5']}, kabul)['durum'][c]
    kapi['G5'] = g5 == 'PASS'
    r['g5_durum'] = g5
    diger = all(v for k_, v in kapi.items() if k_ != 'G5')
    r['kapi'] = kapi; r['sonuc'] = 'PASS' if all(kapi.values()) else ('KABUL' if diger and g5 == 'KABUL' else 'FAIL')
    return r


def motor_kok(ana, motor=None):
    """motor_gpt koku: verilmezse --ana klasorunun iki ustu (_sg/motor_gpt/girdi78/ana -> _sg/motor_gpt)."""
    return motor or os.path.dirname(os.path.dirname(os.path.abspath(ana)))


def g5_olc(c, bilgi, yerlesim, cember):
    """G5 olcumu: uretilen katmanin KATMAN_BILGI sembol kutusu vs motor tasarim kutusu (7200 px)."""
    return SA.kenar_farki(SA.katman_kutusu(bilgi), SA.tasarim_kutusu(c, yerlesim, cember))


def ozet(cl, sonuc):
    """Kosu karari: (kalan FAIL listesi, KABUL listesi, cikis kodu). PASS ve KABUL disi her cift (hata dahil) FAIL; FAIL varsa 3."""
    kalan = [c for c in cl if sonuc.get(c, {}).get('sonuc') not in ('PASS', 'KABUL')]
    kabul_c = [c for c in cl if sonuc.get(c, {}).get('sonuc') == 'KABUL']
    return kalan, kabul_c, (0 if not kalan else 3)


def temas(ciftler_, out, yol, posterler=None, sonuc=None, hucre=240, sutun=6):
    """Her cift icin yan yana iki kucuk kare: sol kaynak poster (ust kisim), sag katmanlardan kurulan standee goruntusu."""
    kh = hucre * 11 // 10                                 # 2000x2200 kirpma: kucuk burc isaretleri de gorunsun
    w, h = hucre * 2 + 12, kh + 28
    S = Image.new('RGB', (sutun * w, ((len(ciftler_) + sutun - 1) // sutun) * h), (255, 255, 255))
    d = ImageDraw.Draw(S)
    for i, c in enumerate(ciftler_):
        cx, cy = (i % sutun) * w, (i // sutun) * h
        p = os.path.join(out, c)
        if posterler and os.path.exists(os.path.join(posterler, f'{c}.jpg')):
            S.paste(Image.open(os.path.join(posterler, f'{c}.jpg')).convert('RGB').crop((0, 0, 2000, 2200)).resize((hucre, kh), Image.LANCZOS), (cx, cy))
        if os.path.exists(os.path.join(p, 'KATMAN_BILGI.json')):
            bil = json.load(open(os.path.join(p, 'KATMAN_BILGI.json')))
            tuval = Image.new('RGBA', (2000, 3000), (8, 12, 40, 255))
            for ad in ('halka', 'sembol', 'burc_a', 'burc_b'):
                tuval.alpha_composite(Image.open(os.path.join(p, f'KATMAN_{ad}.png')).convert('RGBA'), tuple(bil[ad]['ofset']))
            S.paste(tuval.crop((0, 0, 2000, 2200)).resize((hucre, kh), Image.LANCZOS).convert('RGB'), (cx + hucre + 4, cy))
        durum = (sonuc or {}).get(c, {}).get('sonuc', '?')
        d.text((cx + 4, cy + kh + 8), f'{c}  {durum}', fill={'PASS': (0, 0, 0), 'KABUL': (200, 120, 0)}.get(durum, (200, 0, 0)))
    S.save(yol, quality=90)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--posterler', required=True); ap.add_argument('--ana', required=True)
    ap.add_argument('--pilot', required=True); ap.add_argument('--out', required=True); ap.add_argument('--yalniz-pilot', action='store_true'); ap.add_argument('--ciftler', help='virgulle alt kume (yerel test)')
    ap.add_argument('--motor', help='motor_gpt kok (yerlesim78.json, cember.json); varsayilan --ana iki ustu')
    ap.add_argument('--kabul', default=SA.KABUL_YOLU, help='G5 kabul listesi')
    a = ap.parse_args()
    yerlesim, cember = SA.motor_yukle(motor_kok(a.ana, a.motor))   # yoksa hemen DUR
    kabul = SA.kabul_yukle(a.kabul, urun='standee')   # kapsam: yalniz standee 78 katman
    os.makedirs(a.out, exist_ok=True)
    cl = ciftler()
    assert len(cl) == BEKLENEN and len(set(cl)) == BEKLENEN, f'cift listesi {len(cl)}'
    tum = cl
    if a.ciftler: cl = a.ciftler.split(',')
    PU = K.yukle()
    es = pilot_esikleri(a.pilot)
    # P0: pilot cift toplu yoldan, onayli katmanla piksel karsilastirmasi
    kat, _ = K.uret(os.path.join(a.posterler, f'{PILOT}.jpg'), PU)
    fark, ok = pilot_kiyas(kat, a.pilot)
    pil_bil = json.load(open(os.path.join(a.pilot, 'KATMAN_BILGI.json')))
    pil_kat = {ad: Image.open(os.path.join(a.pilot, f'KATMAN_{ad}.png')).convert('RGBA') for ad in K.PARCALAR}
    pil_g3b = poster_de(pil_kat, pil_bil, os.path.join(a.posterler, f'{PILOT}.jpg'))
    es['g3b_pilot_olcum'] = pil_g3b; es['g3b_esik'] = round(max(pil_g3b.values()) + G3B_PAY, 2)
    es['g4_esik'] = KENAR_ESIK; es['g4_dayanak'] = '18 cift yerel en buyuk 12, pilot 9'
    print('P0', PILOT, fark, 'PASS' if ok else 'FAIL', json.dumps(es))
    if not ok:
        d = os.path.join(a.out, 'P0_' + PILOT); os.makedirs(d, exist_ok=True)
        for ad, im in kat.items():
            im.save(os.path.join(d, f'KATMAN_{ad}.png'))
        json.dump(dict(P0=fark, sonuc='FAIL'), open(os.path.join(a.out, 'MANIFEST.json'), 'w'))
        sys.exit(2)
    if a.yalniz_pilot:
        return
    sonuc, kats = {}, {}
    ref_lab = np.array(es['referans_lab'])
    for i, c in enumerate(cl):
        try:
            kat, bil = K.uret(os.path.join(a.posterler, f'{c}.jpg'), PU)
        except Exception as e:                       # noqa: BLE001
            sonuc[c] = dict(sonuc='FAIL', hata=repr(e)[:200]); print('FAIL', c, repr(e)[:120]); continue
        d = os.path.join(a.out, c); os.makedirs(d, exist_ok=True)
        for ad, im in kat.items():
            im.save(os.path.join(d, f'KATMAN_{ad}.png'))
        json.dump(bil, open(os.path.join(d, 'KATMAN_BILGI.json'), 'w'), indent=1)
        kats[c] = {ad: maske(im) for ad, im in kat.items()}
        sembol_lab = lab_ortanca(kat['sembol'])
        sonuc[c] = dict(g3={ad: round(de00(lab_ortanca(im), sembol_lab), 2) for ad, im in kat.items()},
                        poster_pilot_de=round(de00(sembol_lab, ref_lab), 2),   # bilgi: posterler arasi altin tonu farki (kapi degil)
                        g3b=poster_de(kat, bil, os.path.join(a.posterler, f'{c}.jpg')),
                        g4={ad: kenar_alfa(im) for ad, im in kat.items()},
                        g5=g5_olc(c, bil, yerlesim, cember))
        if i % 10 == 0: print(f'{i + 1}/{len(cl)}', flush=True)
    # G1: sembol kimligi
    ana = {c: maske(referans_temizle(Image.open(os.path.join(a.ana, f'{c.lower()}_alfa.png')))) for c in tum}
    # G2: burc sablonlari (ayni burcun tum ciftlerdeki kucuk isareti; ortanca maske, kendisi haric)
    ornek = defaultdict(list)
    for c in kats:
        b1, b2 = c.split('_')
        ornek[b1].append((c, kats[c]['burc_a'])); ornek[b2].append((c, kats[c]['burc_b']))
    def sablon(burc, haric):
        m = [x for cc, x in ornek[burc] if cc != haric]
        return (np.mean(m, 0) > 0.5) if m else None
    for c in kats:
        sonuc[c].update(kapilar(c, kats[c], sonuc[c], ana, tum, sablon, sorted(ornek), es, kabul))
    temas(cl, a.out, os.path.join(a.out, 'TEMAS_78.jpg'), posterler=a.posterler, sonuc=sonuc)
    sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
    dosya = {os.path.relpath(os.path.join(k, f), a.out).replace('\\', '/'): sha(os.path.join(k, f))
             for k, _, fs in os.walk(a.out) for f in fs if f != 'MANIFEST.json'}
    kalan, kabul_c, rc = ozet(cl, sonuc)
    es['g5_esik_px'] = SA.KENAR_ESIK_PX; es['g5_kabul_tolerans_px'] = SA.KABUL_TOLERANS_PX; es['g5_kabul_listesi'] = sorted(kabul['ciftler'])
    md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
    man = dict(commit=os.environ.get('GITHUB_SHA', ''), kaynak_yolu='gdrive:ASTROLOVE/TEMP/PIN_V6_20261012/_POSTER2000/<CIFT>.jpg', poster_md5={c: md5(os.path.join(a.posterler, f'{c}.jpg')) for c in cl}, sonuc='PASS' if not kalan else 'FAIL', P0=fark, kabul=kabul_c, esikler=es, cift_sayisi=len(sonuc), fail=kalan, ciftler=sonuc, dosyalar=dosya)
    json.dump(man, open(os.path.join(a.out, 'MANIFEST.json'), 'w'), indent=1)
    print('SONUC', man['sonuc'], 'PASS', len(cl) - len(kalan) - len(kabul_c), 'KABUL', kabul_c, 'FAIL', len(kalan), kalan[:20])
    print('G5', json.dumps({c: sonuc[c].get('g5') for c in cl if 'g5' in sonuc[c]}))
    sys.exit(rc)


if __name__ == '__main__':
    main()
