#!/usr/bin/env python3
"""Dijital urun listesi (dijital_urunler.json) ve sirali yayinin secim kapisi. Etsy'ye baglanmaz, sir kullanmaz; yalniz depodaki planlari okur.
  tur <urun>                        : "ozel" (siparise ozel, ilanda dosya yok) ya da "anlik"; listede yoksa DUR
  goster --urunler a,b --ilk c      : Serdar'in onayindan ONCE: hangi urunler yayinlanacak (ad, baslik, fiyat, Serdar'in sozu); biri hazir degilse DUR
Yeni urun: dijital_urunler.json'a bir satir + dijital_<urun>.json + magaza_bolumleri.json."""
import argparse
import json
import os
import re
import sys
from pathlib import Path

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))
AZAMI = 4                                              # tek onayla en cok (Serdar 31 Ara 2026 16:33 "evet"); gunun ilk urunu ayri kosudur (dijital-ilan)


def dur(m):
    raise SystemExit("DUR: " + m)


def liste_oku(yol=BURASI / "dijital_urunler.json"):
    u = json.loads(Path(yol).read_text(encoding="utf-8")).get("urunler")
    if not isinstance(u, list) or not u or any(not isinstance(x, str) or not re.fullmatch(r"[a-z]+", x) for x in u) or len(set(u)) != len(u):
        dur("dijital_urunler.json: urun adlari kucuk harf ve tekil olmali")
    return tuple(u)


URUNLER = liste_oku()


def tur(urun):
    if urun not in URUNLER:
        dur(f"urun listede yok: {urun!r} (dijital_urunler.json)")
    return "ozel" if "sorular" in json.loads((BURASI / f"dijital_{urun}.json").read_text(encoding="utf-8")) else "anlik"


def secim(urunler, ilk):
    """Sirali yayinin girdisi: "a,b,c,d" (2-4 tekil urun, bosluksuz) ve bugun ayri kosuyla yayinlanan ilk urun -> [urun]"""
    if not re.fullmatch(r"[a-z]+(,[a-z]+)*", urunler or ""):
        dur(f"urunler virgullu ve bosluksuz yazilir (a,b,c): {urunler!r}")
    u = urunler.split(",")
    if not 2 <= len(u) <= AZAMI or len(set(u)) != len(u):
        dur(f"tek onayla 2-{AZAMI} farkli urun yayinlanir, gelen {len(u)}; tek urun dijital-ilan ile cikar")
    yok = [x for x in (*u, ilk) if x not in URUNLER]
    if yok or ilk in u:
        dur(f"listede olmayan urun: {yok}" if yok else f"ilk urun ({ilk}) ayri kosuyla yayinlanmis olmali, listede olamaz")
    return u


def plan_hazir(urun):
    """Depodaki yayin plani tamam mi: Serdar'in bu urune kayitli yayin sozu, bos eksik listesi, gecerli plan, indirme cumlesi, temiz metin -> yayindaki plan. Yayin kosusu ayni kapilardan yine gecer."""
    from dijital_ilan_ac import INDIRME, E, onay_gecerli, plan_kur, yeni_liste
    y = yeni_liste(urun)
    if y is None or not onay_gecerli(y.get("yayin")):
        dur(f"{urun}: Serdar'in yayin sozu yok ya da eksikler bitmedi: {(y or {}).get('yayin')}")
    P = plan_kur(urun, y)
    if INDIRME not in P["aciklama"]:
        dur(f"{urun}: aciklamada ortak indirme cumlesi birebir yok")
    if E.metin_yasak_kapisi("POST", "/shops/0/listings", data=dict(title=P["baslik"], description=P["aciklama"], tags=",".join(P["etiketler"]), alt_text=" ".join(g["alt"] for g in P["gorseller"]), question_text=P.get("sorular", [])), mod="ENGEL"):
        dur(f"{urun}: metinde yasak ya da baglamli ifade var")
    return P


def goster(urunler, ilk):
    u, s = secim(urunler, ilk), []
    for i, x in enumerate(u, 1):
        P = plan_hazir(x)
        s.append(f"| {i} | {x} | {P['baslik'].replace('|', '/')} | {P['fiyat']} USD | {P['yayin']['onay'].replace('|', '/')} |")
    return "\n".join([f"## Bu onayla YAYINLANACAK {len(u)} ürün (sırayla; ilk hatada kalanlar başlamaz)", "", "| Sıra | Ürün | Başlık | Liste fiyatı | Serdar'ın kayıtlı sözü |", "|---|---|---|---|---|", *s, "",
                      f"Bugün ayrı onayla yayınlanan ilk ürün: {ilk}. Listede olmayan hiçbir ilana dokunulmaz.", ""])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = ap.add_subparsers(dest="is_", required=True)
    alt.add_parser("tur").add_argument("urun")
    g = alt.add_parser("goster")
    g.add_argument("--urunler", required=True)
    g.add_argument("--ilk", required=True)
    a = ap.parse_args(argv)
    if a.is_ == "tur":
        print(tur(a.urun))
        return 0
    m = goster(a.urunler, a.ilk)
    print(m)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(m)
    return 0


if __name__ == "__main__":
    sys.exit(main())
