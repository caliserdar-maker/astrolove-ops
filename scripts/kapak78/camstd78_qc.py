#!/usr/bin/env python3
"""v7_qc.py'yi DEGISTIRMEDEN calistirir; yalniz v7_silme_artik.VW,VH 1080x1080 (laptop qc_calistir.py ile ayni).
Kullanim: camstd78_qc.py <video.mp4> <kapak.png|jpg> <uretim_log.txt> <cikti_dir>"""
import os, sys
KOK = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
MD = os.path.join(KOK, 'sosyal', 'poster_video')
sys.argv = sys.argv[:1] + [os.path.abspath(a) for a in sys.argv[1:]]  # chdir'den ONCE mutlak yol
for k in ('POSTER_SRC', 'V6_C'):
    if os.environ.get(k):
        os.environ[k] = os.path.abspath(os.environ[k])
sys.path.insert(0, MD); os.chdir(MD)
import v7_qc as Q, v7_silme_artik as SA  # noqa: E402
SA.VW, SA.VH = 1080, 1080
sys.exit(Q.main())
