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


# --- 12 Ara (Merkez KARARLAR 65): maskeli esles olcumu ve kart zemini kapisi, sentetik kareler ---
LAC, ALTIN = (90, 20, 10), (40, 150, 220)   # BGR


def sentetik_sembol(olcek=1.0, kay=(0.0, 0.0), merkez=(542.5, 751.0), yan=False):
    """Lacivert zemin + altin sembol (elips + iki yay + capraz cizgi), merkez etrafinda olcek/kayma; yan=True: KIRP icinde yan yazi."""
    import cv2
    S = 4; im = np.zeros((1920 * 1, 1080 * 1, 3), np.uint8); im[:] = LAC
    k = np.zeros((480 * S, 580 * S, 3), np.uint8); k[:] = LAC   # 204 cevresi (250..830 x 520..1000) yuksek cozunurlukte cizim
    c = (int((542.5 - 250) * S), int((751.0 - 520) * S))
    cv2.ellipse(k, c, (110 * S, 70 * S), 0, 0, 360, ALTIN, 9 * S, cv2.LINE_AA)
    cv2.ellipse(k, (c[0] - 40 * S, c[1] + 60 * S), (90 * S, 120 * S), 20, 200, 340, ALTIN, 7 * S, cv2.LINE_AA)
    cv2.line(k, (c[0] - 60 * S, c[1] - 140 * S), (c[0] + 80 * S, c[1] + 150 * S), ALTIN, 6 * S, cv2.LINE_AA)
    k = cv2.resize(k, (580, 480), interpolation=cv2.INTER_AREA); im[520:1000, 250:830] = k
    M = cv2.getRotationMatrix2D((542.5, 751.0), 0, olcek); M[:, 2] += np.array(merkez) - np.array([542.5, 751.0]) + np.array(kay)
    im = cv2.warpAffine(im, M, (1080, 1920), flags=cv2.INTER_LINEAR, borderValue=LAC)
    if yan:
        cv2.rectangle(im, (262, 640), (345, 900), ALTIN, -1); cv2.rectangle(im, (745, 560), (828, 760), ALTIN, -1)
    return im


def esles_olcum_testleri():
    import cv2
    import video15_esles_kayit as ek
    s204 = sentetik_sembol()
    hm = ek.hmaske_yap(s204)
    kontrol('M1 GENISLET sabit 41', ek.GENISLET == 41, str(ek.GENISLET))
    g = (((s204[..., 2].astype(int) - s204[..., 0]) > 40)).astype(np.uint8)
    dist = cv2.distanceTransform(1 - g, cv2.DIST_L2, 5)
    kontrol('M1 maske sembolden 18 px icinde tam, 23 px disinda yok', hm[(dist > 0) & (dist <= 18)].min() == 1 and hm[dist >= 23].max() == 0)
    ref = ek.sembol_olc(s204, s204, hm)
    for ad, kw, gec in [('olcek %1.2', dict(olcek=1.012), False), ('olcek %1.5', dict(olcek=1.015), False), ('kayma 2.5 px', dict(kay=(2.5, 0.0)), False),
                        ('kayma 2.5 px dikey', dict(kay=(0.0, 2.5)), False), ('olcek %0.5', dict(olcek=1.005), True), ('kayma 1 px', dict(kay=(1.0, 0.0)), True)]:
        r = ek.sembol_olc(s204, sentetik_sembol(**kw), hm)
        mf, of = ek.fark(r, ref)
        kontrol(f"M2 maskeli {ad} -> {'PASS' if gec else 'FAIL'}", ek.kapi_gecer(mf, of) == gec, f'{mf:.2f} px, %{of:.2f}')
    fr = sentetik_sembol(olcek=1.012)
    a = ek.sembol_olc(s204, fr, hm); b = ek.sembol_olc(s204, fr, None)
    kontrol('M3 yan oge yok: maskeli - maskesiz olcek farki < 0.1 puan', abs(100 * (a['olcek'] - b['olcek'])) < 0.1, f"{100 * (a['olcek'] - b['olcek']):.3f}")
    fr = sentetik_sembol(olcek=1.0, yan=True)
    a = ek.sembol_olc(s204, fr, hm); b = ek.sembol_olc(s204, fr, None)
    kontrol('M4 yan oge var: maskeli olcum dogru (%0.1 icinde), maskesiz kayar ya da yakinsamaz', a is not None and abs(a['olcek'] - 1) < 0.001 and (b is None or abs(b['olcek'] - 1) >= 0.003),
            f"maskeli {a and a['olcek']}, maskesiz {b and b['olcek']}")


def zemin_kapisi_testleri():
    import cv2
    v = plan_yukle()
    s204 = sentetik_sembol().astype(np.float32)
    B0 = sentetik_sembol(olcek=0.6743, merkez=(542.0, 756.7))
    g = ((B0[..., 2].astype(int) - B0[..., 0]) > 40); ys, xs = np.where(g); xm, yc = int(xs.max()), int(ys.mean())
    def harfli(ara):  # sembolun sag kenarindan ara px uzakta 7x13 px altin harf
        B = B0.copy(); cv2.rectangle(B, (xm + ara, yc - 6), (xm + ara + 6, yc + 6), ALTIN, -1); return B.astype(np.float32)
    try:
        v.sembol_katmanlari(harfli(60), s204); uzak = v.SEMBOL_OLCUM.get('zemin_disi_altin_px')
    except SystemExit as e:
        uzak = str(e)
    kontrol('Z1 sembolden uzak harf korunur (zemin disi 0)', uzak == 0, str(uzak))
    try:
        v.sembol_katmanlari(harfli(10), s204); yakin = 'DUR yok'
    except SystemExit as e:
        yakin = str(e)
    kontrol('Z2 sembole 10 px yakin harf -> DUR (sembol disi altin silinir)', 'sembol disi altini siliyor' in str(yakin), str(yakin)[:90])


def main():
    with tempfile.TemporaryDirectory() as t:
        ses_testleri(t); plan_testleri(); egri_testi(t); esles_olcum_testleri(); zemin_kapisi_testleri()
    bas = sum(1 for _, o in SONUC if not o)
    print(f'{len(SONUC) - bas}/{len(SONUC)} PASS')
    sys.exit(1 if bas else 0)


if __name__ == '__main__':
    main()
