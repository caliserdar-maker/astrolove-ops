#!/usr/bin/env python3
"""video15_e3 (v5e3 zaman cizgisi + eslesen gecis) ve video15_e3_ses (sinirlayici, dogal giris/kapanis) testi. AG KAPALI.
Gercek ffmpeg gerekir (yerel: FF ortam degiskeni ffmpeg yolu). Muzik sentetik (numpy), video kaynagi kullanilmaz.
Bilinen PASS + bilinen FAIL:
  S1 dogal kesit -> PASS, tepe <= -1.1 dBTP, LUFS -16 +-0.5
  S2 kapanisi kesen kesit (eski ses modu: 15.0 sn'de kes) -> FAIL kapanis_kesik
  S3 girisi kesen kesit -> FAIL giris_kesik
  S4 sinirlayici kapali (mutasyon) -> FAIL gercek tepe
  S5 kesit muzik disinda -> FAIL
  P1 v5e3 plani: ilk ve son kare kapak, agirliklar toplami 1, 486 kare
  P2 esles: devir (8 kare) boyunca sembol DURUR (e=0); buyume devirden sonra; ozgun B ile buyuyen sembol ayni karede yok
  P3 mutasyon: devir sirasinda buyume (11 Ara oncesi cift kontur hatasi) geri getirilince P2 FAIL vermeli
  E1 ses egrisi kapisi hedef sure parametresi: 16.2 sn PASS, 15.0 hedefle FAIL
Kullanim: python3 -I scripts/sosyal/test_video15_e3.py"""
import importlib, json, os, socket, subprocess, sys, tempfile

def _ag_yok(*a, **k):
    raise AssertionError('gercek ag acilmaya calisildi')
socket.socket = _ag_yok; socket.create_connection = _ag_yok

import numpy as np
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
FF = os.environ.get('FF', 'ffmpeg')
SR = 48000
SONUC = []


def kontrol(ad, kosul, ayrinti=''):
    SONUC.append((ad, bool(kosul))); print(('PASS ' if kosul else 'FAIL ') + ad + (f'  {ayrinti}' if ayrinti else ''))


def sentetik(yol, bas_sessiz=0.5):
    """bas_sessiz (0.5) sn sessizlik, 15.5 sn muzik (ton + sert vuruslar: tepe/LUFS orani yuksek), 0.6 sn sonme, 0.4 sn sessizlik."""
    rng = np.random.default_rng(7); t = np.arange(int(15.5 * SR)) / SR
    m = 0.08 * np.sin(2 * np.pi * 220 * t) + 0.04 * np.sin(2 * np.pi * 330 * t)
    for v in np.arange(0.25, 15.3, 0.5):
        i = int(v * SR); n = int(0.03 * SR); m[i:i + n] += 0.9 * np.exp(-np.arange(n) / (0.004 * SR)) * rng.choice([-1, 1])
    son = m[-1] * 0 + m[-int(0.6 * SR):] * np.linspace(1, 0, int(0.6 * SR)) ** 3
    x = np.concatenate([np.zeros(int(bas_sessiz * SR)), m[:-int(0.6 * SR)], son, np.zeros(int(1.0 * SR))])
    x = np.stack([x, x], 1).astype('<f4')
    subprocess.run([FF, '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', yol], input=x.tobytes(), check=True)
    return len(x) / SR


def ses_kos(muzik, bas, sure, t, ek=None):
    j = os.path.join(t, f'r_{bas}_{sure}.json')
    kod = [sys.executable, '-I', '-c', ek, os.path.join(S, 'video15_e3_ses.py')] if ek else [sys.executable, '-I', os.path.join(S, 'video15_e3_ses.py')]
    r = subprocess.run(kod + ['--muzik', muzik, '--bas', str(bas), '--sure', str(sure), '--cikti', os.path.join(t, 's.m4a'), '--json', j, '--ffmpeg', FF],
                       capture_output=True, text=True)
    return r.returncode, (json.load(open(j)) if os.path.exists(j) else {'stderr': r.stderr[-400:]})


def ses_testleri(t):
    mz = os.path.join(t, 'muzik.wav'); L = sentetik(mz)
    rc, r = ses_kos(mz, 0.4, 16.0, t)
    kontrol('S1 dogal kesit PASS', rc == 0 and r.get('PASS'), json.dumps({k: r.get(k) for k in ('ses_lufs', 'ses_tepe_dBTP', 'hata', 'sinirlayici_azalma_dB')}))
    kontrol('S1 tepe <= -1.1 ve LUFS -16 +-0.5', rc == 0 and r['ses_tepe_dBTP'] <= -1.1 and abs(r['ses_lufs'] + 16) <= 0.5)
    kontrol('S1 sinirlayici gercekten calisti (azalma > 0)', rc == 0 and r['sinirlayici_azalma_dB'] > 0)
    rc, r = ses_kos(mz, 0.4, 15.0, t)
    kontrol('S2 kapanisi kesen kesit FAIL', rc == 1 and any('kapanis_kesik' in h for h in r.get('hata', [])), str(r.get('hata')))
    rc, r = ses_kos(mz, 2.0, 14.0, t)
    kontrol('S3 girisi kesen kesit FAIL', rc == 1 and any('giris_kesik' in h for h in r.get('hata', [])), str(r.get('hata')))
    mut = ("import runpy, sys; sys.argv = sys.argv[1:]; import importlib.util as u; s = u.spec_from_file_location('m', sys.argv[0]); "
           "m = u.module_from_spec(s); s.loader.exec_module(m); m.sinirla = lambda z, e: (z, 0.0); m.main()")
    rc, r = ses_kos(mz, 0.4, 16.0, t, mut)
    kontrol('S4 sinirlayici kapali -> tepe FAIL', rc == 1 and any('gercek tepe' in h for h in r.get('hata', [])), str(r.get('ses_tepe_dBTP')))
    rc, r = ses_kos(mz, 0.4, L, t)
    kontrol('S5 kesit muzik disinda FAIL', rc == 1 and not r.get('PASS', True), str(r.get('hata')))


V5E3 = ['--kes', '15', '--kaydir', '2', '--bgir_kaydir', '2', '--s335', '2', '--son_kaydir', '16', '--esles', '1', '--toplam', '486']


def plan_yukle(devir=None, mutasyon=False):
    sys.argv = ['x'] + V5E3
    sys.modules.pop('video15_e3', None)
    if mutasyon:
        # 11 Ara oncesi hata: devir ile buyume ust uste (cift kontur, cikti 131-135). Kaynak metni degistirilerek yuklenir.
        import types
        src = open(os.path.join(S, 'video15_e3.py'), encoding='utf8').read()
        eski = "return [('B', 1 - g), (('Bs', 0.0), g)]"
        assert src.count(eski) == 1, 'mutasyon noktasi bulunamadi'
        src = src.replace(eski, "return [('B', 1 - g), (('Bs', ease((j + 1) / (ITME + DEVIR + 1))), g)]")
        v = types.ModuleType('video15_e3'); v.__file__ = os.path.join(S, 'video15_e3.py'); exec(compile(src, v.__file__, 'exec'), v.__dict__)
        return v
    v = importlib.import_module('video15_e3')
    if devir is not None:
        v.DEVIR = devir
    return v


def esles_denetim(v):
    """Hata listesi: devirde e=0, buyume devirden sonra, B ile e>0 ayni karede degil."""
    h = []; bas = v.B_CIK - v.ITME - v.DEVIR
    for f in range(v.KES, v.N):
        p = v.plan(f)
        es = [k[1] for k, w in p if isinstance(k, tuple) and k[0] == 'Bs' and w > 0]
        varB = any(k == 'B' and w > 0 for k, w in p)
        if varB and any(e > 0 for e in es): h.append(f'{f}: ozgun B ile buyuyen sembol ust uste')
        if f < bas + v.DEVIR and any(e > 0 for e in es): h.append(f'{f}: devirde buyume')
    if v.DEVIR < 1: h.append('devir yok')
    return h


def plan_testleri():
    v = plan_yukle()
    kontrol('P1 486 kare', v.N - v.KES == 486, str(v.N - v.KES))
    kontrol('P1 ilk ve son kare kapak', v.plan(v.KES) == [('kapak', 1.0)] and v.plan(v.N - 1) == [('kapak', 1.0)])
    top = [abs(sum(w for _, w in v.plan(f)) - 1) for f in range(v.KES, v.N)]
    kontrol('P1 agirlik toplami 1', max(top) < 1e-9, f'{max(top):.2e}')
    kontrol('P1 esles poster katmani kaynak 204den', v.POSTER_T0 == 204.0)
    h = esles_denetim(v)
    kontrol('P2 devir + buyume ayrik (cift kontur kosulu yok)', not h, '; '.join(h[:3]))
    hm = esles_denetim(plan_yukle(mutasyon=True))
    kontrol('P3 mutasyon (devir sirasinda buyume, 11 Ara oncesi hata) yakalanir', any('ust uste' in x for x in hm), '; '.join(hm[:2]))


def egri_testi(t):
    a = np.zeros(int(16.2 * SR), np.float32); n = len(a)
    tt = np.arange(n) / SR; zarf = np.clip(np.minimum((tt - 0.1) / 0.3, (16.1 - tt) / 0.5), 0, 1) ** 2
    a = (0.3 * np.sin(2 * np.pi * 220 * tt) * zarf).astype(np.float32)
    f = os.path.join(t, 'e.f32'); a.tofile(f)
    k = lambda *x: subprocess.run([sys.executable, '-I', os.path.join(S, 'video15_ses_egrisi.py'), f, os.path.join(t, 'e.json')] + list(x), capture_output=True).returncode
    kontrol('E1 hedef 16.2 PASS', k('16.2') == 0)
    kontrol('E1 varsayilan 15.0 hedefle FAIL (sure)', k() == 1)


def main():
    with tempfile.TemporaryDirectory() as t:
        ses_testleri(t); plan_testleri(); egri_testi(t)
    bas = sum(1 for _, o in SONUC if not o)
    print(f'{len(SONUC) - bas}/{len(SONUC)} PASS')
    sys.exit(1 if bas else 0)


if __name__ == '__main__':
    main()
