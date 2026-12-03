#!/usr/bin/env python3
"""SAHTE PW ornegi icin beyaz zemin kapi olcumu (4 Ara 2026, Secenek A madde 3; yalniz siparis-yardimci mod=pw_ornek). Gercek siparis YOK.
Uretilen (sahte isimli) teslim dosyasi uzerinde, kapi kodu DEGISMEDEN:
  1) kirmizi nokta (kesit_olcum.kirmizi_tara, baski): temiz teslim -> PASS beklenir; kenar seridine 6x6 parlak kirmizi (220, 40, 40)
     eklenip JPEG q97 4:4:4 ile yeniden kodlanmis kopya (Pillow libjpeg; teslim mozjpeg q97, nicemleme tablolari farkli) -> FAIL beklenir (bilinen FAIL; inceleme 4 Ara ORTA 6:
     kodlanmamis diziye basilan nokta her zeminde FAIL verirdi).
  2) mavi kanal halka olcusu (halka_kapi.kapi, kaynaksiz = yalniz mutlak halka_bant; PW'de karar vermez, BILGI): temiz teslim ve zemin
     merkezli es merkezli halka (mavi kanal, genlik GENLIK seviye, yaricap < 1500 px @3300) eklenmis kopya. Ciktida iki bant ve TAVAN.
Cikti: CIKTI/PW_KAPI_OLCUM.json (+ KONTROL goruntuleri); cikis 1 = kirmizi beklentisi tutmadi (kapi beyazda ise yaramiyor) ya da hata.
Kullanim: pw_ornek_fail.py TESLIM_JPG OLCU CIKTI"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, str(Path(__file__).resolve().parent))
import halka_kapi as HK  # noqa: E402
import kesit_olcum as KO  # noqa: E402
import zemin_duzelt as Z  # noqa: E402

GENLIK = 6.0                      # mavi kanal halka genligi (0-255); MB bilinen FAIL ornekleri 0.19-0.35 HP genligi verdi (test_halka_23_akis)
NOKTA = (220, 40, 40)             # kesit_olcum SACAK_MAX_R ustu parlak kirmizi (test_kesit_olcum bilinen FAIL ile ayni renk)


def nokta_ekle(a):
    b = a.copy(); H = b.shape[0]; b[H // 2:H // 2 + 6, 2:8] = NOKTA; return b


def jpeg(a, q=97):
    """JPEG q97, 4:4:4 (Pillow libjpeg; teslim mozjpeg q97 ile yazilir, tablolar farkli) -> cozulmus dizi. Siddetli sinyal (6x6
    doymus kirmizi): beyaz zeminde kodlama sonrasi da yakalandigini gosterir, kucuk / soluk nokta hassasiyetini OLCMEZ."""
    import io
    b = io.BytesIO(); Image.fromarray(a).save(b, "JPEG", quality=q, subsampling=0); return np.asarray(Image.open(b).convert("RGB"))


def halka_ekle(a, olcu):
    H, W = a.shape[:2]; cx, cy, _ = Z.merkez(olcu); k = W / Z.OLCU[olcu][0]; cx, cy = cx * k, cy * k; s = W / 3300.0
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r = np.hypot(xx - cx, yy - cy)
    b = a.astype(np.float32)
    b[..., 2] -= GENLIK * (0.5 + 0.5 * np.sin(2 * np.pi * r / (180 * s))) * (r < 1500 * s)   # beyaz 255'te doymus: asagi yonde
    return np.clip(np.round(b), 0, 255).astype(np.uint8)


def main(a):
    teslim, olcu, cikti = Path(a[0]), a[1], Path(a[2]); cikti.mkdir(parents=True, exist_ok=True)
    A = np.asarray(Image.open(teslim).convert("RGB"))
    o = {"dosya": teslim.name, "olcu": olcu}
    temiz = KO.kirmizi_tara(Image.fromarray(A)); bozuk = KO.kirmizi_tara(Image.fromarray(jpeg(nokta_ekle(A))))
    o["kirmizi"] = dict(temiz_PASS=temiz["PASS"], nokta_PASS=bozuk["PASS"], nokta_piksel_sol=bozuk["sol"]["piksel"],
                        beklenti_tuttu=bool(temiz["PASS"] is True and bozuk["PASS"] is False))
    hk = {}
    for ad, img in (("temiz", A), ("halkali", halka_ekle(A, olcu))):
        y = cikti / f"PW_{ad}.jpg"
        Image.fromarray(img).save(y, quality=100, subsampling=0, dpi=(300, 300))
        r = HK.kapi(y, olcu, cikti, "baski")
        hk[ad] = dict(halka_bant=r.get("halka_bant"), mavi_profil_std=r.get("mavi_profil_std"), hata=r.get("hata"),
                      zemin_piksel=(r.get("olcu_ayrinti") or {}).get("zemin_piksel"), guvenli_bin=(r.get("olcu_ayrinti") or {}).get("guvenli_bin"))
        y.unlink()
    hk["tavan"] = HK.TAVAN["baski"]; hk["genlik"] = GENLIK
    hk["ayirt_ediyor"] = bool(hk["temiz"]["halka_bant"] is not None and hk["halkali"]["halka_bant"] is not None
                              and hk["temiz"]["halka_bant"] <= hk["tavan"] < hk["halkali"]["halka_bant"])
    o["halka_mavi_bilgi"] = hk
    json.dump(o, open(cikti / "PW_KAPI_OLCUM.json", "w"), indent=1)
    print("PW_KAPI_OLCUM", json.dumps(o))
    return 0 if o["kirmizi"]["beklenti_tuttu"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
