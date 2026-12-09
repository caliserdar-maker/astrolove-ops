"""No Names ornegi kapi a tanisi (Serdar 29 Kas "Ok"; docs/standart499/PLAN_NONAME_TANI.md). YALNIZ OLCU, gorsel yazmaz (isi haritasi
kucuk onizleme haric). Kapi a ana_ort'u siparis_kapi.py (motor_gpt d2b414ee, halka_yama ile ayni dosya) ile AYNI formulle hesaplar:
db = kanal basina sigma 2 Gauss bulanik (P - R) farkinin en buyugu; ana_ort = db'nin ana kutusu ortalamasi. Ek olarak ayrisim:
  sembol (ana alfa > 127), kenar (0 < alfa <= 127), zemin (alfa 0) piksellerinde db ortalamasi ve toplam paydaki yuzdesi;
  isaretli ortalama fark (P - R) kanal basina (genel renk kaymasi mi?); 8x8 izgarada en yuksek 5 hucre (kutu ici konum).
Kullanim: python noname_tani.py --is IS_DIR --ref REF_7200x10800.jpg --json TANI.json [--isi ISI.png]
"""
import argparse, json, os, sys
import numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--is', dest='is_dir', required=True); ap.add_argument('--ref', required=True)
    ap.add_argument('--json', required=True); ap.add_argument('--isi', default='')
    ap.add_argument('--onizle', default='', help='onek: <onek>_SEMBOL_1E1.jpg (sembol bolgesi 1:1, eski sol yeni sag) + <onek>_TAM.jpg (tam kart)')
    a = ap.parse_args(argv)
    s = json.load(open(os.path.join(a.is_dir, 'siparis.json'))); c = s['cift']; b1, b2 = c.split('_')
    son = os.path.join(a.is_dir, f"AstroLoveArt_{b1.capitalize()}_{b2.capitalize()}.jpg")
    z = np.load(os.path.join(a.is_dir, f'{c}_alfa.npz'))
    K = {str(n): (int(x), int(y)) for (x, y), n in zip(z['_konum'], z['_ad'])}
    x, y = K['ana']; h, w = z['ana'].shape
    y0, y1, x0, x1 = max(0, y), min(10800, y + h), max(0, x), min(7200, x + w)
    P = np.asarray(Image.open(son).convert('RGB'))[y0:y1, x0:x1].astype(np.int16)
    R = np.asarray(Image.open(a.ref).convert('RGB'))[y0:y1, x0:x1].astype(np.int16)
    f = (P - R).astype(np.float32)
    db = np.zeros(f.shape[:2], np.float32)
    for ch in range(3):
        db = np.maximum(db, np.abs(cv2.GaussianBlur(f[..., ch], (0, 0), 2)))
    al = z['ana'][: y1 - y0, : x1 - x0]
    bolge = {'sembol': al > 127, 'kenar': (al > 0) & (al <= 127), 'zemin': al == 0}
    top = float(db.sum())
    r = dict(cift=c, isimler=[s.get('isim1'), s.get('isim2')], halka_duzelt=os.environ.get('HALKA_DUZELT', ''),
             ana_kutu=[x0, y0, x1, y1], ana_ort=round(float(db.mean()), 4),
             ham_ana_ort=round(float(np.abs(P - R).max(2).mean()), 4),
             isaretli_ort_rgb=[round(float(f[..., ch].mean()), 3) for ch in range(3)], bolge={})
    for ad, m in bolge.items():
        r['bolge'][ad] = dict(piksel_orani=round(float(m.mean()), 4), db_ort=round(float(db[m].mean()), 4) if m.any() else None,
                              toplam_pay=round(float(db[m].sum()) / top, 4) if top else None,
                              isaretli_ort_rgb=[round(float(f[..., ch][m].mean()), 3) for ch in range(3)] if m.any() else None)
    # SEMBOL KOYULASMASI (inceleme W03 1. tur bulgu 4): sembol piksellerinde kanal basina P ~ a * R + b (en kucuk kareler); a, b ton farkini,
    # uyum sonrasi kalan |fark| ortalamasi bicim / konum farkini gosterir. Parlaklik dilimleri: R'nin L degerine gore 4 dilimde isaretli fark.
    sm = bolge['sembol']
    if sm.any():
        Pm, Rm = P[sm].astype(np.float64), R[sm].astype(np.float64)
        uy = {}
        for ch, ad in enumerate('RGB'):
            A = np.c_[Rm[:, ch], np.ones(len(Rm))]
            (ka, kb), *_ = np.linalg.lstsq(A, Pm[:, ch], rcond=None)
            kal = np.abs(Pm[:, ch] - (ka * Rm[:, ch] + kb))
            uy[ad] = dict(kazanc=round(float(ka), 4), kayma=round(float(kb), 3), kalan_ort=round(float(kal.mean()), 3),
                          ham_isaretli=round(float((Pm[:, ch] - Rm[:, ch]).mean()), 3))
        L = Rm.mean(1); q = np.quantile(L, [0, .25, .5, .75, 1])
        dil = []
        for k in range(4):
            mk = (L >= q[k]) & (L <= q[k + 1])
            dil.append(dict(L=[round(float(q[k]), 1), round(float(q[k + 1]), 1)], isaretli_rgb=[round(float((Pm[mk, c] - Rm[mk, c]).mean()), 3) for c in range(3)]))
        r['sembol_ton'] = dict(uyum=uy, parlaklik_dilimi=dil)
    gh, gw = db.shape[0] // 8, db.shape[1] // 8
    hucre = sorted(((float(db[i * gh:(i + 1) * gh, j * gw:(j + 1) * gw].mean()), i, j) for i in range(8) for j in range(8)), reverse=True)
    r['en_yuksek_hucre'] = [dict(db_ort=round(v, 3), satir=i, sutun=j) for v, i, j in hucre[:5]]
    json.dump(r, open(a.json, 'w'), indent=1, ensure_ascii=False)
    if a.isi:
        k = 1600 / max(db.shape)
        im = cv2.resize(np.clip(db * 60, 0, 255).astype(np.uint8), (int(db.shape[1] * k), int(db.shape[0] * k)), interpolation=cv2.INTER_AREA)
        Image.fromarray(im).save(a.isi)
    if a.onizle:
        # Merkez 29 Kas: CL onayli eski hali (REF standart poster) ile yeni (No Names) yan yana; sembol 1:1 yakin + tam kart (<= 1200 px).
        # 1:1 pencere: ana kutu icinde sembol alfasi (> 127) en yogun 580 x 580 bolge (kutu merkezi sembolun bos ici olabiliyor: 46259870802 CL).
        hw = 290; S = (al > 127).astype(np.int64)
        ii = np.pad(S.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        en = (-1, 0, 0)
        for yy in range(0, max(1, S.shape[0] - 2 * hw + 1), 20):
            for xx in range(0, max(1, S.shape[1] - 2 * hw + 1), 20):
                y2, x2 = min(S.shape[0], yy + 2 * hw), min(S.shape[1], xx + 2 * hw)
                v = ii[y2, x2] - ii[yy, x2] - ii[y2, xx] + ii[yy, xx]
                if v > en[0]:
                    en = (int(v), yy, xx)
        sy, sx = y0 + en[1], x0 + en[2]
        r['onizle_pencere'] = dict(x=int(sx), y=int(sy), en=2 * hw, sembol_orani=round(en[0] / float((2 * hw) ** 2), 3))
        Rt = Image.open(a.ref).convert('RGB'); Pt = Image.open(son).convert('RGB')
        kb = (sx, sy, sx + 2 * hw, sy + 2 * hw)
        from PIL import ImageDraw, ImageFont
        FN = ImageFont.load_default(size=18)
        def etiket(im, x, t):
            d = ImageDraw.Draw(im); d.rectangle((x, 0, x + 10 * len(t) + 12, 24), fill=(255, 255, 255)); d.text((x + 6, 2), t, fill=(0, 0, 0), font=FN)
        im = Image.new('RGB', (4 * hw + 10, 2 * hw), (255, 255, 255)); im.paste(Rt.crop(kb), (0, 0)); im.paste(Pt.crop(kb), (2 * hw + 10, 0))
        etiket(im, 0, 'ESKI (onayli standart, 1:1)'); etiket(im, 2 * hw + 10, 'YENI (No Names, 1:1)')
        im.save(a.onizle + '_SEMBOL_1E1.jpg', quality=90)
        t1, t2 = Rt.resize((390, 585), Image.LANCZOS), Pt.resize((390, 585), Image.LANCZOS)
        im = Image.new('RGB', (790, 585), (255, 255, 255)); im.paste(t1, (0, 0)); im.paste(t2, (400, 0))
        d = ImageDraw.Draw(im)
        for ox in (0, 400):          # kirmizi kare = 1:1 pencerenin yeri
            d.rectangle((ox + sx * 390 // 7200, sy * 585 // 10800, ox + (sx + 2 * hw) * 390 // 7200, (sy + 2 * hw) * 585 // 10800), outline=(255, 0, 0))
        etiket(im, 0, 'ESKI (onayli standart)'); etiket(im, 400, 'YENI (No Names)')
        im.save(a.onizle + '_TAM.jpg', quality=90)
        json.dump(r, open(a.json, 'w'), indent=1, ensure_ascii=False)
    print('TANI', json.dumps(r, ensure_ascii=False)[:600], flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
