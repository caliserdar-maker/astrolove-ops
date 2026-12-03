#!/usr/bin/env python3
"""Pure White siparis_v2 duzeni (4 Ara 2026, Secenek A; Serdar "basla" Merkez uzerinden). Onayli PW uretimi (motor d2b414ee db_pw_uret.py,
9 Eki "DB/PW yeni altin", HALKA_DUZELT KAPALI) + onayli PW kapisi (kapi_db_pw.py) ciktisini siparis_v2'nin bekledigi duzene cevirir:
  KAYNAK (db_pw IS): siparis.json (db_pw raporu), PURE_WHITE/AstroLoveArt_<B1>_<B2>_Pure_White[_<OLCU>|_2000].jpg, KAPI_DBPW.json
  HEDEF (siparis_v2 /tmp/is): ayni adli teslim / ana kopya / _2000 KOPYASI, siparis.json (cift, isim1, isim2, tagline, olcu, renk_secim,
        isim_duzen, renk = PW renk olcumu, yol), KAPI.json (siparis_kapi bicimi: olcunun b/c/d/e/(f)/g/h/i + L leke + K kesik uc; PASS),
        KAPI_DBPW_N.json (N: golge / isima / kontrast notu, kapi DEGIL).
KAPI.json PASS = kapi_db_pw PURE_WHITE PASS VE olcunun PASS VE ust PASS (biri eksik / False ise False). Kapi esikleri DEGISMEZ (kapi_db_pw
AYNEN); bu betik yalniz yer ve ad degistirir, olcmez. Eksik dosya / uyusmayan cift / olcu / renk: cikis 1 ve KAPI.json PASS false yazilir.
Kullanim: pw_duzenle.py DBPW_IS HEDEF CIFT OLCU RENK"""
import json
import shutil
import sys
from pathlib import Path

RENKLER = ("PURE_WHITE",)                                              # bu duzen yalniz PW (DB siparis_v2'de yok)


def oku(p):
    """JSON oku; yok / bozuk / sozluk degil -> {} (cokme yok: KAPI.json yine PASS false yazilir)."""
    try:
        d = json.load(open(p, encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def rn(renk):
    return "_".join(w.capitalize() for w in renk.split("_"))


def main(a):
    src, hedef, cift, olcu, renk = Path(a[0]), Path(a[1]), a[2].upper(), a[3], a[4].upper()
    hedef.mkdir(parents=True, exist_ok=True)
    hata = []
    if renk not in RENKLER:
        hata.append(f"renk {renk} bu duzende yok")
    s = oku(src / "siparis.json")
    if not s:
        hata.append("db_pw siparis.json yok")
    if s and s.get("cift") != cift:
        hata.append("cift uyusmuyor")
    if s and s.get("siparis_olcu") != olcu:
        hata.append("olcu uyusmuyor")
    ro = (s.get("renk") or {}).get(renk) if s else None
    if s and not isinstance(ro, dict):
        hata.append("renk olcumu yok")
    b1, b2 = cift.split("_")
    kok = f"AstroLoveArt_{b1.capitalize()}_{b2.capitalize()}_{rn(renk)}"
    dosyalar = {f"{kok}_{olcu}.jpg": "teslim", f"{kok}.jpg": "ana", f"{kok}_2000.jpg": "onizleme_2000"}
    for ad in dosyalar:
        p = src / renk / ad
        if p.is_file():
            shutil.copy2(p, hedef / ad)
        else:
            hata.append(f"{dosyalar[ad]} dosyasi yok")
    k_ = oku(src / "KAPI_DBPW.json")
    kr = k_.get(renk) if isinstance(k_.get(renk), dict) else {}
    ko = kr.get(olcu) if isinstance(kr.get(olcu), dict) else {}
    if not ko:
        hata.append("kapi_db_pw olcu sonucu yok")
    kapi = {a_: v for a_, v in ko.items() if isinstance(v, dict)}       # b, c, d, e, (f), g, h, i: siparis_kapi AYNEN
    for a_ in ("L", "K"):
        kapi[a_] = kr.get(a_) if isinstance(kr.get(a_), dict) else dict(PASS=False, hata=f"{a_} sonucu yok")
    kapi["PASS"] = bool(not hata and k_.get("PASS") is True and kr.get("PASS") is True and ko.get("PASS") is True
                        and all(v.get("PASS") is True for v in kapi.values() if isinstance(v, dict)))
    kapi["yol"] = "db_pw_uret + kapi_db_pw (d2b414ee, HALKA_DUZELT kapali)"
    if hata:
        kapi["hata"] = hata
    json.dump(kapi, open(hedef / "KAPI.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(kr.get("N") or {}, open(hedef / "KAPI_DBPW_N.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if s:
        sp = dict(cift=cift, isim1=s.get("isim1"), isim2=s.get("isim2"), tagline=s.get("tagline"), katman=s.get("katman"), olcu=olcu,
                  renk_secim=renk, isim_duzen="", amp=s.get("amp"), renk=ro, plaka=s.get("plaka"), yol="db_pw_uret", sure_sn=s.get("sure_sn"))
        json.dump(sp, open(hedef / "siparis.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("PW_DUZEN", json.dumps(dict(PASS=kapi["PASS"], hata=hata, kapilar={a_: v.get("PASS") for a_, v in kapi.items() if isinstance(v, dict)})))
    return 0 if kapi["PASS"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
