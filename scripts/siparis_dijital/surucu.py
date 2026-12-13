#!/usr/bin/env python3
"""DIJITAL siparis surucusu (Serdar 1 Eki 2026, siparis-dijital.yml). Kod bu dosyada DEGIL: --kod ile verilen
checkout'taki scripts/medya_v1 (renk: siparis-baski-v1 8a8b370; wp: wp-katman adfb2b9, kilitli BAKIR WP).

Isim / mesaj loga YAZILMAZ: workflow_dispatch girdileri GITHUB_EVENT_PATH'ten okunur, yalniz kod adi (receipt)
basilir. Etsy'ye yazma / musteriye gonderim YOK; cikti yerel klasor, Drive'a workflow yukler.

--asama renk  --renk R : dijital_uret, tek renk (5 oran, 1 PDF + pdf_kapisi)
--asama wp    --boy B  : wp_bakir_uret, tek dijital boy (BAKIR WP sayfasi, sayfa butcesi icinde JPEG)
--asama pdf            : WP sayfalarindan PDF (ayni pdf_yap / pdf_kapisi) + OZET + 11x14 kesit / onizleme
"""
import argparse, base64, json, os, re, sys
from pathlib import Path

RENK4 = ('MIDNIGHT_BLUE', 'DEEP_BLACK', 'PURE_WHITE', 'CHAMPAGNE_IVORY')
KESIT_Y = (0.66, 0.93)          # 11x14 sayfasinda isim + mesaj bandi (sayfa yuksekligi orani), 1:1


def cift_normalize(cift, isim1, isim2):
    """CIFT SIRASI (Serdar 1 Eki, Test 2 dersi): POD_PRINT klasorleri alfabetik (CAPRICORN_SAGITTARIUS); girdi ters
    gelirse (SAGITTARIUS_CAPRICORN) cift alfabetik siraya cevrilir ve isimler de yer degistirir (her isim kendi
    burcunun altinda kalir). Doner: (cift, isim1, isim2, normalize_edildi)."""
    a, b = cift.split('_', 1)
    if a <= b:
        return cift, isim1, isim2, False
    return f'{b}_{a}', isim2, isim1, True


def girdi(isim_gerekli=True):
    """workflow_dispatch girdileri (yerel deneme: SIPARIS_GIRDI_JSON). Cift alfabetik normalize edilir (her isde ayni).
    5 Ara (KARARLAR_20261205_87): istek modunda (siparis-otomatik -> siparis-giris -> siparis-dijital) isim1 / isim2 / mesaj_b64 olay
    dosyasinda HIC olmayabilir; gercek kaynak, isin 'Otomasyon istegi' adiminin yazdigi maskeli birlesik dosya (SIPARIS_GIRDI_JSON).
    Alan yoksa: isim_gerekli (uretim asamalari) -> acik hata (SystemExit, deger basilmaz; bos isimle urun URETILMEZ); isim_gerekli=False
    yalniz plan asamasi (yalniz cift normalize + matris, isim kullanmaz) VE girdide gecerli istek varsa -> bos isim. Elle kullanim (uc alan
    olay dosyasinda) birebir ayni."""
    yol = os.environ.get('SIPARIS_GIRDI_JSON') or os.environ['GITHUB_EVENT_PATH']
    g = json.loads(Path(yol).read_text())
    g = g.get('inputs', g)
    eksik = [k for k in ('isim1', 'isim2', 'mesaj_b64') if not str(g.get(k) or '').strip()]
    if eksik:
        if isim_gerekli or not re.fullmatch(r'[0-9a-f]{16}', str(g.get('istek') or '')):
            raise SystemExit(f"HATA: girdi alanlari yok ({', '.join(eksik)}): ne olay dosyasinda ne istek dosyasinda (SIPARIS_GIRDI_JSON); "
                             "bos isimle uretim YOK")
        g = {**g, 'isim1': '', 'isim2': '', 'mesaj_b64': ''}
    mesaj = base64.b64decode(g['mesaj_b64']).decode('utf-8')
    cift, i1, i2, norm = cift_normalize(g['cift'].strip().upper(), g['isim1'].strip().upper(), g['isim2'].strip().upper())
    return {'receipt': g['receipt'], 'cift': cift, 'isim1': i1, 'isim2': i2, 'mesaj': mesaj,
            'normalize': norm, 'cift_girdi': g['cift'].strip().upper(),
            'isler': (g.get('isler') or '').strip(), 'onceki_kosu': (g.get('onceki_kosu') or '').strip(),
            'tek_olcu': (g.get('tek_olcu') or '').strip(), 'sira': sira_oku(g)}


SIRALAR = ('', 'ters')


def sira_oku(g):
    """Serdar 23 Eki (siparis <gercek fis no silindi>, musteri talebi KABUL): sira = '' (ilandaki duzen, varsayilan) | 'ters'.
    ters: isim1 / isim2 yine cift adindaki 1. / 2. burcun ismidir; posterde 2. burc (sembol + isim) solda, 1. burc sagda.
    Yalniz WP isinde (wp:<boy>); baska is istenirse DUR."""
    s = (g.get('sira') or '').strip().lower()
    if s not in SIRALAR:
        raise SystemExit(f'HATA sira {s!r} (beklenen bos | ters)')
    if s == 'ters':
        isler = [x.strip() for x in (g.get('isler') or '').split(',') if x.strip()]
        if not isler or any(not x.startswith('wp:') for x in isler):
            raise SystemExit('HATA sira=ters yalniz WP isinde (isler=wp:<boy>)')
    return s


def sira_isim(x, g):
    """sira=ters: baski girdisinde isim1 (sol) = 2. burcun ismi, isim2 (sag) = 1. burcun ismi; semboller sira_ters_kur ile
    ayni yonde takas edilir, her isim kendi burcunun altinda kalir."""
    if g.get('sira') == 'ters':
        x['isim1'], x['isim2'] = x['isim2'], x['isim1']
    return x


def sira_ters_kur(wo, eu):
    """sira=ters: yalniz SIPARIS duz renk baskisinda (receipt *_siparis) kaynaktan ayristirilan iki kucuk sembol ogesi yer
    degistirir; poster_kur her ogeyi ismin murekkep merkezine koydugu icin 2. burcun sembolu soldaki ismin ustune gelir.
    Ogeler kopya uzerinde takas edilir (oran_kur sonucu yerinde degismez). Ortadaki birlesik sembol, tagline ve kimlik
    baskisi (hizalama ogrenmesi, kaynakla birebir) degismez. Doner: sayac (siparis / kimlik oran_kur cagrilari)."""
    asil_baski, asil_oran = wo.baski, eu.oran_kur
    say = {'etkin': False, 'takas': 0, 'takassiz': 0}

    def oran_kur(*q, **k):
        s, S = asil_oran(*q, **k)
        if not say['etkin']:
            say['takassiz'] += 1
            return s, S
        o = dict(S['oge'])
        o['sembol_sol'], o['sembol_sag'] = S['oge']['sembol_sag'], S['oge']['sembol_sol']
        say['takas'] += 1
        return s, {**S, 'oge': o}

    def baski(x, *q, **k):
        say['etkin'] = str(x.get('receipt', '')).endswith('_siparis')
        try:
            return asil_baski(x, *q, **k)
        finally:
            say['etkin'] = False
    wo.baski, eu.oran_kur = baski, oran_kur
    return say


TUM5 = ('MIDNIGHT_BLUE', 'DEEP_BLACK', 'PURE_WHITE', 'CHAMPAGNE_IVORY', 'WARM_PARCHMENT')


def istenen_renkler(isler, onceki_kosu=''):
    """OZET'te beklenecek renkler (9 Eki, ders 291): giris tek renk siparisi isler=renk:<R> ya da wp:<5 oran> gonderir;
    paket yalniz o rengi bekler. isler bos ya da onceki_kosu verilmis (FAIL isin yeniden kosusu, tum siparis) -> 5 renk."""
    i = [x.strip() for x in (isler or '').split(',') if x.strip() and x.strip() != 'paket']
    if not i or (onceki_kosu or '').strip():
        return set(TUM5)
    s = {x.split(':', 1)[1] for x in i if x.startswith('renk:')}
    if any(x.startswith('wp:') for x in i):
        s.add('WARM_PARCHMENT')
    return s


def ozet_sonuc(renkler, istenen):
    """(hepsi, satirlar): yalniz istenen renkler sayilir; istenmeyen satir 'ISTENMEDI' yazilir, sonuca girmez."""
    sat, hepsi = [], bool(istenen)
    for renk in TUM5:
        if renk not in istenen:
            sat.append(f"| {renk} | - | - | - | - | ISTENMEDI | ISTENMEDI |"); continue
        z = renkler.get(renk) or {}
        k = z.get('pdf_kapisi') or {}
        dpi = sorted({d for s_ in k.get('sayfalar', []) for d in s_['dpi']})
        sk = z.get('sayfa_kapilar') or {}
        skg = {o: (v.get('kapilar_gecti') if isinstance(v, dict) else v) for o, v in sk.items()}
        ok = bool(k.get('gecti')) and len(skg) == 5 and all(skg.values())
        hepsi &= ok
        sat.append(f"| {renk} | {z.get('pdf')} | {k.get('MB')} | {k.get('sayfa_sayisi')} | {dpi} | "
                   f"{'PASS' if k.get('gecti') else 'FAIL'} | {'PASS' if ok else 'FAIL ' + str(skg)} |")
    return hepsi, sat


# KAYNAK DENETIMI (Serdar 1 Eki, Test 2 dersi: eksik kaynakta 13 is bosuna acilmasin). siparis_dosyasi ile ayni yollar:
# pod_kaynak -> POD_PRINT/<cift>/<renk>/<boy>.jpg ; EdisyonPoster.plate -> PLATES/<EDISYON>_<boy>.png ;
# MB oran referansi -> POD_PRINT/CANCER_LIBRA/MIDNIGHT_BLUE/<boy>.jpg ; WP duz renk -> CHAMPAGNE_IVORY + MODERN plate.
POD_YOL = 'gdrive:ASTROLOVE/TEMP/POD_PRINT'
PLATES_YOL = 'gdrive:ASTROLOVE/TEMP/SIPARIS_ISIM/PLATES'
DIJ_BOYLAR = ('16x20', '18x24', '24x36', '11x14', 'A2')
ED_PLATE = {'MIDNIGHT_BLUE': 'BLUE', 'DEEP_BLACK': 'BLACK', 'PURE_WHITE': 'PURE_WHITE',
            'CHAMPAGNE_IVORY': 'MODERN', 'WARM_PARCHMENT': 'VINTAGE'}


def kaynak_listesi(cift, renkler, wp_boylar):
    """Gerekli kaynaklar: {'pod': ['<cift>/<renk>/<boy>.jpg', ...], 'plates': ['<ED>_<boy>.png', ...]}."""
    pod, pl = [], []
    for r in renkler:
        pod += [f'{cift}/{r}/{b}.jpg' for b in DIJ_BOYLAR]
        pl += [f'{ED_PLATE[r]}_{b}.png' for b in DIJ_BOYLAR]
        if r == 'MIDNIGHT_BLUE':
            pod += [f'CANCER_LIBRA/MIDNIGHT_BLUE/{b}.jpg' for b in DIJ_BOYLAR]
    for b in wp_boylar:
        pod += [f'{cift}/WARM_PARCHMENT/{b}.jpg', f'{cift}/CHAMPAGNE_IVORY/{b}.jpg']
        pl += [f'VINTAGE_{b}.png', f'MODERN_{b}.png']
    tekil = lambda x: sorted(set(x))
    return {'pod': tekil(pod), 'plates': tekil(pl)}


def kaynak_eksik(gerek, pod_var, plates_var):
    """gerek: kaynak_listesi; *_var: mevcut dosyalarin goreli yollari (rclone lsf -R). Doner: eksik tam yol listesi."""
    pv, plv = set(pod_var), set(plates_var)
    return ([f'POD_PRINT/{x}' for x in gerek['pod'] if x not in pv] +
            [f'PLATES/{x}' for x in gerek['plates'] if x not in plv])


SURE_FONK = ('rc', 'pod_kaynak', 'kisisel_hazirla', 'bant_dogrulama', 'render_et', 'tek_dosya', 'dijital_leke',
             'olcek_kapisi_baski', 'olcek_ikinci_deneme', 'isim_kalinti_kapisi', '_iz_kapisi', 'kontrol_paketi',
             'pdf_yap', 'pdf_kapisi', 'renk_onizleme', 'plate_slogan_kapisi', 'zemin_uyumu', 'pod_uret')


def sure_olc(sd):
    """Hiz olcumu (Serdar 1 Eki: siparis 12 dk alti): agir fonksiyonlarin her cagrisi 'SURE ad sn pid' satiri.
    Cikti / kapi degismez; yalniz sarmalayici. rc (rclone) icin ilk arguman (copy / lsf ...) de yazilir."""
    import functools, os, time
    for ad in SURE_FONK:
        f = getattr(sd, ad, None)
        if f is None or getattr(f, '_sure', False):
            continue

        def sar(f=f, ad=ad):
            @functools.wraps(f)
            def g(*q, **k):
                t0 = time.time()
                try:
                    return f(*q, **k)
                finally:
                    ek = f' {q[0]}' if ad == 'rc' and q else ''
                    print(f'SURE {ad}{ek} {time.time() - t0:.1f} pid{os.getpid()}', flush=True)
            g._sure = True
            return g
        setattr(sd, ad, sar())


MARKA = 'AstroLoveArt'          # CLAUDE.md MARKA ADI (Serdar 1 Eki): musterinin gordugu her yerde


def marka(sd):
    """Musteriye giden PDF adi ve PDF metadata'si (Title / Author / Creator / Producer) marka adiyla.
    Hem renk (siparis-baski-v1) hem WP (wp-katman) kodunun pdf_adi / pdf_yap'i ayni sekilde sarilir; sayfa
    goruntuleri degismez (pikepdf yalniz docinfo yazar, akislar aynen)."""
    if getattr(sd, '_marka', False):
        return
    asil_yap = sd.pdf_yap

    def pdf_adi(cift, renk):
        a, b = (x.title() for x in cift.split('_', 1))
        return f'{MARKA}_{a}_{b}_{renk.title()}.pdf'

    def pdf_yap(sayfalar, yol):
        yol = asil_yap(sayfalar, yol)
        import pikepdf
        baslik = Path(yol).stem.replace('_', ' ')
        with pikepdf.open(yol, allow_overwriting_input=True) as p:
            p.docinfo['/Title'] = baslik
            for a in ('/Author', '/Creator', '/Producer'):
                p.docinfo[a] = MARKA
            with p.open_metadata(set_pikepdf_as_editor=False) as m:
                m['dc:title'] = baslik
                m['dc:creator'] = [MARKA]
                m['pdf:Producer'] = MARKA
                m['xmp:CreatorTool'] = MARKA
            p.save(yol)
        return yol
    sd.pdf_adi, sd.pdf_yap, sd._marka = pdf_adi, pdf_yap, True


def kod_yukle(kod):
    sys.path.insert(0, str(Path(kod).resolve() / 'scripts' / 'medya_v1'))
    import siparis_dosyasi as sd
    marka(sd)
    sure_olc(sd)
    return sd



KERNING_MOD = None     # 5 Kas: 'raqm' iken OZET / SAYFA / OZET_WP / tek_jpg kayitlarina 'tag_kerning' yazilir (kapali: alan YOK)


def kerning_kur():
    """Serdar 5 Kas "A" (siparis basina): TAG_KERNING=raqm -> mesaj satiri font kerning'i (tag_kerning.kur: pilot12.ciz_cap
    RAQM). Varsayilan 'kapali': HICBIR sey degismez. kisisel_hazirla'dan SONRA, amp_eski.kur'dan ONCE (amp bunu sarar)."""
    m = os.environ.get('TAG_KERNING') or 'kapali'
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import tag_kerning
    if m not in tag_kerning.MODLAR:
        raise SystemExit(f'HATA TAG_KERNING={m!r} (kapali | raqm)')
    if m == 'kapali':
        return None
    global KERNING_MOD
    import pilot12
    tag_kerning.kur(pilot12)
    KERNING_MOD = dict(mod='raqm', **tag_kerning.surum())
    print('TAG_KERNING', json.dumps(KERNING_MOD), '| mesaj satiri yalniz font kerning (ligatur kapali); isim satiri degismez', flush=True)
    return 'raqm'


def amp_kur(g):
    """B2 (Serdar 10 Eki): tagline'da '&' varsa onayli ChatGPT & (amp_eski.kur: pilot12.ciz_cap sarmasi). AMP_MOD=glif yalniz
    bilinen FAIL testi (fontun & glifi, eski davranis). kisisel_hazirla'dan SONRA cagrilir. Once kerning_kur (5 Kas)."""
    kerning_kur()
    if '&' not in (g.get('mesaj') or ''):
        return None
    if os.environ.get('AMP_MOD', 'yeni') == 'glif':
        print('AMP glif: fontun & glifi (bilinen FAIL testi)', flush=True)
        return 'glif'
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import amp_eski, pilot12
    amp_eski.kur(pilot12)
    print('AMP yeni & kuruldu (onayli ChatGPT &, sha256 denetimli)', flush=True)
    return amp_eski


def amp_cizim(m):
    """Son '&' cizimi (punto, A yuksekligi, & boyu, bosluklar) - rapor icin."""
    return (m.KAYIT[-1] if m.KAYIT else None) if hasattr(m, 'KAYIT') else m

def renk_asamasi(a, g):
    if g.get('sira'):
        raise SystemExit('HATA sira=ters yalniz WP isinde')
    sd = kod_yukle(a.kod)
    no, _ = sd.sayfa_no_tablosu()
    x = sd.normalize({'receipt': g['receipt'], 'cift': g['cift'], 'renk': a.renk, 'boy': None, 'urun': 'dijital',
                      'yalniz_renk': True, 'isim1': g['isim1'], 'isim2': g['isim2'], 'mesaj': g['mesaj']})
    x['sayfa'] = no[x['cift']]
    sd.kisisel_hazirla()
    amp = amp_kur(g)
    P_ed, P_blue = sd.EdisyonPoster(), sd.BluePoster()
    cik = Path(a.cikti).resolve(); cik.mkdir(parents=True, exist_ok=True)
    import shutil
    asil_rm = shutil.rmtree
    shutil.rmtree = lambda *q, **k: None              # EKSIK renkte sayfalar silinmesin (inceleme kesiti icin)
    try:
        r = sd.dijital_uret(x, P_blue, P_ed, cik)
    finally:
        shutil.rmtree = asil_rm
    rk = r['renkler'][a.renk]
    inc = cik / 'inceleme'; inc.mkdir(exist_ok=True)
    j = sorted((cik / a.renk).glob(f'*_{a.renk}_11x14_*.jpg'))
    if j:
        kesit(j[0], inc / f'KESIT_{a.renk}_11x14.jpg', inc / f'ONIZLEME_{a.renk}_11x14.jpg')
    for o, v in rk['oranlar'].items():                # plate kapisinda duran sayfa: kaynak / plate / fark 1:1
        if 'PLATE' in str(v.get('hata') or ''):
            try:
                boy = sd.DIJITAL_BOY[o]; ed = sd.RENK_ED[a.renk]
                src = sd.pod_kaynak(x['cift'], a.renk, boy)
                pl = P_ed.plate(ed, 'A' if o == 'a_series' else o, boy)
                pk = v.get('plate_slogan_kapisi') or {}
                plate_kesit(src, pl, inc / f'PLATE_KESIT_{a.renk}_{o}.jpg', pk.get('tag_bant'))
            except Exception as e:                    # noqa: BLE001
                print('PLATE_KESIT hata', type(e).__name__, str(e)[:120], flush=True)
    oz = {'renk': a.renk, 'durum': rk.get('durum'), 'pdf': rk.get('pdf'), 'pdf_kapisi': rk.get('pdf_kapisi'),
          'sayfa_kapilar': {o: {'durum': v.get('durum'), 'kapilar_gecti': v.get('kapilar_gecti'),
                                'kalan': sorted(k for k, d in (v.get('kapilar') or {}).items() if d is False),
                                'baski_px': v.get('baski_px'), 'hata': v.get('hata'), 'iz': v.get('iz'), 'olcek': v.get('olcek_kapisi')}
                            for o, v in rk['oranlar'].items()},
          'kapilar_gecti': r.get('kapilar_gecti'), 'kod': a.kod_ref, 'amp': amp_cizim(amp)}
    if KERNING_MOD:
        oz['tag_kerning'] = KERNING_MOD
    (cik / f'OZET_{a.renk}.json').write_text(json.dumps(oz, ensure_ascii=False, indent=1, default=str))
    (cik / f'KAPI_RAPORU_{a.renk}.json').write_text(json.dumps(
        {q: v for q, v in r.items() if q not in ('isim1', 'isim2', 'mesaj')}, ensure_ascii=False, indent=1, default=str))
    print('RENK', a.renk, json.dumps({q: oz[q] for q in ('durum', 'pdf', 'kapilar_gecti')}),
          'PDF', (oz['pdf_kapisi'] or {}).get('MB'), 'MB', 'PASS' if (oz['pdf_kapisi'] or {}).get('gecti') else 'FAIL',
          {o: (v['kapilar_gecti'], v['kalan']) for o, v in oz['sayfa_kapilar'].items()}, flush=True)
    for o, v in rk['oranlar'].items():               # olcek FAIL: denemelerin olculeri (isim yok; yalniz px)
        if (v.get('kapilar') or {}).get('olcek') is False:
            ok = v.get('olcek_kapisi') or {}
            print('OLCEK_AYRINTI', a.renk, o, json.dumps({q: ok.get(q) for q in (
                'konum_fark_px', 'kenar_fark_px', 'fark', 'k', 'yerlesim', 'ilk_yerlesim', 'denemeler')},
                default=str), flush=True)
    sayfa_ok = len(oz['sayfa_kapilar']) == 5 and all(v['kapilar_gecti'] for v in oz['sayfa_kapilar'].values())
    return 0 if oz['durum'] == 'URETILDI' and (oz['pdf_kapisi'] or {}).get('gecti') and sayfa_ok else 1


def sayfa_asamasi(a, g):
    """TEK SAYFA (renk x oran) - HIZ (Serdar 1 Eki: MB seri 25 dk). renk_asamasi ile AYNI _dijital_is, yalniz bir oran;
    PDF paket asamasinda birlestir() ile kurulur. Cikti: <cikti>/<RENK>/<jpg>, SAYFA_<RENK>_<oran>.json."""
    if g.get('sira'):
        raise SystemExit('HATA sira=ters yalniz WP isinde')
    sd = kod_yukle(a.kod)
    no, _ = sd.sayfa_no_tablosu()
    x = sd.normalize({'receipt': g['receipt'], 'cift': g['cift'], 'renk': a.renk, 'boy': None, 'urun': 'dijital',
                      'yalniz_renk': True, 'isim1': g['isim1'], 'isim2': g['isim2'], 'mesaj': g['mesaj']})
    x['sayfa'] = no[x['cift']]
    sd.kisisel_hazirla()
    amp = amp_kur(g)
    cik = Path(a.cikti).resolve(); klas = cik / a.renk; kon = cik / 'KONTROL'
    klas.mkdir(parents=True, exist_ok=True); kon.mkdir(parents=True, exist_ok=True)
    renk, oran, kayit, _ = sd._dijital_is((a.renk, a.oran, x, klas, kon))
    kayit['amp'] = amp_cizim(amp)
    if KERNING_MOD:
        kayit['tag_kerning'] = KERNING_MOD
    (cik / f'SAYFA_{a.renk}_{oran}.json').write_text(json.dumps(kayit, ensure_ascii=False, indent=1, default=str))
    if oran == '11x14':
        inc = cik / 'inceleme'; inc.mkdir(exist_ok=True)
        j = sorted(klas.glob(f'*_{a.renk}_11x14_*.jpg'))
        if j:
            kesit(j[0], inc / f'KESIT_{a.renk}_11x14.jpg', inc / f'ONIZLEME_{a.renk}_11x14.jpg')
    kalan = sorted(k for k, d in (kayit.get('kapilar') or {}).items() if d is False)
    print('SAYFA', a.renk, oran, kayit.get('durum'), 'PASS' if kayit.get('kapilar_gecti') else 'FAIL', kalan,
          kayit.get('hata') or '', 'sure_sn', kayit.get('sure_sn'), flush=True)
    if (kayit.get('kapilar') or {}).get('olcek') is False:
        ok = kayit.get('olcek_kapisi') or {}
        print('OLCEK_AYRINTI', a.renk, oran, json.dumps({q: ok.get(q) for q in (
            'konum_fark_px', 'kenar_fark_px', 'fark', 'k', 'yerlesim', 'denemeler')}, default=str), flush=True)
    return 0 if kayit.get('durum') == 'URETILDI' and kayit.get('kapilar_gecti') else 1


def birlestir(sd, d, renk, cift):
    """sayfa_asamasi parcalarindan renk PDF'i + OZET_<renk>.json + KAPI_RAPORU_<renk>.json (renk_asamasi bicimi)."""
    S = {f.stem[len(f'SAYFA_{renk}_'):]: json.loads(f.read_text()) for f in d.glob(f'SAYFA_{renk}_*.json')}
    if not S:
        return None
    klas = d / renk
    sayfalar = []
    for o in sd.DIJITAL_ORANLAR:
        b = sd.DIJITAL_BOY[o]
        bul = sorted(klas.glob(f'*_{renk}_{o}_{b}.jpg'))
        if o in S and len(bul) == 1:
            sayfalar.append((bul[0], b))
    oz = {'renk': renk, 'durum': 'EKSIK', 'pdf': None, 'pdf_kapisi': None, 'yontem': 'sayfa matrisi',
          'sayfa_kapilar': {o: {'durum': v.get('durum'), 'kapilar_gecti': v.get('kapilar_gecti'),
                                'kalan': sorted(k for k, q in (v.get('kapilar') or {}).items() if q is False),
                                'baski_px': v.get('baski_px'), 'hata': v.get('hata'), 'iz': v.get('iz'), 'olcek': v.get('olcek_kapisi')} for o, v in S.items()}}
    if len(sayfalar) == len(sd.DIJITAL_ORANLAR) and all(v.get('durum') == 'URETILDI' for v in S.values()):
        pdf = sd.pdf_yap(sayfalar, klas / sd.pdf_adi(cift, renk))
        oz.update({'durum': 'URETILDI', 'pdf': pdf.name, 'pdf_kapisi': sd.pdf_kapisi(pdf, sayfalar)})
    oz['kapilar_gecti'] = bool(oz['durum'] == 'URETILDI' and (oz['pdf_kapisi'] or {}).get('gecti')
                               and len(S) == 5 and all(v.get('kapilar_gecti') for v in S.values()))
    (d / f'OZET_{renk}.json').write_text(json.dumps(oz, ensure_ascii=False, indent=1, default=str))
    (d / f'KAPI_RAPORU_{renk}.json').write_text(json.dumps(
        {'cift': cift, 'renk': renk, 'urun': 'DIJITAL', 'yontem': 'sayfa matrisi',
         'renkler': {renk: {'oranlar': S, 'pdf': oz['pdf'], 'pdf_kapisi': oz['pdf_kapisi'], 'durum': oz['durum']}}},
        ensure_ascii=False, indent=1, default=str))
    print('BIRLESTIR', renk, oz['durum'], oz['pdf'], 'PASS' if oz['kapilar_gecti'] else 'FAIL', flush=True)
    return oz


WP_KAPILAR = ('a_renk', 'b_tasma', 'c_iz', 'e_kagit', 'f_kabartma', 'g_kontrast')

# Serdar 10 Eki (ders 79, 306): a_renk ISIMLI ISTISNA. 360cbef siparis yolunda bu ciftlerde ogeler arasi en buyuk dE genel
# esigi (wp_bakir.ESIK_DE 5.0) az farkla asiyor (sonsuz + daire); Serdar 1:1 kesitte "sorun yok" dedi. Sinir = olculen + 0.10,
# cift + oran bazli (olcum: tmp-arenk kosusu, EMILY / JAMES, galeri mesaji). Genel esik ve WP kodu (360cbef) DEGISMEZ; listede
# olmayan cift / oran eski kuralla. Istisna yalniz ogeler arasi farka: hedefe dE ve kahve orani yine genel esikle.
WP_A_RENK_PAY = 0.10
WP_A_RENK_OLCULEN = {     # (cift, boy): olculen ogeler_arasi_max_dE (tmp-arenk kosusu 38035889660, 10 Eki; diger 4 oran 2.08-4.25, genel esikle PASS)
    ('CANCER_LEO', '11x14'): 5.05,
    ('CAPRICORN_LEO', '11x14'): 5.05,
    ('LEO_LEO', '11x14'): 5.28,
    ('LEO_LIBRA', '11x14'): 5.04,
    ('LEO_PISCES', '11x14'): 5.31,
    ('LEO_SAGITTARIUS', '11x14'): 5.37,
    ('LEO_SCORPIO', '11x14'): 5.16,
    ('LEO_TAURUS', '11x14'): 5.05,
    ('LEO_VIRGO', '11x14'): 5.22,
    ('SAGITTARIUS_VIRGO', '11x14'): 5.05,
}
WP_A_RENK_ISTISNA = {k: round(v + WP_A_RENK_PAY, 2) for k, v in WP_A_RENK_OLCULEN.items()}


def a_renk_karar(cift, boy, a):
    """a = wp_bakir.qc()['a_renk']. Doner (gecti, ayrinti). Ayrinti her zaman degerleri tasir (ders 307)."""
    hed = max((a.get('hedefe_dE') or {}).values(), default=0.0)
    ara, e = float(a.get('ogeler_arasi_max_dE') or 0.0), float(a.get('esik_dE') or 0.0)
    k, ek = float(a.get('kahve_orani') or 0.0), float(a.get('esik_kahve') or 0.0)
    sinir = WP_A_RENK_ISTISNA.get((cift, boy))
    r = {'hedefe_max_dE': round(float(hed), 2), 'ogeler_arasi_max_dE': round(ara, 2), 'esik_dE': e, 'kahve_orani': k,
         'esik_kahve': ek, 'istisna_sinir': sinir, 'genel_gecti': bool(a.get('gecti'))}
    if a.get('gecti'):
        r['gecti'] = True
    else:
        r['gecti'] = bool(sinir is not None and hed <= e and k <= ek and ara <= sinir)
        if r['gecti']:
            r['istisna'] = 'Serdar 10 Eki goz onayi (ders 79), sinir = olculen + %.2f' % WP_A_RENK_PAY
    return r['gecti'], r


def wp_bakir_uret_v1(sd, sip, P_blue, P_ed, cik):
    """wp-katman dali (adfb2b9) siparis_dosyasi.wp_bakir_uret'in AYNISI; --kod v1 (renk_ref + kilitli WP dosyalari)
    iken v1'de bu fonksiyon yok. 1 Eki (siparis 9000000000 WP A2): duz renk baskisi uretimdeki POD koduyla."""
    import wp_ornek as wo
    ek = getattr(sd, 'POD_EK_DENEME', None)         # duz renk baskisinda 3. olcek denemesi (yalniz WP hatti)
    if ek is not None:
        ek['etkin'] = True
    # Serdar 1 Eki (TEST 9000000001 WP 24x36 MB'ye dustu): duz renk boydan bagimsiz CHAMPAGNE_IVORY; MB yedegi yok
    # (CI kapilari gecmezse WP FAIL olur ve nedeni raporlanir; 15 dk'lik MB denemesi kosmaz).
    asil_duz = wo.DUZ_RENK
    wo.DUZ_RENK = ('CHAMPAGNE_IVORY',)
    try:
        R, WP = wo.cift_boy(sip['cift'], sip['boy'], P_ed, P_blue, {sip['cift']: sip['sayfa']}, cik,
                            isim=(sip['isim1'], sip['isim2']), mesaj=sip.get('mesaj') or '', siparis=True)
    finally:
        wo.DUZ_RENK = asil_duz
        if ek is not None:
            ek['etkin'] = False
    for d in R.get('duz_renk_denemeleri') or []:     # CI kapi ayrintisi (isim yok)
        print('WP_DUZ_RENK', sip['boy'], d.get('renk'), 'kimlik', (d.get('kimlik') or {}).get('kalan'),
              'siparis', (d.get('siparis') or {}).get('kalan'), flush=True)
    ozet = {a: R.get(a) for a in ('durum', 'duz_renk', 'plate_gecti', 'zemin_birebir', 'eski_iz', 'serdar_dikis')}
    if WP is None:
        return {**sip, 'durum': R.get('durum'), 'wp_bakir': ozet, 'kapilar_gecti': False}
    ad = f'BASKI_{sip["boy"]}.jpg'
    wo.kaydet_jpg(WP, cik / ad, 95)
    q = R['qc']
    bpx = [int(WP.shape[1]), int(WP.shape[0])]
    kapilar = {'duz_renk_siparis': bool(R['siparis_duz_renk_kapilar'].get('kapilar_gecti')),
               **{a: bool(q[a]['gecti']) for a in WP_KAPILAR},
               'plate': bool(R['plate_gecti']), 'zemin_birebir': bool(R['zemin_birebir']['gecti']),
               'eski_iz': bool(R['eski_iz']['gecti']), 'boy': bpx == list(sip['hedef_px'])}
    kapilar['a_renk'], a_renk_sayi = a_renk_karar(sip['cift'], sip['boy'], q['a_renk'])
    # Serdar 2 Eki (Test 4): e_kagit ve plate kapilarinin SAYILARI da OZET'e (yalniz true/false yetmez)
    pl = R.get('plate') or {}
    sayi = {'e_kagit': {k: q['e_kagit'].get(k) for k in ('px', 'ort', 'p99', 'esik_ort', 'esik_p99', 'gecti')},
            'plate': {'zemin_uyumu': pl.get('zemin_uyumu'),
                      'temizlik_gecti': (pl.get('temizlik') or {}).get('gecti'), 'gecti': R.get('plate_gecti')},
            'a_renk': a_renk_sayi}
    return {**sip, 'durum': 'URETILDI', 'yontem': 'WP_BAKIR', 'baski_px': bpx,
            'dosya_MB': round((cik / ad).stat().st_size / 1e6, 2), 'kapilar': kapilar, 'kapi_sayilari': sayi,
            'kapilar_gecti': all(kapilar.values()), 'bilgi_d_dikis': q['d_dikis'], 'wp_bakir': ozet}


def wp_asamasi(a, g):
    sd = kod_yukle(a.kod)
    sys.path.insert(0, str(Path(a.kod).resolve() / 'scripts' / 'medya_v1'))
    import wp_kilit
    f = wp_kilit.fark()
    if f:
        print('WP KILIT BOZUK', f, flush=True)
        return 2
    import wp_ornek as wo
    from PIL import Image
    butce = int(sd.PDF_AZAMI_MB * 1e6 * 0.92 / len(sd.DIJITAL_ORANLAR))   # renk hattindaki sayfa butcesiyle ayni
    asil = wo.kaydet_jpg
    kalite = {}

    def kaydet(arr, yol, q=95):                     # Serdar 1 Eki: kalite 95 SABIT (boyut icin dusurme yok; PDF 40 MB esnek)
        asil(arr, yol, 95)
        kalite[Path(yol).name] = 95
    wo.kaydet_jpg = kaydet
    no, _ = sd.sayfa_no_tablosu()
    x = sd.normalize({'receipt': g['receipt'], 'cift': g['cift'], 'renk': 'WARM_PARCHMENT', 'boy': a.boy,
                      'urun': 'pod', 'isim1': g['isim1'], 'isim2': g['isim2'], 'mesaj': g['mesaj']})
    x['sayfa'] = no[x['cift']]
    sira = None
    sira_isim(x, g)
    yol = sd.pod_kaynak(x['cift'], 'WARM_PARCHMENT', a.boy)
    with Image.open(yol) as im:
        x['hedef_px'] = list(im.size)
    sd.kisisel_hazirla()
    if g.get('sira') == 'ters':
        import edisyon_uret
        sira = sira_ters_kur(wo, edisyon_uret)
    amp = amp_kur(g)
    P_ed, P_blue = sd.EdisyonPoster(), sd.BluePoster()
    cik = Path(a.cikti).resolve(); cik.mkdir(parents=True, exist_ok=True)
    ara = cik / 'ara'; ara.mkdir(exist_ok=True)
    r = sd.wp_bakir_uret(x, P_blue, P_ed, ara) if hasattr(sd, 'wp_bakir_uret') else wp_bakir_uret_v1(sd, x, P_blue, P_ed, ara)
    oz = {'boy': a.boy, 'durum': r.get('durum'), 'yontem': r.get('yontem'), 'baski_px': r.get('baski_px'),
          'kapilar': r.get('kapilar'), 'kapilar_gecti': r.get('kapilar_gecti'), 'dosya_MB': r.get('dosya_MB'),
          'jpeg_kalite': kalite.get(f'BASKI_{a.boy}.jpg'), 'kapi_sayilari': r.get('kapi_sayilari'),
          'wp_bakir': r.get('wp_bakir'), 'kod': a.kod_ref,
          'wp_kilit': 'TAMAM', 'amp': amp_cizim(amp)}
    if KERNING_MOD:
        oz['tag_kerning'] = KERNING_MOD
    if sira is not None:                              # kapi: siparis baskisinda takas oldu (2400 + hedef), kimlikte olmadi
        oz['sira'] = {'sira': 'ters', 'takas': sira['takas'], 'takassiz': sira['takassiz'],
                      'gecti': sira['takas'] >= 2 and sira['takassiz'] >= 2}
        oz['kapilar'] = {**(oz['kapilar'] or {}), 'sira_ters': oz['sira']['gecti']}
        oz['kapilar_gecti'] = bool(oz['kapilar_gecti'] and oz['sira']['gecti'])
        print('WP_SIRA', a.boy, json.dumps(oz['sira']), flush=True)
    jpg = ara / f'BASKI_{a.boy}.jpg'
    if jpg.exists():
        try:                                              # Serdar 1 Eki: eski metin izi kapisi WP sayfasinda da (sayi)
            pl = P_ed.plate('vintage', sd.BOY[a.boy][0], a.boy)
            pk = sd.plate_slogan_kapisi(yol.read_bytes(), pl, 'vintage')
            oz['eski_metin_izi'] = (iz_olc(Image.open(jpg), yol.read_bytes(), pk['tag_bant'], pk['tag_x'], sd)
                                    if pk.get('tag_bant') else {'gecti': None, 'sebep': 'mesaj bandi olculemedi'})
        except Exception as e:                            # noqa: BLE001
            oz['eski_metin_izi'] = {'gecti': False, 'hata': f'{type(e).__name__}: {e}'}
        print('WP_IZ', a.boy, json.dumps(oz['eski_metin_izi']), flush=True)
        jpg.replace(cik / f'WP_{a.boy}.jpg')
    (cik / f'OZET_WP_{a.boy}.json').write_text(json.dumps(oz, ensure_ascii=False, indent=1, default=str))
    print('WP', a.boy, json.dumps({q: oz[q] for q in ('durum', 'kapilar_gecti', 'baski_px', 'dosya_MB', 'jpeg_kalite')}),
          json.dumps(oz['kapilar']), flush=True)
    print('WP_SAYI', a.boy, json.dumps(oz['kapi_sayilari'], default=str), flush=True)
    return 0 if oz['durum'] == 'URETILDI' and oz['kapilar_gecti'] else 1


def iz_olc(cikti, kaynak, tag_bant, tag_x, sd, esik=0.6):
    """siparis-baski-v1 eski_metin_izi_kapisi (6343550) ile ayni olcum; WP kodu (adfb2b9) kilitli oldugu icin burada.
    Yeni metin maskesi: ciktinin kendi yerel kontrast maskesi (+3 px)."""
    import io, cv2
    import numpy as np
    from PIL import Image
    from pilot6 import LUMA
    eu = sd._mod('edisyon_uret'); sd.olcek_kur(2400)

    def n24(im):
        im = im if isinstance(im, Image.Image) else Image.open(io.BytesIO(im))
        im = im.convert('RGB')
        return np.asarray(im.resize((2400, round(im.height * 2400 / im.width)), Image.LANCZOS)).astype(np.float32) @ LUMA
    Ls, Lo = n24(kaynak), n24(cikti)
    h = min(Ls.shape[0], Lo.shape[0])
    y0, y1 = max(int(tag_bant[0]) - 12, 0), min(int(tag_bant[1]) + 12, h)
    x0, x1 = max(int(tag_x[0]) - 40, 0), min(int(tag_x[1]) + 40, 2400)
    G = eu.edisyon_maske(Ls, float(np.median(Ls)) > 128)[y0:y1, x0:x1]
    N = eu.edisyon_maske(Lo, float(np.median(Lo)) > 128)[y0:y1, x0:x1]
    N = cv2.dilate(N.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0

    def sapma(L):
        return L - cv2.medianBlur(np.clip(L, 0, 255).astype(np.uint8), 21).astype(np.float32)
    ds, do = sapma(Ls[y0:y1, x0:x1]), sapma(Lo[y0:y1, x0:x1])
    R = G & ~N
    B = ~cv2.dilate(G.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~N
    if R.sum() < 200 or B.sum() < 200:
        return {'gecti': None, 'sebep': 'olculecek eski glif pikseli yok', 'eski_glif_px': int(R.sum())}
    yon = 1.0 if float(np.median(ds[G])) >= 0 else -1.0
    iz, taban = float(np.mean(yon * do[R])), float(np.mean(yon * do[B]))
    return {'gecti': bool(iz - taban <= esik), 'fazla': round(iz - taban, 2), 'iz_ort': round(iz, 2),
            'taban_ort': round(taban, 2), 'eski_glif_px': int(R.sum()), 'esik': esik}


def kesit(jpg, hedef_kesit, hedef_onizleme):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    with Image.open(jpg) as im:
        w, h = im.size
        kes = im.crop((0, int(h * KESIT_Y[0]), w, int(h * KESIT_Y[1])))
        kes.save(hedef_kesit, 'JPEG', quality=95, subsampling=0)
        from PIL import ImageOps                          # kontrast artirilmis (iz kontrolu): %2 / %98 germe
        ImageOps.autocontrast(kes.convert('L'), cutoff=2).save(str(hedef_kesit).replace('KESIT_', 'KONTRAST_'), 'JPEG', quality=92)
        im.convert('RGB').resize((1100, round(1100 * h / w)), Image.LANCZOS).save(hedef_onizleme, 'JPEG', quality=90)
    return [w, h]


def _bantlar(jpg):
    """Sayfanin alt bolgesinde (0.62-0.95) murekkep satir kumeleri: [(ad, x0, x1, y0, y1)] - isim satiri, mesaj."""
    import numpy as np
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    with Image.open(jpg) as im:
        L = np.asarray(im.convert('L')).astype(np.float32)
    H, W = L.shape
    a0, a1 = int(H * 0.62), int(H * 0.95)
    b = L[a0:a1]
    m = np.abs(b - np.median(b)) > 45
    sat = m.sum(1) > max(W * 0.002, 3)
    kume, y = [], 0
    while y < len(sat):
        if sat[y]:
            s0 = y
            while y < len(sat) and (sat[y] or (y + 8 < len(sat) and sat[y:y + 8].any())):
                y += 1
            if y - s0 > H * 0.004:
                kume.append((s0, y))
        y += 1
    out = []
    for i, (s0, s1) in enumerate(kume[-2:]):
        cols = np.nonzero(m[s0:s1].any(0))[0]
        out.append(('isim_satiri' if i == 0 and len(kume) >= 2 else 'mesaj', int(cols.min()), int(cols.max()),
                    a0 + s0, a0 + s1, W))
    return out


def mb_olcu_tablosu(eski_dizin, yeni_dizin):
    sat = ['# MB eski (2400 buyutme) / yeni (hedef cozunurluk) olculeri', '',
           '| sayfa | oge | genislik eski / yeni (%) | yukseklik eski / yeni (%) | merkez x fark (% en) | merkez y fark (% boy) |',
           '|---|---|---|---|---|---|']
    var = False
    for y in sorted(Path(yeni_dizin).glob('*_MIDNIGHT_BLUE_*.jpg')):
        e = Path(eski_dizin) / y.name
        if not e.exists():
            continue
        var = True
        E, Y = {b[0]: b for b in _bantlar(e)}, {b[0]: b for b in _bantlar(y)}
        for ad in ('isim_satiri', 'mesaj'):
            if ad not in E or ad not in Y:
                sat.append(f'| {y.stem} | {ad} | olculemedi | | | |'); continue
            _, ex0, ex1, ey0, ey1, W = E[ad]; _, yx0, yx1, yy0, yy1, _ = Y[ad]
            ew, yw, eh, yh = ex1 - ex0, yx1 - yx0, ey1 - ey0, yy1 - yy0
            sat.append(f'| {y.stem} | {ad} | {ew} / {yw} ({100 * (yw - ew) / max(ew, 1):+.2f}) | '
                       f'{eh} / {yh} ({100 * (yh - eh) / max(eh, 1):+.2f}) | {100 * ((yx0 + yx1) - (ex0 + ex1)) / 2 / W:+.2f} | '
                       f'{100 * ((yy0 + yy1) - (ey0 + ey1)) / 2 / W:+.2f} |')
    return '\n'.join(sat) + '\n' if var else None


def mesaj_bandi_x8(jpg, hedef_1e1, hedef_x8, y=(0.815, 0.88)):
    """Mesaj bandi tam genislik 1:1 + kontrast x8 (|L - bant medyani| * 8 + 128): eski motto izi icin (Serdar 1 Eki)."""
    import numpy as np
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    with Image.open(jpg) as im:
        w, h = im.size
        kes = im.convert('RGB').crop((0, int(h * y[0]), w, int(h * y[1])))
    kes.save(hedef_1e1, 'JPEG', quality=95, subsampling=0)
    L = np.asarray(kes.convert('L')).astype(np.float32)
    Image.fromarray(np.clip((L - np.median(L)) * 8 + 128, 0, 255).astype(np.uint8)).save(hedef_x8, 'JPEG', quality=92)


def mb_karsilastir(eski, yeni, hedef, y=(0.69, 0.86), x=(0.12, 0.88)):
    """Ayni sayfanin isim + mesaj bandi 1:1: ust = eski (2400 cizim, buyutulmus), alt = yeni (hedef cozunurluk)."""
    import numpy as np
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    parca = []
    for yol in (eski, yeni):
        with Image.open(yol) as im:
            w, h = im.size
            parca.append(np.asarray(im.convert('RGB').crop((int(w * x[0]), int(h * y[0]), int(w * x[1]), int(h * y[1])))))
    ara = np.full((12, parca[0].shape[1], 3), 255, np.uint8)
    Image.fromarray(np.concatenate([parca[0], ara, parca[1]], 0)).save(hedef, 'JPEG', quality=95, subsampling=0)


def plate_kesit(src, plate, hedef, tag_bant=None):
    """Plate kapisinda duran sayfa: kaynak / plate / |kaynak - plate| x4, slogan + isim bolgesi 1:1 (alt alta)."""
    import numpy as np
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    A = Image.open(src).convert('RGB'); P = Image.open(plate).convert('RGB')
    if P.size != A.size:
        P = P.resize(A.size, Image.LANCZOS)
    k = A.width / 2400.0
    y0, y1 = (int((tag_bant[0] - 260) * k), int((tag_bant[1] + 80) * k)) if tag_bant else \
        (int(A.height * KESIT_Y[0]), int(A.height * KESIT_Y[1]))
    y0, y1 = max(0, y0), min(A.height, y1)
    a = np.asarray(A.crop((0, y0, A.width, y1))).astype(np.int16)
    p = np.asarray(P.crop((0, y0, A.width, y1))).astype(np.int16)
    f = np.clip(np.abs(a - p) * 4, 0, 255)
    Image.fromarray(np.concatenate([a, p, f], 0).astype(np.uint8)).save(hedef, 'JPEG', quality=95, subsampling=0)


TEK_RENKLER = ('CHAMPAGNE_IVORY', 'WARM_PARCHMENT')
ADAY = 'aday'                       # O1 (plan 2.1, 4 Ara): musteri dosyasi kapi PASS olana kadar paket/ DISINDA (Drive adimi paket/'i yukler)


def paket_kapisi(kok, gecti):
    """O1: kapi PASS ise aday/ dosyalari paket/'e tasinir; FAIL (ya da gecti True olmayan her deger) ise paket/'te
    OZET.* disinda dosya birakilmaz (aday/'e geri alinir). Doner: paket/'teki musteri dosyasi adlari (sirali)."""
    paket, aday = kok / 'paket', kok / ADAY
    paket.mkdir(exist_ok=True); aday.mkdir(exist_ok=True)
    if gecti is True:
        for f in sorted(aday.iterdir()):
            if f.is_file():
                f.replace(paket / f.name)
    else:
        for f in sorted(paket.iterdir()):
            if f.is_file() and not f.name.startswith('OZET.'):
                f.replace(aday / f.name)
    return sorted(f.name for f in paket.iterdir() if f.is_file() and not f.name.startswith('OZET.'))
TEK_ORAN = {'16x20': '4x5', '18x24': '3x4', '24x36': '2x3', '11x14': '11x14', 'A2': 'a_series'}   # aile sayfa boyu -> oran


def tek_asamasi(a, g, sd, kok):
    """TEK JPG (Serdar 10 Eki, adim 4): CI / WP siparisinde PDF yerine siparis olcusunde tek teslim JPG. Aile sayfasi bu
    kosunun renk / wp isinden (ayni kod, ayni sayfa kapilari); olcuye getirme + kapi g: tek_jpg.py. Cikti
    paket/AstroLoveArt_<B1>_<B2>_<Renk>_<Olcu>.jpg + paket/OZET.json (SONUC = aile sayfasi kapilari + kapi g)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent)); import tek_jpg
    olcu = g['tek_olcu']
    if olcu not in tek_jpg.OLCU:
        raise SystemExit(f'HATA tek_olcu {olcu}')
    aile = tek_jpg.OLCU[olcu][0]; oran = TEK_ORAN[aile]
    paket = kok / 'paket'; paket.mkdir(exist_ok=True)
    aday = kok / ADAY; aday.mkdir(exist_ok=True)              # O1: tek JPG once aday/'e yazilir, paket/'e yalniz tek['gecti'] True ise
    istenen = istenen_renkler(g.get('isler'), g.get('onceki_kosu')) & set(TEK_RENKLER)
    if len(istenen) != 1:
        raise SystemExit(f'HATA tek JPG tek renk ister (CI ya da WP): {sorted(istenen)}')
    renk = istenen.pop()
    if renk == 'WARM_PARCHMENT':
        o = kok / 'wp' / aile
        sayfa = o / f'WP_{aile}.jpg'
        z = json.loads((o / f'OZET_WP_{aile}.json').read_text()) if (o / f'OZET_WP_{aile}.json').exists() else {}
        sk = {'durum': z.get('durum'), 'kapilar_gecti': z.get('kapilar_gecti'), 'kapilar': z.get('kapilar'),
              'kapi_sayilari': z.get('kapi_sayilari')}
    else:
        d = kok / 'renk' / renk
        f = d / f'OZET_{renk}.json'
        if not f.exists() and d.exists():
            birlestir(sd, d, renk, g['cift'])
        z = json.loads(f.read_text()) if f.exists() else {}
        sk = (z.get('sayfa_kapilar') or {}).get(oran) or {}
        j = sorted((d / renk).glob(f'*_{renk}_{oran}_{aile}.jpg')) if d.exists() else []
        sayfa = j[0] if j else d / 'YOK.jpg'
    b1, b2 = (w.capitalize() for w in g['cift'].split('_'))
    rn = '_'.join(w.capitalize() for w in renk.split('_'))
    hedef = aday / f'AstroLoveArt_{b1}_{b2}_{rn}_{olcu}.jpg'
    tek = {'olcu': olcu, 'aile': aile, 'renk': renk, 'sayfa': sayfa.name, 'sayfa_kapilari': sk}
    if sayfa.exists():
        cj = os.environ.get('CJPEG_MOZ') or str(kok / 'bin' / 'cjpeg-mozjpeg-4.1.1')
        P, bg, bilgi = tek_jpg.uret(str(sayfa), olcu, str(hedef), cj, renk=renk)
        tek.update(bilgi); tek['g'] = tek_jpg.kapi_g(str(hedef), olcu, P, bg); del P, bg
        tek['dosya'] = hedef.name
        kesit(hedef, kok / 'inceleme' / f'KESIT_TEK_{renk}_{olcu}.jpg', kok / 'inceleme' / f'ONIZLEME_TEK_{renk}_{olcu}.jpg')
        if '&' in (g.get('mesaj') or ''):                 # B2: & kapisi (f, d, renk, leke) son JPG'de bagimsiz
            sd.kisisel_hazirla()
            if kerning_kur():                             # 5 Kas: & kapisi uretimle ayni cizimi beklesin (kapali: dokunulmaz)
                tek['tag_kerning'] = KERNING_MOD
            import amp_eski, pilot12, numpy as np
            from PIL import Image
            Image.MAX_IMAGE_PIXELS = None
            ciz = getattr(pilot12.ciz_cap, 'eski', pilot12.ciz_cap)
            rgb = np.asarray(Image.open(hedef).convert('RGB'))
            with Image.open(sayfa) as _s:                 # 10 Ara (oncelik 1): beklenen satir aile olceginde cizilip kucultulur
                kaynak_W = _s.size[0]
            tek['amp'] = amp_eski.kapi_amp(rgb, g['mesaj'], ciz, pilot12.FONT_DIR / pilot12.TAG_FONT, pilot12.TAG_W,
                                           y_bant=(0.70, 0.97), kesit=kok / 'inceleme' / f'AMP_KESIT_{renk}_{olcu}.jpg',
                                           kaynak_W=kaynak_W)
            if KERNING_MOD:                               # 5 Kas: RAPOR (kapi degil) - kelime ici harf araliklari, son JPG
                import tag_kerning
                try:
                    tek['harf_aralari_px'] = tag_kerning.harf_aralari(rgb, tek['amp'].get('elemanlar'))
                except Exception as e:                    # noqa: BLE001  olcum hatasi uretimi durdurmaz (yalniz rapor)
                    tek['harf_aralari_px'] = f'olculemedi: {type(e).__name__}'
                print('HARF_ARALARI', json.dumps(tek['harf_aralari_px']), flush=True)
            del rgb
            print('AMP_KAPI', json.dumps({q: tek['amp'].get(q) for q in ('PASS', 'f', 'd', 'renk', 'f_gecti', 'd_gecti',
                                                                           'renk_gecti', 'leke_gecti', 'eslesme')}), flush=True)
    else:
        tek['g'] = {'PASS': False, 'hata': 'aile sayfasi yok'}
    tek['gecti'] = bool(sk.get('kapilar_gecti') and tek['g'].get('PASS') and (tek.get('amp') or {'PASS': True}).get('PASS')
                        and (tek.get('kirpma') or {'PASS': True}).get('PASS'))   # 5x7: kirpilan bantta tasarim yok (tek_jpg.BANT_ESIK)
    paket_kapisi(kok, tek['gecti'])                       # O1: PASS -> paket/AstroLoveArt_*.jpg; FAIL -> aday/'de kalir
    OZ = {'receipt': g['receipt'], 'cift': g['cift'], 'tek_jpg': tek, 'istenen': [renk], 'gecti': tek['gecti'],
          'normalize': {'yapildi': bool(g.get('normalize')), 'girdi': g.get('cift_girdi', g['cift']), 'cift': g['cift']}}
    kal = sorted(k for k, v in (sk.get('kapilar') or {}).items() if v is False)
    gg = tek['g']
    sat = [f"# DIJITAL TEK JPG {g['receipt']} {g['cift']}", '', '| renk | olcu | aile sayfasi | sayfa kapilari | dosya | MB | px | 4:4:4 | dpi | halka |',
           '|---|---|---|---|---|---|---|---|---|---|',
           f"| {renk} | {olcu} | {aile} | {'PASS' if sk.get('kapilar_gecti') else 'FAIL ' + str(kal)} | {tek.get('dosya', '-')} | "
           f"{gg.get('mb')} | {gg.get('boyut')} | {gg.get('ornekleme_444')} | {gg.get('dpi')} | {gg.get('halka')} |",
           *([f"5x7 kirpma bant kapisi: {'PASS' if tek['kirpma'].get('PASS') else 'FAIL'} | ust/alt {tek['kirpma'].get('ust')}/{tek['kirpma'].get('alt')} px | "
                f"bant {tek['kirpma'].get('bant')} (esik {tek['kirpma'].get('esik')})"] if tek.get('kirpma') else []),
           *([f"& kapisi: {'PASS' if tek['amp'].get('PASS') else 'FAIL'} | f IoU {tek['amp'].get('f')} (>= 0.90) | d kelime IoU "
                f"{tek['amp'].get('d')} (>= 0.85, fark kumesi <= kalinlik^2) | renk dE {tek['amp'].get('renk')} (<= 5.0) | leke "
                f"{[x and x.get('en_buyuk_kume') for x in tek['amp'].get('leke', [])]}"] if tek.get('amp') else []),
           '', f"SONUC: {'PASS' if tek['gecti'] else 'FAIL'}"]
    (paket / 'OZET.md').write_text('\n'.join(sat) + '\n')
    (paket / 'OZET.json').write_text(json.dumps(OZ, ensure_ascii=False, indent=1, default=str))
    (kok / 'inceleme' / 'OZET.md').write_text('\n'.join(sat) + '\n')
    print('\n'.join(sat), flush=True)
    return 0 if tek['gecti'] else 1


def pdf_asamasi(a, g):
    """WP PDF + tum renklerin ozeti + 11x14 kesitleri. a.cikti altinda renk/<RENK>/ ve wp/<boy>/ beklenir."""
    sd = kod_yukle(a.kod)
    if g.get('tek_olcu'):                                # Serdar 10 Eki (adim 4): CI / WP tek JPG, PDF yok
        kok = Path(a.cikti).resolve(); (kok / 'inceleme').mkdir(parents=True, exist_ok=True)
        return tek_asamasi(a, g, sd, kok)
    kok = Path(a.cikti).resolve()
    paket = kok / 'paket'; paket.mkdir(exist_ok=True)
    aday = kok / ADAY; aday.mkdir(exist_ok=True)              # O1: PDF'ler once aday/'e, paket/'e yalniz OZ['gecti'] True ise
    inc = kok / 'inceleme'; inc.mkdir(exist_ok=True)
    OZ = {'receipt': g['receipt'], 'cift': g['cift'], 'renkler': {}}
    # WP PDF
    wp = {}
    sayfalar = []
    for oran in sd.DIJITAL_ORANLAR:
        boy = sd.DIJITAL_BOY[oran]
        o = kok / 'wp' / boy
        z = json.loads((o / f'OZET_WP_{boy}.json').read_text()) if (o / f'OZET_WP_{boy}.json').exists() else None
        wp[oran] = z
        if z and (o / f'WP_{boy}.jpg').exists():
            sayfalar.append((o / f'WP_{boy}.jpg', boy))
    wk = {'durum': 'EKSIK', 'sayfa_kapilar': {o: (z or {}).get('kapilar_gecti') for o, z in wp.items()}}
    if len(sayfalar) == len(sd.DIJITAL_ORANLAR):
        pdf = sd.pdf_yap(sayfalar, aday / sd.pdf_adi(g['cift'], 'WARM_PARCHMENT'))
        wk.update({'durum': 'URETILDI', 'pdf': pdf.name, 'pdf_kapisi': sd.pdf_kapisi(pdf, sayfalar)})
        wk['kapilar_gecti'] = all(v for v in wk['sayfa_kapilar'].values())
        kesit(dict((b, j) for j, b in sayfalar)['11x14'], inc / 'KESIT_WARM_PARCHMENT_11x14.jpg',
              inc / 'ONIZLEME_WARM_PARCHMENT_11x14.jpg')
    OZ['renkler']['WARM_PARCHMENT'] = {**wk, 'kod': 'claude/wp-katman-baski-60sk0s adfb2b9 (BAKIR, wp_kilit TAMAM)',
                                       'sayfa': wp}
    for renk in RENK4:
        d = kok / 'renk' / renk
        f = d / f'OZET_{renk}.json'
        if not f.exists() and d.exists():                  # sayfa matrisi (renk x oran) parcalari
            birlestir(sd, d, renk, g['cift'])
        if not f.exists():
            OZ['renkler'][renk] = {'durum': 'EKSIK'}
            continue
        z = json.loads(f.read_text())
        OZ['renkler'][renk] = z
        if z.get('pdf') and (d / renk / z['pdf']).exists():
            (d / renk / z['pdf']).replace(aday / z['pdf'])
        j = sorted((d / renk).glob(f'*_{renk}_11x14_*.jpg'))
        if j:
            kesit(j[0], inc / f'KESIT_{renk}_11x14.jpg', inc / f'ONIZLEME_{renk}_11x14.jpg')
    # 24x36 mesaj bandi 1:1 + x8 (5 renk; Serdar 1 Eki, MB 24x36 iz kontrolu)
    for renk in ('MIDNIGHT_BLUE', 'DEEP_BLACK', 'PURE_WHITE', 'CHAMPAGNE_IVORY'):
        j = sorted((kok / 'renk' / renk / renk).glob(f'*_{renk}_2x3_24x36.jpg'))
        if j:
            mesaj_bandi_x8(j[0], inc / f'MESAJ_24x36_{renk}_1e1.jpg', inc / f'MESAJ_24x36_{renk}_x8.jpg')
    if (kok / 'wp' / '24x36' / 'WP_24x36.jpg').exists():
        mesaj_bandi_x8(kok / 'wp' / '24x36' / 'WP_24x36.jpg', inc / 'MESAJ_24x36_WARM_PARCHMENT_1e1.jpg',
                       inc / 'MESAJ_24x36_WARM_PARCHMENT_x8.jpg')
    # MB eski / yeni olcu tablosu (isimler + mesaj: genislik, yukseklik, merkez; % fark) - Serdar 1 Eki: <= %1
    tab = mb_olcu_tablosu(kok / 'eski' / 'MIDNIGHT_BLUE' / 'MIDNIGHT_BLUE', kok / 'renk' / 'MIDNIGHT_BLUE' / 'MIDNIGHT_BLUE')
    if tab:
        (inc / 'MB_OLCU.md').write_text(tab)
        print(tab, flush=True)
    # MB eski (2400 buyutme) / yeni (hedef cozunurluk) isim bandi 1:1 kesiti (Serdar 1 Eki)
    for boy in ('24x36', '16x20'):
        e = sorted((kok / 'eski' / 'MIDNIGHT_BLUE' / 'MIDNIGHT_BLUE').glob(f'*_MIDNIGHT_BLUE_*_{boy}.jpg'))
        y = sorted((kok / 'renk' / 'MIDNIGHT_BLUE' / 'MIDNIGHT_BLUE').glob(f'*_MIDNIGHT_BLUE_*_{boy}.jpg'))
        if e and y:
            mb_karsilastir(e[0], y[0], inc / f'MB_ESKI_YENI_{boy}_ISIM_BANDI.jpg')
    sat = [f"# DIJITAL {g['receipt']} {g['cift']}", '', '| renk | PDF | MB | sayfa | dpi | pdf_kapisi | sayfa kapilari |',
           '|---|---|---|---|---|---|---|']
    istenen = istenen_renkler(g.get('isler'), g.get('onceki_kosu'))
    hepsi, s2 = ozet_sonuc(OZ['renkler'], istenen)
    sat += s2
    OZ['istenen'] = sorted(istenen)
    OZ['gecti'] = hepsi
    paket_kapisi(kok, hepsi)                              # O1: PASS -> PDF'ler paket/'e; FAIL -> aday/'de kalir
    OZ['normalize'] = {'yapildi': bool(g.get('normalize')), 'girdi': g.get('cift_girdi', g['cift']), 'cift': g['cift']}
    sat += ['', f"istenen renkler: {', '.join(r for r in TUM5 if r in istenen)}", f"normalize: {'evet' if g.get('normalize') else 'hayir'}"
                + (f" ({g.get('cift_girdi')} -> {g['cift']}, isimler yer degistirdi)" if g.get('normalize') else ''),
            '', f"SONUC: {'PASS' if hepsi else 'FAIL'}"]
    (paket / 'OZET.md').write_text('\n'.join(sat) + '\n')
    (paket / 'OZET.json').write_text(json.dumps(OZ, ensure_ascii=False, indent=1, default=str))
    (inc / 'OZET.md').write_text('\n'.join(sat) + '\n')
    print('\n'.join(sat), flush=True)
    return 0 if hepsi else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--asama', required=True, choices=('renk', 'sayfa', 'wp', 'pdf'))
    ap.add_argument('--kod', required=True)
    ap.add_argument('--kod-ref', default='')
    ap.add_argument('--renk'); ap.add_argument('--boy'); ap.add_argument('--oran')
    ap.add_argument('--cikti', required=True)
    a = ap.parse_args()
    a.cikti = str(Path(a.cikti).resolve()); a.kod = str(Path(a.kod).resolve())
    g = girdi()
    os.chdir(Path(a.kod).resolve())               # siparis_dosyasi: _siparis / kisisel yollari cwd'ye gore
    f = {'renk': renk_asamasi, 'sayfa': sayfa_asamasi, 'wp': wp_asamasi, 'pdf': pdf_asamasi}[a.asama]
    sys.exit(f(a, g))


if __name__ == '__main__':
    main()
