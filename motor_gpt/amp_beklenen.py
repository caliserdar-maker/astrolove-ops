"""& kapisi (f) ek kosulu: uretimin BEKLENEN & goruntusu ile son sayfa farki (10 Ara 2026, #108 yeniden tasarim; Merkez karari).

Beklenen E, renk_uyum.py & bindirmesiyle AYNI formul ve AYNI girdilerle kurulur:
  GL = Lab(G8) + dk (dk = renk_olcum kaydirma.amp<i>), Gn = RGB(GL), Aa = GaussianBlur(A8 / 255, 0.5),
  E  = Gn * Aa + Once * (1 - Aa)   (Once = bindirme ONCESI sayfa <c>_GPT_7200x10800; HALKA_DUZELT=1 ise .png, degilse .jpg)
D = dE76(Lab(son), Lab(E)). IC: Aa >= 0.5; DIS HALKA: Aa < 0.5 ve dilate(A8 > 0, 9x9). Her biri icin D > ESIK bagli kume
en buyugu <= 0.5 * kal^2 (kal: A8 > 127 mesafe donusumu ortancasi x 2; leke kosuluyla ayni sinir).

ESIK = 8 dE (olcum 10 Ara, Actions 48437421820, sahte isim, motor ed3c7dfe; 8 gercek kesit MB halka / MB / DB / PW x uzun / kisa):
  temiz: en buyuk tek piksel D 6.8, D > 8 kume 0 (sinir 49-72: MB / DB 49, PW 72); ic p99 <= 2.1, dis p99 <= 4.1.
  kusur: 37 kusur x 8 kesit = 296 / 296 FAIL; en dar kusur (dis halka 2 px gumus / siyah) kume 258-312, sinirin 4.3 kati.
  ESIK 10'da %10 renk sapmasi kacar (16 / 296), bu yuzden 8.

10 Ara 2026 aksam (#108 4. tur inceleme, Merkez karari; ESIK 8 ve 0.5 * kal^2 AYNEN, yalniz sikilastirma):
  (1) YAYGIN FARK: ic bolgede D > YAYGIN_ESIK (3) piksel orani <= YAYGIN_ORAN (%0.5). Kenar bulanikligi (sigma 0.4-0.5) ve kismi renk
      kaymasi (dE 6-7, &'in %30-45'i) kume olusturmadan yayilir; eski siluet formulu sigma 0.4 / 0.5'i PW'de yakaliyordu (IoU 0.898 / 0.882),
      9 Ara siluet formulu yakalamiyordu (0.958 / 0.953). Yerel olcum (3 gercek kesit): temiz %0.00; sigma 0.4 %1.8-2.9, 0.5 %10.8-20.7.
  (2) DUSUK ESIK KUMESI: D > ESIK_DUSUK (4) en buyuk kume <= DUSUK_PAY * kal^2 (0.25; 5. turda 0.125, bkz. (5); ic ve dis halka). Daire silinme (altta motorun kendi
      &'i) PW'de 113 px'e, MB / DB'de 49 px'e kadar ESIK 8 kumesinden kaciyordu. Yerel temiz en buyuk D > 4 kume 2 (MB dis).
  (3) DIS HALKA: dilate(A8 > 0) DIS_PX (12) px (eski 4 px; 5-12 px uzak halka kaciyordu). Yerel temiz D > 8 dis kume 0, D > 4 en cok 2.
  (4) TAGLINE KAYDIRMASI: renk_uyum tagline ogesini (alfasi & glifini de icerir) & bindirmesinden ONCE Lab kaydirir; beklenen goruntu ayni
      kaydirmayi (renk_uyum ile ayni formul: L += d * a, a > 0.003) bindirme oncesi sayfaya uygular. kaydirma'da tagline varsa tagline alfasi
      ve konumu ZORUNLU (yoksa FAIL).
  Butun girdi denetimleri assert degil acik FAIL dali (python -O ile de calisir).

10 Ara 2026 gece (#108 5. tur inceleme, Merkez karari; yalniz sikilastirma):
  (5) DUSUK_PAY 0.25 -> 0.125. Olcum (8 gercek kesit, sahte isim, Actions 48437421820 dokumu; temiz ve q100 4:4:4 yeniden kodlanmis):
      yanlis FAIL 0 / 16; en buyuk D > 4 kume 4 (MB kisa q100 dis), sinir 12-18 -> en dar pay 4.5 kat (MB uzun temiz 2 / 12 = 6 kat).
  (6) KODLAMA BAGIMLILIGI (q100): paylar son ana kopya (P) q100 4:4:4 JPEG iken olculdu: siparis_uret / renk_uyum ana kopyayi quality=100,
      subsampling=0 yazar (HALKA_DUZELT=1: halka_kodla.ycc_kaydet qtables=None -> q100). Bindirme oncesi sayfa HALKA_DUZELT=1'de kayipsiz
      PNG, degilse q100 JPEG. Ana kopya kodlamasi q100'den dusurulurse (ornegin dijital teslim tablolari ana kopyaya uygulanirsa) ESIK /
      DUSUK_PAY / YAYGIN_ORAN paylari GECERSIZ: yeniden olculmeden degistirilmez (test_amp_beklenen bu yazimi kaynaktan denetler).

10 Ara 2026 (#108 takip, 5. tur inceleme DUSUK bulgulari; yalniz fail-closed, esik / pay AYNEN):
  (7) olcum adimi da try icinde: ic (Aa >= 0.5) ya da dis bolge bossa (ornegin alfa yalniz tek tuk 128-200 pikselden olusur) ya da olcumde
      beklenmeyen hata olursa o & icin PASS=False + hata (np.percentile bos dizide cokmez; siparis_kapi KAPI.json yazar).
  BILINEN KOR BANT (olcum saglik_20261209/amp5/kacak5.py, 11 kesit, d05dccb0): kisa mesajli kesitlerde (PW / DB / MB kisa, kal^2 ~144,
  sinir4 18) &'in en kalin noktasinda ~25 px'e kadar daire silinme (altta motorun & oncesi sayfasi) bu kosuldan kacar; 30 px ve uzeri
  FAIL. Uzun kesitlerde 20 px FAIL. Koyu leke (x0.6) 20 px'ten itibaren her kesitte FAIL. Eski kapi (siluet + leke) daire silinmeyi
  80 px'e kadar kacirir.

FAIL-CLOSED: bindirme oncesi sayfa, amp.json, alfa / yuzey dosyasi ya da kaydirma okunamazsa, bozuksa, boyut / sayi / konum
tutmazsa sonuc PASS=False ve 'hata' alani (sessiz PASS yok)."""
import json
import os

import cv2
import numpy as np
from PIL import Image

ESIK = 8.0
PAD = 40
ESIK_DUSUK, DUSUK_PAY = 4.0, 0.125    # (2) dusuk esik kumesi <= 0.125 * kal^2 (#108 5. tur: 0.25 -> 0.125 sikilastirma)
YAYGIN_ESIK, YAYGIN_ORAN = 3.0, 0.005  # (1) ic bolgede D > 3 orani <= %0.5
DIS_PX = 12                           # (3) dis halka genisligi (px)


def once_yolu(IS, c):
    """renk_uyum.py ile ayni kaynak: HALKA_DUZELT=1 -> kayipsiz .png, degilse .jpg."""
    return f'{IS}/{c}/{c}_GPT_7200x10800.' + ('png' if os.environ.get('HALKA_DUZELT') == '1' else 'jpg')


def _lab(x):
    return cv2.cvtColor((np.clip(x, 0, 255) / 255).astype(np.float32), cv2.COLOR_RGB2Lab)


def _kume(b):
    n, _, st, _ = cv2.connectedComponentsWithStats(b.astype(np.uint8), connectivity=8)   # anahtar sozcukle: 2. konumsal arguman labels ciktisidir (baglanti degil)
    return int(st[1:, cv2.CC_STAT_AREA].max()) if n > 1 else 0


def _hata(i, mesaj):
    return dict(amp=i, PASS=False, hata=mesaj)


def _sart(kosul, mesaj):
    """assert yerine (python -O'da da calisir): kosul tutmazsa ValueError -> cagiran FAIL dalina duser."""
    if not kosul:
        raise ValueError(mesaj)


def tagline_kaydir(O, ta, tx, ty, d):
    """renk_uyum.py tagline adimi ile AYNI: a = alfa / 255, sec = a > 0.003, Lab += d * a. O: sayfa (float RGB 0-255), yerinde degisir."""
    a = ta.astype(np.float32) / 255; h, w = a.shape
    y0, x0 = max(ty, 0), max(tx, 0); y1, x1 = min(ty + h, O.shape[0]), min(tx + w, O.shape[1])
    if y1 <= y0 or x1 <= x0:
        return O
    a = a[y0 - ty:y1 - ty, x0 - tx:x1 - tx]; reg = O[y0:y1, x0:x1]; sec = a > 0.003
    if not sec.any():
        return O
    L = cv2.cvtColor((reg[sec].reshape(-1, 1, 3) / 255).astype(np.float32), cv2.COLOR_RGB2Lab).reshape(-1, 3) + np.asarray(d, np.float32)[None, :] * a[sec][:, None]
    reg[sec] = np.clip(cv2.cvtColor(L.reshape(-1, 1, 3).astype(np.float32), cv2.COLOR_Lab2RGB).reshape(-1, 3) * 255, 0, 255)
    return O


def kapi(P, once, amp_json, kaydirma, konum, beklenen, tagline=None):
    """P: son sayfa (H, W, 3); once: bindirme oncesi sayfa yolu; amp_json: amp.json yolu; kaydirma: renk_olcum['kaydirma'];
    konum: siparis.json amp.konum ([x, y, h, w] listesi); beklenen: tagline'daki & sayisi; tagline: (alfa uint8, x, y) renk_uyum'un
    kaydirdigi tagline ogesi (kaydirma'da 'tagline' varsa zorunlu). Doner dict(ampler=[...], PASS)."""
    try:
        Q = json.load(open(amp_json))
        _sart(isinstance(Q, list) and len(Q) == beklenen == len(konum), f'& sayisi: amp.json {len(Q) if isinstance(Q, list) else "?"}, konum {len(konum)}, tagline {beklenen}')
        with Image.open(once) as im:
            im.load(); O = np.asarray(im.convert('RGB'))
        _sart(O.shape == P.shape, f'once boyut {O.shape} != son {P.shape}')
        O = O.astype(np.float32)
        if 'tagline' in (kaydirma or {}):
            dt_ = np.asarray(kaydirma['tagline'], np.float32)
            _sart(dt_.shape == (3,) and np.isfinite(dt_).all(), f'kaydirma tagline {dt_}')
            _sart(tagline is not None, 'kaydirma tagline var ama tagline alfasi / konumu verilmedi')
            ta, tx, ty = tagline
            _sart(isinstance(ta, np.ndarray) and ta.dtype == np.uint8 and ta.ndim == 2, f'tagline alfa {getattr(ta, "dtype", None)} {getattr(ta, "shape", None)}')
            O = tagline_kaydir(O, ta, int(tx), int(ty), dt_)
    except Exception as e:                                    # noqa: BLE001  fail-closed: okunamayan girdi FAIL
        return dict(ampler=[_hata(0, f'{type(e).__name__}: {e}')], PASS=False)
    out = []
    for i, (q, kn) in enumerate(zip(Q, konum), 1):
        try:
            A8 = np.load(q['alfa']); G8 = np.load(q['yuzey']).astype(np.float32); x, y = int(q['x']), int(q['y']); h, w = A8.shape
            _sart(A8.dtype == np.uint8 and A8.ndim == 2 and G8.shape == (h, w, 3), f'alfa {A8.dtype} {A8.shape} / yuzey {G8.shape}')
            _sart([x, y, h, w] == [int(v) for v in kn], f'konum {[x, y, h, w]} != siparis {kn}')
            _sart(0 <= x and 0 <= y and x + w <= P.shape[1] and y + h <= P.shape[0], 'konum sayfa disinda')
            dk = np.asarray(kaydirma[f'amp{i}'], np.float32)
            _sart(dk.shape == (3,) and np.isfinite(dk).all(), f'kaydirma amp{i} {dk}')
            _sart((A8 > 127).any(), 'alfa bos')
        except Exception as e:                                # noqa: BLE001
            out.append(_hata(i, f'{type(e).__name__}: {e}')); continue
        try:                                                  # olcum de fail-closed (#108 takip DUSUK-1): bos ic / dis bolge ya da beklenmeyen hata -> FAIL
            y0, x0 = max(y - PAD, 0), max(x - PAD, 0); y1, x1 = min(y + h + PAD, P.shape[0]), min(x + w + PAD, P.shape[1])
            S = P[y0:y1, x0:x1].astype(np.float32); E = O[y0:y1, x0:x1].copy(); oy, ox = y - y0, x - x0
            GL = cv2.cvtColor(G8 / 255, cv2.COLOR_RGB2Lab) + dk
            Gn = np.clip(cv2.cvtColor(GL, cv2.COLOR_Lab2RGB), 0, 1) * 255
            Aa = cv2.GaussianBlur(A8.astype(np.float32) / 255, (0, 0), 0.5)[..., None]
            E[oy:oy + h, ox:ox + w] = Gn * Aa + E[oy:oy + h, ox:ox + w] * (1 - Aa)
            AaP = np.zeros(S.shape[:2], np.float32); AaP[oy:oy + h, ox:ox + w] = Aa[..., 0]
            a8P = np.zeros(S.shape[:2], np.uint8); a8P[oy:oy + h, ox:ox + w] = A8
            D = np.sqrt(((_lab(S) - _lab(E)) ** 2).sum(2))
            ic = AaP >= 0.5; dis = (AaP < 0.5) & (cv2.dilate((a8P > 0).astype(np.uint8), np.ones((2 * DIS_PX + 1, 2 * DIS_PX + 1), np.uint8)) > 0)
            _sart(ic.any() and dis.any(), f'olcum bolgesi bos (ic {int(ic.sum())}, dis {int(dis.sum())} piksel)')
            m = A8 > 127; kal = float(np.median(cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5)[m])) * 2; sinir = int(0.5 * kal * kal)
            sinir4 = int(DUSUK_PAY * kal * kal)
            ki, kd = _kume((D > ESIK) & ic), _kume((D > ESIK) & dis)
            ki4, kd4 = _kume((D > ESIK_DUSUK) & ic), _kume((D > ESIK_DUSUK) & dis)
            yay = float((D[ic] > YAYGIN_ESIK).mean())
            out.append(dict(amp=i, ic_kume=ki, dis_kume=kd, sinir=sinir, esik=ESIK, ic_kume4=ki4, dis_kume4=kd4, sinir4=sinir4, esik4=ESIK_DUSUK,
                            yaygin=round(yay, 5), yaygin_sinir=YAYGIN_ORAN, ic_p99=round(float(np.percentile(D[ic], 99)), 2),
                            dis_p99=round(float(np.percentile(D[dis], 99)), 2),
                            PASS=bool(ki <= sinir and kd <= sinir and ki4 <= sinir4 and kd4 <= sinir4 and yay <= YAYGIN_ORAN)))
        except Exception as e:                                # noqa: BLE001
            out.append(_hata(i, f'{type(e).__name__}: {e}'))
    return dict(ampler=out, PASS=bool(len(out) == beklenen and all(a['PASS'] for a in out)))
