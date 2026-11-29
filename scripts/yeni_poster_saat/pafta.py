#!/usr/bin/env python3
"""Burc saati tasarim denemesi paftalari (29 Kas 2026). Siralama / puan / tavsiye YOK; bicimler alfabetik (halka, igne, yaprak).
PAFTA_YELKOVAN: 3 yelkovan bicimi yan yana: kare kucuk gorunum + yelkovan bolgesi 1:1 kirpim + olculer (OLCUM_3000x3000.json).
PAFTA_ORAN: yelkovansiz kare 3000x3000 ve dikdortgen 3000x4000 yan yana (ayni yukseklikte).
Kullanim: pafta.py --cikti DIR (saat_uret.py ciktisi)"""
import argparse, json, os
from PIL import Image, ImageDraw, ImageFont

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONT = os.path.join(KOK, 'sosyal', 'pin_v6', 'assets', 'EBGaramond-Regular.ttf')
BICIM = [('halka', 'Halka'), ('igne', 'Igne'), ('yaprak', 'Yaprak')]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cikti', required=True)
    g = ap.parse_args()
    O = json.load(open(os.path.join(g.cikti, 'OLCUM_3000x3000.json')))
    f = ImageFont.truetype(FONT, 34); fb = ImageFont.truetype(FONT, 44)
    kol, kenar = 900, 40
    kirp = (1500 - 300, 1500 + 200, 1500 + 300, 2700)            # yelkovan bolgesi (1:1, 600x1000)
    H = kenar + 900 + 30 + 1000 + 30 + 200 + kenar
    P = Image.new('RGB', (kenar + 3 * kol + 2 * kenar + kenar, H), (236, 233, 228))
    d = ImageDraw.Draw(P)
    for i, (b, ad) in enumerate(BICIM):
        x = kenar + i * (kol + kenar)
        n = f'SAAT_CANCER_3000x3000_YELKOVAN_{b.upper()}_CANCER_LIBRA'
        im = Image.open(os.path.join(g.cikti, n + '.jpg'))
        P.paste(im.resize((kol, kol), Image.LANCZOS), (x, kenar))
        P.paste(im.crop(kirp), (x + (kol - 600) // 2, kenar + 900 + 30))
        y = O[n]['yelkovan']
        yb = O[n]['yelkovan_bosluk']
        t = [f'Bicim: {ad}', f"boy {y['boy_px']} px, en genis {y['en_genis_px']} px (3000 px tuval)",
             f"orta glife {yb['orta_glif']} px, CANCER_LIBRA'ya {yb['hedef']} px"]
        ty = kenar + 900 + 30 + 1000 + 30
        d.text((x, ty), t[0], font=fb, fill=(30, 30, 40))
        d.text((x, ty + 62), t[1], font=f, fill=(30, 30, 40))
        d.text((x, ty + 108), t[2], font=f, fill=(30, 30, 40))
    P.save(os.path.join(g.cikti, 'PAFTA_YELKOVAN_3_BICIM.jpg'), quality=90)
    # kare + 3:4
    a = Image.open(os.path.join(g.cikti, 'SAAT_CANCER_3000x3000_YELKOVANSIZ.jpg'))
    b = Image.open(os.path.join(g.cikti, 'SAAT_CANCER_3000x4000_YELKOVANSIZ.jpg'))
    h = 1200
    a2, b2 = a.resize((h, h), Image.LANCZOS), b.resize((900, h), Image.LANCZOS)
    Q = Image.new('RGB', (kenar * 3 + h + 900, kenar * 2 + h + 70), (236, 233, 228))
    Q.paste(a2, (kenar, kenar)); Q.paste(b2, (kenar * 2 + h, kenar))
    dq = ImageDraw.Draw(Q)
    dq.text((kenar, kenar + h + 15), 'Kare 3000x3000', font=fb, fill=(30, 30, 40))
    dq.text((kenar * 2 + h, kenar + h + 15), 'Dikdortgen 3:4, 3000x4000', font=fb, fill=(30, 30, 40))
    Q.save(os.path.join(g.cikti, 'PAFTA_KARE_DIKDORTGEN.jpg'), quality=90)
    print('PAFTA_YELKOVAN_3_BICIM.jpg', P.size, 'PAFTA_KARE_DIKDORTGEN.jpg', Q.size)


if __name__ == '__main__':
    main()
