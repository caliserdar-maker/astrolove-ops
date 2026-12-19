# -*- coding: utf-8 -*-
"""Pilot kosusu: 8 PDF (G1/G2 x ANA/BONUS x Letter/A4) + 8 maske PDF + tum kapilar -> KAPI_SONUC.json.
Kullanim: python kos_v6.py PISCES_SCORPIO --cikti DIZIN [--j] [--is 4]"""
import argparse
import json
import os
import re
import sys
import time

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
sys.path.insert(0, os.path.dirname(KOK))
import g1g2_ortak as O          # noqa: E402
import g1_v6                    # noqa: E402
import g2_v6                    # noqa: E402
import icerik as I              # noqa: E402
import metin_g1 as T1           # noqa: E402
import metin_g2 as T2           # noqa: E402
import kapi_v6 as K             # noqa: E402
import zengin_g2 as ZG2         # noqa: E402


def zaman(t0):
    return round(time.time() - t0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cift", nargs="?", default="PISCES_SCORPIO")
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--j", action="store_true", help="altin j kapisi (600 dpi, uzun)")
    ap.add_argument("--is", dest="is_", type=int, default=4)
    g = ap.parse_args()
    S = dict(cift=g.cift, sure={})
    t0 = time.time()
    u1 = g1_v6.uret(g.cift, g.cikti)
    u2 = g2_v6.uret(g.cift, g.cikti)
    S["sure"]["uretim_sn"] = zaman(t0)
    import sayfa_ortak as SO
    zarf_kayit = list(SO.ZARF_KAYIT)                 # yalniz asil uretim (maske uretimi oncesi)
    t1 = time.time()
    m1 = g1_v6.uret(g.cift, os.path.join(g.cikti, "_maske"), maske=True)
    m2 = g2_v6.uret(g.cift, os.path.join(g.cikti, "_maske"), maske=True)
    S["sure"]["maske_uretim_sn"] = zaman(t1)
    dosyalar = {("G1",) + k: v for k, v in u1.items()}
    dosyalar.update({("G2",) + k: v for k, v in u2.items()})
    maskeler = {("G1",) + k: v for k, v in m1.items()}
    maskeler.update({("G2",) + k: v for k, v in m2.items()})
    # maske yerlesimi ayni mi (kayit kutulari birebir)
    S["maske_esit"] = all([(r["sayfa"], r["tur"], r["kutu"]) for r in dosyalar[k]["kayit"]] ==
                          [(r["sayfa"], r["tur"], r["kutu"]) for r in maskeler[k]["kayit"]] for k in dosyalar)
    # ---- sayfa ve dosya
    import pypdfium2 as pdfium
    S["dosya"] = {}
    metin = {}
    for k, v in dosyalar.items():
        ad = "_".join(k)
        d = pdfium.PdfDocument(v["yol"])
        boy = {tuple(round(x, 1) for x in d[i].get_size()) for i in range(len(d))}
        S["dosya"][ad] = dict(ad=os.path.basename(v["yol"]), sayfa=len(d), boy=sorted(boy), mb=round(O.mb(v["yol"]), 2),
                              sha256=O.sha256(v["yol"]), altin_oge=sum(1 for r in v["kayit"] if r["tur"] != "sembol"),
                              alan=len(v["alan"]))
        d.close()
        metin[ad] = K.sayfa_metinleri(v["yol"])
    # ---- K2 / K3: plan / veri / PDF sayimi
    veri = I.sayilar(g.cift)
    pdf = {}
    for boy in ("Letter", "A4"):
        p1 = K.g1_say(metin[f"G1_ana_{boy}"], metin[f"G1_bonus_{boy}"])
        p2 = K.g2_say(metin[f"G2_ana_{boy}"], metin[f"G2_bonus_{boy}"])
        pdf[boy] = {**p1, **p2}
    # bos etiket / bos kupon: form alanindan sayilir
    def alan_say(k, on):
        return len({a[1] for a in dosyalar[k]["alan"]} | set()) if False else 0
    from pypdf import PdfReader
    for boy in ("Letter", "A4"):
        r = PdfReader(dosyalar[("G1", "ana", boy)]["yol"])
        adlar = [str(f.get_object().get("/T")) for f in r.trailer["/Root"]["/AcroForm"]["/Fields"]]
        pdf[boy]["g1_etiket_bos"] = len({a.rsplit("_", 1)[0] for a in adlar if a.startswith("label")})
        r = PdfReader(dosyalar[("G2", "ana", boy)]["yol"])
        adlar = [str(f.get_object().get("/T")) for f in r.trailer["/Root"]["/AcroForm"]["/Fields"]]
        pdf[boy]["g2_bos"] = len([a for a in adlar if a.startswith("blank_coupon_")])
        sor = 0
        bt = "\n".join(K.duz(t) for t in metin[f"G1_bonus_{boy}"] if "Writing prompts" in t)
        for m in I.g1_mektuplar(g.cift):
            sor += sum(1 for q in m.soru if q in bt)
        pdf[boy]["g1_soru"] = sor
    S["sayi"] = dict(plan=I.PLAN, veri=veri, pdf=pdf)
    S["sayfa_plan"] = I.PLAN_SAYFA
    # K2: icindekiler / What's inside sayilari veriden; PDF'ten sayilan = veri
    k2_fark = []
    for boy, p in pdf.items():
        esle = dict(g1_mektup="g1_mektup", g1_etiket_esli="g1_etiket_esli", g1_takip="g1_takip", g1_hafta="g1_hafta",
                    g1_bos_mektup="g1_bos_mektup", g1_kagit="g1_kagit", g1_ozel_gun="g1_ozel_gun", g1_etiket_bos="g1_etiket_bos",
                    g1_soru="g1_soru", g2_hazir="g2_hazir", g2_takip="g2_takip", g2_date="g2_date", g2_soru_kart="g2_soru_kart",
                    g2_bos="g2_bos", g1_icine="g1_icine")
        for pk, vk in esle.items():
            if p.get(pk) != veri.get(vk):
                k2_fark.append((boy, pk, p.get(pk), veri.get(vk)))
    ic = K.duz(metin["G1_ana_Letter"][1]) + " " + K.duz(metin["G2_ana_Letter"][1])
    beklenen_ic = [f"{veri['g1_etiket']} envelope labels", f"{veri['g1_mektup']} ready letters", f"{veri['g1_takip']} rows",
                   f"{veri['g2_klasik']} classic coupons", f"{veri['g2_bos']} blank coupons", f"{veri['g2_takip']} rows",
                   f"{veri['g2_stil']} Love Styles", f"{veri['g2_date']} date night", f"{veri['g2_soru_kart']} question cards"]
    eksik_ic = [b for b in beklenen_ic if b not in ic]
    S["K2"] = dict(PASS=not k2_fark and not eksik_ic, fark=k2_fark, icindekiler_eksik=eksik_ic)
    S["K3"] = dict(PASS=all(p["g1_takip"] == veri["g1_mektup"] and p["g2_takip"] == veri["g2_takip"] for p in pdf.values()),
                   g1=[p["g1_takip"] for p in pdf.values()], g2=[p["g2_takip"] for p in pdf.values()])
    # ---- K1, K6 (PDF metni + veri)
    tum = {k: K.duz(" ".join(v)) for k, v in metin.items()}
    S["K1"] = K.k1(tum)
    S["K6"] = K.k6(tum)
    # ---- K8: kapsamdaki sayfalar (kapak, burc sayfalari, kitapcik, You two mektup / etiket / kupon)
    a_ad, b_ad = [I.AD[x] for x in g.cift.split("_")]
    kap = []
    for boy in ("Letter", "A4"):
        g1a, g1b, g2a, g2b = (metin[f"G1_ana_{boy}"], metin[f"G1_bonus_{boy}"], metin[f"G2_ana_{boy}"], metin[f"G2_bonus_{boy}"])
        kap += [(f"G1 ana {boy} s{i + 1}", t) for i, t in enumerate(g1a) if i in (0, 4, 5) or "You two" in t and "No." in t]
        kap += [(f"G1 bonus {boy} s{i + 1}", t) for i, t in enumerate(g1b[:8])]
        kap += [(f"G2 ana {boy} s{i + 1}", t) for i, t in enumerate(g2a) if i in (0, 3) or "YOU TWO" in t]
        kap += [(f"G2 bonus {boy} s{i + 1}", t) for i, t in enumerate(g2b) if "Our Zodiac Story" in t or "Profile" in t
                or "How you fit" in t or "What makes you strong" in t or "How to love" in t or "Our calendar" in t
                or "Our story" in t]
    S["K8"] = K.k8(kap, a_ad, b_ad)
    # ---- K5 tekrar: ayni urun ve iki urun arasi
    mek = I.g1_mektuplar(g.cift)
    kup = I.g2_kuponlar(g.cift)
    dn = I.date_night(g.cift)
    og = [("mektup", m.govde) for m in mek] + [("hafta", n) for n in I.haftalik(g.cift)]
    og += [("kupon", k.metin) for k in kup] + [("date", m) for m, _ in dn]
    og += [("soru_kart", q) for qs in I.soru_kartlari(g.cift).values() for q in qs]
    kd = [("kupon", k.metin) for k in kup] + [("date", m) for m, _ in dn]
    sabit = []                                       # DI-12: sabit sayfalar (Letter; A4 ayni metin)
    for ad, ss in (("G1_ana", range(0, 6)), ("G1_bonus", list(range(0, 9)) + [23, 24]), ("G2_ana", range(0, 4)),
                   ("G2_bonus", list(range(0, 3)) + list(range(37, 45)))):
        sabit += [(f"{ad} s{i + 1}", metin[f"{ad}_Letter"][i]) for i in ss]
    S["K5"] = K.k5(og, kd, sayfalar=sabit)
    # ---- K4 tasma: uretim sigmayan metinde HATA verir (kosu gecti); en kucuk secilen boylar
    kucuk = {}
    for et, m, boy, n in O.OLCUM:
        kucuk[et] = min(kucuk.get(et, 99), boy)
    cak = {"_".join(k): K.cakisma(v["yol"]) for k, v in dosyalar.items()}
    S["K4"] = dict(PASS=all(x["PASS"] for x in cak.values()), cakisma={k: dict(n=v["n"], sayfa=v["sayfa"]) for k, v in cak.items()},
                   not_="Uretim sigmayan her metinde ValueError verir; 8 dosya hatasiz uretildi. Cakisma: karakter kutusu testi.",
                   en_kucuk_boy=dict(sorted(kucuk.items(), key=lambda x: x[1])[:12]))
    # ---- K7 bagli isim alani
    k7 = {}
    for k, v in dosyalar.items():
        ad = "_".join(k)
        if not v["alan"]:
            continue
        k7[ad] = K.k7_dosya(v["yol"], v["alan"], dict(to_name="OLIVIA",
                            from_name="Şule Zoë MAXIMILIAN" if "Letter" in ad else "LIAM"),
                            png=os.path.join(g.cikti, f"_K7_{ad}.png") if k[2] == "Letter" else None)
    S["K7"] = dict(PASS=all(v["PASS"] for v in k7.values()), dosya=k7)
    # ---- K9 altin yuku (kayittan, her oge esikle olculur)
    k9 = {"_".join(k): K.k9(v["kayit"]) for k, v in dosyalar.items()}
    S["K9"] = dict(PASS=all(x["PASS"] for x in k9.values()), dosya=k9)
    # ---- kenar payi (100 dpi render) ve dosya ile cift eslemesi
    import kenar_payi as KP
    kp = {"_".join(k): KP.olc(v["yol"]) for k, v in dosyalar.items()}
    S["KENAR"] = dict(PASS=all(x["PASS"] for x in kp.values()), esik_in=KP.ESIK,
                      dosya={k: dict(PASS=x["PASS"], en_az=x["en_az"], kotu=x["kotu"], tam_zemin=x["tam_zemin"]) for k, x in kp.items()})
    ce = {"_".join(k): K.cift_esleme(v["yol"], a_ad, b_ad) for k, v in dosyalar.items()}
    S["CIFT"] = dict(PASS=all(x["PASS"] for x in ce.values()), dosya=ce)
    # ---- YAZI8 (en kucuk yazi >= 8 pt) ve ZARF (zarf bosluk >= 5 mm)
    yb = {"_".join(k): K.yazi_boy(v["yol"]) for k, v in dosyalar.items()}
    S["YAZI8"] = dict(PASS=all(x["PASS"] for x in yb.values()), esik_pt=K.YAZI_MIN, dosya=yb)
    S["ZARF"] = K.zarf_boslugu(zarf_kayit)
    import di_duzelt as DD                           # DI onayli metin duzeltmeleri: cifte uygulanan her satir kullanildi mi
    try:
        S["DD"] = dict(PASS=True, satir=DD.kontrol(len(set(g.cift.split("_"))) == 1))
    except ValueError as e:
        S["DD"] = dict(PASS=False, hata=str(e))
    # ---- altin j
    if g.j:
        t2 = time.time()
        S["J"] = {}
        for k, v in dosyalar.items():
            ad = "_".join(k)
            tj = time.time()
            S["J"][ad] = K.j_kapisi(v["yol"], maskeler[k]["yol"], v["kayit"], is_sayisi=g.is_)
            S["J"][ad]["sure_sn"] = zaman(tj)
            json.dump(S["J"], open(os.path.join(g.cikti, "J_ARA.json"), "w"), indent=1, default=str)
            print(ad, "J", S["J"][ad]["PASS"], S["J"][ad]["oge"], S["J"][ad]["fail_n"], S["J"][ad]["olculemedi_n"],
                  S["J"][ad]["kayit_disi_px"], S["J"][ad]["sure_sn"], flush=True)
        S["sure"]["j_sn"] = zaman(t2)
    S["sure"]["toplam_sn"] = zaman(t0)
    json.dump(S, open(os.path.join(g.cikti, "KAPI_SONUC.json"), "w"), indent=1, ensure_ascii=False, default=str)
    for k in ("K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "K9", "KENAR", "CIFT", "YAZI8", "ZARF", "DD"):
        print(k, S[k]["PASS"])
    print("maske_esit", S["maske_esit"], "sure", S["sure"])
    kapilar = ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "K9", "KENAR", "CIFT", "YAZI8", "ZARF", "DD"]
    gecti = all(S[k]["PASS"] for k in kapilar) and S["maske_esit"] and (not g.j or all(v["PASS"] for v in S["J"].values()))
    print("TUM_KAPILAR", "PASS" if gecti else "FAIL")
    sys.exit(0 if gecti else 1)                      # 19 Ara: FAIL'de cikis 1 (onceden her durumda 0 donuyordu)


if __name__ == "__main__":
    main()
