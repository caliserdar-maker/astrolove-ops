"""kaynak_kes.py mutasyon denemesi (PR #104 kapi duzeltmesi, 9 Ara; CLAUDE.md KALITE KURALLARI 5: kod bozuldugunda test FAIL vermeli).
Her mutasyon kaynak_kes.py'nin gecici kopyasinda (scripts/burc12 + sosyal/pin_v6) uygulanir, test_kaynak_kes.py ILK_FAIL_DUR=1 ile kosulur.
Cikis 0 = mutasyon YAKALANDI (test FAIL verdi); 1 = KACTI ya da mutasyon metni bulunamadi. Ag yok (test ag kapatir).
M0 = KONTROL (inceleme v3 DUSUK-4): ayni gecici duzende MUTASYONSUZ kosu; test PASS (cikis 0) vermeli, yoksa yakalamalar sahte olabilir.
M14-M17: esik gevsetmeleri (eski degerler); DAVRANIS testleri (sabit testinden ONCE) yakalamali, ilk FAIL satiri bunu gosterir.
Kullanim: python mutasyon_kaynak_kes.py <M0..M19 | liste>"""
import os, shutil, subprocess, sys, tempfile

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MUT = {
    'M0': ('KONTROL: mutasyon yok', None, None),
    'M1': ('dE kosulu silindi', "dE2000=d is not None and d <= ESIK_DE,", "dE2000=True,"),
    'M2': ('alfa hep 255', "a = np.clip((img[..., 0] - bg[..., 0] - 4.0) / 40.0, 0, 1)", "a = np.ones(img.shape[:2], np.float32)"),
    'M3': ('kesit payi 36->400', "PAD = 36 ", "PAD = 400 "),
    'M4': ('piksel esitligi hep True', "esit = geri.shape == kay.shape and bool(np.array_equal(geri, kay))", "esit = True"),
    'M5a': ('poster IoU esigi 0,50', "ESIK_IOU, ESIK_DE = 0.90, 2.0", "ESIK_IOU, ESIK_DE = 0.50, 2.0"),
    'M5b': ('katman IoU esigi 0,50', "ESIK_IOU_K = 0.89", "ESIK_IOU_K = 0.50"),
    'M6': ('DUR isaret normal klasore', "'tek_isaret' if kapi == 'GECTI' else 'tek_isaret_DUR'", "'tek_isaret'"),
    'M7': ('bos manifest GECTI', "r['manifest_ayni'] is True", "r['manifest_ayni'] is not False"),
    'M8': ('kip kontrolu yok', "and kip == 'RGBA'", ""),
    'M9': ('kenar esigi 255', "KENAR, ESIK_KENAR = 10, 1.0", "KENAR, ESIK_KENAR = 10, 255.0"),
    'M10': ('kutu esigi 10', "ESIK_KUTU = 0.02", "ESIK_KUTU = 10.0"),
    'M11': ('fazla leke kapisi yok', "fazla_leke=o['fazla_leke'] <= ESIK_LEKE,", "fazla_leke=True,"),
    'M12': ('altin payi kapisi yok', "altin_pay=o['altin_pay'] >= ESIK_PAY,", "altin_pay=True,"),
    'M13': ('kutu referansi eski (7200 kendi kutusu)', "kutu_fark=kutu_fark(L, rk)", "kutu_fark=kutu_fark(L, bil['kutu_2000'])"),
    'M14': ('kenar esigi eski 5,0', "KENAR, ESIK_KENAR = 10, 1.0", "KENAR, ESIK_KENAR = 10, 5.0"),
    'M15': ('altin payi esigi 10', "ESIK_PAY = 24", "ESIK_PAY = 10"),
    'M16': ('fazla leke esigi 25', "FARK_ALFA, ACMA, ESIK_LEKE = 32, 2, 8", "FARK_ALFA, ACMA, ESIK_LEKE = 32, 2, 25"),
    'M17': ('katman IoU esigi eski 0,85', "ESIK_IOU_K = 0.89", "ESIK_IOU_K = 0.85"),
    'M18': ('renk orani kapisi yok', "renk=o.get('renk_oran') is not None and o['renk_oran'] <= ESIK_RENK)", "renk=True)"),
    'M19': ('renk orani esigi 0,10', "RENK_DE, ESIK_RENK = 15.0, 0.02", "RENK_DE, ESIK_RENK = 15.0, 0.10"),
}


def main():
    if sys.argv[1:] == ['liste']:
        print(' '.join(MUT)); return 0
    m = sys.argv[1]; ad, o, n = MUT[m]
    src = open(os.path.join(KOK, 'scripts', 'burc12', 'kaynak_kes.py'), encoding='utf-8').read()
    if o is None:
        o = n = ''
    elif src.count(o) != 1:
        print(f'{m} {ad}: mutasyon metni {src.count(o)} kez bulundu (1 olmali) -> DUR'); return 1
    with tempfile.TemporaryDirectory() as d:
        for p in (('scripts', 'burc12'), ('sosyal', 'pin_v6')):
            shutil.copytree(os.path.join(KOK, *p), os.path.join(d, *p), ignore=shutil.ignore_patterns('__pycache__'))
        open(os.path.join(d, 'scripts', 'burc12', 'kaynak_kes.py'), 'w', encoding='utf-8', newline='\n').write(src.replace(o, n) if o else src)
        r = subprocess.run([sys.executable, os.path.join(d, 'scripts', 'burc12', 'test_kaynak_kes.py')], capture_output=True, text=True,
                           encoding='utf-8', errors='replace', env=dict(os.environ, ILK_FAIL_DUR='1'))
    ilk = next((l for l in r.stdout.splitlines() if l.startswith('FAIL')), r.stderr.strip()[-200:] or '-')
    if m == 'M0':
        son = (r.stdout.strip().splitlines() or ['-'])[-1]
        print(f"{m} {ad}: test cikis {r.returncode} -> {'KONTROL TEMIZ' if r.returncode == 0 else 'KONTROL BOZUK'} | {son} | ilk FAIL: {ilk}")
        return 0 if r.returncode == 0 else 1
    yak = r.returncode != 0
    print(f"{m} {ad}: test cikis {r.returncode} -> {'YAKALANDI' if yak else 'KACTI'} | ilk FAIL: {ilk}")
    return 0 if yak else 1


if __name__ == '__main__':
    sys.exit(main())
