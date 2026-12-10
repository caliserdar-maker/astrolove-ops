#!/usr/bin/env python3
"""15 sn+ poster videosu icin E3 ses katmani (Merkez 11 Ara kararlari a ve b; yerel kur_e3.py ile ayni isleme).

Kararlar:
  a) gercek tepe sinirlayici: 4x asiri ornekli tepe, 5 ms ileri bakis, 80 ms birakma (yerel betik/kurgu.py sinirla ile ayni);
     esik -1.6 dBFS; kapi: kodlanmis AAC'de ebur128 gercek tepe <= -1.1 dBTP (Merkez siniri -1.0, yazilan deger tek ondalik).
  b) muzik kesilmez ve sonduRULMEZ: yumusak giris/sonme (afade) YOK. Kesit [bas, bas + sure) muzigin kendi girisini ve dogal
     kapanisini icermeli. Kapilar (govde = kesitte en yuksek 100 ms RMS):
       - kesitten ONCEKI muzik sessiz (en yuksek 100 ms RMS <= govde - 35 dB): giris kesilmedi
       - kesitten SONRAKI muzik sessiz (ayni esik): kapanis kesilmedi
       - kesitin ilk 50 ms'i <= govde - 25 dB, son 100 ms'i <= govde - 35 dB (video15_ses_egrisi.py ile ayni esikler)
     Video suresi muzigin dogal kapanisina gore secilir (v5e3: 486 kare = 16.2 sn, muzik 0.5-16.7 sn).
Seviye: -16 LUFS (+-0.5 kapisi), AAC 192k 48 kHz stereo.
Kullanim: video15_e3_ses.py --muzik E3.mp3 --bas 0.5 --sure 16.2 --cikti ses.m4a --json ses.json [--ffmpeg ffmpeg]
Cikis kodu: tum kapilar PASS 0, degilse 1 (dosya yine yazilir, json'da hata listesi)."""
import argparse, json, os, re, subprocess, sys, tempfile
import numpy as np

SR = 48000
HEDEF_LUFS, ESIK_DBFS, TEPE_KAPI = -16.0, -1.6, -1.1


def coz(ff, yol):
    """Muzik -> float32 stereo 48 kHz (ffmpeg)."""
    r = subprocess.run([ff, '-v', 'error', '-i', yol, '-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
    if r.returncode != 0:
        sys.exit(f'DUR: muzik cozulemedi: {r.stderr.decode(errors="replace")[-300:]}')
    return np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def yaz_wav(yol, z):
    """32-bit float WAV (soundfile gerektirmez)."""
    import wave  # wave float yazamaz; elle RIFF basligi
    d = z.astype('<f4').tobytes()
    bas = b'RIFF' + (36 + len(d)).to_bytes(4, 'little') + b'WAVEfmt ' + (16).to_bytes(4, 'little') + (3).to_bytes(2, 'little') + \
        (2).to_bytes(2, 'little') + SR.to_bytes(4, 'little') + (SR * 8).to_bytes(4, 'little') + (8).to_bytes(2, 'little') + \
        (32).to_bytes(2, 'little') + b'data' + len(d).to_bytes(4, 'little')
    with open(yol, 'wb') as f:
        f.write(bas + d)


def olc(ff, yol):
    """ebur128: (entegre LUFS, gercek tepe dBTP) — is akisindaki olc() ile ayni ayristirma (son ozet satirlari)."""
    e = subprocess.run([ff, '-hide_banner', '-nostats', '-v', 'info', '-i', yol, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    i = re.findall(r'^\s+I:\s+(-?[0-9.]+) LUFS', e, re.M); p = re.findall(r'^\s+Peak:\s+(-?[0-9.]+|-inf) dBFS', e, re.M)
    if not i or not p:
        sys.exit('DUR: ebur128 olculemedi')
    return float(i[-1]), (float('-inf') if p[-1] == '-inf' else float(p[-1]))


def sinirla(z, esik):
    """4x asiri ornekli tepeye gore kazanc egrisi: 5 ms ileri bakis, 80 ms birakma. Donus: (z, en buyuk azalma dB). Yerel kurgu.py ile ayni."""
    from scipy.signal import resample_poly
    from scipy.ndimage import maximum_filter1d
    up = np.abs(resample_poly(z, 4, 1, axis=0)).max(1)
    tp = up.reshape(-1, 4).max(1)[:len(z)]
    tp = np.pad(tp, (0, len(z) - len(tp)))
    g = np.minimum(1.0, esik / np.maximum(tp, 1e-12))
    if g.min() >= 1.0:
        return z, 0.0
    la = int(0.005 * SR)
    g = -maximum_filter1d(-g, size=2 * la + 1)
    rel = np.exp(-1 / (0.08 * SR)); h = g.copy()
    for i in range(1, len(h)):
        h[i] = min(g[i], h[i - 1] * rel + (1 - rel) * 1.0) if h[i - 1] < g[i] else g[i]
    h = np.convolve(np.pad(h, (la // 2, la - 1 - la // 2), mode='edge'), np.ones(la) / la, mode='valid')
    h = np.minimum(h, g)
    return z * h[:, None], round(float(-20 * np.log10(h.min())), 2)


def db(x):
    x = np.asarray(x, dtype=np.float64)
    return float(20 * np.log10(max(np.sqrt(np.mean(np.square(x))) if x.size else 0.0, 1e-9)))


def en_yuksek_100ms(m):
    w = SR // 10
    if len(m) == 0:
        return -180.0
    if len(m) < w:
        return db(m)
    return max(db(m[i:i + w]) for i in range(0, len(m) - w + 1, w // 2))


def dogallik(x, b0, b1):
    """Kesit [b0, b1) ornek; mono uzerinde giris/kapanis kapilari."""
    m = x.mean(1); k = m[b0:b1]
    govde = en_yuksek_100ms(k)
    r = {'govde_100ms_max_dBFS': round(govde, 1), 'once_max_dBFS': round(en_yuksek_100ms(m[:b0]), 1),
         'sonra_max_dBFS': round(en_yuksek_100ms(m[b1:]), 1), 'sonra_sure_sn': round((len(m) - b1) / SR, 3),
         'ilk_50ms_dBFS': round(db(k[:SR // 20]), 1), 'son_100ms_dBFS': round(db(k[-SR // 10:]), 1)}
    h = []
    if r['once_max_dBFS'] > govde - 35: h.append('giris_kesik: kesitten once muzik sesli')
    if r['sonra_max_dBFS'] > govde - 35: h.append('kapanis_kesik: kesitten sonra muzik sesli')
    if r['ilk_50ms_dBFS'] > govde - 25: h.append('sert_baslangic')
    if r['son_100ms_dBFS'] > govde - 35: h.append('kesik_bitis')
    return r, h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--muzik', required=True); ap.add_argument('--bas', type=float, required=True); ap.add_argument('--sure', type=float, required=True)
    ap.add_argument('--cikti', required=True); ap.add_argument('--json', required=True); ap.add_argument('--ffmpeg', default='ffmpeg')
    g = ap.parse_args()
    ff = g.ffmpeg
    x = coz(ff, g.muzik)
    b0 = int(round(g.bas * SR)); n = int(round(g.sure * SR)); b1 = b0 + n
    r = {'muzik_sure_sn': round(len(x) / SR, 3), 'bas_sn': g.bas, 'sure_sn': g.sure, 'yumusak_giris_sonme': 'yok'}
    hata = []
    if g.bas < 0 or b1 > len(x):
        hata.append(f'kesit muzik disinda ({g.bas}+{g.sure} > {len(x) / SR:.3f} sn)')
        r['hata'] = hata; r['PASS'] = False
        json.dump(r, open(g.json, 'w'), ensure_ascii=False, indent=1); print(json.dumps(r, ensure_ascii=False)); sys.exit(1)
    d, h = dogallik(x, b0, b1); r.update(d); hata += h
    y = x[b0:b1].copy()
    with tempfile.TemporaryDirectory() as t:
        ham = os.path.join(t, 'ham.wav'); yaz_wav(ham, y)
        I0, _ = olc(ff, ham); gk = HEDEF_LUFS - I0
        for deneme in range(6):
            z, az = sinirla(y * 10 ** (gk / 20), 10 ** (ESIK_DBFS / 20))
            ara = os.path.join(t, 'z.wav'); yaz_wav(ara, z)
            k = subprocess.run([ff, '-v', 'error', '-y', '-i', ara, '-ar', str(SR), '-ac', '2', '-c:a', 'aac', '-b:a', '192k', g.cikti], capture_output=True, text=True)
            if k.returncode != 0:
                sys.exit(f'DUR: AAC kodlama: {k.stderr[-300:]}')
            I, tp = olc(ff, g.cikti)
            gk_kullanilan = gk
            if abs(I - HEDEF_LUFS) <= 0.15 and tp <= TEPE_KAPI:
                break
            gk += HEDEF_LUFS - I
    r.update({'kesit_lufs': I0, 'kazanc_dB': round(gk_kullanilan, 2), 'sinirlayici_azalma_dB': az, 'sinirlayici_esik_dBFS': ESIK_DBFS, 'deneme': deneme + 1,
              'ses_lufs': I, 'ses_tepe_dBTP': tp})
    if abs(I - HEDEF_LUFS) > 0.5: hata.append(f'LUFS {I} (-16 +-0.5)')
    if not tp <= TEPE_KAPI: hata.append(f'gercek tepe {tp} dBTP (en cok {TEPE_KAPI})')
    r['hata'] = hata; r['PASS'] = not hata
    json.dump(r, open(g.json, 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(r, ensure_ascii=False))
    sys.exit(0 if r['PASS'] else 1)


if __name__ == '__main__':
    main()
