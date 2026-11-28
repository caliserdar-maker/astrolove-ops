#!/usr/bin/env python3
"""Poster galerisi bilgi karti ornekleri, CANCER_LIBRA (Merkez 28 Kas; KARARLAR_20261128_95 / _98). ETSY YOK, toplu uretim YOK.
Tasarim dili ve kapilar DEGISMEZ: scripts/kapak78/wa_kupa_kart_ornek.py (wa_s2 / wa_s3 / wa_s4 ile ayni kart_sablon cagrilari) ve
kart_isle (metin birebir, Title Case, yasak karakter / sozcuk, renk kapisi cizim + JPEG, yerlesim). Pillow 11.0.0 + raqm (wa-kart-v11 ile ayni).
  C2  W05 "Made for You, Step by Step" (CANLI kart): 01 metni "within 24 hours" -> "within 12 hours" (KARARLAR_85 dijital 12 saat);
      02 metni canli (p1g_kart YENI, 5 Kas). Bilinen PASS (2. tur inceleme bulgu 4 sonrasi): 24 hours cizimi (p1g_kart.ciz(ci, YENI))
      sha256'si canli W05'in MANIFEST'i (Drive TEMP/P1G_W05_20261106_090016/MANIFEST_W05.csv, --w05-manifest) ile AYNI olmali.
  C1  W04 "Digital File or Print": uc format satiri (KARARLAR_98 adlari ve sirasi) + 14 Sizes satiri ve alt not aynen.
  C3  W03 "Your Names, Your Message": alt notun altina tek satir (KARARLAR_98). BANT DUZENLEME (CLAUDE.md GALERI): taban = D'nin yeni
      altinli W03'u (--w03, Drive OFIS/GALERI_YENI_ALTIN/CANCER_LIBRA/<kosu>/yeni/); yeni satir ayni sablonla (iki satirli not) cizilir,
      yalniz o satirin bandi tabana konur. Kapilar: bant tabanda bos (zeminden kanal farki <= 40, p1g MUREKKEP_ESIK), bant disi fark
      p99.9 <= 12 ve max <= 45 (p1g_kart / eski78_gorsel_uret esigi, DEGISMEZ).
  C4  "Personalized or Digital, No Names": standart poster (B) gerekir; B uretilmeden yapilmaz (DUR, rapor).
  W02 "Two Signs, One Shared Symbol" (KARARLAR_116 a): alt not -> "Personalized with your names, or simply your two signs". Bilinen PASS:
      eski alt notlu cizim Drive asli W02 (--w02-asil) ile BAYT BAYT ayni; fark yalniz alt not bandinda (bant disi 12 / 45).
  C2 01 metni (KARARLAR_116 d): onizleme yalniz kisisellestirilmis sipariste.
Kullanim: python kartlar.py --ci CI_CANCER_LIBRA.png --poster POSTER2000_CANCER_LIBRA.jpg --w03 <yeni altin W03> --out DIR
Cikti: C1 / C2 / C3 3000x2250 JPEG (kart_isle baytlari), ONCE_SONRA_<kart>.jpg (eski sol / yeni sag, 1600 px), KART_OZET.json.
"""
import argparse, hashlib, io, json, sys
from pathlib import Path
from PIL import Image

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "kapak78"))
import wa_kupa_kart_ornek as WA  # noqa: E402
import p1g_kart as P  # noqa: E402
K, S = WA.K, WA.S

C2_ESKI_01 = "For every order, we send a preview via Etsy Messages within 24 hours of your order"
C2_YENI_01 = "For personalized orders, we send a preview via Etsy Messages within 12 hours of your order"
W02_ESKI_ALT = "Personalized with your two names and your message"
W02_YENI_ALT = "Personalized with your names, or simply your two signs"
C3_EK = "Or choose Digital, No Names: your two signs with Two Signs, One Story"
C1_SATIR = [("Digital, No Names", ["US$4.99", "Your two signs with Two Signs, One Story", "One print ready digital file, nothing is shipped"]),
            ("Personalized Digital", ["US$9.90", "Your names and your message", "One print ready digital file, nothing is shipped"]),
            ("Personalized Print", ["US$24.90 - US$69.90", "Unframed print on matte art paper", "Free shipping worldwide"]),
            ("14 Sizes", [WA.BOYLAR])]
C1_ALT = "Every size as a print or a digital file"


def s4(ci, bir):
    """WA.wa_s4 ile ayni cagri; yalniz 01 metni parametre"""
    return S.yan_kart("Made for You, Step by Step", [ci], [
        ("01", ["Your Preview"], bir),
        ("02", ["Your Approval"], WA.ONAY_METNI),
        ("03", ["Made to Order"], "Printed on matte art paper, gold tones are printed color, not metallic foil"),
        ("04", ["Free Shipping"], "Free shipping worldwide, see the listing for your delivery estimate")],
        "Digital files are checked by hand before sending", surec=True)


def s2_ek(a, b, poster, ek):
    """WA.wa_s2 ile ayni; alt not iki satir (K.yaz NOT cagrisi '\\n' ile bolunur, konum / stil ayni)"""
    asil = K.yaz

    def yaz(d, s, satirlar, x, y, hiza="left", gen=None):
        if s is K.NOT and len(satirlar) == 1 and "\n" in satirlar[0]:
            satirlar = satirlar[0].split("\n")
        return asil(d, s, satirlar, x, y, hiza, gen)
    K.yaz = yaz
    try:
        alt = "Please check your spelling before you order" + ("\n" + ek if ek else "")
        return S.yan_kart("Your Names, Your Message", [poster.convert("RGB")], [
            (None, [f"Name Under {a}", f"Name Under {b}"], "Up to 11 letters each, English letters, printed in capitals"),
            (None, ["Your Message"], "Up to 35 characters, printed as you type it, no emoji")], alt)
    finally:
        K.yaz = asil


def isle(ad, anah, fn, bek):
    K.YAZILAR.clear(); K.SATIRLAR.clear(); K.KUTULAR.clear()
    def cag():
        r = fn()
        return r if len(r) == 4 else (*r, ())      # sembol_kart renk muafiyetini kendisi dondurur (wa_kupa_kart_ornek main ile ayni)
    sonuc, rapor, jb = WA.kart_isle([(ad, anah, cag)], bek)
    return jb[ad], rapor[ad]


def yan_yana(a_b, b_b, gen=1600, ara=16):
    a, b = (Image.open(io.BytesIO(x)).convert("RGB") for x in (a_b, b_b))
    w = (gen - ara) // 2; h = round(a.height * w / a.width)
    P_ = Image.new("RGB", (gen, h), "white")
    P_.paste(a.resize((w, h), Image.LANCZOS), (0, 0)); P_.paste(b.resize((w, h), Image.LANCZOS), (w + ara, 0))
    o = io.BytesIO(); P_.save(o, "JPEG", quality=90); return o.getvalue()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", required=True); ap.add_argument("--poster", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--w03", required=True, help="D ciktisi yeni altinli W03 (3000x2250)")
    ap.add_argument("--w05-manifest", required=True, help="canli W05 MANIFEST_W05.csv (p1g-w05-uret)")
    ap.add_argument("--sembol", required=True, help="kupa_uretim/sembol/CANCER_LIBRA (sol / sag / ana.png)")
    ap.add_argument("--w02-asil", required=True, help="Drive asli CANCER_LIBRA_W02_SEMBOL.jpg (bilinen PASS)")
    a = ap.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if Image.__version__ != "11.0.0":
        raise SystemExit(f"DUR: Pillow {Image.__version__} != 11.0.0 (kart betikleri; CLAUDE.md PILLOW)")
    import csv
    m5 = [r for r in csv.DictReader(open(a.w05_manifest, encoding="utf-8")) if r.get("cift") == "CANCER_LIBRA"]
    if len(m5) != 1 or not m5[0].get("sha256"):
        raise SystemExit(f"DUR: MANIFEST_W05 CANCER_LIBRA satiri {len(m5)}")
    ci = Image.open(a.ci).convert("RGB"); poster = Image.open(a.poster).convert("RGB")
    bek0 = WA.beklenen("Cancer", "Libra")
    R, yaz = {}, {}
    # C2: bilinen PASS (24 hours ile ayni cizim = p1g_kart canli YENI baytlari), sonra 12 hours
    K.YAZILAR.clear(); K.SATIRLAR.clear(); K.KUTULAR.clear()
    canli_b, *_ = P.ciz(ci, P.YENI)
    bek = dict(bek0); bek["S4_SUREC"] = [P.YENI if x == WA.ONAY_METNI else x for x in bek0["S4_SUREC"]]
    if hashlib.sha256(canli_b).hexdigest() != m5[0]["sha256"]:
        raise SystemExit(f"DUR: C2 bilinen PASS: p1g_kart YENI cizimi canli MANIFEST_W05 sha256'sini vermedi "
                         f"({hashlib.sha256(canli_b).hexdigest()[:12]} != {m5[0]['sha256'][:12]})")
    eski_b, _ = isle("C2.jpg", "S4_SUREC", lambda: s4(ci, C2_ESKI_01), bek)
    blok1_y = min(k[1] for bl, _t, k in K.KUTULAR if bl == "blok1")          # eski cizimde 02 blogunun ust kenari
    if eski_b != canli_b:
        raise SystemExit("DUR: C2: s4 (24 hours) cizimi p1g_kart YENI baytlarini vermedi")
    bek["S4_SUREC"] = [C2_YENI_01 if x == C2_ESKI_01 else x for x in bek["S4_SUREC"]]
    c2_b, R["C2"] = isle("C2.jpg", "S4_SUREC", lambda: s4(ci, C2_YENI_01), bek)
    import numpy as np
    E2, Y2 = (np.asarray(Image.open(io.BytesIO(x)).convert("RGB")).astype(np.int16) for x in (eski_b, c2_b))
    ys, xs = np.where(np.abs(Y2 - E2).max(2) > 40)
    fk = [int(xs.min()) - 16, int(ys.min()) - 16, int(xs.max()) + 17, int(ys.max()) + 17]
    poster_x1 = R["C2"]["foto_kutu"][0][2] if R["C2"].get("foto_kutu") else 0
    bd2 = P.bant_disi(E2, Y2, tuple(fk))
    if fk[0] <= poster_x1 or fk[3] > blok1_y or not bd2["PASS"]:
        raise SystemExit(f"DUR: C2 fark 01 blogu ile sinirli degil: kutu {fk}, poster x1 {poster_x1}, 02 blogu y {blok1_y}, bant disi {bd2}")
    R["C2"].update(fark_kutu=fk, blok1_y=round(blok1_y), bant_disi=bd2)
    yaz["KART_C2_W05_SUREC_12_SAAT.jpg"] = c2_b; yaz["ONCE_SONRA_C2.jpg"] = yan_yana(eski_b, c2_b)
    R["C2"]["bilinen_pass"] = dict(canli_sha256=hashlib.sha256(canli_b).hexdigest(), manifest_w05=m5[0]["sha256"], PASS=True)
    # C1
    e1, _ = isle("C1.jpg", "S3_FORMAT", WA.wa_s3, bek0)
    bek = dict(bek0); bek["S3_FORMAT"] = ["Digital File or Print"] + [x for e, ps in C1_SATIR for x in [e, *ps]] + [C1_ALT]
    c1_b, R["C1"] = isle("C1.jpg", "S3_FORMAT", lambda: S.tablo_kart("Digital File or Print", C1_SATIR, C1_ALT), bek)
    yaz["KART_C1_W04_FORMAT_3_FORMAT.jpg"] = c1_b; yaz["ONCE_SONRA_C1.jpg"] = yan_yana(e1, c1_b)
    # C3: bant duzenleme (taban = yeni altinli W03)
    import numpy as np
    e3, _ = isle("C3.jpg", "S2_KISISEL", lambda: s2_ek("Cancer", "Libra", poster, ""), bek0)
    bek = dict(bek0); bek["S2_KISISEL"] = bek0["S2_KISISEL"] + [C3_EK]
    r3, R["C3"] = isle("C3.jpg", "S2_KISISEL", lambda: s2_ek("Cancer", "Libra", poster, C3_EK), bek)
    A0, A1 = (np.asarray(Image.open(io.BytesIO(x)).convert("RGB")).astype(np.int16) for x in (e3, r3))
    fark = np.abs(A1 - A0).max(2) > 40
    ys = np.where(fark.any(1))[0]
    if not len(ys) or ys.min() < K.NOT_Y:
        raise SystemExit(f"DUR: C3 yeni satir bandi alt notun altinda degil ({ys.min() if len(ys) else None} < {K.NOT_Y})")
    y0, y1 = int(ys.min()) - 8, int(ys.max()) + 9
    T = Image.open(a.w03).convert("RGB")
    if T.size != (K.W, K.H):
        raise SystemExit(f"DUR: C3 taban boyutu {T.size}")
    Ta = np.asarray(T).astype(np.int16)
    zem = np.median(Ta[y0:y1].reshape(-1, 3), 0)
    bos = int(np.abs(Ta[y0:y1] - zem).max())
    if bos > P.MUREKKEP_ESIK:
        raise SystemExit(f"DUR: C3 bant tabanda bos degil (zeminden fark {bos} > {P.MUREKKEP_ESIK})")
    zem_yeni = np.median(A1[y0:y1].reshape(-1, 3), 0); zem_ust = np.median(Ta[y0 - 30:y0 - 4].reshape(-1, 3), 0)
    zf = float(np.abs(zem_yeni - zem_ust).max())
    if zf > 3:                                           # 2. tur bulgu 13: bandin zemini tabanin zeminiyle ayni olmali (gorunur serit)
        raise SystemExit(f"DUR: C3 bant zemini tabandan farkli ({zem_yeni.tolist()} / {zem_ust.tolist()}, fark {zf:.1f} > 3)")
    Y = Ta.copy(); Y[y0:y1] = A1[y0:y1]
    c3_b = K.jpeg_bayt(Image.fromarray(Y.astype(np.uint8)))
    bd = P.bant_disi(Ta, np.asarray(Image.open(io.BytesIO(c3_b)).convert("RGB")).astype(np.int16), (0, y0, K.W, y1))
    if not bd["PASS"]:
        raise SystemExit(f"DUR: C3 bant disi fark {bd}")
    R["C3"].update(bant=[0, y0, K.W, y1], bant_taban_zemin_fark=bos, bant_disi=bd, taban=Path(a.w03).name)
    t_b = io.BytesIO(); T.save(t_b, "JPEG", quality=95, subsampling=0)
    yaz["KART_C3_W03_KISISEL_DIGITAL_NO_NAMES.jpg"] = c3_b; yaz["ONCE_SONRA_C3.jpg"] = yan_yana(t_b.getvalue(), c3_b)
    # W02 (a): bilinen PASS = Drive asli baytlari; yeni alt not; fark yalniz alt not bandinda
    sem = Path(a.sembol)
    w02_e, _ = isle("W02.jpg", "S1_SEMBOL", lambda: S.sembol_kart("Cancer", "Libra", sem, W02_ESKI_ALT), bek0)
    asil = Path(a.w02_asil).read_bytes()
    if w02_e != asil:
        raise SystemExit(f"DUR: W02 bilinen PASS: eski cizim Drive aslini vermedi ({hashlib.sha256(w02_e).hexdigest()[:12]} != "
                         f"{hashlib.sha256(asil).hexdigest()[:12]})")
    bek = dict(bek0); bek["S1_SEMBOL"] = [W02_YENI_ALT if x == W02_ESKI_ALT else x for x in bek0["S1_SEMBOL"]]
    w02_y, R["W02"] = isle("W02.jpg", "S1_SEMBOL", lambda: S.sembol_kart("Cancer", "Libra", sem, W02_YENI_ALT), bek)
    E, Y = (np.asarray(Image.open(io.BytesIO(x)).convert("RGB")).astype(np.int16) for x in (w02_e, w02_y))
    ys, xs = np.where(np.abs(Y - E).max(2) > 40)
    fk = [int(xs.min()) - 16, int(ys.min()) - 16, int(xs.max()) + 17, int(ys.max()) + 17]
    bdw = P.bant_disi(E, Y, tuple(fk))
    if fk[1] < K.NOT_Y - 120 or not bdw["PASS"]:
        raise SystemExit(f"DUR: W02 fark alt notla sinirli degil: kutu {fk} (NOT_Y {K.NOT_Y}), bant disi {bdw}")
    R["W02"].update(bilinen_pass=dict(drive_sha256=hashlib.sha256(asil).hexdigest(), PASS=True), fark_kutu=fk, bant_disi=bdw)
    yaz["KART_W02_SEMBOL_ALT_NOT.jpg"] = w02_y; yaz["ONCE_SONRA_W02.jpg"] = yan_yana(w02_e, w02_y)
    R["C4"] = "DUR: standart poster (B) uretilmedi; C4 B'den sonra"
    for ad, b in yaz.items():
        (out / ad).write_bytes(b)
    girdi = {Path(p).name: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (a.ci, a.poster, a.w03, a.w02_asil)}
    (out / "KART_OZET.json").write_text(json.dumps(dict(kartlar=R, girdi_sha256=girdi, pillow=Image.__version__), indent=1,
                                                   ensure_ascii=False, default=str), encoding="utf-8")
    print("KARTLAR PASS", sorted(yaz), "| C4:", R["C4"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
