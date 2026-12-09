"""Galeri 78 temas sayfalari: her sahne icin 78 ciftin urun cevresi kirpintisi (13 x 6), altinda cift adi + K3/K4 sonucu.
Kirpinti = yerlestir roi kutusu (urun + PAY), tum ciftlerde ayni kutu. Cikti: galeri78/TEMAS_<sahne>.jpg (1600 px genislik).
Kullanim: python temas78.py"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yerlestir as Y
import galeri78 as G

F = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 13)


def kutu(ad):
    pil = json.load(open(Y.D + 'pilot/dortgenler.json'))[ad]
    P = np.float32(pil['plaka_dis_TL_TR_BR_BL'] if ad in Y.CAM else pil['panel_dortgeni_TL_TR_BR_BL'])
    x0, y0, x1, y1 = Y._roi(P, 2250, 3000)
    return x0, y0, x1, y1


def main():
    man = json.load(open(G.OUT + 'MANIFEST.json'))['ciftler']
    cl = G.ciftler(); sutun, gw = 6, 1600 // 6
    for ad in Y.CAM + Y.STD:
        x0, y0, x1, y1 = kutu(ad); gh = round(gw * (y1 - y0) / (x1 - x0)); lh = 18
        S = Image.new('RGB', (sutun * gw, 13 * (gh + lh)), 'white'); d = ImageDraw.Draw(S)
        for i, c in enumerate(cl):
            im = Image.open(f'{G.OUT}{c}/{ad}.jpg').crop((x0, y0, x1, y1)).resize((gw - 4, gh), Image.LANCZOS)
            x, y = (i % sutun) * gw, (i // sutun) * (gh + lh); S.paste(im, (x, y))
            v = man.get(c, {}); k3 = v.get('K3', {}).get(ad, {}).get('sonuc', '?'); k4 = 'PASS' if v.get('K4') == 'PASS' else 'FAIL'
            ok = k3 == 'PASS' and k4 == 'PASS'
            d.text((x + 2, y + gh + 2), f'{c} {"PASS" if ok else "FAIL"}', font=F, fill=(0, 0, 0) if ok else (200, 0, 0))
        S.save(f'{G.OUT}TEMAS_{ad}.jpg', quality=90); print(ad, S.size, flush=True)


if __name__ == '__main__':
    main()
