#!/usr/bin/env python3
"""15 sn v5 videosu (78 cift) kodlanmis dosya olcumu ve kapisi (Serdar 10 Ara v5 onayi; Merkez 78 gorevi).

Olcer (kodlanmis mp4 uzerinden, kare kare):
  - ust yazi ("Two signs / Your shared symbol") ve alt yazi (isimler + "Your names, your message") opakligi: video15_kapak.yazi_opaklik
    (yazi pikselleri - zemin pikselleri) / B sahnesindeki fark; maske cifte ozgu B sahnesinden.
  - kapi: kare 0-209 araliginda |ust - alt| <= 0.05; her iki yazi >= 0.9 araligi kesintisiz ve >= 4.0 sn; tam baslangic ve bitis
    kareleri ayni; ilk ve son kare kapaga ortalama fark < 3.
  - rapor: giris/cikis rampasi (0.1 -> 0.9 kare sayisi), gecis pencerelerinde ardisik kare farkinin tepesi.
  - temas karti: kapak kucuk gorunumu + ust yazi satiri + isim satiri (kare 120) + beklenen isimler.
Kullanim: video15_78_qc.py --mp4 V.mp4 --kaynak K.mp4 --kapak K.jpg --cift LEO_LIBRA --isim "POPPY & WYATT" --json O.json --kart O.jpg
Cikis 0 = PASS, 1 = FAIL (json yine yazilir).
"""
import argparse, json, os, sys
import numpy as np, cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import video15_kapak as v  # noqa: E402

GEC = {'kapak>yazi': (v.B_GIR, v.B_GIR + v.GEC), 'yazi>poster': (v.B_CIK, v.B_CIK + v.GEC),
       'poster>lacivert': (v.P_CIK, v.MIY_BAS), 'MakeItYours>kapak': (v.SON_GEC_BAS, v.SON_KAPAK)}


def main():
    ap = argparse.ArgumentParser()
    for a in ('--mp4', '--kaynak', '--kapak', '--cift', '--isim', '--json', '--kart'):
        ap.add_argument(a, required=True)
    g = ap.parse_args()
    s = v.sabit_kareler(g.kaynak)
    olc = v.yazi_olcer(s, v.b_sahnesi(s))
    kap = cv2.imread(g.kapak).astype(np.float32)
    cap = cv2.VideoCapture(g.mp4)
    p, d, yazi, f, ilk, son, k120 = None, [], {'ust': [], 'alt': []}, 0, None, None, None
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        x = cv2.resize(fr, (270, 480), interpolation=cv2.INTER_AREA).astype(np.float32)
        if p is not None:
            d.append(float(np.abs(x - p).mean()))
        p = x
        if f < v.MIY_BAS:
            for ad in yazi:
                yazi[ad].append(v.yazi_opaklik(fr, *olc[ad]))
        if f == 0:
            ilk = float(np.abs(fr.astype(np.float32) - kap).mean())
            k0 = fr.copy()
        if f == 120:
            k120 = fr.copy()
        son = fr
        f += 1
    son = float(np.abs(son.astype(np.float32) - kap).mean())
    r = {'cift': g.cift, 'isim_beklenen': g.isim, 'kare': f, 'ilk_kare_kapak_ort_fark': round(ilk, 2), 'son_kare_kapak_ort_fark': round(son, 2)}
    hata = []
    for ad, o in yazi.items():
        tam = [i for i, x in enumerate(o) if x >= 0.9]
        gir = [i for i, x in enumerate(o[:v.B_CIK]) if x >= 0.1]
        cik = [i for i in range(v.B_CIK, len(o)) if o[i] < 0.9]
        cik1 = [i for i in range(v.B_CIK, len(o)) if o[i] < 0.1]
        r[ad] = {'tam_ilk_kare': tam[0] if tam else None, 'tam_son_kare': tam[-1] if tam else None,
                 'tam_sure_sn': round(len(tam) / 30, 2), 'kesintisiz': bool(tam) and tam == list(range(tam[0], tam[-1] + 1)),
                 'giris_rampa_kare': (tam[0] - gir[0]) if tam and gir else None,
                 'cikis_rampa_kare': (cik1[0] - cik[0]) if cik and cik1 else None}
        if not r[ad]['kesintisiz'] or r[ad]['tam_sure_sn'] < 4.0:
            hata.append(f'{ad} yazi tam sure {r[ad]["tam_sure_sn"]} kesintisiz {r[ad]["kesintisiz"]}')
    # kapi penceresi: yazilardan biri gorunurken (opaklik >= 0.1); gorunmezken olcum zemindeki poster/kapak dokusunu olcer
    ciftler = list(zip(yazi['ust'][:v.B_CIK + v.GEC], yazi['alt'][:v.B_CIK + v.GEC]))
    gor = [(i, abs(a - b)) for i, (a, b) in enumerate(ciftler) if max(a, b) >= 0.1]
    fi, fark = max(gor, key=lambda t: t[1])
    r['ust_alt_opaklik_fark_max'] = round(fark, 3)
    r['ust_alt_opaklik_fark_max_kare'] = fi
    r['ust_alt_opaklik_fark_max_tum_0_209'] = round(max(abs(a - b) for a, b in ciftler), 3)
    if fark > 0.05:
        hata.append(f'ust/alt opaklik farki {fark:.3f} > 0.05 (kare {fi})')
    if (r['ust']['tam_ilk_kare'], r['ust']['tam_son_kare']) != (r['alt']['tam_ilk_kare'], r['alt']['tam_son_kare']):
        hata.append('ust/alt tam araligi farkli')
    if f != v.N:
        hata.append(f'kare {f} != {v.N}')
    if not (ilk < 3 and son < 3):
        hata.append('ilk/son kare kapaktan farkli')
    r['gecis_kare'] = {k: b - a for k, (a, b) in GEC.items()}
    r['gecis_tepe_fark'] = {k: round(max(d[a - 1:b]), 2) for k, (a, b) in GEC.items()}
    r['ardisik_fark_max'] = round(max(d), 2)
    r['kapi'] = 'PASS' if not hata else 'FAIL'
    r['hata'] = hata
    json.dump(r, open(g.json, 'w'), ensure_ascii=False, indent=1)
    # temas karti 540x330: sol kapak 120x213, sag ust yazi satiri + isim satiri, alt etiket
    kart = np.full((330, 540, 3), 255, np.uint8)
    kart[0:213, 0:120] = cv2.resize(k0, (120, 213), interpolation=cv2.INTER_AREA)
    if k120 is not None:
        kart[0:90, 120:540] = cv2.resize(k120[240:420, 100:980], (420, 90), interpolation=cv2.INTER_AREA)
        kart[95:213, 120:540] = cv2.resize(k120[1090:1340, 60:1020], (420, 118), interpolation=cv2.INTER_AREA)
    renk = (0, 120, 0) if r['kapi'] == 'PASS' else (0, 0, 220)
    cv2.putText(kart, g.cift, (6, 245), cv2.FONT_HERSHEY_SIMPLEX, 0.75, renk, 2)
    cv2.putText(kart, 'beklenen: ' + g.isim, (6, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    cv2.putText(kart, r['kapi'] + ' fark %.3f tam %.2fs' % (fark, r['ust']['tam_sure_sn']), (6, 315), cv2.FONT_HERSHEY_SIMPLEX, 0.6, renk, 2)
    cv2.imwrite(g.kart, kart, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(json.dumps({k: r[k] for k in ('cift', 'kapi', 'ust_alt_opaklik_fark_max', 'hata')}, ensure_ascii=False))
    sys.exit(0 if not hata else 1)


if __name__ == '__main__':
    main()
