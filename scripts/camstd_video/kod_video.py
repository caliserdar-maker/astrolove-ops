#!/usr/bin/env python3
"""Cam odul / akrilik standee kod videosu (ucretsiz, AI yok). Onayli yol (Merkez 11 Ara): duragan sahne gorselinden kodla kamera
hareketi; hareket 1. karede baslar, durmadan cift sembolune gider (log olcekli yakinlasma 1.0 -> 2.6), 6 sn, 30 fps, 960x720,
libx264, sessiz. Sahne gorseli PARAMETREDIR (stüdyo, Blender render vb.); hedef her ciftin tasarimindaki sembolden bulunur:
tasarimda sembol sinir kutusu merkezi, sahnedeki tasarim dortgenine (geo.json) perspektifle tasinir.

Kullanim:
  kod_video.py --urun cam|standee --sahne SAHNE.jpg --geo GEO.json --tasarim TASARIM.png --cikti KLASOR --ad AD
GEO.json: {"tasarim_dortgeni_TL_TR_BR_BL": [[x,y]x4]} (ust duzeyde ya da tek alt sozlukte; sahne pikseli).
Cikti: KLASOR/VIDEO_<AD>.mp4, KLASOR/VIDEO_<AD>.json (olcum + kapilar), kare_000/001/090/179 png (tam boy goz kontrolu).
Cikis 0 = tum kapilar PASS; 1 = kapi FAIL (mp4 yazilmaz) ya da girdi hatasi.

Kapilar: sahne 4:3 (+-%0.5) ve son karede kaynak kirpimi >= 960 px (buyutme yok); tasarim boyutu urune uygun; sembol bulundu;
dortgen disbukey, saat yonunde TL-TR-BR-BL ve TL sol ustte (ters / kaydirilmis kose sirasi DUR); dortgen sahne icinde; her karede
kadraj (dikey kirpim cikti oranindan: H*w0/(W*z)) sahne icinde (kenar tekrari yok); 1. karede hareket ve ilk adim >= ortalama adim
(yavas baslangic yok); hedefe (son kare merkezi) uzaklik hicbir karede artmaz (yon donusu / sallanma yok); her ardisik karede olcek artisi >= OLCEK_ADIM_MIN (durmaz, neredeyse durma da yok); olcek adimi kare kare artmaz (ortada
yavaslayip yeniden hizlanma yok, tolerans ADIM_ARTIS_TOL); kare basi olcek artisi
<= %1.2 ve kaydirma <= PAN_MAX cikti px/kare, kaydirma hizi degisimi <= PAN_IVME_MAX px/kare^2 (cok hizli / sicrama yok);
son karede sembol kutusu kadraj icinde, her kenara >= %4 pay; 180 kare; mp4 geri okuma 180 kare 960x720, tek video akisi, ses akisi yok."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np

W, H, FPS, SN, Z1 = 960, 720, 30, 6.0, 2.6         # onayli kod videosu (Merkez 11 Ara) ile ayni
HIZ_MAX, PAY_MIN, ORAN_PAY = 0.012, 0.04, 0.005
ILK_HIZ_MIN = 1.0
# Onayli egriden (kareler(), 11 Ara) olculen sinirlar; olcum 11 Ara, bu dosyanin egri()/kareler() ile, sahne 3000x2250 / 4000x3000 ve
# ORAN_PAY icindeki en yuksek sahneler 3000x2261 / 4000x3015 (h0 < 0.75*w0 olan sahne 1. karede dikey tasar, tasma kapisi FAIL);
# w0 2496-12000 taramasi (1 px adim, her w0 icin ORAN_PAY icindeki en yuksek h0, 4 kose hedefi, tas 0.4999 px; olcum 11 Ara): en kotu
# 4.1226 px/kare (4.12260, 2522x1901; 2526x1904 4.12258), 0.23912 px/kare^2 (ayni sahne); 9505 sahnenin hicbirinde kapi FAIL yok. Olcek artisi hedeften bagimsizdir (yalniz egri): onayli en kucuk 3.906e-4 (kare 178->179).
# Kaydirma (cikti px, kare i olceginde) hedefe baglidir: en kotu kabul edilebilir hedef = son karede kadraj sahne kosesine degen hedef
# (tasma kapisinin izin verdigi en uzak nokta, tas = 0.5 px); onayli en buyuk 4.1226 px/kare (2522x1901), hiz degisimi
# en buyuk 0.23912 px/kare^2. PAN_MAX / PAN_IVME_MAX olculen en kotunun 2 ondalik YUKARI yuvarlamasi (pay 0.0074 px ve 0.0009;
# 4.12 secilseydi onayli egri sinir hedefte FAIL verirdi); OLCEK_ADIM_MIN olculenin 2 anlamli basamak ASAGI yuvarlamasi.
OLCEK_ADIM_MIN = 3.9e-4
PAN_MAX = 4.13
PAN_IVME_MAX = 0.24
# Olcek adimi (z[i+1]/z[i] - 1) onayli egride her karede kesin azalir (yalniz egriye bagli, hedef ve sahneden bagimsiz). Olcum 11 Ara,
# mpmath 60 basamak ile tam deger: ardisik adim azalisi en az 2.8067e-05 (ilk iki adim arasi), en cok 2.3774e-04; float64 (numpy 2.5.5) hata:
# adim 3.3e-16, adim farki 5.6e-16 (sahne 2526x1904 / 3000x2250 / 4000x3015 / 12000x9000 ayni). ADIM_ARTIS_TOL = 1e-12: olculen
# kayan nokta gurultusunun ~1800 kati (yanlis FAIL yok), onayli en kucuk azalisin 28000'de biri (gercek artis kacmaz). Sabit adim
# (fark 0) gecer.
ADIM_ARTIS_TOL = 1e-12
# Tasarim: boyut; sembol bolgesi ust ALT_SINIR orani (alttaki kucuk burc isaretleri, isimler, mesaj disarida). Olcum 11 Ara, galeri78
# tasarimlari 78 cift x 2 urun (olcum_tasarim.py, acilmis maske): sembol alti cam en cok 0.563, standee en cok 0.568; kucuk isaretler
# en erken cam 0.624, standee 0.623. BOS_BANT: bu bantta acilmis murekkep varsa sembol sinira degiyor / isaret yukari kaymis -> DUR.
TASARIM = {"cam": dict(boyut=(1425, 2250)), "standee": dict(boyut=(1200, 1800))}
ALT_SINIR = 0.59
BOS_BANT = (0.575, 0.605)
ACMA_ORAN = 9 / 1425                                  # ince cember cizgisini atan acma cekirdegi (tasarim enine oranla)
ALAN_MIN_ORAN = 2000 / (1425 * 2250)


def egri(t):
    return 1 - (1 - t) ** 1.6


def kareler(w0, h0, hedef, n=int(FPS * SN)):
    """(z, cx, cy) listesi: onayli kod_video.py dongusunun aynisi."""
    c0, L = (w0 / 2, h0 / 2), []
    for i in range(n):
        e = egri(i / (n - 1)) * 0.97 + 0.03 * (i / (n - 1))
        z = np.exp(np.log(Z1) * e)
        L.append((float(z), c0[0] + (hedef[0] - c0[0]) * e, c0[1] + (hedef[1] - c0[1]) * e))
    return L


def matris(w0, z, cx, cy):
    s = W / (w0 / z)
    return np.array([[s, 0, W / 2 - s * cx], [0, s, H / 2 - s * cy]], dtype=np.float64), s


def tasarim_oku(yol, urun):
    im = cv2.imread(str(yol), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise SystemExit(f"DUR: tasarim okunamadi {yol}")
    h, w = im.shape[:2]
    if (w, h) != TASARIM[urun]["boyut"]:
        raise SystemExit(f"DUR: {urun} tasarimi {w}x{h} (beklenen {TASARIM[urun]['boyut']})")
    if im.ndim == 2:
        return im.astype(np.float32)
    if im.shape[2] == 4:                               # alfa: seffaf yerler zemin sayilir (siyah)
        a = im[..., 3:4].astype(np.float32) / 255
        im = (im[..., :3].astype(np.float32) * a).astype(np.uint8)
    return cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32)


def sembol_kutu(g):
    """Gri tasarim -> (merkez (x, y), kutu (x0, y0, x1, y1)). Murekkep = zemin medyanindan >64 farkli piksel (cam: koyu murekkep
    acik zemin; standee: acik gumus koyu zemin). Ince cember acma ile atilir; ust ALT_SINIR disi yok sayilir."""
    h, w = g.shape
    m = (np.abs(g - np.median(g)) > 64).astype(np.uint8)
    k = max(3, int(round(w * ACMA_ORAN)) | 1)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    if m[int(h * BOS_BANT[0]):int(h * BOS_BANT[1])].any():
        raise SystemExit(f"DUR: sembol / isaret sinir bandinda ({BOS_BANT}); yerlesim olculen araligin disinda")
    m[int(round(h * ALT_SINIR)):] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    buyuk = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > ALAN_MIN_ORAN * w * h]
    if not buyuk:
        raise SystemExit("DUR: tasarimda sembol bulunamadi")
    ys, xs = np.nonzero(np.isin(lab, buyuk))
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    return ((x0 + x1) / 2, (y0 + y1) / 2), (x0, y0, x1, y1)


def dortgen_oku(yol):
    d = json.load(open(yol, encoding="utf-8"))
    A = "tasarim_dortgeni_TL_TR_BR_BL"
    if A not in d:
        alt = [v for v in d.values() if isinstance(v, dict) and A in v]
        if len(alt) != 1:
            raise SystemExit(f"DUR: geo.json'da tek '{A}' yok")
        d = alt[0]
    q = np.float32(d[A])
    if q.shape != (4, 2):
        raise SystemExit(f"DUR: dortgen bicimi {q.shape}")
    kenar = np.roll(q, -1, axis=0) - q
    capraz = [float(kenar[i, 0] * kenar[(i + 1) % 4, 1] - kenar[i, 1] * kenar[(i + 1) % 4, 0]) for i in range(4)]
    if min(capraz) <= 0:                                  # goruntu ekseni (y asagi): saat yonu = tum capraz carpimlar > 0
        raise SystemExit(f"DUR: dortgen disbukey degil ya da saat yonunde TL-TR-BR-BL degil (capraz {capraz})")
    t = q.sum(axis=1)
    if int(np.argmin(t)) != 0 or int(np.argmax(t)) != 2 or not (q[0, 0] < q[1, 0] and q[0, 1] < q[3, 1]):
        raise SystemExit("DUR: dortgen kose sirasi: TL sol ustte degil (TL-TR-BR-BL beklenir)")
    return q


def kapilar(w0, h0, K, kutu_sahne, q):
    h = []
    if abs((w0 / h0) / (4 / 3) - 1) > ORAN_PAY:
        h.append(f"sahne orani {w0}x{h0} (4:3 degil)")
    if w0 / Z1 < W:
        h.append(f"sahne dar: son kirpim {w0 / Z1:.0f} px < {W} (buyutme)")
    if q[:, 0].min() < 0 or q[:, 1].min() < 0 or q[:, 0].max() > w0 or q[:, 1].max() > h0:
        h.append("tasarim dortgeni sahne disinda")
    if len(K) != int(FPS * SN):
        h.append(f"kare {len(K)}")
    har = [abs(K[i + 1][0] / K[i][0] - 1) + np.hypot(K[i + 1][1] - K[i][1], K[i + 1][2] - K[i][2]) / w0 for i in range(len(K) - 1)]
    if har[0] <= 1e-5:
        h.append("1. karede hareket yok")
    elif har[0] < ILK_HIZ_MIN * float(np.mean(har)):          # onayli egri: ilk adim / ortalama = 1.58 (olcum 11 Ara); yavas baslangic yok
        h.append(f"yavas baslangic: ilk adim ortalamanin {har[0] / np.mean(har):.2f} kati (< {ILK_HIZ_MIN})")
    olc_adim = [K[i + 1][0] / K[i][0] - 1 for i in range(len(K) - 1)]
    if min(olc_adim) < OLCEK_ADIM_MIN:
        h.append(f"hareket duruyor / neredeyse duruyor: kare basi olcek artisi en az {min(olc_adim):.2e} (< {OLCEK_ADIM_MIN})")
    adim_fark = np.diff(olc_adim) if len(olc_adim) > 1 else np.zeros(1)
    if adim_fark.max() > ADIM_ARTIS_TOL:                  # onayli egri: adim kesin azalan (en az azalis 2.8e-05)
        h.append(f"yavaslayip yeniden hizlaniyor: olcek adimi kare {int(adim_fark.argmax()) + 1}->{int(adim_fark.argmax()) + 2} "
                 f"+{adim_fark.max():.2e} artiyor (> {ADIM_ARTIS_TOL})")
    pv = np.array([[(K[i + 1][1] - K[i][1]) * W * K[i][0] / w0, (K[i + 1][2] - K[i][2]) * W * K[i][0] / w0] for i in range(len(K) - 1)])
    pan = np.hypot(pv[:, 0], pv[:, 1])
    ivme = np.hypot(*np.diff(pv, axis=0).T) if len(pv) > 1 else np.zeros(1)
    uz = [float(np.hypot(cx - K[-1][1], cy - K[-1][2])) for _, cx, cy in K]
    art = max(uz[i + 1] - uz[i] for i in range(len(uz) - 1))
    if art > 1e-6:                                        # onayli egri: e kesin artan -> uzaklik kesin azalan (hedef merkezdeyse 0)
        h.append(f"yon donusu: hedefe uzaklik bir karede +{art:.3f} sahne px artiyor")
    if pan.max() > PAN_MAX:
        h.append(f"cok hizli kaydirma: {pan.max():.2f} cikti px/kare (kare {int(pan.argmax())}; > {PAN_MAX})")
    if ivme.max() > PAN_IVME_MAX:
        h.append(f"kaydirma sicramasi: hiz degisimi {ivme.max():.2f} px/kare^2 (kare {int(ivme.argmax())}; > {PAN_IVME_MAX})")
    tas = max(max(w0 / z / 2 - cx, cx + w0 / z / 2 - w0, H * w0 / (W * z) / 2 - cy, cy + H * w0 / (W * z) / 2 - h0) for z, cx, cy in K)
    if tas > 0.5:
        h.append(f"kadraj sahne disina tasiyor ({tas:.0f} px; kenar tekrari gorunur)")
    hiz = max(K[i + 1][0] / K[i][0] - 1 for i in range(len(K) - 1))
    if hiz > HIZ_MAX:
        h.append(f"cok hizli: kare basi olcek +{hiz:.3%}")
    M, _ = matris(w0, *K[-1])
    p = cv2.transform(np.float32(kutu_sahne)[None], M)[0]
    x0, y0, x1, y1 = (float(v) for v in (p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()))
    pay = min(x0 / W, y0 / H, (W - x1) / W, (H - y1) / H)
    if pay < PAY_MIN:
        h.append(f"son karede sembol kenara {pay:.1%} (< %4)")
    return h, dict(kadraj_tasma_px=tas, ilk_hareket=har[0], min_hareket=min(har), max_olcek_artisi=hiz, min_olcek_artisi=min(olc_adim),
                max_olcek_adim_artisi=float(adim_fark.max()),
                max_kaydirma_px=float(pan.max()), max_kaydirma_ivme=float(ivme.max()), son_sembol_kutu=[x0, y0, x1, y1], son_pay=pay)


def akislar(yol):
    """ffmpeg -i ciktisindan (video, ses) akis sayisi. Video akisi bulunamazsa ayristirma bozuk sayilir -> DUR."""
    e = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-i", str(yol)], capture_output=True, text=True).stderr
    v = len(re.findall(r"Stream #\d+:\d+.*?: Video:", e))
    a = len(re.findall(r"Stream #\d+:\d+.*?: Audio:", e))
    if v == 0:
        raise SystemExit(f"DUR: {yol} akis listesi okunamadi")
    return v, a


def mp4_oku(yol):
    r = imageio_ffmpeg.read_frames(str(yol)); meta = next(r)
    n = sum(1 for _ in r)
    v, a = akislar(yol)
    return n, tuple(meta["size"]), v, a


def uret(urun, sahne, geo, tasarim, cikti, ad):
    cikti = Path(cikti); cikti.mkdir(parents=True, exist_ok=True)
    g = tasarim_oku(tasarim, urun); th, tw = g.shape
    (mx, my), (bx0, by0, bx1, by1) = sembol_kutu(g)
    q = dortgen_oku(geo)
    P = cv2.getPerspectiveTransform(np.float32([[0, 0], [tw, 0], [tw, th], [0, th]]), q)
    hedef = cv2.perspectiveTransform(np.float32([[[mx, my]]]), P)[0, 0]
    kutu = cv2.perspectiveTransform(np.float32([[[bx0, by0], [bx1, by0], [bx1, by1], [bx0, by1]]]), P)[0]
    im = cv2.imread(str(sahne))
    if im is None:
        raise SystemExit(f"DUR: sahne okunamadi {sahne}")
    h0, w0 = im.shape[:2]
    K = kareler(w0, h0, hedef)
    hata, olc = kapilar(w0, h0, K, kutu, q)
    R = dict(ad=ad, urun=urun, sahne=f"{w0}x{h0}", sembol_tasarim=[mx, my], sembol_kutu_tasarim=[bx0, by0, bx1, by1],
             hedef_sahne=[float(v) for v in hedef], **olc)
    mp4 = cikti / f"VIDEO_{ad}.mp4"
    if not hata:
        yaz = imageio_ffmpeg.write_frames(str(mp4), (W, H), fps=FPS, codec="libx264", quality=None, bitrate="3000k",
                                          output_params=["-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart"])
        yaz.send(None)
        sec = {0: "ilk", 1: "ikinci", len(K) // 2: "orta", len(K) - 1: "son"}
        for i, (z, cx, cy) in enumerate(K):
            M, s = matris(w0, z, cx, cy)
            f = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            yaz.send(np.ascontiguousarray(f[:, :, ::-1]))
            if i in sec:
                cv2.imwrite(str(cikti / f"{ad}_kare_{i:03d}_{sec[i]}.png"), f)
        yaz.close()
        geri = []
        try:
            n, boy, nv, na = mp4_oku(mp4)
        except SystemExit as e:                           # akis listesi okunamadi: mp4 kalmaz, json yazilir
            geri.append(f"mp4 geri okuma: {e}")
        else:
            R.update(mp4_kare=n, mp4_boyut=list(boy), mp4_video_akis=nv, mp4_ses_akis=na)
            if n != len(K) or boy != (W, H):
                geri.append(f"mp4 geri okuma {n} kare {boy}")
            if na != 0 or nv != 1:
                geri.append(f"mp4 akislari: {nv} video, {na} ses (1 video, 0 ses beklenir)")
        if geri:
            hata += geri
            mp4.unlink()
    R.update(kapi="PASS" if not hata else "FAIL", hata=hata)
    json.dump(R, open(cikti / f"VIDEO_{ad}.json", "w", encoding="utf-8"), indent=1, default=float)
    return R


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--urun", required=True, choices=sorted(TASARIM))
    for x in ("sahne", "geo", "tasarim", "cikti", "ad"):
        a.add_argument(f"--{x}", required=True)
    o = a.parse_args(argv)
    R = uret(o.urun, o.sahne, o.geo, o.tasarim, o.cikti, o.ad)
    print(o.ad, R["kapi"], R["hata"])
    return 0 if R["kapi"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
