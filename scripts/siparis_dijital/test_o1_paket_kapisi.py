#!/usr/bin/env python3
"""O1 (plan 2.1, 4 Ara 2026): surucu.py kapi FAIL'de paket/'te musteri dosyasi (AstroLoveArt_*) birakmaz.

GERCEK surucu.tek_asamasi ve surucu.pdf_asamasi kosar; yalniz agir / dis bagimliliklar (tek_jpg uretim + kapi g, amp_eski,
pilot12, siparis_dosyasi) sahte. Bilinen FAIL: kapi g, 5x7 kirpma, & kapisi, sayfa kapilari, aile sayfasi yok, kapi g istisnasi,
PDF yolu sayfa kapisi / pdf kapisi / eksik renk. Bilinen PASS: tek JPG 1 dosya, PDF yolu PDF'ler paket/'te.
Merkez ara kurali: paket/OZET.json 'gecti' alani ve paket/OZET.md yerinde. AG YOK (soket kapali). Uydurma isim + 900000000N receipt.
Kullanim: python3 scripts/siparis_dijital/test_o1_paket_kapisi.py -> SONUC n/n PASS (cikis 1 = FAIL)."""
import base64, json, os, socket, sys, tempfile, types, urllib.request
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError('gercek ag acilmaya calisildi')


socket.socket = _ag_yok
socket.create_connection = _ag_yok
urllib.request.urlopen = _ag_yok

from PIL import Image  # noqa: E402

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
import surucu  # noqa: E402

ADAY = getattr(surucu, 'ADAY', 'aday')                 # mutasyon denemesi (eski surucu): ad yoksa davranis testi yine kosar

sonuc = []


def k(ad, kosul, ayr=''):
    sonuc.append(bool(kosul))
    print(('PASS ' if kosul else 'FAIL ') + ad + ('' if kosul else f'  [{ayr}]'), flush=True)


def jpg(yol, w=120, h=168):
    yol.parent.mkdir(parents=True, exist_ok=True)
    Image.new('RGB', (w, h), (20, 30, 60)).save(yol, 'JPEG', quality=90)


def girdi(mesaj='Forever Yours', isler='wp:16x20', tek_olcu='8x10', receipt='9000000001'):
    g = {'receipt': receipt, 'cift': 'CANCER_LIBRA', 'isim1': 'TESTA', 'isim2': 'TESTB',
         'mesaj_b64': base64.b64encode(mesaj.encode()).decode(), 'isler': isler, 'tek_olcu': tek_olcu}
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
        json.dump({'inputs': g}, f)
    os.environ['SIPARIS_GIRDI_JSON'] = f.name
    return surucu.girdi()


def sahte_tek_jpg(g_pass=True, kirpma=None, g_istisna=False):
    m = types.ModuleType('tek_jpg')
    m.OLCU = {'8x10': ('16x20', 8, 10), '5x7': ('A2', 5, 7)}

    def uret(sayfa, olcu, cikti, cj, renk=None):
        jpg(Path(cikti), w=96, h=134)                      # gercek tek_jpg.uret gibi: hedef yola yazar; aile sayfasindan (120) KUCUK (inceleme PR114 b1)
        return None, None, {'kirpma': kirpma}

    def kapi_g(cikti, olcu, P, bg):
        if g_istisna:
            raise RuntimeError('kapi g olculemedi (sahte)')
        return {'PASS': g_pass, 'mb': 1.0, 'boyut': [120, 168], 'ornekleme_444': True, 'dpi': 300, 'halka': 0}
    m.uret, m.kapi_g = uret, kapi_g
    sys.modules['tek_jpg'] = m


AMP_CAGRI = []                                            # sahte kapi_amp cagrilarinin kaynak_W'si (10 Ara, oncelik 1)


def sahte_amp(amp_pass):
    a = types.ModuleType('amp_eski')
    a.kapi_amp = lambda rgb, mesaj, ciz, font, w, y_bant=None, kesit=None, kaynak_W=None: AMP_CAGRI.append(kaynak_W) or {
        'PASS': amp_pass, 'f': 0.95, 'd': 0.9, 'renk': 1.0, 'f_gecti': amp_pass, 'd_gecti': True, 'renk_gecti': True,
        'leke_gecti': True, 'eslesme': True, 'leke': []}
    p = types.ModuleType('pilot12')
    p.ciz_cap = lambda *x, **y: None
    p.FONT_DIR, p.TAG_FONT, p.TAG_W = Path('/yok'), 'yok.ttf', 100
    sys.modules['amp_eski'], sys.modules['pilot12'] = a, p


def tek_kur(kok, aile, wp_gecti=True, sayfa_var=True):
    o = kok / 'wp' / aile; o.mkdir(parents=True)
    if sayfa_var:
        jpg(o / f'WP_{aile}.jpg')
    (o / f'OZET_WP_{aile}.json').write_text(json.dumps({'durum': 'URETILDI', 'kapilar_gecti': wp_gecti, 'kapilar': {'a': wp_gecti}}))


def astro(klasor):
    return sorted(f.name for f in klasor.glob('*') if f.is_file() and f.name.startswith('AstroLoveArt_')) if klasor.exists() else []


def ozet(kok):
    f = kok / 'paket' / 'OZET.json'
    return json.loads(f.read_text()) if f.exists() else None


def tek_dene(ad, gecer, mesaj='Forever Yours', tek_olcu='8x10', wp_gecti=True, sayfa_var=True, amp_pass=True, beklenen_neden=(),
             **sahte):
    kok = Path(tempfile.mkdtemp(prefix='o1_tek_'))
    (kok / 'inceleme').mkdir()
    sahte_tek_jpg(**sahte)
    tek_kur(kok, sys.modules['tek_jpg'].OLCU[tek_olcu][0], wp_gecti, sayfa_var)
    sahte_amp(amp_pass)
    os.environ.pop('TAG_KERNING', None)
    sd = types.SimpleNamespace(kisisel_hazirla=lambda: None)
    g = girdi(mesaj=mesaj, tek_olcu=tek_olcu)
    try:
        rc = surucu.tek_asamasi(types.SimpleNamespace(), g, sd, kok)
    except RuntimeError as e:
        rc = f'istisna: {e}'
    p, z = astro(kok / 'paket'), ozet(kok)
    if isinstance(rc, int):                               # bilinen FAIL dogru nedenle mi (yalniz beklenen kapi dusmeli)
        t = (z or {}).get('tek_jpg') or {}
        neden = {'g': not t.get('g', {}).get('PASS'), 'kirpma': not (t.get('kirpma') or {'PASS': True}).get('PASS'),
                 'amp': not (t.get('amp') or {'PASS': True}).get('PASS'),
                 'sayfa': not (t.get('sayfa_kapilari') or {}).get('kapilar_gecti')}
        k(f'tek {ad}: dusen kapilar {sorted(x for x, v in neden.items() if v)}', sorted(x for x, v in neden.items() if v) == sorted(
            beklenen_neden), (neden, beklenen_neden))
    if gecer:
        k(f'tek {ad}: rc 0, paket/ 1 AstroLoveArt_*', rc == 0 and len(p) == 1, (rc, p))
        k(f'tek {ad}: OZET.json gecti=true, dosya adi ayni', z and z['gecti'] is True and z['tek_jpg']['dosya'] == (p[0] if p else None), z and z.get('gecti'))
        k(f'tek {ad}: aday/ bos', astro(kok / ADAY) == [], astro(kok / ADAY))
    else:
        k(f'tek {ad}: paket/ AstroLoveArt_* = 0', p == [], p)
        k(f'tek {ad}: rc != 0', rc != 0, rc)
        if isinstance(rc, int):
            k(f'tek {ad}: OZET.json gecti=false (Merkez alani)', z is not None and z['gecti'] is False, z and z.get('gecti'))
            k(f'tek {ad}: OZET.md paket/te', (kok / 'paket' / 'OZET.md').exists())
    return kok


def tek_testleri():
    tek_dene('PASS', True)
    tek_dene('PASS 5x7 (kirpma PASS)', True, tek_olcu='5x7', kirpma={'PASS': True, 'ust': 3, 'alt': 3, 'bant': 0, 'esik': 1})
    AMP_CAGRI.clear()
    tek_dene('PASS & ile', True, mesaj='You & Me')
    k('tek & kapisi kaynak_W = aile sayfasi genisligi (120)', AMP_CAGRI == [120], AMP_CAGRI)
    tek_dene('kapi g FAIL', False, g_pass=False, beklenen_neden=['g'])
    tek_dene('5x7 kirpma FAIL', False, tek_olcu='5x7', kirpma={'PASS': False, 'ust': 3, 'alt': 3, 'bant': 9, 'esik': 1},
             beklenen_neden=['kirpma'])
    tek_dene('& kapisi FAIL', False, mesaj='You & Me', amp_pass=False, beklenen_neden=['amp'])
    tek_dene('sayfa kapilari FAIL', False, wp_gecti=False, beklenen_neden=['sayfa'])
    tek_dene('aile sayfasi yok', False, sayfa_var=False, beklenen_neden=['g'])
    kok = tek_dene('kapi g istisnasi (sonuc yok)', False, g_istisna=True)
    k('tek kapi g istisnasi: OZET.json yazilmadi (kapi sonucu yok)', ozet(kok) is None)


# ---------------------------------------------------------------- PDF yolu
ORANLAR = ('4x5', '3x4', '2x3', '11x14', 'a_series')
BOY = {'4x5': '16x20', '3x4': '18x24', '2x3': '24x36', '11x14': '11x14', 'a_series': 'A2'}


def sahte_sd(pdf_gecti=True):
    sd = types.SimpleNamespace(DIJITAL_ORANLAR=ORANLAR, DIJITAL_BOY=BOY)

    def pdf_yap(sayfalar, hedef):
        Path(hedef).write_bytes(b'%PDF-1.4 sahte'); return Path(hedef)
    sd.pdf_yap = pdf_yap
    sd.pdf_adi = lambda cift, renk: 'AstroLoveArt_Cancer_Libra_' + '_'.join(w.capitalize() for w in renk.split('_')) + '.pdf'
    sd.pdf_kapisi = lambda pdf, sayfalar: {'gecti': pdf_gecti, 'MB': 1, 'sayfa_sayisi': 5, 'sayfalar': [{'dpi': [300]}]}
    return sd


def renk_kur(kok, renk, sayfa_gecti=True, pdf_gecti=True):
    d = kok / 'renk' / renk; (d / renk).mkdir(parents=True)
    ad = 'AstroLoveArt_Cancer_Libra_' + '_'.join(w.capitalize() for w in renk.split('_')) + '.pdf'
    (d / renk / ad).write_bytes(b'%PDF-1.4 sahte')
    sk = {o: {'kapilar_gecti': True} for o in ORANLAR}
    sk['2x3'] = {'kapilar_gecti': sayfa_gecti}
    (d / f'OZET_{renk}.json').write_text(json.dumps({'pdf': ad, 'sayfa_kapilar': sk, 'pdf_kapisi': {
        'gecti': pdf_gecti, 'MB': 1, 'sayfa_sayisi': 5, 'sayfalar': [{'dpi': [300]}]}}))


def wp_kur(kok, eksik=False):
    for o in ORANLAR:
        b = BOY[o]
        if eksik and o == '2x3':
            continue
        jpg(kok / 'wp' / b / f'WP_{b}.jpg')
        (kok / 'wp' / b / f'OZET_WP_{b}.json').write_text(json.dumps({'kapilar_gecti': True}))


def pdf_dene(ad, gecer, isler, kur, beklenen_n=1, pdf_gecti=True):
    kok = Path(tempfile.mkdtemp(prefix='o1_pdf_'))
    kur(kok)
    surucu.kod_yukle = lambda kod: sahte_sd(pdf_gecti)
    g = girdi(isler=isler, tek_olcu='')
    rc = surucu.pdf_asamasi(types.SimpleNamespace(kod=str(kok), cikti=str(kok)), g)
    p, z = astro(kok / 'paket'), ozet(kok)
    if gecer:
        k(f'pdf {ad}: rc 0, paket/ {beklenen_n} PDF', rc == 0 and len(p) == beklenen_n, (rc, p))
        k(f'pdf {ad}: OZET.json gecti=true', z and z['gecti'] is True)
    else:
        k(f'pdf {ad}: paket/ AstroLoveArt_* = 0', p == [], p)
        k(f'pdf {ad}: rc != 0', rc != 0, rc)
        k(f'pdf {ad}: OZET.json gecti=false (Merkez alani), OZET.md var', z is not None and z['gecti'] is False
          and (kok / 'paket' / 'OZET.md').exists())
        k(f'pdf {ad}: PDF aday/de (silinmedi)', len(astro(kok / ADAY)) >= 1, astro(kok / ADAY))


def pdf_testleri():
    pdf_dene('MB PASS', True, 'renk:MIDNIGHT_BLUE', lambda kk: renk_kur(kk, 'MIDNIGHT_BLUE'))
    pdf_dene('MB sayfa kapisi FAIL', False, 'renk:MIDNIGHT_BLUE', lambda kk: renk_kur(kk, 'MIDNIGHT_BLUE', sayfa_gecti=False))
    pdf_dene('MB pdf kapisi FAIL', False, 'renk:MIDNIGHT_BLUE', lambda kk: renk_kur(kk, 'MIDNIGHT_BLUE', pdf_gecti=False))
    pdf_dene('iki renk, biri FAIL', False, 'renk:MIDNIGHT_BLUE,renk:DEEP_BLACK',
             lambda kk: (renk_kur(kk, 'MIDNIGHT_BLUE'), renk_kur(kk, 'DEEP_BLACK', sayfa_gecti=False)))
    pdf_dene('istenen renk eksik (DB yok)', False, 'renk:MIDNIGHT_BLUE,renk:DEEP_BLACK', lambda kk: renk_kur(kk, 'MIDNIGHT_BLUE'))
    pdf_dene('WP PASS', True, 'wp:16x20', lambda kk: wp_kur(kk))
    pdf_dene('WP pdf kapisi FAIL', False, 'wp:16x20', lambda kk: wp_kur(kk), pdf_gecti=False)
    pdf_dene('WP sayfa eksik', False, 'wp:16x20', lambda kk: (wp_kur(kk, eksik=True), renk_kur(kk, 'MIDNIGHT_BLUE')))


def paket_kapisi_testleri():
    if not hasattr(surucu, 'paket_kapisi'):
        k('surucu.paket_kapisi var', False, 'yok'); return
    kok = Path(tempfile.mkdtemp(prefix='o1_pk_'))
    (kok / 'paket').mkdir(); (kok / 'paket' / 'AstroLoveArt_X.pdf').write_bytes(b'x')
    (kok / 'paket' / 'AstroLove_eski.pdf').write_bytes(b'x'); (kok / 'paket' / 'OZET.json').write_text('{}')
    for deger in (False, None, 1, 'true'):
        k(f'paket_kapisi({deger!r}): paket/ OZET.* disinda bos', surucu.paket_kapisi(kok, deger) == [], deger)
    k('paket_kapisi FAIL: OZET.json yerinde', (kok / 'paket' / 'OZET.json').exists())
    k('paket_kapisi(True): aday/ -> paket/', surucu.paket_kapisi(kok, True) == ['AstroLoveArt_X.pdf', 'AstroLove_eski.pdf'])


def main():
    tek_testleri()
    pdf_testleri()
    paket_kapisi_testleri()
    n, t = sum(sonuc), len(sonuc)
    print(f'SONUC {n}/{t} PASS', flush=True)
    sys.exit(0 if n == t and t > 0 else 1)


if __name__ == '__main__':
    main()
