# -*- coding: utf-8 -*-
"""Tekil isaret yerlesim alternatifleri (KARARLAR_20261219_12).
1) Kapsam: isaretsiz uretimde sayfa basina sembol ve lacivert isaret cagrilari sayilir; sembolun lacivert isaretsiz durdugu
   sayfalar ("tek") kanca ile isaret alir, "kismi" sayfalar (tek burcun isareti var) yalniz listelenir (karar Merkez'de).
2) Her duzen (A-D) icin G1 + G2 (US Letter) uretilir; kapsamdaki HER sayfa kapilardan gecer: altin j (isaret dahil oge basina,
   ayni sayfanin tum altin ogeleri), K9 (isaret >= 0.55 in), isaret kimligi + cift, K8 (metin + isaret kaydi), dosya-cift eslemesi
   (isaret burclari), yer (isaret ve sonsuz kutusu isaretsiz cizimde bos zemin), isaret sayisi = 2 x sembol sayisi.
3) Temsili 5 sayfanin tam boy PNG'si (150 dpi) ve yan yana pano (Turkce etiket, hucre altinda kapi durumu).
Kullanim: ANY_SIGN_SEMBOL_ONBELLEK=... ANY_SIGN_ISARET_ONBELLEK=... python isaret_alternatif.py PISCES_SCORPIO --cikti DIZIN"""
import argparse
from collections import defaultdict
import json
import os
import sys
import time

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
sys.path.insert(0, os.path.dirname(KOK))
import g1g2_ortak as O          # noqa: E402
import altin_kayit as AK        # noqa: E402
AK.bagla()
import g1_v6                    # noqa: E402
import g2_v6                    # noqa: E402
import isaret_altin as IA       # noqa: E402
import kapi_v6 as K             # noqa: E402

# (urun, dosya, sayfa) US Letter; sayfa numarasi duzenle degismez (yerlesim sayfa akisini degistirmez)
TEMSILI = [("G1", "ana", 1), ("G1", "bonus", 2), ("G1", "ana", 2), ("G1", "ana", 7), ("G2", "ana", 31)]
SUTUN_TR = ["G1 kapak", "Kitap\u00e7\u0131k kapa\u011f\u0131", "G1 i\u00e7indekiler (k\u00fc\u00e7\u00fck sembol)",
            "Zarf etiketleri (12 sembol)", "G2 kupon c\u00fczdan\u0131"]
ETIKET_TR = {"A": "A: Altta yan yana", "B": "B: \u0130ki yanda", "C": "C: \u00dcstte", "D": "D: Sonsuzluk i\u015faretiyle",
             "0": "Mevcut (i\u015faretsiz)"}


def _uret(cift, d, maske):
    u1 = g1_v6.uret(cift, d, maske=maske, boylar=("Letter",))
    u2 = g2_v6.uret(cift, d, maske=maske, boylar=("Letter",))
    return {("G1",) + k: v for k, v in u1.items()} | {("G2",) + k: v for k, v in u2.items()}


def _baslik(yol):
    import pypdfium2 as pdfium
    d = pdfium.PdfDocument(yol)
    t = d.get_metadata_dict().get("Title", "")
    d.close()
    return t


def _sem_boy(kayit):
    """sayfa -> sembol yukseklikleri (in, sirali)."""
    out = defaultdict(list)
    for r in kayit:
        if r["tur"] == "sembol":
            out[r["sayfa"]].append(round((r["kutu"][3] - r["kutu"][1]) / 72, 2))
    return {p: sorted(v) for p, v in out.items()}


def duzen_kos(cift, duzen, kok, kapsam):
    a, b = cift.split("_")
    A, B = a.title(), b.title()
    d = os.path.join(kok, duzen)
    t0 = time.time()
    sayfalar = {t: set(v["tek"]) for t, v in kapsam.items()}
    if duzen != "0":
        IA.bagla(duzen, a, b, sayfalar)
    IA.CIZME = False
    u = _uret(cift, d, False)
    m = _uret(cift, d, True) if duzen != "0" else None
    ut = None
    if duzen != "0":
        IA.CIZME = True
        ut = _uret(cift, os.path.join(d, "_taban"), False)
        IA.CIZME = False
    O.sembol_ciz = AK.sembol_ciz
    S = dict(duzen=duzen, aciklama=IA.DUZENLER.get(duzen, "isaretsiz"), dosya={}, sayfa={})
    for k, v in u.items():
        ad = f"{k[0]}_{k[1]}"
        tek = sorted(sayfalar.get(_baslik(v["yol"]), ()))
        sboy = _sem_boy(v["kayit"])
        if duzen == "0":
            for p in tek:
                S["sayfa"][f"{ad}_s{p}"] = dict(sembol_in=sboy.get(p, []), PASS=True)
            S["dosya"][ad] = dict(tek_n=len(tek))
            continue
        kay = [r for r in v["kayit"] if r["sayfa"] in tek]
        buy = [r for r in v["kayit"] if r["tur"] == "sembol" and r.get("buyuk")]
        ref = max(buy, key=lambda r: (r["kutu"][2] - r["kutu"][0]) * (r["kutu"][3] - r["kutu"][1]))["sayfa"]
        j = K.j_kapisi(v["yol"], m[k]["yol"], [r for r in v["kayit"] if r["sayfa"] in set(tek) | {ref}], is_sayisi=4)
        kim = IA.kimlik_kapisi(v["yol"], kay, a, b)
        metin = K.sayfa_metinleri(v["yol"])
        k8 = K.k8([(f"s{p}", metin[p - 1]) for p in tek], A, B, kayit=kay)
        ce = K.cift_esleme(v["yol"], A, B, kayit=kay)
        S["dosya"][ad] = dict(tek_n=len(tek), j=dict(PASS=j["PASS"], oge=j["oge"], fail_n=j["fail_n"], olculemedi_n=j["olculemedi_n"],
                                                    en_kotu=j["en_kotu"], dagilim=j["dagilim"]),
                              kimlik=dict(PASS=kim["PASS"], n=kim["n"], hata_n=kim["hata_n"], adaylar=kim["adaylar"],
                                          en_dusuk_iou=kim["en_dusuk_iou"], en_yuksek_diger=kim["en_yuksek_diger"]),
                              K8=dict(PASS=k8["PASS"], bulgu=k8["bulgu"][:10]), cift=dict(PASS=ce["PASS"], hata=ce["hata"]))
        jf = defaultdict(list)
        for f in j["fail"] + j["olculemedi"]:
            jf[f["sayfa"]].append(f)
        kh = defaultdict(list)
        for h in kim["hata"] + [dict(sayfa=o["sayfa"]) for o in kim["olcum"] if not o["PASS"]]:
            kh[h["sayfa"]].append(h)
        for p in tek:
            kp = [r for r in kay if r["sayfa"] == p]
            isr = [r for r in kp if r["tur"] == "isaret"]
            yer_k = [(p, r["kutu"]) for r in kp if r["tur"] == "isaret" or r.get("sonsuz")]
            yer = IA.yer_kapisi(ut[k]["yol"], yer_k)
            k9 = K.k9(kp)
            sem_n = sum(1 for r in kp if r["tur"] == "sembol")
            jp = not jf.get(p) and not j["kayit_disi_px"].get(p) and p not in j["olculemedi_sayfa"]
            r = dict(sembol_in=sboy.get(p, []), isaret_n=len(isr), sembol_n=sem_n,
                     isaret_in=sorted({round(x["boy"] / 72, 2) for x in isr}),
                     j=jp, j_fail=[{x: f.get(x) for x in ("tur", "dP10", "dP50", "dP90", "golge", "parlama", "ince", "olculemedi")}
                                   for f in jf.get(p, [])][:4], kayit_disi_px=j["kayit_disi_px"].get(p, 0),
                     K9=k9["PASS"], kimlik=not kh.get(p), yer=yer["PASS"], yer_hata_n=yer["hata_n"], yer_en_kotu=yer["en_kotu"],
                     sayi=len(isr) == 2 * sem_n)
            r["PASS"] = all((r["j"], r["K9"], r["kimlik"], r["yer"], r["sayi"]))
            S["sayfa"][f"{ad}_s{p}"] = r
    for urun, dosya, p in TEMSILI:
        _png(u[(urun, dosya, "Letter")]["yol"], p, os.path.join(kok, "png", f"{duzen}_{urun}_{dosya}_s{p}.png"))
    sp = S["sayfa"].values()
    S["ozet"] = dict(sayfa=len(S["sayfa"]), PASS=sum(1 for x in sp if x["PASS"]),
                     dosya_kapilari=all(all(v.get(g, {}).get("PASS", True) for g in ("j", "kimlik", "K8", "cift"))
                                        for v in S["dosya"].values()))
    S["sure_sn"] = round(time.time() - t0, 1)
    return S


def _png(pdf, sayfa, hedef, dpi=150):
    import pypdfium2 as pdfium
    os.makedirs(os.path.dirname(hedef), exist_ok=True)
    d = pdfium.PdfDocument(pdf)
    d[sayfa - 1].render(scale=dpi / 72).to_pil().convert("RGB").save(hedef, optimize=True)
    d.close()


def durum(r):
    """Pano hucresi icin kisa Turkce kapi durumu."""
    if r["PASS"]:
        return "PASS", (20, 120, 60)
    k = [ad for ad in ("j", "K9", "kimlik", "yer", "sayi") if ad in r and not r[ad]]
    return "FAIL: " + ", ".join(k), (180, 30, 30)


def pano(kok, duzenler, hedef, sonuc):
    """Satir = duzen, sutun = temsili sayfa; Turkce etiket; hucre altinda kapi durumu; satir basinda kapsam ozeti."""
    from PIL import Image, ImageDraw, ImageFont
    h, pad, ust, sol, alt = 720, 24, 70, 330, 40
    hucre = [[Image.open(os.path.join(kok, "png", f"{d}_{u}_{f}_s{p}.png")) for u, f, p in TEMSILI] for d in duzenler]
    hucre = [[im.resize((round(im.width * h / im.height), h), Image.LANCZOS) for im in sat] for sat in hucre]
    w = sol + sum(i.width for i in hucre[0]) + pad * len(TEMSILI)
    P = Image.new("RGB", (w, ust + len(duzenler) * (h + pad + alt)), "white")
    dr = ImageDraw.Draw(P)
    fyol = os.path.join(O.onbellek_dizini(None), "fonts", "Montserrat-SemiBold.ttf")
    f1, f2 = ImageFont.truetype(fyol, 26), ImageFont.truetype(fyol, 20)
    x = sol
    for et, im in zip(SUTUN_TR, hucre[0]):
        dr.text((x, 24), et, fill=(30, 42, 74), font=f2)
        x += im.width + pad
    for i, (d, sat) in enumerate(zip(duzenler, hucre)):
        y = ust + i * (h + pad + alt)
        dr.text((20, y + 20), ETIKET_TR[d], fill=(30, 42, 74), font=f1)
        oz = sonuc[d]["ozet"]
        if d != "0":
            dr.text((20, y + 64), f"Kapsam: {oz['PASS']}/{oz['sayfa']} sayfa PASS", fill=(30, 42, 74), font=f2)
        x = sol
        for (u, f, p), im in zip(TEMSILI, sat):
            P.paste(im, (x, y))
            t, renk = durum(sonuc[d]["sayfa"].get(f"{u}_{f}_s{p}", dict(PASS=True)))
            dr.text((x, y + h + 6), t, fill=renk, font=f2)
            x += im.width + pad
    P.save(hedef, optimize=True)
    return hedef


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cift", nargs="?", default="PISCES_SCORPIO")
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--duzen", default="0ABCD")
    g = ap.parse_args()
    a, b = g.cift.split("_")
    t0 = time.time()
    os.makedirs(g.cikti, exist_ok=True)
    kapsam = IA.isaretli_sayfa_kapsami(lambda: _uret(g.cift, os.path.join(g.cikti, "_kapsam"), False), a, b)
    json.dump(kapsam, open(os.path.join(g.cikti, "KAPSAM.json"), "w"), indent=1, ensure_ascii=False, default=str)
    print("kapsam", {t: (len(v["tek"]), len(v["kismi"])) for t, v in kapsam.items()}, flush=True)
    sonuc = {}
    for i, d in enumerate(g.duzen):
        sonuc[d] = duzen_kos(g.cift, d, g.cikti, kapsam)
        oz = sonuc[d]["ozet"]
        print(f"[{i + 1}/{len(g.duzen)}] {d} {oz['PASS']}/{oz['sayfa']} sayfa PASS, dosya kapilari {oz['dosya_kapilari']}, "
              f"{sonuc[d]['sure_sn']} sn, gecen {time.time() - t0:.0f} sn", flush=True)
        json.dump(sonuc, open(os.path.join(g.cikti, "ISARET_KAPI.json"), "w"), indent=1, ensure_ascii=False, default=str)
    pano(g.cikti, list(g.duzen), os.path.join(g.cikti, "PANO_isaret_yerlesim.png"), sonuc)


if __name__ == "__main__":
    main()
