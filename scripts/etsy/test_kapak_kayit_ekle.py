#!/usr/bin/env python3
"""kapak_kayit_ekle.py: yeni kapak metin aracinin kapisinda taninir, kayitsiz ve yarim kapak yine DURDURUR."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ceviri_guncelle as M
import kapak_kayit_ekle as E

HATA = []


def bak(ad, tamam):
    print("PASS" if tamam else "FAIL", ad)
    tamam or HATA.append(ad)


def dur_mu(f, *a):
    try:
        f(*a)
    except SystemExit as e:
        return str(e)
    return ""


A, B, LID = "a" * 64, "b" * 64, "4570000001"
with tempfile.TemporaryDirectory() as t:
    def kur(kayit, elle=None, bizim=None):
        f = Path(t, "DURUM", "poster", LID + ".json")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(dict(bizim=bizim or {"11": A, "12": A}, bitti="x")))
        Path(t, "K.json").write_text(json.dumps(dict(ilan=kayit)))
        Path(t, "L.json").write_text(json.dumps(elle or {}))
        E.main(["--durum", str(Path(t, "DURUM")), "--kayit", str(Path(t, "K.json")), "--elle", str(Path(t, "L.json"))])
        return json.loads(f.read_text())

    def yazilar(d, no):
        """Kapagi `no` olan ilanda metin aracinin kapiya verdigi gorsel yazilari."""
        L = dict(listing_id=int(LID), state="active", title="t", description="d", tags=[], materials=[], listing_type="download", price=dict(amount=499, divisor=100, currency_code="USD"),
                 images=[dict(listing_image_id=no, rank=1, alt_text="k"), dict(listing_image_id=12, rank=2, alt_text="i")])
        h = M.hal(dict(ilan=L, envanter=None, soru={}, ceviri={}), d, {A: "eski", B: "yeni kapak"}, {x: dict(title="t", description="d", tags=[]) for x in M.DILLER})
        return [g["yazi"] for g in h["gorsel"]]

    yeni = {LID: dict(yeni=dict(no=99, sha256=B, alt="k"))}
    d = kur(yeni)
    bak("yazilan kapak taninir, oteki gorsel ve kayit ayni", yazilar(d, 99) == ["yeni kapak", "eski"] and d["bitti"] == "x" and d["bizim"]["11"] == A)
    bak("kayitta olmayan kapak okunmamis sayilir (kapi durur)", yazilar(d, 98) == [None, "eski"])
    bak("yarim kalan yukleme eklenmez", yazilar(kur({LID: dict(yeni=dict(no=99, sha256=B), suren={})}), 99) == ["yeni kapak", "eski"] and yazilar(kur({LID: dict(yeni=dict(no=99, sha256=B), suren=dict(no=99))}), 99) == [None, "eski"])
    bak("elle degisen kapak aracinkinden sonradir", yazilar(kur(yeni, {LID: dict(no=77, sha256=B)}), 77) == ["yeni kapak", "eski"])
    bak("hic kayit yoksa degisen olmaz", kur({})["bizim"] == {"11": A, "12": A})
    bak("ayni numara baska dosya: DUR", "baska dosya" in dur_mu(kur, yeni, {LID: dict(no=99, sha256=A)}) and "baska dosya" in dur_mu(kur, yeni, None, {"99": A}))
    bak("bozuk ozet: DUR", "bozuk" in dur_mu(kur, {LID: dict(yeni=dict(no=99, sha256="x"))}))
print("HEPSI PASS" if not HATA else f"{len(HATA)} FAIL: {HATA}")
sys.exit(bool(HATA))
