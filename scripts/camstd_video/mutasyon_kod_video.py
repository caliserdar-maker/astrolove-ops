#!/usr/bin/env python3
"""kod_video.py mutasyon denemesi: her mutasyon kodu bilerek bozar; test_kod_video.py FAIL vermeli (cikis 1 VE en az bir 'FAIL ' satiri).
Bozuk kopya ayni klasore _mut_<ad>.py yazilir, test KOD_VIDEO_MODUL ile onu yukler, sonra silinir. Cikis 1: hayatta kalan mutasyon
ya da bulunamayan hedef metin."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

D = Path(__file__).resolve().parent
KAYNAK = (D / "kod_video.py").read_text(encoding="utf-8")
M = [
    ("M1_cember_acma_yok", "m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))", "pass"),
    ("M2_alt_sinir_yok", "m[int(round(h * ALT_SINIR)):] = 0", "pass"),
    ("M3_bos_bant_kapisi_yok", "if m[int(h * BOS_BANT[0]):int(h * BOS_BANT[1])].any():", "if False:"),
    ("M4_standee_ters_renk", "m = (np.abs(g - np.median(g)) > 64)", "m = (g < 128)"),
    ("M5_hedef_tasarim_merkezi", "hedef = cv2.perspectiveTransform(np.float32([[[mx, my]]]), P)[0, 0]",
     "hedef = cv2.perspectiveTransform(np.float32([[[tw / 2, th / 2]]]), P)[0, 0]"),
    ("M6_oran_kapisi_yok", "if abs((w0 / h0) / (4 / 3) - 1) > ORAN_PAY:", "if False:"),
    ("M7_buyutme_kapisi_yok", "if w0 / Z1 < W:", "if False:"),
    ("M8_dortgen_kapisi_yok", "if q[:, 0].min() < 0 or q[:, 1].min() < 0 or q[:, 0].max() > w0 or q[:, 1].max() > h0:", "if False:"),
    ("M9_durma_kapisi_yok", "if min(har) <= 1e-5:", "if False:"),
    ("M10_ilk_kare_kapisi_yok", "if har[0] <= 1e-5:", "if False:"),
    ("M11_hiz_kapisi_yok", "if hiz > HIZ_MAX:", "if False:"),
    ("M12_pay_kapisi_yok", "if pay < PAY_MIN:", "if False:"),
    ("M13_kare_sayisi_kapisi_yok", "if len(K) != int(FPS * SN):", "if False:"),
    ("M14_geri_okuma_kapisi_yok", "if n != len(K) or boy != (W, H):", "if False:"),
    ("M15_fail_mp4_yazar", "    if not hata:\n        yaz = ", "    if True:\n        yaz = "),
    ("M16_egri_duragan_baslangic", "return 1 - (1 - t) ** 1.6", "return t ** 2"),
    ("M17_alfa_yok", "        im = (im[..., :3].astype(np.float32) * a).astype(np.uint8)\n", ""),
    ("M20_yavas_baslangic_kapisi_yok", "elif har[0] < ILK_HIZ_MIN * float(np.mean(har)):", "elif False:"),
    ("M19_tasma_kapisi_yok", "if tas > 0.5:", "if False:"),
    ("M18_cli_hep_0", 'return 0 if R["kapi"] == "PASS" else 1', "return 0"),
]


def kos(m):
    ad, eski, yeni = m
    if KAYNAK.count(eski) != 1:
        return ad, f"HEDEF {KAYNAK.count(eski)} kez bulundu (1 beklenir)", False
    y = D / f"_mut_{ad}.py"
    y.write_text(KAYNAK.replace(eski, yeni), encoding="utf-8")
    try:
        r = subprocess.run([sys.executable, str(D / "test_kod_video.py")], capture_output=True, text=True, timeout=900,
                           env=dict(os.environ, KOD_VIDEO_MODUL=str(y)))
        f = [x for x in r.stdout.splitlines() if x.startswith("FAIL ")]
        return ad, (f[0][:110] if f else f"rc={r.returncode} FAIL satiri yok {r.stderr[-200:]}"), r.returncode == 1 and bool(f)
    finally:
        y.unlink(missing_ok=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex:
        S = list(ex.map(kos, M))
    for ad, ayr, ok in S:
        print(("YAKALANDI " if ok else "HAYATTA  ") + ad + " | " + ayr)
    n = sum(ok for *_, ok in S)
    print(f"{n}/{len(S)} yakalandi")
    sys.exit(0 if n == len(S) else 1)
