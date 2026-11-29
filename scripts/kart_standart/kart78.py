#!/usr/bin/env python3
"""78 cift galeri bilgi kartlari (Serdar 29 Kas onayi, Merkez mesaji; RAPOR_KART kosu 46180625507). ETSY YOK (Merkez yukler).
Onayli CL kartlari (scripts/kart_standart/kartlar.py) ile AYNI cizim ve kapilar; yalniz cift parametreli.
  ortak  W04 (ORTAK_W04_FORMAT, tum ciftler ayni): onayli C1 + baslik "Digital File or Print" -> "Choose Your Format".
         Bilinen PASS: eski baslikli cizim onayli C1 dosyasi (--onayli-c1) ile BAYT BAYT ayni; fark yalniz baslik kutusunda (bant disi 0).
  cift   W02 alt not (bilinen PASS: eski cizim = Drive asli W02, bayt); W05 01 metni 12 saat + kisisel onizleme (bilinen PASS: p1g YENI cizimi
         sha256 = canli MANIFEST_W05 satiri; fark yalniz 01 blogunda); W03 alt nota No Names satiri (bant duzenleme; taban --w03-taban:
         CL icin onayli yeni altinli W03, diger ciftler icin Drive V11 W03 (ESKI altin; D77 sonrasi yeni altinli tabanla yeniden uretilir)).
Kapilar kartlar.py ile ayni (kart_isle metin / Title Case / yasak / renk, bant disi p99.9 <= 12 ve max <= 45, bant bos, bant zemini <= 3).
Pillow 11.0.0 + raqm zorunlu.
Kullanim: kart78.py ortak --onayli-c1 KART_C1.jpg --out DIR
          kart78.py cift --cift C --a A --b B --ci CI.png --sembol DIR --w02-asil W02.jpg --w03-taban W03.jpg --w05-manifest CSV --out DIR
"""
import argparse, csv, hashlib, io, json, sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kartlar as KL  # noqa: E402
WA, P, K, S = KL.WA, KL.P, KL.K, KL.S
C1_BASLIK_ESKI, C1_BASLIK_YENI = "Digital File or Print", "Choose Your Format"


def dizi(b):
    return np.asarray(Image.open(io.BytesIO(b)).convert("RGB")).astype(np.int16)


def fark_kutu(a, b):
    ys, xs = np.where(np.abs(b - a).max(2) > 40)
    if not len(ys):
        raise SystemExit("DUR: yeni cizim eskisinden farksiz")
    return [int(xs.min()) - 16, int(ys.min()) - 16, int(xs.max()) + 17, int(ys.max()) + 17]


def pillow_kapi():
    if Image.__version__ != "11.0.0":
        raise SystemExit(f"DUR: Pillow {Image.__version__} != 11.0.0 (kart betikleri; CLAUDE.md PILLOW)")


def ortak(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    bek0 = WA.beklenen("A", "B")
    satir = [x for e, ps in KL.C1_SATIR for x in [e, *ps]] + [KL.C1_ALT]
    bek = dict(bek0); bek["S3_FORMAT"] = [C1_BASLIK_ESKI] + satir
    e_b, _ = KL.isle("W04.jpg", "S3_FORMAT", lambda: S.tablo_kart(C1_BASLIK_ESKI, KL.C1_SATIR, KL.C1_ALT), bek)
    onay = Path(a.onayli_c1).read_bytes()
    if e_b != onay:
        raise SystemExit(f"DUR: W04 bilinen PASS: eski baslikli cizim onayli C1'i vermedi ({hashlib.sha256(e_b).hexdigest()[:12]} != "
                         f"{hashlib.sha256(onay).hexdigest()[:12]})")
    bas = [k for bl, _t, k in K.KUTULAR if bl == "baslik"]
    bek["S3_FORMAT"] = [C1_BASLIK_YENI] + satir
    y_b, R = KL.isle("W04.jpg", "S3_FORMAT", lambda: S.tablo_kart(C1_BASLIK_YENI, KL.C1_SATIR, KL.C1_ALT), bek)
    E, Y = dizi(e_b), dizi(y_b)
    fk = fark_kutu(E, Y); bd = P.bant_disi(E, Y, tuple(fk))
    bas_y1 = max(k[3] for k in bas) + 20
    if fk[3] > bas_y1 or not bd["PASS"]:
        raise SystemExit(f"DUR: W04 fark baslikla sinirli degil: kutu {fk}, baslik alt {bas_y1}, bant disi {bd}")
    (out / "ORTAK_W04_FORMAT.jpg").write_bytes(y_b)
    (out / "ONCE_SONRA_ORTAK_W04.jpg").write_bytes(KL.yan_yana(e_b, y_b))
    R.update(bilinen_pass=dict(onayli_c1_sha256=hashlib.sha256(onay).hexdigest(), PASS=True), fark_kutu=fk, bant_disi=bd)
    (out / "KART_OZET_ORTAK.json").write_text(json.dumps(dict(W04=R, pillow=Image.__version__), indent=1, ensure_ascii=False, default=str))
    print("KART ORTAK PASS W04", fk, bd)


def cift(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    c, A, B = a.cift, a.a, a.b
    bek0 = WA.beklenen(A, B)
    R, yaz = {}, {}
    m5 = [r for r in csv.DictReader(open(a.w05_manifest, encoding="utf-8")) if r.get("cift") == c]
    if len(m5) != 1 or not m5[0].get("sha256"):
        raise SystemExit(f"DUR: MANIFEST_W05 {c} satiri {len(m5)}")
    ci = Image.open(a.ci).convert("RGB")
    # W05
    K.YAZILAR.clear(); K.SATIRLAR.clear(); K.KUTULAR.clear()
    canli_b, *_ = P.ciz(ci, P.YENI)
    if hashlib.sha256(canli_b).hexdigest() != m5[0]["sha256"]:
        raise SystemExit(f"DUR: {c} W05 bilinen PASS: p1g YENI cizimi canli MANIFEST_W05'i vermedi")
    bek = dict(bek0); bek["S4_SUREC"] = [P.YENI if x == WA.ONAY_METNI else x for x in bek0["S4_SUREC"]]
    e5, _ = KL.isle("W05.jpg", "S4_SUREC", lambda: KL.s4(ci, KL.C2_ESKI_01), bek)
    blok1_y = min(k[1] for bl, _t, k in K.KUTULAR if bl == "blok1")
    if e5 != canli_b:
        raise SystemExit(f"DUR: {c} W05: s4 (24 hours) cizimi p1g YENI baytlarini vermedi")
    bek["S4_SUREC"] = [KL.C2_YENI_01 if x == KL.C2_ESKI_01 else x for x in bek["S4_SUREC"]]
    y5, R["W05"] = KL.isle("W05.jpg", "S4_SUREC", lambda: KL.s4(ci, KL.C2_YENI_01), bek)
    E, Y = dizi(e5), dizi(y5); fk = fark_kutu(E, Y); bd = P.bant_disi(E, Y, tuple(fk))
    px1 = R["W05"]["foto_kutu"][0][2] if R["W05"].get("foto_kutu") else 0
    if fk[0] <= px1 or fk[3] > blok1_y or not bd["PASS"]:
        raise SystemExit(f"DUR: {c} W05 fark 01 blogu ile sinirli degil: {fk}, poster x1 {px1}, 02 y {blok1_y}, {bd}")
    R["W05"].update(bilinen_pass=dict(manifest_w05=m5[0]["sha256"], PASS=True), fark_kutu=fk, blok1_y=round(blok1_y), bant_disi=bd)
    yaz[f"{c}_W05_SUREC.jpg"] = y5; yaz[f"ONCE_SONRA_{c}_W05.jpg"] = KL.yan_yana(e5, y5)
    # W02
    sem = Path(a.sembol)
    e2, _ = KL.isle("W02.jpg", "S1_SEMBOL", lambda: S.sembol_kart(A, B, sem, KL.W02_ESKI_ALT), bek0)
    asil = Path(a.w02_asil).read_bytes()
    if e2 != asil:
        raise SystemExit(f"DUR: {c} W02 bilinen PASS: eski cizim Drive aslini vermedi")
    bek = dict(bek0); bek["S1_SEMBOL"] = [KL.W02_YENI_ALT if x == KL.W02_ESKI_ALT else x for x in bek0["S1_SEMBOL"]]
    y2, R["W02"] = KL.isle("W02.jpg", "S1_SEMBOL", lambda: S.sembol_kart(A, B, sem, KL.W02_YENI_ALT), bek)
    E, Y = dizi(e2), dizi(y2); fk = fark_kutu(E, Y); bd = P.bant_disi(E, Y, tuple(fk))
    if fk[1] < K.NOT_Y - 120 or not bd["PASS"]:
        raise SystemExit(f"DUR: {c} W02 fark alt notla sinirli degil: {fk}, {bd}")
    R["W02"].update(bilinen_pass=dict(drive_sha256=hashlib.sha256(asil).hexdigest(), PASS=True), fark_kutu=fk, bant_disi=bd)
    yaz[f"{c}_W02_SEMBOL.jpg"] = y2; yaz[f"ONCE_SONRA_{c}_W02.jpg"] = KL.yan_yana(e2, y2)
    # W03: bant duzenleme (yeni satir bandi ciftten bagimsiz: alt not alani; poster olarak taban kendisi kullanilir)
    T = Image.open(a.w03_taban).convert("RGB")
    if T.size != (K.W, K.H):
        raise SystemExit(f"DUR: {c} W03 taban boyutu {T.size}")
    e3, _ = KL.isle("W03.jpg", "S2_KISISEL", lambda: KL.s2_ek(A, B, T, ""), bek0)
    bek = dict(bek0); bek["S2_KISISEL"] = bek0["S2_KISISEL"] + [KL.C3_EK]
    r3, R["W03"] = KL.isle("W03.jpg", "S2_KISISEL", lambda: KL.s2_ek(A, B, T, KL.C3_EK), bek)
    A0, A1 = dizi(e3), dizi(r3)
    ys = np.where((np.abs(A1 - A0).max(2) > 40).any(1))[0]
    if not len(ys) or ys.min() < K.NOT_Y:
        raise SystemExit(f"DUR: {c} W03 yeni satir bandi alt notun altinda degil")
    y0, y1 = int(ys.min()) - 8, int(ys.max()) + 9
    Ta = np.asarray(T).astype(np.int16)
    zem = np.median(Ta[y0:y1].reshape(-1, 3), 0); bos = int(np.abs(Ta[y0:y1] - zem).max())
    if bos > P.MUREKKEP_ESIK:
        raise SystemExit(f"DUR: {c} W03 bant tabanda bos degil ({bos} > {P.MUREKKEP_ESIK})")
    zf = float(np.abs(np.median(A1[y0:y1].reshape(-1, 3), 0) - np.median(Ta[y0 - 30:y0 - 4].reshape(-1, 3), 0)).max())
    if zf > 3:
        raise SystemExit(f"DUR: {c} W03 bant zemini tabandan farkli ({zf:.1f} > 3)")
    Yd = Ta.copy(); Yd[y0:y1] = A1[y0:y1]
    c3 = K.jpeg_bayt(Image.fromarray(Yd.astype(np.uint8)))
    bd = P.bant_disi(Ta, dizi(c3), (0, y0, K.W, y1))
    if not bd["PASS"]:
        raise SystemExit(f"DUR: {c} W03 bant disi fark {bd}")
    R["W03"].update(bant=[0, y0, K.W, y1], bant_taban_zemin_fark=bos, bant_zemin_fark=zf, bant_disi=bd, taban=Path(a.w03_taban).name,
                    taban_sha256=hashlib.sha256(Path(a.w03_taban).read_bytes()).hexdigest())
    t_b = io.BytesIO(); T.save(t_b, "JPEG", quality=95, subsampling=0)
    yaz[f"{c}_W03_KISISEL.jpg"] = c3; yaz[f"ONCE_SONRA_{c}_W03.jpg"] = KL.yan_yana(t_b.getvalue(), c3)
    for ad, b in yaz.items():
        (out / ad).write_bytes(b)
    (out / f"KART_OZET_{c}.json").write_text(json.dumps(dict(cift=c, kartlar=R, pillow=Image.__version__), indent=1, ensure_ascii=False,
                                                        default=str), encoding="utf-8")
    print("KART CIFT PASS", c, sorted(k for k in yaz if not k.startswith("ONCE")))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="kip", required=True)
    o = sp.add_parser("ortak"); o.add_argument("--onayli-c1", required=True); o.add_argument("--out", required=True)
    c = sp.add_parser("cift")
    for x in ("--cift", "--a", "--b", "--ci", "--sembol", "--w02-asil", "--w03-taban", "--w05-manifest", "--out"):
        c.add_argument(x, required=True)
    a = ap.parse_args(argv)
    pillow_kapi()
    (ortak if a.kip == "ortak" else cift)(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
