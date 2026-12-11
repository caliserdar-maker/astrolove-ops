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
    ("M9_durma_kapisi_yok", "if min(olc_adim) < OLCEK_ADIM_MIN:", "if False:"),
    ("M32_adim_artis_kapisi_yok", "if adim_fark.max() > ADIM_ARTIS_TOL:", "if False:"),
    ("M33_adim_artis_tolerans_gevsek", "\nADIM_ARTIS_TOL = 1e-12\n", "\nADIM_ARTIS_TOL = 1e-6\n"),
    ("M34_adim_artis_tolerans_asiri_siki", "\nADIM_ARTIS_TOL = 1e-12\n", "\nADIM_ARTIS_TOL = -1e-4\n"),
    ("M35_adim_artis_ters_yon", "adim_fark = np.diff(olc_adim)", "adim_fark = -np.diff(olc_adim)"),
    ("M21_neredeyse_durma_esik_eski", "OLCEK_ADIM_MIN = 3.9e-4", "OLCEK_ADIM_MIN = 1e-5"),
    ("M22_disbukey_saat_yonu_kapisi_yok", "if min(capraz) <= 0:", "if False:"),
    ("M23_tl_kapisi_yok", "if int(np.argmin(t)) != 0 or int(np.argmax(t)) != 2 or not (q[0, 0] < q[1, 0] and q[0, 1] < q[3, 1]):", "if False:"),
    ("M24_kaydirma_hiz_kapisi_yok", "if pan.max() > PAN_MAX:", "if False:"),
    ("M25_kaydirma_sicrama_kapisi_yok", "if ivme.max() > PAN_IVME_MAX:", "if False:"),
    ("M26_kaydirma_kapilari_yok", "PAN_MAX = 4.13\nPAN_IVME_MAX = 0.24", "PAN_MAX = 1e9\nPAN_IVME_MAX = 1e9"),
    ("M27_dikey_kirpim_sahne_oranindan", "H * w0 / (W * z) / 2 - cy, cy + H * w0 / (W * z) / 2 - h0", "h0 / z / 2 - cy, cy + h0 / z / 2 - h0"),
    ("M28_ses_kapisi_yok", "if na != 0 or nv != 1:", "if False:"),
    ("M30_akis_dur_mp4_kalir", "        except SystemExit as e:                           # akis listesi okunamadi: mp4 kalmaz, json yazilir\n            geri.append(f\"mp4 geri okuma: {e}\")\n", "        except ZeroDivisionError:\n            pass\n"),
    ("M31_yon_donusu_kapisi_yok", "if art > 1e-6:", "if False:"),
    ("M29_ses_ayristirma_bozuk", 'a = len(re.findall(r"Stream #\\d+:\\d+.*?: Audio:", e))', "a = 0"),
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
