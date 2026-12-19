"""KOPYA (tek burc posteri, 19 Ara 2026): kaynak U2 yerel, izlenmeyen dosya C:/Users/Serdar/astrolove-deneme/u2/repo/scripts/yildiz/doku_kapi.py
(main'de yok). Degisen yalniz doku_esle importu: main'deki scripts/siparis_onizle/halka_yama/doku_esle.py PR #200 ile degisti (_taban kalkti);
tb2'nin kullandigi surum (git blob d5fe318, main 187a068) bu klasorde doku_esle.py olarak AYNEN duruyor ve o alinir. Esikler AYNEN.
--- ozgun docstring ---
DOKU ESLEME + j KAPISI, ornek tasarimlar icin ortak (KARARLAR_20261218_32 / _35 / _65..69).
main scripts/siparis_onizle/halka_yama/doku_esle.py (esle, ana_tablo, olcu ozellikleri) + siparis_kapi.py :286-307 esikleri AYNEN.
KAPI main ile AYNI: cekirdek main doku_esle.cekirdek (alfa > 0,95, 5x5 asindirma); cekirdegi < 50 piksel olan oge OLCULEMEDI = FAIL
(Merkez 18 Ara: ince oge icin kapi gevsetilmez; cozum tasarimda: ogeyi olculur kalinliga cikar ya da altin yerine krem / beyaz yap).
Yalniz ESLEME adiminda (kapi degil) ince oge asindirmasiz cekirdekle eslenebilir; kapi yine main cekirdegiyle olcer.
Birden cok sembollu sayfa (katalog): ana = sayfadaki tum ozgun sembollerin yan yana seridi (ana_serit)."""
import sys
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))                 # tb2 surumu doku_esle (d5fe318)
import doku_esle as DE  # noqa: E402

DOKU_L, DOKU_TON, DOKU_INCE, DOKU_INCE_INCE = 4.0, 3.0, 3.0, 4.5     # main siparis_kapi.py :293


def _cek_ince(a8):
    a = np.asarray(a8)
    esik = 242 if a.dtype == np.uint8 else 0.95 * (255 if a.max() > 1.5 else 1)
    return a > esik


def cekirdek_turu(a8):
    return "standart" if int(DE.cekirdek(a8).sum()) >= 50 else "ince_asindirmasiz"


class _IncePatch:
    def __enter__(self):
        self._c = DE.cekirdek; DE.cekirdek = _cek_ince
    def __exit__(self, *a):
        DE.cekirdek = self._c


def u8(a01):
    return np.clip(np.round(np.asarray(a01, np.float32) * 255), 0, 255).astype(np.uint8)


def ana_serit(rgba_list):
    """[RGBA ndarray / Image] -> (rgb float32, alfa uint8) yan yana (sembollerin kendi pikselleri)."""
    ims = [np.asarray(x).astype(np.float32) for x in rgba_list]
    H = max(i.shape[0] for i in ims); W = sum(i.shape[1] for i in ims)
    rgb = np.zeros((H, W, 3), np.float32); a = np.zeros((H, W), np.uint8); x = 0
    for i in ims:
        h, w = i.shape[:2]; rgb[:h, x:x + w] = i[..., :3]; a[:h, x:x + w] = np.clip(np.round(i[..., 3]), 0, 255).astype(np.uint8); x += w
    return rgb, a


def ana_tablo(ana_rgb, ana_a8):
    return DE.ana_tablo(np.array(ana_rgb, np.float32), {"ana": ana_a8}, {"ana": (0, 0)})


def doku_esle(P, z, K, ogeler, T):
    """P yerinde degisir. ogeler: z / K adlari. Doner oge basina esleme raporu (+ cekirdek turu)."""
    rap = {}
    for ad in ogeler:
        if cekirdek_turu(z[ad]) == "standart":
            rap.update(DE.esle(P, z, K, [ad], T=T))
        else:
            with _IncePatch():
                rap.update(DE.esle(P, z, K, [ad], T=T))
            rap[ad]["cekirdek"] = "ince_asindirmasiz"
    return rap


def kapi_j(P, z, K, ogeler, ince_ogeler=(), kati=True):
    """main siparis_kapi j: |dP10/50/90| <= 4, parlama / golge dE00 <= 3, ince orani <= 3,0 (ince_ogeler: 4,5). z / K 'ana' icermeli.
    kati=True (varsayilan, KAPI): yalniz main cekirdegi. kati=False: yalniz BILGI (ince oge asindirmasiz olcu), PASS kararina girmez."""
    ra, aa = DE._bolge(P, z, K, "ana"); A = DE._ozellik(ra, aa)
    R, asim, olculemedi = {}, {}, []
    for ad in ogeler:
        reg, a8 = DE._bolge(P, z, K, ad); tur = cekirdek_turu(a8)
        if tur == "standart" or kati:
            o = DE._ozellik(reg, a8)
        else:
            with _IncePatch():
                o = DE._ozellik(reg, a8)
        if o is None:
            R[ad] = dict(olculemedi=True, cekirdek_px=int(DE.cekirdek(a8).sum())); olculemedi.append(ad); continue
        v = dict(cekirdek=tur, n=o["n"], L=[o["P10"], o["P50"], o["P90"]], dP10=round(o["P10"] - A["P10"], 2), dP50=round(o["P50"] - A["P50"], 2),
                 dP90=round(o["P90"] - A["P90"], 2), parlama_dE00=round(DE._de00(o["parlama"], A["parlama"]), 2),
                 golge_dE00=round(DE._de00(o["golge"], A["golge"]), 2), ince_orani=round(o["ince"] / max(A["ince"], 1e-6), 3),
                 egim_orani=round(o["egim"] / max(A["egim"], 1e-6), 3))
        ie = DOKU_INCE_INCE if ad in ince_ogeler else DOKU_INCE
        v["ince_esik"] = ie
        ih = [k_ for k_ in ("dP10", "dP50", "dP90") if abs(v[k_]) > DOKU_L] + [k_ for k_ in ("parlama_dE00", "golge_dE00") if v[k_] > DOKU_TON] \
            + (["ince_orani"] if v["ince_orani"] > ie else [])
        v["PASS"] = not ih
        if ih:
            asim[ad] = ih
        R[ad] = v
    return dict(ana=dict(L=[A["P10"], A["P50"], A["P90"]], ince=round(A["ince"], 3)), ogeler=R, asim=asim, olculemedi=olculemedi,
                esik=dict(L=DOKU_L, ton=DOKU_TON, ince=DOKU_INCE, ince_ince=DOKU_INCE_INCE), PASS=not asim and not olculemedi)


def kapi_j_serit(P, z, K, ogeler, ana_rgb, ana_a8, ince_ogeler=(), kati=True):
    """ana sayfada tek parca degilse (katalog): P'nin sagina ana seridi eklenir, ayni olcu."""
    H = max(P.shape[0], ana_rgb.shape[0]); W = P.shape[1] + ana_rgb.shape[1]
    Q = np.zeros((H, W, 3), np.float32); Q[:P.shape[0], :P.shape[1]] = P; Q[:ana_rgb.shape[0], P.shape[1]:] = ana_rgb
    z2 = {k: v for k, v in z.items() if k != "ana"}; z2["ana"] = ana_a8
    K2 = {k: v for k, v in K.items() if k != "ana"}; K2["ana"] = (P.shape[1], 0)
    return kapi_j(Q, z2, K2, ogeler, ince_ogeler, kati)


def jpeg_geri(img_u8, q=95):
    b = BytesIO(); Image.fromarray(img_u8).save(b, format="JPEG", quality=q, subsampling=0); b.seek(0)
    return np.asarray(Image.open(b).convert("RGB")).astype(np.float32)
