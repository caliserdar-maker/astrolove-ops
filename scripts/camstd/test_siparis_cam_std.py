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
G = {'Left name': 'Emily', 'Right name': 'James', 'Your message': MSG}   # poster kutulari (Serdar 10 Ara); sol = CANCER (alfabetik ilk)
SONUC = []

def beklenen_fail(ad, f, kod):
    try:
        f()
    except S.Kapi as e:
        ok = str(e).startswith(kod)
        SONUC.append((ad, 'PASS' if ok else 'HATA', str(e)))
        return
    SONUC.append((ad, 'HATA', 'FAIL beklenirken gecti'))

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
beklenen_pass('G2 etiket buyuk/kucuk harf ve bosluk farki kabul', lambda: S.kapilar('cam', 'CANCER_LIBRA', {' left  NAME ': 'Emily', 'RIGHT name': 'James'}),
              lambda r: (r['isim1'], r['isim2'], r['varsayilan_mesaj']) == ('EMILY', 'JAMES', True))
beklenen_fail('G2 eski etiket (Name under Cancer) artik tanimsiz', lambda: S.kapilar('cam', 'CANCER_LIBRA', {'Name under ' + 'Cancer': 'A', 'Name under ' + 'Libra': 'B'}), 'G2 tanimsiz')
beklenen_fail('G2 eski etiket (Short message) artik tanimsiz', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Short ' + 'message': 'x'})), 'G2 tanimsiz')
beklenen_fail('G2 eski etiket (Name on the left) artik tanimsiz', lambda: S.kapilar('cam', 'LEO_LEO', {'Name on the left': 'A', 'Name on the right': 'B'}), 'G2 tanimsiz')
beklenen_fail('G2 ayni alan iki kez (Left name / left name)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'left name': 'X'})), 'G2 ayni alan')
beklenen_fail('G2 tanimsiz alan', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, Foo='x')), 'G2')
beklenen_pass('G2 ayni burc cifti left/right',
              lambda: S.kapilar('standee', 'LEO_LEO', {'Left name': 'Ava', 'Right name': 'Noah', 'Your message': ''}),
              lambda r: (r['isim1'], r['isim2'], r['varsayilan_mesaj']) == ('AVA', 'NOAH', True))
beklenen_fail('G2 sag isim alani eksik', lambda: S.kapilar('cam', 'LEO_LEO', {'Left name': 'A', 'Your message': 'x'}), 'G2 isim alani eksik')
beklenen_fail('G2 sol isim alani eksik', lambda: S.kapilar('cam', 'CANCER_LIBRA', {'Right name': 'B'}), 'G2 isim alani eksik')
# ---- G3 karakter siniri
beklenen_pass('G3 isim 11', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': 'MAXIMILIANO'})))
beklenen_fail('G3 isim 12', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': 'MAXIMILIANOS'})), 'G3')
beklenen_fail('G3 bos isim', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': '  '})), 'G3')
beklenen_pass('G3 cam mesaj 32', lambda: S.kapilar('cam', 'CANCER_LIBRA', G))
beklenen_pass('G3 cam mesaj 35 (Serdar 10 Ara: poster kutusu)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'Forever and Always, My Dearest Love'})),
              lambda r: len(r['mesaj']) == 35)
beklenen_fail('G3 cam mesaj 36', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'x' * 36})), 'G3')
beklenen_pass('G3 standee mesaj 35', lambda: S.kapilar('standee', 'CANCER_LIBRA', dict(G, **{'Your message': 'Forever and Always, My Dearest Love'})))
beklenen_fail('G3 standee mesaj 36', lambda: S.kapilar('standee', 'CANCER_LIBRA', dict(G, **{'Your message': 'x' * 36})), 'G3')
# ---- G4 harf kumesi
beklenen_pass('G4 harf: apostrof/tire/bosluk', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': "Mary-Ann"})))
beklenen_fail('G4 isimde emoji', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': 'AB\U0001F600'})), 'G4')
beklenen_fail('G4 isimde Kiril', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': 'Анна'})), 'G4')
beklenen_fail('G4 mesajda emoji', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'Love \U0001F496'})), 'G4')
beklenen_fail('G5 mesaj en genis harflerle tasar (32 x W)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'W' * 32})), 'G5')
# ---- 10 Ara bagimsiz inceleme bulgulari 7-9: anlamsiz isim, gorunmez karakter, Turkce buyuk harf
beklenen_fail('G3 isim yalniz nokta', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': '.'})), 'G3')
beklenen_fail('G3 isim yalniz tire', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': '-'})), 'G3')
beklenen_fail('G3 isim yalniz rakam', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': '12'})), 'G3')
beklenen_pass('G3 isim harf + rakam (ANN2)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': 'Ann2'})), lambda r: r['isim1'] == 'ANN2')
beklenen_fail('G3 isim tire ile baslar', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': '-ANN'})), 'G3')
beklenen_fail('G4 isimde izinsiz isaret', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': 'ANN#1'})), 'G4')
beklenen_pass('G3 isim J.R. (nokta icinde)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': 'J.R.'})), lambda r: r['isim1'] == 'J.R.')
beklenen_fail('G3 isim yalniz U+200B', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': '\u200b'})), 'G3')
beklenen_pass('G3 isim icinde U+200B silinir', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': 'Em\u200bily'})), lambda r: r['isim1'] == 'EMILY')
beklenen_pass('G3 mesaj yalniz U+200B -> varsayilan mesaj (cokme yok)', lambda: S.kapilar('standee', 'CANCER_LIBRA', dict(G, **{'Your message': '\u200b'})),
              lambda r: r['varsayilan_mesaj'] is True and r['mesaj'] == S.varsayilan_mesaj('CANCER', 'LIBRA'))
beklenen_pass('G3 mesaj yalniz U+0301 (tabansiz birlestirici) -> varsayilan mesaj', lambda: S.kapilar('standee', 'CANCER_LIBRA', dict(G, **{'Your message': '\u0301'})),
              lambda r: r['varsayilan_mesaj'] is True and r['mesaj'] == S.varsayilan_mesaj('CANCER', 'LIBRA'))
beklenen_pass('G3 mesaj basinda U+0301 U+0308 -> isaretler atilir, metin kalir', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': '\u0301\u0308 Hi'})),
              lambda r: r['mesaj'] == 'Hi' and r['varsayilan_mesaj'] is False)
beklenen_pass('G3 mesaj Cafe + U+0301 (tabanli) -> NFC Caf\u00e9, dokunulmaz', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 'Cafe\u0301'})),
              lambda r: r['mesaj'] == 'Caf\u00e9')
beklenen_pass('G3 mesaj U+200B + U+FEFF + bosluk -> varsayilan', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': ' \u200b\ufeff '})), lambda r: r['varsayilan_mesaj'])
beklenen_fail('G4 murekkepsiz metin yaz() cokmez, Kapi verir', lambda: S.yaz('\u200b', S.FONT_MESAJ, 400, 100), 'G4')
beklenen_pass('G3 Turkce: sirin -> ŞİRİN', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': 'şirin'})), lambda r: r['isim1'] == 'ŞİRİN')
beklenen_pass('G3 Turkce: Işıl -> IŞIL', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': 'Işıl'})), lambda r: r['isim1'] == 'IŞIL')
beklenen_pass('G3 Turkce harf yoksa i -> I (emily -> EMILY)', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': 'emily'})), lambda r: r['isim1'] == 'EMILY')
beklenen_fail('G3 mesaj metin degil', lambda: S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Your message': 5})), 'G3')
# ---- G0 receipt (bulgu 5): zorunlu, yalniz rakam, dispatch receipt'i ile ayni
import tempfile
_t = tempfile.mkdtemp()
_g = {'urun': 'cam', 'ilan_cift': 'CANCER_LIBRA', 'alanlar': G}
beklenen_fail('G0 receipt yok', lambda: S.calistir(dict(_g), _t), 'G0')
beklenen_fail('G0 receipt rakam degil', lambda: S.calistir(dict(_g, receipt='TEST'), _t), 'G0')
beklenen_fail('G0 receipt dispatch ile ayni degil', lambda: S.calistir(dict(_g, receipt='9000000123'), _t, '9000000124'), 'G0')

# ---- G5 sigma: en genis isim cifti kuculur ama kapidan gecer; olcek < 1
r = S.kapilar('cam', 'CANCER_LIBRA', dict(G, **{'Left name': 'W' * 11, 'Right name': 'M' * 11}))
SONUC.append(('G5 en genis 11+11 harf kuculur, kapidan gecer', 'PASS' if r['isim_olcek'] < 1 else 'HATA', f"olcek {r['isim_olcek']} buyuk harf {r['isim_buyuk_harf_mm']} mm"))
r = S.kapilar('cam', 'CANCER_LIBRA', G)
SONUC.append(('G5 EMILY/JAMES kuculmez', 'PASS' if r['isim_olcek'] == 1.0 and r['mesaj_kucultme'] == 1.0 else 'HATA', ''))

# ---- C kapilari (cikti dosyasi) ve cam render: bilinen PASS (onayli D1) + bilinen FAIL
ref = np.asarray(Image.open(REF).convert('L')) < 128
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

m_ok = render(G)
f_ok = bant_f(m_ok, ref)
SONUC.append(('R1 cam render onayli D1 ile ayni (bilinen PASS)', 'PASS' if bant_gec(f_ok) else 'HATA', json.dumps({k: round(v, 3) for k, v in f_ok.items()})))
m_swap = render(dict(G, **{'Left name': 'James', 'Right name': 'Emily'}))
f_sw = bant_f(m_swap, ref)
SONUC.append(('R2 isimler yer degistirmis (bilinen FAIL)', 'PASS' if not bant_gec(f_sw) else 'HATA', json.dumps({k: round(v, 3) for k, v in f_sw.items()})))
m_msg = render(dict(G, **{'Your message': 'Two Hearts, One Home'}))
f_m = bant_f(m_msg, ref)
SONUC.append(('R3 baska mesaj (bilinen FAIL)', 'PASS' if not bant_gec(f_m) else 'HATA', json.dumps({k: round(v, 3) for k, v in f_m.items()})))
m_pair = render(G, 'LEO_LEO') if False else None
# ters sira ayni dosyayi verir (isim <-> burc eslesmesi): LIBRA_CANCER girdisi == CANCER_LIBRA girdisi, bayt bayt
m_ters = render(G, 'LIBRA_CANCER')
SONUC.append(('R4 ters sira ayni maske', 'PASS' if np.array_equal(m_ters, m_ok) else 'HATA', ''))
SONUC.append(('R5 caprazlanmis isim ayni degil (bilinen FAIL)', 'PASS' if not np.array_equal(m_swap, m_ok) else 'HATA', ''))
# tam siparis yolu (bilinen PASS): receipt eslesir, C4 dosya kapisi, CAM_ dosyasi yazilir
_t2 = tempfile.mkdtemp()
beklenen_pass('C4 tam yol: CAM_9000000123.png yazilir, dosya maskeyle ayni',
              lambda: S.calistir(dict(_g, receipt='9000000123'), _t2, '9000000123'),
              lambda r: r[0] == 0 and os.path.exists(os.path.join(_t2, 'CAM_9000000123.png')) and not os.path.exists(os.path.join(_t2, '_aday_CAM_9000000123.png')))
_y = os.path.join(_t2, 'CAM_9000000123.png'); _a = np.array(Image.open(_y))
# C4 siparis yolunda cagrilir: bozuk yazan cam_png -> Kapi C4, CAM_ dosyasi yazilmaz (bilinen FAIL)
_eski_png = S.cam_png
def _bozuk_png(maske, yol):
    _eski_png(maske, yol); b_ = np.array(Image.open(yol)); b_[5, 5, 3] = 77; Image.fromarray(b_, 'RGBA').save(yol, dpi=(300, 300))
S.cam_png = _bozuk_png
_t3 = tempfile.mkdtemp()
beklenen_fail('C4 siparis yolunda bozuk dosya -> Kapi C4', lambda: S.calistir(dict(_g, receipt='9000000125'), _t3, '9000000125'), 'C4')
S.cam_png = _eski_png
SONUC.append(('C4 bozuk dosyada CAM_ yazilmaz', 'PASS' if not os.path.exists(os.path.join(_t3, 'CAM_9000000125.png')) else 'HATA', str(os.listdir(_t3))))
_b = _a.copy(); _b[100, 100, 3] = 128; Image.fromarray(_b, 'RGBA').save(os.path.join(_t2, 'x1.png'), dpi=(300, 300))
beklenen_fail('C4 alfa ikili degil (bilinen FAIL)', lambda: S.cam_dosya_kapisi(os.path.join(_t2, 'x1.png'), _a[..., 3] == 255), 'C4')
_b = _a.copy(); _b[_a[..., 3] == 255, 0] = 200; Image.fromarray(_b, 'RGBA').save(os.path.join(_t2, 'x2.png'), dpi=(300, 300))
beklenen_fail('C4 RGB sifir degil (bilinen FAIL)', lambda: S.cam_dosya_kapisi(os.path.join(_t2, 'x2.png'), _a[..., 3] == 255), 'C4')
Image.fromarray(_a, 'RGBA').save(os.path.join(_t2, 'x3.png'), dpi=(72, 72))
beklenen_fail('C4 dpi 72 (bilinen FAIL)', lambda: S.cam_dosya_kapisi(os.path.join(_t2, 'x3.png'), _a[..., 3] == 255), 'C4')
_m = (_a[..., 3] == 255).copy(); _m[1700, 700] = ~_m[1700, 700]
beklenen_fail('C4 dosya maskeden 1 px farkli (bilinen FAIL)', lambda: S.cam_dosya_kapisi(_y, _m), 'C4')
# C kapilari
beklenen_pass('C1-C3 onayli maske gecer', lambda: S.cam_kapilari(m_ok))
beklenen_fail('C2 bos maske', lambda: S.cam_kapilari(np.zeros((S.CH, S.CW), bool)), 'C2')
tas = m_ok.copy(); tas[1000:1010, 0:30] = True
beklenen_fail('C3 baski alani kenarina degen', lambda: S.cam_kapilari(tas), 'C3')
beklenen_fail('C1 yanlis boyut', lambda: S.cam_kapilari(np.zeros((100, 100), bool)), 'C1')

# leke: kucuk parcalar silinir, 100 px ustu parca korunur; bilinen FAIL: temizlenmeden sinir kutusu buyuk
def _gen(a): return int(np.nonzero((a > 8).any(0))[0][-1]) + 1
_a = np.zeros((300, 600), np.float32); _a[50:250, 100:300] = 255; _a[260:272, 100:112] = 255; _a[298, 590] = 255
SONUC.append(('L1 lekeli sinir kutusu genis (bilinen FAIL)', 'PASS' if _gen(_a) == 591 else 'HATA', ''))
_b = S.leke_sil(_a.copy())
SONUC.append(('L2 leke silinir', 'PASS' if _gen(_b) == 300 else 'HATA', str(_gen(_b))))
SONUC.append(('L3 144 px gercek parca korunur', 'PASS' if _b[260:272, 100:112].min() == 255 else 'HATA', ''))
_S = np.asarray(Image.open(S.ana_yol('GEMINI', 'VIRGO'))).astype(np.float32)
SONUC.append(('L4 GEMINI_VIRGO gercek dosya: genislik 7383 -> 6953', 'PASS' if (_gen(_S), _gen(S.leke_sil(_S.copy()))) == (7383, 6953) else 'HATA', str((_gen(_S), _gen(S.leke_sil(_S.copy()))))))

hata = [x for x in SONUC if x[1] != 'PASS']
for a, d, e in SONUC: print(f'{d:5} {a}  {e}')
print(f'\n{len(SONUC) - len(hata)}/{len(SONUC)} PASS')
sys.exit(1 if hata else 0)
