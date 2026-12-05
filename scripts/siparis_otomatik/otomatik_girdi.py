#!/usr/bin/env python3
"""Siparis otomasyonu GIRDI + YONLENDIRME (5 Ara 2026; KARARLAR_20261205_51/52/69/71). DEGER BASMAZ: once ::add-mask::, sonra yalniz
True/False, alan adi ve sebep.

Iki kaynak TEK hatta birlesir (KARARLAR_52: test ve gercek siparis tek hat):
  degisken  DEGISKEN_JSON RECEIPT KISISEL_OUT
      Serdar'in degiskenleri (cift, isim1, isim2, mesaj_b64, renk, olcu, teslim) -> Etsy okumasiyla AYNI bicimde KISISEL.json
      (siparis_kisisel.py ozet() semasi: receipt_id, kalemler[listing_id, sku, adet, varyasyon[ad, deger]], + kaynak="degisken").
      Ilan no data/pod/pod78_ids.csv'den (cift). Format: teslim baski -> "Printed, Your Names", dijital -> "Digital, Your Names"
      (KARARLAR_71: format sorulmaz, varsayilan baski).
  karar     KISISEL_JSON RECEIPT KARAR_OUT ISTEK_OUT
      KISISEL.json (Etsy ya da degisken) -> cift (ilan no'dan), renk (Color), olcu (Size), Format, teslim; yol_sec ile uretim yolu;
      sonra GERCEK Etsy girdi kapisi siparis_v2_girdi.main (tum kurallari: kalem 1, adet 1, isim alanlari ciftin burclari, isimler
      dolu, mesaj dolu / <= 35 / tek satir, renk / olcu / format ayni, bilinmeyen alan yok, ilan cifti, No Names kurallari) --adet-zorunlu
      ile kosar. Tek fark: siparis_v2_girdi'nin renk listesi (MB, PW) ve PW-yalniz-baski kurali bu cagrida 5 renge acilir, cunku renk
      + teslim -> yol karari ortak.yol_sec'te (siparis-giris yolunun onayli renkleri) verilir; siparis_v2 yolundaki kosu ayni kapiyi
      KENDI kisitli listesiyle bir kez daha kosar (savunma derinligi). Kapi esikleri DEGISMEZ.
      Belirsiz / eksik / kural disi -> cikis 2, KARAR_OUT {"belirsiz": true, "sebep": [...]} (deger yok): URETILMEZ, "Serdar degisken
      yazsin" kaydi is akisinda yazilir. Cikis 0 = KARAR_OUT {yol, cift, renk, olcu, fmt, teslim, no_names} + ISTEK_OUT (kisisel; yalniz
      runner'da, umask 077).
"""
import base64
import binascii
import json
import os
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "siparis_onizle"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import siparis_v2_girdi as G  # noqa: E402   (gercek kapi; tek kaynak)
from kesit_olcum import isim_alanlari, olcu_oku  # noqa: E402
from siparis_v2_on_denetim import BASKI, DIJITAL, FORMATLAR, NONAME_FMT  # noqa: E402
from ortak import OLCULER, RENKLER, maske, yol_sec  # noqa: E402

CIFT_RE = re.compile(r"[A-Z]+_[A-Z]+")
FMT_TESLIM = {"baski": "Printed, Your Names", "dijital": "Digital, Your Names"}   # 5 Ara canli Etsy adlari (KARARLAR_68)
STANDART = ("Format", "Color", "Primary color", "Size")


def renk_etsy(renk):
    return renk.replace("_", " ").title()                      # MIDNIGHT_BLUE -> Midnight Blue (renk_ayni: upper + '_' ile geri doner)


def olcu_etsy(olcu):
    return olcu if olcu.startswith("A") else f"{olcu} in"


def ilan_bul(cift):
    import csv
    for r in csv.DictReader(open(G.ILANLAR, encoding="utf-8")):
        if r["cift"].strip().upper() == cift:
            return str(r["listing_id"]).strip()
    return ""


def degisken(dj, receipt, cikti):
    d = json.loads(Path(dj).read_text(encoding="utf-8"))
    ham = {k: str(d.get(k) or "") for k in ("cift", "isim1", "isim2", "mesaj_b64", "renk", "olcu", "teslim")}
    try:
        mesaj = base64.b64decode(ham["mesaj_b64"], validate=True).decode("utf-8") if ham["mesaj_b64"] else ""
    except (binascii.Error, UnicodeDecodeError, ValueError):
        mesaj, ham["_b64_hata"] = "", "1"
    for t in G.maskeler([ham["isim1"], ham["isim2"], mesaj]) + ([ham["mesaj_b64"]] if ham["mesaj_b64"] else []):   # ONCE maske
        print(maske(t))
    sebep = []
    if ham.get("_b64_hata"):
        sebep.append("mesaj_b64 gecerli UTF-8 base64 degil")
    cift = ham["cift"].upper()
    if not CIFT_RE.fullmatch(cift):
        sebep.append("cift BURC_BURC olmali")
    b = sorted(cift.split("_")) if CIFT_RE.fullmatch(cift) else ["", ""]
    if CIFT_RE.fullmatch(cift) and cift != "_".join(b):
        sebep.append("cift alfabetik sirada olmali (isim1 = ilk burc, solda)")
    teslim = ham["teslim"] or "baski"                          # KARARLAR_71: varsayilan baski kalitesi
    if teslim not in FMT_TESLIM:
        sebep.append("teslim baski | dijital")
    if ham["renk"] not in RENKLER:
        sebep.append("renk " + " | ".join(RENKLER))
    if ham["olcu"] not in OLCULER:
        sebep.append("olcu " + " | ".join(OLCULER))
    lid = ilan_bul(cift) if not sebep else ""
    if not sebep and not lid:
        sebep.append("cift pod78_ids.csv'de yok")
    if sebep:
        print("DEGISKEN", json.dumps({"PASS": False, "sebep": sebep}, ensure_ascii=False))
        return 2
    a1, a2 = isim_alanlari(b[0], b[1])
    var = [{"ad": "Format", "deger": FMT_TESLIM[teslim]}, {"ad": "Color", "deger": renk_etsy(ham["renk"])},
           {"ad": "Size", "deger": olcu_etsy(ham["olcu"])}, {"ad": a1, "deger": ham["isim1"]}, {"ad": a2, "deger": ham["isim2"]},
           {"ad": "Your message", "deger": mesaj}]
    o = {"receipt_id": int(receipt), "kaynak": "degisken", "kalemler": [{"listing_id": int(lid), "sku": None, "adet": 1, "varyasyon": var}]}
    old = os.umask(0o077)
    try:
        Path(cikti).write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")
    finally:
        os.umask(old)
    print("DEGISKEN", json.dumps({"PASS": True, "teslim": teslim, "format": FMT_TESLIM[teslim]}))
    return 0


def _belirsiz(cikti, sebep):
    Path(cikti).write_text(json.dumps({"belirsiz": True, "sebep": sebep}, ensure_ascii=False), encoding="utf-8")
    print("KARAR", json.dumps({"belirsiz": True, "sebep": sebep}, ensure_ascii=False))
    return 2


def karar(kj, receipt, cikti, istek):
    k = json.loads(Path(kj).read_text(encoding="utf-8"))
    kal = k.get("kalemler") or []
    for x in kal:                                              # ONCE maske: standart disi her varyasyon degeri (isim, mesaj, bilinmeyen)
        for v in x.get("varyasyon") or []:
            if v.get("ad") not in STANDART and v.get("deger"):
                for t in G.maskeler([str(v["deger"])]):
                    print(maske(t))
    if str(receipt) and str(k.get("receipt_id")) != str(receipt):
        return _belirsiz(cikti, ["KISISEL receipt_id girdiyle ayni degil"])
    if len(kal) != 1:
        return _belirsiz(cikti, ["kalem sayisi 1 degil (cok kalemli siparis: Serdar degisken yazsin)"])
    v = {x.get("ad"): (x.get("deger") or "") for x in kal[0].get("varyasyon") or []}
    sebep = []
    cift = G.ilan_cifti(kal[0].get("listing_id"))
    if not cift:
        sebep.append("ilan poster78 ilani degil (pod78_ids.csv)")
    renk = v.get("Color", "").strip().upper().replace(" ", "_")
    if renk not in RENKLER:
        sebep.append("Color okunamadi / bilinmeyen renk")
    olcu = olcu_oku(v.get("Size", ""))
    if olcu not in OLCULER:
        sebep.append("Size okunamadi / desteklenmeyen olcu")
    fmt = v.get("Format", "")
    if fmt not in FORMATLAR:
        sebep.append("Format bilinmiyor")
    teslim = "baski" if fmt in BASKI else ("dijital" if fmt in DIJITAL else "")
    if sebep:
        return _belirsiz(cikti, sebep)
    yol, ys = yol_sec(renk, teslim, no_names=fmt == NONAME_FMT)
    if ys:
        return _belirsiz(cikti, [ys])
    G.RENKLER = RENKLER                                         # yol karari yol_sec'te (bkz. ust aciklama); diger tum kurallar aynen
    G.renk_format_izinli = lambda r, f: r in RENKLER
    rc = G.main([kj, cift, olcu, renk, fmt, istek, "--adet-zorunlu"])
    if rc != 0 or not Path(istek).is_file():
        return _belirsiz(cikti, ["Etsy girdi kapisi FAIL (siparis_v2_girdi; GIRDI satirindaki false alanlar)"])
    d = dict(yol=yol, cift=cift, renk=renk, olcu=olcu, fmt=fmt, teslim=teslim, no_names=fmt == NONAME_FMT, kaynak=k.get("kaynak", "etsy"))
    Path(cikti).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print("KARAR", json.dumps(d, ensure_ascii=False))
    return 0


def main(a):
    os.umask(0o077)
    if a[:1] == ["degisken"] and len(a) == 4:
        return degisken(*a[1:])
    if a[:1] == ["karar"] and len(a) == 5:
        return karar(*a[1:])
    print("kullanim: otomatik_girdi.py degisken DEGISKEN_JSON RECEIPT KISISEL_OUT | karar KISISEL_JSON RECEIPT KARAR_OUT ISTEK_OUT")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
