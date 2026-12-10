#!/usr/bin/env python3
"""Mutasyon denemesi (Merkez 10 Ara, madde d): kapi ya da esik bozulunca ilgili test kirilmali.
Her mutasyon: depo dosyalarinin gecici kopyasinda TEK degisiklik (metin tam bir kez eslesmeli), ilgili test alt surecte kosar,
beklenen: test cikis kodu != 0. Mutasyonsuz kopyada tum testler 0 donmeli (taban). Ag kullanilmaz (testler agi kendisi kapatir).
Kullanim: MOTOR_KOK=<motor_gpt> python3 -I scripts/common/mutasyon_sembol_alfa.py
Cam mutasyonlari (leke_sil ortak, A1 kirpma sinamasi) camstd main'e girince eklenecek (camstd 71ff6ae ile main'den geri alindi).
Cikis 0 = taban PASS ve her mutasyon testi kirdi."""
import os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__)); KOK = os.path.dirname(os.path.dirname(HERE))
KOPYA = ['scripts/common', 'scripts/standee', 'data/standee', 'standee_varlik', 'data/pod/pod78_ids.csv']
T_ORTAK = 'scripts/common/test_sembol_alfa.py'
T_TOPLU = 'scripts/standee/test_standee_toplu.py'
SA = 'scripts/common/sembol_alfa.py'; TOP = 'scripts/standee/standee_toplu.py'
KAB = 'data/standee/sembol_kenar_kabul.json'
ISCI = int(os.environ.get('MUT_ISCI', '3'))

MUT = [
    ('M01 kenar esigi gevsetildi 60 -> 200', SA, 'KENAR_ESIK_PX = 60 ', 'KENAR_ESIK_PX = 200 ', T_ORTAK),
    ('M02 kenar esigi 60 -> 55', SA, 'KENAR_ESIK_PX = 60 ', 'KENAR_ESIK_PX = 55 ', T_ORTAK),
    ('M03 sinir esitligi <= -> <', SA, 'abs(fark[ad]) <= KENAR_ESIK_PX', 'abs(fark[ad]) < KENAR_ESIK_PX', T_ORTAK),
    ('M04 sag kenar sinanmiyor', SA, "SINANAN = ('sol', 'ust', 'sag')", "SINANAN = ('sol', 'ust')", T_ORTAK),
    ('M05 ust kenar sinanmiyor', SA, "SINANAN = ('sol', 'ust', 'sag')", "SINANAN = ('sol', 'sag')", T_ORTAK),
    ('M06 alt kenar da sinaniyor', SA, "SINANAN = ('sol', 'ust', 'sag')", "SINANAN = ('sol', 'ust', 'sag', 'alt')", T_ORTAK),
    ('M07 merkez tabanli dy', SA, '    return all(abs(fark[ad]) <= KENAR_ESIK_PX for ad in SINANAN)',
     "    return abs(fark['sol']) <= KENAR_ESIK_PX and abs(fark['sag']) <= KENAR_ESIK_PX and abs((fark['ust'] + fark['alt']) / 2) <= KENAR_ESIK_PX", T_ORTAK),
    ('M08 poster olcegi 3.6 -> 3.5', SA, 'POSTER_OLCEK = 7200 / 2000', 'POSTER_OLCEK = 3.5', T_ORTAK),
    ('M09 kabul olcumu sinanmiyor', SA, 'return v is not None and all(abs(fark[ad] - v[ad]) <= KABUL_TOLERANS_PX for ad in KABUL_ALANLAR)',
     'return v is not None', T_ORTAK),
    ('M10 kabul cifti PASS olunca da kabul', SA, "durum[c] = 'KABUL' if (not gec and kabul_uyar_mi(c, f, kabul)) else 'FAIL'",
     "durum[c] = 'KABUL' if kabul_uyar_mi(c, f, kabul) else ('PASS' if gec else 'FAIL')", T_ORTAK),
    ('M11 kabul toleransi 4 -> 400', SA, 'KABUL_TOLERANS_PX = 4 ', 'KABUL_TOLERANS_PX = 400 ', T_ORTAK),
    ('M12 kabul listesinde kayitli olcum bozuldu', KAB, '"sag": -179.5', '"sag": -100.0', T_ORTAK),
    ('M13 leke siniri 100 -> 10', SA, 'LEKE_PX = 100 ', 'LEKE_PX = 10 ', T_ORTAK),
    ('M14 leke siniri 100 -> 101', SA, 'LEKE_PX = 100 ', 'LEKE_PX = 101 ', T_ORTAK),
    ('M15 leke 4-komsu -> 8-komsu', SA, 'connectivity=4', 'connectivity=8', T_ORTAK),
    ('M16 leke alfa esigi 8 -> 0', SA, 'LEKE_ALFA = 8 ', 'LEKE_ALFA = 0 ', T_ORTAK),
    ('M17 kirpma sinamasi her zaman esit', SA, '    return k == bek, bek', '    return True, bek', T_ORTAK),
    ('M18 standee G5 yok sayildi', TOP, "    kapi['G5'] = g5 == 'PASS'", "    kapi['G5'] = True", T_TOPLU),
    ('M19 standee KABUL diger kapilari sormuyor', TOP, "('KABUL' if diger and g5 == 'KABUL' else 'FAIL')", "('KABUL' if g5 == 'KABUL' else 'FAIL')", T_TOPLU),
    ('M20 standee referans lekesi silinmiyor', TOP, "    return Image.fromarray(SA.leke_sil(np.array(im.convert('L'))))", "    return im.convert('L')", T_TOPLU),
    # inceleme bulgusu 1 (main yolu) ve 2 (kabul kapsami)
    ('M24 standee G5 olcumu sifir', TOP, '    return SA.kenar_farki(SA.katman_kutusu(bilgi), SA.tasarim_kutusu(c, yerlesim, cember))',
     '    return dict(sol=0.0, ust=0.0, sag=0.0, alt=0.0)', T_TOPLU),
    ('M25 standee kosu karari FAIL saymiyor', TOP, "    kalan = [c for c in cl if sonuc.get(c, {}).get('sonuc') not in ('PASS', 'KABUL')]", '    kalan = []', T_TOPLU),
    ('M26 standee motor koku bir ust', TOP, 'os.path.dirname(os.path.dirname(os.path.abspath(ana)))', 'os.path.dirname(os.path.abspath(ana))', T_TOPLU),
    ('M27 standee kapilar varsayilan kabul dolu', TOP, 'kabul = SA.BOS_KABUL if kabul is None else kabul', "kabul = SA.kabul_yukle(urun='standee') if kabul is None else kabul", T_TOPLU),
    ('M28 CLI varsayilan kabul dolu (yeni urun)', SA, 'kabul_yukle(a.kabul, urun=a.urun) if a.kabul else BOS_KABUL', "kabul_yukle(a.kabul or KABUL_YOLU, urun=a.urun or 'standee')", T_ORTAK),
    ('M29 kabul kapsam denetimi kaldirildi', SA, "    if not urun or d.get('kapsam', {}).get('urun') != urun:", '    if False:', T_ORTAK),
    ('M30 bagimsiz tahmin: sag kayma ham kutudan', SA, 'sag=round((t[2] - r[2]) * s, 1)', 'sag=0.0', T_ORTAK),
    # 2. tur bulgulari: main baglantisi ve CLI bayraklari
    ('M31 standee main G5 olcumu sifir', TOP, 'g5=g5_olc(c, bil, yerlesim, cember))', 'g5=dict(sol=0.0, ust=0.0, sag=0.0, alt=0.0))', T_TOPLU),
    ('M32 standee main cikis kodu hep 0', TOP, '    sys.exit(rc)', '    sys.exit(0)', T_TOPLU),
    ('M33 standee main kabul kapsamsiz', TOP, "kabul = SA.kabul_yukle(a.kabul, urun='standee')", "kabul = SA.json.load(open(a.kabul, encoding='utf-8'))", T_TOPLU),
    ('M34 CLI --urun tek basina kabul ediliyor', SA, '    if bool(a.kabul) != bool(a.urun):', '    if a.kabul and not a.urun:', T_ORTAK),
    # Merkez 10 Ara incelemesi (head b80ec0a): kacan mutasyonlar
    ('M35 kabul toleransi 4 -> 20', SA, 'KABUL_TOLERANS_PX = 4 ', 'KABUL_TOLERANS_PX = 20 ', T_ORTAK),
    ('M36 kabul toleransi 4 -> 130', SA, 'KABUL_TOLERANS_PX = 4 ', 'KABUL_TOLERANS_PX = 130 ', T_ORTAK),
    ('M37 kabul yalniz sag kenarda sinaniyor', SA, 'KABUL_TOLERANS_PX for ad in KABUL_ALANLAR)', "KABUL_TOLERANS_PX for ad in ('sag',))", T_ORTAK),
    ('M38 kenar kapisi yalniz sag', SA, "SINANAN = ('sol', 'ust', 'sag')", "SINANAN = ('sag',)", T_ORTAK),
    ('M39 yerlesim78 disi cift atlaniyor', SA, "            raise KeyError(f'{c} yerlesim78.json icinde yok')", '            continue', T_ORTAK),
    ('M40 kabul eksik alan denetimi yok', SA, "            raise ValueError(f'kabul kaydi eksik: {c}')", '            pass', T_ORTAK),
    ('M41 kabul ozet sabiti denetlenmiyor', SA, '    if oz != KABUL_OZET:', '    if False:', T_ORTAK),
    ('M42 kabul cift kumesi denetlenmiyor', SA, "    if set(d['ciftler']) != KABUL_CIFTLER:", '    if False:', T_ORTAK),
]


def kopya_kur(hedef):
    for r in KOPYA:
        k = os.path.join(KOK, r); h = os.path.join(hedef, r)
        if os.path.isdir(k):
            shutil.copytree(k, h, ignore=shutil.ignore_patterns('__pycache__'))
        elif os.path.isfile(k):
            os.makedirs(os.path.dirname(h), exist_ok=True); shutil.copy2(k, h)


def kos(kok, test):
    r = subprocess.run([sys.executable, '-I', os.path.join(kok, test)], capture_output=True, text=True, timeout=900, cwd=kok)
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:] or ['']


def main():
    for v in ('MOTOR_KOK',):
        if not os.environ.get(v):
            print(f'DUR: {v} gerekli'); return 2
    t0 = time.time(); tmp = tempfile.mkdtemp(prefix='mut_')
    taban = os.path.join(tmp, 'taban'); kopya_kur(taban)
    ok = True
    for test in (T_ORTAK, T_TOPLU):
        rc, son = kos(taban, test)
        print(f'TABAN {test} rc={rc} {son[0]}'); ok &= rc == 0
    if not ok:
        print('DUR: mutasyonsuz taban FAIL'); return 1
    sonuc = []
    def tek(i, ad, dosya, eski, yeni, test):
        d = os.path.join(tmp, f'm{i:02d}'); kopya_kur(d)
        p = os.path.join(d, dosya); b = open(p, 'rb').read().decode('utf-8')
        n = b.count(eski)
        if n != 1:
            return ad, False, f'HATA metin {n} kez eslesti', None
        open(p, 'wb').write(b.replace(eski, yeni).encode('utf-8'))
        rc, son = kos(d, test)
        shutil.rmtree(d, ignore_errors=True)
        return ad, rc != 0, f'[{os.path.basename(test)} rc={rc}] {son[0][:90]}', rc
    from concurrent.futures import ThreadPoolExecutor, as_completed
    with ThreadPoolExecutor(ISCI) as ex:                    # her mutasyon ayri kopya + ayri surec; tepe bellek ~1 GB / isci
        fs = [ex.submit(tek, i, *m) for i, m in enumerate(MUT, 1)]
        for j, f in enumerate(as_completed(fs), 1):
            ad, kirildi, ek, rc = f.result(); sonuc.append(kirildi)
            gecen = time.time() - t0
            print(f'{"KIRILDI" if kirildi else "KIRILMADI"} {ad} {ek}  ({j}/{len(MUT)}, {gecen:.0f} sn, kalan ~{gecen / j * (len(MUT) - j):.0f} sn)', flush=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'\nMUTASYON {sum(sonuc)}/{len(sonuc)} kirildi')
    return 0 if all(sonuc) else 1


if __name__ == '__main__':
    sys.exit(main())
