# siparis_cam_std.py kapi testleri: her kapi icin bilinen PASS + bilinen FAIL. Ag yok, Etsy/Printify/fal yok.
# Calistirma: python -I test_siparis_cam_std.py
import os, sys, json, hashlib, socket
sys.stdout.reconfigure(encoding='utf-8')  # Windows cp1252 konsolunda Turkce harf
socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('ag kapali'))   # test agi kapali (CLAUDE.md TEST AGI)
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import siparis_cam_std as S

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.environ.get('CAM_D1_REF') or os.path.join(S.KOK, 'cam_varlik', 'D1_kazima_SB_1425x2250.png')        # onayli D1 (EMILY/JAMES, CANCER_LIBRA); depoda (bulgu 6)
MSG = 'It Began With a Kiss in the Rain'
G = {'Name Under Cancer': 'Emily', 'Name Under Libra': 'James', 'Your message': MSG}   # poster kutulari (Serdar 10 Ara, madde 43/44); sol = CANCER
SONUC = []

def beklenen_fail(ad, f, kod):
    try:
        f()
    except S.Kapi as e:
        ok = str(e).startswith(kod)
        SONUC.append((ad, 'PASS' if ok else 'HATA', str(e)))
        return
    except Exception as e:                       # #123 inceleme D1: Kapi disi istisna (cokme) PASS sayilmaz, test durmaz
        SONUC.append((ad, 'HATA', f'Kapi beklenirken {type(e).__name__}: {e}'))
        return
    SONUC.append((ad, 'HATA', 'FAIL beklenirken gecti'))

def guvenli(ad, f):
    """Korumasiz cagri (render, dosya okuma): istisna -> HATA kaydi, test surer; deger None doner (sonraki karsilastirma da HATA verir)."""
    try:
        return f()
    except Exception as e:
        SONUC.append((ad, 'HATA', f'beklenmeyen {type(e).__name__}: {e}'))
        return None

def kaydet(ad, f, d=lambda: ''):
    """Kosul hesaplanirken istisna -> HATA (bir onceki adim None dondurduyse de)."""
    try:
        SONUC.append((ad, 'PASS' if f() else 'HATA', d()))
    except Exception as e:
        SONUC.append((ad, 'HATA', f'beklenmeyen {type(e).__name__}: {e}'))

def beklenen_pass(ad, f, kontrol=lambda r: True):
    try:
        r = f()
        SONUC.append((ad, 'PASS' if kontrol(r) else 'HATA', ''))
    except Exception as e:
        SONUC.append((ad, 'HATA', f'PASS beklenirken {e!r}'))

# ---- G1 cift, G2 alan eslesmesi (isim <-> burc), ters sira
beklenen_pass('G1 gecerli cift', lambda: S.kapilar('cam', 'CANCER_LIBRA', G), lambda r: (r['isim1'], r['isim2']) == ('EMILY', 'JAMES'))
beklenen_fail('G1 bilinmeyen burc', lambda: S.kapilar('cam', 'CANCER_LIBR', G), 'G1')
beklenen_fail('G1 tek burc', lambda: S.kapilar('cam', 'CANCER', G), 'G1')
beklenen_pass('G2 ters sira: ilan LIBRA_CANCER, sol isim yine alfabetik ilk burca (CANCER) gider',
              lambda: S.kapilar('cam', 'LIBRA_CANCER', G),
              lambda r: (r['burc1'], r['burc2'], r['isim1'], r['isim2']) == ('CANCER', 'LIBRA', 'EMILY', 'JAMES'))
beklenen_pass('G2 etiket buyuk/kucuk harf ve bosluk farki kabul', lambda: S.kapilar('cam', 'CANCER_LIBRA', {' name  under CANCER ': 'Emily', 'NAME UNDER libra': 'James', 'your  MESSAGE': 'Hi'}),
              lambda r: (r['isim1'], r['isim2'], r['varsayilan_mesaj']) == ('EMILY', 'JAMES', False))
# Serdar 10 Ara (madde 43/44): etiket ilana ozel "Name Under <Burc>"; ayni burcta (Left) / (Right); uc kutu zorunlu
beklenen_pass('G2 etiket burc adiyla eslenir: ilan LIBRA_CANCER, etiketler ters sirada gelse de Cancer ismi isim1',
              lambda: S.kapilar('cam', 'LIBRA_CANCER', {'Name Under Libra': 'James', 'Your message': MSG, 'Name Under Cancer': 'Emily'}),
              lambda r: (r['burc1'], r['isim1'], r['isim2']) == ('CANCER', 'EMILY', 'JAMES'))
beklenen_fail('G2 eski etiket (Left name / Right name) artik tanimsiz', lambda: S.kapilar('cam', 'CANCER_LIBRA', {'Left ' + 'name': 'A', 'Right name': 'B', 'Your message': 'x'}), 'G2 tanimsiz')
beklenen_fail('G2 eski etiket (Short message) artik tanimsiz', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Short ' + 'message': 'x'})), 'G2 tanimsiz')
beklenen_fail('G2 eski etiket (Name on the left) artik tanimsiz', lambda: S.kapilar('cam', 'LEO_LEO', {'Name on the left': 'A', 'Name on the right': 'B', 'Your message': 'x'}), 'G2 tanimsiz')
beklenen_fail('G2 baska burcun etiketi (CANCER_LIBRA ilaninda Name Under Leo)', lambda: S.kapilar('cam', 'CANCER_LIBRA', {'Name Under Leo': 'A', 'Name Under Libra': 'B', 'Your message': 'x'}), 'G2 tanimsiz')
beklenen_fail('G2 ayni burcta eksiz Name Under Leo belirsiz -> tanimsiz', lambda: S.kapilar('cam', 'LEO_LEO', {'Name Under Leo': 'A', 'Name Under Leo (Right)': 'B', 'Your message': 'x'}), 'G2 tanimsiz')
beklenen_fail('G2 ayni alan iki kez (Name Under Cancer / name under cancer)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'name under cancer': 'X'})), 'G2 ayni alan')
beklenen_fail('G2 tanimsiz alan', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, Foo='x')), 'G2')
beklenen_pass('G2 ayni burc cifti (Left) / (Right)',
              lambda: S.kapilar('standee', 'LEO_LEO', {'Name Under Leo (Left)': 'Ava', 'Name Under Leo (Right)': 'Noah', 'Your message': 'Hi'}),
              lambda r: (r['isim1'], r['isim2'], r['varsayilan_mesaj']) == ('AVA', 'NOAH', False))
beklenen_fail('G2 sag isim alani eksik', lambda: S.kapilar('cam', 'LEO_LEO', {'Name Under Leo (Left)': 'A', 'Your message': 'x'}), 'G2 alan eksik')
beklenen_fail('G2 sol isim alani eksik', lambda: S.kapilar('cam', 'CANCER_LIBRA', {'Name Under Libra': 'B', 'Your message': 'x'}), 'G2 alan eksik')
beklenen_fail('G2 mesaj alani eksik (mesaj kutusu zorunlu)', lambda: S.kapilar('cam', 'CANCER_LIBRA', {'Name Under Cancer': 'A', 'Name Under Libra': 'B'}), 'G2 alan eksik')
beklenen_fail('G2 mesaj bos (mesaj kutusu zorunlu)', lambda: S.kapilar('standee', 'LEO_LEO', {'Name Under Leo (Left)': 'Ava', 'Name Under Leo (Right)': 'Noah', 'Your message': '  '}), 'G2 mesaj bos')
# ---- G3 karakter siniri
beklenen_pass('G3 isim 11', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'MAXIMILIANO'})))
beklenen_fail('G3 isim 12', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'MAXIMILIANOS'})), 'G3')
beklenen_fail('G3 bos isim', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': '  '})), 'G3')
beklenen_pass('G3 cam mesaj 32', lambda: S.kapilar('cam', 'CANCER_LIBRA', G))
beklenen_pass('G3 cam mesaj 35 (Serdar 10 Ara: poster kutusu)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'Forever and Always, My Dearest Love'})),
              lambda r: len(r['mesaj']) == 35)
beklenen_fail('G3 cam mesaj 36', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'x' * 36})), 'G3')
beklenen_pass('G3 standee mesaj 35', lambda: S.kapilar('standee', 'CANCER_LIBRA', dict(G, **{'Your message': 'Forever and Always, My Dearest Love'})))
beklenen_fail('G3 standee mesaj 36', lambda: S.kapilar('standee', 'CANCER_LIBRA', dict(G, **{'Your message': 'x' * 36})), 'G3')
# ---- G4 harf kumesi
beklenen_pass('G4 harf: apostrof/tire/bosluk', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': "Mary-Ann"})))
beklenen_fail('G4 isimde emoji', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'AB\U0001F600'})), 'G4')
beklenen_fail('G4 isimde Kiril', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'Анна'})), 'G4')
beklenen_fail('G4 mesajda emoji', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'Love \U0001F496'})), 'G4')
beklenen_fail('G5 mesaj en genis harflerle tasar (32 x W)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'W' * 32})), 'G5')
# ---- 10 Ara bagimsiz inceleme bulgulari 7-9: anlamsiz isim, gorunmez karakter, Turkce buyuk harf
beklenen_fail('G3 isim yalniz nokta', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': '.'})), 'G3')
beklenen_fail('G3 isim yalniz tire', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': '-'})), 'G3')
beklenen_fail('G3 isim yalniz rakam', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': '12'})), 'G3')
beklenen_pass('G3 isim harf + rakam (ANN2)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'Ann2'})), lambda r: r['isim1'] == 'ANN2')
beklenen_fail('G3 isim tire ile baslar', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': '-ANN'})), 'G3')
beklenen_fail('G4 isimde izinsiz isaret', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'ANN#1'})), 'G4')
beklenen_pass('G3 isim J.R. (nokta icinde)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'J.R.'})), lambda r: r['isim1'] == 'J.R.')
beklenen_fail('G3 isim yalniz U+200B', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': '\u200b'})), 'G3')
beklenen_pass('G3 isim icinde U+200B silinir', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'Em\u200bily'})), lambda r: r['isim1'] == 'EMILY')
# #123 2. tur ORTA-1: mesaj zorunlu; temizlik sonrasi bos kalan mesaj varsayilan tagline'a dusmez, G2 FAIL
beklenen_fail('G2 mesaj yalniz U+200B -> bos, FAIL (varsayilan yok)', lambda: S.kapilar('standee', 'CANCER_LIBRA', dict(G, **{'Your message': '\u200b'})), 'G2 mesaj bos')
beklenen_fail('G2 mesaj yalniz U+0301 (tabansiz birlestirici) -> bos, FAIL', lambda: S.kapilar('standee', 'CANCER_LIBRA', dict(G, **{'Your message': '\u0301'})), 'G2 mesaj bos')
beklenen_fail('G2 mesaj yalniz U+FEFF -> bos, FAIL', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': '\ufeff'})), 'G2 mesaj bos')
beklenen_fail('G2 mesaj yalniz U+200D -> bos, FAIL', lambda: S.kapilar('cam', 'LEO_LEO', {'Name Under Leo (Left)': 'Ava', 'Name Under Leo (Right)': 'Noah', 'Your message': '\u200d'}), 'G2 mesaj bos')
beklenen_pass('G3 mesaj basinda U+0301 U+0308 -> isaretler atilir, metin kalir', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': '\u0301\u0308 Hi'})),
              lambda r: r['mesaj'] == 'Hi' and r['varsayilan_mesaj'] is False)
beklenen_pass('G3 mesaj Cafe + U+0301 (tabanli) -> NFC Caf\u00e9, dokunulmaz', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'Cafe\u0301'})),
              lambda r: r['mesaj'] == 'Caf\u00e9')
beklenen_fail('G2 mesaj U+200B + U+FEFF + bosluk -> bos, FAIL', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': ' \u200b\ufeff '})), 'G2 mesaj bos')
beklenen_pass('G3 mesaj icinde U+200B silinir, metin kalir (varsayilan degil)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'H\u200bi'})),
              lambda r: r['mesaj'] == 'Hi' and r['varsayilan_mesaj'] is False)
beklenen_fail('G4 murekkepsiz metin yaz() cokmez, Kapi verir', lambda: S.yaz('\u200b', S.FONT_MESAJ, 400, 100), 'G4')
beklenen_pass('G3 Turkce: sirin -> ŞİRİN', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'şirin'})), lambda r: r['isim1'] == 'ŞİRİN')
beklenen_pass('G3 Turkce: Işıl -> IŞIL', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'Işıl'})), lambda r: r['isim1'] == 'IŞIL')
beklenen_pass('G3 Turkce harf yoksa i -> I (emily -> EMILY)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'emily'})), lambda r: r['isim1'] == 'EMILY')
beklenen_fail('G3 mesaj metin degil', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 5})), 'G3')
# ---- #123 inceleme D3: "en kucuk punto 296" genel degil; olculen gercek alt sinir kodun TAG_ALT_SINIR'i (200 punto, 372'nin 0,538'i).
# 24 W + 11 i (35 karakter) 200 puntoda gecer; 25 W + 10 i 200 puntoda da tasar -> G5 FAIL (fail-closed). Inceleme ornegi 268.
beklenen_pass('D3 alt sinir: 24 W + 11 i -> 200 punto (TAG_ALT_SINIR) ile gecer', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'W' * 24 + 'i' * 11})),
              lambda r: r['mesaj_punto'] == S.TAG_ALT_SINIR == 200)
beklenen_fail('D3 alt sinirda da tasan 25 W + 10 i -> G5', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'W' * 25 + 'i' * 10})), 'G5')
beklenen_pass('D3 inceleme ornegi HAPPY ANNIVERSARY TO MY WONDERFUL W -> 268 punto', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'HAPPY ANNIVERSARY TO MY WONDERFUL W'})),
              lambda r: r['mesaj_punto'] == 268)
# ---- #123 inceleme D5: ß -> SS (str.upper), sinir buyuk harf SONRASI sayilir
beklenen_pass('D5 isim Weiß -> WEISS', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'Weiß'})), lambda r: r['isim1'] == 'WEISS')
beklenen_pass('D5 9 harflik ß li isim buyuk harfte 10 -> gecer', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'Großmannx'})),
              lambda r: r['isim1'] == 'GROSSMANNX' and len(r['isim1']) == 10)
beklenen_fail('D5 11 harflik ß li isim buyuk harfte 12 -> G3 FAIL (sessiz kisaltma yok)',
              lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'Großmannxyz'})), 'G3 isim 1 12 karakter')
beklenen_pass('D5 mesajda ß dokunulmaz (mesaj buyuk harfe cevrilmez)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'Liebe für immer, Straße'})),
              lambda r: r['mesaj'] == 'Liebe für immer, Straße')
# ---- #123 inceleme D6: satir sonu sessizce bosluga cevrilmez; isim ve mesajda G4 FAIL
for _ss, _ad in (('\n', 'LF'), ('\r\n', 'CRLF'), ('\r', 'CR'), ('\u2028', 'U+2028'), ('\x85', 'NEL'), ('\x0b', 'VT')):
    beklenen_fail(f'D6 mesajda satir sonu {_ad} -> G4', lambda _ss=_ss: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'Two Hearts' + _ss + 'One Home'})),
                  'G4 mesaj satir sonu')
beklenen_fail('D6 isimde satir sonu -> G4', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'Emily\nRose'})), 'G4 isim 1 satir sonu')
beklenen_fail('D6 mesaj sonunda satir sonu -> G4 (kirpilip gecmez)', lambda: S.kapilar('standee', 'CANCER_LIBRA', dict(G, **{'Your message': 'Two Hearts\n'})),
              'G4 mesaj satir sonu')
beklenen_pass('D6 sekme ve cift bosluk tek bosluga iner (satir sonu degil)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'Two\tHearts  One'})),
              lambda r: r['mesaj'] == 'Two Hearts One')
# ---- G0 receipt (bulgu 5): zorunlu, yalniz rakam, dispatch receipt'i ile ayni
import tempfile
_t = tempfile.mkdtemp()
_g = {'urun': 'cam', 'ilan_cift': 'CANCER_LIBRA', 'alanlar': G}
beklenen_fail('G0 receipt yok', lambda: S.calistir(dict(_g), _t), 'G0')
beklenen_fail('G0 receipt rakam degil', lambda: S.calistir(dict(_g, receipt='TEST'), _t), 'G0')
beklenen_fail('G0 receipt dispatch ile ayni degil', lambda: S.calistir(dict(_g, receipt='9000000123'), _t, '9000000124'), 'G0')

# ---- G5 sigma: en genis isim cifti kuculur ama kapidan gecer; olcek < 1
r = guvenli('G5 en genis 11+11 (kapilar)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Name Under Cancer': 'W' * 11, 'Name Under Libra': 'M' * 11})))
kaydet('G5 en genis 11+11 harf kuculur, kapidan gecer', lambda: r['isim_olcek'] < 1, lambda: f"olcek {r['isim_olcek']} buyuk harf {r['isim_buyuk_harf_mm']} mm")
r = guvenli('G5 EMILY/JAMES (kapilar)', lambda: S.kapilar('cam', 'CANCER_LIBRA', G))
kaydet('G5 EMILY/JAMES kuculmez', lambda: r['isim_olcek'] == 1.0 and r['mesaj_kucultme'] == 1.0)

# ---- C kapilari (cikti dosyasi) ve cam render: bilinen PASS (onayli D1) + bilinen FAIL
ref = guvenli('R0 onayli D1 referansi okunur', lambda: np.asarray(Image.open(REF).convert('L')) < 128)
def render(alan, cift='CANCER_LIBRA'):
    rr = S.kapilar('cam', cift, alan)
    return S.cam_maske(S.poster_maskesi(rr['burc1'], rr['burc2'], rr['isim1'], rr['isim2'], rr['mesaj']))
def bant_f(a, b):
    out = {}
    for n, (y0, y1) in dict(ust=(0, 1350), burc=(1350, 1620), isim=(1620, 1720), mesaj=(1880, 2060)).items():
        out[n] = S.tolerans_f(a[y0:y1], b[y0:y1])
    return out
ESIK = dict(ust=0.97, burc=0.93, isim=0.80, mesaj=0.85)        # bilinen PASS olcumu: 0,993 / 0,971 / 0,852 / 0,923 (9 Ara)
def bant_gec(f): return all(f[k] >= ESIK[k] for k in ESIK)

def _js(f): return json.dumps({k: round(v, 3) for k, v in f.items()}) if f else ''
m_ok = guvenli('R1 render (bilinen PASS)', lambda: render(G))
f_ok = guvenli('R1 bant olcumu', lambda: bant_f(m_ok, ref))
kaydet('R1 cam render onayli D1 ile ayni (bilinen PASS)', lambda: bant_gec(f_ok), lambda: _js(f_ok))
m_swap = guvenli('R2 render', lambda: render(dict(G, **{'Name Under Cancer': 'James', 'Name Under Libra': 'Emily'})))
f_sw = guvenli('R2 bant olcumu', lambda: bant_f(m_swap, ref))
kaydet('R2 isimler yer degistirmis (bilinen FAIL)', lambda: not bant_gec(f_sw), lambda: _js(f_sw))
m_msg = guvenli('R3 render', lambda: render(dict(G, **{'Your message': 'Two Hearts, One Home'})))
f_m = guvenli('R3 bant olcumu', lambda: bant_f(m_msg, ref))
kaydet('R3 baska mesaj (bilinen FAIL)', lambda: not bant_gec(f_m), lambda: _js(f_m))
# ters sira ayni dosyayi verir (isim <-> burc eslesmesi): LIBRA_CANCER girdisi == CANCER_LIBRA girdisi, bayt bayt
m_ters = guvenli('R4 render', lambda: render(G, 'LIBRA_CANCER'))
kaydet('R4 ters sira ayni maske', lambda: m_ok is not None and np.array_equal(m_ters, m_ok))
kaydet('R5 caprazlanmis isim ayni degil (bilinen FAIL)', lambda: m_ok is not None and m_swap is not None and not np.array_equal(m_swap, m_ok))
# tam siparis yolu (bilinen PASS): receipt eslesir, C4 dosya kapisi, CAM_ dosyasi yazilir
_t2 = tempfile.mkdtemp()
beklenen_pass('C4 tam yol: CAM_9000000123.png yazilir, dosya maskeyle ayni',
              lambda: S.calistir(dict(_g, receipt='9000000123'), _t2, '9000000123'),
              lambda r: r[0] == 0 and os.path.exists(os.path.join(_t2, 'CAM_9000000123.png')) and not os.path.exists(os.path.join(_t2, '_aday_CAM_9000000123.png')))
_y = os.path.join(_t2, 'CAM_9000000123.png'); _a = guvenli('C4 CAM_ dosyasi okunur', lambda: np.array(Image.open(_y)))
# C4 siparis yolunda cagrilir: bozuk yazan cam_png -> Kapi C4, CAM_ dosyasi yazilmaz (bilinen FAIL)
_eski_png = S.cam_png
def _bozuk_png(maske, yol):
    _eski_png(maske, yol); b_ = np.array(Image.open(yol)); b_[5, 5, 3] = 77; Image.fromarray(b_, 'RGBA').save(yol, dpi=(300, 300))
S.cam_png = _bozuk_png
_t3 = tempfile.mkdtemp()
beklenen_fail('C4 siparis yolunda bozuk dosya -> Kapi C4', lambda: S.calistir(dict(_g, receipt='9000000125'), _t3, '9000000125'), 'C4')
S.cam_png = _eski_png
SONUC.append(('C4 bozuk dosyada CAM_ yazilmaz', 'PASS' if not os.path.exists(os.path.join(_t3, 'CAM_9000000125.png')) else 'HATA', str(os.listdir(_t3))))
def _boz_kaydet(ad, degistir, dpi=(300, 300)):
    def f():
        b_ = _a.copy(); degistir(b_); Image.fromarray(b_, 'RGBA').save(os.path.join(_t2, ad), dpi=dpi)
    guvenli(f'C4 {ad} hazirligi', f)
_boz_kaydet('x1.png', lambda b_: b_.__setitem__((100, 100, 3), 128))
beklenen_fail('C4 alfa ikili degil (bilinen FAIL)', lambda: S.cam_dosya_kapisi(os.path.join(_t2, 'x1.png'), _a[..., 3] == 255), 'C4')
_boz_kaydet('x2.png', lambda b_: b_.__setitem__((_a[..., 3] == 255, 0), 200))
beklenen_fail('C4 RGB sifir degil (bilinen FAIL)', lambda: S.cam_dosya_kapisi(os.path.join(_t2, 'x2.png'), _a[..., 3] == 255), 'C4')
_boz_kaydet('x3.png', lambda b_: None, dpi=(72, 72))
beklenen_fail('C4 dpi 72 (bilinen FAIL)', lambda: S.cam_dosya_kapisi(os.path.join(_t2, 'x3.png'), _a[..., 3] == 255), 'C4')
def _m_boz():
    m_ = (_a[..., 3] == 255).copy(); m_[1700, 700] = ~m_[1700, 700]; return m_
beklenen_fail('C4 dosya maskeden 1 px farkli (bilinen FAIL)', lambda: S.cam_dosya_kapisi(_y, _m_boz()), 'C4')
# C kapilari
beklenen_pass('C1-C3 onayli maske gecer', lambda: S.cam_kapilari(m_ok))
beklenen_fail('C2 bos maske', lambda: S.cam_kapilari(np.zeros((S.CH, S.CW), bool)), 'C2')
def _tas():
    t_ = m_ok.copy(); t_[1000:1010, 0:30] = True; return t_
beklenen_fail('C3 baski alani kenarina degen', lambda: S.cam_kapilari(_tas()), 'C3')
beklenen_fail('C1 yanlis boyut', lambda: S.cam_kapilari(np.zeros((100, 100), bool)), 'C1')

# leke: kucuk parcalar silinir, 100 px ustu parca korunur; bilinen FAIL: temizlenmeden sinir kutusu buyuk
def _gen(a): return int(np.nonzero((a > 8).any(0))[0][-1]) + 1
_a = np.zeros((300, 600), np.float32); _a[50:250, 100:300] = 255; _a[260:272, 100:112] = 255; _a[298, 590] = 255
SONUC.append(('L1 lekeli sinir kutusu genis (bilinen FAIL)', 'PASS' if _gen(_a) == 591 else 'HATA', ''))
_b = S.leke_sil(_a.copy())
SONUC.append(('L2 leke silinir', 'PASS' if _gen(_b) == 300 else 'HATA', str(_gen(_b))))
SONUC.append(('L3 144 px gercek parca korunur', 'PASS' if _b[260:272, 100:112].min() == 255 else 'HATA', ''))
_S = guvenli('L4 GEMINI_VIRGO dosyasi okunur', lambda: np.asarray(Image.open(S.ana_yol('GEMINI', 'VIRGO'))).astype(np.float32))
kaydet('L4 GEMINI_VIRGO gercek dosya: genislik 7383 -> 6953', lambda: (_gen(_S), _gen(S.leke_sil(_S.copy()))) == (7383, 6953),
       lambda: str((_gen(_S), _gen(S.leke_sil(_S.copy())))))
# D1 bilinen FAIL: Kapi disi istisna beklenen_fail'de PASS sayilmaz, guvenli() testi durdurmaz
_n = len(SONUC)
beklenen_fail('_D1 deneme', lambda: 1 / 0, 'G1')
guvenli('_D1 deneme2', lambda: [][1])
_d1 = SONUC[_n:]; del SONUC[_n:]
SONUC.append(('D1 Kapi disi istisna -> HATA (PASS degil), guvenli() cokmeden HATA yazar',
              'PASS' if [x[1] for x in _d1] == ['HATA', 'HATA'] and 'ZeroDivisionError' in _d1[0][2] and 'IndexError' in _d1[1][2] else 'HATA', str(_d1)))

hata = [x for x in SONUC if x[1] != 'PASS']
for a, d, e in SONUC: print(f'{d:5} {a}  {e}')
print(f'\n{len(SONUC) - len(hata)}/{len(SONUC)} PASS')
sys.exit(1 if hata else 0)
