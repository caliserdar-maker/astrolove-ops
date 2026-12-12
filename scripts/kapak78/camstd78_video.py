#!/usr/bin/env python3
"""CAM + AKR ilan videosu, 78 cift (Merkez 12 Ara 2026). Laptop sahnesiyle ayni yontem; Actions matrisinde calisir.
Girdi (yerel klasor, rclone ile indirilmis): giris/<URUN>/<CIFT>/<URUN>_NB3_01_KAPAK_<CIFT>.jpg ve tasarim/<CIFT>/tasarim_*.png
Her cift icin: POSTER_SRC uret -> v7 motoru (uretim + TOZSUZ=1) -> v7_qc + v7_mesaj_qc kapilari (camstd78_qc) -> kapi karari.
Kapi karari (Merkez kabulu): a_bicim ve d_kutu_orani poster biçimine ozel (FAIL kabul); b_ilk_son_kare esik asimi <= 0,1 kabul; digerleri PASS.
Cikis: cikti/<URUN>/<CIFT>/ (mp4, tozsuz mp4, qc.txt, KAPI.json). Hata olan cift listelenir, hepsi bitince cikis kodu 1."""
import csv, json, os, re, subprocess, sys, time
import numpy as np, cv2
from PIL import Image

KOK = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PV = os.path.join(KOK, 'sosyal', 'poster_video')
HERE = os.path.dirname(os.path.abspath(__file__))
CAM_KUTU = [840, 236, 1367, 2158]
AKR_KUTU = [625, 83, 1786, 2535]
CAM_S = [[0.95931744, 0.0, 839.686328128], [0.0, 0.959317376, 236.115185552], [0.0, 0.0, 1.0]]   # tasarim -> kapak (3072x3072), laptop geo
KABUL_FAIL = ('a_bicim', 'd_kutu_orani')
B_PAY = 0.1


def kapi_karari(qc_metni):
    """qc.txt metni -> (gecti, notlar). Merkez kabulu: a ve d FAIL kabul; b asimi <= 0,1 kabul; ote PASS."""
    notlar, gecti, n = [], True, 0
    for ln in qc_metni.splitlines():
        m = re.match(r'(PASS|FAIL) (\w+) (\{.*)', ln)
        if not m:
            continue
        n += 1
        st, ad, js = m.groups()
        if st == 'PASS' or ad in KABUL_FAIL:
            continue
        if ad == 'b_ilk_son_kare':
            j = json.loads(js)
            asim = max(j['ilk'], j['son']) - j['esik']
            if asim <= B_PAY:
                notlar.append('b_asim_%.3f' % asim)
                continue
        gecti = False
        notlar.append('FAIL_' + ad)
    if n < 8:
        gecti = False
        notlar.append('kapi_satiri_eksik_%d' % n)
    return gecti, notlar


def poster_src_cam(tasarim, kapak_jpg, out):
    """Hazirla.py (laptop): kazima rengi = kapaktan olculen medyan (ink>0,98), poster kaynak = lacivert zemin + o renkte murekkep."""
    kap = np.array(Image.open(kapak_jpg).convert('RGB'))
    t = np.array(Image.open(tasarim).convert('L')).astype(np.float32)
    ink = (255 - t) / 255
    m = cv2.warpPerspective(ink, np.array(CAM_S), (3072, 3072), flags=cv2.INTER_LINEAR)
    cek = m > 0.98
    renk = np.median(kap[cek], 0)
    pw = 2000
    ph = round(pw * 2250 / 1425)
    inkb = cv2.resize(ink, (pw, ph), interpolation=cv2.INTER_AREA)
    bg = np.array([8, 14, 40], np.float32)
    img = bg * (1 - inkb[..., None]) + renk.astype(np.float32) * inkb[..., None]
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(out)
    return renk.round(1).tolist(), int(cek.sum())


def poster_src_akr(tasarim, out):
    Image.open(tasarim).crop((16, 0, 16 + 1168, 1658)).save(out)


def ortam(poster_src):
    e = dict(os.environ)
    e.update(V7_DOLGU='nk', V7_HALKASIZ='1', V6_C=os.path.join(PV, 'v6_c_egri.json'), V6_N='58000',
             V6_BOLGE_REF='44274', V6_N_REF='58000', POSTER_SRC=poster_src)
    return e


def kutu_json(urun, yol):
    json.dump({'kutu': CAM_KUTU if urun == 'CAM' else AKR_KUTU}, open(yol, 'w'))
    return yol


def calistir(urun, cift, giris, tasarim, cikti):
    d = os.path.join(cikti, urun, cift)
    os.makedirs(d, exist_ok=True)
    kapak = os.path.join(giris, urun, cift, '%s_NB3_01_KAPAK_%s.jpg' % (urun, cift))
    ts = os.path.join(tasarim, cift, 'tasarim_cam_1425x2250.png' if urun == 'CAM' else 'tasarim_standee_1200x1800.png')
    ps = os.path.join(d, 'POSTER_SRC.png')
    ek = poster_src_cam(ts, kapak, ps) if urun == 'CAM' else poster_src_akr(ts, ps)
    kutu = kutu_json(urun, os.path.join(d, 'kutu.json'))
    mp4 = os.path.join(d, '%s_NB3_VIDEO_%s.mp4' % (urun, cift))
    e = ortam(ps)
    sure = {}
    for etiket, ekenv, out in (('uretim', {}, mp4), ('tozsuz', {'TOZSUZ': '1'}, mp4 + '.tozsuz.mp4')):
        e2 = dict(e); e2.update(ekenv)
        t0 = time.time()
        r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'camstd78_motor.py'), kapak, out, kutu], env=e2,
                           capture_output=True, text=True)
        open(os.path.join(d, etiket + '.log'), 'w', encoding='utf-8').write(r.stdout + r.stderr)
        sure[etiket] = round(time.time() - t0)
        if r.returncode != 0:
            return {'urun': urun, 'cift': cift, 'gecti': False, 'notlar': ['motor_rc_%s_%d' % (etiket, r.returncode)], 'sure': sure}
    qd = os.path.join(d, 'qc')
    r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'camstd78_qc.py'), mp4, kapak, os.path.join(d, 'uretim.log'), qd],
                       env=e, capture_output=True, text=True)
    qc_metni = r.stdout + r.stderr
    open(os.path.join(d, 'qc.txt'), 'w', encoding='utf-8').write(qc_metni)
    gecti, notlar = kapi_karari(qc_metni)
    res = {'urun': urun, 'cift': cift, 'gecti': gecti, 'notlar': notlar, 'sure': sure, 'renk': ek}
    json.dump(res, open(os.path.join(d, 'KAPI.json'), 'w'), ensure_ascii=False)
    return res


def main(argv):
    liste, giris, tasarim, cikti = argv[1:5]
    isler = [ln.split() for ln in open(liste) if ln.strip()]
    bad = 0
    with open(os.path.join(cikti, 'KAPI_PARCA.csv'), 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        for urun, cift in isler:
            try:
                r = calistir(urun, cift, giris, tasarim, cikti)
            except Exception as ex:  # tek cift tum parcayi dusurmesin
                r = {'urun': urun, 'cift': cift, 'gecti': False, 'notlar': ['istisna_%s' % type(ex).__name__], 'sure': {}}
            w.writerow([urun, cift, 'EVET' if r['gecti'] else 'HAYIR', ' '.join(r['notlar']), json.dumps(r['sure'])]); f.flush()
            print(urun, cift, 'EVET' if r['gecti'] else 'HAYIR', r['notlar'], r['sure'], flush=True)
            bad += 0 if r['gecti'] else 1
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
