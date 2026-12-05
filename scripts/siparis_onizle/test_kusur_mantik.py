#!/usr/bin/env python3
"""O2 (4 Ara 2026) test (b-kucuk): kusur katalogu ve kusur_uygula mantigi, kucuk boy, <= 60 sn, motor ortami GEREKMEZ (Merkez KARARLAR_217
madde 6). Tam cozunurluk kapi olcumu test_kusur_kapi.py'de (b-tam).
1) katalog == kusur_uygula.KUSURLAR; her kapi grubunda en az 3 kusur, en az 1 sinir; sinir kusurunda olcut; beklenen_fail adlari gecerli.
2) mod_kapisi: yalniz MOD=sahte_ornek + receipt bos; main() yanlis modda / receipt ile / bilinmeyen kimlikle HICBIR dosyaya dokunmadan cikis 1.
3) GERCEK kapi fonksiyonlari kucuk goruntude (bilinen PASS + bilinen FAIL): kesit_olcum.kirmizi_tara (R1 kenar pikseli, R2 3x2, R3 ic 3 px kume;
   baskida R3 kor alan), yalniz_kontrol.karar (YK1 / YK2 olcu bicimi).
4) kusur yardimcilari: _kumeler / _tasi (K1 / K4 / TC tasima), _kare_yer, _halka_desen, d2 / c1 / c3 kayit kusuru kucuk npz'de
   (ZAYIF TEST, CLAUDE.md:216: kendi kurdugu kayit uzerinde yalniz yazimi dogrular; kapi karari b-tam'da).
Ag kapali. Kullanim: python3 scripts/siparis_onizle/test_kusur_mantik.py -> SONUC n/n PASS (cikis 1 = FAIL)"""
import hashlib
import json
import socket
import urllib.request
import sys
import tempfile
import time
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

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

T0 = time.time()
KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "siparis_onizle"))
import kesit_olcum as KO  # noqa: E402
import kusur_uygula as KU  # noqa: E402
import yalniz_kontrol as YK  # noqa: E402

KAT = KU.katalog()
SONUC = []


def kontrol(ad, kosul, ayrinti=""):
    SONUC.append(bool(kosul))
    print(("PASS " if kosul else "FAIL ") + ad + ("" if kosul else f"  [{ayrinti}]"))


# 1) katalog
kontrol("katalog kimlikleri == KUSURLAR", set(KAT) == set(KU.KUSURLAR), str(set(KAT) ^ set(KU.KUSURLAR)))
kontrol("kimlikler regex ile uyumlu (yml ve betik ayni desen)", all(KU.KIMLIK.match(k) for k in KAT), [k for k in KAT if not KU.KIMLIK.match(k)])
GECERLI = {f"KAPI.{k}" for k in "abcdefghi"} | {f"KESIT.{k}" for k in ("girdi", "teslim", "kesit", "kirmizi_nokta", "uretim_kapilari", "onizleme")} \
    | {"HALKA.baski", "HALKA.onizleme"}
kontrol("beklenen_fail adlari gecerli", all(set(v["beklenen_fail"]) <= GECERLI for v in KAT.values()),
        [k for k, v in KAT.items() if not set(v["beklenen_fail"]) <= GECERLI])
bos = [k for k, v in KAT.items() if not v["beklenen_fail"] and k != "K00"]
kontrol("K00 kontrol: beklenen_fail bos; baska bos kume yalniz olculmus bulgu ile (bulgu + beklenen_ideal)", KAT["K00"]["beklenen_fail"] == []
        and all(KAT[k].get("bulgu", "").startswith("YUKSEK") and KAT[k].get("beklenen_ideal") for k in bos), bos)
print("BILGI yakalanmayan (bulgu): " + ", ".join(bos))
grup = {}
for k, v in KAT.items():
    if k == "K00":
        continue
    g = v["kapi"].split()[0]
    grup.setdefault(g, []).append(k)
for g in ("a", "b", "c", "d", "e", "f", "g", "h", "i", "kesit", "kirmizi", "halka"):
    ks = grup.get(g, []); sn = [k for k in ks if KAT[k]["sinir"]]
    kontrol(f"kapi {g}: en az 3 kusur ({len(ks)}), en az 1 sinir ({len(sn)})", len(ks) >= 3 and len(sn) >= 1, f"{ks} {sn}")
yk = [k for k, v in KAT.items() if "No Names" in v["kapi"]]
kontrol(f"No Names YALNIZ_KONTROL yolu: en az 3 ornek, arti ve eksi ({yk})", len(yk) >= 3 and any(KAT[k]["yalniz_kontrol"] for k in yk)
        and sum(1 for k in yk if KAT[k]["yalniz_kontrol"] is False) >= 2, yk)
kontrol("sinir kusurlarinda olcut (yol, esik, yon)", all({"yol", "esik", "yon"} <= set(v.get("olcut", {})) for v in KAT.values() if v["sinir"]),
        [k for k, v in KAT.items() if v["sinir"] and not {"yol", "esik", "yon"} <= set(v.get("olcut", {}))])
sen = json.loads((KOK / "data" / "pod" / "sahte_senaryo.json").read_text(encoding="utf-8"))["senaryolar"]
kontrol("gerekli senaryolar katalogda var", all((v.get("gerekli") or {}).get("senaryo", "S00") in sen for v in KAT.values()), "")
kontrol("& kusurlari C06 (mesajda &) ister", all((KAT[k].get("gerekli") or {}).get("senaryo") == "C06" for k in ("F1", "F2", "F3"))
        and "&" in sen["C06"]["mesaj"], "")
kontrol("YK1 / YK2 No Names (N00) ve YALNIZ_KONTROL beklentisi", KAT["YK1"].get("yalniz_kontrol") is True and KAT["YK2"].get("yalniz_kontrol") is False
        and sen["N00"]["kosul"]["format"] == "Digital, No Names", "")

# 2) mod kapisi ve main() reddi (dosyaya dokunmadan)
d = Path(tempfile.mkdtemp(prefix="o2mantik_"))
ev_bos = d / "ev_bos.json"; ev_bos.write_text(json.dumps({"inputs": {"receipt": ""}}))
ev_dolu = d / "ev_dolu.json"; ev_dolu.write_text(json.dumps({"inputs": {"receipt": "9000000001"}}))
for ortam, bek, ad in (({"MOD": "sahte_ornek", "GITHUB_EVENT_PATH": str(ev_bos)}, "", "sahte_ornek + receipt bos -> kabul"),
                       ({"MOD": "siparis_v2", "GITHUB_EVENT_PATH": str(ev_bos)}, "x", "siparis_v2 -> ret"),
                       ({"MOD": "pw_ornek", "GITHUB_EVENT_PATH": str(ev_bos)}, "x", "pw_ornek -> ret"),
                       ({"MOD": "", "GITHUB_EVENT_PATH": str(ev_bos)}, "x", "MOD bos -> ret"),
                       ({"MOD": "sahte_ornek", "GITHUB_EVENT_PATH": str(ev_dolu)}, "x", "sahte_ornek + receipt -> ret"),
                       ({"MOD": "sahte_ornek", "GITHUB_EVENT_PATH": str(d / "yok.json")}, "x", "olay dosyasi okunamaz -> ret")):
    h = KU.mod_kapisi(ortam)
    kontrol(f"mod_kapisi: {ad}", (h == "") == (bek == ""), h)
is_ = d / "is"; is_.mkdir()
(is_ / "siparis.json").write_text(json.dumps({"cift": "CANCER_LEO", "olcu": "11x14"}))
(is_ / "AstroLoveArt_Cancer_Leo.jpg").write_bytes(b"jpeg")
oz = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in is_.iterdir()}
import os  # noqa: E402
for ortam, kim, ad in ((dict(MOD="siparis_v2", GITHUB_EVENT_PATH=str(ev_bos)), "A2", "siparis_v2"),
                       (dict(MOD="sahte_ornek", GITHUB_EVENT_PATH=str(ev_dolu)), "A2", "receipt dolu"),
                       (dict(MOD="sahte_ornek", GITHUB_EVENT_PATH=str(ev_bos)), "ZZ1", "bilinmeyen kimlik"),
                       (dict(MOD="sahte_ornek", GITHUB_EVENT_PATH=str(ev_bos)), "a2;rm", "gecersiz kimlik")):
    eski = {k: os.environ.get(k) for k in ortam}
    os.environ.update(ortam)
    import contextlib
    import io
    with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
        rc = KU.main([str(is_), kim])
    for k, v in eski.items():
        os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    son = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in is_.iterdir()}
    kontrol(f"main ret ({ad}): cikis 1, dosyalar degismedi", rc == 1 and son == oz, f"rc {rc}")

# 3) gercek kapi fonksiyonlari, kucuk goruntu
H, W = 420, 330
taban = np.zeros((H, W, 3), np.uint8); taban[...] = (18, 28, 70)
taban[150:170, 100:230] = (214, 172, 92)                           # altin oge
def kir(noktalar, renk):
    a = taban.copy()
    for (x, y) in noktalar:
        a[y, x] = renk
    return Image.fromarray(a)
o = KO.kirmizi_tara(Image.fromarray(taban), dijital=True)
kontrol("kirmizi_tara bilinen PASS: temiz goruntu (dijital)", o["PASS"] is True, o)
o = KO.kirmizi_tara(Image.fromarray(taban), dijital=False)
kontrol("kirmizi_tara bilinen PASS: temiz goruntu (baski)", o["PASS"] is True, o)
o = KO.kirmizi_tara(kir([(3, H // 2)], (104, 40, 40)))
kontrol("kirmizi_tara R1: kenar seridinde tek piksel R-G = R-B = 64 -> FAIL", o["PASS"] is False and o["sol"]["piksel"] == 1, o["sol"])
o = KO.kirmizi_tara(kir([(3, H // 2)], (100, 40, 40)))
kontrol("kirmizi_tara esik: R-G = R-B = 60 (esik 60, '>' ister) -> PASS", o["PASS"] is True, o["sol"])
o = KO.kirmizi_tara(kir([(W - 4 + dx, H // 3 + dy) for dx in range(3) for dy in range(2)], (220, 30, 30)))
kontrol("kirmizi_tara R2: sag kenar 3x2 -> FAIL", o["PASS"] is False and o["sag"]["piksel"] == 6, o["sag"])
r3 = [(W // 2 + 60, H // 2 + 100), (W // 2 + 61, H // 2 + 100), (W // 2 + 60, H // 2 + 101)]
o = KO.kirmizi_tara(kir(r3, (170, 40, 38)), dijital=True)
kontrol("kirmizi_tara R3 dijital: ic 3 px ton kumesi -> FAIL", o["PASS"] is False and o["ton_kume_buyuk"] == 1, o.get("ton_kume_alanlari"))
o = KO.kirmizi_tara(kir(r3[:2], (170, 40, 38)), dijital=True)
kontrol("kirmizi_tara R3 esik: 2 px kume (esik 3) dijital -> PASS", o["PASS"] is True, o.get("ton_kume_alanlari"))
o = KO.kirmizi_tara(kir(r3, (170, 40, 38)), dijital=False)
kontrol("kirmizi_tara R3 baski: kor alan (yalniz bilgi) -> PASS (katalog R3 dijital ister)", o["PASS"] is True and o.get("ton_kume_bilgi") == 1, o)
kapi = {k: {"PASS": True} for k in "bcdeghi"}
kapi["a"] = dict(PASS=False, ana_ort=0.52, ana_p999=4, dis_ort=0.1, dis_p999=5, kume_px=100, kume_esik=1608)
kes = {k: {"PASS": True} for k in ("girdi", "teslim", "kesit", "kirmizi_nokta", "onizleme")}
kes["uretim_kapilari"] = dict(a=False, b=True, kapi_bu_dosyanin=True, kosu_ayni=True, PASS=False)
hal = [dict(tur="baski", PASS=True), dict(tur="onizleme", PASS=True)]
kontrol("yalniz_kontrol YK1 bicimi (yalniz ana_ort asimi) -> YALNIZ_KONTROL", YK.karar(kapi, kes, hal) == [], YK.karar(kapi, kes, hal))
kapi["a"].update(ana_ort=0.2, kume_px=1722)
kontrol("yalniz_kontrol YK2 bicimi (yerel kume asimi) -> YOK", YK.karar(kapi, kes, hal) != [], "kabul etti")

# 4) kusur yardimcilari (kucuk dizi)
F = np.zeros((200, 600, 3), np.float32); F[...] = (18, 28, 70)
F[80:120, 100:160] = (214, 172, 92); F[80:120, 420:500] = (214, 172, 92)
ks = KU._kumeler(F, 80, 120)
kontrol("_kumeler: iki kume", ks == [(100, 160), (420, 500)], ks)
G = F.copy(); KU._tasi(F, G, 70, 130, 410, 510, -60)
ks2 = KU._kumeler(G, 80, 120)
kontrol("_tasi: kume 60 px sola, eski yer zemin", ks2 == [(100, 160), (360, 440)] and not KU._gold(G[80:120, 440:500]).any(), ks2)
m = np.ones((50, 60), bool); m[10:20, 10:20] = False
yy, xx = KU._kare_yer(m, 8)
kontrol("_kare_yer: secilen kare tamamen zemin", m[yy:yy + 8, xx:xx + 8].all(), (yy, xx))
D = KU._halka_desen(100, 100, 50, 50, 2.0)
kontrol("_halka_desen: genlik 2, radyal", abs(float(D.max()) - 2.0) < 0.05 and abs(float(D[50, 90]) - float(D[90, 50])) < 1e-3, float(D.max()))
npz = d / "kayit"
npz.mkdir()
z = dict(_ad=np.array(["ana", "isim1", "isim2", "kucuk1", "kucuk2", "sonsuz", "tagline", "cember"]),
         _konum=np.array([[100, 100], [50, 500], [400, 500], [60, 400], [420, 400], [250, 500], [100, 700], [90, 90]]))
for a_ in z["_ad"]:
    z[str(a_)] = np.full((30, 40), 255, np.uint8)
z["kucuk1"] = np.pad(np.full((30, 40), 255, np.uint8), ((0, 0), (0, 4))); z["tagline"] = np.full((30, 400), 255, np.uint8)
np.savez_compressed(npz / "CANCER_LEO_alfa.npz", **z)
(npz / "siparis.json").write_text(json.dumps({"cift": "CANCER_LEO", "olcu": "11x14", "isim1": "TESTA", "isim2": "TESTB", "tagline": "Test"}))
I = KU.Is(npz); KU.c1(I, None); I2 = KU.Is(npz)
kontrol("c1: kucuk1 / kucuk2 alfa ve konum takasi", I2.K["kucuk1"] == (420, 400) and I2.z["kucuk1"].shape == (30, 40) and I2.z["kucuk2"].shape == (30, 44),
        (I2.K["kucuk1"], I2.z["kucuk1"].shape))
KU.c3(I2, None); I3 = KU.Is(npz)
kontrol("c3: isim1 / isim2 konum takasi (isim1 sagda)", I3.K["isim1"] == (400, 500) and I3.K["isim2"] == (50, 500), (I3.K["isim1"], I3.K["isim2"]))
KU.d2(I3, None); I4 = KU.Is(npz)
kontrol("d2: tagline alfasinda 120 px serit silindi", int((I4.z["tagline"] == 0).sum()) == 30 * 120, int((I4.z["tagline"] == 0).sum()))
(npz / "siparis.json").write_text(json.dumps({"cift": "CANCER_LEO", "olcu": "11x14", "renk": {"teslim": {"halka": 0.05, "h": {"PASS": True}, "dikis": {"PASS": True}}}}))
I5 = KU.Is(npz); KU.g3(I5, None); KU.h1(KU.Is(npz), None); KU.i1(KU.Is(npz), None)
t = json.loads((npz / "siparis.json").read_text())["renk"]["teslim"]
kontrol("g3 / h1 / i1 kayit kusurlari", t["halka"] == 0.1001 and t["h"]["PASS"] is False and t["dikis"]["PASS"] is False, t)

# 5) HALKA_DUZELT=1 kapi a (main #81 kapi_a.py): kodlama oncesi PNG ile son JPEG ayni farki alir (son_yaz / a_yaz); A5 yalniz JPEG
from PIL import Image  # noqa: E402
(npz / "son" / "CANCER_LEO").mkdir(parents=True, exist_ok=True)
g0 = np.zeros((96, 128, 3), np.uint8); g0[...] = 120   # gri: q100 YCbCr gidis-donusu kayipsiz (kodlayici tabani 0)
Image.fromarray(g0).save(npz / "AstroLoveArt_Cancer_Leo.jpg", quality=100, subsampling=0)
Image.fromarray(g0).save(npz / "son" / "CANCER_LEO" / "CANCER_LEO_7200x10800_REF.png")
os.environ["HALKA_DUZELT"] = "1"
I6 = KU.Is(npz)
sys.path.insert(0, str(KOK / "scripts" / "siparis_onizle" / "halka_yama")); import kapi_a as KA  # noqa: E402
kod = lambda: KA.kodlayici(I6.son_oku(), I6.png_oku(), 200, ana=(0, 96, 0, 128))  # noqa: E731  GERCEK kodlayici kontrolu (main #81)
k0 = kod()
kontrol("gercek kapi_a.kodlayici: kusursuz taban kod_PASS (bilinen PASS)", k0["kod_PASS"] is True, json.dumps(k0)[:200])
kontrol("PNG yolu: a_png True, a_oku = PNG", I6.a_png and np.array_equal(I6.a_oku(), g0), str(I6.png))
P = I6.son_oku(); P[10:30, 20:60] = np.clip(P[10:30, 20:60].astype(np.int16) + 10, 0, 255).astype(np.uint8); I6.son_yaz(P)
Q = I6.png_oku(); dq = Q.astype(np.int16) - g0
kontrol("son_yaz: ayni fark PNG'ye eklendi (+10 kutuda, disi 0)", (dq[10:30, 20:60] == 10).all() and int(np.abs(dq).sum()) == 10 * 20 * 40 * 3,
        f"{np.unique(dq[10:30, 20:60])} {int(np.abs(dq).sum())}")
k1 = kod()
kontrol("gercek kapi_a.kodlayici: son_yaz farki iki dosyada -> kod_PASS", k1["kod_PASS"] is True, json.dumps(k1)[:200])
P = I6.son_oku(); P[50:70, 20:60] = 200; I6.son_yaz(P, kodlama_sonrasi=True)
k2 = kod()
kontrol("gercek kapi_a.kodlayici: yalniz JPEG farki (A5 bicimi) -> kod_PASS False", k2["kod_PASS"] is False, json.dumps(k2)[:200])
kontrol("son_yaz kodlama_sonrasi (A5): PNG degismedi", np.array_equal(I6.png_oku(), Q), "PNG degisti")
J0 = I6.son_oku().astype(np.int16); Qa = I6.a_oku(); Qa[75:90, 80:120] = np.clip(Qa[75:90, 80:120].astype(np.int16) + 12, 0, 255).astype(np.uint8)
I6.a_yaz(Qa); dj = I6.son_oku().astype(np.int16) - J0
kontrol("a_yaz: PNG = Q (kayipsiz), JPEG'e ayni fark (+12 +- 1 q100)", np.array_equal(I6.png_oku(), Qa) and abs(float(dj[75:90, 80:120].mean()) - 12) <= 1
        and float(np.abs(dj[:70]).mean()) <= 1, f"{float(dj[75:90, 80:120].mean()):.2f}")
I6.png.rename(I6.png.with_suffix(".yok"))
try:
    I6.a_oku(); ok = False
except SystemExit:
    ok = True
I6.png.with_suffix(".yok").rename(I6.png)
kontrol("HALKA_DUZELT=1 ve PNG yok: a kusuru reddedilir (sessiz JPEG'e donus yok)", ok, "ret yok")
os.environ.pop("HALKA_DUZELT")
I7 = KU.Is(npz)
kontrol("HALKA_DUZELT yok: a_png False, a_oku = son JPEG", not I7.a_png and np.array_equal(I7.a_oku(), I7.son_oku()), "")
h = np.full((4, 4, 3), 250, np.uint8); y = h.copy(); y[0, 0] = 255
kontrol("fark_ekle: kirpma 255, fark yoksa ayni dizi", KU.fark_ekle(np.full((4, 4, 3), 252, np.uint8), y, h)[0, 0, 0] == 255
        and KU.fark_ekle(h, h, h) is h, "")

sure = time.time() - T0
kontrol(f"sure <= 60 sn ({sure:.1f})", sure <= 60, f"{sure:.1f}")
print(f"SONUC: {sum(SONUC)}/{len(SONUC)} PASS")
sys.exit(0 if all(SONUC) and SONUC else 1)
