"""baslik_kapi.py testi (Serdar 29 Kas "ok", uzun adli 6 cift 3. deneme): gercek galeri / cikti JPEG'lerinden kesilmis baslik bantlari
(test_veri/baslik/*.png, kayipsiz; baslik_kapi.bant ile ayni kesim). Ag yok (yalniz yerel dosya; ag soketi test boyunca kapali).
  bilinen PASS: onayli CL W07 (Drive galeri V11 + cikti; onayli 46254432101 ile sha256 ayni) ve 70 cift AQUARIUS_ARIES W07, yeni genis bolge SAGITTARIUS_SAGITTARIUS W07
  bilinen FAIL: izli kucultme SAGITTARIUS_SCORPIO W07 (2f2334c5 yolu), sabit bolge SAGITTARIUS_SAGITTARIUS / SAGITTARIUS_SCORPIO W07 (6c25f56d),
                hic boyanmamis (galeri = cikti), yeni yazinin 1 / 2 px kaydirilmisi (IoU siniri)
Ayrica main() uctan uca: bantlar 3000 x 2250 tuvale yerlestirilir, PASS ciftte cikis 0, FAIL ciftte 1. Kullanim: python test_baslik_kapi.py
"""
import json, os, socket, sys, tempfile
import numpy as np
from PIL import Image

socket.socket = None                      # ag kapali (CLAUDE.md TEST AGI)
KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
import baslik_kapi as K  # noqa: E402

V = os.path.join(KOK, 'test_veri', 'baslik')


def y(ad):
    return np.asarray(Image.open(os.path.join(V, ad + '.png')).convert('RGB')).astype(np.float32)


DURUM = []


def bekle(ad, g, c, gecmeli, beklenen_hata=()):
    """beklenen_hata: FAIL orneginde karar() mesajlarinda bulunmasi gereken parcalar (her kontrol ayri denenir; mutasyon kacmasin)"""
    r = K.olc(y(g), y(c)); h = K.karar(r)
    ok = (not h) == gecmeli and all(any(b in x for x in h) for b in beklenen_hata)
    DURUM.append(ok)
    print('OK ' if ok else 'HATA', ad, 'beklenen', 'PASS' if gecmeli else 'FAIL', r, h)


bekle('bilinen PASS 70 cift', 'galeri_AQ_ARIES_W07', 'pass70_AQ_ARIES_W07', True)
bekle('bilinen PASS onayli CL W07', 'galeri_CL_W07', 'pass_CL_W07', True)
bekle('yeni genis bolge', 'galeri_SAG_SAG_W07', 'yeni_SAG_SAG_W07', True)
bekle('bilinen FAIL izli kucultme', 'galeri_SAG_SCORPIO_W07', 'fail_kucultme_SAG_SCORPIO_W07', False, ('sekli', 'izi'))
bekle('bilinen FAIL sabit bolge (genis tasma)', 'galeri_SAG_SAG_W07', 'fail_sabit_SAG_SAG_W07', False, ('eski renkte',))
bekle('bilinen FAIL sabit bolge (dar tasma)', 'galeri_SAG_SCORPIO_W07', 'fail_sabit_SAG_SCORPIO_W07', False, ('eski renkte',))
bekle('bilinen FAIL hic boyanmamis', 'galeri_SAG_SAG_W07', 'galeri_SAG_SAG_W07', False, ('eski renkte',))
# IoU esigi sinir testi (inceleme 3. deneme bulgu 2): yerinde boyanmis yazi 1 / 2 px kaydirilirsa DUR (IoU 0.9049 / 0.8198 < 0.95)
for dx in (1, 2):
    r = K.olc(y('galeri_SAG_SAG_W07'), np.roll(y('yeni_SAG_SAG_W07'), dx, axis=1)); h = K.karar(r)
    ok = any('sekli' in x for x in h); DURUM.append(ok); print('OK ' if ok else 'HATA', f'bilinen FAIL {dx} px kayma', r['iou'], h)

# uctan uca main(): IS.json + girdi / yeni klasoru; PASS cift cikis 0, FAIL cift cikis 1, ESIK None ise DUR
x0, y0, x1, y1 = K.BANT


def tuval(ad, yol):
    im = Image.new('RGB', (3000, 2250), (230, 222, 212)); im.paste(Image.open(os.path.join(V, ad + '.png')), (x0, y0)); im.save(yol, 'PNG')


with tempfile.TemporaryDirectory() as d:
    for kip, c, beklenen in (('pass', 'yeni_SAG_SAG_W07', 0), ('fail', 'fail_sabit_SAG_SAG_W07', 1)):
        g, o = os.path.join(d, kip, 'g'), os.path.join(d, kip, 'o'); os.makedirs(g); os.makedirs(o)
        tuval('galeri_SAG_SAG_W07', os.path.join(g, 'X_Y_W07_MB.jpg')); tuval(c, os.path.join(o, 'X_Y_W07_MB_YENI_TUM_ALTIN.jpg'))
        json.dump({'X_Y_W07_MB.jpg': [[[984, 680, 2023, 2031], 'koyu']], 'X_Y_W06_GENEL.jpg': []}, open(os.path.join(d, kip, 'IS.json'), 'w'))
        rc = K.main(['--girdi', g, '--yeni', o, '--is', os.path.join(d, kip, 'IS.json'), '--rapor', os.path.join(d, kip, 'R.json')])
        ok = rc == beklenen; DURUM.append(ok); print('OK ' if ok else 'HATA', 'main', kip, 'cikis', rc)
    es = K.IOU_ESIK; K.IOU_ESIK = None
    try:
        K.main(['--girdi', d, '--yeni', d, '--is', os.path.join(d, 'pass', 'IS.json'), '--rapor', os.path.join(d, 'R.json')]); ok = False
    except SystemExit as e:
        ok = 'olculmeden' in str(e)
    K.IOU_ESIK = es; DURUM.append(ok); print('OK ' if ok else 'HATA', 'esik yoksa DUR')

print('TEST', 'PASS' if all(DURUM) else 'FAIL', f'{sum(DURUM)}/{len(DURUM)}')
sys.exit(0 if all(DURUM) else 1)
