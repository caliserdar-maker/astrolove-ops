"""GALERI YENI ALTIN DENETIMI (Merkez 5 Ara karar 2): kaynak listedeki (data/galeri_yeni_altin/galeri_api_kaynak.csv) her yeni altin kart
BUGUNKU kapilarla, DEGISTIRILMEDEN, yeniden olculur. SALT OKUMA: Etsy yok, token yok; Drive yalniz okunur (yazim is akisinin ozet adiminda,
yalniz OFIS/GALERI_YENI_ALTIN/DENETIM/). Kapi kodu ithal edilir, kopyalanmaz: cikti_kapi.py (a-d, kapi_istisna.json ile), yazi_merkez.py
(kapi d olcusu), baslik_kapi.py (W07-W09). Esik ve tanim degismez. Galeri olcusu uretimle ayni: yazi_merkez --w06-sablon (yalniz W06_GENEL
k3, normal yol 'halka bulunamadi' iken; cikti_kapi o kutuda |fark| + 0.4 <= 5.5; Merkez 5 Ara PR #93 karari 2).

Kart basina (cift dizini D; is akisi indirir):
  D/uretim/<kosu>/yeni/<C>_<K>_YENI_TUM_ALTIN.jpg   kaynak listedeki uretim dosyasi (drive_yol)
  D/uretim/<kosu>/IS.json, D/uretim/<kosu>/yeni/OLCUM_TUM.json, D/uretim/<kosu>/HAZIRLA.json   o uretim kosusunun kayitlari
  D/g/<C>_<K>.jpg                                    galeri girdisi (V11; uretimin "eski" referansi)
  D/canli/GALERI.json + r<rank>_<id>.jpg              canli galeri (galeri-v11-yedek-oku + yedek-indir; Etsy GET, salt okuma)
  BITTI/<ilan>.json                                  galeri-api PASS kaydi (varsa; kimlik + yuklenen dosya sha256)
Sonuc (kart): PASS = dosya (sha256 / boyut = kaynak) + galeri girdisi (HAZIRLA sha256 = indirilen; kayit yoksa FAIL "dogrulanamadi") +
cikti_kapi (PASS ya da PASS_ISTISNA) + baslik_kapi (W07-W09) + CANLI = bu uretim dosyasi (KIMLIK_YENI ya da ESLESME_YENI). Aksi FAIL.
KAPSAM (kart raporunda 'kapsam'; DURUM.md'de): GORUNTUDEN BUGUN olculen: kapi d (yazi_merkez; W03 / W06-W09) ve baslik_kapi (W07-W09).
URETIM KAYDINDAN (o kosunun OLCUM_TUM.json'u, degistir.py'nin yazdigi) bugunku cikti_kapi koduyla degerlendirilen: kapi a (oge bulundu),
b (halka +-3), c (baslik payi). W10 / W11: goruntuden olcum YOK (hazirla KUTU bos, baslik_kapi yalniz W07-W09); yalniz c kaydi. Kosmayan
uretim kapilari: hazirla (kutu +-3, 3000x2250, MANIFEST, canli yumusak eslesme; galeri girdisi HAZIRLA sha256 esitligiyle dolayli),
metin_kapi OCR (girdi ve EJ cikti), yedek_kapi, goz8.
CANLI (canli <rank>):
  KIMLIK_YENI   galeri-api BITTI kaydi: canli listing_image_id = BITTI, BITTI sha256 = indirilen uretim dosyasi, BITTI drive_yol = kaynak,
                yedek BITTI'den yeni. CDN JPEG'i yeniden kodlanir; canli ile Drive dosyasi sha256 ile eslesemez (kapak78/galeri_v11_dogrula.py
                :16); bayt kimligi ancak BITTI kaydiyla kurulur.
  KIMLIK_FARKLI BITTI var ama yukaridakilerden biri tutmuyor
  ESLESME_YENI  BITTI yok: hazirla.canli_fark yumusak olcu (Serdar 29 Kas "Ok", p99.9 <= 25 ve max <= 60) uretim dosyasiyla GECER, galeri
                girdisiyle GECMEZ. Olcum (yerel, ARIES_LEO W07-W09, canli = q85 yeniden kodlama): canli yeni: uretim p99.9 6-11 / max
                12-19, galeri 97-112 / 195-213; canli eski: uretim 98-115 / 195-217, galeri 4-5 / 7-12. W03 / W06 / W10 / W11'de ayrim
                OLCULMEDI (W10 / W11'de yalniz baslik degisir): ayrilmazsa BELIRSIZ (kart FAIL, sesli).
  ESLESME_ESKI  galeri girdisiyle gecer, uretimle gecmez (canlida eski kart)
  BELIRSIZ / FARKLI  ikisiyle de gecer / ikisiyle de gecmez
  YEDEK_ESKI    verilen yedekten daha yeni canli okuma var (uretimdeki yedek_kapi ilkesi)
  YOK / DOGRULANAMADI / HATA  canli galeride o rank yok, dosya inmedi / galeri girdisi yok / canli olcu hatasi (kart FAIL)
Kullanim:
  python denetim.py liste --kaynak CSV --cift C              -> rclone --files-from satirlari (OFIS/GALERI_YENI_ALTIN/<C>/ altina goreli)
  python denetim.py denetle --kaynak CSV --cift C --dizin D --bitti B --istisna J --rapor R.json --pafta P
  python denetim.py ozet --girdi DIR --rapor DURUM.md --json DENETIM.json
"""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import baslik_kapi  # noqa: E402
import cikti_kapi  # noqa: E402
import hazirla  # noqa: E402
import yazi_merkez  # noqa: E402

KARTLAR = ('W03_KISISEL', 'W06_GENEL', 'W07_MB', 'W08_DB', 'W09_PW', 'W10_WP', 'W11_CI')
BASLIKLI = ('W07_MB', 'W08_DB', 'W09_PW')          # baslik_kapi.EKLER ile ayni
YOL = re.compile(r'^OFIS/GALERI_YENI_ALTIN/(?P<c>[A-Z]+_[A-Z]+)/(?P<k>\d+_\d+)/yeni/(?P=c)_(?P<kart>W\d\d_[A-Z]+)_YENI_TUM_ALTIN\.jpg$')
CANLI_YENI = ('KIMLIK_YENI', 'ESLESME_YENI')
KAPSAM = {k: dict(goruntu=['d yazi merkezi (yazi_merkez)'] + (['baslik_kapi'] if k in BASLIKLI else []),
                  kayit=['a oge', 'b halka'] + (['c baslik'] if k in BASLIKLI else [])) for k in KARTLAR}
KAPSAM['W10_WP'] = dict(goruntu=[], kayit=['c baslik (uretim OLCUM_TUM)'])
KAPSAM['W11_CI'] = dict(goruntu=[], kayit=['c baslik (uretim OLCUM_TUM)'])
KOSMAYAN = 'hazirla (kutu +-3, MANIFEST, canli yumusak; galeri girdisi HAZIRLA sha256 ile dolayli), metin_kapi OCR, yedek_kapi, goz8'


def kaynak_oku(p, cift):
    with open(p, encoding='utf-8', newline='') as f:
        r = [x for x in csv.DictReader(f) if x['cift'] == cift]
    if not r:
        raise SystemExit(f'DUR: {cift} kaynak listede yok')
    if len({x['ilan_no'] for x in r}) != 1:
        raise SystemExit(f'DUR: {cift} birden cok ilan_no')
    for x in r:
        m = YOL.match(x['drive_yol'])
        if not m or m['c'] != cift or m['kart'] != x['kart'] or x['kart'] not in KARTLAR:
            raise SystemExit(f'DUR: {cift} {x["kart"]} drive_yol beklenmeyen: {x["drive_yol"]}')
        x['kosu'] = m['k']
    if len({x['kart'] for x in r}) != len(r):
        raise SystemExit(f'DUR: {cift} ayni kart iki kez')
    return r


def liste(rows):
    out = []
    for k in sorted({x['kosu'] for x in rows}):
        out += [f'{k}/IS.json', f'{k}/HAZIRLA.json', f'{k}/yeni/OLCUM_TUM.json']
    out += [x['drive_yol'].split('/', 3)[3] for x in rows]
    return out


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def jload(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def canli_dosya(dz, rank, iid):
    for ad in (f'r{rank}_{iid}.jpg', f'r{rank:02d}_{iid}.jpg'):
        if (dz / ad).is_file():
            return dz / ad
    return None


def kosu_kapilari(D, cift, kosu, dosyalar, istisna, tmp):
    """bir uretim kosusunun kartlari icin cikti_kapi + baslik_kapi. -> {dosya: {'cikti': [...], 'istisna': [...], 'baslik': [...], 'hata': [...]}}"""
    kd = D / 'uretim' / kosu
    sonuc = {f: dict(cikti=[], istisna=[], baslik=[], hata=[], cikti_olcum=None, baslik_olcum=None, yazi=None) for f in dosyalar}
    IS, O = jload(kd / 'IS.json'), kd / 'yeni' / 'OLCUM_TUM.json'
    eksik = [a for a, v in (('IS.json', IS is not None), ('OLCUM_TUM.json', O.is_file())) if not v]
    if eksik:
        for f in dosyalar:
            sonuc[f]['hata'].append(f'kapi kosulamadi: {kosu} {", ".join(eksik)} yok')
        return sonuc
    alt = {f: IS[f] for f in dosyalar if f in IS}
    for f in dosyalar:
        if f not in IS:
            sonuc[f]['hata'].append(f'kapi kosulamadi: {f} {kosu}/IS.json icinde yok')
    if not alt:
        return sonuc
    isp, yc, yg, cr, br = (tmp / f'{kosu}_{a}.json' for a in ('IS', 'YC', 'YG', 'CIKTI', 'BASLIK'))
    isp.write_text(json.dumps(alt), encoding='utf-8')
    yeni, g = str(kd / 'yeni'), str(D / 'g')
    try:
        yazi_merkez.main(['--girdi', yeni, '--is', str(isp), '--ek', '_YENI_TUM_ALTIN.jpg', '--rapor', str(yc)])
        # W06 k3 sablon bandi (Merkez 5 Ara, PR #93 karari 2): uretimdeki galeri olcusuyle ayni bayrak; yalniz W06_GENEL k3 normal yol 'halka bulunamadi'
        yazi_merkez.main(['--girdi', g, '--is', str(isp), '--w06-sablon', '--rapor', str(yg)])
        cikti_kapi.main(['--olcum', str(O), '--is', str(isp), '--yazi-cikti', str(yc), '--yazi-galeri', str(yg), '--istisna', istisna, '--rapor', str(cr)])
    except (Exception, SystemExit) as e:   # noqa: BLE001 kapi betigi hatasi = kart FAIL (sessiz PASS yok)
        for f in alt:
            sonuc[f]['hata'].append(f'kapi hatasi (yazi_merkez / cikti_kapi): {str(e)[:160]}')
        return sonuc
    C = jload(cr) or {}
    YC, YG = jload(yc) or {}, jload(yg) or {}
    for f in alt:
        sonuc[f]['cikti'] = [h for h in C.get('hata', []) if h.startswith(f + ':') or h.startswith(f + ' ')]
        sonuc[f]['istisna'] = [h for h in C.get('istisna_fail', []) if h.startswith(f + ':') or h.startswith(f + ' ')]
        sonuc[f]['cikti_olcum'] = (C.get('dosyalar') or {}).get(f)
        sonuc[f]['yazi'] = dict(cikti=YC.get(f), galeri=YG.get(f))   # ham yazi_merkez olcusu (halka, merkez; bilgi)
    if C.get('durum') not in ('PASS', 'PASS_ISTISNA', 'DUR'):
        for f in alt:
            sonuc[f]['hata'].append('cikti_kapi raporu okunamadi')
    if any(f.endswith(e + '.jpg') for f in alt for e in BASLIKLI):
        try:
            baslik_kapi.main(['--girdi', g, '--yeni', yeni, '--is', str(isp), '--rapor', str(br)])
        except (Exception, SystemExit) as e:   # noqa: BLE001
            br.write_text(json.dumps(dict(durum='HATA', hata=[], neden=str(e)[:160])), encoding='utf-8')
        B = jload(br) or {}
        for f in alt:
            if any(f.endswith(e + '.jpg') for e in BASLIKLI):
                sonuc[f]['baslik'] = [h for h in B.get('hata', []) if h.startswith(f + ':')]
                sonuc[f]['baslik_olcum'] = (B.get('dosyalar') or {}).get(f)
                if B.get('durum') not in ('PASS', 'DUR'):
                    sonuc[f]['hata'].append('baslik_kapi raporu okunamadi')
    return sonuc


def rakam(t):
    return re.sub(r'\D', '', str(t or ''))[:14]


def canli_durum(D, row, k, cift, bitti, canli_g, prod, galeri, yedek='', daha_yeni=''):
    rank = int(row['rank'])
    gs = {int(x.get('rank') or 0): x.get('listing_image_id') for x in (canli_g or {}).get('gorseller') or []}
    iid = gs.get(rank)
    r = dict(rank=rank, listing_image_id=iid)
    if daha_yeni:
        return dict(r, durum='YEDEK_ESKI', neden=f'verilen yedekten daha yeni canli okuma var: {daha_yeni}')
    if canli_g is None:
        return dict(r, durum='YOK', neden='canli GALERI.json yok')
    if iid is None:
        return dict(r, durum='YOK', neden=f'canli galeride rank {rank} yok')
    p = canli_dosya(D / 'canli', rank, iid)
    if p is not None and prod is not None:                      # yumusak olcu (BITTI'li ilanda da bilgi olarak yazilir)
        from PIL import Image
        try:
            u = hazirla.canli_fark(Image.open(prod), str(p))
            g_ = hazirla.canli_fark(Image.open(galeri), str(p)) if galeri else None
        except (Exception, SystemExit) as e:   # noqa: BLE001 bozuk / kesik canli JPEG: o kart FAIL, ciftin raporu yazilir
            return dict(r, durum='HATA', neden=f'canli olcu hatasi: {str(e)[:120]}')
        r.update(uretim=dict(p999=u['yumusak_p999'], max=u['yumusak_max'], gecti=u['gecti']),
                 galeri=None if g_ is None else dict(p999=g_['yumusak_p999'], max=g_['yumusak_max'], gecti=g_['gecti']))
    if bitti and bitti.get('cift') == cift and row['kart'] in (bitti.get('dosyalar') or {}):
        bid = {int(x[0]): x[1] for x in bitti.get('galeri') or [] if x and x[0] is not None}.get(rank)
        bd = bitti['dosyalar'][row['kart']] or {}
        r.update(bitti_kosu=bitti.get('kosu'), bitti_id=bid, bitti_sha=bd.get('sha256'))
        sorun = []
        if yedek and rakam(bitti.get('ts_utc')) > rakam(yedek):
            sorun.append(f'canli yedek {yedek} BITTI kaydindan ({bitti.get("ts_utc")}) eski: canli okuma yazimdan once')
        if bid != iid:
            sorun.append(f'canli kimlik {iid} != BITTI {bid}')
        if bd.get('sha256') != k.get('sha256'):
            sorun.append('BITTI sha256 indirilen uretim dosyasindan farkli')
        if bd.get('drive_yol') != row['drive_yol']:
            sorun.append('BITTI drive_yol kaynaktan farkli')
        return dict(r, durum='KIMLIK_FARKLI' if sorun else 'KIMLIK_YENI', neden='; '.join(sorun))
    if p is None or prod is None:
        return dict(r, durum='YOK', neden='canli gorsel inmedi' if p is None else 'uretim dosyasi yok')
    if r.get('galeri') is None:
        return dict(r, durum='DOGRULANAMADI', neden='galeri girdisi yok: eski / yeni ayrimi yapilamaz')
    gu, gg = r['uretim']['gecti'], bool(r['galeri'] and r['galeri']['gecti'])
    if gu and not gg:
        return dict(r, durum='ESLESME_YENI', neden='')
    if gg and not gu:
        return dict(r, durum='ESLESME_ESKI', neden='canlida eski kart (galeri girdisiyle eslesiyor)')
    return dict(r, durum='BELIRSIZ' if gu else 'FARKLI', neden='uretim ve galeri ' + ('ikisiyle de eslesiyor' if gu else 'ile eslesmiyor'))


def pafta(galeri, prod, cikis, baslik):
    from PIL import Image, ImageDraw, ImageFont
    ims = [Image.open(p).convert('RGB') if p and os.path.isfile(p) else None for p in (galeri, prod)]
    ims = [im if im is not None else Image.new('RGB', (3000, 2250), (200, 200, 200)) for im in ims]
    h = max(im.height for im in ims)
    ims = [im.resize((round(im.width * h / im.height), h)) if im.height != h else im for im in ims]   # en-boy orani korunur
    out = Image.new('RGB', (sum(im.width for im in ims) + 40, h + 90), (255, 255, 255))
    x = 0
    d = ImageDraw.Draw(out)
    try:
        fn = ImageFont.load_default(size=48)
    except TypeError:
        fn = ImageFont.load_default()
    for im, et in zip(ims, ('ESKI (galeri girdisi)', 'YENI (uretim dosyasi)')):
        out.paste(im, (x, 90)); d.text((x + 10, 20), et, fill=(0, 0, 0), font=fn); x += im.width + 40
    d.text((ims[0].width + 40 + 640, 20), baslik[:70], fill=(200, 0, 0), font=fn)
    out.thumbnail((2400, 2400))
    out.save(cikis, quality=88)


def denetle(a):
    cift = a.cift
    rows = kaynak_oku(a.kaynak, cift)
    D, lid = Path(a.dizin), rows[0]['ilan_no']
    bitti = jload(Path(a.bitti) / f'{lid}.json') if a.bitti else None
    canli_g = jload(D / 'canli' / 'GALERI.json')
    out = dict(cift=cift, ilan=lid, bitti=None if bitti is None else bitti.get('kosu'), kartlar=[])
    kart = {}
    for x in rows:
        f = f'{cift}_{x["kart"]}.jpg'
        prod = D / 'uretim' / x['kosu'] / 'yeni' / f'{cift}_{x["kart"]}_YENI_TUM_ALTIN.jpg'
        g = D / 'g' / f
        k = dict(kart=x['kart'], rank=int(x['rank']), dosya=f, kosu=x['kosu'], neden=[], bilgi=[], kapsam=KAPSAM[x['kart']])
        if not prod.is_file():
            k['neden'].append('uretim dosyasi inmedi'); prod = None
        else:
            s, b = sha(prod), prod.stat().st_size
            k.update(sha256=s, boyut=b)
            if not x['sha256']:
                k['bilgi'].append('kaynakta sha256 yok (dosya Drive yolundan okundu)')
            elif s != x['sha256']:
                k['neden'].append('uretim dosyasi sha256 kaynaktan farkli')
            if x['boyut_bayt'] and int(x['boyut_bayt']) != b:
                k['neden'].append('uretim dosyasi boyutu kaynaktan farkli')
        if not g.is_file():
            k['neden'].append('galeri girdisi inmedi'); g = None
        else:
            H = jload(D / 'uretim' / x['kosu'] / 'HAZIRLA.json') or {}
            hs = ((H.get('dosyalar') or {}).get(f) or {}).get('sha256')
            k['galeri_sha256'] = sha(g)
            if hs is None:
                k['neden'].append('galeri girdisi dogrulanamadi (HAZIRLA kaydi / sha256 yok)')
            elif hs != k['galeri_sha256']:
                k['neden'].append('galeri girdisi uretimdekinden farkli (HAZIRLA sha256)')
        kart[x['kart']] = (x, k, prod, g)
    with tempfile.TemporaryDirectory() as td:
        for kosu in sorted({x['kosu'] for x in rows}):
            fs = [k['dosya'] for x, k, p, g in kart.values() if x['kosu'] == kosu and p is not None and g is not None]
            res = kosu_kapilari(D, cift, kosu, fs, a.istisna, Path(td)) if fs else {}
            for x, k, p, g in kart.values():
                if x['kosu'] != kosu or k['dosya'] not in res:
                    continue
                r = res[k['dosya']]
                k['neden'] += r['hata'] + r['cikti'] + r['baslik']
                k.update(istisna=r['istisna'], cikti_olcum=r['cikti_olcum'], baslik_olcum=r['baslik_olcum'], yazi=r['yazi'])
    for kk, (x, k, p, g) in sorted(kart.items(), key=lambda t: int(t[1][0]['rank'])):
        k['canli'] = canli_durum(D, x, k, cift, bitti, canli_g, p, g, a.yedek, a.daha_yeni)
        k['kapi'] = 'FAIL' if k['neden'] else 'PASS'
        if k['canli']['durum'] not in CANLI_YENI:
            k['neden'].append(f'canli bu uretim dosyasi degil / dogrulanamadi: {k["canli"]["durum"]} {k["canli"].get("neden", "")}'.strip())
        k['sonuc'] = 'FAIL' if k['neden'] else 'PASS'
        if k['sonuc'] == 'FAIL' and a.pafta:
            Path(a.pafta).mkdir(parents=True, exist_ok=True)
            pafta(g, p, Path(a.pafta) / f'DENETIM_{cift}_{kk}.jpg', k['neden'][0])
            k['pafta'] = f'DENETIM_{cift}_{kk}.jpg'
        out['kartlar'].append(k)
    out['sonuc'] = 'FAIL' if any(k['sonuc'] == 'FAIL' for k in out['kartlar']) else 'PASS'
    Path(a.rapor).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8')
    print('DENETIM', cift, out['sonuc'], [(k['kart'], k['sonuc'], k['canli']['durum']) for k in out['kartlar']], flush=True)
    return 0


def ozet(a):
    R, hata = [], []
    for p in sorted(Path(a.girdi).glob('DENETIM_*.json')):
        d = jload(p)
        (R.append(d) if d and 'kartlar' in d else hata.append(p.name))
    beklenen = a.beklenen.split(',') if a.beklenen else []
    eksik = sorted(set(beklenen) - {d['cift'] for d in R})
    from collections import Counter
    kart = [(d['cift'], d['ilan'], k) for d in R for k in d['kartlar']]
    say = Counter((k['kart'], k['sonuc']) for _, _, k in kart)
    kapi = Counter((k['kart'], k.get('kapi')) for _, _, k in kart)
    cs = Counter(k['canli']['durum'] for _, _, k in kart)
    bek = Counter()
    if a.kaynak:
        with open(a.kaynak, encoding='utf-8', newline='') as f:
            bek = Counter(x['kart'] for x in csv.DictReader(f) if not beklenen or x['cift'] in beklenen)
    shayok = sum(1 for *_, k in kart if any('kaynakta sha256 yok' in b for b in k.get('bilgi') or []))
    sat = [f'# GALERI YENI ALTIN DENETIMI (kosu {a.kosu}; canli yedek {a.yedek}; salt okuma, kapi kodu ve esikler degismedi)', '',
           f'cift: {len(R)} / beklenen {len(beklenen) or "-"}; eksik cift: {", ".join(eksik) or "yok"}; okunamayan rapor: {", ".join(hata) or "yok"}',
           f'kart: {len(kart)}; PASS {sum(1 for *_, k in kart if k["sonuc"] == "PASS")}; FAIL {sum(1 for *_, k in kart if k["sonuc"] == "FAIL")} '
           f'(PASS = kapilar PASS VE canli bu uretim dosyasi)', '',
           '## Kapsam (her kart icin)', '',
           '- Goruntuden bugun olculen: kapi d yazi merkezi (yazi_merkez; W03 / W06-W09), baslik_kapi (W07-W09).',
           '- Uretim kaydindan (o kosunun OLCUM_TUM.json) bugunku cikti_kapi koduyla: a oge bulundu, b halka +-3, c baslik payi.',
           '- W10_WP / W11_CI: goruntuden olcum YOK; yalniz c baslik payi kaydi (bu kartlarin PASS sonucu uretim kaydi tekraridir).',
           f'- Kosmayan uretim kapilari: {KOSMAYAN}.',
           f'- Kaynak listede sha256 bos kart: {shayok} (dosya Drive yolundan okundu; kaynakla bayt esitligi kurulamadi).', '',
           'kart | beklenen (kaynak) | rapor | PASS | FAIL | kapi PASS | kapi FAIL', '---|---|---|---|---|---|---']
    sat += [f'{e} | {bek[e]} | {say[(e, "PASS")] + say[(e, "FAIL")]} | {say[(e, "PASS")]} | {say[(e, "FAIL")]} | {kapi[(e, "PASS")]} | {kapi[(e, "FAIL")]}'
            for e in KARTLAR]
    sat += ['', 'canli durum | kart', '---|---'] + [f'{d} | {n}' for d, n in sorted(cs.items())]
    sat += ['', '## FAIL kartlar', '', 'cift | ilan | kart | rank | kapi | canli | neden | pafta', '---|---|---|---|---|---|---|---']
    sat += [f'{c} | {i} | {k["kart"]} | {k["rank"]} | {k.get("kapi")} | {k["canli"]["durum"]} | {"; ".join(k["neden"])[:400]} | {k.get("pafta", "")}'
            for c, i, k in kart if k['sonuc'] == 'FAIL']
    sat += ['', '## Goz onayli istisna ile gecen (FAIL raporda kalir)', '']
    sat += [f'- {c} {k["kart"]}: {x}' for c, i, k in kart for x in k.get('istisna') or []] or ['- yok']
    sat += ['', '## Canli olcu (yumusak p99.9 / max; esik 25 / 60)', '', 'cift | kart | canli | uretim | galeri', '---|---|---|---|---']
    sat += [f'{c} | {k["kart"]} | {k["canli"]["durum"]} | {fmt(k["canli"].get("uretim"))} | {fmt(k["canli"].get("galeri"))}' for c, i, k in kart]
    sat += ['', '## Bilgi notlari', '']
    sat += [f'- {c} {k["kart"]}: {b}' for c, i, k in kart for b in k.get('bilgi') or []] or ['- yok']
    Path(a.rapor).write_text('\n'.join(sat) + '\n', encoding='utf-8')
    Path(a.json).write_text(json.dumps(dict(kosu=a.kosu, yedek=a.yedek, eksik=eksik, okunamayan=hata, ciftler=R), ensure_ascii=False), encoding='utf-8')
    print('\n'.join(sat[:5]), flush=True)
    return 1 if eksik or hata else 0


def fmt(v):
    return '' if not v else f'{v["p999"]} / {v["max"]} {"gecti" if v["gecti"] else "gecmedi"}'


def main(argv=None):
    ap = argparse.ArgumentParser()
    s = ap.add_subparsers(dest='is_', required=True)
    p = s.add_parser('liste'); p.add_argument('--kaynak', required=True); p.add_argument('--cift', required=True)
    p = s.add_parser('denetle')
    for o in ('--kaynak', '--cift', '--dizin', '--istisna', '--rapor'):
        p.add_argument(o, required=True)
    p.add_argument('--bitti', default=''); p.add_argument('--pafta', default=''); p.add_argument('--yedek', default='', help='canli yedek damgasi (BITTI zamaniyla karsilastirma)')
    p.add_argument('--daha-yeni', dest='daha_yeni', default='', help='bu ilan icin verilen yedekten daha yeni canli okuma damgalari (bos = yok)')
    p = s.add_parser('ozet')
    for o in ('--girdi', '--rapor', '--json'):
        p.add_argument(o, required=True)
    p.add_argument('--beklenen', default=''); p.add_argument('--kosu', default=''); p.add_argument('--yedek', default='')
    p.add_argument('--kaynak', default='', help='kaynak csv (kart turu basina beklenen sayi)')
    a = ap.parse_args(argv)
    if a.is_ == 'liste':
        print('\n'.join(liste(kaynak_oku(a.kaynak, a.cift))))
        return 0
    return denetle(a) if a.is_ == 'denetle' else ozet(a)


if __name__ == '__main__':
    sys.exit(main())
