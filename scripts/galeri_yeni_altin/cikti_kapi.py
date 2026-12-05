"""D cikti kapisi (inceleme 1. tur bulgu 3, 4, 11): degistir.py OLCUM_TUM.json'u uzerinden, dosya basina PASS / DUR.
  a) her poster kutusunda 6 oge (sembol, burc_a, burc_b, isimler, mesaj, halka) BULUNDU (sozluk; 'YOK' = DUR);
  b) halka (eski ince daire) geometrisi kutuya gore CL referansindan en cok HALKA_PAY px (merkez x, y ve yaricap). Referans: onayli CL
     kosusu 46161491148 OLCUM_TUM.json (Serdar 28 Kas "UYGUN"). Kutu / sablon kaymasini ve PW kutusunun yerini de denetler;
  c) BASLIK: W07-W10 ve W11_CI kartlarinda Canva basligi BULUNMALI ve yazi kutusu BASLIK_BOLGE icinde her kenara >= BASLIK_PAY px
     (uzun cift adi bolgeyi asarsa harfler eski renkte kalirdi); W03 / W06'da baslik bulunmamali (yanlis boyama).
     BOLGE TANIMI DEGISIKLIGI (Serdar 29 Kas "ok", uzun adli 6 cift): degistir.py genisletilmis bolge kullandiysa (rap 'genis') kutu o bolgeye
     gore >= BASLIK_PAY; bolge BASLIK_GENIS icinde ve BASLIK_BOLGE'yi kapsamali. Esik (BASLIK_PAY) ayni. Eski renk / iz / sekil
     bagimsiz olarak cikti JPEG'inden baslik_kapi.py ile olculur.
  d) YAZI MERKEZI, BAGIMSIZ GORUNTU OLCUSU (Merkez 29 Kas karar (a); inceleme W03 1. tur bulgu 1: eski d degistir'in kendi ekseniyle yazdigi
     alani okuyordu, hatali eksenli ciktiya PASS verdi). scripts/galeri_yeni_altin/yazi_merkez.py cikti goruntusunde (--yazi-cikti) ve galeri
     girdisinde (--yazi-galeri) isim / mesaj yazi merkezi - goruntuden bulunan halka merkezi; kapi |cikti - galeri| <= YAZI_FARK_PAY px.
     Olculemeyen kutu (halka / satir bulunamadi) DUR. Esik: docs/standart499/RAPOR_KART78.md (olc kosulari).
Not: degistir.py'deki kutu disi assert yapisal bir guvencedir (kutu ve baslik disina yazilmadigini dogrular), FAIL ureten bir kalite
kapisi degildir. IoU degerleri bilgi olarak raporlanir (olculmus esik yok).
Kullanim: python cikti_kapi.py --olcum OLCUM_TUM.json --is IS.json --yazi-cikti Y.json --yazi-galeri G.json --rapor CIKTI.json [--istisna kapi_istisna.json]
GOZ ONAYLI ISTISNA (Serdar 29 Kas): kapi d FAIL'i istisna listesinde (dosya, kutu, oge, olculen cikti / galeri) BIREBIR varsa DUR sayilmaz,
rap['istisna_fail']'e FAIL olarak yazilir, durum PASS_ISTISNA. Kapi tanimi ve esik degismez; liste disi her FAIL DUR.
W06 SABLON BANDI (Merkez 5 Ara, KARARLAR_20261205_59): galeri olcusu yazi_merkez --w06-sablon ile yapildiysa (halka_yontem) yalniz W06_GENEL
kutu 3'te kabul edilir (rapora k3_galeri_halka yazilir); baska dosya / kutu ya da cikti olcusunde gorulurse DUR. Esik (YAZI_FARK_PAY) ayni.
"""
import argparse, json, sys

OGELER = ('sembol', 'burc_a', 'burc_b', 'isimler', 'mesaj', 'halka')
HALKA_PAY = 3
YAZI_FARK_PAY = 5.5      # Merkez 29 Kas karari (olcum: onayli ornek <= 3.3, bilinen FAIL >= 6.0; olc kosulari 46255483560 / 46255487866)
YAZI = ('isimler', 'mesaj')
# W06 SABLON BANDI SIKILASTIRMASI (inceleme 1. tur bulgu 1 / 3): sablon bandi halka merkezi normal yoldan en cok 0.269 px (PNG, 76 kutu) farkli; galeri
# sablonla olculduyse fark |fk| + SABLON_BELIRSIZLIK <= YAZI_FARK_PAY olmali. 0.4 = olculen en buyuk merkez farki 0.269 (yukari 0.3) + sapma
# yuvarlamasi 0.1 (yazi_merkez 0.1 px yuvarlar); w06_sablon_olc esige yakin sentetik denemede bu kuralla FAIL -> PASS 0 olmali. Esik ayni.
SABLON_BELIRSIZLIK = 0.4
BASLIK_PAY = 10
BASLIK_BOLGE = (900, 300, 2100, 470)     # degistir.py ile ayni
BASLIK_GENIS = (300, 300, 2700, 470)     # degistir.py ile ayni: uzun cift adinda genisletilmis bolge bu bandin icinde kalmali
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


def istisna_bul(L, f, kutu, oge, c_, g_):
    """goz onayli kapi d istisnasi: (dosya, kutu, oge, olculen cikti, olculen galeri) BIREBIR (0.1 px yuvarlama). Otomatik genislemez."""
    es = lambda x, y: (x is None and y is None) or (x is not None and y is not None and round(float(x), 1) == round(float(y), 1))
    for e in L:
        if e.get('kapi') == 'd' and e.get('dosya') == f and e.get('kutu') == kutu and e.get('oge') == oge and es(e.get('cikti'), c_) and es(e.get('galeri'), g_):
            return e
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--olcum', required=True); ap.add_argument('--is', dest='is_json', required=True); ap.add_argument('--rapor', required=True)
    ap.add_argument('--yazi-cikti', required=True); ap.add_argument('--yazi-galeri', required=True)
    ap.add_argument('--istisna', default='', help='goz onayli kapi istisna listesi (data/galeri_yeni_altin/kapi_istisna.json); bos = yok')
    a = ap.parse_args(argv)
    IST = json.load(open(a.istisna))['istisna'] if a.istisna else []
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
            if yg.get('halka_yontem'):          # W06 SABLON BANDI (Merkez 5 Ara): yalniz W06_GENEL k3 galeri olcusu; baska yerde gorulurse DUR
                r[f'k{i + 1}_galeri_halka'] = dict(yontem=yg['halka_yontem'], sablon_fark=yg.get('sablon_fark'), kapsama=yg.get('kapsama'))
                if not (yg['halka_yontem'] == 'w06_sablon' and e == 'W06_GENEL' and i == 2):
                    hata.append(f'{f} k{i + 1}: galeri halka yontemi {yg["halka_yontem"]} bu kutuda izinli degil')
            if yc.get('halka_yontem'):
                hata.append(f'{f} k{i + 1}: cikti olcusunde halka yontemi {yc["halka_yontem"]} (yalniz galeri girdisi)')
            for o in YAZI:
                c_, g_ = (yc.get(o) or {}).get('sapma'), (yg.get(o) or {}).get('sapma')
                fk = None if c_ is None or g_ is None else round(c_ - g_, 1)
                r[f'k{i + 1}_{o}_yazi'] = dict(cikti=c_, galeri=g_, fark=fk)
                ek_pay = SABLON_BELIRSIZLIK if yg.get('halka_yontem') == 'w06_sablon' else 0.0
                if ek_pay:
                    r[f'k{i + 1}_{o}_yazi']['sablon_belirsizlik'] = ek_pay
                if fk is None or abs(fk) + ek_pay > YAZI_FARK_PAY:
                    ist = istisna_bul(IST, f, i + 1, o, c_, g_)
                    if ist:                  # FAIL kalir (rapor), DUR sayilmaz; kapi tanimi / esik degismez
                        r[f'k{i + 1}_{o}_yazi']['istisna'] = dict(onay=ist.get('onay'), kosu=ist.get('kosu'))
                        rap.setdefault('istisna_fail', []).append(f'{f} k{i + 1}: {o} yazi merkezi farki {fk} px (cikti {c_}, galeri {g_}) GOZ ONAYLI ISTISNA ({ist.get("onay")})')
                        continue
                    hata.append(f'{f} k{i + 1}: {o} yazi merkezi farki {fk} px (cikti {c_}, galeri {g_}; pay {YAZI_FARK_PAY}; {yc.get("hata") or yg.get("hata") or ""})')
            if max(abs(x) for x in fark) > HALKA_PAY:
                hata.append(f'{f} k{i + 1}: halka {h} referans {ref} (pay {HALKA_PAY})')
        b = v.get('baslik')
        if e in BASLIKLI:
            if not b:
                hata.append(f'{f}: baslik bulunamadi')
            else:
                x0, y0, x1, y1 = b['yazi_kutu']; X0, Y0, X1, Y1 = BASLIK_BOLGE
                if b.get('genis'):           # BOLGE TANIMI DEGISIKLIGI (Serdar 29 Kas "ok"): uzun cift adinda bolge = olculen yazi + pay, BASLIK_GENIS icinde
                    X0, Y0, X1, Y1 = b['genis']['bolge']
                    if X0 < BASLIK_GENIS[0] or X1 > BASLIK_GENIS[2] or (Y0, Y1) != (BASLIK_BOLGE[1], BASLIK_BOLGE[3]) or X0 > BASLIK_BOLGE[0] or X1 < BASLIK_BOLGE[2]:
                        hata.append(f'{f}: genis baslik bolgesi {b["genis"]["bolge"]} izinli bant disinda')
                    r['baslik_genis'] = b['genis']
                pay = min(x0 - X0, y0 - Y0, X1 - x1, Y1 - y1)
                r['baslik_pay'] = pay
                if pay < BASLIK_PAY:
                    hata.append(f'{f}: baslik yazisi bolge kenarina {pay} px (< {BASLIK_PAY})')
        elif b:
            hata.append(f'{f}: basliksiz kartta baslik boyandi {b.get("yazi_kutu")}')
        rap['dosyalar'][f] = r
    rap['hata'] = hata
    rap['durum'] = ('PASS_ISTISNA' if rap.get('istisna_fail') else 'PASS') if not hata else 'DUR'
    json.dump(rap, open(a.rapor, 'w'), indent=1)
    print('CIKTI_KAPI', rap['durum'], hata, rap.get('istisna_fail', []), flush=True)
    return 0 if not hata else 1


if __name__ == '__main__':
    sys.exit(main())
