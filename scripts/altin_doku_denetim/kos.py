# Denetim surucusu (18 Ara): her girdiyi iki olcekte olcer: 'yarim' (7200 genislikli dosyada 0.5) ve 'mockup' (poster eni 1190 px,
# canli galeri MB mockup'i ile ayni olcek). Cikti: <ad>_<olcek>.json + _kirpim.jpg + _maske.png
import sys, os, json, numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import olc
Image.MAX_IMAGE_PIXELS = None
giris, cik = sys.argv[1], sys.argv[2]
os.makedirs(cik, exist_ok=True)
for f in sorted(os.listdir(giris)):
    if not f.lower().endswith(('.jpg', '.png')): continue
    im = Image.open(os.path.join(giris, f)).convert('RGB'); W, H = im.size
    for ol, gen in (('yarim', W // 2 if W > 4000 else W), ('mockup', 1190)):
        a = np.asarray(im.resize((gen, round(H * gen / W)), Image.LANCZOS)).astype(np.float32)
        S, R = olc.olc(a); S.update(dosya=f, olcek=ol, boyut=[gen, round(H * gen / W)])
        b = f'{cik}/{os.path.splitext(f)[0]}_{ol}'
        json.dump(S, open(b + '.json', 'w'), indent=1)
        olc.pafta(a, R, b + '_kirpim.jpg', boy=360 if ol == 'yarim' else 200)
        print(f, ol, json.dumps({k: {kk: v.get(kk) for kk in ('n', 'lab', 'dE00_sembol', 'yon_aci_sembol', 'L_yayilim', 'doku_orani')} for k, v in S['ogeler'].items()}), flush=True)
    if W > 4000:
        im.resize((1400, round(H * 1400 / W)), Image.LANCZOS).save(f'{cik}/{os.path.splitext(f)[0]}_1400.jpg', quality=92)
