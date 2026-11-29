"""D cikti kapisi (inceleme 1. tur bulgu 3, 4, 11): degistir.py OLCUM_TUM.json'u uzerinden, dosya basina PASS / DUR.
  a) her poster kutusunda 6 oge (sembol, burc_a, burc_b, isimler, mesaj, halka) BULUNDU (sozluk; 'YOK' = DUR);
  b) halka (eski ince daire) geometrisi kutuya gore CL referansindan en cok HALKA_PAY px (merkez x, y ve yaricap). Referans: onayli CL
     kosusu 46161491148 OLCUM_TUM.json (Serdar 28 Kas "UYGUN"). Kutu / sablon kaymasini ve PW kutusunun yerini de denetler;
  c) BASLIK: W07-W10 ve W11_CI kartlarinda Canva basligi BULUNMALI ve yazi kutusu BASLIK_BOLGE icinde her kenara >= BASLIK_PAY px
     (uzun cift adi bolgeyi asarsa harfler eski renkte kalirdi); W03 / W06'da baslik bulunmamali (yanlis boyama).
  d) YAZI MERKEZI, BAGIMSIZ GORUNTU OLCUSU (Merkez 29 Kas karar (a); inceleme W03 1. tur bulgu 1: eski d degistir'in kendi ekseniyle yazdigi
     alani okuyordu, hatali eksenli ciktiya PASS verdi). scripts/galeri_yeni_altin/yazi_merkez.py cikti goruntusunde (--yazi-cikti) ve galeri
     girdisinde (--yazi-galeri) isim / mesaj yazi merkezi - goruntuden bulunan halka merkezi; kapi |cikti - galeri| <= YAZI_FARK_PAY px.
     Olculemeyen kutu (halka / satir bulunamadi) DUR. Esik: docs/standart499/RAPOR_KART78.md (olc kosulari).
Not: degistir.py'deki kutu disi assert yapisal bir guvencedir (kutu ve baslik disina yazilmadigini dogrular), FAIL ureten bir kalite
kapisi degildir. IoU degerleri bilgi olarak raporlanir (olculmus esik yok).
Kullanim: python cikti_kapi.py --olcum OLCUM_TUM.json --is IS.json --yazi-cikti Y.json --yazi-galeri G.json --rapor CIKTI.json
"""
import argparse, json, sys

OGELER = ('sembol', 'burc_a', 'burc_b', 'isimler', 'mesaj', 'halka')
HALKA_PAY = 3
YAZI_FARK_PAY = 5.5      # Merkez 29 Kas karari (olcum: onayli ornek <= 3.3, bilinen FAIL >= 6.0; olc kosulari 46255483560 / 46255487866)
YAZI = ('isimler', 'mesaj')
BASLIK_PAY = 10
BASLIK_BOLGE = (900, 300, 2100, 470)     # degistir.py ile ayni
BASLIK_IZ_ESIK = 18      # sigdirilan baslik (degistir.baslik_sigdir): eski harf izi p99.9 (yerel olcum: iz 26.5, temiz 12.4, normal 14.2, galeri 12.0)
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
    ap.add_argument('--yazi-cikti', required=True); ap.add_argument('--yazi-galeri', required=True)
    a = ap.parse_args()
    O, IS = json.load(open(a.olcum)), json.load(open(a.is_json))
    if YAZI_FARK_PAY is None:
        raise SystemExit('DUR: YAZI_FARK_PAY olculmeden kapi kosulmaz')
    YC, YG = json.load(open(a.yazi_cikti)), json.load(open(a.yazi_galeri))
    hata, rap = [], {'halka_pay': HALKA_PAY, 'baslik_pay': BASLIK_PAY, 'yazi_fark_pay': YAZI_FARK_PAY, 'dosyalar': {}}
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
            yc = YC.get(f)[i] if isinstance(YC.get(f), list) and len(YC.get(f)) > i else {}
            yg = YG.get(f)[i] if isinstance(YG.get(f), list) and len(YG.get(f)) > i else {}
            for o in YAZI:
                c_, g_ = (yc.get(o) or {}).get('sapma'), (yg.get(o) or {}).get('sapma')
                fk = None if c_ is None or g_ is None else round(c_ - g_, 1)
                r[f'k{i + 1}_{o}_yazi'] = dict(cikti=c_, galeri=g_, fark=fk)
                if fk is None or abs(fk) > YAZI_FARK_PAY:
                    hata.append(f'{f} k{i + 1}: {o} yazi merkezi farki {fk} px (cikti {c_}, galeri {g_}; pay {YAZI_FARK_PAY}; {yc.get("hata") or yg.get("hata") or ""})')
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
                if b.get('sigdir'):          # Merkez 29 Kas EK GOREV (1): sigdirilan baslik cikti goruntusunden de olculur
                    o_ = b.get('olcu') or {}
                    if not o_.get('yazi_kutu') or o_.get('iz_p999') is None:
                        hata.append(f'{f}: sigdirilan baslik olcusu yok')
                    else:
                        x0, y0, x1, y1 = o_['yazi_kutu']
                        pay2 = min(x0 - X0, y0 - Y0, X1 - x1, Y1 - y1)
                        r['baslik_sigdir'] = dict(olcek=b['sigdir'].get('olcek'), olcu_pay=pay2, iz_p999=o_['iz_p999'])
                        if pay2 < BASLIK_PAY:
                            hata.append(f'{f}: sigdirilan baslik (cikti olcusu) bolge kenarina {pay2} px (< {BASLIK_PAY})')
                        if o_['iz_p999'] > BASLIK_IZ_ESIK:
                            hata.append(f'{f}: sigdirilan baslikta eski yazi izi p99.9 {o_["iz_p999"]} (> {BASLIK_IZ_ESIK})')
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
