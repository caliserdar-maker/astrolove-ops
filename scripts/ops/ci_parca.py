#!/usr/bin/env python3
"""CI parcalama yardimcisi (6 Ara 2026, KARARLAR_20261206_123: testleri hizlandir, hicbir test eksilmez).
Mutasyon / kusur listesi N parcaya bolunur: parca i, j % N == i olan ogeleri kosar. CI_PARCA="i/N" (yoksa 0/1 = hepsi).
Her parca CI_PARCA_DOSYA (varsa) yoluna {grup, i, n, toplam, idx, sonuc_n, sonuc_ok} yazar; kapsam kontrolu (parca_kapsam) tum
parcalarin birlestirilince listeyi TAM kapsadigini ve test sayisinin beklenenle ayni oldugunu dogrular (eksik / fazla / cift = FAIL).
Kullanim (test icinden): i, n = ci_parca.oku(); for j, oge in ci_parca.sec(LISTE): ...; ci_parca.yaz(grup, len(LISTE), idx, SONUC)"""
import json
import os
import sys


def oku(ortam=None):
    v = (ortam if ortam is not None else os.environ.get("CI_PARCA", "")) or "0/1"
    i, n = (int(x) for x in v.split("/"))
    if not (n >= 1 and 0 <= i < n):
        raise SystemExit(f"CI_PARCA gecersiz: {v}")
    return i, n


def sec(liste, ortam=None):
    """[(j, oge)]: bu parcanin ogeleri; j listedeki ilk sira."""
    i, n = oku(ortam)
    return [(j, o) for j, o in enumerate(liste) if j % n == i]


def yaz(grup, toplam, idx, sonuc, ortam=None, dosya=None):
    i, n = oku(ortam)
    yol = dosya if dosya is not None else os.environ.get("CI_PARCA_DOSYA")
    kayit = dict(grup=grup, i=i, n=n, toplam=toplam, idx=list(idx), sonuc_n=len(sonuc), sonuc_ok=sum(1 for s in sonuc if s))
    if yol:
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(kayit, f)
    return kayit


def parca_kapsam(kayitlar, beklenen_sonuc_n, grup):
    """kayitlar: yaz() ciktilari (tum parcalar). Hata listesi doner (bos = tam)."""
    h = []
    k = [x for x in kayitlar if x.get("grup") == grup]
    if not k:
        return [f"{grup}: kayit yok"]
    n = {x["n"] for x in k}
    tum = {x["toplam"] for x in k}
    if len(n) != 1 or len(tum) != 1:
        return [f"{grup}: parcalar tutarsiz n={sorted(n)} toplam={sorted(tum)}"]
    n, tum = n.pop(), tum.pop()
    if sorted(x["i"] for x in k) != list(range(n)):
        h.append(f"{grup}: parca eksik ya da cift: {sorted(x['i'] for x in k)} (beklenen 0..{n - 1})")
    idx = sorted(j for x in k for j in x["idx"])
    if idx != list(range(tum)):
        h.append(f"{grup}: kapsanan oge {len(idx)}/{tum} (eksik ya da cift)")
    sn, ok = sum(x["sonuc_n"] for x in k), sum(x["sonuc_ok"] for x in k)
    if beklenen_sonuc_n is not None and sn != beklenen_sonuc_n:
        h.append(f"{grup}: toplam test {sn} != beklenen {beklenen_sonuc_n}")
    if ok != sn:
        h.append(f"{grup}: FAIL var ({ok}/{sn})")
    return h


def main(argv):
    """ci_parca.py KLASOR GRUP [BEKLENEN_SONUC_N] -> klasordeki *.json kayitlarini denetler (cikis 1 = FAIL). Sayi yoksa yalniz kapsam."""
    klasor, grup = argv[1], argv[2]
    bek = int(argv[3]) if len(argv) > 3 else None
    kay = []
    for kok, _, dl in os.walk(klasor):
        for d in dl:
            if d.endswith(".json"):
                kay.append(json.load(open(os.path.join(kok, d), encoding="utf-8")))
    h = parca_kapsam(kay, bek, grup)
    for x in h:
        print("FAIL " + x)
    print(f"{grup}: {len(kay)} kayit, {'FAIL' if h else 'PASS'}")
    return 1 if h else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
