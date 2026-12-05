#!/usr/bin/env python3
"""rastgele_test_sec testi (5 Ara 2026, Siparis-Test-Kosusu D). AG YOK (socket kapali; betik ag kullanmaz). Bilinen PASS: 2000 secimin hepsinde
sahte_kisisel sahte_ornek_girdi.sahte_kisisel_oku'dan gecer, No Names'te isim / mesaj bos ve sahte_kisisel komutta yok, olcu kesit_olcum.olcu_oku
ile ayni, yol siniflamasi siparis_v2_on_denetim.renk_format_izinli ile tutarli, secim Etsy uclusu (veri) icinde. Kapsam: 2000 secimde 5 renk,
3 format, 14 boy ve 3 yolun hepsi en az bir kez (rastgele, olasilik hesabi: her renk p=0.2 -> kacirma olasiligi ~1e-193).
Bilinen FAIL: yol fonksiyonu bozulunca (mutasyon) tutarlilik FAIL verir.
Kullanim: python3 scripts/siparis_onizle/test_rastgele_test_sec.py"""
import base64
import json
import socket
import sys
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
B = Path(__file__).resolve().parent
KOK = B.parents[1]
sys.path.insert(0, str(B))
import rastgele_test_sec as R  # noqa: E402
import sahte_ornek_girdi as S  # noqa: E402
from kesit_olcum import olcu_oku  # noqa: E402
from siparis_v2_on_denetim import renk_format_izinli  # noqa: E402

SONUC = []


def t(ad, kosul, ek=""):
    SONUC.append((ad, bool(kosul), ek))


def tutarli(s):
    return (s["yol"] == "Y1") == renk_format_izinli(s["renk"], s["format"])


def main():
    uclu = {tuple(x) for x in json.loads((KOK / "data/pod/etsy_varyasyon_adlari.json").read_text(encoding="utf-8"))["aileler"]["poster"]["uclu"]}
    sec = [R.sec(KOK) for _ in range(2000)]
    for s in sec:
        s["komutlar"] = R.komutlar(s, "01")
    hata = []
    for s in sec:
        if (s["format"], s["color"], s["size"]) not in uclu or olcu_oku(s["size"]) != s["olcu"] or not tutarli(s):
            hata.append(("uclu/olcu/yol", s))
        if s["format"] == S.NONAME_FMT:
            if s["isim1"] or s["isim2"] or s["mesaj"] or "sahte_kisisel" in s["komutlar"][0]:
                hata.append(("noname", s))
        else:
            sk = s["komutlar"][0].split("inputs[sahte_kisisel]=")[1].rstrip("'")
            d, h = S.sahte_kisisel_oku(sk)
            if d != (s["isim1"], s["isim2"], s["mesaj"]):
                hata.append(("sk " + h, s))
        if (len(s["komutlar"]) == 2) != (s["yol"] != "Y1"):
            hata.append(("komut sayisi", s))
        if s["yol"] != "Y1":
            k = s["komutlar"][1]
            mb = k.split("inputs[mesaj_b64]=")[1].split("'")[0]
            bek = R.NONAME_MESAJ if s["format"] == S.NONAME_FMT else s["mesaj"]
            if base64.b64decode(mb).decode() != bek or "inputs[receipt]=9000000001'" not in k:
                hata.append(("giris komutu", s))
    t("PASS 2000 secim: Etsy uclusu icinde, olcu, yol tutarli, sahte_kisisel gecerli, No Names bos, komutlar", not hata, str(hata[:2])[:400])
    for alan, bek in (("renk", 5), ("format", 3), ("olcu", 14), ("yol", 3)):
        n = len({s[alan] for s in sec})
        t(f"kapsam: {alan} {n} / {bek} farkli deger", n == bek, str(n))
    t("kapsam: 78 ciftten en az 70'i (2000 secim)", len({s["cift"] for s in sec}) >= 70, str(len({s["cift"] for s in sec})))
    t("isim uzunluklari 1..11, mesaj 1..35 araliginda ve uclar goruldu",
      {len(s["isim1"]) for s in sec if s["isim1"]} == set(range(1, 12)) and min(len(s["mesaj"]) for s in sec if s["mesaj"]) == 1
      and max(len(s["mesaj"]) for s in sec) == 35)
    eski = R.yol
    R.yol = lambda renk, fmt: "Y1"                                     # mutasyon: her secim Y1 sayilir
    m = [R.sec(KOK) for _ in range(300)]
    R.yol = eski
    t("FAIL (mutasyon): yol hep Y1 -> tutarlilik bozulur (test duyarli)", any(not tutarli(s) for s in m))
    for ad, ok, ek in SONUC:
        print(("PASS " if ok else "FAIL ") + ad + ("" if ok else f"  [{ek}]"))
    gec = sum(1 for _, ok, _ in SONUC if ok)
    print(f"SONUC: {gec}/{len(SONUC)} PASS")
    return 0 if gec == len(SONUC) else 1


if __name__ == "__main__":
    sys.exit(main())
