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

TK = T.KANAL_ID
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
    if d["onay"].startswith("SERDAR_") and d["onay"].count("_") == 1:
        d["onay"] += "_" + T.onay_kodu(d)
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
        self.kanallar = kanallar if kanallar is not None else [kanal("tiktok", TK), kanal("pinterest", "pk1")]
        self.defter = {}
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
            assert f["channelIds"] == [TK]
            uygun = [p for p in self.posts if p["status"] in f["status"]]
            i = int(v["a"] or 0)
            return self.d({"posts": {"edges": [{"node": p} for p in uygun[i:i + 2]],
                                     "pageInfo": {"hasNextPage": i + 2 < len(uygun), "endCursor": str(i + 2)}}})
        if "createPost" in q:
            g = v["i"]
            self.girdiler.append(g)
            if self.yanit:
                return self.d({"createPost": self.yanit})
            p = gonderi(f"post{len(self.girdiler)}", g["text"], g["dueAt"], "scheduled", channelId=g["channelId"], via="api")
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
    return dict({"id": pid, "text": metin, "dueAt": due, "status": durum, "channelId": TK, "externalLink": None, "error": None, "via": "network"}, **ek)


def drive(yol, hedef):
    Path(hedef).write_bytes(DRIVE[yol])


DEFTER = {}          # Drive'daki kayit defteri: {"v": metin}; yoksa dosya yok


def rclone(*a, **k):
    assert a[:2] == ("lsf", "gdrive:ASTROLOVE/SOSYAL"), a
    return "LINK_DURUM.json\n" + ("TIKTOK_KAYIT.json\n" if "v" in DEFTER else "")


T.ortak.drive_indir = drive
T.ortak.rclone = rclone
T.ortak.drive_oku = lambda y: DEFTER["v"]
T.ortak.drive_yaz = lambda y, m: DEFTER.update(v=m)
T.pb.time.sleep = lambda *_: None
OLCU = [(1080, 1920, 12.2, "h264")]
GERCEK_OLC = T.video_olc
T.video_olc = lambda y: OLCU[0]


def kontrol(ad, ok):
    SONUC.append((ad, bool(ok)))
    print(("PASS " if ok else "FAIL ") + ad)


def kos(satirlar, http=None, planla=True, simdi=SIMDI, anahtar=ANAHTAR, alan=None, kaydet=lambda s: None):
    if http is None:
        http = Sahte()
        DEFTER.clear()
    with tempfile.TemporaryDirectory() as d:
        y = Path(d) / "PLAN.csv"
        with open(y, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, alan or T.ALAN)
            w.writeheader()
            w.writerows(satirlar)
        return http, T.calis(y, planla, http, anahtar, simdi=simdi, kaydet=kaydet)


def dur(ad, bek, satirlar, http=None, yazim=0, **kw):
    http = http or Sahte()
    DEFTER.clear()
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
        g["dueAt"] == "2026-12-28T00:20:00.000Z" and g["mode"] == "customScheduled" and g["text"] == M1 and g["channelId"] == TK)
kontrol("girdide AI alani yok, kapak karesi var", not T.pb.ai_anahtarlari(g) and g["assets"][0]["video"]["metadata"] == {"thumbnailOffset": 0})
_, s = kos([satir(), satir(2)], h)
kontrol("ikinci kosu: tekrar gondermez", len(h.girdiler) == 2 and all(x["sonuc"] == "zaten var" for x in s["satirlar"]))
h, s = kos([satir()], planla=False)
kontrol("kuru: yukleme ve yazim yok", not h.girdiler and not h.yukleme and s["satirlar"][0]["sonuc"] == "siraya konacak")
h, s = kos([])
kontrol("bos plan: is yok", s["satirlar"] == [] and not h.girdiler)
GEC = datetime(2026, 12, 27, 23, 55, tzinfo=timezone.utc)     # Istanbul 28 Ara 02:55; satir 1'e 25 dk
h, s = kos([satir(), satir(2)], simdi=GEC)
kontrol("30 dk'dan yakin satir gonderilmez, bakim ister, sonraki gider", s["satirlar"][0]["bakim"] == "saati gecti" and len(h.girdiler) == 1)
h, s = kos([satir(tarih="2027-03-28")])
kontrol("60 gunden uzak bekler", not h.girdiler and "uzak" in s["satirlar"][0]["sonuc"])
eskiler = [gonderi(f"e{i}", f"eski {i}", "2026-12-20T00:20:00.000Z") for i in range(5)]


def sahte(*a, **k):
    DEFTER.clear()
    return Sahte(*a, **k)


h, s = kos([satir()], sahte(eskiler + [gonderi("e9", M1.upper(), "2026-12-01T00:20:00.000Z")]))
kontrol("ayni metin 3. sayfada: gonderilmez, bakim ister", not h.girdiler and "e9" in s["satirlar"][0]["bakim"] and s["okunan_gonderi"] == 6)
h, s = kos([satir(metin="Our caf\u00e9 story, AstroLoveArt")], sahte([gonderi("n", "Our cafe\u0301 story, AstroLoveArt", None)]))
kontrol("harf birlestirme farki (NFD) ayni metin sayilir", not h.girdiler)
dolu = [gonderi(f"d{i}", f"dolu {i}", f"2027-01-0{i + 1}T00:20:00.000Z", "scheduled") for i in range(9)]
h, s = kos([satir(), satir(2)], sahte(dolu))
kontrol("sirada 9: yalniz 1 satir, ikincisi bekler", len(h.girdiler) == 1 and "sira dolu" in s["satirlar"][1]["sonuc"])
for d in ("needs_approval", "sending"):
    h, s = kos([satir()], sahte([gonderi(f"b{i}", f"x {i}", None, d) for i in range(10)]))
    kontrol(f"{d} de sirada sayilir", not h.girdiler and "sira dolu" in s["satirlar"][0]["sonuc"])
h, s = kos([satir(), satir(2)], sahte([gonderi("x", "baska", "2026-12-28T00:20:30.000Z", "scheduled")]))
kontrol("ayni dakikada baska gonderi: o satir gitmez, digeri gider", "ayni dakikada" in s["satirlar"][0]["bakim"] and [g["text"] for g in h.girdiler] == [M2])
h, s = kos([satir(kapak_ms="1500")])
kontrol("kapak karesi milisaniye olarak aynen gider", h.girdiler[0]["assets"][0]["video"]["metadata"] == {"thumbnailOffset": 1500})

# --- kayit defteri: ayni dosya bir daha gitmez
h, s = kos([satir()])
kontrol("defterde post_id var", json.loads(DEFTER["v"])[satir()["sha256"]]["post_id"] == "post1")
_, s = kos([satir(metin="Bambaska metin, AstroLoveArt", saat="19:30")], h)
kontrol("plan metni + saati degisti: ikinci gonderi yok, bakim", len(h.girdiler) == 1 and "plandan farkli" in s["satirlar"][0]["bakim"])
h.posts[0].update(text="Buffer'da degisti", dueAt="2026-12-28T10:00:00.000Z")
_, s = kos([satir()], h)
kontrol("Buffer'da metin + saat degisti: ikinci gonderi yok, bakim", len(h.girdiler) == 1 and "plandan farkli" in s["satirlar"][0]["bakim"])
for d in ("draft", "needs_approval", "error"):
    h.posts[0].update(status=d)
    _, s = kos([satir()], h)
    kontrol(f"durum {d}: bakim ister", len(h.girdiler) == 1 and d in s["satirlar"][0]["bakim"])
h.posts[0].update(status="sent", text=M1, dueAt="2026-12-28T00:20:00.000Z")
_, s = kos([satir()], h, simdi=datetime(2026, 12, 29, tzinfo=timezone.utc))
kontrol("yayinlandi: temiz", s["satirlar"][0]["durum"] == "sent" and "bakim" not in s["satirlar"][0])
h.posts[0].update(status="scheduled")
_, s = kos([satir()], h, simdi=datetime(2026, 12, 29, tzinfo=timezone.utc))
kontrol("saati gecti, hala sirada: bakim", "hala scheduled" in s["satirlar"][0]["bakim"])
h.posts[0].update(status="sent", text="baska")
_, s = kos([satir()], h)
kontrol("yayinlanan metin farkli: bakim", "plandan farkli" in s["satirlar"][0]["bakim"])
h.posts.clear()
_, s = kos([satir()], h)
kontrol("Buffer'da silindi: geri gelmez", len(h.girdiler) == 1 and "yeniden gonderilmez" in s["satirlar"][0]["sonuc"] and s["satirlar"][0]["bakim"])

# --- plan kapilari
for ad, bek, ek in [("onay yok", "onay", {"onay": ""}), ("onay gelecekte", "onay", {"onay": "SERDAR_20261230"}),
                    ("onay baskasi", "onay", {"onay": "MERKEZ_20261226"}), ("onay gecersiz gun", "onay", {"onay": "SERDAR_20261399"}), ("onay kodsuz", "onay", {"onay": "SERDAR_20261226_"}),
                    ("onaydan sonra metin degisti", "ait degil", {"onay": satir()["onay"], "metin": "Yeni metin"}),
                    ("onaydan sonra saat degisti", "ait degil", {"onay": satir()["onay"], "saat": "04:20"}),
                    ("27 Ara satiri", "Studio", {"tarih": "2026-12-27"}),
                    ("sha bicimi", "sha256", {"sha256": "abc"}), ("medya ust klasor", "medya", {"medya": "OFIS/../x.mp4"}),
                    ("medya mp4 degil", "medya", {"medya": "OFIS/x.mov"}), ("kapak", "kapak_ms", {"kapak_ms": "-1"}),
                    ("saat", "tarih/saat", {"saat": "24:10"}), ("tarih", "tarih/saat", {"tarih": "2026-02-30"}), ("sira", "sira", {"sira": "2"}),
                    ("metin bos", "metin bos", {"metin": " "}), ("metin uzun", "2200", {"metin": "a" * 2201}),
                    ("6 hashtag", "hashtag", {"metin": "x #a #b #c #d #e #f"}), ("uzun tire", "tire", {"metin": "Two signs \u2014 one"}),
                    ("link", "link", {"metin": "astroloveart.etsy.com"}), ("marka AstroLove", "marka", {"metin": "Made by AstroLove"}),
                    ("marka bosluklu", "marka", {"metin": "Made by Astro Love Art"}), ("AI ifadesi", "AI ifadesi", {"metin": "AI-generated art"}),
                    ("satilmayan urun", "satilmayan", {"metin": "Zodiac mug"}), ("premium", "yasak ifade", {"metin": "premium paper"}),
                    ("etiket marka", "marka", {"metin": "x #AstroLove"}), ("mention marka", "marka", {"metin": "x @astrolove"}),
                    ("tireli marka", "marka", {"metin": "Astro-Love posters"}), ("cogul marka", "marka", {"metin": "AstroLoveArts"}),
                    ("linktr.ee", "link", {"metin": "linktr.ee/x"}), ("300 dpi", "yasak ifade", {"metin": "300 dpi file"}),
                    ("free preview", "yasak ifade", {"metin": "Get a free preview"}), ("omur", "omur", {"metin": "It lasts 100-200 years"}),
                    ("omur 2", "omur", {"metin": "fade resistant for 100 years"}), ("omur 3", "omur", {"metin": "Stays vivid for 75 years"}),
                    ("omur 4", "omur", {"metin": "up to 200 years of color"}), ("omur 5", "omur", {"metin": "It will last a hundred years"}),
                    ("gizli marka", "gorunmez", {"metin": "Astro\u200bLove"}), ("gizli premium", "gorunmez", {"metin": "pre\u00admium"}),
                    ("ZWJ ile gizli", "gorunmez", {"metin": "Astro\u200dLove"}),
                    ("onaydan sonra dosya degisti", "ait degil", {"onay": satir()["onay"], "sha256": "0" * 64}),
                    ("onaydan sonra gun degisti", "ait degil", {"onay": satir()["onay"], "tarih": "2026-12-29"}),
                    ("onaydan sonra kapak degisti", "ait degil", {"onay": satir()["onay"], "kapak_ms": "500"})]:
    dur(ad, bek, [satir(**ek)])
kontrol("metin tam 2200 karakter ve 5 hashtag gecer", not T.metin_hatalari("a" * 2185 + " #a #b #c #d #e") and
        "AstroLoveArt" in M1 and not T.metin_hatalari(M1 + " @astroloveart #astroloveart"))
kontrol("masum metin gecer", not any(T.metin_hatalari(m) for m in ("For astro lovers everywhere", "Together for 10-20 years",
        "Two hearts \u2764\ufe0f, one love \U0001F469\u200d\u2764\ufe0f\u200d\U0001F468", "Married 25 years ago")))
dur("ayni metin iki satir", "ayni metin", [satir(), satir(2, metin=M1.upper())])
dur("ayni dosya iki satir", "ayni dosya", [satir(), satir(2, sha256=satir()["sha256"])])
dur("zaman artan degil", "zaman artan", [satir(), satir(2, tarih="2026-12-28")])
dur("baslik farkli", "plan basligi", [], alan=["sira"])

# --- hesap kapilari
dur("anahtar yok", "BUFFER_API_KEY yok", [satir()], anahtar="")
dur("TikTok kanali yok", "0 TikTok", [satir()], Sahte(kanallar=[kanal("pinterest", "pk1")]))
dur("2 TikTok kanali", "2 TikTok", [satir()], Sahte(kanallar=[kanal("tiktok", TK), kanal("tiktok", "tk2")]))
for a in ("isDisconnected", "isLocked", "isQueuePaused"):
    dur(f"kanal {a}", "kopuk", [satir()], Sahte(kanallar=[kanal("tiktok", TK, **{a: True})]))
dur("baska TikTok hesabi", "bizim kayitli", [satir()], Sahte(kanallar=[kanal("tiktok", TK, name="baskasi")]))
dur("kanal kimligi farkli", "bizim kayitli", [satir()], Sahte(kanallar=[kanal("tiktok", "tk9")]))
dur("defter yok ama API gonderisi var", "kayit defteri yok", [satir()], Sahte([gonderi("x", "y", None, via="api")]))
dur("sinir okunamadi", "sira siniri", [satir()], Sahte(sinir=None))
dur("gonderi alani eksik", "okunamadi", [satir()], Sahte([{"id": "x", "status": "sent", "channelId": TK}]))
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
for ad, o, bek in (("yatay video", (1920, 1080, 12, "h264"), "9:16"), ("kucuk video", (360, 640, 12, "h264"), "9:16"), ("2 sn video", (1080, 1920, 2.0, "h264"), "sn"), ("11 dk video", (1080, 1920, 660.0, "h264"), "sn"),
                   ("eski codec", (1080, 1920, 12, "mpeg4"), "codec")):
    OLCU[0] = o
    dur(ad, bek, [satir()])
OLCU[0] = (1080, 1920, 12.2, "h264")
dur("kapak karesi videonun disinda", "kapak karesi", [satir(kapak_ms="12200")])

# --- yazim sonrasi
for ad, bz in (("metin", {"text": "baska"}), ("saat", {"dueAt": "2026-12-28T03:20:00.000Z"}), ("durum", {"status": "draft"}), ("kanal", {"channelId": "tk2"})):
    dur(f"geri okumada {ad} farkli", "geri okuma", [satir(), satir(2)], Sahte(bozuk=bz), yazim=1)
dur("createPost reddi", "sinir doldu", [satir(), satir(2)], Sahte(yanit={"__typename": "LimitReachedError", "message": "sinir doldu"}), yazim=1)
h, izler = Sahte(patla=True), []
dur("yanit kayboldu", "basarisiz", [satir()], h, yazim=1, kaydet=lambda s: izler.append(json.loads(json.dumps(s))))
kontrol("yanit kayboldu: sonucta 'belirsiz'", izler[-1]["satirlar"][0]["sonuc"] == "istek gonderiliyor, sonuc henuz belirsiz")
h.patla = None
_, s = kos([satir()], h)
kontrol("yanit kaybindan sonra: ikinci gonderi yok, metinden bulunur", len(h.girdiler) == 1 and s["satirlar"][0]["sonuc"] == "zaten var")
h.posts.clear()
_, s = kos([satir()], h)
kontrol("yanit kaybi + listede yok: yine gonderilmez", len(h.girdiler) == 1 and s["satirlar"][0]["bakim"])
h = sahte(yanit={"__typename": "LimitReachedError", "message": "dolu"})
try:
    kos([satir()], h)
except T.Hata:
    h.yanit = None
_, s = kos([satir()], h)
kontrol("acik ret sonrasi yeniden denenebilir", s["satirlar"][0]["sonuc"] == "sirada, geri okundu")
for ad, y in (("UnexpectedError", {"__typename": "UnexpectedError", "message": "?"}), ("RestProxyError", {"__typename": "RestProxyError", "message": "?"})):
    h = sahte(yanit=y)
    try:
        kos([satir()], h)
    except T.Hata:
        h.yanit = None
    _, s = kos([satir(metin="Baska metin, AstroLoveArt", saat="19:30")], h)
    kontrol(f"belirsiz {ad}: ayni dosya yeniden gitmez", len(h.girdiler) == 1 and s["satirlar"][0]["bakim"])
h = sahte()
asil = h.post
h.post = lambda url, json=None, **k: Yanit({}, 429) if json and "createPost" in json["query"] else asil(url, json=json, **k)
try:
    kos([satir()], h)
except T.Hata:
    pass
h.post = asil
_, s = kos([satir()], h)
kontrol("429 sonrasi yeniden denenebilir", s["satirlar"][0]["sonuc"] == "sirada, geri okundu")
DEFTER["v"] = "{}"
try:
    kos([satir(metin="Baska metin, AstroLoveArt", saat="19:30")], h)
    kontrol("bosalmis defter -> DUR", False)
except T.Hata as e:
    kontrol("bosalmis defter -> DUR", "defter eksik" in str(e) and len(h.girdiler) == 1)
DEFTER["v"] = "{bozuk"
try:
    kos([satir()], h)
    kontrol("bozuk defter -> DUR", False)
except T.Hata as e:
    kontrol("bozuk defter -> DUR", "bozuk" in str(e))
kontrol("anahtar sonucta yok", ANAHTAR not in json.dumps(izler))

# --- depodaki gercek plan ve ffprobe hatasi
kontrol("depodaki PLAN.csv gecerli", isinstance(T.plan_oku(KOK / "data/sosyal/tiktok/PLAN.csv", datetime.now(timezone.utc)), list))


def olc(akis, bicim=None):
    r = type("R", (), {"stdout": json.dumps({"streams": [akis], "format": bicim or {"duration": "9.0"}})})
    orj, T.subprocess.run = T.subprocess.run, lambda *a, **k: r
    try:
        return GERCEK_OLC("x")
    except T.Hata as e:
        return str(e)
    finally:
        T.subprocess.run = orj


AK = {"width": 1080, "height": 1920, "codec_name": "h264", "duration": "4.0", "sample_aspect_ratio": "1:1"}
kontrol("sure goruntuden olculur, sesten degil", olc(AK) == (1080, 1920, 4.0, "h264"))
kontrol("dondurulmus video -> DUR", "dondurme" in str(olc(dict(AK, side_data_list=[{"rotation": 90}]))))
kontrol("kare olmayan piksel -> DUR", "kare degil" in str(olc(dict(AK, sample_aspect_ratio="2:1"))))
buyuk, T.pb.VIDEO_MAX = T.pb.VIDEO_MAX, 10
dur("cok buyuk dosya", "buyuk", [satir()])
T.pb.VIDEO_MAX = buyuk
try:
    GERCEK_OLC("/yok/yok.mp4")
    kontrol("olculemeyen video -> DUR", False)
except T.Hata:
    kontrol("olculemeyen video -> DUR", True)



# --- main(): varsayilan yazmaz, cikis kodlari, cikti temiz
def ana(satirlar, http, *arg):
    import os
    with tempfile.TemporaryDirectory() as d:
        y, c = Path(d) / "P.csv", Path(d) / "S.json"
        with open(y, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, T.ALAN)
            w.writeheader()
            w.writerows(satirlar)
        os.environ["BUFFER_API_KEY"] = ANAHTAR
        requests.Session = lambda: http
        rc = T.main(["--plan", str(y), "--cikti", str(c), *arg])
        return rc, c.read_text() if c.exists() else ""


YIL = datetime.now(timezone.utc) + T.timedelta(days=5)
gun = max(YIL.strftime("%Y-%m-%d"), "2026-12-29")
yakin = satir(tarih=gun, onay="SERDAR_20261223")
h = sahte()
rc, c = ana([yakin], h)
kontrol("main varsayilan: yazmaz, cikis 0", rc == 0 and not h.girdiler and not h.yukleme and "siraya konacak" in c)
rc, c = ana([yakin], h, "--planla")
kontrol("main --planla: yazar, cikis 0", rc == 0 and len(h.girdiler) == 1 and "geri okundu" in c)
h.posts[0]["status"] = "error"
h.posts[0]["error"] = {"message": f"hata {ANAHTAR}"}
rc, c = ana([yakin], h)
kontrol("main bakim: cikis 2, anahtar maskeli", rc == 2 and ANAHTAR not in c and "***" in c)
rc, c = ana([yakin], sahte(kanallar=[]), "--planla")
kontrol("main DUR: cikis 1", rc == 1 and "0 TikTok" in c)
kontrol("main --onay-kodu: ag yok, cikis 0", ana([dict(yakin, onay="")], None, "--onay-kodu")[0] == 0)
orj, T.girdi_kur = T.girdi_kur, lambda *a: dict(orj(*a), metadata={"tiktok": {"isAiGenerated": True}})
dur("girdide AI alani", "AI/sentetik", [satir()])
T.girdi_kur = orj

# --- muzik ad satiri istisnasi (Merkez 24 Ara 2026): yalniz birebir ayni tek satir; baska hicbir link gecmez
CC = T.MUZIK_CC
CC_M = f"Two signs, one symbol. AstroLoveArt\n\n{CC}\n\n#zodiac"
kontrol("muzik ad satiri birebir: link hatasi yok", T.metin_hatalari(CC_M) == [])
h, s = kos([satir(metin=CC_M)])
kontrol("muzik ad satirli metin aynen gider", len(h.girdiler) == 1 and h.girdiler[0]["text"] == CC_M and "not" not in s["satirlar"][0])
for ad, m in (("sonuna ek", CC_M.replace(CC, CC + "/deed")), ("basina ek", CC_M.replace(CC, "x " + CC)), ("sonda bosluk", CC_M.replace(CC, CC + " ")),
              ("https'li", CC_M.replace("creativecommons", "https://creativecommons")), ("by-nc", CC_M.replace("/by/", "/by-nc/")),
              ("harf farki", CC_M.replace("Lark", "lark")), ("iki kez", CC_M + "\n" + CC), ("yalniz link", CC_M.replace(CC, "creativecommons.org/licenses/by/3.0")),
              ("yaninda baska link", CC_M + "\nastroloveart.etsy.com"), ("ayni satirda link", CC_M.replace(CC, CC + " etsy.com/x")),
              ("CR satir sonu", CC_M.replace(CC, CC + "\r"))):
    kontrol(f"muzik ad satiri {ad} -> link yasagi", any("link" in x for x in T.metin_hatalari(m)))

kotu = [a for a, ok in SONUC if not ok]
print(f"{len(SONUC) - len(kotu)}/{len(SONUC)} PASS")
sys.exit(1 if kotu else 0)
