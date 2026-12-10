"""#120 inceleme DUSUK-b: 1 px genislikte cizgi silinmesi (altta once) kor bandi. 11 kesit (3 test kesiti depoda + 8 gercek kesit
CALISMA/gercek, sahte isim), motor aed20f78, son kapi (yeni siluet + leke + dE00 + beklenen) kacak5 ile ayni hesap. Cizgi &'in en kalin
noktasindan gecer, yatay ve dikey, uzunluk 3-60 px (11 deger) -> 242 satir."""
import sys, os, json, tempfile
from pathlib import Path
import numpy as np, cv2
OLC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, OLC)   # MOTOR: motor dali calisma kopyasi (aed20f78), README
from yan_yana import f_blok, bek, geo, OPS, MOT, AB
RU = open(MOT / "motor_gpt/renk_uyum.py", encoding="utf-8").read(); ns = {}; exec("import numpy as np\n" + RU[RU.index("def de00"):RU.index("lab = lambda")], ns); de00 = ns["de00"]
def ic_lab(S8, x, y, h, w, A8):
    ic2 = cv2.erode((A8 > 242).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    return np.median(cv2.cvtColor(S8[y:y + h, x:x + w].astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[ic2], 0)
sat = []
import glob
KES = [(a, OPS / f"scripts/siparis_onizle/testdata_amp_beklenen/{a}.npz") for a in ("BEK_PW_kisa", "BEK_DB_uzun", "BEK_MB_halka_uzun")]
KES += [(os.path.basename(f)[4:-4], Path(f)) for f in sorted(glob.glob(os.path.join(os.environ.get("CALISMA", "."), "gercek/AMP_*.npz")))]
if len(KES) != 11 or not all(Path(p).exists() for _, p in KES):
    raise SystemExit(f"FAIL: 11 kesit bekleniyordu, {len(KES)} bulundu (CALISMA/gercek eksik); cizgi6.json YAZILMADI")
for ad, yol in KES:
    z = np.load(yol); d = Path(tempfile.mkdtemp()); x, y, (h, w) = geo(z)
    S0 = z["son"].astype(np.float32); O = z["once"].astype(np.float32); La = ic_lab(z["son"], x, y, h, w, z["A8"])
    mP = np.zeros(S0.shape[:2], bool); mP[y:y + h, x:x + w] = z["A8"] > 127
    dt = cv2.distanceTransform(mP.astype(np.uint8), cv2.DIST_L2, 5); py, px = np.unravel_index(np.argmax(dt), dt.shape)
    for yon in ("yatay", "dikey"):
        for L in (3, 5, 8, 12, 16, 20, 25, 30, 40, 50, 60):
            m = np.zeros_like(mP)
            if yon == "yatay": m[py, px - L // 2:px - L // 2 + L] = True
            else: m[py - L // 2:py - L // 2 + L, px] = True
            Q = S0.copy(); Q[m] = O[m]; S8 = np.clip(np.round(Q), 0, 255).astype(np.uint8)
            ie, iy, lk, ls = f_blok(S8[y:y + h, x:x + w], z["A8"]); b = bek(z, S8, d); de = float(de00(La, ic_lab(S8, x, y, h, w, z["A8"])))
            son = iy >= 0.90 and lk <= ls and de <= 1.0 and b["PASS"]
            r = dict(kesit=ad, yon=yon, uzunluk=L, piksel_and_ici=int((m & mP).sum()), son="PASS" if son else "FAIL",
                     k4=f"{b['ic_kume4']}/{b['dis_kume4']}/{b['sinir4']}", kume8=f"{b['ic_kume']}/{b['sinir']}", yaygin=round(100 * b["yaygin"], 3))
            sat.append(r); print(json.dumps(r), flush=True)
json.dump(sat, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cizgi6.json"), "w"), indent=0)
for ad, _ in KES:
    for yon in ("yatay", "dikey"):
        k = [r["uzunluk"] for r in sat if r["kesit"] == ad and r["yon"] == yon and r["son"] == "PASS"]
        f = [r["uzunluk"] for r in sat if r["kesit"] == ad and r["yon"] == yon and r["son"] == "FAIL"]
        print(f"KACAK {ad:18} {yon}: en uzun kacan {max(k) if k else '-'} px, en kisa yakalanan {min(f) if f else '-'} px")
