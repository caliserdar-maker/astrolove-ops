"""Goz kontrol paftalari (Merkez 29 Kas EK GOREV: W06-W09'da durdurulan 8 cift; docs/standart499/goz_kontrol/4_sekiz_cift/).
W06-W09 dosyasi basina (en buyuk kenar <= 1200 px, ESKI / YENI etiketli):
  <dosya>_TAM.jpg            : tam kart, ESKI (galeri girdisi) sol / YENI sag, ayni olcek
  <dosya>_k<j>_YAZI_1e1.jpg  : poster kutusunun yazi bandi (kutu yuksekliginin %62-%97'si), ESKI ust / YENI alt, 1:1
  <dosya>_BASLIK_SOL_1e1.jpg / _BASLIK_SAG_1e1.jpg : (W07-W09) Canva baslik bandi 1:1 KUCULTMESIZ, iki yarim (x 700-1500 / 1500-2300,
                               y 300-470; 1:1 baslik 1200 px'e sigmiyor), ESKI ust / YENI alt
  <dosya>_BASLIK_KONTRAST4.jpg : ayni bant x 700-2300, 4 kat kontrast (iz kontrolu; ESKI ust / YENI alt, x 0.75 kucultulmus)
Ayrica --ref verilirse (onceki onayli kosunun yeni/ klasoru) her cikti dosyasinin sha256'si ref ile karsilastirilir -> ESIT.json
(bilinen PASS ciftinin degismedigini gosterir; ref'te olmayan dosya None).
Kullanim: python goz8.py --eski _g --yeni _o/yeni --is _o/IS.json --cikti DIR [--ref DIR]
"""
import argparse, hashlib, json, os, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

EKLER = ('_W06_GENEL.jpg', '_W07_MB.jpg', '_W08_DB.jpg', '_W09_PW.jpg')
BASLIK_BANT = (700, 300, 2300, 470)
BASLIK_YARIM = (('SOL', (700, 300, 1500, 470)), ('SAG', (1500, 300, 2300, 470)))


def et(im, x, y, t, fn):
    d = ImageDraw.Draw(im)
    d.rectangle((x, y, x + 13 * len(t) + 12, y + 28), fill=(255, 255, 255))
    d.text((x + 6, y + 2), t, fill=(0, 0, 0), font=fn)


def ust_alt(a, c, fn):
    S = 30
    im = Image.new('RGB', (a.width, a.height + c.height + 2 * S), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text((6, 4), 'ESKI (galeri)', fill=(0, 0, 0), font=fn); im.paste(a, (0, S))
    d.text((6, S + a.height + 4), 'YENI', fill=(0, 0, 0), font=fn); im.paste(c, (0, 2 * S + a.height))
    return im


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--eski', required=True); ap.add_argument('--yeni', required=True); ap.add_argument('--is', dest='is_json', required=True)
    ap.add_argument('--cikti', required=True); ap.add_argument('--ref', default='')
    a = ap.parse_args(argv)
    os.makedirs(a.cikti, exist_ok=True)
    fn = ImageFont.load_default(size=22)
    IS = json.load(open(a.is_json)); yaz = []
    for f, kutular in IS.items():
        if not f.endswith(EKLER):
            continue
        yp = os.path.join(a.yeni, f.replace('.jpg', '_YENI_TUM_ALTIN.jpg'))
        if not os.path.isfile(yp):
            continue
        A = Image.open(os.path.join(a.eski, f)).convert('RGB'); C = Image.open(yp).convert('RGB')
        k = f[:-4]
        im = Image.new('RGB', (A.width * 2 + 20, A.height), (255, 255, 255)); im.paste(A, (0, 0)); im.paste(C, (A.width + 20, 0))
        im.thumbnail((1200, 1200)); et(im, 0, 0, 'ESKI (galeri)', fn); et(im, im.width // 2 + 4, 0, 'YENI', fn)
        p = os.path.join(a.cikti, f'{k}_TAM.jpg'); im.save(p, quality=88); yaz.append(p)
        for j, (kt, _) in enumerate(kutular):
            x0, y0, x1, y1 = kt; h = y1 - y0; b = (x0, y0 + int(0.62 * h), x1, y0 + int(0.97 * h))
            im = ust_alt(A.crop(b), C.crop(b), fn); im.thumbnail((1200, 1200))
            p = os.path.join(a.cikti, f'{k}_k{j + 1}_YAZI_1e1.jpg'); im.save(p, quality=88); yaz.append(p)
        if not f.endswith('_W06_GENEL.jpg'):
            for ad, bb in BASLIK_YARIM:                 # 1:1, kucultme yok
                im = ust_alt(A.crop(bb), C.crop(bb), fn)
                p = os.path.join(a.cikti, f'{k}_BASLIK_{ad}_1e1.jpg'); im.save(p, quality=92); yaz.append(p)
            kon = lambda x: ImageEnhance.Contrast(x).enhance(4.0)
            im = ust_alt(kon(A.crop(BASLIK_BANT)), kon(C.crop(BASLIK_BANT)), fn); im.thumbnail((1200, 1200))
            p = os.path.join(a.cikti, f'{k}_BASLIK_KONTRAST4.jpg'); im.save(p, quality=92); yaz.append(p)
    if a.ref:
        E = {}
        for f in sorted(os.listdir(a.yeni)):
            if f.endswith('_YENI_TUM_ALTIN.jpg'):
                r = os.path.join(a.ref, f)
                E[f] = (sha(os.path.join(a.yeni, f)) == sha(r)) if os.path.isfile(r) else None
        json.dump(E, open(os.path.join(a.cikti, 'ESIT.json'), 'w'), indent=1)
        print('GOZ8 ESIT', E)
    print('GOZ8', len(yaz), 'pafta')
    return 0


if __name__ == '__main__':
    sys.exit(main())
