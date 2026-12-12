#!/usr/bin/env python3
"""poster_video_v7.py motorunu DEGISTIRMEDEN calistirir (laptop sicak_fal/set_nb3/v7/motor_calistir.py ile ayni yontem).
Bellekte yalniz iki satir degisir: (1) VW, VH = 1440, 1080 -> 1080, 1080 (kare kapak) (2) kapaktaki koyu dikdortgen olcumu -> bilinen tasarim kutusu.
Kullanim: camstd78_motor.py <kapak.jpg> <cikti.mp4> <kutu.json>"""
import json, os, sys
KOK = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
MOTOR = os.path.join(KOK, 'sosyal', 'poster_video', 'poster_video_v7.py')
A1 = 'VW, VH = 1440, 1080'
A2 = 'x0, y0, cw, ch = (int(v) for v in st_[bi, :4]); x1, y1 = x0 + cw, y0 + ch'


def main(argv):
    kapak, cikti, kutu = (os.path.abspath(a) for a in argv[1:4])  # chdir'den ONCE mutlak yol
    box = tuple(json.load(open(kutu))['kutu'])
    src = open(MOTOR, encoding='utf-8').read()
    assert src.count(A1) == 1 and src.count(A2) == 1, 'motor beklenen satirlari icermiyor (motor degismis)'
    src = src.replace(A1, 'VW, VH = 1080, 1080').replace(A2, 'x0, y0, cw, ch = BOX; x1, y1 = x0 + cw, y0 + ch')
    sys.argv = [MOTOR, kapak, cikti, 'murekkep']
    for k in ('POSTER_SRC', 'V6_C'):
        if os.environ.get(k):
            os.environ[k] = os.path.abspath(os.environ[k])
    os.chdir(os.path.dirname(MOTOR))
    exec(compile(src, MOTOR, 'exec'), {'__name__': '__main__', '__file__': MOTOR, 'BOX': box})


if __name__ == '__main__':
    main(sys.argv)
