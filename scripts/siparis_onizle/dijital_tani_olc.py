"""TANI (10 Ara 2026, saglik testi madde 5; yalniz tani dali, main'e girmez). 24x30 / 24x36 dijital teslim 20 MB'a sigmiyor (21 Kas olcumu:
q100 77-90 MB; 20 MB alti tek aday L75_C5 halka kodlama bandi FAIL). Bu betik SAHTE isimli kaynaktan (_REF.png) aday kodlamalari uretir ve
her aday icin olcer: bayt, halka kapisi (baski; kodlama bandi + tavan, GEVSETILMEZ, yalniz olculur), REF'e gorsel fark (dE76 tum / oge /
zemin: ort, p99, p99.9; luma SSIM ort ve en kotu 256 px blok), oge dE00 (halka_kapi --ref). Kucultulmus (dpi) adaylar olcum icin tam boya
INTER_CUBIC ile geri buyutulur (baskida gorunen fark). Fark iki kez: REF'e (kodlama oncesi) ve bugunku q100 teslim dosyasina (L100_C1) gore. Cikti: JSON + yakin kesit PNG (REF | aday | fark x8) + istenirse tam JPG.
Musteri verisi YOK. Kullanim: dijital_tani_olc.py REF_KLASORU KOK OLCU1,OLCU2 CIKTI_DIR [--tam-jpg]"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK)); sys.path.insert(0, str(KOK / "halka_yama"))
import halka_kapi as HK  # noqa: E402
import halka_kodla  # noqa: E402
import teslim_jpg  # noqa: E402
from dijital_kodlama_olc import agirlik  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
SINIR = 20_000_000
# ad: (luma_q, kroma_adim, kroma_sigma, alt_ornek 0=4:4:4 2=4:2:0, dpi)
ADAYLAR = {
    "L100_C1": (100, 1, 1.0, 0, 300),            # bugunku yol (q100)
    "L75_C4": (75, 4, 1.0, 0, 300),
    "L70_C4": (70, 4, 1.0, 0, 300),
    "L75_C5": (75, 5, 1.0, 0, 300),
    "L85_C3_s05": (85, 3, 0.5, 0, 300),           # kroma gurultusu yari
    "L90_C3_s05": (90, 3, 0.5, 0, 300),
    "L95_C1_420": (95, 1, 1.0, 2, 300),           # 4:2:0 kroma alt ornekleme
    "L90_C1_420": (90, 1, 1.0, 2, 300),
    "D250_L90_C3": (90, 3, 1.0, 0, 250),          # 250 dpi
    "D250_L85_C3": (85, 3, 1.0, 0, 250),
    "D200_L95_C1": (95, 1, 1.0, 0, 200),          # 200 dpi
    "D200_L90_C3": (90, 3, 1.0, 0, 200),
}
YCC = halka_kodla.YCC


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def kaydet(rgb, yol, ag, lq, cq, sig, alt, seed=1119):
    """halka_kodla.ycc_kaydet ile ayni (YCbCr TPDF + kroma gurultusu, zeminde); yalniz kroma sigmasi ve alt ornekleme degisebilir."""
    rng = np.random.default_rng([11, seed]); H = rgb.shape[0]; ycc8 = np.empty(rgb.shape, np.uint8)
    for y0 in range(0, H, 1200):
        s = rgb[y0:y0 + 1200].astype(np.float32) @ YCC.T; s[..., 1:] += 128
        a = np.asarray(ag[y0:y0 + 1200], np.float32)[..., None]
        s += (rng.random(s.shape, dtype=np.float32) - rng.random(s.shape, dtype=np.float32)) * a
        if sig:
            s[..., 1:] += rng.standard_normal(s[..., 1:].shape, dtype=np.float32) * sig * a
        ycc8[y0:y0 + 1200] = np.clip(np.rint(s), 0, 255).astype(np.uint8)
    k = dict(subsampling=alt, dpi=(300, 300))
    if lq >= 100 and cq == 1:
        k["quality"] = 100
    else:
        k["qtables"] = halka_kodla.tablolar(lq, cq)
    Image.fromarray(ycc8, "YCbCr").save(yol, "JPEG", **k)
    return os.path.getsize(yol)


def ssim_y(a, b):
    """Luma SSIM (Gauss 1.5): ortalama ve en kotu 256 px blok ortalamasi."""
    ya = (a @ np.float32([0.299, 0.587, 0.114])); yb = (b @ np.float32([0.299, 0.587, 0.114]))
    g = lambda x: cv2.GaussianBlur(x, (0, 0), 1.5)  # noqa: E731
    ma, mb = g(ya), g(yb); va = g(ya * ya) - ma * ma; vb = g(yb * yb) - mb * mb; cab = g(ya * yb) - ma * mb
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    s = ((2 * ma * mb + c1) * (2 * cab + c2)) / ((ma * ma + mb * mb + c1) * (va + vb + c2))
    H, W = s.shape; hb, wb = H // 256, W // 256
    blok = s[:hb * 256, :wb * 256].reshape(hb, 256, wb, 256).mean((1, 3))
    return round(float(s.mean()), 5), round(float(blok.min()), 5)


def fark(R, A, ag):
    la = cv2.cvtColor((A / 255).astype(np.float32), cv2.COLOR_RGB2Lab); lr = cv2.cvtColor((R / 255).astype(np.float32), cv2.COLOR_RGB2Lab)
    D = np.sqrt(((la - lr) ** 2).sum(-1)); del la, lr
    oge = ag < 0.5
    def ist(x):
        return dict(ort=round(float(x.mean()), 3), p99=round(float(np.percentile(x, 99)), 3), p999=round(float(np.percentile(x, 99.9)), 3),
                    maks=round(float(x.max()), 2)) if x.size else None
    return dict(tum=ist(D), oge=ist(D[oge]), zemin=ist(D[~oge])), D


def kesitler(R, A, D, ad, o, cikti):
    H, W = R.shape[:2]; n = 700
    for kad, (fx, fy) in (("orta", (0.5, 0.40)), ("isim", (0.5, 0.86)), ("zemin", (0.18, 0.12))):
        x0 = int(np.clip(fx * W - n / 2, 0, W - n)); y0 = int(np.clip(fy * H - n / 2, 0, H - n))
        r = R[y0:y0 + n, x0:x0 + n]; a = A[y0:y0 + n, x0:x0 + n]; d = np.clip(np.abs(a - r) * 8, 0, 255)
        Image.fromarray(np.concatenate([r, a, d], 1).astype(np.uint8)).save(cikti / f"KESIT_{o}_{ad}_{kad}.png", compress_level=6)


def olc(ref_dir, kok, olculer, cikti, tam_jpg):
    cikti = Path(cikti); cikti.mkdir(parents=True, exist_ok=True); out = {}
    for o in olculer:
        rp = Path(ref_dir) / f"{kok}_{o}_REF.png"
        if not rp.exists():
            out[o] = dict(hata="REF yok"); log(o, "REF yok"); continue
        R8 = np.asarray(Image.open(rp).convert("RGB")); R = R8.astype(np.float32); ag = agirlik(R8); del R8
        H, W = R.shape[:2]; satir = dict(px=[W, H], adaylar={}); A100 = None
        with tempfile.TemporaryDirectory() as td:
            for i, (ad, (lq, cq, sig, alt, dpi)) in enumerate(ADAYLAR.items(), 1):
                t0 = time.time(); y = f"{td}/{kok}_{o}_{ad}.jpg"
                if dpi == 300:
                    b = kaydet(R, y, ag, lq, cq, sig, alt)
                else:
                    w2, h2 = round(W * dpi / 300), round(H * dpi / 300)
                    Rk = cv2.resize(R, (w2, h2), interpolation=cv2.INTER_AREA); agk = cv2.resize(ag, (w2, h2), interpolation=cv2.INTER_AREA)
                    b = kaydet(Rk, y, agk, lq, cq, sig, alt); del Rk, agk
                teslim_jpg.dpi_yaz(y, dpi)
                b = os.path.getsize(y)
                A = np.asarray(Image.open(y).convert("RGB")).astype(np.float32)
                if dpi != 300:
                    A = np.clip(cv2.resize(A, (W, H), interpolation=cv2.INTER_CUBIC), 0, 255)
                    yb = f"{td}/buyut_{ad}.png"; Image.fromarray(np.rint(A).astype(np.uint8)).save(yb, compress_level=1)
                else:
                    yb = y
                h = HK.kapi(yb, o, f"{td}/h", "baski", kaynak=str(rp), ref=str(rp))
                f, D = fark(R, A, ag); ss = ssim_y(R, A)
                if ad == "L100_C1":
                    A100 = A.copy()
                fq = fark(A100, A, ag)[0] if A100 is not None else None      # bugunku teslim dosyasina (q100) gore fark
                sq = ssim_y(A100, A) if A100 is not None else None
                d = dict(ayar=dict(luma_q=lq, kroma_adim=cq, kroma_sigma=sig, alt_ornek="4:2:0" if alt == 2 else "4:4:4", dpi=dpi),
                         bayt=b, mb=round(b / 1e6, 2), sigar_20mb=b < SINIR,
                         halka=dict(mutlak=h.get("halka_bant"), kodlama=h.get("kodlama_bant"), kodlama_esik=h.get("kodlama_esik"),
                                    tavan=h.get("tavan"), PASS=h.get("PASS"), hata=h.get("hata"), oge_de00=h.get("oge_de00")),
                         fark_de76=f, ssim_luma=dict(ort=ss[0], en_kotu_blok=ss[1]),
                         q100e_gore=dict(fark_de76=fq, ssim_luma=dict(ort=sq[0], en_kotu_blok=sq[1]) if sq else None),
                         sure_s=round(time.time() - t0, 1))
                satir["adaylar"][ad] = d
                kesitler(R, A, D, ad, o, cikti)
                if tam_jpg and (ad == "L100_C1" or b < SINIR):
                    Path(y).replace(cikti / f"TAM_{kok}_{o}_{ad}.jpg")
                del A, D
                log(f"{o} [{i}/{len(ADAYLAR)}] {ad} {d['mb']} MB halka {d['halka']['kodlama']}/{d['halka']['PASS']} dE p99 {f['tum']['p99']} "
                    f"ssim {ss} | {d['sure_s']} s")
                json.dump(dict(sinir=SINIR, olculer={**out, o: satir}), open(cikti / f"DIJITAL_TANI_{kok}.json", "w"), indent=1)
        out[o] = satir; del A100
    json.dump(dict(sinir=SINIR, olculer=out), open(cikti / f"DIJITAL_TANI_{kok}.json", "w"), indent=1)


if __name__ == "__main__":
    a = sys.argv[1:]
    olc(a[0], a[1], [x for x in a[2].split(",") if x], a[3], "--tam-jpg" in a)
    sys.exit(0)
