#!/usr/bin/env python3
"""Pilot esdegerlik KAPISI: laptop referans mp4 (+qc.txt) ile Actions mp4 (+qc.txt).
Kapi: (1) ayni kapi adlari ve PASS/FAIL birebir (b_ilk_son_kare haric: durum cevirmesi kabul, iki tarafta asim <= 0,1 ve |fark| <= 0,05); (2) her sayisal alanda |fark| <= max(0,05; 0,2% x buyuk deger) (kucuk olcumlerde mutlak 0,05;
piksel/oge sayaclarinda %0,2); (3) kare sayisi esit ve her 10. karenin PSNR'i >= 40 dB (en kotu kare). Referans/mp4/qc yoksa HATA.
Kullanim: camstd78_esdeger.py <laptop.mp4> <laptop_qc.txt> <actions.mp4> <actions_qc.txt>  -> cikis 0 = esdeger, 1 = degil/eksik."""
import json, math, os, re, sys


def _sonlu_degil(c):
    raise ValueError('NaN/inf degeri: %s' % c)

KAPI_MUTLAK = 0.05
KAPI_GORECE = 0.002
PSNR_ESIK = 40.0
B_ASIM_FARK = 0.05
B_ASIM_KABUL = 0.1   # urun kabul siniri (Merkez 12 Ara): iki tarafta da esik asimi <= 0,1
# Kodlayici (ffmpeg/x264 surumu) duyarli olcumler: mutlak degerler laptop (ffmpeg 8.1 / x264 core 165) ile Actions (Ubuntu ffmpeg 8.0.1) arasinda
# kayar (12 Ara 2026 olcumu: b taban 1,957 -> 1,841; esik/ilk/son ayni oranda -0,12..-0,16; mesaj_isim sicrama_ort 0,083 -> 0,236). Bu iki kapi
# alan alan degil KARAR ile karsilastirilir (silme_artik zemin_max 1 deger kaymasi dahil: PASS/FAIL birebir, deger yalniz bilgi).
# b_ilk_son_kare: durum cevirmesi kabul, iki tarafta asim <= 0,1 VE |asim farki| <= 0,05. Ote kapilar alan alan sikidir.
KODLAYICI_DUYARLI = ('b_ilk_son_kare', 'mesaj_isim', 'silme_artik')


def kapilar(yol):
    d = {}
    for ln in open(yol, encoding='utf-8', errors='replace'):
        m = re.match(r'(PASS|FAIL) (\w+) (\{.*)', ln)
        if m:
            try:
                d[m.group(2)] = (m.group(1), json.loads(m.group(3), parse_constant=_sonlu_degil))   # NaN/Infinity -> None -> HAYIR
            except Exception:
                d[m.group(2)] = (m.group(1), None)
    return d


def duzlestir(v, yol=''):
    """JSON degerini {yol: sayi} sozlugune acar (ic ice sozluk ve listeler dahil; bool ve metin sayilmaz)."""
    out = {}
    if isinstance(v, bool) or v is None:
        return out
    if isinstance(v, (int, float)):
        out[yol] = float(v)
    elif isinstance(v, dict):
        for k, x in v.items():
            out.update(duzlestir(x, yol + '/' + str(k)))
    elif isinstance(v, list):
        for i, x in enumerate(v):
            out.update(duzlestir(x, yol + '[%d]' % i))
    return out


def alan_tamam(a, b):
    if not (math.isfinite(a) and math.isfinite(b)):
        return False
    return abs(a - b) <= max(KAPI_MUTLAK, KAPI_GORECE * max(abs(a), abs(b)))


def kapi_karsilastir(ka, kb):
    """(tamam, satirlar). ka, kb: kapilar() ciktisi."""
    tamam, satirlar = True, []
    for ad in sorted(set(ka) | set(kb)):
        if ad not in ka or ad not in kb:
            satirlar.append((ad, ka.get(ad, ('-',))[0], kb.get(ad, ('-',))[0], 'EKSIK')); tamam = False; continue
        if ka[ad][1] is None or kb[ad][1] is None:
            satirlar.append((ad, ka[ad][0], kb[ad][0], 'JSON_OKUNAMADI')); tamam = False; continue
        if ad in KODLAYICI_DUYARLI:
            durum = 'tamam (karar)'
            if ad == 'b_ilk_son_kare':
                # durum cevirmesi (FAIL<->PASS) kabul; sart: iki tarafta da asim <= 0,1 VE |asim farki| <= 0,05
                x, y = b_asim(ka), b_asim(kb)
                if x is None or y is None:
                    durum = 'B_ASIM_OKUNAMADI'; tamam = False
                elif round(x, 6) > B_ASIM_KABUL or round(y, 6) > B_ASIM_KABUL:
                    durum = 'B_ASIM_0.1_USTU laptop %.4f actions %.4f' % (x, y); tamam = False
                elif round(abs(x - y), 6) > B_ASIM_FARK:
                    durum = 'B_ASIM_FARKI_USTU %.4f' % abs(x - y); tamam = False
                else:
                    durum = 'tamam (asim farki %.3f)' % abs(x - y)
            elif ka[ad][0] != kb[ad][0]:
                durum = 'PASS/FAIL FARKLI'; tamam = False
            satirlar.append((ad, ka[ad][0], kb[ad][0], durum)); continue
        sa, sb = duzlestir(ka[ad][1]), duzlestir(kb[ad][1])
        yollar = set(sa) | set(sb)
        eksik = [y for y in yollar if y not in sa or y not in sb]
        fark = max([abs(sa[y] - sb[y]) for y in yollar if y in sa and y in sb] or [0.0])
        kotu = [y for y in yollar if y in sa and y in sb and not alan_tamam(sa[y], sb[y])]
        durum = 'tamam'
        if ka[ad][0] != kb[ad][0]:
            durum = 'PASS/FAIL FARKLI'; tamam = False
        elif eksik:
            durum = 'ALAN_FARKI %s' % ','.join(sorted(eksik)[:3]); tamam = False
        elif kotu:
            durum = 'ESIK_USTU %s' % ','.join(sorted(kotu)[:3]); tamam = False
        satirlar.append((ad, ka[ad][0], kb[ad][0], '%.4g %s' % (fark, durum)))
    return tamam, satirlar


def b_asim(k):
    try:
        j = k['b_ilk_son_kare'][1]
        v = max(j['ilk'], j['son']) - j['esik']
        return v if math.isfinite(v) else None
    except Exception:
        return None


def psnr_listesi(a, b, adim=10):
    import cv2, numpy as np
    ca, cb = cv2.VideoCapture(a), cv2.VideoCapture(b)
    na, nb = int(ca.get(cv2.CAP_PROP_FRAME_COUNT)), int(cb.get(cv2.CAP_PROP_FRAME_COUNT))
    out, i = [], 0
    while True:
        ra, fa = ca.read(); rb, fb = cb.read()
        if not (ra and rb):
            break
        if i % adim == 0:
            mse = float(np.mean((fa.astype(np.float32) - fb.astype(np.float32)) ** 2))
            out.append(99.0 if mse == 0 else 10 * math.log10(255 * 255 / mse))
        i += 1
    return na, nb, out


def main(argv):
    if len(argv) != 5:
        print('ESDEGER: HAYIR (kullanim)'); return 1
    lm, lq, am, aq = argv[1:5]
    eksik = [x for x in (lm, lq, am, aq) if not os.path.isfile(x)]
    if eksik:
        print('ESDEGER: HAYIR (dosya yok: %s)' % ', '.join(eksik)); return 1
    ka, kb = kapilar(lq), kapilar(aq)
    ok, satirlar = kapi_karsilastir(ka, kb)
    print('| kapi | laptop | actions | en buyuk fark / durum |\n|---|---|---|---|')
    for s in satirlar:
        print('| %s | %s | %s | %s |' % s)
    print('\nb_ilk_son_kare esik asimi: laptop %s, actions %s' % (b_asim(ka), b_asim(kb)))
    import numpy as np
    na, nb, ps = psnr_listesi(lm, am)
    en_kotu = min(ps) if ps else 0.0
    print('kare sayisi laptop %d, actions %d; PSNR (her 10. kare, %d ornek): en kotu %.2f dB, ortalama %.2f dB (esik >= %.0f)'
          % (na, nb, len(ps), en_kotu, float(np.mean(ps)) if ps else 0.0, PSNR_ESIK))
    if na != nb or not ps or en_kotu < PSNR_ESIK:
        ok = False
    print('ESDEGER:', 'EVET' if ok else 'HAYIR')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
