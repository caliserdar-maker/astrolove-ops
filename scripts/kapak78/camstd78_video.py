#!/usr/bin/env python3
"""CAM + AKR ilan videosu, 78 cift (Merkez 12 Ara 2026). Laptop sahnesiyle ayni yontem; Actions matrisinde calisir.
Girdi (yerel klasor, rclone ile indirilmis): giris/<URUN>/<CIFT>/<URUN>_NB3_01_KAPAK_<CIFT>.jpg ve tasarim/<CIFT>/tasarim_*.png
Her cift icin: POSTER_SRC uret -> v7 motoru (uretim + TOZSUZ=1) -> v7_qc + v7_mesaj_qc kapilari (camstd78_qc) -> kapi karari.
Kapi karari (Merkez kabulu): a_bicim ve d_kutu_orani poster biçimine ozel (FAIL kabul); b_ilk_son_kare esik asimi <= 0,1 kabul; digerleri PASS.
Cikis: cikti/<URUN>/<CIFT>/ (mp4, tozsuz mp4, qc.txt, KAPI.json). Hata olan cift listelenir, hepsi bitince cikis kodu 1."""
import csv, hashlib, json, math, os, re, subprocess, sys, time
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


KAPI_ADLARI = ('a_bicim', 'b_ilk_son_kare', 'c_ihlal', 'd_kutu_orani', 'silinme_hayalet', 'silme_artik', 'silme_halka_ici', 'mesaj_isim', 'e_kontak')


def _sonlu_degil(c):
    raise ValueError('NaN/inf: %s' % c)


def _sayilar_sonlu(v):
    """JSON degerindeki her sayi (bool ve dize haric) sonlu mu; ic ice sozluk/liste dahil."""
    if isinstance(v, bool):
        return True
    if isinstance(v, (int, float)):
        return math.isfinite(v)
    if isinstance(v, dict):
        return all(_sayilar_sonlu(x) for x in v.values())
    if isinstance(v, list):
        return all(_sayilar_sonlu(x) for x in v)
    return True


def kapi_karari(qc_metni):
    """qc.txt metni -> (gecti, notlar). Tam 9 kapi adi sart (eksik/fazla/tekrar = HAYIR). a ve d FAIL kabul; b asimi <= 0,1 kabul; ote PASS."""
    notlar, gecti, gorulen = [], True, []
    for ln in qc_metni.splitlines():
        m = re.match(r'(PASS|FAIL) (\w+) (\{.*)', ln)
        if not m:
            continue
        st, ad, js = m.groups()
        gorulen.append(ad)
        try:
            j = json.loads(js, parse_constant=_sonlu_degil)   # NaN/Infinity/-Infinity sabiti -> hata
        except Exception:
            gecti = False; notlar.append('json_okunamadi_' + ad); continue
        if not _sayilar_sonlu(j):   # tasan sayi (1e999 -> inf) dahil; yalniz SAYISAL degerler, dize degerlere bakilmaz
            gecti = False; notlar.append('nan_inf_' + ad); continue
        if st == 'PASS' or ad in KABUL_FAIL:
            continue
        if ad == 'b_ilk_son_kare':
            try:
                asim = max(j['ilk'], j['son']) - j['esik']
            except Exception:
                asim = 9.9
            if asim <= B_PAY:
                notlar.append('b_asim_%.3f' % asim)
                continue
        gecti = False
        notlar.append('FAIL_' + ad)
    eksik = [x for x in KAPI_ADLARI if x not in gorulen]
    fazla = sorted(set(x for x in gorulen if x not in KAPI_ADLARI) | set(x for x in gorulen if gorulen.count(x) > 1))
    if eksik or fazla:
        gecti = False
        notlar.append('kapi_adi_hatasi_eksik_%s_fazla_%s' % ('+'.join(eksik) or '-', '+'.join(fazla) or '-'))
    return gecti, notlar


def sha256(yol):
    h = hashlib.sha256()
    with open(yol, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def girdi_izi(kapak, ts):
    """KAPI.json'a yazilan girdi parmak izi + kod commit sha'si (atlama yalniz hepsi eslesirse)."""
    return {'sha_kapak': sha256(kapak) if os.path.isfile(kapak) else '', 'sha_tasarim': sha256(ts) if os.path.isfile(ts) else '',
            'kod': os.environ.get('GITHUB_SHA', '')}


def surum_bilgisi(mp4=None):
    """ffmpeg ilk satir + (varsa) mp4 icindeki x264 'core' dizgisi; virgulsuz tek satir."""
    try:
        ff = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True).stdout.splitlines()[0]
    except Exception:
        ff = 'ffmpeg_yok'
    x = ''
    if mp4 and os.path.exists(mp4):
        with open(mp4, 'rb') as f:
            veri = f.read(200000)
        m = re.search(rb'x264 - core (\d+)', veri)
        x = 'x264_core_' + m.group(1).decode() if m else 'x264_bulunamadi'
    return (ff + ' ' + x).replace(',', ';').strip()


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


MOTOR_ENV_IZIN = {'V7_DOLGU': ('nk', 'telea'), 'V7_HALKASIZ': ('0', '1')}   # yalniz bu 2 anahtar; 'telea' = V7_DOLGU ayarsiz (motorun Telea dolgusu)


def motor_env_ayristir(metin):
    """'ANAHTAR=DEGER,ANAHTAR=DEGER' -> {anahtar: deger}; bos metin -> {} (davranis birebir eski). Izin listesi disi anahtar/deger/tekrar = ValueError."""
    metin = (metin or '').strip()
    if not metin:
        return {}
    out = {}
    for parca in metin.split(','):
        k, sep, v = parca.partition('=')
        if not sep or k not in MOTOR_ENV_IZIN or v not in MOTOR_ENV_IZIN[k] or k in out:
            raise ValueError('motor_env izinli degil: %r' % parca)
        out[k] = v
    return out


def ortam(poster_src, motor_env=''):
    e = dict(os.environ)
    e.update(V7_DOLGU='nk', V7_HALKASIZ='1', V6_C=os.path.join(PV, 'v6_c_egri.json'), V6_N='58000',
             V6_BOLGE_REF='44274', V6_N_REF='58000', POSTER_SRC=poster_src)
    for k, v in motor_env_ayristir(motor_env).items():
        if k == 'V7_DOLGU' and v == 'telea':
            e.pop('V7_DOLGU', None)
        else:
            e[k] = v
    return e


def kutu_json(urun, yol):
    json.dump({'kutu': CAM_KUTU if urun == 'CAM' else AKR_KUTU}, open(yol, 'w'))
    return yol


def _hata(d, urun, cift, notlar, sure=None, **ek):
    res = {'urun': urun, 'cift': cift, 'gecti': False, 'notlar': notlar, 'sure': sure or {}}
    res.update(ek)
    json.dump(res, open(os.path.join(d, 'KAPI.json'), 'w'), ensure_ascii=False)
    return res


def calistir(urun, cift, giris, tasarim, cikti):
    giris, tasarim, cikti = (os.path.abspath(x) for x in (giris, tasarim, cikti))   # motor chdir eder: hepsi mutlak
    d = os.path.join(cikti, urun, cift)
    os.makedirs(d, exist_ok=True)
    kapak = os.path.join(giris, urun, cift, '%s_NB3_01_KAPAK_%s.jpg' % (urun, cift))
    ts = os.path.join(tasarim, cift, 'tasarim_cam_1425x2250.png' if urun == 'CAM' else 'tasarim_standee_1200x1800.png')
    if not os.path.isfile(kapak) or not os.path.isfile(ts):
        return _hata(d, urun, cift, ['girdi_yok_' + ('kapak' if not os.path.isfile(kapak) else 'tasarim')], **girdi_izi(kapak, ts))
    ps = os.path.join(d, 'POSTER_SRC.png')
    ek = poster_src_cam(ts, kapak, ps) if urun == 'CAM' else poster_src_akr(ts, ps)
    kutu = kutu_json(urun, os.path.join(d, 'kutu.json'))
    mp4 = os.path.join(d, '%s_NB3_VIDEO_%s.mp4' % (urun, cift))
    me = os.environ.get('CAMSTD78_MOTOR_ENV', '')
    e = ortam(ps, me)
    sure = {}
    for etiket, ekenv, out in (('uretim', {}, mp4), ('tozsuz', {'TOZSUZ': '1'}, mp4 + '.tozsuz.mp4')):
        e2 = dict(e); e2.update(ekenv)
        t0 = time.time()
        r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'camstd78_motor.py'), kapak, out, kutu], env=e2,
                           capture_output=True, text=True)
        open(os.path.join(d, etiket + '.log'), 'w', encoding='utf-8').write(r.stdout + r.stderr)
        sure[etiket] = round(time.time() - t0)
        if r.returncode != 0 or not os.path.isfile(out):
            return _hata(d, urun, cift, ['motor_rc_%s_%d' % (etiket, r.returncode)], sure, **girdi_izi(kapak, ts))
    qd = os.path.join(d, 'qc')
    r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'camstd78_qc.py'), mp4, kapak, os.path.join(d, 'uretim.log'), qd],
                       env=e, capture_output=True, text=True)
    qc_metni = r.stdout + r.stderr
    open(os.path.join(d, 'qc.txt'), 'w', encoding='utf-8').write(qc_metni)
    gecti, notlar = kapi_karari(qc_metni)
    res = {'urun': urun, 'cift': cift, 'gecti': gecti, 'notlar': notlar, 'sure': sure, 'renk': ek, 'surum': surum_bilgisi(mp4), 'motor_env': me}
    res.update(girdi_izi(kapak, ts))
    json.dump(res, open(os.path.join(d, 'KAPI.json'), 'w'), ensure_ascii=False)
    return res


def main(argv):
    liste, giris, tasarim, cikti = (os.path.abspath(x) for x in argv[1:5])
    os.makedirs(cikti, exist_ok=True)
    isler = [ln.split() for ln in open(liste) if ln.strip()]
    bad = 0
    with open(os.path.join(cikti, 'KAPI_PARCA.csv'), 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        for urun, cift in isler:
            try:
                r = calistir(urun, cift, giris, tasarim, cikti)
            except Exception as ex:  # tek cift tum parcayi dusurmesin
                dd = os.path.join(cikti, urun, cift); os.makedirs(dd, exist_ok=True)
                r = _hata(dd, urun, cift, ['istisna_%s' % type(ex).__name__])
            w.writerow([urun, cift, 'EVET' if r['gecti'] else 'HAYIR', ' '.join(r['notlar']), json.dumps(r['sure']).replace(',', ';'), r.get('surum', '')]); f.flush()
            print(urun, cift, 'EVET' if r['gecti'] else 'HAYIR', r['notlar'], r['sure'], flush=True)
            bad += 0 if r['gecti'] else 1
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
