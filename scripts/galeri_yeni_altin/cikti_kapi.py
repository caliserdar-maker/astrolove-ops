"""D cikti kapisi (inceleme 1. tur bulgu 3, 4, 11): degistir.py OLCUM_TUM.json'u uzerinden, dosya basina PASS / DUR.
  a) her poster kutusunda 6 oge (sembol, burc_a, burc_b, isimler, mesaj, halka) BULUNDU (sozluk; 'YOK' = DUR);
  b) halka (eski ince daire) geometrisi kutuya gore CL referansindan en cok HALKA_PAY px (merkez x, y ve yaricap). Referans: onayli CL
     kosusu 46161491148 OLCUM_TUM.json (Serdar 28 Kas "UYGUN"). Kutu / sablon kaymasini ve PW kutusunun yerini de denetler;
  c) BASLIK: W07-W10 ve W11_CI kartlarinda Canva basligi BULUNMALI ve yazi kutusu BASLIK_BOLGE icinde her kenara >= BASLIK_PAY px
     (uzun cift adi bolgeyi asarsa harfler eski renkte kalirdi); W03 / W06'da baslik bulunmamali (yanlis boyama).
  d) YAZI MERKEZI (Merkez 29 Kas, W03 mesaj kaymasi): isimler ve mesaj yerlestirilen alfa merkezi poster ekseninden (eski halka
     merkezi; sembol merkezi asimetrik sembolde yanlis eksen, 29 Kas) en cok MERKEZ_PAY px (degistir.py merkez_sapma; alan yoksa DUR). Olcum: dogru ciftlerde <= 4.5 px (kosu 46240358693, CL
     dahil), yildizli sahte W03'te eski kod +62 / yeni kod 1.0; hatali AQUARIUS_AQUARIUS / SAGITTARIUS_SAGITTARIUS ~ +63 / +74 (yaklasik).
Not: degistir.py'deki kutu disi assert yapisal bir guvencedir (kutu ve baslik disina yazilmadigini dogrular), FAIL ureten bir kalite
kapisi degildir. IoU degerleri bilgi olarak raporlanir (olculmus esik yok).
Kullanim: python cikti_kapi.py --olcum OLCUM_TUM.json --is IS.json --rapor CIKTI.json
"""
import argparse, json, sys

OGELER = ('sembol', 'burc_a', 'burc_b', 'isimler', 'mesaj', 'halka')
HALKA_PAY = 3
MERKEZ_PAY = 8
YAZI = ('isimler', 'mesaj')
BASLIK_PAY = 10
BASLIK_BOLGE = (900, 300, 2100, 470)     # degistir.py ile ayni
BASLIKLI = ('W07_MB', 'W08_DB', 'W09_PW', 'W10_WP', 'W11_CI')     # Serdar 29 Kas: r11 = W11_CI (W01_KAPAK degil)
# CL kosusu 46161491148: dosya eki -> kutu sirasina gore halka [cx, cy, r] (kutuya gore)
HALKA_REF = {'W03_KISISEL': [[570, 569, 395]],
             'W06_GENEL': [[213, 222, 156], [213, 222, 156], [213, 220, 157]],
             'W07_MB': [[520, 540, 379]], 'W08_DB': [[520, 538, 378]], 'W09_PW': [[516, 518, 449]]}


def ek_bul(f):
    for e in list(HALKA_REF) + ['W10_WP', 'W11_CI']:
        if f.endswith(f'_{e}.jpg'):
            return e
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--olcum', required=True); ap.add_argument('--is', dest='is_json', required=True); ap.add_argument('--rapor', required=True)
    a = ap.parse_args()
    O, IS = json.load(open(a.olcum)), json.load(open(a.is_json))
    hata, rap = [], {'halka_pay': HALKA_PAY, 'baslik_pay': BASLIK_PAY, 'merkez_pay': MERKEZ_PAY, 'dosyalar': {}}
    for f in IS:
        e = ek_bul(f); v = O.get(f)
        if e is None or v is None:
            hata.append(f'{f}: olcum / ek yok'); continue
        r = {}
        for i, p in enumerate(v['posterler']):
            eksik = [o for o in OGELER if not isinstance(p['ogeler'].get(o), dict)]
            if eksik:
                hata.append(f'{f} k{i + 1}: oge bulunamadi {eksik}')
            ref = HALKA_REF[e][i]; h = p['halka']
            fark = [h[j] - ref[j] for j in range(3)]
            r[f'k{i + 1}_halka_fark'] = fark
            for o in YAZI:
                sp = (p['ogeler'].get(o) or {}).get('merkez_sapma') if isinstance(p['ogeler'].get(o), dict) else None
                r[f'k{i + 1}_{o}_merkez_sapma'] = sp
                if sp is None or abs(sp) > MERKEZ_PAY:
                    hata.append(f'{f} k{i + 1}: {o} merkez sapmasi {sp} px (pay {MERKEZ_PAY})')
            if max(abs(x) for x in fark) > HALKA_PAY:
                hata.append(f'{f} k{i + 1}: halka {h} referans {ref} (pay {HALKA_PAY})')
        b = v.get('baslik')
        if e in BASLIKLI:
            if not b:
                hata.append(f'{f}: baslik bulunamadi')
            else:
                x0, y0, x1, y1 = b['yazi_kutu']; X0, Y0, X1, Y1 = BASLIK_BOLGE
                pay = min(x0 - X0, y0 - Y0, X1 - x1, Y1 - y1)
                r['baslik_pay'] = pay
                if pay < BASLIK_PAY:
                    hata.append(f'{f}: baslik yazisi bolge kenarina {pay} px (< {BASLIK_PAY})')
        elif b:
            hata.append(f'{f}: basliksiz kartta baslik boyandi {b.get("yazi_kutu")}')
        rap['dosyalar'][f] = r
    rap['hata'] = hata
    rap['durum'] = 'PASS' if not hata else 'DUR'
    json.dump(rap, open(a.rapor, 'w'), indent=1)
    print('CIKTI_KAPI', rap['durum'], hata, flush=True)
    return 0 if not hata else 1


if __name__ == '__main__':
    sys.exit(main())
