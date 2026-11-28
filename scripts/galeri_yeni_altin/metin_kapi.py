"""D metin kapisi (77 cift oncesi): degistir.py isim ve mesaj KATMANINI _POSTER2000'den yapistirir; galeri posterindeki isim / mesaj
_POSTER2000'dekiyle ayni degilse karta YANLIS isim basilir. Her poster kutusunun yazi bandi ve _POSTER2000'in yazi bandi OCR ile
okunur (tesseract, psm 6); harf disi atilir, kucuk harf, kelimeler (>= 2 harf) birlestirilir; difflib orani >= ESIK ise PASS.
ESIK olcumden (Denetim 28 Kas): bilinen PASS (CL galeri, ayni isim) ve bilinen FAIL (CL galeri / baska ciftin posteri) degerleri
arasina konur; degerler METIN.json'a yazilir. Okunamayan (bos OCR) = DUR. Cikis 0 = tum kutular PASS.
Kullanim: python metin_kapi.py --girdi DIR --is IS.json --poster POSTER2000.jpg --rapor METIN.json
"""
import argparse, difflib, json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageOps

ESIK = 0.80
BANT_KUTU = (0.60, 0.97)      # galeri poster kutusu yuksekliginin orani (isimler + mesaj; kucuk burclar haric)
BANT_POSTER = (0.70, 0.90)    # _POSTER2000 (2000x3000): isim satiri ~0.72-0.75, mesaj ~0.83-0.87 (CL olcumu, katman.py KATMAN_BILGI)


def ocr(im, koyu, hedef_gen=2400):
    g = ImageOps.grayscale(im)
    if koyu:
        g = ImageOps.invert(g)
    s = hedef_gen / g.width
    g = g.resize((hedef_gen, max(1, round(g.height * s))), Image.LANCZOS)
    g = ImageOps.autocontrast(g)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'b.png'); g.save(p)
        r = subprocess.run(['tesseract', p, '-', '--psm', '6', '-l', 'eng'], capture_output=True, text=True, timeout=120)
    return r.stdout


def norm(t):
    return ' '.join(w for w in re.sub(r'[^a-z ]+', ' ', t.lower()).split() if len(w) >= 2)


def oran(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def poster_metin(poster):
    P = Image.open(poster).convert('RGB')
    y0, y1 = (int(f * P.height) for f in BANT_POSTER)
    return ocr(P.crop((0, y0, P.width, y1)), True)


def kutu_metin(im, kutu, zemin):
    x0, y0, x1, y1 = kutu
    h = y1 - y0
    return ocr(im.crop((x0, y0 + int(BANT_KUTU[0] * h), x1, y0 + int(BANT_KUTU[1] * h))), zemin == 'koyu')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--girdi', required=True); ap.add_argument('--is', dest='is_json', required=True)
    ap.add_argument('--poster', required=True); ap.add_argument('--rapor', required=True)
    a = ap.parse_args()
    ref = poster_metin(a.poster)
    rap = {'esik': ESIK, 'poster_ocr': norm(ref), 'kutular': [], 'hata': []}
    if not norm(ref):
        rap['hata'].append('poster OKUNAMADI')
    for f, kutular in json.load(open(a.is_json)).items():
        im = Image.open(os.path.join(a.girdi, f)).convert('RGB')
        for i, (k, z) in enumerate(kutular):
            t = kutu_metin(im, k, z)
            o = oran(t, ref)
            r = dict(dosya=f, kutu=i + 1, zemin=z, ocr=norm(t), oran=round(o, 3), gecti=bool(norm(t)) and o >= ESIK)
            rap['kutular'].append(r)
            if not r['gecti']:
                rap['hata'].append(f"{f} k{i + 1}: {'OKUNAMADI' if not norm(t) else f'oran {o:.3f} < {ESIK}'}")
            print('METIN', f, i + 1, z, round(o, 3), 'PASS' if r['gecti'] else 'DUR', '|', norm(t)[:60], flush=True)
    rap['durum'] = 'PASS' if not rap['hata'] else 'DUR'
    json.dump(rap, open(a.rapor, 'w'), indent=1, ensure_ascii=False)
    print('METIN_KAPI', rap['durum'], rap['hata'], '| poster:', rap['poster_ocr'][:60], flush=True)
    return 0 if not rap['hata'] else 1


if __name__ == '__main__':
    sys.exit(main())
