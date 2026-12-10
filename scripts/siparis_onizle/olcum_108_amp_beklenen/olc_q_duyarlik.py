"""#108 5. tur: DUSUK_PAY 0.25 -> 0.125 olcumu. 8 gercek kesit (gercek/AMP_*.npz, sahte isim), temiz son sayfa ve q100 (4:4:4) yeniden kodlanmis
son sayfa. Kosul: yanlis FAIL 0 ve sinir4(0.125) / en buyuk D>4 kume >= 3."""
import sys, glob, json, os, tempfile, io
import numpy as np
from PIL import Image
sys.path.insert(0, "ab98"); import amp_beklenen as AB
out = []
def qk(S, q):
    b = io.BytesIO(); Image.fromarray(S).save(b, "JPEG", quality=q, subsampling=0); return np.asarray(Image.open(io.BytesIO(b.getvalue())).convert("RGB"))
def q100(S):
    b = io.BytesIO(); Image.fromarray(S).save(b, "JPEG", quality=100, subsampling=0); return np.asarray(Image.open(io.BytesIO(b.getvalue())).convert("RGB"))
KES = sorted(glob.glob("gercek/AMP_*.npz"))
if len(KES) != 8:   # #120 inceleme DUSUK-c: eksik girdide sonuc json'u ezilmez
    raise SystemExit(f"FAIL: 8 kesit bekleniyordu, {len(KES)} bulundu (gercek/ eksik); olc_q_duyarlik.json YAZILMADI")
for f in KES:
    z = np.load(f); d = tempfile.mkdtemp()
    ky, kx = (int(v) for v in z["kose"]); x, y = int(z["xy"][0]) - kx, int(z["xy"][1]) - ky; h, w = z["A8"].shape
    Image.fromarray(z["once"]).save(f"{d}/once.png"); np.save(f"{d}/a.npy", z["A8"]); np.save(f"{d}/g.npy", z["G8"])
    json.dump([dict(x=x, y=y, alfa=f"{d}/a.npy", yuzey=f"{d}/g.npy")], open(f"{d}/amp.json", "w"))
    for tur, S in (("q95", qk(z["son"], 95)), ("q90", qk(z["son"], 90))):
        for pay in (0.125,):
            AB.DUSUK_PAY = pay
            q = AB.kapi(S, f"{d}/once.png", f"{d}/amp.json", {"amp1": z["dk"].tolist()}, [[x, y, h, w]], 1)["ampler"][0]
            k4 = max(q["ic_kume4"], q["dis_kume4"])
            s = dict(kesit=os.path.basename(f)[4:-4], tur=tur, pay=pay, PASS=q["PASS"], ic_kume4=q["ic_kume4"], dis_kume4=q["dis_kume4"], sinir4=q["sinir4"],
                     kat=round(q["sinir4"] / max(k4, 1), 1), ic_kume=q["ic_kume"], dis_kume=q["dis_kume"], sinir=q["sinir"], yaygin=q["yaygin"])
            out.append(s); print(json.dumps(s), flush=True)
AB.DUSUK_PAY = 0.25
json.dump(out, open("olc_q_duyarlik.json", "w"), indent=1)
print("YANLIS_FAIL_0125", sum(1 for s in out if s["pay"] == 0.125 and not s["PASS"]), "EN_KUCUK_KAT_0125", min(s["kat"] for s in out if s["pay"] == 0.125))
