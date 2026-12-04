#!/usr/bin/env python3
"""O2 (4 Ara 2026) test (a): data/pod/sahte_senaryo.json'daki HER senaryo GERCEK sahte_ornek_girdi.main ile kurulur ve GERCEK
siparis_v2_girdi.main'den gecer; GIRDI sonucu (PASS / FAIL) ve False olan alanlarin TAM kumesi katalogla ayni olmali. Bilinen PASS (S00, C01-C03,
C06-C10, C13, C15, N00) ve bilinen FAIL (C04, C05, C11, C14, G*) ayni testte. Ayrica: kapsam (Matris C maddeleri, K2 girdi turleri her biri
en az 3 ornek), geriye uyum (SENARYO yok -> TESTA / TESTB, eski cikti ile bayt bayt ayni), bilinmeyen kimlik / kosul tutmazsa cikis 1,
C12 adet (O3 --adet-zorunlu varsa FAIL adet_1; yoksa bugunku sessiz PASS raporlanir). Ag kapali.
Kullanim: python3 scripts/siparis_onizle/test_sahte_senaryo.py -> SONUC n/n PASS (cikis 1 = FAIL)"""
import contextlib
import io
import json
import os
import socket
import urllib.request
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


# TEST AGI (CLAUDE.md:124; emsal scripts/ops/test_workflows.py:15-35): ad yamalari + denetim kancasi (AF_UNIX haric)
socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
socket.socket.sendto = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok
urllib.request.urlopen = _ag_yok


def _ag_kanca(olay, arg):
    if olay in ("socket.connect", "socket.sendto", "socket.sendmsg"):
        if getattr(arg[0], "family", None) == getattr(socket, "AF_UNIX", -1):
            return
        raise AssertionError("gercek ag acilmaya calisildi: " + olay)
    if olay in ("socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr", "socket.getnameinfo"):
        raise AssertionError("gercek ag acilmaya calisildi: " + olay)


sys.addaudithook(_ag_kanca)

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "siparis_onizle"))
import sahte_ornek_girdi as G  # noqa: E402
import siparis_v2_girdi as V  # noqa: E402

KAT = json.loads((KOK / "data" / "pod" / "sahte_senaryo.json").read_text(encoding="utf-8"))["senaryolar"]
SONUC = []
D = Path(tempfile.mkdtemp(prefix="o2sen_"))


def kontrol(ad, kosul, ayrinti=""):
    SONUC.append(bool(kosul))
    print(("PASS " if kosul else "FAIL ") + ad + ("" if kosul else f"  [{ayrinti}]"))


def cift_sec(s):
    k = s.get("kosul") or {}
    return "LEO_LEO" if k.get("ayni_burc") else ("LEO_CANCER" if k.get("cift_sirasi") == "ters" else "CANCER_LEO")


def uret(kimlik, cift, fmt, renk="MIDNIGHT_BLUE", olcu="11x14"):
    kis = D / f"{kimlik or 'yok'}_{cift}.json"; e = io.StringIO()
    with contextlib.redirect_stderr(e), contextlib.redirect_stdout(io.StringIO()):
        r = G.main([cift, olcu, renk, fmt, str(kis)], senaryo=kimlik)
    return r, kis, e.getvalue()


def girdi(kis, cift, fmt, renk="MIDNIGHT_BLUE", olcu="11x14", ek=()):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        rv = V.main([str(kis), cift, olcu, renk, fmt, str(D / "istek.json"), *ek])
    g = json.loads([s for s in o.getvalue().splitlines() if s.startswith("GIRDI ")][-1][6:])
    return rv, g, o.getvalue()


# 1) her senaryo: gercek uretec + gercek girdi kapisi
# O3 C (main d85d7a48, siparis_v2_girdi.py adet_bir): adet varsa ve 1 degilse bayraksiz da FAIL; sahte modda is akisi bayrak VERMEZ
# (siparis-yardimci.yml main:262). O3 kodu yoksa C12 bugunku sessiz PASS olarak raporlanir.
adet_destek = "def adet_bir" in (KOK / "scripts" / "siparis_onizle" / "siparis_v2_girdi.py").read_text(encoding="utf-8")
for k, s0 in KAT.items():
    s = G.senaryo_oku(k); cift = cift_sec(s); fmt = (s.get("kosul") or {}).get("format", "Personalized Print")
    r, kis, err = uret(k, cift, fmt)
    if r != 0:
        kontrol(f"{k}: uretec cikis 0", False, err.strip()[-200:]); continue
    ek = ()                                                             # sahte mod: bayraksiz (main:262 ile ayni)
    rv, g, out = girdi(kis, cift, fmt, ek=ek)
    yanlis = sorted(a for a, v in g.items() if a != "PASS" and v is False)
    bek = s["beklenen"]
    if s.get("durum") == "bekleniyor_O3" and not adet_destek:
        kontrol(f"{k}: bugun {s.get('bugun', '')[:60]} (O3 bekleniyor)", g["PASS"] is True and rv == 0, f"{yanlis}")
        print(f"BILGI {k}: adet kapisi yok (O3 C Merge'unden sonra bayraksiz FAIL adet_1 beklenir)")
        continue
    bek_yanlis = sorted(bek.get("yanlis_alanlar_o3", bek.get("yanlis_alanlar", [])) if adet_destek else bek.get("yanlis_alanlar", []))
    kontrol(f"{k} ({cift}, {fmt}): girdi {bek['girdi']} {bek_yanlis or ''}{' (O3)' if adet_destek else ''}",
            (g["PASS"] is (bek["girdi"] == "PASS")) and (rv == 0) == (bek["girdi"] == "PASS") and yanlis == bek_yanlis,
            f"PASS {g['PASS']} rv {rv} yanlis {yanlis}")
    if bek["girdi"] == "PASS":                                         # uretim istegi senaryonun isim / mesajini tasir (degerler yazilmaz)
        ist = json.loads((D / "istek.json").read_text())
        beklenen_i1 = s.get("isim1", "TESTA") if fmt != G.NONAME_FMT else cift.split("_")[0]
        kontrol(f"{k}: uretim istegi isim1 senaryodan", ist["isim1"] == (beklenen_i1.strip() if fmt != G.NONAME_FMT else sorted(cift.split("_"))[0]),
                "isim1 farkli")
    sizinti = [v for v in (s.get("isim1"), s.get("isim2"), s.get("mesaj")) if v and len(v.strip()) >= 3 and v.strip() in out.replace("::add-mask::" + v.strip(), "")]
    kontrol(f"{k}: girdi ciktisinda isim / mesaj degeri yok (yalniz maske)", not sizinti, "deger ciktida")

# 2) kapsam
mat = " ".join(s.get("matris", "") + " " + s.get("aciklama", "") for s in KAT.values())
for madde in ("en uzun isim", "35 karakter", "36 karakter", "iki satir", "&", "aksanli", "Turkce", "apostrof", "emoji", "2 kalemli", "adet",
              "yeniden uretim", "ters burc", "satir sonu", "Etsy siniri + 1"):
    kontrol(f"kapsam Matris C: '{madde}'", madde in mat, "yok")
for tur in ("yanlis renk", "cift sirasi", "eksik isim", "Left/Right karisik", "olmayan secenek"):
    n = sum(1 for s in KAT.values() if f"K2 {tur}" in s.get("matris", ""))
    kontrol(f"kapsam K2 '{tur}': en az 3 ornek ({n})", n >= 3, str(n))
kontrol("isim siniri senaryosu Etsy 11 / 12 harf (pod_listing_create.py:235)", len(KAT["C01"]["isim1"]) == 11 and len(KAT["C02"]["isim1"]) == 12,
        f"{len(KAT['C01']['isim1'])} {len(KAT['C02']['isim1'])}")
src = (KOK / "scripts" / "etsy" / "pod_listing_create.py").read_text(encoding="utf-8")
kontrol("Etsy isim siniri kaynakta hala 11", '"max_allowed_characters": 11}' in src, "degisti")

# 3) geriye uyum ve ret
os.environ.pop("SENARYO", None)
r1, k1, _ = uret(None, "CANCER_LEO", "Personalized Print")
v1 = json.loads(k1.read_text())["kalemler"][0]["varyasyon"]
kontrol("SENARYO yok: TESTA / TESTB / Test message one, tek kalem, adet alani yok",
        r1 == 0 and [x["deger"] for x in v1[:3]] == list(G.SAHTE) and len(json.loads(k1.read_text())["kalemler"]) == 1
        and "adet" not in json.loads(k1.read_text())["kalemler"][0], str(v1[:3]))
r2, k2, _ = uret("S00", "CANCER_LEO", "Personalized Print")
kontrol("S00 = senaryosuz cikti (bayt bayt)", r2 == 0 and k1.read_bytes() == k2.read_bytes(), "farkli")
for kim, cift, fmt, ad in (("ZZ9", "CANCER_LEO", "Personalized Print", "bilinmeyen kimlik"), ("c04", "CANCER_LEO", "Personalized Print", "kucuk harf kimlik"),
                           ("C14", "CANCER_LEO", "Personalized Print", "C14 alfabetik tani (ters ister)"),
                           ("C04", "LEO_CANCER", "Personalized Print", "C04 ters tani"),
                           ("G02c", "CANCER_LEO", "Personalized Print", "G02c farkli burc (ayni ister)"),
                           ("G06", "CANCER_LEO", "Personalized Print", "G06 format (No Names ister)"),
                           ("C04", "CANCER_LEO", "Digital, No Names", "isimli senaryo No Names ilaninda")):
    r, _, err = uret(kim, cift, fmt)
    kontrol(f"ret: {ad} -> cikis 1", r == 1, err.strip()[-120:])
r, _, err = uret("G01a", "CANCER_LEO", "Personalized Print", renk="PURE_WHITE")
kontrol("ret: G01a renk kosulu (MIDNIGHT_BLUE ister)", r == 1, err[-120:])
os.environ["SENARYO"] = "C04"
r, k3, _ = uret(None, "CANCER_LEO", "Personalized Print")
os.environ.pop("SENARYO")
kontrol("SENARYO ortam degiskeni okunur (C04 mesaji 36 karakter)", r == 0 and len(json.loads(k3.read_text())["kalemler"][0]["varyasyon"][2]["deger"]) == 36, "okunmadi")
for bz in ({"ad_degistir": {"Yok": "Y"}}, {"ayarla": {"Yok": "Y"}}):
    try:
        G.bozulma_uygula([dict(ad="Color", deger="x")], bz, "CANCER", "LEO"); ok = False
    except ValueError:
        ok = True
    kontrol(f"bozulma: var olmayan alana {list(bz)[0]} -> ValueError (sessiz no-op yok)", ok, "hata yok")
try:
    G.bozulma_uygula([dict(ad="Color", deger="x")], {"sil": ["Yok"]}, "CANCER", "LEO"); ok = False
except ValueError:
    ok = True
kontrol("bozulma: var olmayan alani sil -> ValueError", ok, "hata yok")

print(f"SONUC: {sum(SONUC)}/{len(SONUC)} PASS")
sys.exit(0 if all(SONUC) and SONUC else 1)
