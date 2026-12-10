#!/usr/bin/env python3
"""15 sn videonun ses egrisi ve yumusak giris/cikis kapisi (Serdar 10 Ara: "muzik yumusak baslasin ve bitsin").

Girdi: ham mono 48 kHz float32 (ffmpeg -ac 1 -ar 48000 -f f32le). Cikti: JSON (100 ms pencerede RMS dBFS egrisi).
Kapi (PASS/FAIL, cikis kodu 0/1):
  - sure hedef (varsayilan 15.0) +- 0.05 sn
  - ilk 50 ms RMS, govde (1.5-12.0 sn en yuksek pencere) seviyesinden en az 25 dB asagida (sert baslangic yok)
  - son 50 ms RMS, govdeden en az 35 dB asagida (kesik bitis yok, sessizlige iner)
  Bilgi (kapi degil; muzigin kendi vuruslari yukseltebilir): giris (0-1.2 sn) ve cikis (12.5-15.0 sn) egrisinde ters yonde en buyuk sicrama
Kullanim: video15_ses_egrisi.py ses.f32 cikti.json [hedef_sure_sn, varsayilan 15.0]
"""
import json, sys
import numpy as np

SR = 48000
HEDEF_SURE = float(sys.argv[3]) if len(sys.argv) > 3 else 15.0  # Merkez 11 Ara (karar b): video suresi muzigin dogal kapanisina gore; esikler degismedi


def db(x):
    x = np.asarray(x, dtype=np.float64)
    return float(20 * np.log10(max(np.sqrt(np.mean(np.square(x))) if x.size else 0.0, 1e-9)))


def olc(a):
    w = SR // 10
    egri = [round(db(a[i:i + w]), 1) for i in range(0, len(a) - w + 1, w)]
    govde = max(egri[15:120]) if len(egri) >= 120 else max(egri)
    giris, cikis = egri[:12], egri[125:]
    ters_giris = max([giris[i] - giris[i + 1] for i in range(len(giris) - 1)] or [0])
    ters_cikis = max([cikis[i + 1] - cikis[i] for i in range(len(cikis) - 1)] or [0])
    r = {'sure_sn': round(len(a) / SR, 3), 'govde_max_dBFS': govde,
         'ilk_50ms_dBFS': round(db(a[:SR // 20]), 1), 'son_50ms_dBFS': round(db(a[-SR // 20:]), 1),
         'giris_ters_sicrama_dB': round(ters_giris, 1), 'cikis_ters_sicrama_dB': round(ters_cikis, 1),
         'egri_100ms_dBFS': egri}
    hata = []
    if abs(r['sure_sn'] - HEDEF_SURE) > 0.05: hata.append('sure')
    if r['ilk_50ms_dBFS'] > govde - 25: hata.append('sert_baslangic')
    if r['son_50ms_dBFS'] > govde - 35: hata.append('kesik_bitis')
    r['kapi'] = 'PASS' if not hata else 'FAIL'
    r['hata'] = hata
    return r


def main():
    a = np.fromfile(sys.argv[1], dtype=np.float32)
    r = olc(a)
    json.dump(r, open(sys.argv[2], 'w'), indent=1)
    print({k: v for k, v in r.items() if k != 'egri_100ms_dBFS'})
    print('giris', r['egri_100ms_dBFS'][:14])
    print('cikis', r['egri_100ms_dBFS'][-27:])
    print('SES', r['kapi'])
    sys.exit(0 if r['kapi'] == 'PASS' else 1)


if __name__ == '__main__':
    main()
