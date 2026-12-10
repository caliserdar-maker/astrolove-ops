#!/usr/bin/env python3
"""15 sn v5 videosu (78 cift) kodlanmis dosya olcumu ve kapisi (Serdar 10 Ara v5 onayi; Merkez 78 gorevi).

Olcer (kodlanmis mp4 uzerinden, kare kare):
  - ust yazi ("Two signs / Your shared symbol") ve alt yazi (isimler + "Your names, your message") opakligi: her bolgenin yazi
    piksellerinde (maske cifte ozgu B sahnesinden) F = a*B + (1-a)*X en kucuk kareler uydurmasi; X plandaki diger katman (kare < 174
    kapak, 174-209 duvarda poster). Ilk surum (yazi - zemin farki) gecis sonunda poster dokusunu olcuyordu: onayli LEO_LIBRA bile
    kaliyordu (kosu 48505281740, 49/78 yanlis FAIL).
  - kapi: kare 0-209 her karede |ust - alt| <= 0.05; her iki yazi >= 0.9 araligi kesintisiz ve >= 4.0 sn; ilk ve son kare kapaga
    ortalama fark < 3. Tam araligin bas/son karesinin esitligi raporlanir.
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
    B = v.b_sahnesi(s)
    olc = v.yazi_olcer(s, B)
    kap = cv2.imread(g.kapak).astype(np.float32)
    gri = lambda x: cv2.cvtColor(np.clip(x, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    Bg, Kg = gri(B), gri(kap)
    pk = {}  # poster katmani kaynak kareleri (B -> poster gecisi icin)
    t_son = v.poster_t(v.B_CIK + v.GEC - 1)
    for i, fr in v.kaynak_akis(g.kaynak):
        if v.POSTER_T0 <= i <= int(np.floor(t_son)) + 1:
            pk[i] = gri(fr)
        if i > t_son + 1:
            break

    def x_katman(f):
        """Kare f'de B'nin karistigi diger katman (gri): f < B_CIK kapak, sonra poster katmani (plan zamani)."""
        if f < v.B_CIK:
            return Kg
        t = v.poster_t(f); a_ = int(np.floor(t)); k = t - a_
        return pk[a_] if k < 1e-6 else pk[a_] * (1 - k) + pk[a_ + 1] * k

    def opak(fr, f, bolge, maske):
        """B sahnesinin yazi piksellerindeki agirligi: F = a*B + (1-a)*X en kucuk kareler (X plan katmani)."""
        y0, y1 = bolge
        F = gri(fr)[y0:y1, 100:980][maske]; X = x_katman(f)[y0:y1, 100:980][maske]; b_ = Bg[y0:y1, 100:980][maske]
        return float(((F - X) * (b_ - X)).sum() / max(((b_ - X) ** 2).sum(), 1e-6))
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
        if f < v.B_CIK + v.GEC:
            for ad in yazi:
                yazi[ad].append(opak(fr, f, olc[ad][0], olc[ad][1]))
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
    # kapi: kare 0-209 (B sahnesinin bulundugu tum kareler) her karede |ust - alt| <= 0.05 (Merkez 10 Ara)
    ciftler = list(zip(yazi['ust'], yazi['alt']))
    fi, fark = max(((i, abs(a - b)) for i, (a, b) in enumerate(ciftler)), key=lambda t: t[1])
    r['ust_alt_opaklik_fark_max'] = round(fark, 3)
    r['ust_alt_opaklik_fark_max_kare'] = fi
    r['ust_alt_tam_aralik_ayni'] = (r['ust']['tam_ilk_kare'], r['ust']['tam_son_kare']) == (r['alt']['tam_ilk_kare'], r['alt']['tam_son_kare'])
    if fark > 0.05:
        hata.append(f'ust/alt opaklik farki {fark:.3f} > 0.05 (kare {fi})')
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
