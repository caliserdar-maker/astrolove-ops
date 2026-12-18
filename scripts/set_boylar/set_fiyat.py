"""Set of 2 / Set of 3 boy merdiveni: her boy x bolge icin en ucuz Printify poster saglayicisi ve bize kalan.
Veri: veri/printify (API GET, 18 Ara), veri/web (printify.com herkese acik katalog costs.blank).
bize kalan = fiyat - (0,176 x (fiyat + kargo ucreti) + 0,58) - uretim - kargo + kargo ucreti - 1,5 (ortalama Offsite payi)
Offsite'tan gelen satis: 1,5 yerine 0,15 x (fiyat + kargo ucreti).
uretim = taban x 1,205 [T]; Today's Graphics icin Bilgi Bankasi gercek Premium maliyeti [BIZ].
Kullanim: python set_fiyat.py VERI_DIR CIKTI_JSON
"""
import glob, json, os, re, sys

V = sys.argv[1]
KAT = 1.205
TG_GERCEK = {(16, 24): round(6.10 * 1.205, 2), (8, 10): 3.86, (11, 14): 4.22, (12, 18): 5.90, (16, 20): 5.42, (18, 24): 6.27, (20, 30): 7.71, (24, 36): 10.48}
# hedef boylar: (ad, (kisa, uzun) inc, oran etiketi)
BOYLAR = [
    ("8x10", (8, 10), "4:5"), ("A4", (8.3, 11.7), "A"), ("11x14", (11, 14), "4:5"), ("12x16", (12, 16), "3:4"),
    ("A3", (11.7, 16.5), "A"), ("12x18", (12, 18), "2:3"), ("16x20", (16, 20), "4:5"), ("A2", (16.5, 23.4), "A"),
    ("16x24", (16, 24), "2:3"), ("18x24", (18, 24), "3:4"), ("24x36", (24, 36), "2:3"),
]
# bolge temsilcileri: ulke kodu (Printify profil eslesmesi)
BOLGE = {"ABD": "US", "Avrupa": "FR", "Diger": "REST"}
DIGER_AYRINTI = {"Kanada": "CA", "Avustralya": "AU", "Ingiltere": "GB", "Kuzey": "SE"}
EU_ANA = set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split())


def boy_oku(t):
    t = t.replace('″', '"').replace('”', '"')
    m = re.search(r'(\d+(?:\.\d+)?)\s*"?\s*x\s*(\d+(?:\.\d+)?)', t)
    if not m:
        return None
    a, b = float(m.group(1)), float(m.group(2))
    if 'Horizontal' in t or a > b:
        return None
    return (a, b)


def ayni(b1, b2):
    return abs(b1[0] - b2[0]) < 0.05 and abs(b1[1] - b2[1]) < 0.05


web = {}
for f in glob.glob(os.path.join(V, 'web', 'bp*.json')):
    bp = int(re.search(r'bp(\d+)', f).group(1))
    d = json.load(open(f, encoding='utf-8'))
    for dec in d.get('decorators', []):
        if dec.get('id') is None:
            continue
        for v in dec.get('variants', []):
            if v.get('costs') and v.get('available'):
                web[(bp, int(dec['id']), v['label'])] = v['costs'][0]['blank'] / 100

pp_ad = {p['id']: p['title'] for p in json.load(open(os.path.join(V, 'printify', 'print_providers.json'), encoding='utf-8'))}
bp_ad = {b['id']: b['title'] for b in json.load(open(os.path.join(V, 'printify', 'blueprints.json'), encoding='utf-8'))}
YASAK = {99}  # Printify Choice: saglayici sabit degil
# yalniz mat kagit poster urunleri (saten, parlak, ipek, foto, kaplamasiz, suluboya disarida)
# yalniz mat poster urunleri (inceleme 18 Ara: bp804 Fine Art, bp1033 Photopaper, bp494 Giclee farkli kagit -> cikarildi)
IZINLI = {(282, 234), (282, 450), (282, 2), (443, 30), (1220, 105), (1220, 234), (1220, 450), (554, 69)}
ABD_ONCELIK = [(282, 234), (282, 450)]  # ABD: mevcut sagl. Today's Graphics; yoksa ayni urun Roma
adaylar = []  # (boy_ad, bp, pp, vid, taban/uretim, kargo profilleri)
for f in glob.glob(os.path.join(V, 'printify', 'bp*_pp*_variants.json')):
    bp, pp = map(int, re.findall(r'\d+', os.path.basename(f))[:2])
    if pp in YASAK or (bp, pp) not in IZINLI:
        continue
    vs = json.load(open(f, encoding='utf-8')).get('variants', [])
    sh = json.load(open(f.replace('variants', 'shipping'), encoding='utf-8'))
    for v in vs:
        t = v['title']
        if re.search(r'Satin|Glossy|Gloss\b|Fine Art', t) or (bp != 554 and 'Matte' not in t):
            continue
        b = boy_oku(t)
        if not b:
            continue
        for ad, hb, _ in BOYLAR:
            if not ayni(b, hb):
                continue
            # taban: ayni etiketli web varyanti (dikey, mat)
            taban = None
            for (wb, wp, lab), c in web.items():
                if wb == bp and wp in (pp,) and lab == t:
                    taban = c
            if taban is None:
                for (wb, wp, lab), c in web.items():
                    if wb == bp and wp == pp and boy_oku(lab) and ayni(boy_oku(lab), hb) and not re.search(r'Satin|Gloss', lab):
                        taban = c
            if taban is None:
                continue
            uretim = TG_GERCEK.get(hb) if (bp, pp) == (282, 234) and hb in TG_GERCEK else round(taban * KAT, 2)
            prof = []
            for p in sh.get('profiles', []):
                if v['id'] in p['variant_ids']:
                    prof.append((p['countries'], p['first_item']['cost'] / 100, p['additional_items']['cost'] / 100))
            adaylar.append(dict(boy=ad, bp=bp, bp_ad=bp_ad.get(bp, ''), pp=pp, pp_ad=pp_ad.get(pp, ''), vid=v['id'], baslik=t,
                                taban=taban, uretim=uretim, prof=prof))


def kargo(a, ulke, n):
    eslesen = [p for p in a['prof'] if ulke in p[0]]
    if not eslesen and ulke != 'US':
        eslesen = [p for p in a['prof'] if 'REST_OF_THE_WORLD' in p[0]]
    if ulke == 'REST':
        eslesen = [p for p in a['prof'] if 'REST_OF_THE_WORLD' in p[0]]
    if not eslesen:
        return None
    # ayni ulke icin birden cok profil (or. Jondo ABD 5,79 ve 7,69): hangisinin gecerli oldugu dogrulanmadi -> pahali olan (temkinli)
    c, ilk, ek = max(eslesen, key=lambda p: (p[1], p[2]))
    return round(ilk + ek * (n - 1), 2)


def en_ucuz(boy, ulke, n, oncelikli=True):
    best = None
    havuz = [a for a in adaylar if a['boy'] == boy]
    if ulke == 'US' and oncelikli:
        for oncelik in ABD_ONCELIK:
            h = [a for a in havuz if (a['bp'], a['pp']) == oncelik and kargo(a, 'US', n) is not None]
            if h:
                havuz = h
                break
    for a in havuz:
        k = kargo(a, ulke, n)
        if k is None:
            continue
        top = round(a['uretim'] * n + k, 2)
        if best is None or top < best['toplam']:
            best = dict(toplam=top, uretim=round(a['uretim'] * n, 2), kargo=k, pp=a['pp'], pp_ad=a['pp_ad'], bp=a['bp'], vid=a['vid'], baslik=a['baslik'])
    return best


def kalan(fiyat, maliyet, kargo_ucreti=0.0, offsite=False):
    tahsil = fiyat + kargo_ucreti
    etsy = 0.176 * tahsil + 0.58
    ek = 0.15 * tahsil if offsite else 1.5
    return round(tahsil - etsy - maliyet - ek, 2)


# basamak: alan sirasina gore 6 kademe, kademe arasi 10 USD (Serdar _62: _55 fiyatlarinin hepsi 10 USD yukari)
KADEME = {"8x10": 0, "A4": 1, "11x14": 1, "12x16": 2, "A3": 2, "12x18": 2, "16x20": 3, "A2": 4, "16x24": 4, "18x24": 4, "24x36": 5}


def merdiven(ilk_fiyat, n):
    return {b[0]: round(ilk_fiyat + 10 * KADEME[b[0]], 2) for b in BOYLAR}


sonuc = {"aciklama": __doc__, "adaylar": len(adaylar), "set": {}}
for set_ad, n, f810 in (("Set of 2", 2, 49.99), ("Set of 3", 3, 59.99)):
    fiyat = merdiven(f810, n)
    satir = []
    for ad, hb, oran in BOYLAR:
        r = dict(boy=ad, inc=hb, cm=[round(hb[0] * 2.54, 1), round(hb[1] * 2.54, 1)], oran=oran, fiyat=fiyat[ad], bolge={})
        for bolge, ulke in list(BOLGE.items()) + list(DIGER_AYRINTI.items()):
            e = en_ucuz(ad, ulke, n)
            if e is None:
                r['bolge'][bolge] = None
                continue
            e['kalan'] = kalan(fiyat[ad], e['toplam'])
            e['kalan_offsite'] = kalan(fiyat[ad], e['toplam'], offsite=True)
            e['basabas_roas'] = round(fiyat[ad] / e['kalan'], 2) if e['kalan'] > 0 else None
            r['bolge'][bolge] = e
        satir.append(r)
    sonuc['set'][set_ad] = satir

UCRETLER = [0, 4.99, 7.99, 9.99, 12.99, 14.99]
ESIK = 5.0  # organik satista her boyda en az bu kadar kalsin
oneri = {}
for bolge in list(BOLGE) + list(DIGER_AYRINTI):
    for u in UCRETLER:
        ok = True
        for set_ad, satir in sonuc['set'].items():
            for r in satir:
                e = r['bolge'][bolge]
                if e is None:
                    continue
                if kalan(r['fiyat'], e['toplam'], kargo_ucreti=u) < ESIK:
                    ok = False
        if ok:
            oneri[bolge] = u
            break
for set_ad, satir in sonuc['set'].items():
    for r in satir:
        for bolge, e in r['bolge'].items():
            if e is None:
                continue
            u = oneri.get(bolge, 0)
            e['kargo_ucreti'] = u
            e['kalan_ucretli'] = kalan(r['fiyat'], e['toplam'], kargo_ucreti=u)
            e['kalan_offsite_ucretli'] = kalan(r['fiyat'], e['toplam'], kargo_ucreti=u, offsite=True)
            e['basabas_roas_ucretli'] = round((r['fiyat'] + u) / e['kalan_ucretli'], 2) if e['kalan_ucretli'] > 0 else None
            # aktif %20 kupon (HOLIDAYSALEPRINT) ile organik satis: indirim urun fiyatina, kargo ucretine degil
            e['kalan_kupon20_ucretli'] = kalan(round(r['fiyat'] * 0.8, 2), e['toplam'], kargo_ucreti=u)
            if bolge == 'ABD':  # ABD'de oncelik (Today's Graphics / Roma) olmadan en ucuz yol: karsilastirma
                n = 2 if set_ad == 'Set of 2' else 3
                alt = en_ucuz(r['boy'], 'US', n, oncelikli=False)
                if alt and alt['pp'] != e['pp']:
                    e['en_ucuz_alternatif'] = dict(pp_ad=alt['pp_ad'], bp=alt['bp'], toplam=alt['toplam'],
                                                   kalan_ucretli=kalan(r['fiyat'], alt['toplam'], kargo_ucreti=u))
sonuc['kargo_ucreti_onerisi'] = oneri
print('kargo ucreti onerisi', oneri)
json.dump(sonuc, open(sys.argv[2], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for set_ad, satir in sonuc['set'].items():
    print('==', set_ad)
    for r in satir:
        s = f"{r['boy']:6} {r['oran']:3} {r['fiyat']:7.2f} |"
        for b in list(BOLGE) + list(DIGER_AYRINTI):
            e = r['bolge'][b]
            s += f" {b[:3]} " + (f"{e['kalan']:6.2f} ({e['pp_ad'][:8]}/{e['bp']} {e['toplam']:.2f})" if e else "   yok            ")
        print(s)
