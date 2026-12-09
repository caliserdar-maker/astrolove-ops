#!/usr/bin/env python3
"""78 cift galeri bilgi kartlari (Serdar 29 Kas onayi, Merkez mesaji; RAPOR_KART kosu 46180625507). ETSY YOK (Merkez yukler).
Onayli CL kartlari (scripts/kart_standart/kartlar.py) ile AYNI cizim ve kapilar; yalniz cift parametreli.
  ortak  W04 (ORTAK_W04_FORMAT, tum ciftler ayni): onayli C1 + baslik "Digital File or Print" -> "Choose Your Format".
         Bilinen PASS: eski baslikli cizim onayli C1 dosyasi (--onayli-c1) ile BAYT BAYT ayni; fark yalniz baslik kutusunda (bant disi 0).
  cift   kart basina PASS / DUR / BEKLIYOR (biri DUR olsa digerleri uretilir; inceleme kart78 1. tur bulgu 1-3):
         W02 alt not: bilinen PASS eski cizim = Drive asli W02 (bayt) ve Drive asli = canli r2 (yumusak olcu);
         W05 01 metni 12 saat: bilinen PASS p1g YENI cizimi sha256 = MANIFEST_W05; canli r5 surumu P1G mi V11 mi olculur ve raporlanir
             (V11 ise yeni kart 02 blogu degisikligini de tasir); ikisi de degilse DUR;
         W03 alt nota No Names satiri: V11 W03 sha256 = MANIFEST_W02_W06 ve V11 = canli r3; taban --w03-taban (CL: onayli D kosusu,
             digerleri D77 yeni altinli cikti); taban verilmezse W03 BEKLIYOR (uretilmez).
         Canli olcu hazirla.canli_fark (Serdar 29 Kas RAPOR_D6 A: yumusak p99.9 <= 25, max <= 60).
Kapilar kartlar.py ile ayni (kart_isle metin / Title Case / yasak / renk, bant disi p99.9 <= 12 ve max <= 45, bant bos, bant zemini <= 3).
Pillow 11.0.0 + raqm zorunlu.
Kullanim: kart78.py ortak --onayli-c1 KART_C1.jpg --out DIR
          kart78.py cift --cift C --a A --b B --ci CI.png --sembol DIR --w02-asil W02.jpg --w03-v11 W03.jpg --w05-v11 W05.jpg
                         --w05-manifest CSV --manifest DIR --canli DIR [--w03-taban W03_YENI.jpg] --out DIR
"""
import argparse, csv, hashlib, io, json, sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kartlar as KL  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "galeri_yeni_altin"))
import hazirla as HZ  # noqa: E402  (canli_fark yumusak esik, canli_kopya, manifest_sha: D ile ayni olcu)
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


def canli(im_veya_b, cdn):
    """hazirla.canli_fark (Serdar 29 Kas RAPOR_D6 A: yumusak p99.9 <= 25, max <= 60); cdn yoksa None"""
    if not cdn or not Path(cdn).is_file():
        return None
    im = Image.open(io.BytesIO(im_veya_b)) if isinstance(im_veya_b, (bytes, bytearray)) else im_veya_b
    return HZ.canli_fark(im, cdn)


def var(yol, ad):
    if not yol or not Path(yol).is_file():
        raise SystemExit(f"DUR: girdi yok: {ad}")
    return Path(yol)


def d_taban(d, c, v11_sha):
    """D kosusu dizini (OFIS/GALERI_YENI_ALTIN/<C>/<kosu>_<deneme>/ kopyasi): URETIM_TAMAM, CIKTI PASS, W03 islendi ve HAZIRLA'daki W03
    sha256 = V11 W03 (ayni eski kart uzerinden uretildi). Donus: yeni altinli W03 yolu (Merkez 29 Kas madde 2)."""
    d = Path(d); f = f"{c}_W03_KISISEL.jpg"
    if not (d / "URETIM_TAMAM").is_file():
        raise SystemExit(f"DUR: D tabani {d.name}: URETIM_TAMAM yok")
    H = json.load(open(d / "HAZIRLA.json")); O = json.load(open(d / "CIKTI.json"))
    if O.get("durum") != "PASS":
        raise SystemExit(f"DUR: D tabani {d.name}: CIKTI {O.get('durum')}")
    if any(x.startswith(f + ":") for x in H.get("islenmeyen") or []) or (H.get("dosyalar", {}).get(f) or {}).get("sha256") != v11_sha:
        raise SystemExit(f"DUR: D tabani {d.name}: W03 islenmedi ya da V11 sha256 farkli")
    return var(d / "yeni" / f"{c}_W03_KISISEL_YENI_TUM_ALTIN.jpg", f"D {d.name} yeni W03")


def yumusak(a, b):
    """hazirla.canli_fark ile ayni yumusak olcu (yarim cozunurluk LANCZOS + Gauss 1 px, kanal max fark) iki PIL goruntu arasinda"""
    from PIL import ImageFilter
    y = lambda im: np.asarray(im.resize((im.width // 2, im.height // 2), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1)), np.int16)
    g = np.abs(y(a.convert("RGB")) - y(b.convert("RGB"))).max(2)
    p, m = round(float(np.percentile(g, 99.9)), 2), int(g.max())
    return dict(yumusak_p999=p, yumusak_max=m, gecti=p <= HZ.YUMUSAK_P999 and m <= HZ.YUMUSAK_MAX)


# AQUARIUS W02 (Merkez 29 Kas, Karar 1 cevabi): canli kartlari Merkez 28 Kas'ta yapti (Serdar 28 Kas: Aquarius isareti buyuk; isaret eni
# 480 px, y 600-1020). Kaynak = canli r2; yalniz alt not bandi degisir; kutu disi fark p99.9 <= 12, max <= 45 (P.bant_disi).
AQ_SEMBOL_Y = (600, 1020)


def kart_dene(R, ad, fn):
    try:
        fn()
    except SystemExit as e:
        R.setdefault(ad, {})["DUR"] = str(e)


def cift(a):
    """Kart basina sonuc (biri DUR olsa digerleri uretilir). W03 tabani verilmezse W03 BEKLIYOR (D77 yeni altinli tabani)."""
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    c, A, B = a.cift, a.a, a.b
    bek0 = WA.beklenen(A, B)
    R, yaz = {}, {}
    cr = HZ.canli_kopya(a.canli) if a.canli else {}

    def w05():
        ci = Image.open(var(a.ci, "CI png")).convert("RGB")
        m5 = [r for r in csv.DictReader(open(var(a.w05_manifest, "MANIFEST_W05"), encoding="utf-8")) if r.get("cift") == c]
        if len(m5) != 1 or not m5[0].get("sha256"):
            raise SystemExit(f"DUR: MANIFEST_W05 {c} satiri {len(m5)}")
        K.YAZILAR.clear(); K.SATIRLAR.clear(); K.KUTULAR.clear()
        canli_b, *_ = P.ciz(ci, P.YENI)
        if hashlib.sha256(canli_b).hexdigest() != m5[0]["sha256"]:
            raise SystemExit(f"DUR: {c} W05 bilinen PASS: p1g YENI cizimi MANIFEST_W05'i vermedi")
        # canli r5 hangi surum: P1G (6 Kas uretim, yalniz bir kismi yuklendi) mi V11 (29 Eki) mi (inceleme kart78 bulgu 1)
        kp, kv = canli(canli_b, cr.get(5)), canli(Image.open(var(a.w05_v11, "V11 W05")), cr.get(5))
        R["W05"] = dict(canli_p1g=kp, canli_v11=kv)
        gp, gv = bool(kp and kp["gecti"]), bool(kv and kv["gecti"])
        if gp == gv:
            raise SystemExit(f"DUR: {c} W05 canli r5 surumu {'belirsiz (P1G ve V11 ikisi de geciyor)' if gp else 'ne P1G ne V11'}: "
                             f"P1G {kp and (kp['yumusak_p999'], kp['yumusak_max'])}, V11 {kv and (kv['yumusak_p999'], kv['yumusak_max'])}")
        kaynak = "P1G" if gp else "V11"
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
        R["W05"].update(bilinen_pass=dict(manifest_w05=m5[0]["sha256"], PASS=True), fark_kutu=fk, blok1_y=round(blok1_y), bant_disi=bd,
                        canli_r5_kaynak=kaynak, canli_p1g=kp, canli_v11=kv, bilinen_fail_yeni_kart_canli=canli(y5, cr.get(5)),
                        not_=("canli r5 = P1G: degisen yalniz 01 blogu" if kaynak == "P1G" else
                              "canli r5 = V11: yeni kart 01 (12 saat) ve 02 (onay metni) degisikligini birlikte tasir; Serdar 29 Kas "
                              "KART_C2_W05_SUREC_12_SAAT tam metnini (01 + 02) onayladi"))
        yaz[f"{c}_W05_SUREC.jpg"] = y5; yaz[f"ONCE_SONRA_{c}_W05.jpg"] = KL.yan_yana(e5, y5)

    def w02():
        sem = Path(a.sembol)
        if not (sem / "ana.png").is_file():
            raise SystemExit(f"DUR: girdi yok: sembol {sem}")
        e2, _ = KL.isle("W02.jpg", "S1_SEMBOL", lambda: S.sembol_kart(A, B, sem, KL.W02_ESKI_ALT), bek0)
        asil = var(a.w02_asil, "V11 W02").read_bytes()
        if e2 != asil:
            raise SystemExit(f"DUR: {c} W02 bilinen PASS: eski cizim Drive aslini vermedi")
        bek = dict(bek0); bek["S1_SEMBOL"] = [KL.W02_YENI_ALT if x == KL.W02_ESKI_ALT else x for x in bek0["S1_SEMBOL"]]
        y2, R["W02"] = KL.isle("W02.jpg", "S1_SEMBOL", lambda: S.sembol_kart(A, B, sem, KL.W02_YENI_ALT), bek)
        E, Y = dizi(e2), dizi(y2); fk = fark_kutu(E, Y); bd = P.bant_disi(E, Y, tuple(fk))
        if fk[1] < K.NOT_Y - 120 or not bd["PASS"]:
            raise SystemExit(f"DUR: {c} W02 fark alt notla sinirli degil: {fk}, {bd}")
        if "AQUARIUS" in c:
            # kaynak canli r2 (Merkez 28 Kas kucuk isaret); bilinen PASS: canli kart sembol bolgesi disinda ve alt not bandinda sablonla ayni
            if not cr.get(2):
                raise SystemExit(f"DUR: {c} W02 canli r2 yok")
            L = Image.open(cr[2]).convert("RGB")
            if L.size != (K.W, K.H):
                raise SystemExit(f"DUR: {c} W02 canli r2 boyutu {L.size}")
            Ei = Image.open(io.BytesIO(e2)).convert("RGB"); s0, s1 = AQ_SEMBOL_Y
            y0, y1 = fk[1] - 8, fk[3] + 8
            olc = dict(ust=yumusak(Ei.crop((0, 0, K.W, s0)), L.crop((0, 0, K.W, s0))),
                       alt=yumusak(Ei.crop((0, s1, K.W, K.H)), L.crop((0, s1, K.W, K.H))),
                       bant=yumusak(Ei.crop((0, y0, K.W, y1)), L.crop((0, y0, K.W, y1))))
            if not all(v["gecti"] for v in olc.values()):
                raise SystemExit(f"DUR: {c} W02 canli r2 sembol bolgesi disinda sablondan farkli: {olc}")
            La = np.asarray(L).astype(np.int16)
            zf = float(np.abs(np.median(Y[y0:y1].reshape(-1, 3), 0) - np.median(La[y0 - 30:y0 - 4].reshape(-1, 3), 0)).max())
            if zf > 3:
                raise SystemExit(f"DUR: {c} W02 bant zemini canli karttan farkli ({zf:.1f} > 3)")
            Yd = La.copy(); Yd[y0:y1] = Y[y0:y1]
            c2 = K.jpeg_bayt(Image.fromarray(Yd.astype(np.uint8)))
            bd2 = P.bant_disi(La, dizi(c2), (0, y0, K.W, y1))
            if not bd2["PASS"]:
                raise SystemExit(f"DUR: {c} W02 bant disi fark {bd2}")
            l_b = io.BytesIO(); L.save(l_b, "JPEG", quality=95, subsampling=0)
            R["W02"].update(kaynak="canli r2 (Merkez 28 Kas kucuk Aquarius isareti)", canli_dosya=Path(cr[2]).name, bant=[0, y0, K.W, y1],
                            bilinen_pass_canli_sablon=olc, bant_zemin_fark=zf, bant_disi=bd2, asil_canli_bilgi=canli(asil, cr.get(2)),
                            bilinen_fail_yeni_kart_canli=canli(c2, cr.get(2)))
            yaz[f"{c}_W02_SEMBOL.jpg"] = c2; yaz[f"ONCE_SONRA_{c}_W02.jpg"] = KL.yan_yana(l_b.getvalue(), c2)
            return
        k2 = canli(asil, cr.get(2))
        if not k2 or not k2["gecti"]:
            raise SystemExit(f"DUR: {c} W02 Drive asli canli r2 ile eslesmiyor: {k2}")
        R["W02"].update(bilinen_pass=dict(drive_sha256=hashlib.sha256(asil).hexdigest(), PASS=True), canli_r2=k2, fark_kutu=fk, bant_disi=bd,
                        bilinen_fail_yeni_kart_canli=canli(y2, cr.get(2)))
        yaz[f"{c}_W02_SEMBOL.jpg"] = y2; yaz[f"ONCE_SONRA_{c}_W02.jpg"] = KL.yan_yana(e2, y2)

    def w03():
        v11 = var(a.w03_v11, "V11 W03").read_bytes(); vs = hashlib.sha256(v11).hexdigest()
        if HZ.manifest_sha(a.manifest, c).get("W03_KISISEL") != vs:
            raise SystemExit(f"DUR: {c} W03 V11 sha256 MANIFEST_W02_W06 ile ayni degil")
        tb = None
        if a.w03_taban:
            tb = var(a.w03_taban, "W03 taban")
        elif a.w03_d:
            tb = d_taban(a.w03_d, c, vs)
        k3v = canli(v11, cr.get(3)); k3t = canli(Image.open(tb), cr.get(3)) if tb else None
        # canli r3 = V11 (D yuklenmedi) ya da = D tabani (Merkez D galerisini once yukledi) (Merkez 29 Kas madde 2)
        r3_surum = "V11" if k3v and k3v["gecti"] else ("D_TABAN" if k3t and k3t["gecti"] else None)
        if not r3_surum:
            raise SystemExit(f"DUR: {c} W03 canli r3 ne V11 ne D tabani: V11 {k3v and (k3v['yumusak_p999'], k3v['yumusak_max'])}, "
                             f"taban {k3t and (k3t['yumusak_p999'], k3t['yumusak_max'])}")
        if not tb:
            R["W03"] = dict(BEKLIYOR="yeni altinli taban yok (D77 ciktisi); W03 uretilmedi", canli_r3=k3v, canli_r3_surum=r3_surum)
            return
        T = Image.open(tb).convert("RGB")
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
        # tabandaki 1. alt not satiri sablonla ayni yerde mi (inceleme kart78 bulgu 6): NOT_Y - 20 .. y0 bandi, JPEG gurultusu esigi
        nb = P.bant_disi(Ta[int(K.NOT_Y) - 20:y0], A0[int(K.NOT_Y) - 20:y0], None)
        if not nb["PASS"]:
            raise SystemExit(f"DUR: {c} W03 tabandaki alt not sablonla ayni degil: {nb}")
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
        R["W03"] = dict(bant=[0, y0, K.W, y1], alt_not_1_satir=nb, bant_taban_zemin_fark=bos, bant_zemin_fark=zf, bant_disi=bd,
                        taban=f"{Path(tb).parent.parent.name}/{Path(tb).name}" if a.w03_d else Path(tb).name,
                        taban_sha256=hashlib.sha256(Path(tb).read_bytes()).hexdigest(), canli_r3_v11=k3v, canli_r3_taban=k3t, canli_r3_surum=r3_surum,
                        bilinen_fail_yeni_kart_canli=canli(c3, cr.get(3)),
                        not_="kart_isle kapilari yardimci cizimi (taban poster yerinde) olcer; cikti = taban + yalniz yeni satir bandi")
        t_b = io.BytesIO(); T.save(t_b, "JPEG", quality=95, subsampling=0)
        yaz[f"{c}_W03_KISISEL.jpg"] = c3; yaz[f"ONCE_SONRA_{c}_W03.jpg"] = KL.yan_yana(t_b.getvalue(), c3)

    for ad, fn in (("W05", w05), ("W02", w02), ("W03", w03)):
        kart_dene(R, ad, fn)
    for ad, b in yaz.items():
        (out / ad).write_bytes(b)
    durum = {k: ("DUR" if "DUR" in (R.get(k) or {}) else "BEKLIYOR" if "BEKLIYOR" in (R.get(k) or {}) else "PASS") for k in ("W02", "W03", "W05")}
    (out / f"KART_OZET_{c}.json").write_text(json.dumps(dict(cift=c, durum=durum, kartlar=R, yedek_damga=a.yedek_damga, pillow=Image.__version__), indent=1,
                                                        ensure_ascii=False, default=str), encoding="utf-8")
    print("KART CIFT", c, durum, {k: (R.get(k) or {}).get("DUR", "")[:150] for k in durum if durum[k] == "DUR"})
    return 0 if "DUR" not in durum.values() else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="kip", required=True)
    o = sp.add_parser("ortak"); o.add_argument("--onayli-c1", required=True); o.add_argument("--out", required=True)
    c = sp.add_parser("cift")
    for x in ("--cift", "--a", "--b", "--ci", "--sembol", "--w02-asil", "--w03-v11", "--w05-v11", "--w05-manifest", "--manifest", "--canli", "--out"):
        c.add_argument(x, required=True)
    c.add_argument("--w03-taban", default="", help="yeni altinli W03 dosyasi (CL: onayli D 46161491148)")
    c.add_argument("--w03-d", default="", help="D kosusu dizini (URETIM_TAMAM, HAZIRLA.json, CIKTI.json, yeni/); ikisi de bos = W03 BEKLIYOR")
    c.add_argument("--yedek-damga", required=True, help="kullanilan canli galeri yedegi damgasi (rapor)")
    a = ap.parse_args(argv)
    pillow_kapi()
    return (ortak if a.kip == "ortak" else cift)(a) or 0


if __name__ == "__main__":
    sys.exit(main())
