#!/usr/bin/env python3
"""Magaza kapagi araci (magaza_kapak.py) ya da elle degisen kapaklarin yeni numarasini, metin aracinin okudugu YEREL durum kayitlarina ekler (gorsel no -> dosya ozeti). Etsy istegi yok, Drive'a yazmaz.
Ilan kapisi kapagin yazisini bu ozetle bulur; eklenmeyen kapak "yazisi okunmamis gorsel" diye DURUR, yani eksik kayit hicbir sey gecirmez.
Kullanim: kapak_kayit_ekle.py --durum _work/DURUM [--kayit KAYIT.json] [--elle ELLE.json]      ELLE.json: {ilan: {"no": gorsel no, "sha256": onayli kapak dosyasinin ozeti}}, kapak canlida goruldukten sonra hazirlanir"""
import argparse
import json
import re
from pathlib import Path


def dur(m):
    raise SystemExit(f"DUR: {m}")


def topla(kayit, elle):
    """-> {ilan: (gorsel no, ozet)}. Yarim kalan yukleme ("suren") alinmaz; geri alinan kapagin "yeni"si yoktur ve numarasi yenidir: eklenmez, ilan kapida durur (ELLE.json ister)."""
    Y = {i: (k["yeni"]["no"], k["yeni"]["sha256"]) for i, k in (kayit.get("ilan") or {}).items() if k.get("yeni") and not k.get("suren")}
    for i, k in elle.items():
        x = (k["no"], k["sha256"])
        if i in Y and Y[i] != x and Y[i][0] == x[0]:
            dur(f"{i}: ayni gorsel iki kayitta baska dosya")
        Y[i] = x                                         # elle degisen kapak aracin yazdigindan sonradir
    kotu = [i for i, (n, s) in Y.items() if not re.fullmatch(r"\d{6,}", i) or not isinstance(n, int) or not re.fullmatch(r"[0-9a-f]{64}", str(s))]
    return dur(f"bozuk kapak kaydi: {kotu[:5]}") if kotu else Y


def ekle(klasor, Y):
    """Yalniz var olan kayda ekler (kaydi olmayan ilan zaten kapida durur)."""
    n = 0
    for f in sorted(Path(klasor).rglob("*.json")):
        if f.stem not in Y:
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        no, ozet = Y[f.stem]
        if d.setdefault("bizim", {}).get(str(no), ozet) != ozet:
            dur(f"{f.stem}: {no} numarali gorsel kayitta baska dosya")
        d["bizim"][str(no)] = ozet
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        n += 1
    return n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--durum", required=True)
    ap.add_argument("--kayit", default="")
    ap.add_argument("--elle", default="")
    a = ap.parse_args(argv)
    K, L = (json.loads(Path(y).read_text(encoding="utf-8")) if y and Path(y).is_file() else {} for y in (a.kayit, a.elle))
    Y = topla(K, L)
    print(f"yeni kapak kaydi {len(Y)}, durum kaydina eklenen {ekle(a.durum, Y)}")


if __name__ == "__main__":
    main()
