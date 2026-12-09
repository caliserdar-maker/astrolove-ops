#!/usr/bin/env python3
"""O3 D testi (4 Ara 2026, plan K12): siparis_v2_girdi Personalized dalinda bilinmeyen alan kurali. Ag KAPALI (socket), sahte isimler, sahte
receipt 900000001. Gercek siparis_v2_girdi.main kosar (sureç ici, stdout yakalanir).
Bilinen PASS: poster ailesinin her ozellik_adi ve kisisel_alan adi (envanter-oku mod=hat salt okuma kosusu 47238527815, 4 Ara;
data/pod/etsy_varyasyon_adlari.json hat-ilan-bagi dali; dosya depoda varsa ondan da okunur ve gomulu listeyi kapsamali) hicbiri
bilinmeyen_alan_yok=false vermez; 4 Ara PW siparisinin ad kumesi (test_siparis_v2_pw.py) tam PASS; Primary color adi kabul.
Bilinen FAIL: Personalization, Gift message, bos ad, kucuk harf 'format', ayni burclu ciftte Name under, farkli burclu ciftte Left name."""
import contextlib
import io
import json
import socket
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
B = Path(__file__).resolve().parent
KOK = B.parents[1]
sys.path.insert(0, str(B))
import siparis_v2_girdi as G  # noqa: E402

HATA = []
# envanter-oku mod=hat kosusu 47238527815 (4 Ara 2026), aile 'poster': ozellik_adlari + kisisel_alanlar (hat-ilan-bagi dali, birebir)
OZELLIK = ["Format", "Primary color", "Size"]
KISISEL = ["Left name", "Name under Aquarius", "Name under Aries", "Name under Cancer", "Name under Capricorn", "Name under Gemini", "Name under Leo",
           "Name under Libra", "Name under Pisces", "Name under Sagittarius", "Name under Scorpio", "Name under Taurus", "Name under Virgo", "Right name",
           "Your message"]
VERI = KOK / "data" / "pod" / "etsy_varyasyon_adlari.json"


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def kos(td, var, cift="CANCER_LEO", fmt="Personalized Print", lid=4570143387, olcu="11x14"):
    (td / "K.json").write_text(json.dumps({"receipt_id": 900000001, "kalemler": [{"listing_id": lid, "adet": 1, "varyasyon": var}]}), encoding="utf-8")
    ist = td / "istek.json"
    if ist.exists():
        ist.unlink()
    f = io.StringIO()
    with contextlib.redirect_stdout(f):
        rc = G.main([str(td / "K.json"), cift, olcu, "MIDNIGHT_BLUE", fmt, str(ist), "--adet-zorunlu"])
    out = f.getvalue()
    return rc, next((json.loads(s[6:]) for s in out.splitlines() if s.startswith("GIRDI ")), {}), ist.exists(), out


TEMEL = [dict(ad="Color", deger="Midnight Blue"), dict(ad="Size", deger="11×14″ (28×36cm)"), dict(ad="Format", deger="Personalized Print")]
NU = [dict(ad="Name under Cancer", deger="TESTA"), dict(ad="Name under Leo", deger="TESTB"), dict(ad="Your message", deger="Test message one")]
LR = [dict(ad="Left name", deger="TESTA"), dict(ad="Right name", deger="TESTB"), dict(ad="Your message", deger="Test message one")]
with tempfile.TemporaryDirectory() as t:
    td = Path(t)
    if VERI.exists():                                                     # #78 sonrasi: depodaki envanter verisi gomulu listeyi kapsamali
        p = json.loads(VERI.read_text(encoding="utf-8"))["aileler"]["poster"]
        kontrol("envanter verisi (depoda): poster ozellik_adlari / kisisel_alanlar gomulu listeyle ayni", p["ozellik_adlari"] == OZELLIK and p["kisisel_alanlar"] == KISISEL)
        OZELLIK, KISISEL = sorted(set(OZELLIK) | set(p["ozellik_adlari"])), sorted(set(KISISEL) | set(p["kisisel_alanlar"]))
    for ad in OZELLIK + KISISEL:                                          # her envanter adi: uygun ciftte bilinmeyen_alan_yok true
        if ad in ("Left name", "Right name"):
            rc, g, ist, out = kos(td, LR + TEMEL + ([] if ad in ("Left name", "Right name") else []), cift="LEO_LEO", lid=4570155945)
        elif ad.startswith("Name under "):
            rc, g, ist, out = kos(td, [dict(ad=ad, deger="TESTC")] + NU + TEMEL)
        else:
            rc, g, ist, out = kos(td, [dict(ad=ad, deger="Midnight Blue" if "color" in ad.lower() else "x")] + NU + TEMEL)
        kontrol(f"bilinen PASS envanter adi '{ad}': bilinmeyen_alan_yok true", g.get("bilinmeyen_alan_yok") is True, g)
    rc, g, ist, out = kos(td, NU + TEMEL)
    kontrol("bilinen PASS Personalized Print CANCER_LEO (Name under x2 + Your message + Color / Size / Format): cikis 0, istek var", rc == 0 and ist
            and g.get("bilinmeyen_alan_yok") is True, g)
    rc, g, ist, out = kos(td, NU + [dict(ad="Format", deger="Personalized Digital")] + TEMEL[:2], fmt="Personalized Digital")
    kontrol("bilinen PASS Personalized Digital: cikis 0", rc == 0 and ist and g.get("bilinmeyen_alan_yok") is True, g)
    rc, g, ist, out = kos(td, LR + TEMEL, cift="LEO_LEO", lid=4570155945)
    kontrol("bilinen PASS LEO_LEO Left / Right name: cikis 0", rc == 0 and ist and g.get("bilinmeyen_alan_yok") is True, g)
    PW = [dict(ad="Name under Aries", deger="TESTA"), dict(ad="Name under Taurus", deger="TESTB"), dict(ad="Your message", deger="Test message one"),
          dict(ad="Color", deger="Pure White"), dict(ad="Size", deger="16x24 in"), dict(ad="Format", deger="Print")]
    (td / "K.json").write_text(json.dumps({"receipt_id": 900000001, "kalemler": [{"listing_id": 4570140539, "adet": 1, "varyasyon": PW}]}), encoding="utf-8")
    f = io.StringIO()
    with contextlib.redirect_stdout(f):
        rc = G.main([str(td / "K.json"), "ARIES_TAURUS", "16x24", "PURE_WHITE", "Print", str(td / "istek.json")])
    g = next((json.loads(s[6:]) for s in f.getvalue().splitlines() if s.startswith("GIRDI ")), {})
    kontrol("bilinen PASS 4 Ara PW siparis ad kumesi (Name under Aries / Taurus, Your message, Color, Size, Format): cikis 0", rc == 0
            and g.get("bilinmeyen_alan_yok") is True and g.get("PASS") is True, g)
    for ad, var, kw in (("Personalization alani", [dict(ad="Personalization", deger="TESTA & TESTB")] + NU + TEMEL, {}),
                        ("Gift message alani", [dict(ad="Gift message", deger="x")] + NU + TEMEL, {}),
                        ("bos adli alan", [dict(ad="", deger="x")] + NU + TEMEL, {}),
                        ("kucuk harf 'format'", [dict(ad="format", deger="x")] + NU + TEMEL, {}),
                        ("Material alani", [dict(ad="Material", deger="Paper")] + NU + TEMEL, {}),
                        ("LEO_LEO + Name under Leo (Left / Right ciftinde)", [dict(ad="Name under Leo", deger="TESTC")] + LR + TEMEL, dict(cift="LEO_LEO", lid=4570155945))):
        rc, g, ist, out = kos(td, var, **kw)
        kontrol(f"bilinen FAIL {ad}: bilinmeyen_alan_yok false, PASS false, cikis 1, istek yok", rc == 1 and not ist and g.get("bilinmeyen_alan_yok") is False
                and g.get("PASS") is False, g)
    # 9 Ara A4 (Merkez onayi): farkli burcta Left name artik bilinen isim alani; Name under ile KARISIK kullanim yine FAIL (isim_burclari_cift)
    rc, g, ist, out = kos(td, [dict(ad="Left name", deger="TESTC")] + NU + TEMEL)
    kontrol("bilinen FAIL CANCER_LEO + Left name (farkli burc, Name under ile karisik): isim_burclari_cift false, PASS false, cikis 1, istek yok",
            rc == 1 and not ist and g.get("isim_burclari_cift") is False and g.get("PASS") is False, g)
    rc, g, ist, out = kos(td, [dict(ad="Personalization", deger="TESTA & TESTB")] + NU + TEMEL)
    kontrol("FAIL ciktisinda deger sizmaz (maske satirlari disinda TESTA / Test message yok)",
            not any(p in s for s in out.splitlines() if not s.startswith("::add-mask::") for p in ("TESTA", "TESTB", "Test message")))
kontrol("PERS_ALANLAR birebir: Format, Color, Primary color, Size", G.PERS_ALANLAR == ("Format", "Color", "Primary color", "Size"))
print("bilinmeyen alan testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
