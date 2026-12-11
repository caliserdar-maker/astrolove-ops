#!/usr/bin/env python3
"""camstd_galeri.py mutasyon denemesi (Merkez 11 Ara, PR #130 incelemesi ORTA-2): her mutasyon kodu bilerek bozar; test_camstd_galeri.py
FAIL vermeli. Bozuk kopya ayni klasore _mut_<ad>.py olarak yazilir (KOK yolu degismesin), test CAMSTD_MODUL ile onu yukler, sonra silinir.
Kart mutasyonlari (raqm ister) raqm yoksa ATLANIR. Yakalama = test cikisi 1 VE en az bir 'FAIL ' satiri; kontrol icindeki beklenmeyen istisna ('| HATA ') ve cokme sayilmaz. Cikis 1: hayatta kalan mutasyon ya da bulunamayan hedef metin."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import features

D = Path(__file__).resolve().parent
KAYNAK = (D / "camstd_galeri.py").read_text(encoding="utf-8")
M = [  # (ad, eski, yeni, raqm_gerekir)
    ("M4_video_yazisiz_yok", "return yazilari_sil(P), fps", "return P, fps", False),
    ("M5_cam_ton_islemi_yok", 'if ton == "buzlu":\n        P = [buzlu(f) for f in P]', "if False:\n        pass", False),
    ("M5b_cam_ton_altin", 'cam=("cam_g5_yakin.jpg", "buzlu")', 'cam=("cam_g5_yakin.jpg", "altin")', False),
    ("M7_zoom_yok", "z = 1 + ZOOM * j / max(1, nu - 1)", "z = 1", False),
    ("M8_ses_kapisi_yok", '("ses", not q["ses_izi"])', '("ses", True)', False),
    ("M9_sure_kapisi_yok", '("sure", abs(n - n_bek) <= 1)', '("sure", True)', False),
    ("M9b_urun_suresi", "round(GECIS * fps), round(URUN_SN * fps)", "round(GECIS * fps), round(2.0 * fps)", False),
    ("M10_std_cam_sahnesi", "video_yaz(P, fps, td / sahne,", 'video_yaz(P, fps, td / "cam_g5_yakin.jpg",', False),
    ("M11_lacivert_dolgu_yok", "o = a.astype(np.float32) * (1 - pm2) + lac * pm2", "o = a.astype(np.float32)", False),
    ("M12_olcu_kaydi_yok", 'd = f"{urun.upper()}_{cift}_06_OLCU.jpg"; im.save(out / d, quality=92); rap[d] = o',
     'd = f"{urun.upper()}_{cift}_06_OLCU.jpg"; im.save(out / d, quality=92)', True),
    ("M12b_std_olcu_cam_gorseli", "u, q = std_tasarimli(td / \"tasarim_standee_1200x1800.png\"); g, k = urun_kirp(zemine(u))",
     "u, q = std_tasarimli(td / \"tasarim_standee_1200x1800.png\"); g, k = urun_kirp(camg)", True),
    ("M16_ayni_burc_left_right_yok", 'else (f"Name Under {a} (Left)", f"Name Under {b} (Right)")', 'else (f"Name Under {a}", f"Name Under {b}")', True),
    ("M17_ters_sahne", 'cam=("cam_g5_yakin.jpg", "buzlu"), std=("std_g4_hediye.jpg", "altin")',
     'cam=("std_g4_hediye.jpg", "buzlu"), std=("cam_g5_yakin.jpg", "altin")', False),
    ("M18_json_ton", "q.update(poster_kare=len(P), ton=ton,", 'q.update(poster_kare=len(P), ton="altin",', False),
    ("M18b_json_yok", 'Path(out).with_suffix(".json").write_text(json.dumps(q, indent=1), encoding="utf-8")', "pass", False),
    ("M19_gecis_siyah", "return np.median(kose, axis=0).astype(np.float32)", "return np.zeros(3, np.float32)", False),
    ("M19b_capraz_gecis", "f = (P[i].astype(np.float32) * (1 - b) + lac * b + 0.5)", "f = (P[i].astype(np.float32) * (1 - b) + u * b + 0.5)", False),
    ("M20_yazi_bicim_kapisi_yok", "if y0 < YAZI_UST_MIN * h or not YAZI_H[0] <= yuk <= YAZI_H[1]:", "if False:", False),
    ("M20b_yazi_yok_kapisi_yok", 'raise SystemExit("DUR: poster videosunda yazi bulunamadi (alt yarida parlak satir yok)")', "k = [[int(h * 0.8), int(h * 0.85)]]", False),
    ("M27_dolgu_yok", "f = f.copy(); f[y0:y1] = yazi_dolgusu(f, bant) if dolgu is None else dolgu", "f = f.copy()", False),
    ("M28_g5_tasma", "for x in range(X0, X1):", "for x in range(X0, X1 + 5):", False),
    ("M29_yazi_pay_yok", "YAZI_PAY = 8 ", "YAZI_PAY = 0 ", False),
    ("M30_cam_buzlu_zayif", "/ 255 * 4, 0, 1)", "/ 255 * 1.6, 0, 1)", False),
    ("M31_cam_ton_kapisi_yok", 'hata.append("cam_ton")', "pass", False),
    ("M32_yazi_b_kapisi_yok", "if bf > YAZI_B_PAY:", "if False:", False),
    ("M33_yazi_ncc_kapisi_yok", "if n > YAZI_NCC_MAX:", "if False:", False),
    ("M34_iki_satir_kapisi_yok", "and harf_bileseni(f, u0, u1 + 1) >= YAZI_SATIR_BILESEN:", "and False:", False),
    ("M35_kesik_kume_istisnasi_yok", "if len(k) > 1 and k[-2][0] > int(h * 0.55):", "if len(k) > 1:", False),
    ("M26_sabit_bant", "bant = yazi_bandi(P[-1]); dolgu", "bant = (int(len(P[0]) * 0.835), int(len(P[0]) * 0.915)); dolgu", False),
    ("M21_bant_alti_olculmez", "if f[y0:, :, :2].max() > 60:", "if f[y0:y1, :, :2].max() > 60:", False),
    ("M22_g5_dis_sahne_yok", "a[y, x] = bos[y, x]                                               # dis",
     "a[y, x] = a[y, x]                                               # dis", False),
    ("M23_g5_ust_cizgi_yok", "* 0.25          # koyulugun", "* 1.0          # koyulugun", False),
    ("M24_g5_konum_kapisi_yok", "if sap > 3:", "if False:", False),
    ("M25_g5_bos_sha_yok", "if sha(bos_yol) != G5_BOS_SHA:", "if False:", False),
    ("M36_cam_krem_zemin", 'def cam_kazimali(tasarim, zemin="lacivert", olc=True):', 'def cam_kazimali(tasarim, zemin="krem", olc=True):', False),
    ("M37_kontrast_kapisi_yok", "    if dus:", "    if False:", False),
    ("M38_kazima_olcumu_yok", "if k.sum() < 500:", "if False:", False),
    ("M41_kontrast_nan_gecer", "if not (isinstance(kon.get(k), (int, float)) and np.isfinite(kon[k]) and kon[k] >= v)}", "if kon.get(k, 0) < v}", False),
    ("M39_kontrast_ozette_yok", '            o["kontrast"] = kon', "            pass", True),
    ("M40_cam_panel_kirpimi_krem", "g, k, q = camg.crop(camk), camk, camq", "g, k = urun_kirp(zemine(printify(\"cam\"))); q = camq", True),
]


def kos(m):
    ad, eski, yeni, rq = m
    if KAYNAK.count(eski) != 1:
        return ad, f"HEDEF {KAYNAK.count(eski)} kez bulundu (1 beklenir)", False
    if rq and not features.check("raqm"):
        return ad, "ATLANDI (raqm yok)", True
    f = D / f"_mut_{ad}.py"; f.write_text(KAYNAK.replace(eski, yeni), encoding="utf-8")
    try:
        r = subprocess.run([sys.executable, "-I", str(D / "test_camstd_galeri.py")], capture_output=True, text=True, timeout=900,
                           env=dict(os.environ, CAMSTD_MODUL=f.stem, PYTHONIOENCODING="utf-8"), encoding="utf-8", errors="replace")
    finally:
        f.unlink(missing_ok=True)
    yak = [x for x in r.stdout.splitlines() if x.startswith("FAIL ")]
    yak = [x for x in yak if "| HATA " not in x]            # kontrol icindeki beklenmeyen istisna (dosya yok vb.) yakalama sayilmaz
    if r.returncode and yak:                                  # yalniz testin kendi FAIL satiri sayilir; cokme yakalama degildir
        return ad, f"YAKALANDI ({yak[0][:80]})", True
    return ad, ("HAYATTA KALDI" if not r.returncode else f"TEST COKTU: {(r.stderr or '').strip().splitlines()[-1:]}"), False


if __name__ == "__main__":
    with ThreadPoolExecutor(int(os.environ.get("MUT_PARALEL", "4"))) as ex:
        S = list(ex.map(kos, M))
    for ad, n, ok in S:
        print("PASS" if ok else "FAIL", ad, "|", n)
    print(f"{sum(ok for *_, ok in S)}/{len(S)} mutasyon yakalandi ya da atlandi")
    sys.exit(0 if all(ok for *_, ok in S) else 1)
