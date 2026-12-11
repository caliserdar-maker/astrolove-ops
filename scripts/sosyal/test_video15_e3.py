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
  M1-M4 maskeli esles olcumu (GENISLET 41; %1.2/%1.5 olcek ve 2.5 px kayma FAIL; yan oge)
  G1-G8 esles kapi karari (ek.kapi_karar, sentetik satirlar): pencerede None FAIL, pencere disi None PASS + json'da, maskesiz besleme FAIL,
        esik asimi FAIL, karar maskesiz alani kullanmaz, gecis yok FAIL, dusuk cc isaretlenir; video15_esles_kapi.py karari ek.kapi_karar'dan alir
  G9 esik sabitleri ve sinirlar (2.1 px, %1.05 FAIL); B1 video15_esles_kapi.py butun kosu cikis kodu (sahte girdilerle)
  O1 ek.olcer yeniden deneme: ilk deneme yakinsamazsa onceki W ile ikinci deneme; ikisi de olmazsa None
  Z0-Z5 kart zemini: uzak harf korunur, yakin harf/1 piksel DUR (esik 0; esik 1 ve 5 mutasyonu yakalanir), sembol artigi (ince kol) DUR, sembol.json;
  Z6 maske kaynagi denetimi (maskeden bagimsiz): eski maske kaynagi geri konunca DUR
  Z7-Z12 cift basina sabit kaynak 204 imzasi: bitisik iki harf, sembole bitisik harf, tek harf (204 kolu), cift yok DUR; kutu ve tablo sabit
Kullanim: python3 -I scripts/sosyal/test_video15_e3.py"""
import importlib, json, os, re, socket, subprocess, sys, tempfile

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
ARTIK_BEKLENEN = 0   # video15_e3.ARTIK_ESIK (78 olcumu 48687066122: 78/78 artik 0; degisirse burada da degisir)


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
    # cift imza tablosu: sentetik kaynak 204 sembolunun imzasi (gercek tablo: data/sosyal/video15_e3_sembol204.json)
    g204t = np.zeros((1920, 1080), np.uint8); g204t[520:1000, 250:830] = ((s204[..., 2] - s204[..., 0]) > 40)[520:1000, 250:830]
    kk0, bb0 = v.maske_kaynak_denetim(g204t); IMZA = sorted(kk0 + bb0, reverse=True)
    v.CIFT, v.SEMBOL204 = 'TEST_TEST', {'TEST_TEST': IMZA}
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
    kontrol('Z0 esikler sabit: ZEMIN_DISI_ESIK 0, ARTIK_ESIK sabit', v.ZEMIN_DISI_ESIK == 0 and v.ARTIK_ESIK == ARTIK_BEKLENEN, f'{v.ZEMIN_DISI_ESIK} {v.ARTIK_ESIK}')
    def nokta(ara, n=1):  # sembolun sag kenarindan ara px uzakta n piksellik altin nokta
        B = B0.copy(); B[yc:yc + n, xm + ara] = ALTIN; return B.astype(np.float32)
    def dene(B, esik=None):
        eski = v.ZEMIN_DISI_ESIK
        if esik is not None:
            v.ZEMIN_DISI_ESIK = esik
        try:
            v.sembol_katmanlari(B, s204); return 'DUR yok'
        except SystemExit as e:
            return str(e)
        finally:
            v.ZEMIN_DISI_ESIK = eski
    for n in (1, 2):
        r = dene(nokta(10, n))
        kontrol(f'Z3 sembole 10 px yakin {n} piksel altin -> DUR', 'sembol disi altini siliyor' in r and v.SEMBOL_OLCUM['zemin_disi_altin_px'] == n, r[:90])
    for es in (1, 5):
        r = dene(nokta(10, 1), es)
        kontrol(f'Z3m mutasyon: esik {es} olunca Z3 DUR vermez (test bu mutasyonu yakalar)', 'sembol disi' not in r, r[:60])
    # Z4 sembol artigi: kartta 204'te olmayan ince kol (2 px, sembol kenarindan 24 px disari) -> silinmez, kalir -> DUR
    B = B0.copy(); cv2.line(B, (xm - 2, yc), (xm + 24, yc), ALTIN, 2); B = B.astype(np.float32)
    r = dene(B)
    kontrol('Z4 kartta ince sembol kolu (204te yok) -> DUR sembol artigi', 'sembol artigi' in r and v.SEMBOL_OLCUM['sembol_artigi_px'] > 0,
            f"{r[:110]} artik={v.SEMBOL_OLCUM.get('sembol_artigi_px')}")
    r = dene(harfli(60))
    kontrol('Z4b uzak harf sembol artigi sayilmaz (artik 0)', r == 'DUR yok' and v.SEMBOL_OLCUM['sembol_artigi_px'] == 0, f"{r[:60]} {v.SEMBOL_OLCUM.get('sembol_artigi_px')}")
    # Z6 maske kaynagi denetimi (maskeden bagimsiz): eski maske kaynagi (B renk + kutu) geri konunca kutudaki harf maskeye girer,
    # zemin/artik olcumu 0 cikar ama denetim DUR verir. Yeni kaynakla ayni kart gecer. (Gercek kaynak kaniti: PR, AQUARIUS_PISCES/LEO_SAGITTARIUS.)
    yeni_kaynak = v.kart_maske_kaynagi
    def eski_kaynak(B, g204, W):
        f = B.astype(np.float32); gg = (f[..., 2] - f[..., 0]) > 40
        m = np.zeros(B.shape[:2], np.uint8); m[560:940, 330:740] = gg[560:940, 330:740]; return m
    Bh = B0.copy(); cv2.rectangle(Bh, (xm + 30, yc - 6), (xm + 36, yc + 6), ALTIN, -1); Bh = Bh.astype(np.float32)
    kontrol('Z6 kutuda harf (sembolden 30 px): yeni maske kaynagi gecer', dene(Bh) == 'DUR yok' and v.SEMBOL_OLCUM['maske_kaynagi_kart_kucuk_bilesen'] == [])
    v.kart_maske_kaynagi = eski_kaynak
    try:
        r = dene(Bh); oz6 = dict(v.SEMBOL_OLCUM)
    finally:
        v.kart_maske_kaynagi = yeni_kaynak
    kontrol('Z6b eski maske kaynagi geri konunca -> DUR maske kaynagi ve kart kaynagi 204 disi (zemin disi 0 olsa da)',
            'maske kaynaginda sembol disi' in r and 'kart maske kaynagi kaynak 204 sembolunun disina' in r and oz6['zemin_disi_altin_px'] == 0,
            f"{r[:100]} zemin_disi={oz6['zemin_disi_altin_px']}")
    kontrol('Z6c sabitler: BIL_R 9, KUCUK_ORAN 0.10', v.BIL_R == 9 and v.KUCUK_ORAN == 0.10)
    g2 = np.zeros((200, 400), np.uint8); g2[50:150, 20:120] = 1; g2[80:110, 250:280] = 1   # iki buyuk parca (%9 -> kucuk sayilir) ve %23
    kk, bb = v.maske_kaynak_denetim(g2)
    kontrol('Z6d iki parcali sembol: parca en buyugun %9u -> kucuk; %23u -> buyuk (LEO_LIBRA gibi)', kk == [900] and bb == [10000], f'{kk} {bb}')
    g2[80:128, 250:298] = 1; kk, bb = v.maske_kaynak_denetim(g2)
    kontrol('Z6e iki buyuk parca gecer', kk == [] and bb == [10000, 2304], f'{kk} {bb}')
    # --- 3. tur (ORTA-A, DUSUK-A, DUSUK-B): cift basina sabit imza; birlesen harfler ---
    gs = (s204[..., 2] - s204[..., 0]) > 40; ys2, xs2 = np.where(gs); xm2, yc2 = int(xs2.max()), int(ys2.mean())
    alan = max(IMZA) * 0.055; hw = int(round(np.sqrt(alan)))   # ~%5.5'lik kare harf (iki bitisik = %11 > KUCUK_ORAN: goreli kural kacirir)
    def s204_harf(*xler):  # harf kaynak 204'te ve kartta (B, ayni sahne olcegi 0.6743) birlikte: kayit bozulmaz
        x = s204.copy(); Bx = B0.copy(); k = 0.6743
        bp = lambda px, py: (int(round(k * (px - 542.5) + 542.0)), int(round(k * (py - 751.0) + 756.7)))
        for x0 in xler:
            y0 = yc2 - hw // 2
            cv2.rectangle(x, (x0, y0), (x0 + hw - 1, y0 + hw - 1), ALTIN, -1)
            cv2.rectangle(Bx, bp(x0, y0), bp(x0 + hw - 1, y0 + hw - 1), ALTIN, -1)
        return x, Bx.astype(np.float32)
    def dene2(s_, B=None):
        if isinstance(s_, tuple):
            s_, B = s_
        try:
            v.sembol_katmanlari(B0.astype(np.float32) if B is None else B, s_); return 'DUR yok'
        except SystemExit as e:
            return str(e)
    x0 = xm2 + 70
    r = dene2(s204_harf(x0, x0 + hw + 6)); o7 = dict(v.SEMBOL_OLCUM)
    kontrol('Z7 kaynak 204 kutusunda 6 px aralikli iki bitisik ~%5.5 harf: goreli kural kacirir (kucuk yok), imza -> DUR', 'imzasi tabloyla ayni degil' in r and o7.get('maske_kaynagi_204_kucuk_bilesen') == [],
            f"{r[:110]} kucuk={o7.get('maske_kaynagi_204_kucuk_bilesen')}")
    r = dene2(s204_harf(xm2 + 5)); o8 = dict(v.SEMBOL_OLCUM)
    kontrol('Z8 sembole 5 px bitisik harf (sembolle birlesir) -> DUR imza', 'imzasi tabloyla ayni degil' in r, f"{r[:110]} zemin_disi={o8.get('zemin_disi_altin_px')}")
    r = dene2(s204_harf(x0)); o9 = dict(v.SEMBOL_OLCUM)
    kontrol('Z9 kaynak 204 kutusunda tek ayri harf -> 204 kolu (kk_204) DUR', 'maske kaynaginda sembol disi' in r and o9.get('maske_kaynagi_204_kucuk_bilesen'),
            f"{r[:150]} kk_204={o9.get('maske_kaynagi_204_kucuk_bilesen')}")
    # Z9b 204 kolu tek basina: kart kaynagi temiz sembol (kk_B bos), kaynak 204'te ayri harf (kk_204 dolu) -> 'maske kaynagi' DUR (if kk_B: mutasyonu yakalanir)
    yk = v.kart_maske_kaynagi
    v.kart_maske_kaynagi = lambda B, g204, W: yk(B, g204t, W)
    try:
        r = dene2(s204_harf(x0)); o9b = dict(v.SEMBOL_OLCUM)
    finally:
        v.kart_maske_kaynagi = yk
    kontrol('Z9b yalniz 204 kolunda kucuk bilesen -> DUR maske kaynagi', 'maske kaynaginda sembol disi' in r and o9b.get('maske_kaynagi_kart_kucuk_bilesen') == [] and o9b.get('maske_kaynagi_204_kucuk_bilesen'),
            f"{r[:80]} kk_B={o9b.get('maske_kaynagi_kart_kucuk_bilesen')} kk_204={o9b.get('maske_kaynagi_204_kucuk_bilesen')}")
    eski_cift = v.CIFT; v.CIFT = None
    try:
        r = dene2(s204)
    finally:
        v.CIFT = eski_cift
    kontrol('Z10 cift verilmezse -> DUR (imza tabloda yok)', 'tabloda yok' in r, r[:90])
    kontrol('Z10b temiz kaynak + cift imzasi -> gecer', dene2(s204) == 'DUR yok')
    import video15_esles_kayit as ek_
    kontrol('Z11 G204_KUTU sabit (520, 1000, 250, 830), iki modulde ayni', v.G204_KUTU == ek_.G204_KUTU == (520, 1000, 250, 830))
    tb = json.load(open(os.path.join(S, '..', '..', 'data', 'sosyal', 'video15_e3_sembol204.json'), encoding='utf8'))
    import csv
    tum = [x['cift'] for x in csv.DictReader(open(os.path.join(S, '..', '..', 'data', 'pod', 'pod78_ids.csv')))]
    kontrol('Z12 imza tablosu: 78 cift (pod78_ids ile ayni), BIL_R ve kutu kodla ayni, her imza bos degil',
            sorted(tb['cift']) == sorted(tum) and len(tum) == 78 and tb['BIL_R'] == v.BIL_R and tuple(tb['kutu']) == v.G204_KUTU and all(tb['cift'].values()))
    import tempfile as _tf
    with _tf.TemporaryDirectory() as d:
        v.SEMBOL_JSON = os.path.join(d, 'sembol.json')
        try:
            r = dene(harfli(10))
            j = json.load(open(v.SEMBOL_JSON))
        finally:
            v.SEMBOL_JSON = None
    kontrol('Z5 DUR olsa da sembol.json yazilir (zemin_disi_altin_px, sembol_artigi_px)', j['zemin_disi_altin_px'] > 0 and 'sembol_artigi_px' in j, str(j))


def kapi_karar_testleri():
    import video15_esles_kayit as ek
    e = lambda cx=540.0, cy=750.0, olcek=1.0, cc=0.99, m=True: dict(cx=cx, cy=cy, olcek=olcek, aci=0.0, cc=cc, maskeli=m)
    def satirlar(deg=None):
        sat = []
        for o in range(10, 30):
            r = {'cikti_kare': o, 'ekran': e(), 'ekran_maskesiz': e()}
            if 14 <= o < 20:
                r['kart'] = e(); r['tablo'] = e(); r['katman_merkez_fark_px'] = 0.3; r['katman_olcek_fark_yuzde'] = 0.1
            sat.append(r)
        for (o, a), x in (deg or {}).items():
            sat[o - 10][a] = x
        return sat
    K = lambda sat: ek.kapi_karar(sat, 15, 25)
    oz = K(satirlar())
    kontrol('G1 temel satirlar -> PASS', oz['kapi'] == 'PASS', str(oz.get('neden')))
    oz = K(satirlar({(18, 'ekran'): None}))
    kontrol('G2 pencere icinde olculemeyen ekran -> FAIL', oz['kapi'] == 'FAIL' and oz.get('olculemeyen_kare') == [18], str(oz.get('neden')))
    oz = K(satirlar({(16, 'kart'): None}))
    kontrol('G2b pencere icinde olculemeyen kart -> FAIL', oz['kapi'] == 'FAIL' and 16 in oz.get('olculemeyen_kare', []))
    oz = K(satirlar({(12, 'ekran'): None, (27, 'ekran'): None}))
    kontrol('G3 pencere disinda olculemeyen -> PASS ve json listesinde', oz['kapi'] == 'PASS' and oz['olculemeyen_kare_pencere_disi']['ekran'] == [12, 27],
            str(oz['olculemeyen_kare_pencere_disi']))
    oz = K(satirlar({(o, 'ekran'): e(m=False) for o in range(10, 30)}))
    kontrol('G4 kapiya maskesiz olcum beslenirse -> FAIL', oz['kapi'] == 'FAIL' and any('maskesiz' in n for n in oz['neden']), str(oz.get('neden')))
    oz = K(satirlar({(15, 'kart'): e(m=False)}))
    kontrol('G4b katman olcumu maskesizse -> FAIL', oz['kapi'] == 'FAIL')
    sat = satirlar({(21, 'ekran'): e(cx=542.5)})
    kontrol('G5 ekranda 2.5 px kayma -> FAIL', K(sat)['kapi'] == 'FAIL')
    sat = satirlar({(22, 'ekran'): e(olcek=1.012)})
    kontrol('G5b ekranda %1.2 olcek -> FAIL', K(sat)['kapi'] == 'FAIL')
    sat = satirlar(); sat[5]['katman_olcek_fark_yuzde'] = 1.2
    kontrol('G5c katman olcek farki %1.2 -> FAIL', K(sat)['kapi'] == 'FAIL')
    sat = satirlar({(o, 'ekran_maskesiz'): e(cx=546.0, olcek=1.02) for o in range(10, 30)})
    kontrol('G6 karar maskesiz alani kullanmaz: maskesiz kotu, maskeli iyi -> PASS', K(sat)['kapi'] == 'PASS')
    sat = satirlar({(21, 'ekran'): e(cx=543.0), (21, 'ekran_maskesiz'): e()})
    kontrol('G6b maskeli kotu, maskesiz iyi -> FAIL', K(sat)['kapi'] == 'FAIL')
    sat = [r for r in satirlar() if 'katman_merkez_fark_px' not in r]
    kontrol('G7 gecis karesi yok -> FAIL', K(sat)['kapi'] == 'FAIL')
    kontrol('G9 esikler sabit: ESIK_PX 2.0, ESIK_YUZDE 1.0', ek.ESIK_PX == 2.0 and ek.ESIK_YUZDE == 1.0, f'{ek.ESIK_PX} {ek.ESIK_YUZDE}')
    kontrol('G9b sinir: 2.0 px ve %1.0 PASS; 2.1 px ve %1.05 FAIL', ek.kapi_gecer(2.0, 1.0) and not ek.kapi_gecer(2.1, 0.0) and not ek.kapi_gecer(0.0, 1.05))
    kontrol('G9c kapi_karar sinir: ekranda 2.1 px kayma FAIL', K(satirlar({(21, 'ekran'): e(cx=542.1)}))['kapi'] == 'FAIL')
    kontrol('G9d kapi_karar sinir: ekranda %1.05 olcek FAIL', K(satirlar({(22, 'ekran'): e(olcek=1.0105)}))['kapi'] == 'FAIL')
    sat = satirlar(); sat[5]['katman_merkez_fark_px'] = 2.1
    kontrol('G9e kapi_karar sinir: katman merkez 2.1 px FAIL', K(sat)['kapi'] == 'FAIL')
    sat = satirlar(); sat[5]['katman_olcek_fark_yuzde'] = 1.05
    kontrol('G9f kapi_karar sinir: katman olcek %1.05 FAIL', K(sat)['kapi'] == 'FAIL')
    oz = K(satirlar({(23, 'ekran'): e(cc=0.85)}))
    kontrol('G8 pencerede dusuk cc isaretlenir', oz['ekran_cc_guvenilmez_kare'] == [23] and oz['cc_taban'] == ek.CC_TABAN, str(oz.get('ekran_cc_guvenilmez_kare')))
    src = open(os.path.join(S, 'video15_esles_kapi.py'), encoding='utf8').read()
    kontrol('G8b video15_esles_kapi.py karari ek.kapi_karar ve ek.olcer ile verir (kendi karar kodu yok)',
            src.count('ek.kapi_karar(sat,') == 1 and src.count('ek.olcer(') == 1 and 'kapi_gecer' not in src and not re.search(r"\[.kapi.\]\s*=[^=]", src))


def kapi_betik_cikis_testi():
    """video15_esles_kapi.py butun olarak (runpy) sahte video15_e3, sahte VideoCapture ve sahte sembol_olc ile kosar; son cikis kodu denetlenir."""
    import runpy, types, cv2
    import video15_esles_kayit as ek
    KES, B_CIK, ITME, GEC = 15, 174, 8, 30
    son = B_CIK + GEC + 8 - KES
    sahte = types.ModuleType('video15_e3')
    sahte.KES, sahte.B_CIK, sahte.ITME, sahte.GEC = KES, B_CIK, ITME, GEC
    kare = lambda: np.zeros((960, 770, 3), np.uint8)
    sahte.sabit_kareler = lambda k: {204: np.zeros((1920, 1080, 3), np.float32)}
    sahte.b_sahnesi = lambda s_: np.zeros((960, 770, 3), np.float32)
    sahte.sembol_katmanlari = lambda B, s204: (np.eye(2, 3), B, B)
    sahte.kart_sembol = lambda kat, e_: np.zeros((960, 770, 3), np.float32)
    def plan(f):
        o = f - KES
        if B_CIK - KES - 4 <= o < B_CIK - KES + GEC:
            return [(('Bs', 0.5), 0.5), (200.25, 0.5)]
        return [('B', 1.0)]
    sahte.plan = plan
    durum = {}
    class Cap:
        def __init__(self, yol):
            self.yol, self.i = yol, 0
        def read(self):
            i = self.i; self.i += 1
            if self.yol.endswith('k.mp4'):
                if i > 201:
                    return False, None
                return True, (kare() if i >= 200 else np.zeros((1, 1, 3), np.uint8))
            if i > son:
                return False, None
            f = kare(); f[0, 0, 0] = durum.get('kayma', {}).get(i, 0); return True, f
    def olc_sahte(s204, fr, hmaske=None, ilk=None):
        return dict(cx=540.0 + float(np.asarray(fr)[0, 0, 0]) / 10, cy=750.0, olcek=1.0, aci=0.0, cc=0.99, W=np.eye(2, 3), maskeli=hmaske is not None)
    eski = (sys.modules.get('video15_e3'), cv2.VideoCapture, ek.sembol_olc, ek.hmaske_yap, sys.argv)
    sonuc = {}
    with tempfile.TemporaryDirectory() as d:
        try:
            sys.modules['video15_e3'] = sahte; cv2.VideoCapture = Cap; ek.sembol_olc = olc_sahte; ek.hmaske_yap = lambda s204: np.ones((1920, 1080), np.float32)
            for ad, kay in (('iyi', {}), ('kotu', {B_CIK - KES + 10: 25})):
                durum['kayma'] = kay
                sys.argv = ['video15_esles_kapi.py', os.path.join(d, 'y.mp4'), os.path.join(d, ad), os.path.join(d, 'k.mp4')]
                try:
                    import contextlib, io
                    with contextlib.redirect_stdout(io.StringIO()):
                        runpy.run_path(os.path.join(S, 'video15_esles_kapi.py'), run_name='__main__')
                    sonuc[ad] = 'cikis yok'
                except SystemExit as e:
                    sonuc[ad] = e.code
                sonuc[ad + '_json'] = json.load(open(os.path.join(d, ad, 'esles_kapi.json')))['ozet'].get('kapi') if os.path.exists(os.path.join(d, ad, 'esles_kapi.json')) else None
        finally:
            m, cv2.VideoCapture, ek.sembol_olc, ek.hmaske_yap, sys.argv = eski
            if m is None:
                sys.modules.pop('video15_e3', None)
            else:
                sys.modules['video15_e3'] = m
    kontrol('B1 kapi betigi butun: iyi -> cikis 0 ve json PASS; 2.5 px kayma -> cikis 1 ve json FAIL (esik asimi yolu, son satir)',
            sonuc.get('iyi') == 0 and sonuc.get('iyi_json') == 'PASS' and sonuc.get('kotu') == 1 and sonuc.get('kotu_json') == 'FAIL', str(sonuc))


def olcer_testi():
    import video15_esles_kayit as ek
    asil = ek.sembol_olc; cagri = []
    def sahte(s204, fr, hmaske=None, ilk=None):
        cagri.append(ilk)
        if fr == 'iyi':
            return dict(cx=1.0, cy=1.0, olcek=1.0, aci=0.0, cc=0.99, W='W1', maskeli=hmaske is not None)
        if fr == 'zor' and ilk is not None:
            return dict(cx=2.0, cy=2.0, olcek=1.0, aci=0.0, cc=0.95, W='W2', maskeli=hmaske is not None)
        return None
    ek.sembol_olc = sahte
    try:
        o = ek.olcer(None, 'HM')
        a = o('iyi', 'ekran'); b = o('zor', 'ekran'); c = o('bos', 'ekran'); d = o('zor', 'baska')
    finally:
        ek.sembol_olc = asil
    kontrol('O1 olcer: yakinsamazsa onceki W ile yeniden dener; olmazsa None; anahtarlar ayri',
            a and a['maskeli'] and 'W' not in a and b and b['cx'] == 2.0 and cagri[2] == 'W1' and c is None and d is None, str(cagri))


def main():
    with tempfile.TemporaryDirectory() as t:
        ses_testleri(t); plan_testleri(); egri_testi(t); esles_olcum_testleri(); zemin_kapisi_testleri(); kapi_karar_testleri(); olcer_testi(); kapi_betik_cikis_testi()
    bas = sum(1 for _, o in SONUC if not o)
    print(f'{len(SONUC) - bas}/{len(SONUC)} PASS')
    sys.exit(1 if bas else 0)


if __name__ == '__main__':
    main()
