#!/usr/bin/env python3
"""Hafif testler (gorsel uretimi YOK, agir kutuphane gerekmez; ag kapali): girdi kapisi (bilinen PASS + bilinen FAIL), burc tarih araliklari
(12 burc yili bosluksuz ve cakismasiz kapsar), tek_burc.main girdi / kaynak hata cikislari (2 / 3), tb2 surumu doku_esle kopyasinin git blob'u.
Kullanim: python3 scripts/tek_burc/test_tek_burc.py   (cikis 0 = hepsi PASS)"""
import datetime
import hashlib
import os
import socket
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise RuntimeError('test agi kapali')


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
import girdi_kapi as G  # noqa: E402
import tek_burc as TB  # noqa: E402

SONUC = []


def kontrol(ad, kosul):
    SONUC.append((ad, bool(kosul)))
    print(('PASS ' if kosul else 'FAIL ') + ad, flush=True)


def red_mi(f, *a):
    try:
        f(*a)
    except G.GirdiHatasi:
        return True
    return False


def test_girdi():
    kontrol('burc SCORPIO', G.burc_listesi('SCORPIO') == ['SCORPIO'])
    kontrol('burc hepsi 12', G.burc_listesi('hepsi') == list(G.BURCLAR) and len(G.BURCLAR) == 12)
    for kotu in ('scorpio', 'SCORPIUS', '', 'SCORPIO;rm', 'SCORPIO\n', 'ARIES,LEO'):
        kontrol(f'burc red {kotu!r}', red_mi(G.burc_listesi, kotu))
    kontrol('oran A', G.oran_listesi('A') == ['A'])
    kontrol('oran hepsi', G.oran_listesi('hepsi') == ['A', 'B', 'C'])
    kontrol('oran A,C', G.oran_listesi('A,C') == ['A', 'C'])
    for kotu in ('D', 'a', 'A,A', 'A,,C', '', 'A C', 'A,C\n'):
        kontrol(f'oran red {kotu!r}', red_mi(G.oran_listesi, kotu))
    kontrol('isimsiz', G.isim_dogum('', '') == ('', ''))
    kontrol('isimli + dogum buyuk harf', G.isim_dogum(' Emily ', 'November 7, 1995') == ('Emily', 'NOVEMBER 7, 1995'))
    kontrol('isim rakamli', G.isim_dogum('Anna 2', '') == ('Anna 2', ''))
    kontrol('isim tam 24', G.isim_dogum('A' * 24, '')[0] == 'A' * 24)
    kontrol('dogum tam 32', G.isim_dogum('Emily', '1' * 32)[1] == '1' * 32)
    for i, d, neden in (('A' * 25, '', 'isim 25'), ('Emily', '1' * 33, 'dogum 33'), ('Emi\nly', '', 'satir sonu'),
                        ('Emily\r', '', 'CR'), ('Emily', '7\n1995', 'dogum satir sonu'), ('Emily\u2028', '', 'U+2028'),
                        ('Emily$(id)', '', 'kabuk'), ("Emily'", '', 'tirnak'), ('Emily;', '', 'noktali virgul'),
                        ('Zo\u00eb', '', 'ASCII disi harf'), ('Emily\t', '', 'sekme'), ('123', '', 'harfsiz isim'),
                        ('', 'NOVEMBER 7', 'isimsiz dogum'), ('Emily', '7/11/1995', 'egik cizgi'), ('Emily-Rose', '', 'tire')):
        kontrol(f'isim/dogum red: {neden}', red_mi(G.isim_dogum, i, d))
    kontrol('s 1', G.olcek('1') == 1)
    kontrol('s 2', G.olcek(2) == 2)
    for kotu in ('3', '0', '1.5', 'x', ''):
        kontrol(f's red {kotu!r}', red_mi(G.olcek, kotu))
    kontrol('krem bos', G.krem_listesi('', ['eclips']) == set())
    kontrol('krem izinli', G.krem_listesi('eclips', ['eclips', 'isaret']) == {'eclips'})
    kontrol('krem red', red_mi(G.krem_listesi, 'yok', ['eclips']))
    d = G.dogrula('LEO', 'B', 'Emily', '', 1)
    kontrol('dogrula isimli', d['isimli'] and d['burclar'] == ['LEO'] and d['oranlar'] == ['B'])
    kontrol('dogrula isimsiz', not G.dogrula('LEO', 'B')['isimli'])


AY = ['JANUARY', 'FEBRUARY', 'MARCH', 'APRIL', 'MAY', 'JUNE', 'JULY', 'AUGUST', 'SEPTEMBER', 'OCTOBER', 'NOVEMBER', 'DECEMBER']


def test_tarih():
    kontrol('SCORPIO tb2 ile ayni', G.TARIH['SCORPIO'] == 'OCTOBER 23 \u2013 NOVEMBER 21')
    kontrol('12 burcun hepsinde tarih', set(G.TARIH) == set(G.BURCLAR))
    gunler = set()
    sirali = True
    for b in G.BURCLAR:
        bas, son = G.TARIH[b].split(' \u2013 ')
        (ba, bg_), (sa, sg) = bas.split(), son.split()
        t0 = datetime.date(2001, AY.index(ba) + 1, int(bg_)); t1 = datetime.date(2001 if AY.index(sa) >= AY.index(ba) else 2002, AY.index(sa) + 1, int(sg))
        n = (t1 - t0).days + 1
        g = {(t0 + datetime.timedelta(i)).strftime('%m%d') for i in range(n)}
        if gunler & g:
            sirali = False
        gunler |= g
        sonraki = G.BURCLAR[(G.BURCLAR.index(b) + 1) % 12]
        nb = G.TARIH[sonraki].split(' \u2013 ')[0].split()
        ertesi = t1 + datetime.timedelta(1)
        if (AY.index(nb[0]) + 1, int(nb[1])) != (ertesi.month, ertesi.day):
            sirali = False
    kontrol('tarih araliklari ardisik ve cakismasiz', sirali)
    kontrol('tarih araliklari 365 gunu kapsar', len(gunler) == 365)


def test_main_cikis():
    with tempfile.TemporaryDirectory() as t:
        base = ['--motor', t, '--sembol', t, '--cikti', os.path.join(t, 'o')]
        kontrol('main girdi hatasi = 2', TB.main(['uret', '--burc', 'XX', '--oran', 'A'] + base) == 2)
        os.environ['TB_TEST_ISIM'] = 'Emily\nX'
        kontrol('main env isim satir sonu = 2', TB.main(['uret', '--burc', 'LEO', '--oran', 'A', '--isim-env', 'TB_TEST_ISIM'] + base) == 2)
        kontrol('main motor yok = 3', TB.main(['uret', '--burc', 'LEO', '--oran', 'A'] + base) == 3)
        Path(t, 'cember.json').write_text('{}')
        kontrol('main sembol eksik = 3', TB.main(['uret', '--burc', 'LEO', '--oran', 'A'] + base) == 3)
        try:
            TB.sembol_kontrol(t, 'LEO'); eksik = []
        except TB.Dur as e:
            eksik = str(e)
        kontrol('sembol eksik listesi 12 cift (alfabetik ad)', 'LEO_SCORPIO_ana.png' in eksik and 'LEO_LEO_ana.png' in eksik and 'SCORPIO_LEO' not in eksik)
    kontrol('cift adi alfabetik', TB.cift_adi('SCORPIO', 'AQUARIUS') == 'AQUARIUS_SCORPIO')
    kontrol('gorsel adi', TB.gorsel_adi('SCORPIO', 'A', False, 1) == 'TB_SCORPIO_T1A_isimsiz_8x10')


def test_doku_esle_kopya():
    b = (KOK / 'doku_esle.py').read_bytes()
    h = hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()
    kontrol('doku_esle.py = tb2 surumu (git blob d5fe318)', h == 'd5fe318119b5c4998cff94fafa14399c2422c784')
    s = (KOK / 'doku_esle.py').read_text()
    kontrol('doku_esle _taban var (yumusat icin)', 'def _taban(' in s)


if __name__ == '__main__':
    test_girdi(); test_tarih(); test_main_cikis(); test_doku_esle_kopya()
    f = [a for a, k in SONUC if not k]
    print(f'{len(SONUC) - len(f)}/{len(SONUC)} PASS' + (f' | FAIL: {f}' if f else ''))
    sys.exit(1 if f else 0)
