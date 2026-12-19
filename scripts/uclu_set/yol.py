"""Uclu set (Y7 v4) yol ve cift ayari: TEK yer. Varsayilanlar laptop (Windows) duzeni; CI ortam degiskenleriyle ezer.
Tasarim dosyalari (zemin, ana sembol, isaretler, motor) depoda YOK (depo public, KARARLAR_20261219_43): laptopta yerel klasorden,
CI'da ci_y7.py ile Drive'dan (rclone) ve motor sabit sha'dan indirilir.

Ortam degiskenleri:
  UCLU_KOK      fiziksel kok (kaynak/, deneme18/ara/zemin_yaysiz.png, cikti/)      varsayilan C:/Users/Serdar/astrolove-deneme/u2/fiziksel
  UCLU_MOTOR    motor_gpt klasoru                                                     varsayilan C:/Users/Serdar/astrolove-deneme/u2/eclips/motor_gpt
  UCLU_ONB      eclips harita onbellegi (HARITA_<CIFT>_*.pkl; yoksa hesaplanir)       varsayilan C:/Users/Serdar/astrolove-deneme/u2/eclips/onb
  UCLU_FONT     Cinzel.ttf klasoru                                                    varsayilan C:/Users/Serdar/astrolove-deneme/u2/yildiz/fonts
  UCLU_CIKTI    y7_v4 cikti klasoru                                                   varsayilan <UCLU_KOK>/cikti/y7_v4
  UCLU_ETIKET_FONT  pano etiket fontu (Turkce harf)                                   varsayilan Arial Bold, yoksa DejaVu Sans Bold
  UCLU_B1 / UCLU_B2 sol / sag burc (cift sembolu dosyasi ve renk haritasi cifti)     varsayilan PISCES / SCORPIO
"""
import os

_U2 = 'C:/Users/Serdar/astrolove-deneme/u2'
KOK = os.environ.get('UCLU_KOK') or _U2 + '/fiziksel'
MD = os.environ.get('UCLU_MOTOR') or _U2 + '/eclips/motor_gpt'
ONB = os.environ.get('UCLU_ONB') or _U2 + '/eclips/onb'
FONT_DIZIN = os.environ.get('UCLU_FONT') or _U2 + '/yildiz/fonts'
CIKTI_Y7 = os.environ.get('UCLU_CIKTI') or os.path.join(KOK, 'cikti', 'y7_v4')
REPO_SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # depo scripts/ (yildiz/, ay_takvim/)

B1 = (os.environ.get('UCLU_B1') or 'PISCES').upper()
B2 = (os.environ.get('UCLU_B2') or 'SCORPIO').upper()


def cift():
    """motor cift adi: burclar alfabetik (motor girdi78/ana/<cift>_alfa.png ve kaynak/<CIFT>_ana.png ile ayni sira)."""
    return '_'.join(sorted((B1, B2)))


def cift_argv(argv):
    """--b1 / --b2 modul ice alinmadan ONCE okunur (set3_deneme ana sembolu ice alinirken yukler)."""
    global B1, B2
    for i, a in enumerate(argv):
        for ad in ('--b1', '--b2'):
            v = None
            if a == ad and i + 1 < len(argv):
                v = argv[i + 1]
            elif a.startswith(ad + '='):
                v = a.split('=', 1)[1]
            if v:
                if ad == '--b1':
                    B1 = v.upper()
                else:
                    B2 = v.upper()


def etiket_font(kalin=True):
    """pano / mockup etiket fontu (yalniz on izleme etiketi; baski paneline girmez). Linux: DejaVu (Turkce harf var)."""
    adaylar = ((os.environ.get('UCLU_ETIKET_FONT'), 'C:/Windows/Fonts/arialbd.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
               if kalin else (os.environ.get('UCLU_ETIKET_FONT_INCE'), 'C:/Windows/Fonts/arial.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
    for y in adaylar:
        if y and os.path.isfile(y):
            return y
    raise SystemExit('DUR etiket fontu yok (UCLU_ETIKET_FONT)')
