#!/usr/bin/env python3
"""O1 (plan 2.1, 4 Ara 2026): kapi FAIL'de ya da kapi sonucu yokken musteri dosyasi (AstroLoveArt_*) Drive'a gitmez.

(a) Y2: siparis-giris.yml 'yeni' isi "Drive'a yaz" adiminin GERCEK metni (yml'den okunur) bash -e ile sahte rclone'la kosar.
(c) Y3: siparis-dijital.yml 'paket' isi "Drive (TEMP/SIPARIS_ISIM/DIJITAL/<receipt>)" adiminin gercek metni (PDF_RC env'i).
Sayilan: sahte rclone'un Drive'a kopyaladigi, adi "AstroLoveArt_" ile BASLAYAN dosya (K2 olcutu). Bilinen PASS + bilinen FAIL.

Sahte rclone (copy / move / lsl / mkdir) filtreyi rclone belgesine gore uygular (https://rclone.org/filtering/): kurallar sirayla,
ilk eslesen kazanir; rclone (fs/filter NewFilter) once tum --include'lari, sonra --exclude'lari ekler (komut satiri sirasi
degil); herhangi bir --include varsa sona ortuk --exclude "/**" eklenir; "/" ile baslayan desen yalniz kokte, digerleri
yolun sonundan eslesir; "*" "/" disinda her sey, "**" her sey. Bu davranis asagida belgedeki orneklerle ayrica sinanir (sahte_oz_test).
Bilinmeyen bayrak / alt komut = sahte arac DUR (cikis 97, test FAIL). AG YOK: soket kapali, curl / gh / wget sahte (cagrilirsa FAIL).
Kullanim: python3 scripts/siparis_dijital/test_o1_drive_adimi.py -> SONUC n/n PASS (cikis 1 = FAIL)."""
import json, os, re, socket, stat, subprocess, sys, tempfile, urllib.request
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError('gercek ag acilmaya calisildi')


socket.socket = _ag_yok
socket.create_connection = _ag_yok
urllib.request.urlopen = _ag_yok

import yaml  # noqa: E402

KOK = Path(__file__).resolve().parents[2]
WF = KOK / '.github' / 'workflows'
sonuc = []


def k(ad, kosul, ayr=''):
    sonuc.append(bool(kosul))
    print(('PASS ' if kosul else 'FAIL ') + ad + ('' if kosul else f'  [{ayr}]'), flush=True)


SAHTE_RCLONE = r'''
import os, re, sys
from pathlib import Path
LOG = Path(os.environ['SAHTE_LOG'])
def yaz(s):
    with LOG.open('a') as f: f.write(s + '\n')
def dur(s):
    yaz('DUR\t' + s); print('sahte rclone DUR: ' + s, file=sys.stderr); sys.exit(97)
def desen(p):
    kok = p.startswith('/'); p = p.lstrip('/')
    r, i = '', 0
    while i < len(p):
        if p.startswith('**', i): r += '.*'; i += 2
        elif p[i] == '*': r += '[^/]*'; i += 1
        elif p[i] == '?': r += '[^/]'; i += 1
        else: r += re.escape(p[i]); i += 1
    return re.compile(('^' if kok else '(^|.*/)') + r + '$')
def secilir(rel, kurallar):
    for tur, rx in kurallar:
        if rx.match(rel): return tur == '+'
    return True
a = sys.argv[1:]
if not a: dur('arguman yok')
alt, a = a[0], a[1:]
poz, inc_k, exc_k, derinlik = [], [], [], None
DEGERLI = {'--transfers', '--drive-chunk-size', '--stats'}
BAYRAK = {'-q', '-v', '--stats-one-line'}
i = 0
while i < len(a):
    x = a[i]
    if x in ('--include', '--exclude'):
        (inc_k if x == '--include' else exc_k).append(desen(a[i + 1])); i += 2
    elif x == '--max-depth': derinlik = int(a[i + 1]); i += 2
    elif x in DEGERLI: i += 2
    elif x in BAYRAK: i += 1
    elif x.startswith('-'): dur('bilinmeyen bayrak ' + x)
    else: poz.append(x); i += 1
kurallar = [('+', r) for r in inc_k] + [('-', r) for r in exc_k] + ([('-', desen('/**'))] if inc_k else [])
if alt in ('copy', 'move', 'sync'):
    if len(poz) != 2: dur('copy/move iki yol ister')
    src, dst = poz
    s = Path(src)
    if ':' in src:
        yaz(f'{alt.upper()}_UZAK\t{src}\t{dst}'); sys.exit(0)
    if not s.exists(): print('directory not found', file=sys.stderr); sys.exit(3)
    dosyalar = [s] if s.is_file() else sorted(p for p in s.rglob('*') if p.is_file())
    for f in dosyalar:
        rel = f.name if s.is_file() else f.relative_to(s).as_posix()
        if derinlik is not None and rel.count('/') + 1 > derinlik: continue
        if secilir(rel, kurallar): yaz(f'{alt.upper()}\t{dst}\t{rel}')
elif alt in ('lsl', 'mkdir'):
    yaz(f'{alt.upper()}\t' + ' '.join(poz))
else:
    dur('bilinmeyen alt komut ' + alt)
'''


def bin_kur(d):
    b = d / '_bin'; b.mkdir()
    (b / 'sahte_rclone.py').write_text(SAHTE_RCLONE)
    (b / 'rclone').write_text(f'#!/bin/bash\nexec {sys.executable} -I "{b}/sahte_rclone.py" "$@"\n')
    for ag in ('curl', 'gh', 'wget'):                    # dis aga cikan arac cagrilirsa iz birakir ve dusurur
        (b / ag).write_text(f'#!/bin/bash\necho "AG\t{ag} $*" >> "$SAHTE_LOG"; exit 99\n')
    for f in b.iterdir():
        f.chmod(f.stat().st_mode | stat.S_IEXEC)
    return b


def adim_metni(dosya, is_adi, ad_bas):
    y = yaml.safe_load((WF / dosya).read_text())
    for s in y['jobs'][is_adi]['steps']:
        if str(s.get('name', '')).startswith(ad_bas):
            return s
    raise SystemExit(f'HATA adim yok: {dosya} {is_adi} {ad_bas}')


def kos(metin, cwd, env_ek, d):
    log = d / '_rclone.log'
    if log.exists():
        log.unlink()
    log.touch()
    sf = d / '_ozet.md'
    sf.write_text('')
    env = {k_: v for k_, v in os.environ.items() if k_ not in ('KAPI_RC', 'HALKA_RC', 'HALKA_DUZELT', 'PDF_RC')}
    env.update(PATH=f"{d / '_bin'}:{os.environ['PATH']}", SAHTE_LOG=str(log), GITHUB_STEP_SUMMARY=str(sf),
               HTTPS_PROXY='http://127.0.0.1:9', HTTP_PROXY='http://127.0.0.1:9')
    env.update(env_ek)
    env = {k_: v for k_, v in env.items() if v is not None}   # None = degisken tanimsiz
    betik = d / '_adim.sh'
    betik.write_text(metin)
    r = subprocess.run(['bash', '--noprofile', '--norc', '-e', str(betik)], cwd=cwd, env=env, capture_output=True, text=True)
    satir = [x.split('\t') for x in log.read_text().splitlines() if x]
    yuklenen = [x[2] for x in satir if x[0] in ('COPY', 'SYNC', 'MOVE') and len(x) == 3]
    return r, satir, yuklenen, sf.read_text()


def ast_sayisi(yuklenen):
    return sum(1 for y in yuklenen if Path(y).name.startswith('AstroLoveArt_'))


def sahte_oz_test(d):
    """Sahte rclone filtresi rclone belgesindeki orneklerle (https://rclone.org/filtering/ 'Pattern syntax', 'Include')."""
    src = d / '_oz'; (src / 'alt').mkdir(parents=True)
    for f in ('file.jpg', 'alt/file.jpg', 'KAPI.json', 'alt/KAPI.json', 'OZET.json', 'x.pdf'):
        (src / f).write_text('x')
    def c(*bay):
        r, _, y, _ = kos(f'rclone copy {src} uzak: ' + ' '.join(bay) + '\n', d, {}, d)
        return sorted(y)
    k('sahte: "/file.jpg" yalniz kokte', c('--include', '/file.jpg') == ['file.jpg'], c('--include', '/file.jpg'))
    k('sahte: "*.jpg" her derinlikte', c('--include', '"*.jpg"') == ['alt/file.jpg', 'file.jpg'], c('--include', '"*.jpg"'))
    k('sahte: include varsa ortuk exclude **', c('--include', 'x.pdf') == ['x.pdf'], c('--include', 'x.pdf'))
    k('sahte: --max-depth 1 alt klasoru almaz', c('--max-depth', '1', '--include', 'KAPI.json', '--exclude', '"*"') == ['KAPI.json'])
    k('sahte: filtresiz hepsi', len(c()) == 6, c())
    k('sahte: --exclude once yazilsa da include once islenir (rclone)', c('--exclude', '"*.json"', '--include', 'KAPI.json')
      == ['KAPI.json', 'alt/KAPI.json'], c('--exclude', '"*.json"', '--include', 'KAPI.json'))
    r, s, _, _ = kos(f'rclone copy {src} uzak: --bilinmeyen\n', d, {}, d)
    k('sahte: bilinmeyen bayrak DUR', r.returncode != 0 and any(x[0] == 'DUR' for x in s), r.returncode)


# ---------------------------------------------------------------- (a) Y2 siparis-giris "Drive'a yaz"
def y2_kur(d, renk):
    t = d / 'is'
    if t.exists():
        subprocess.run(['rm', '-rf', str(t)], check=True)
    t.mkdir()
    (t / 'KAPI.json').write_text('{}'); (t / 'siparis.json').write_text('{}')
    if renk == 'MIDNIGHT_BLUE':                          # kapilar eski adla (adim Midnight_Blue ile yeniden adlandirir)
        for f in ('AstroLoveArt_Cancer_Libra_5x7.jpg', 'AstroLoveArt_Cancer_Libra_5x7_Preview.jpg', 'AstroLoveArt_Cancer_Libra_2000.jpg'):
            (t / f).write_bytes(b'jpg')
        (t / 'halka').mkdir()
        (t / 'halka' / 'HALKA_KAPI_baski.json').write_text('{}'); (t / 'halka' / 'KONTROL_baski.jpg').write_bytes(b'j')
    else:
        rd = t / renk; rd.mkdir()
        rn = '_'.join(w.capitalize() for w in renk.split('_'))
        for f in (f'AstroLoveArt_Cancer_Libra_{rn}.jpg', f'AstroLoveArt_Cancer_Libra_{rn}_5x7.jpg',
                  f'AstroLoveArt_Cancer_Libra_{rn}_5x7_Preview.jpg'):
            (rd / f).write_bytes(b'jpg')
    return t


def y2(d):
    s = adim_metni('siparis-giris.yml', 'yeni', "Drive'a yaz")
    sn = adim_metni('siparis-giris.yml', 'yeni', 'Sonuc')
    k('Y2 Sonuc adimi if yok (onceki adim dusunce atlanir = is FAIL)', 'if' not in sn, sn.get('if'))
    k("Y2 adim if: always() (FAIL'de de kosar)", str(s.get('if', '')).strip() == 'always()', s.get('if'))
    m0 = s['run']
    k('Y2 adim metninde ${{ }} ifadesi yok', '${{' not in m0)

    def metin(t):
        m = re.sub(r'/tmp/is(?=[/\s"]|$)', str(t), m0)
        assert '/tmp/is' not in m.replace(str(t), ''), 'yol degisimi eksik'
        return m

    taban = dict(CIFT='CANCER_LIBRA', RECEIPT='9000000001', OLCU='5x7', GITHUB_RUN_ID='1', T_BAS='0', GPT_REF='x')
    durumlar = [
        ('MB KAPI_RC=1', 'MIDNIGHT_BLUE', dict(KAPI_RC='1', HALKA_RC='0'), False),
        ('MB HALKA FAIL (KAPI_RC=0)', 'MIDNIGHT_BLUE', dict(KAPI_RC='0', HALKA_DUZELT='1', HALKA_RC='1'), False),
        ('MB halka bayragi acik, HALKA_RC yok', 'MIDNIGHT_BLUE', dict(KAPI_RC='0', HALKA_DUZELT='1'), False),
        ('MB KAPI_RC tanimsiz', 'MIDNIGHT_BLUE', dict(HALKA_RC='0'), False),
        ('MB KAPI_RC bos', 'MIDNIGHT_BLUE', dict(KAPI_RC='', HALKA_RC='0'), False),
        ('DB KAPI_RC=1', 'DEEP_BLACK', dict(KAPI_RC='1', HALKA_RC='0'), False),
        ('PW KAPI_RC tanimsiz', 'PURE_WHITE', dict(), False),
        ('PW KAPI_RC=2', 'PURE_WHITE', dict(KAPI_RC='2', HALKA_RC='0'), False),
        ('PW KAPI_RC=1, OLCU yok (set -u)', 'PURE_WHITE', dict(KAPI_RC='1', HALKA_RC='0', OLCU=None), False),
        ('MB PASS (halka acik)', 'MIDNIGHT_BLUE', dict(KAPI_RC='0', HALKA_DUZELT='1', HALKA_RC='0'), True),
        ('MB PASS (halka kapali)', 'MIDNIGHT_BLUE', dict(KAPI_RC='0', HALKA_RC='0'), True),
        ('DB PASS', 'DEEP_BLACK', dict(KAPI_RC='0', HALKA_RC='0'), True),
        ('PW PASS', 'PURE_WHITE', dict(KAPI_RC='0', HALKA_RC='0'), True),
    ]
    for ad, renk, ek, gecer in durumlar:
        t = y2_kur(d, renk)
        r, satir, yuk, ozet = kos(metin(t), d, dict(taban, RENK=renk, **ek), d)
        rs, _, _, _ = kos(sn['run'], d, dict(taban, RENK=renk, **ek), d)   # is sonucu: Drive adimi 0 donse de Sonuc adimi
        n = ast_sayisi(yuk)
        adlar = sorted(Path(y).name for y in yuk)
        ag = [x for x in satir if x[0] in ('AG', 'DUR')]
        k(f'Y2 {ad}: ag / sahte DUR yok', not ag, ag)
        if gecer:
            k(f'Y2 {ad}: AstroLoveArt_* = 3 yuklendi, adim 0, Sonuc 0', n == 3 and r.returncode == 0 and rs.returncode == 0,
              (n, r.returncode, rs.returncode, r.stderr[-300:]))
            if renk == 'MIDNIGHT_BLUE':
                k(f'Y2 {ad}: MB adi _Midnight_Blue', all('_Midnight_Blue' in a for a in adlar if a.startswith('AstroLoveArt_')), adlar)
            k(f'Y2 {ad}: KAPI / SURE / siparis.json yuklendi', {'KAPI.json', 'SURE.json', 'siparis.json'} <= set(adlar), adlar)
            k(f'Y2 {ad}: KAPI FAIL satiri yok', 'KAPI FAIL' not in r.stdout)
        else:
            k(f'Y2 {ad}: AstroLoveArt_* = 0', n == 0, adlar)
            k(f'Y2 {ad}: is FAIL (Drive adimi dustu ya da Sonuc != 0)', r.returncode != 0 or rs.returncode != 0, (r.returncode, rs.returncode))
            k(f'Y2 {ad}: ::error title=KAPI FAIL:: satiri', '::error title=KAPI FAIL::' in r.stdout, r.stdout[-300:])
            k(f'Y2 {ad}: ozette Kapi FAIL', 'Kapi FAIL' in ozet, ozet[-200:])
            k(f'Y2 {ad}: KAPI / SURE / siparis.json yine yuklendi', {'KAPI.json', 'SURE.json', 'siparis.json'} <= set(adlar), adlar)
            if 'HALKA' in ad:
                k(f'Y2 {ad}: HALKA kontrol dosyalari yuklendi', {'HALKA_KAPI_baski.json', 'KONTROL_baski.jpg'} <= set(adlar), adlar)
    # Uret erken dustu: is klasoru hic yok -> SURE.json yine yazilir, AstroLoveArt 0, FAIL satiri
    t = d / 'is'
    subprocess.run(['rm', '-rf', str(t)], check=True)
    r, satir, yuk, _ = kos(metin(t), d, dict(taban, RENK='DEEP_BLACK'), d)
    k('Y2 is klasoru yok (Uret dustu): AstroLoveArt 0, FAIL satiri, SURE.json', ast_sayisi(yuk) == 0
      and '::error title=KAPI FAIL::' in r.stdout and 'SURE.json' in [Path(y).name for y in yuk], (r.returncode, yuk))


# ---------------------------------------------------------------- (c) Y3 siparis-dijital paket "Drive"
def y3(d):
    s = adim_metni('siparis-dijital.yml', 'paket', 'Drive (TEMP/SIPARIS_ISIM/DIJITAL')
    k('Y3 adim env PDF_RC = steps.pdf.outputs.rc', (s.get('env') or {}).get('PDF_RC') == '${{ steps.pdf.outputs.rc }}', s.get('env'))
    k('Y3 adim metninde ${{ }} ifadesi yok', '${{' not in s['run'])
    p = adim_metni('siparis-dijital.yml', 'paket', 'WP PDF + ozet')
    k('Y3 PDF adimi id=pdf, rc output yaziyor', p.get('id') == 'pdf' and 'echo "rc=$rc" >> "$GITHUB_OUTPUT"' in p['run'])
    m = s['run']

    def kur(dosyalar, ozet):
        w = d / 'y3'
        if w.exists():
            subprocess.run(['rm', '-rf', str(w)], check=True)
        pk = w / 'out' / 'paket'; pk.mkdir(parents=True)
        for f in dosyalar:
            (pk / f).write_bytes(b'x')
        if ozet is not None:
            (pk / 'OZET.json').write_text(ozet); (pk / 'OZET.md').write_text('# ozet\n')
        return w
    PDF = ['AstroLoveArt_Cancer_Libra_Midnight_Blue.pdf', 'AstroLoveArt_Cancer_Libra_Warm_Parchment.pdf']
    JPG = ['AstroLoveArt_Cancer_Libra_Champagne_Ivory_8x10.jpg']
    G1, G0 = json.dumps({'gecti': True}), json.dumps({'gecti': False})
    durumlar = [
        ('rc=1 (kapi FAIL)', PDF, G0, dict(PDF_RC='1'), False),
        ('rc=1 tek JPG', JPG, G0, dict(PDF_RC='1'), False),
        ('rc=1 ama OZET gecti=true (rc kilidi tek basina)', PDF, G1, dict(PDF_RC='1'), False),
        ('rc bos (kapi sonucu yok)', PDF, None, dict(PDF_RC=''), False),
        ('rc tanimsiz', PDF, None, dict(), False),
        ('rc=0 ama OZET.json yok', PDF, None, dict(PDF_RC='0'), False),
        ('rc=0 ama OZET gecti=false', PDF, G0, dict(PDF_RC='0'), False),
        ('rc=0 ama OZET bozuk', PDF, '{bozuk', dict(PDF_RC='0'), False),
        ('rc=0 ama OZET gecti="true" (metin)', PDF, json.dumps({'gecti': 'true'}), dict(PDF_RC='0'), False),
        ('rc=0 PASS (PDF)', PDF, G1, dict(PDF_RC='0'), True),
        ('rc=0 PASS (tek JPG)', JPG, G1, dict(PDF_RC='0'), True),
    ]
    for ad, dosyalar, ozet, ek, gecer in durumlar:
        w = kur(dosyalar, ozet)
        r, satir, yuk, oz = kos(m, w, dict(REC='9000000001', **ek), d)
        n = ast_sayisi(yuk)
        adlar = sorted(Path(y).name for y in yuk)
        tasima = [x for x in satir if x[0] == 'MOVE_UZAK']
        ag = [x for x in satir if x[0] in ('AG', 'DUR')]
        k(f'Y3 {ad}: ag / sahte DUR yok', not ag, ag)
        if gecer:
            k(f'Y3 {ad}: AstroLoveArt_* hepsi yuklendi, adim 0', n == len(dosyalar) and r.returncode == 0, (n, r.returncode, r.stderr[-300:]))
            k(f'Y3 {ad}: _ESKI_AD tasimasi yalniz PDF paketinde', bool(tasima) == any(f.endswith('.pdf') for f in dosyalar), tasima)
        else:
            k(f'Y3 {ad}: AstroLoveArt_* = 0', n == 0, adlar)
            k(f'Y3 {ad}: _ESKI_AD tasimasi YOK', not tasima, tasima)
            k(f'Y3 {ad}: adim FAIL (cikis != 0)', r.returncode != 0, r.returncode)
            k(f'Y3 {ad}: ::error title=KAPI FAIL::', '::error title=KAPI FAIL::' in r.stdout, r.stdout[-300:])
            if ozet is not None:
                k(f'Y3 {ad}: yalniz OZET.* yuklendi', adlar == ['OZET.json', 'OZET.md'], adlar)
    # paket klasoru hic yok (surucu erken dustu)
    w = d / 'y3'
    subprocess.run(['rm', '-rf', str(w)], check=True); w.mkdir()
    r, satir, yuk, _ = kos(m, w, dict(REC='9000000001', PDF_RC='1'), d)
    k('Y3 paket yok: yukleme 0, FAIL satiri, adim FAIL', not yuk and r.returncode != 0 and '::error title=KAPI FAIL::' in r.stdout,
      (yuk, r.returncode))


def main():
    d = Path(tempfile.mkdtemp(prefix='o1_drive_'))
    bin_kur(d)
    sahte_oz_test(d)
    y2(d)
    y3(d)
    n, t = sum(sonuc), len(sonuc)
    print(f'SONUC {n}/{t} PASS', flush=True)
    sys.exit(0 if n == t and t > 0 else 1)


if __name__ == '__main__':
    main()
