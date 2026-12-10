"""#108 5. tur ORTA-1 / DUSUK-1: motor d05dccb0 (DUSUK_PAY 0.125) ile kacak olcumu. 11 kesit (3 test + 8 gercek, sahte isim).
Kusurlar: daire silinme (altta once) ve koyu leke (x0.6) 20-80 px (&'in en kalin noktasinda); tum & b+ kaymasi 0.5-2.0.
ESKI = eski siluet >= 0.90 + leke + dE00 <= 1; SON = yeni siluet + leke + dE00 + beklenen (amp_beklenen). dE00 referansi (ana rengi) dokumde
yok: temiz sayfanin & ici ortancasi alinir (gercek renk_olcum sonra amp1 0.04-0.12; tahmin iyimser en cok bu kadar)."""
import sys, os, json, glob, tempfile
from pathlib import Path
import numpy as np, cv2
CALISMA = os.environ.get("CALISMA", "."); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.chdir(CALISMA)   # CALISMA: gercek/ ve ab98/ dizinleri (README)
sys.argv = sys.argv[:1]
from yan_yana import f_blok, bek, geo, OPS, MOT, AB
assert AB.DUSUK_PAY == 0.125
RU = open(MOT / "motor_gpt/renk_uyum.py", encoding="utf-8").read(); ns = {}; exec("import numpy as np\n" + RU[RU.index("def de00"):RU.index("lab = lambda")], ns); de00 = ns["de00"]
KES = [(a, OPS / f"scripts/siparis_onizle/testdata_amp_beklenen/{a}.npz") for a in ("BEK_PW_kisa", "BEK_DB_uzun", "BEK_MB_halka_uzun")]
KES += [(os.path.basename(f)[4:-4], Path(f)) for f in sorted(glob.glob("gercek/AMP_*.npz"))]
if len(KES) != 11 or not all(Path(p).exists() for _, p in KES):   # #120 inceleme DUSUK-c: eksik girdide kacak5.json ezilmez
    raise SystemExit(f"FAIL: 11 kesit bekleniyordu, {len(KES)} bulundu (CALISMA/gercek ya da testdata eksik); kacak5.json YAZILMADI")
def lab_kay(Q, mask, dlab):
    L = cv2.cvtColor(Q / 255, cv2.COLOR_RGB2Lab); L[mask] += np.array(dlab, np.float32); return np.clip(cv2.cvtColor(L, cv2.COLOR_Lab2RGB) * 255, 0, 255)
def ic_lab(S8, x, y, h, w, A8):
    ic2 = cv2.erode((A8 > 242).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    return np.median(cv2.cvtColor(S8[y:y + h, x:x + w].astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[ic2], 0)
sat = []
for ad, yol in KES:
    z = np.load(yol); d = Path(tempfile.mkdtemp()); x, y, (h, w) = geo(z); S0 = z["son"].astype(np.float32); O = z["once"].astype(np.float32)
    La = ic_lab(z["son"], x, y, h, w, z["A8"])
    mP = np.zeros(S0.shape[:2], bool); mP[y:y + h, x:x + w] = z["A8"] > 127
    dt_ic = cv2.distanceTransform(mP.astype(np.uint8), cv2.DIST_L2, 5); py, px = np.unravel_index(np.argmax(dt_ic), dt_ic.shape)
    Y_, X_ = np.ogrid[:S0.shape[0], :S0.shape[1]]
    K = {"TEMIZ": S0}
    for alan in (20, 25, 30, 35, 40, 45, 50, 60, 80):
        disk = (Y_ - py) ** 2 + (X_ - px) ** 2 <= alan / np.pi
        Q = S0.copy(); Q[disk] = O[disk]; K[f"daire silinme {alan}"] = Q
        Q = S0.copy(); Q[disk] *= 0.6; K[f"koyu leke {alan}"] = Q
    for db in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0):
        K[f"b+ {db}"] = lab_kay(S0, mP, (0, 0, db))
    for kad, S in K.items():
        S8 = np.clip(np.round(S), 0, 255).astype(np.uint8)
        ie, iy, lk, ls = f_blok(S8[y:y + h, x:x + w], z["A8"]); b = bek(z, S8, d); de = round(float(de00(La, ic_lab(S8, x, y, h, w, z["A8"]))), 2)
        eski = ie >= 0.90 and lk <= ls and de <= 1.0; son = iy >= 0.90 and lk <= ls and de <= 1.0 and b["PASS"]
        ne = ",".join(n for n, ok in (("siluet", ie >= 0.90), ("leke", lk <= ls), ("dE00", de <= 1.0)) if not ok)
        ny = ",".join(n for n, ok in (("siluet", iy >= 0.90), ("leke", lk <= ls), ("dE00", de <= 1.0), ("kume8", b["ic_kume"] <= b["sinir"] and b["dis_kume"] <= b["sinir"]),
                                      ("kume4", b["ic_kume4"] <= b["sinir4"] and b["dis_kume4"] <= b["sinir4"]), ("yaygin", b["yaygin"] <= b["yaygin_sinir"])) if not ok)
        r = dict(kesit=ad, kusur=kad, eski="PASS" if eski else "FAIL", eski_neden=ne, son="PASS" if son else "FAIL", son_neden=ny, iou_e=round(ie, 3), iou_y=round(iy, 3),
                 leke=f"{lk}/{ls}", dE00=de, k4=f"{b['ic_kume4']}/{b['dis_kume4']}/{b['sinir4']}", yaygin=round(100 * b["yaygin"], 3))
        sat.append(r); print(json.dumps(r, ensure_ascii=False), flush=True)
json.dump(sat, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kacak5.json"), "w"), indent=0)
EF = [r for r in sat if r["eski"] == "FAIL" and r["son"] == "PASS"]
print("OZET satir", len(sat), "eski FAIL / son PASS", len(EF), [(r["kesit"], r["kusur"], r["eski_neden"]) for r in EF])
for tur in ("daire silinme", "koyu leke"):
    for ad, _ in KES:
        ks = [int(r["kusur"].split()[-1]) for r in sat if r["kesit"] == ad and r["kusur"].startswith(tur) and r["son"] == "PASS"]
        ke = [int(r["kusur"].split()[-1]) for r in sat if r["kesit"] == ad and r["kusur"].startswith(tur) and r["eski"] == "PASS"]
        print(f"KACAK {tur:14} {ad:28} son en buyuk kacan {max(ks) if ks else '-'} px; eski en buyuk kacan {max(ke) if ke else '-'} px")
