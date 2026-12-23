#!/usr/bin/env python3
"""tiktok_buffer sahte testi. AG KAPALI (socket engelli); Buffer API, yukleme, Drive ve ffprobe taklit. Sema: gercek introspection
olcumleri (data/sosyal/buffer, 16 Ara) + ayni kaynaktan bilinen Organization.limits.scheduledPosts (canli okuma 23 Ara: 10)."""
import csv
import hashlib
import json
import socket
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


import requests  # noqa: E402,F401 - ssl, socket sinifini yuklenirken ister; ag bundan sonra kapanir


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tiktok_buffer as T  # noqa: E402

KOK = Path(__file__).resolve().parents[2]
ANAHTAR = "SAHTEBUFFERANAHTARI_0123456789"
SIMDI = datetime(2026, 12, 26, 10, 0, tzinfo=timezone.utc)
SEMA = {}
for ad in ("SEMA_CREATEPOST_20261216", "SEMA_OKUMA_20261216"):
    SEMA.update(json.loads((KOK / f"data/sosyal/buffer/{ad}.json").read_text())["turler"])
SEMA["OrganizationLimits"] = {"kind": "OBJECT", "name": "OrganizationLimits", "fields": [{"name": "scheduledPosts"}, {"name": "channels"}]}
SONUC = []


def kutu(tip, g):
    return (len(g) + 8).to_bytes(4, "big") + tip + g


def mp4(ek=b"", mdat=b"goruntu"):
    return kutu(b"ftyp", b"mp42\x00\x00\x00\x00isommp42") + ek + kutu(b"mdat", mdat)


V1, V2 = mp4(mdat=b"bir"), mp4(mdat=b"iki")
DRIVE = {"OFIS/TIKTOK/bir.mp4": V1, "OFIS/TIKTOK/iki.mp4": V2}
M1 = "Two signs, one original symbol. Made by AstroLoveArt.\n\n#zodiac #couplegifts"
M2 = "Another story from AstroLoveArt. #zodiac"


def satir(n=1, **ek):
    d = {"sira": str(n), "tarih": f"2026-12-{27 + n}", "saat": "03:20", "medya": f"OFIS/TIKTOK/{'bir' if n == 1 else 'iki'}.mp4",
         "sha256": hashlib.sha256(V1 if n == 1 else V2).hexdigest(), "metin": M1 if n == 1 else M2, "kapak_ms": "0",
         "onay": "SERDAR_20261226"}
    d.update(ek)
    return d


class Yanit:
    headers = {}

    def __init__(self, j, kod=200):
        self.status_code, self._j, self.text = kod, j, json.dumps(j)

    def json(self):
        return self._j


class Sahte:
    """Buffer'in bilinen davranisi: createPost kaydi saklar; post(input) ve posts(...) ayni kaydi dondurur."""

    def __init__(self, posts=(), kanallar=None, sinir=10, bozuk=None, yanit=None, sema=None, patla=None):
        self.posts, self.sinir, self.bozuk, self.yanit = [dict(p) for p in posts], sinir, bozuk or {}, yanit
        self.kanallar = kanallar if kanallar is not None else [kanal("tiktok", "tk1"), kanal("pinterest", "pk1")]
        self.sema, self.patla, self.yukleme, self.girdiler = sema or SEMA, patla, 0, []

    def post(self, url, json=None, data=None, headers=None, timeout=None):
        assert headers.get("Authorization", f"Bearer {ANAHTAR}") == f"Bearer {ANAHTAR}"
        if url == T.pb.YUKLEME:
            data.read()
            self.yukleme += 1
            return Yanit({"id": f"as{self.yukleme}", "status": "ready"}, 201)
        q, v = json["query"], json["variables"]
        if "__type(" in q:
            return self.d({"__type": self.sema.get(v["n"])})
        if "limits{" in q:
            return self.d({"account": {"organizations": [{"id": "o1", "limits": {"scheduledPosts": self.sinir}}]}})
        if "organizations{" in q:
            return self.d({"account": {"organizations": [{"id": "o1", "name": "x"}]}})
        if "channels(" in q:
            return self.d({"channels": self.kanallar})
        if "posts(" in q:
            f = v["i"]["filter"]
            assert f["channelIds"] == ["tk1"]
            uygun = [p for p in self.posts if p["status"] in f["status"]]
            i = int(v["a"] or 0)
            return self.d({"posts": {"edges": [{"node": p} for p in uygun[i:i + 2]],
                                     "pageInfo": {"hasNextPage": i + 2 < len(uygun), "endCursor": str(i + 2)}}})
        if "createPost" in q:
            g = v["i"]
            self.girdiler.append(g)
            if self.yanit:
                return self.d({"createPost": self.yanit})
            p = gonderi(f"post{len(self.girdiler)}", g["text"], g["dueAt"], "scheduled", channelId=g["channelId"])
            self.posts.append(dict(p, **self.bozuk))
            if self.patla:
                raise OSError("baglanti koptu")
            return self.d({"createPost": {"__typename": "PostActionSuccess", "post": {"id": p["id"], "status": "scheduled"}}})
        if "post(input" in q:
            return self.d({"post": next(p for p in self.posts if p["id"] == v["i"]["id"])})
        raise AssertionError(q[:80])

    @staticmethod
    def d(x):
        return Yanit({"data": x})


def kanal(servis, kid, **ek):
    return dict({"id": kid, "service": servis, "name": "astroloveart", "isDisconnected": False, "isLocked": False,
                 "isQueuePaused": False}, **ek)


def gonderi(pid, metin, due, durum="sent", **ek):
    return dict({"id": pid, "text": metin, "dueAt": due, "status": durum, "channelId": "tk1", "externalLink": None, "error": None}, **ek)


def drive(yol, hedef):
    Path(hedef).write_bytes(DRIVE[yol])


T.ortak.drive_indir = drive
T.pb.time.sleep = lambda *_: None
OLCU = [(1080, 1920, 12.2)]
GERCEK_OLC = T.video_olc
T.video_olc = lambda y: OLCU[0]


def kontrol(ad, ok):
    SONUC.append((ad, bool(ok)))
    print(("PASS " if ok else "FAIL ") + ad)


def kos(satirlar, http=None, planla=True, simdi=SIMDI, anahtar=ANAHTAR, alan=None, kaydet=lambda s: None):
    http = http or Sahte()
    with tempfile.TemporaryDirectory() as d:
        y = Path(d) / "PLAN.csv"
        with open(y, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, alan or T.ALAN)
            w.writeheader()
            w.writerows(satirlar)
        return http, T.calis(y, planla, http, anahtar, simdi=simdi, kaydet=kaydet)


def dur(ad, bek, satirlar, http=None, yazim=0, **kw):
    http = http or Sahte()
    try:
        kos(satirlar, http, **kw)
    except T.Hata as e:
        kontrol(f"{ad} -> DUR ({str(e)[:80]})", bek in str(e) and len(http.girdiler) == yazim and (yazim or not http.yukleme))
        return
    kontrol(f"{ad} -> DUR bekleniyordu, gecti", False)


# --- bilinen PASS
h, s = kos([satir(), satir(2)])
g = h.girdiler[0]
kontrol("2 satir siraya kondu ve geri okundu", [x["sonuc"] for x in s["satirlar"]] == ["sirada, geri okundu"] * 2)
kontrol("girdi: Istanbul 03:20 = 00:20 UTC, customScheduled, metin aynen",
        g["dueAt"] == "2026-12-28T00:20:00.000Z" and g["mode"] == "customScheduled" and g["text"] == M1 and g["channelId"] == "tk1")
kontrol("girdide AI alani yok, kapak karesi var", not T.pb.ai_anahtarlari(g) and g["assets"][0]["video"]["metadata"] == {"thumbnailOffset": 0})
_, s = kos([satir(), satir(2)], h)
kontrol("ikinci kosu: tekrar gondermez", len(h.girdiler) == 2 and all(x["sonuc"] == "zaten var" for x in s["satirlar"]))
h, s = kos([satir()], planla=False)
kontrol("kuru: yukleme ve yazim yok", not h.girdiler and not h.yukleme and s["satirlar"][0]["sonuc"] == "siraya konacak")
h, s = kos([])
kontrol("bos plan: is yok", s["satirlar"] == [] and not h.girdiler)
h, s = kos([satir(tarih="2026-12-26", saat="13:20"), satir(2)])
kontrol("saati 30 dk'dan yakin satir gonderilmez, sonraki gider", "GONDERILMEDI" in s["satirlar"][0]["sonuc"] and len(h.girdiler) == 1)
eski = [gonderi(f"e{i}", f"eski {i}", "2026-12-20T00:20:00.000Z") for i in range(5)]
h, s = kos([satir()], Sahte(eski + [gonderi("e9", M1.upper(), "2026-12-01T00:20:00.000Z")]))
kontrol("ayni metin 3. sayfada: atlanir", not h.girdiler and s["satirlar"][0]["post_id"] == "e9" and s["okunan_gonderi"] == 6)
dolu = [gonderi(f"d{i}", f"dolu {i}", f"2027-01-0{i + 1}T00:20:00.000Z", "scheduled") for i in range(9)]
h, s = kos([satir(), satir(2)], Sahte(dolu))
kontrol("sirada 9: yalniz 1 satir, ikincisi bekler", len(h.girdiler) == 1 and "sira dolu" in s["satirlar"][1]["sonuc"])
bekler = [gonderi(f"b{i}", f"onay {i}", None, "needs_approval") for i in range(10)]
h, s = kos([satir()], Sahte(bekler))
kontrol("onay bekleyenler de sirada sayilir", not h.girdiler and "sira dolu" in s["satirlar"][0]["sonuc"])
h, s = kos([satir()], Sahte([gonderi("x", M1, "2026-12-28T00:20:00.000Z", "error", error={"message": "olmadi"})]))
kontrol("hatali gonderi yeniden denenmez, raporlanir", not h.girdiler and s["satirlar"][0]["durum"] == "error" and s["satirlar"][0]["hata"] == "olmadi")
h, s = kos([satir(tarih="2026-12-29")], Sahte([gonderi("x", M1, "2026-12-28T00:20:00.000Z", "scheduled")]))
kontrol("plan saati sonradan degisti: raporlanir, yazilmaz", not h.girdiler and s["satirlar"][0]["saat_farkli"] is True)

# --- plan kapilari
for ad, bek, ek in [("onay yok", "onay", {"onay": ""}), ("onay gelecekte", "onay", {"onay": "SERDAR_20261230"}),
                    ("onay baskasi", "onay", {"onay": "MERKEZ_20261226"}), ("onay gecersiz gun", "onay", {"onay": "SERDAR_20261399"}),
                    ("sha bicimi", "sha256", {"sha256": "abc"}), ("medya ust klasor", "medya", {"medya": "OFIS/../x.mp4"}),
                    ("medya mp4 degil", "medya", {"medya": "OFIS/x.mov"}), ("kapak", "kapak_ms", {"kapak_ms": "-1"}),
                    ("saat", "tarih/saat", {"saat": "24:10"}), ("tarih", "tarih/saat", {"tarih": "2026-02-30"}), ("sira", "sira", {"sira": "2"}),
                    ("metin bos", "metin bos", {"metin": " "}), ("metin uzun", "2200", {"metin": "a" * 2201}),
                    ("6 hashtag", "hashtag", {"metin": "x #a #b #c #d #e #f"}), ("uzun tire", "tire", {"metin": "Two signs \u2014 one"}),
                    ("link", "link", {"metin": "astroloveart.etsy.com"}), ("marka AstroLove", "marka", {"metin": "Made by AstroLove"}),
                    ("marka bosluklu", "marka", {"metin": "Made by Astro Love Art"}), ("AI ifadesi", "AI ifadesi", {"metin": "AI-generated art"}),
                    ("satilmayan urun", "satilmayan", {"metin": "Zodiac mug"}), ("premium", "yasak ifade", {"metin": "premium paper"})]:
    dur(ad, bek, [satir(**ek)])
kontrol("metin tam 2200 karakter ve 5 hashtag gecer", not T.metin_hatalari("a" * 2185 + " #a #b #c #d #e") and
        "AstroLoveArt" in M1 and not T.metin_hatalari(M1 + " @astroloveart #astroloveart"))
dur("ayni metin iki satir", "ayni metin", [satir(), satir(2, metin=M1.upper())])
dur("ayni dosya iki satir", "ayni dosya", [satir(), satir(2, sha256=satir()["sha256"])])
dur("zaman artan degil", "zaman artan", [satir(), satir(2, tarih="2026-12-28")])
dur("baslik farkli", "plan basligi", [], alan=["sira"])

# --- hesap kapilari
dur("anahtar yok", "BUFFER_API_KEY yok", [satir()], anahtar="")
dur("TikTok kanali yok", "0 TikTok", [satir()], Sahte(kanallar=[kanal("pinterest", "pk1")]))
dur("2 TikTok kanali", "2 TikTok", [satir()], Sahte(kanallar=[kanal("tiktok", "tk1"), kanal("tiktok", "tk2")]))
for a in ("isDisconnected", "isLocked", "isQueuePaused"):
    dur(f"kanal {a}", "kopuk", [satir()], Sahte(kanallar=[kanal("tiktok", "tk1", **{a: True})]))
dur("sinir okunamadi", "sira siniri", [satir()], Sahte(sinir=None))
dur("ayni dakikada baska gonderi", "ayni dakikada", [satir()], Sahte([gonderi("x", "baska", "2026-12-28T00:20:30.000Z", "scheduled")]))
dur("gonderi alani eksik", "okunamadi", [satir()], Sahte([{"id": "x", "status": "sent", "channelId": "tk1"}]))
dur("okuma semasi eksik", "okuma semasi", [satir()], Sahte(sema=dict(SEMA, Post=dict(SEMA["Post"], fields=[]))))
eksik = dict(SEMA, ShareMode=dict(SEMA["ShareMode"], enumValues=[{"name": "shareNow"}]))
dur("canli semada customScheduled yok", "sema", [satir()], Sahte(sema=eksik))

# --- dosya kapilari: hicbir sey yuklenmez
DRIVE["OFIS/TIKTOK/degisik.mp4"] = V2
dur("dosya onaylanandan farkli", "sha256 farkli", [satir(medya="OFIS/TIKTOK/degisik.mp4")])
dur("2. dosya bozuk: 1. de yuklenmez", "sha256 farkli", [satir(), satir(2, sha256="0" * 64)])
C2 = mp4(kutu(b"uuid", bytes.fromhex("d8fec3d61b0e483c92975828877ec481") + b"x"))
DRIVE["OFIS/TIKTOK/c2.mp4"] = C2
dur("kaynak damgali video", "metaverisi", [satir(medya="OFIS/TIKTOK/c2.mp4", sha256=hashlib.sha256(C2).hexdigest())])
for ad, o, bek in (("yatay video", (1920, 1080, 12), "9:16"), ("kucuk video", (360, 640, 12), "9:16"), ("2 sn video", (1080, 1920, 2.0), "sn")):
    OLCU[0] = o
    dur(ad, bek, [satir()])
OLCU[0] = (1080, 1920, 12.2)
dur("kapak karesi videonun disinda", "kapak karesi", [satir(kapak_ms="12200")])

# --- yazim sonrasi
for ad, bz in (("metin", {"text": "baska"}), ("saat", {"dueAt": "2026-12-28T03:20:00.000Z"}), ("durum", {"status": "draft"}), ("kanal", {"channelId": "tk2"})):
    dur(f"geri okumada {ad} farkli", "geri okuma", [satir(), satir(2)], Sahte(bozuk=bz), yazim=1)
dur("createPost reddi", "sinir doldu", [satir(), satir(2)], Sahte(yanit={"__typename": "LimitReachedError", "message": "sinir doldu"}), yazim=1)
h, izler = Sahte(patla=True), []
dur("yanit kayboldu", "basarisiz", [satir()], h, yazim=1, kaydet=lambda s: izler.append(json.loads(json.dumps(s))))
kontrol("yanit kayboldu: sonucta 'yanit bekleniyor'", izler[-1]["satirlar"][0]["sonuc"] == "gonderildi, yanit bekleniyor")
h.patla = None
_, s = kos([satir()], h)
kontrol("yanit kaybindan sonra yeni kosu: ikinci gonderi yok", len(h.girdiler) == 1 and s["satirlar"][0]["sonuc"] == "zaten var")
kontrol("anahtar sonucta yok", ANAHTAR not in json.dumps(izler))

# --- depodaki gercek plan ve ffprobe hatasi
kontrol("depodaki PLAN.csv gecerli", isinstance(T.plan_oku(KOK / "data/sosyal/tiktok/PLAN.csv", datetime.now(timezone.utc)), list))
try:
    GERCEK_OLC("/yok/yok.mp4")
    kontrol("olculemeyen video -> DUR", False)
except T.Hata:
    kontrol("olculemeyen video -> DUR", True)

kotu = [a for a, ok in SONUC if not ok]
print(f"{len(SONUC) - len(kotu)}/{len(SONUC)} PASS")
sys.exit(1 if kotu else 0)
