#!/usr/bin/env python3
"""Tek burc dijital paketinin kontrolu (23 Ara 2026): yalniz musteriye gidecek 5 dosyayi acar, uretim kodunu cagirmaz.
Kullanim: tek_dijital_kapi.py ISTEK.json TASARIM PAKET_KLASORU EK [KAPI.json KISISEL.json]   (EK: zemin_sabit/ + kilavuz.pdf; cikis 0 = PASS; --kap: yalniz ad / icerik)
Not: kapi_tek'in 'altin_tonu' araliklari eski altin icin olculmustur; yeni altinda kullanilmaz; yerine eclips, burc, isim ve not onayli tabloyla ayri boyanip karsilastirilir (altin_boya)."""
import hashlib, io, json, re, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
SOZ = {"2x3": (24, 36), "3x4": (18, 24), "4x5": (16, 20), "11x14": (11, 14), "A-Series": (297 / 25.4, 420 / 25.4)}       # ilanin sozu: her oranin en buyuk boyu
KIL = "AstroLoveArt_1_START_HERE_Print_and_Framing_Guide.pdf"
ZIP = {"2_Print_Files_2x3_Ratio": ["2x3_ratio_up_to_24x36in"], "3_Print_Files_3x4_Ratio": ["3x4_ratio_up_to_18x24in"], "4_Print_Files_4x5_Ratio": ["4x5_ratio_up_to_16x20in"],
       "5_Print_Files_11x14_and_A-Series": ["11x14in", "A-Series_up_to_A3"]}
AD = dict(MB="Midnight_Blue", DB="Deep_Black", PW="Pure_White", BN="Burgundy_Night", EN="Emerald_Night", LC="Light_Cream")


def sekiller(i, T, Q):
    """boyanan her oge: (alfa, isik yumusatma, kutu). Ortadaki burc, eclips, isim, not. Uretimin ara dosyasina bakilmaz, yeniden cizilir"""
    import cv2
    from PIL import ImageDraw, ImageFont
    o = {}
    for ad, t, font, aralik, oz in (("isim", i["isim1"], "Cinzel-VF.ttf", .10, None), ("not", i["mesaj"], "Corm-Italic-VF.ttf", 1.6 / 72, ["lnum"])):
        if t:
            f = ImageFont.truetype(str(T / "standart/SON/kod/run" / font), 480); f.set_variation_by_axes([700]); en = [f.getlength(c, features=oz) for c in t]
            im = Image.new("L", (int(sum(en) + aralik * 480 * len(t) + 480 * 1.4), int(480 * 1.95))); d, x = ImageDraw.Draw(im), 480 * .6
            for c, e in zip(t, en):
                d.text((x, int(480 * 1.35)), c, font=f, fill=255, anchor="ls", features=oz); x += e + aralik * 480
            al = np.asarray(im); o[ad] = (al.astype(np.float32) / 255, 0, Q.kutu(al > 5))
    al = np.asarray(Image.open(T / f"semboller12/{i['cift']}.png"))[..., 3].astype(np.float32) / 255; q = 3000 / max(al.shape)
    al = cv2.resize(al, None, fx=q, fy=q, interpolation=cv2.INTER_AREA if q < 1 else cv2.INTER_CUBIC)
    if q > 1:
        al = (cv2.GaussianBlur(al, (0, 0), 1.3 * q) - .5) * 2.2 * q + .5
    al = (al.clip(0, 1) * 255 + .5).astype(np.uint8); k = Q.kutu(al > 20); al = al[k[1]:k[3], k[0]:k[2]]; o["orta"] = (al.astype(np.float32) / 255, 8, (0, 0, al.shape[1], al.shape[0]))
    al = Q.oge_alfa(T, "ecl").astype(np.float32) / 255; o["eclips"] = (al, 0, (0, 0, al.shape[1], al.shape[0]))
    return o


def altin_boya(a, i, T, KT):
    """depodaki kapi.altin_boya aynen (4 sinir dahil), tek burc posterinin ogeleriyle: eclips, ortadaki burc, isim, not"""
    import kapi as Q
    T = Path(T); H = round(a.shape[0] * 1600 / a.shape[1]); S = sekiller(i, T, Q); b, cy = KT.beklenen(i, T, H); K = {ad: b[ad][0] for ad in S if ad != "eclips"}
    al = S["eclips"][0]; q = 408 / 2800; n = np.nonzero(al[:, al.shape[1] // 2] > 20 / 255)[0]; y0 = cy - ((n[0] + n[-1]) / 2 + 2800) * q
    K["eclips"] = (800 - al.shape[1] * q / 2, y0, 800 + al.shape[1] * q / 2, y0 + al.shape[0] * q)
    return Q.altin_boya(a, dict(i, cift=f"{i['cift']}_{i['cift']}"), T, K, None, H, S, (KT.R_ECL, cy))


def halka_ici(a, renk):
    """koyu isikli zeminde sembolun kapali bolgesinin (Boga halkasi, Oglak yuvarlagi) ici de dokulu mu: en zayif ic / dis doku gucu; sinir .6 (dokusuz: 0-.25, dokulu: .95 ustu)"""
    import cv2
    if renk not in ("MB", "BN", "EN"): return True, None
    W, H = a.shape[1], a.shape[0]; s = W / 1600; y = round(H * .385); r = round(300 * s); p = a[y - r:y + r, W // 2 - r:W // 2 + r]
    p = p.astype(np.float32); m = (cv2.GaussianBlur(p, (0, 0), 1.5 * s).max(2) < 110).astype(np.uint8); m = cv2.erode(m, np.ones((round(16 * s),) * 2, np.uint8))
    d = p.max(2); d = d - cv2.GaussianBlur(d, (0, 0), 3 * s); _, e, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
    ic, dis = [], []
    for n in range(1, len(st)):
        x, yy, w, h, al = st[n]
        if al >= (22 * s) ** 2: (dis if x == 0 or yy == 0 or x + w == m.shape[1] or yy + h == m.shape[0] else ic).append(float(d[e == n].std()))
    if not ic: return True, None
    o = round(min(ic) / max(dis), 2); return o >= .6, o


def tek(x):
    ad, j, p, istek, T, EK = x
    import pikepdf
    k, o = AD_KOD[next(a for a in AD_KOD if f"_{a}_" in ad)], next(s for s in SOZ if f"_{s}" in ad.split(next(a for a in AD_KOD if f"_{a}_" in ad))[1])
    im = Image.open(io.BytesIO(j)); d = {}
    w, h = SOZ[o]
    d["piksel"] = (abs(im.width - w * 300) <= 1 and abs(im.height - h * 300) <= 1, im.size)
    d["dpi"] = (all(abs(v - 300) < .1 for v in im.info["dpi"]), None)
    d["renk_profili"] = (bool(im.info.get("icc_profile")) and im.mode == "RGB", None)
    d["ic_not_yok"] = (b"AstroLoveArt zemin" not in j and "comment" not in im.info, None)
    with pikepdf.open(io.BytesIO(p)) as q:
        ims = [i for g in q.pages for i in g.get_images().values()]; b = [float(v) for v in q.pages[0].mediabox]
        ham = ims[0].read_raw_bytes()
        d["pdf"] = (len(q.pages) == 1 and len(ims) == 1 and hashlib.sha256(ham).digest() == hashlib.sha256(j).digest() and abs((b[2] - b[0]) / 72 - w) < .01 and abs((b[3] - b[1]) / 72 - h) < .01, [round((b[2] - b[0]) / 72, 2), round((b[3] - b[1]) / 72, 2)])
    sys.path[:0] = [f"{EK}/zemin_sabit", str(Path(__file__).resolve().parent)]
    import puruzsuz, zemin_kontrol as Z                    # ONCE paketin dondurulmus zemin araci yuklenir: kapi.py'nin bekledigi doku da ondan gelir
    import kapi_tek
    if not all(str(Path(m.__file__).resolve()).startswith(str(Path(EK).resolve())) for m in (puruzsuz, Z)): raise SystemExit("DUR: zemin araci paketin degil")
    z = Z.kontrol(im, isaret=False); d["zemin_halkasiz"] = (z["gecti"], {a: z[a] for a in ("halka", "leke", "kum")})
    o2 = kapi_tek.olc(np.asarray(im), dict(istek, renk=k, teslim="dijital"), Path(T)); bilgi = o2.pop("altin_tonu")
    r = o2.pop("altin_rengi")[1]; d["sembol_altin"] = (all(v >= .7 for a, v in r.items() if "halka" in a), None)      # eclips, orta, isim araliklari eski altinindir (kapi.py yeni altinda da kullanmaz)
    d["altin_boya"] = altin_boya(np.asarray(im), dict(istek, renk=k), T, kapi_tek); d["halka_ici_doku"] = halka_ici(np.asarray(im), k); d.update(o2)
    return ad, {a: (bool(v[0]), v[1]) for a, v in d.items()}, bilgi


AD_KOD = {v: k for k, v in AD.items()}


def main(a):
    istek, T, K, EK = json.loads(Path(a[0]).read_text(encoding="utf-8")), str(Path(a[1]).resolve()), Path(a[2]), Path(a[3]).resolve()
    hata, isler, rapor = [], [], {}
    if len(a) > 5:                                         # siparis burada yeniden okunur: istek dosyasi uretim sirasinda bozulmus olabilir
        from girdi import oku
        if oku(json.loads(Path(a[5]).read_text(encoding="utf-8"))) != istek: hata.append("istek siparisle ayni degil")
    D = sorted(K.iterdir())
    B, renkler = istek["cift"].capitalize(), list(dict.fromkeys([istek["renk"], "PW"]))
    istek["isim1"] = istek["isim1"].upper()
    ic = {f"AstroLoveArt_{B}_{z}.zip": {f"AstroLoveArt_{B}_{AD[r]}_{o}.{u}" for r in renkler for o in os_ for u in ("jpg", "pdf")} for z, os_ in ZIP.items()}
    if {p.name for p in D} != set(ic) | {KIL}: hata.append(f"dosya adlari {sorted({p.name for p in D} ^ (set(ic) | {KIL}))}")
    elif hashlib.sha256((K / KIL).read_bytes()).digest() != hashlib.sha256((EK / "kilavuz.pdf").read_bytes()).digest(): hata.append("kilavuz onayli dosya degil")
    for p in D:
        if p.stat().st_size >= 20_000_000: hata.append(f"{p.name} 20 MB ustu")
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,70}", p.name): hata.append(f"ad {p.name}")
        if p.suffix == ".zip":
            z = zipfile.ZipFile(p)
            if sorted(z.namelist()) != sorted(ic.get(p.name, [])): hata.append(f"{p.name} icerigi")
            if z.testzip(): hata.append(f"bozuk {p.name}")
            n = z.namelist()
            for j in [x for x in n if x.endswith(".jpg")]:
                if j[:-3] + "pdf" not in n: hata.append(f"PDF yok {j}")
                else: isler.append((j, z.read(j), z.read(j[:-3] + "pdf"), istek, T, EK))
    if "--kap" in a:                                       # yalniz ad / icerik denetimi (hizli)
        print("KAP", "PASS" if not hata else "FAIL", *hata, sep="\n  "); return 1 if hata else 0
    renk = {AD[istek["renk"]], "Pure_White"}
    beklenen = {(r, o) for r in renk for o in SOZ}; var = {(r, next(o for o in SOZ if f"{r}_{o}" in j[0])) for j in isler for r in renk if f"_{r}_" in j[0]}
    if var != beklenen or len(isler) != len(beklenen): hata.append(f"eksik/fazla {beklenen ^ var}")
    with ProcessPoolExecutor(2) as ex:
        for ad, d, b in ex.map(tek, isler):
            kalan = [k for k, v in d.items() if not v[0]]; hata += [f"{ad}: {k} {d[k][1]}" for k in kalan]; rapor[ad] = {k: repr(v[1])[:300] for k, v in d.items()}
            print("PASS" if not kalan else "FAIL", ad, "kapi", len(d), d["piksel"][1], d["zemin_halkasiz"][1], "zemin", d["zemin"][1], "kenar", d["kenar_payi"][1], "altin", {a: v and v[:3] for a, v in d["altin_boya"][1].items()}, "halka ici", d["halka_ici_doku"][1], flush=True)
    if len(a) > 4: Path(a[4]).write_text(json.dumps(dict(gecti=not hata, hata=hata, dosyalar=rapor), indent=1), encoding="utf-8")
    print("PAKET", "PASS" if not hata else "FAIL", *hata, sep="\n  "); return 1 if hata else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
