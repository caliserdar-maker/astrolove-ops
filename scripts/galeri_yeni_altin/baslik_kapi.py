"""Canva baslik kapisi, CIKTI JPEG DOSYASINDAN bagimsiz olcu (Serdar 29 Kas "ok", uzun adli 6 cift 3. deneme; uretici belleginden ya da
degistir.py raporundan deger okumaz). W07-W09 kartinda galeri girdisi ve cikti dosyasi ayni bantta (BANT) karsilastirilir:
  d = |duvar - B| (31 px elips kapama + 6 px Gauss; koyu Canva yazisi duvardan ayrilir), yazi maskesi m = d > 40.
  1) SEKIL: IoU(m_galeri, m_cikti) >= IOU_ESIK. Yazi yerinde boyanmali; kucultme / tasima / silme (eski yazi izi) IoU'yu dusurur.
  2) ESKI RENK: harf CEKIRDEGI (m_galeri 3x3 asindirilmis) piksellerinden |cikti - galeri| < DEGISMEDI_FARK kalan sayi <= ESKI_RENK_PX.
     Sabit bolge disinda boyanmadan kalan harf (uzun cift adinin uclari) bunu buyutur. Kenar pikselleri sayilmaz: yumusak kenarin bir kismi
     onayli yolda da boyanmaz (alfa suzgeci; Actions 46268127426 bilinen PASS ARIES_CANCER %0.21, CL %0.16), dar tasma FAIL'i %0.54.
  3) IZ: m_cikti'nin 7 px cevresi disinda galeri harfi olan piksellerde |cikti - galeri| p99 <= IZ_ESIK (eski harfin yerinde leke).
Esikler bilinen PASS / FAIL olcumunden (docs/standart499/RAPOR_KART78.md, test_baslik_kapi.py): yerel olcum degerleri orada.
Kullanim: python baslik_kapi.py --girdi GALERI_DIR --yeni CIKTI_DIR --is IS.json --rapor BASLIK.json   (cikis 1 = DUR)
"""
import argparse, json, os, sys
import numpy as np, cv2
from PIL import Image

BANT = (300, 300, 2700, 470)          # degistir.BASLIK_GENIS ile ayni
EKLER = ('_W07_MB.jpg', '_W08_DB.jpg', '_W09_PW.jpg')
DEGISMEDI_FARK = 8.0
# Esikler (yerel olcum 29 Kas, JPEG dosyalarindan; test_baslik_kapi.py ayni ornekler):
#   bilinen PASS onayli CL W07 (Drive cikti, onayli ile sha256 ayni) IoU 0.9972 ve 70 cift AQUARIUS_ARIES W07 (46254432101) IoU 0.9968: cekirdek 0 px, iz 0
#   Actions 46268127426 (12 kart + CL / ARIES_CANCER): IoU 0.9963-0.9972, cekirdek 0 px, iz 0
#   yeni genis bolge SAGITTARIUS_SAGITTARIUS W07 / W08 / W09, SAGITTARIUS_SCORPIO W07: IoU >= 0.996, cekirdek 0 px, iz 0
#   bilinen FAIL izli kucultme (2f2334c5 yolu) SAGITTARIUS_SCORPIO W07: IoU 0.3109, iz 246.7
#   bilinen FAIL sabit bolge (6c25f56d) SAGITTARIUS_SAGITTARIUS W07: cekirdek 5696 px; SAGITTARIUS_SCORPIO W07 (dar tasma): 99 px
#   bilinen FAIL hic boyanmamis: cekirdek = tum harf
IOU_ESIK = 0.95                       # bilinen PASS en dusuk 0.9963; bilinen FAIL 1 px kayma 0.9049, 2 px 0.8198, kucultme 0.3109
ESKI_RENK_PX = 20
IZ_ESIK = 20.0


def yazi(B):
    W = cv2.GaussianBlur(cv2.morphologyEx(B, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))), (0, 0), 6)
    return np.linalg.norm(W - B, axis=2) > 40


def olc(G, C):
    """G, C: float32 RGB bant dizileri (galeri, cikti). Doner: iou, eski_renk_orani, iz_p99"""
    mg, mc = yazi(G), yazi(C)
    iou = float((mg & mc).sum() / max(1, (mg | mc).sum()))
    fark = np.linalg.norm(C - G, axis=2)
    eski = float((fark[mg] < DEGISMEDI_FARK).mean()) if mg.any() else 1.0          # bilgi (kenar dahil oran)
    cek = cv2.erode(mg.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    eski_px = int(((fark < DEGISMEDI_FARK) & cek).sum())
    yak = cv2.dilate(mc.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)
    iz_m = mg & ~yak
    iz = float(np.percentile(fark[iz_m], 99)) if iz_m.sum() >= 20 else 0.0
    return dict(iou=round(iou, 4), eski_renk_cekirdek_px=eski_px, eski_renk_orani=round(eski, 4), iz_p99=round(iz, 1), iz_px=int(iz_m.sum()),
                yazi_px_galeri=int(mg.sum()), yazi_px_cikti=int(mc.sum()))


def bant(p):
    x0, y0, x1, y1 = BANT
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32)[y0:y1, x0:x1]


def karar(r):
    h = []
    if r['iou'] < IOU_ESIK:
        h.append(f"yazi sekli degisti IoU {r['iou']} < {IOU_ESIK}")
    if r['eski_renk_cekirdek_px'] > ESKI_RENK_PX:
        h.append(f"eski renkte kalan harf cekirdegi {r['eski_renk_cekirdek_px']} px > {ESKI_RENK_PX}")
    if r['iz_p99'] > IZ_ESIK:
        h.append(f"eski yazi izi p99 {r['iz_p99']} > {IZ_ESIK}")
    return h


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--girdi', required=True); ap.add_argument('--yeni', required=True); ap.add_argument('--is', dest='is_json', required=True)
    ap.add_argument('--rapor', required=True)
    a = ap.parse_args(argv)
    if None in (IOU_ESIK, ESKI_RENK_PX, IZ_ESIK):
        raise SystemExit('DUR: baslik kapisi esikleri olculmeden kosulmaz')
    R, hata = {}, []
    for f in json.load(open(a.is_json)):
        if not f.endswith(EKLER):
            continue
        yp = os.path.join(a.yeni, f.replace('.jpg', '_YENI_TUM_ALTIN.jpg'))
        if not os.path.isfile(yp):
            hata.append(f'{f}: cikti yok'); continue
        r = olc(bant(os.path.join(a.girdi, f)), bant(yp))
        r['hata'] = karar(r); R[f] = r
        hata += [f'{f}: {x}' for x in r['hata']]
    json.dump(dict(esik=dict(iou=IOU_ESIK, eski_renk_px=ESKI_RENK_PX, iz=IZ_ESIK, degismedi_fark=DEGISMEDI_FARK), dosyalar=R, hata=hata,
                   durum='PASS' if not hata else 'DUR'), open(a.rapor, 'w'), indent=1)
    print('BASLIK_KAPI', 'PASS' if not hata else 'DUR', hata, flush=True)
    return 0 if not hata else 1


if __name__ == '__main__':
    sys.exit(main())
