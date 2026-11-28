"""D metin kapisi (77 cift oncesi): degistir.py isim ve mesaj KATMANINI _POSTER2000'den yapistirir; galeri posterindeki isim / mesaj
_POSTER2000'dekiyle ayni degilse karta YANLIS isim basilir. Dogruluk kaynagi: data/sosyal/instagram/IG_78_ORNEK_ISIM_TAGLINE.csv
(cift basina ornek isimler + tagline). Hem _POSTER2000 hem her galeri poster kutusu OCR ile okunur (tesseract psm 6) ve CSV ile:
  ISIM: sol_isim ve sag_isim OCR sozcukleri arasinda BIREBIR (kucuk harf, harf disi atilir) ve sol, sagdan ONCE (yer degistirme FAIL);
  MESAJ: sag_isim sozcugunden sonraki OCR metni ile tagline'in difflib orani >= MESAJ_ESIK.
Bilinen olcumler (Denetim 28 Kas, inceleme 1. tur bulgu 1 ve 10 sonrasi): RAPOR'da. Okunamayan / bos = DUR. Cikis 0 = hepsi PASS.
Kullanim: python metin_kapi.py --girdi DIR --is IS.json --poster POSTER2000.jpg --cift CIFT --csv CSV --rapor METIN.json
"""
import argparse, csv, difflib, json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageOps

MESAJ_ESIK = 0.90
BANT_KUTU = (0.715, 0.97)     # galeri poster kutusu yuksekliginin orani: isimler + mesaj (kucuk burc satiri 0.637-0.70 HARIC; inceleme bulgu 10)
BANT_POSTER = (0.70, 0.90)    # _POSTER2000 (2000x3000): isim satiri y 2158 (0.72), mesaj 2502-2606 (0.83-0.87); 7 ornekte olculdu
POSTER_BOYUT = (2000, 3000)


OCR_AYAR = ((2400, '6'), (3200, '6'), (2400, '11'), (1800, '6'))   # OCR harf hatasina karsi coklu okuma; kapi tanimi (birebir isim) degismez


def ocr(im, koyu):
    """-> OCR metinleri listesi (her ayar icin bir okuma)"""
    g0 = ImageOps.grayscale(im)
    if koyu:
        g0 = ImageOps.invert(g0)
    out = []
    with tempfile.TemporaryDirectory() as d:
        for gen, psm in OCR_AYAR:
            g = ImageOps.autocontrast(g0.resize((gen, max(1, round(g0.height * gen / g0.width))), Image.LANCZOS))
            p = os.path.join(d, 'b.png'); g.save(p)
            r = subprocess.run(['tesseract', p, '-', '--psm', psm, '-l', 'eng'], capture_output=True, text=True, timeout=120)
            if r.returncode:
                raise SystemExit(f'DUR: tesseract cikis {r.returncode}: {r.stderr[-200:]}')
            out.append(r.stdout)
    return out


def sozcuk(t):
    return re.sub(r'[^a-z ]+', ' ', t.lower()).split()


def denetle1(t, sol, sag, msj):
    w = sozcuk(t)
    if not w:
        return dict(gecti=False, neden='OKUNAMADI', ocr='', puan=0)
    if sol not in w or sag not in w:
        return dict(gecti=False, neden=f'isim yok (beklenen {sol} / {sag})', ocr=' '.join(w), puan=1)
    i, j = w.index(sol), len(w) - 1 - w[::-1].index(sag)
    if i >= j:
        return dict(gecti=False, neden='isim sirasi ters', ocr=' '.join(w), puan=1)
    kalan = ' '.join(x for x in w[j + 1:] if len(x) >= 2)
    o = difflib.SequenceMatcher(None, kalan, ' '.join(x for x in sozcuk(msj) if len(x) >= 2)).ratio()
    return dict(gecti=o >= MESAJ_ESIK, neden='' if o >= MESAJ_ESIK else f'mesaj oran {o:.3f} < {MESAJ_ESIK}', mesaj_oran=round(o, 3),
                ocr=' '.join(w), puan=2 + o)


def denetle(okumalar, sol, sag, msj):
    """her OCR okumasi ayri denetlenir; en iyi okuma (isimler birebir + en yuksek mesaj orani) secilir"""
    r = [denetle1(t, sol.lower(), sag.lower(), msj) for t in okumalar]
    return max(r, key=lambda x: (x['gecti'], x['puan']))


def beklenen(csv_yol, cift):
    for r in csv.DictReader(open(csv_yol, encoding='utf-8')):
        if r['cift'] == cift:
            return r['sol_isim'], r['sag_isim'], r['tagline']
    raise SystemExit(f'DUR: {cift} CSV de yok')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--girdi', required=True); ap.add_argument('--is', dest='is_json', required=True)
    ap.add_argument('--poster', required=True); ap.add_argument('--cift', required=True)
    ap.add_argument('--csv', required=True); ap.add_argument('--rapor', required=True)
    a = ap.parse_args()
    sol, sag, msj = beklenen(a.csv, a.cift)
    rap = {'mesaj_esik': MESAJ_ESIK, 'beklenen': [sol, sag, msj], 'kutular': [], 'hata': []}
    P = Image.open(a.poster).convert('RGB')
    if P.size != POSTER_BOYUT:
        rap['hata'].append(f'poster boyutu {P.size} != {POSTER_BOYUT}')
    y0, y1 = (int(f * P.height) for f in BANT_POSTER)
    rap['poster'] = denetle(ocr(P.crop((0, y0, P.width, y1)), True), sol, sag, msj)
    if not rap['poster']['gecti']:
        rap['hata'].append(f"_POSTER2000: {rap['poster']['neden']}")
    print('METIN poster', rap['poster'], flush=True)
    for f, kutular in json.load(open(a.is_json)).items():
        im = Image.open(os.path.join(a.girdi, f)).convert('RGB')
        for i, ((x0, yk0, x1, yk1), z) in enumerate(kutular):
            h = yk1 - yk0
            r = denetle(ocr(im.crop((x0, yk0 + int(BANT_KUTU[0] * h), x1, yk0 + int(BANT_KUTU[1] * h))), z == 'koyu'), sol, sag, msj)
            r.update(dosya=f, kutu=i + 1, zemin=z); rap['kutular'].append(r)
            if not r['gecti']:
                rap['hata'].append(f"{f} k{i + 1}: {r['neden']}")
            print('METIN', f, i + 1, z, 'PASS' if r['gecti'] else 'DUR', r.get('mesaj_oran'), r['neden'], '|', r['ocr'][:60], flush=True)
    rap['durum'] = 'PASS' if not rap['hata'] else 'DUR'
    json.dump(rap, open(a.rapor, 'w'), indent=1, ensure_ascii=False)
    print('METIN_KAPI', rap['durum'], rap['hata'], flush=True)
    return 0 if not rap['hata'] else 1


if __name__ == '__main__':
    sys.exit(main())
