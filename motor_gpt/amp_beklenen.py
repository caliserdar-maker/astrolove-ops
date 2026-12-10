"""& kapisi (f) ek kosulu: uretimin BEKLENEN & goruntusu ile son sayfa farki (10 Ara 2026, #108 yeniden tasarim; Merkez karari).

Beklenen E, renk_uyum.py & bindirmesiyle AYNI formul ve AYNI girdilerle kurulur:
  GL = Lab(G8) + dk (dk = renk_olcum kaydirma.amp<i>), Gn = RGB(GL), Aa = GaussianBlur(A8 / 255, 0.5),
  E  = Gn * Aa + Once * (1 - Aa)   (Once = bindirme ONCESI sayfa <c>_GPT_7200x10800; HALKA_DUZELT=1 ise .png, degilse .jpg)
D = dE76(Lab(son), Lab(E)). IC: Aa >= 0.5; DIS HALKA: Aa < 0.5 ve dilate(A8 > 0, 9x9). Her biri icin D > ESIK bagli kume
en buyugu <= 0.5 * kal^2 (kal: A8 > 127 mesafe donusumu ortancasi x 2; leke kosuluyla ayni sinir).

ESIK = 8 dE (olcum 10 Ara, Actions 48437421820, sahte isim, motor ed3c7dfe; 8 gercek kesit MB halka / MB / DB / PW x uzun / kisa):
  temiz: en buyuk tek piksel D 6.8, D > 8 kume 0 (sinir 50-72); ic p99 <= 2.1, dis p99 <= 4.1.
  kusur: 37 kusur x 8 kesit = 296 / 296 FAIL; en dar kusur (dis halka 2 px gumus / siyah) kume 258-312, sinirin 4.3 kati.
  ESIK 10'da %10 renk sapmasi kacar (16 / 296), bu yuzden 8.

FAIL-CLOSED: bindirme oncesi sayfa, amp.json, alfa / yuzey dosyasi ya da kaydirma okunamazsa, bozuksa, boyut / sayi / konum
tutmazsa sonuc PASS=False ve 'hata' alani (sessiz PASS yok)."""
import json
import os

import cv2
import numpy as np
from PIL import Image

ESIK = 8.0
PAD = 40


def once_yolu(IS, c):
    """renk_uyum.py ile ayni kaynak: HALKA_DUZELT=1 -> kayipsiz .png, degilse .jpg."""
    return f'{IS}/{c}/{c}_GPT_7200x10800.' + ('png' if os.environ.get('HALKA_DUZELT') == '1' else 'jpg')


def _lab(x):
    return cv2.cvtColor((np.clip(x, 0, 255) / 255).astype(np.float32), cv2.COLOR_RGB2Lab)


def _kume(b):
    n, _, st, _ = cv2.connectedComponentsWithStats(b.astype(np.uint8), 8)
    return int(st[1:, cv2.CC_STAT_AREA].max()) if n > 1 else 0


def _hata(i, mesaj):
    return dict(amp=i, PASS=False, hata=mesaj)


def kapi(P, once, amp_json, kaydirma, konum, beklenen):
    """P: son sayfa (H, W, 3); once: bindirme oncesi sayfa yolu; amp_json: amp.json yolu; kaydirma: renk_olcum['kaydirma'];
    konum: siparis.json amp.konum ([x, y, h, w] listesi); beklenen: tagline'daki & sayisi. Doner dict(ampler=[...], PASS)."""
    try:
        Q = json.load(open(amp_json))
        assert isinstance(Q, list) and len(Q) == beklenen == len(konum), f'& sayisi: amp.json {len(Q) if isinstance(Q, list) else "?"}, konum {len(konum)}, tagline {beklenen}'
        with Image.open(once) as im:
            im.load(); O = np.asarray(im.convert('RGB'))
        assert O.shape == P.shape, f'once boyut {O.shape} != son {P.shape}'
    except Exception as e:                                    # noqa: BLE001  fail-closed: okunamayan girdi FAIL
        return dict(ampler=[_hata(0, f'{type(e).__name__}: {e}')], PASS=False)
    out = []
    for i, (q, kn) in enumerate(zip(Q, konum), 1):
        try:
            A8 = np.load(q['alfa']); G8 = np.load(q['yuzey']).astype(np.float32); x, y = int(q['x']), int(q['y']); h, w = A8.shape
            assert A8.dtype == np.uint8 and G8.shape == (h, w, 3), f'alfa {A8.dtype} {A8.shape} / yuzey {G8.shape}'
            assert [x, y, h, w] == [int(v) for v in kn], f'konum {[x, y, h, w]} != siparis {kn}'
            assert 0 <= x and 0 <= y and x + w <= P.shape[1] and y + h <= P.shape[0], 'konum sayfa disinda'
            dk = np.asarray(kaydirma[f'amp{i}'], np.float32)
            assert dk.shape == (3,) and np.isfinite(dk).all(), f'kaydirma amp{i} {dk}'
            assert (A8 > 127).any(), 'alfa bos'
        except Exception as e:                                # noqa: BLE001
            out.append(_hata(i, f'{type(e).__name__}: {e}')); continue
        y0, x0 = max(y - PAD, 0), max(x - PAD, 0); y1, x1 = min(y + h + PAD, P.shape[0]), min(x + w + PAD, P.shape[1])
        S = P[y0:y1, x0:x1].astype(np.float32); E = O[y0:y1, x0:x1].astype(np.float32); oy, ox = y - y0, x - x0
        GL = cv2.cvtColor(G8 / 255, cv2.COLOR_RGB2Lab) + dk
        Gn = np.clip(cv2.cvtColor(GL, cv2.COLOR_Lab2RGB), 0, 1) * 255
        Aa = cv2.GaussianBlur(A8.astype(np.float32) / 255, (0, 0), 0.5)[..., None]
        E[oy:oy + h, ox:ox + w] = Gn * Aa + E[oy:oy + h, ox:ox + w] * (1 - Aa)
        AaP = np.zeros(S.shape[:2], np.float32); AaP[oy:oy + h, ox:ox + w] = Aa[..., 0]
        a8P = np.zeros(S.shape[:2], np.uint8); a8P[oy:oy + h, ox:ox + w] = A8
        D = np.sqrt(((_lab(S) - _lab(E)) ** 2).sum(2))
        ic = AaP >= 0.5; dis = (AaP < 0.5) & (cv2.dilate((a8P > 0).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0)
        m = A8 > 127; kal = float(np.median(cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5)[m])) * 2; sinir = int(0.5 * kal * kal)
        ki, kd = _kume((D > ESIK) & ic), _kume((D > ESIK) & dis)
        out.append(dict(amp=i, ic_kume=ki, dis_kume=kd, sinir=sinir, esik=ESIK, ic_p99=round(float(np.percentile(D[ic], 99)), 2),
                        dis_p99=round(float(np.percentile(D[dis], 99)), 2), PASS=bool(ki <= sinir and kd <= sinir)))
    return dict(ampler=out, PASS=bool(len(out) == beklenen and all(a['PASS'] for a in out)))
