"""PR #199 inceleme duzeltmeleri (F199, 19 Ara 2026) icin bilinen-FAIL testleri. Ag, Drive, sir yok; sentetik PNG.

1) Olculemeyen deger (bos alfa, bos govde, NaN) kapiyi GECMEZ (eski: 0.0 doner, gecerdi).
2) Esikler ortam degiskeniyle degismez (eski: PURUZ_ESIK=99 kapiyi gevsetirdi).
3) --yaz eksik kayitta hata verir, dosyaya dokunmaz (eski: sessizce atlardi); bos kapi_ayrinti gecmez (eski: all({}) = True).
4) set_fiyat / rapor_tablo'da %20 kupon sutunu yok (KARARLAR_20261218_62 "kupon yok").
Kullanim: python scripts/set_boylar/test_kapi_duzeltme.py
"""
import json, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image

BURADA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BURADA)
import isaret_kapi as K

say = 0


def ok(kosul, ad):
    global say
    assert kosul, 'FAIL: ' + ad
    say += 1
    print('PASS', ad, flush=True)


def png(yol, bos=False, n=320, r=110):
    im = np.zeros((n, n, 4), np.uint8)
    if not bos:
        yy, xx = np.mgrid[:n, :n]
        d = np.sqrt((yy - n / 2) ** 2 + (xx - n / 2) ** 2)
        a = np.clip(r + 0.5 - d, 0, 1)
        im[..., :3] = (200, 160, 60)
        im[..., 3] = (a * 255).astype(np.uint8)
    Image.fromarray(im).save(yol)


tmp = tempfile.mkdtemp()

# 1) fail-closed
ok(K.puruz(np.zeros((300, 300), np.float32)) is None, 'puruz: kontur yokken None (eski 0.0)')
ok(K.kapi2_ayrinti(0.0, 0.0, 0.0, None)['puruz'] is False, 'puruz None -> kapi gecmez')
ok(K.kapi2_ayrinti(0.0, 0.0, None, 0.1)['leke'] is False, 'leke None -> kapi gecmez')
ok(K.kapi2_ayrinti(float('nan'), 0.0, 0.0, 0.1)['halka'] is False, 'halka NaN -> kapi gecmez')
ok(K.kapi2_ayrinti(0.0, float('nan'), 0.0, 0.1)['hale'] is False, 'hale NaN -> kapi gecmez')
ok(K.kapi2_ayrinti(0.01, 0.001, 10.0, 0.2) == dict(halka=True, hale=True, leke=True, puruz=True), 'kontrol: iyi degerler gecer')
ok(K.kapi2_ayrinti(0.06, 0.0, 0.0, 0.1)['halka'] is False and K.kapi2_ayrinti(0.0, 0.0, 41, 0.1)['leke'] is False
   and K.kapi2_ayrinti(0.0, 0.0, 0.0, 0.26)['puruz'] is False, 'kontrol: esik ustu kalir')
bos = os.path.join(tmp, 'BOS.png'); png(bos, bos=True)
r, _, _ = K.olc(bos)
ok(not any(r['kapi2_ayrinti'].values()), 'tamamen saydam isaret: kapi2 hic gecmez (eski: leke 0, puruz 0 gecerdi)')
ok(r['leke_binde'] is None and r['kenar_puruz'] is None, 'tamamen saydam isaret: olculemeyen degerler None')
ok(json.loads(json.dumps(r)) is not None, 'sonuc JSON yazilabilir')
iyi = os.path.join(tmp, 'IYI.png'); png(iyi)
r2, _, _ = K.olc(iyi)
ok(r2['kenar_puruz'] is not None and r2['leke_binde'] is not None, 'kontrol: duzgun disk olculur')

# 2) esikler sabit
env = dict(os.environ, PURUZ_ESIK='99', LEKE_ESIK='9999', LEKE_SAPMA='99', KESKIN_T='99', KESKIN='99')
out = subprocess.run([sys.executable, '-c', 'import isaret_kapi as K;print(K.PURUZ_ESIK,K.LEKE_ESIK,K.LEKE_SAPMA,K.KESKIN_T,K.KESKIN)'],
                     cwd=BURADA, env=env, capture_output=True, text=True, check=True).stdout.split()
ok(out == ['0.25', '40.0', '0.5', '0.15', '0.6'], 'ortam degiskeni esikleri gevsetemez')
ok('environ' not in open(os.path.join(BURADA, 'isaret_kapi.py'), encoding='utf-8').read(), 'isaret_kapi.py ortam degiskeni okumaz')

# 3) --yaz eksik kayit / bos kapi_ayrinti
ok(K.kapi_karar({}, {'kapi2_ayrinti': dict(halka=True, hale=True, leke=True, puruz=True)}) is False, 'bos kapi_ayrinti gecmez (eski all({}) True)')
ok(K.kapi_karar({'kapi_ayrinti': {'iou': True}}, {'kapi2_ayrinti': {}}) is False, 'bos kapi2_ayrinti gecmez')
ok(K.kapi_karar({'kapi_ayrinti': {'iou': True}}, {'kapi2_ayrinti': dict(halka=True, hale=True, leke=True, puruz=True)}) is True,
   'kontrol: iki kapi tam ise gecer')
d = os.path.join(tmp, 'yaz'); os.makedirs(d)
png(os.path.join(d, 'KOC.png')); png(os.path.join(d, 'BOGA.png'))
oj = os.path.join(d, 'OLCUM_ISARET_HR.json')
ilk = {'KOC': {'kapi_ayrinti': {'iou': True}, 'kapi': True}}
json.dump(ilk, open(oj, 'w'))
p = subprocess.run([sys.executable, os.path.join(BURADA, 'isaret_kapi.py'), d, '--yaz'], capture_output=True, text=True)
ok(p.returncode == 2 and 'BOGA' in p.stderr, '--yaz: raporda olmayan burc -> cikis 2 ve ad (eski: sessiz atlama)')
ok(json.load(open(oj)) == ilk, '--yaz hata verince dosya degismez')
json.dump({'KOC': {'kapi': True}}, open(oj, 'w'))
p = subprocess.run([sys.executable, os.path.join(BURADA, 'isaret_kapi.py'), d, '--burc', 'KOC', '--yaz'], capture_output=True, text=True)
ok(p.returncode == 2 and 'KOC' in p.stderr, '--yaz: kapi_ayrinti si olmayan kayit -> cikis 2')
os.remove(oj)
p = subprocess.run([sys.executable, os.path.join(BURADA, 'isaret_kapi.py'), d, '--burc', 'KOC', '--yaz'], capture_output=True, text=True)
ok(p.returncode == 2 and not os.path.exists(oj), '--yaz: rapor dosyasi yoksa cikis 2, dosya olusturulmaz')
json.dump(ilk, open(oj, 'w'))
p = subprocess.run([sys.executable, os.path.join(BURADA, 'isaret_kapi.py'), d, '--burc', 'KOC', '--yaz'], capture_output=True, text=True)
y = json.load(open(oj))
ok(p.returncode == 0 and 'kenar_puruz' in y['KOC'] and isinstance(y['KOC']['kapi'], bool), 'kontrol: tam kayitta --yaz yazar')

# 4) kupon sutunu yok
for f in ('set_fiyat.py', 'rapor_tablo.py'):
    s = open(os.path.join(BURADA, f), encoding='utf-8').read()
    ok('kupon20' not in s and '0.8, 2)' not in s, f + ': %20 kupon sutunu yok')

print(f'TAMAM {say} test', flush=True)
