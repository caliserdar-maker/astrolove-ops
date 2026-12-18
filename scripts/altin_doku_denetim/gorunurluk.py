# Gorunurluk kirpimlari (18 Ara, Merkez C3 madde 2): tek leke kusurunun baski boyunda gorunup gorunmedigi. Yontem B (olcu.py): 2:3 sayfa
# yukseklige sigdirilir; 8x10 = 3000 / 10800, 16x20 = 6000 / 10800 olcek (INTER_AREA). Her oge icin 1 x 1 inc baski alani (300 px @300 dpi),
# %100 olcek: SOL temiz, ORTA lekeli, SAG lekeli + leke yeri halkasi (halka lekenin disinda). Satirda oge, genlik, boy, yer, max6, farkd6 ve
# baski olcegindeki en buyuk |dL*| (leke dairesi icinde temiz ile lekeli fark, ayni kucultme).
# Kullanim: gorunurluk.py TEMIZ.jpg LEKELI.jpg ALFA.npz KUSUR.json KAPI.json CIKTI_KLASOR ETIKET
import sys, os, json, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
t_, l_, zp, kj, kp, od, et = sys.argv[1:8]
T = Image.open(t_).convert('RGB'); Lk = Image.open(l_).convert('RGB')
z = np.load(zp); K = {str(n): (int(x), int(y)) for (x, y), n in zip(z['_konum'], z['_ad'])}
ku = json.load(open(kj))['ogeler']; og = ((json.load(open(kp)).get('j') or {}).get('ogeler') or {}) if os.path.exists(kp) else {}
os.makedirs(od, exist_ok=True); R = {}
try: F = ImageFont.truetype('DejaVuSans.ttf', 18)
except Exception: F = ImageFont.load_default()
def lab(a): return cv2.cvtColor(np.asarray(a, np.float32) / 255.0, cv2.COLOR_RGB2Lab)
for olcu, H in (('8x10', 3000), ('16x20', 6000)):
    s = H / 10800.0; yar = int(round(150 / s)); satir = []
    for ad, v in ku.items():
        if 'merkez' not in v or ad not in K: continue
        cx, cy = K[ad][0] + v['merkez'][0], K[ad][1] + v['merkez'][1]; b = (cx - yar, cy - yar, cx + yar, cy + yar)
        a, c = [np.asarray(I.crop(b)) for I in (T, Lk)]
        a, c = [cv2.resize(I, (300, 300), interpolation=cv2.INTER_AREA) for I in (a, c)]
        r = max(10, int(round(3 * v.get('olcek', 4) * s)) + 6); yy, xx = np.mgrid[0:300, 0:300]; ic_ = (yy - 150) ** 2 + (xx - 150) ** 2 <= (r - 6) ** 2 + 4
        dL = float(np.abs(lab(c)[..., 0] - lab(a)[..., 0])[ic_].max())   # yalniz leke dairesi (3 x olcek); JPEG yeniden kodlama farki disarida
        y_ = (og.get(ad) or {}).get('yerel') or {}
        R.setdefault(olcu, {})[ad] = dict(dL_baski=round(dL, 2), genlik=v.get('genlik_L'), boy=v.get('boy'), yer=v.get('yer'), uzaklik=v.get('uzaklik'), max6=y_.get('max6'), farkd6=y_.get('farkd6'))
        m = Image.fromarray(c.copy()); d = ImageDraw.Draw(m)
        d.ellipse((150 - r, 150 - r, 150 + r, 150 + r), outline=(255, 0, 0), width=2)
        t = Image.new('RGB', (3 * 300 + 40, 300 + 30), 'white'); dr = ImageDraw.Draw(t)
        f6 = y_.get('farkd6'); m6 = y_.get('max6')
        dr.text((5, 4), f"{olcu} %100 | {ad} {v.get('genlik_L')} L* {v.get('boy')} {v.get('yer')} dt {v.get('uzaklik')} | max6 {m6 if m6 is None else round(m6, 2)} farkd6 {f6 if f6 is None else round(f6, 2)} | baski dL* {dL:.1f}", fill='black', font=F)
        for i, I in enumerate((Image.fromarray(a), Image.fromarray(c), m)): t.paste(I, (10 + i * 310, 28))
        satir.append(t)
    if not satir: continue
    G = Image.new('RGB', (satir[0].width, sum(t.height for t in satir)), 'white'); y = 0
    for t in satir: G.paste(t, (0, y)); y += t.height
    G.save(f'{od}/{et}_{olcu}.png')
json.dump(R, open(f'{od}/{et}.json', 'w'), indent=1); print(et, json.dumps(R))
