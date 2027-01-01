#!/usr/bin/env python3
"""gunluk.py sahte testi. AG KAPALI; Drive, platformlar, Buffer ve ffprobe taklit. Kanal modulleri GERCEK calisir."""
import copy
import hashlib
import json
import socket
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests  # noqa: F401


def _yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _yok
socket.create_connection = _yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gunluk as G  # noqa: E402

SONUC, LOG = [], []
G.log = LOG.append


def kontrol(ad, ok):
    SONUC.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + ad)


GERCEK, ILAN = G.oku_json("PLAN.json"), G.oku_json("ILANLAR.json")["yayinda"]
KIYAS = G.oku_json("ILANLAR.json")["kiyas"]
kontrol("gercek plan gecer", G.plan_hatalari(GERCEK, ILAN, KIYAS) == [])
kontrol("kiyas listesi 78 poster", len(set(KIYAS["ilanlar"])) == 78 and (KIYAS["bas"], KIYAS["bitis"]) == ("2027-01-01", "2027-02-03"))


def boz(ad, bek, i=0, **ek):
    p = copy.deepcopy(GERCEK)
    p[i].update(ek)
    kontrol(f"kapi: {ad}", any(bek in y for y in G.plan_hatalari(p, ILAN)))


SOZ = {x["platform"]: i for i, x in enumerate(GERCEK) if x["zaman"].startswith("2026-12-31")}
boz("yayinda olmayan ilan", "yayindaki ilanlar", SOZ["pinterest"], ilan="999", link=G.LINK.format("999"))
boz("baska ilana link", "temiz linki", SOZ["pinterest"], link="https://www.etsy.com/listing/1")
boz("metinde link", "link var", SOZ["instagram"], metin="see etsy.com/shop")
boz("yasak soz", "yasak ifade", SOZ["threads"], metin="A premium poster")
boz("uzun tire", "", SOZ["threads"], metin="One \u2014 two")
boz("kisi adi", "kisi adi", SOZ["threads"], metin="Lena made this")
boz("Threads 500 karakter", "500", SOZ["threads"], metin="a " * 260)
boz("eksik pano", "pano", SOZ["pinterest"], pano="")
boz("gune ozel sozde son saati yok", "son saati zorunlu", SOZ["threads"], son="")
boz("son saati cok gec", "son saati", SOZ["threads"], son="2027-01-02 18:00")
for gun, bek in (("2027-02-03", True), ("2027-02-04", False)):
    pk = [dict(copy.deepcopy(GERCEK[SOZ["pinterest"]]), no=f"{gun.replace('-', '')}-pinterest", zaman=f"{gun} 18:00")]
    kontrol(f"kapi: kiyastaki poster {gun} {'gecmez' if bek else 'gecer'}", any("poster kiyasinda" in y for y in G.plan_hatalari(pk, ILAN, KIYAS)) == bek)
p2 = copy.deepcopy(GERCEK) + [dict(copy.deepcopy(GERCEK[SOZ["instagram"]]), no="20290101-instagram", zaman="2029-01-01 18:00")]
h2 = " ".join(G.plan_hatalari(p2, ILAN))
kontrol("kapi: ayni metin ve ayni dosya ikinci kez", "ayni metin" in h2 and "ayni dosya" in h2)
p3 = copy.deepcopy(GERCEK)
p3.insert(SOZ["instagram"] + 1, dict(p3[SOZ["instagram"]], metin="baska"))
kontrol("kapi: ayni gun ikinci paylasim, ayni urun art arda", all(y in " ".join(G.plan_hatalari(p3, ILAN)) for y in ("ayni gun", "art arda")))


# ---------------------------------------------------------------- akis
def kutu(t, g):
    return (len(g) + 8).to_bytes(4, "big") + t + g


def jpg(g, y, ic):
    return b"\xff\xd8\xff\xc0\x00\x11\x08" + y.to_bytes(2, "big") + g.to_bytes(2, "big") + b"\x03" + b"\x00" * 9 + b"\xff\xda\x00\x02" + ic


PLAN = [copy.deepcopy(GERCEK[i]) for i in SOZ.values()]
DRIVE = {}
DOSYA = {}
for x in PLAN:
    v = jpg(1000, 1500 if x["platform"] == "pinterest" else 1250, x["no"].encode()) if G.tur_medya(x) == "gorsel" else \
        kutu(b"ftyp", b"mp42\0\0\0\0isom") + kutu(b"mdat", x["no"].encode())
    x["medya"] = {"parcalar": [f"T/{x['no']}.a", f"T/{x['no']}.b"], "sha256": hashlib.sha256(v).hexdigest(), "bayt": len(v)}
    DOSYA[x["platform"]] = v
G.oku_json = lambda ad: PLAN if ad == "PLAN.json" else {"yayinda": ILAN, "kiyas": KIYAS}
SIMDI = datetime(2026, 12, 31, 19, 0, tzinfo=timezone.utc)
D = lambda ad: json.loads(DRIVE.get(f"{G.KLASOR}/{ad}", "{}"))  # noqa: E731


def rclone(*a, girdi=None, timeout=None):
    if a[0] == "lsf":
        return "".join(k.split("/")[-1] + "\n" for k in DRIVE if k.startswith(G.KLASOR + "/"))
    if a[0] == "copyto" and a[2].startswith("gdrive:"):
        DRIVE[a[2][7:]] = Path(a[1]).read_bytes()
    elif a[0] == "copyto":
        Path(a[2]).write_bytes(DRIVE[a[1][7:]])
    elif a[0] == "cat":
        if a[1][7:] not in DRIVE:
            raise G.Hata("yok")
        return DRIVE[a[1][7:]]
    elif a[0] == "rcat":
        DRIVE[a[1][7:]] = girdi
    return ""


G.ortak.rclone = rclone
G.T.video_olc = lambda y: (1080, 1920, 14.9, "h264")


def run(k, **a):
    if k[0] == "ffmpeg":
        Path(k[-1]).write_bytes(b"\xff\xd8k")
    return subprocess.CompletedProcess(k, 0, "aac\n", "")


subprocess.run = run
TOK = {"instagram": {"token": "TOKEN123", "ig_id": "7"}, "facebook": {"token": "TOKEN123", "page_id": "7"},
       "threads": {"token": "TOKEN123", "th_id": "7"}, "youtube": {"refresh_token": "TOKEN123", "kanal_id": "7"}}
G.kimlik.oku = lambda p: TOK[p]
import os  # noqa: E402
os.environ.update(YT_CLIENT_ID="cid", YT_CLIENT_SECRET="csecret1")


class Y:
    def __init__(self, j=None, kod=200, icerik=b"", bas=None):
        self.j, self.status_code, self.content, self.headers, self.text = j, kod, icerik, bas or {}, ""

    def json(self):
        return self.j


class O:
    """Platformlar: paylasilan gonderi hesapta gorunur. bozuk: {url parcasi: Y | Exception}."""
    def __init__(self, bozuk=None, var=None):
        self.b, self.g, self.yaz = bozuk or {}, var or {}, []

    def request(self, m, url, params=None, data=None, json=None, files=None, headers=None, timeout=None):
        for k, v in self.b.items():
            if k in f"{m} {url}":
                if isinstance(v, Exception):
                    raise v
                return v
        if "github.io" in url:
            return Y(icerik=next((v for v in DOSYA.values() if hashlib.md5(v).hexdigest() in url), b""))
        p = "instagram" if "graph.instagram" in url else "threads" if "threads.net" in url else "youtube" if "google" in url else "facebook"
        son = url.rsplit("/", 1)[-1]
        if son == "token":
            return Y({"access_token": "ERISIM12"})
        if son == "me":
            return Y({"id": "7", "user_id": "7", "username": "a"})
        if son == "channels":
            return Y({"items": [{"id": "7", "snippet": {"title": "a"}, "contentDetails": {"relatedPlaylists": {"uploads": "U"}}}]})
        if son == "playlistItems":
            return Y({"items": [{"snippet": {"resourceId": {"videoId": "v"}, "title": t}} for t in self.g.get(p, [])]})
        if m == "GET" and son in ("media", "threads", "posts"):
            return Y({"data": [{"id": "1", "caption": t, "text": t, "message": t} for t in self.g.get(p, [])]})
        if m == "GET" and son == "kap":
            return Y({"status": "FINISHED", "status_code": "FINISHED"})
        if m == "POST" and son in ("media", "threads"):
            self.son = data.get("caption") or data.get("text")
            return Y({"id": "kap"})
        if m == "POST" and son == "video_reels":
            if data["upload_phase"] == "finish":
                self.son = data["description"]
                self._ek(p)
            return Y({"video_id": "no9", "success": True})
        if "video-upload" in url:
            return Y({"success": True})
        if m == "POST" and son in ("media_publish", "threads_publish"):
            self._ek(p)
            return Y({"id": "no9"})
        if son == "videos" and m == "POST":
            self.son = json["snippet"]["title"]
            return Y({}, bas={"Location": "https://upload.googleapis.com/x"})
        if m == "PUT":
            self._ek(p)
            return Y({"id": "no9"})
        if m == "GET" and son == "commentThreads":
            return Y({"items": [{"snippet": {"topLevelComment": {"snippet": {"publishedAt": "z", "textDisplay": "GIZLI yt", "authorDisplayName": "AD SOYAD", "authorChannelId": {"value": "b"}}}}}]})
        if m == "GET" and son in ("comments", "conversation"):
            return Y({"data": [{"text": "=GIZLI", "message": "=GIZLI", "timestamp": "z", "created_time": "z", "from": {"id": "9", "name": "AD SOYAD"}, "username": "AD SOYAD"},
                               {"text": None, "message": None, "from": {"id": "7"}, "is_reply_owned_by_me": True}]})
        if son == "comments":
            return Y({"id": "c"})
        if son == "set":
            return Y({"items": [1]})
        if son == "videos":
            return Y({"items": [{"snippet": {"title": self.g[p][-1]}, "status": {"uploadStatus": "processed", "privacyStatus": "public"}}]})
        t = self.g[p][-1]
        return Y({"permalink": "https://x/1", "permalink_url": "/reel/1", "caption": t, "text": t, "description": t, "status": {"video_status": "ready"}})

    def _ek(self, p):
        self.yaz.append(p)
        self.g.setdefault(p, []).append(self.son)


def sifirla(onayli=True):
    DRIVE.clear()
    LOG.clear()
    for x in PLAN:
        v = DOSYA[x["platform"]]
        DRIVE[x["medya"]["parcalar"][0]], DRIVE[x["medya"]["parcalar"][1]] = v[:20], v[20:]
    if onayli:
        os.environ["SOSYAL_ONAY_KAPISI"] = "serdar"
        assert G.main(["onayla", "--satirlar", "hepsi"]) == 0, LOG


BUF = []
GERCEK_TT, GERCEK_PIN = G.tiktok_gonder, G.pin_gonder


def sahte_tt(http, a, x, yerel, simdi, dizin):
    BUF.append("tiktok")
    return "b1"


def sahte_pin(b, x, yerel, simdi, once):
    once()
    BUF.append("pinterest")
    return "b2"


G.tiktok_gonder, G.pin_gonder = sahte_tt, sahte_pin
DURUM = {}
G.pb.Buffer.durum = lambda self, i: DURUM.get(i, {"status": "scheduled"})


def kos(o, simdi=SIMDI):
    LOG.clear()
    with tempfile.TemporaryDirectory() as d:
        return G.paylas(G.ortak.Http(o, uyku=lambda s: None), d, "ANAHTAR1234", simdi, uyku=lambda s: None)


sifirla(False)
o = O()
kontrol("onaysiz hicbir sey gitmez", kos(o) == 0 and not o.yaz and not BUF and not D(G.KAYIT_AD))
os.environ["SOSYAL_ONAY_KAPISI"] = ""
kontrol("onay kapisi olmadan onay yazilmaz", G.main(["onayla", "--satirlar", "hepsi"]) == 1 and not D(G.ONAY_AD))

sifirla()
o = O()
rc = kos(o)
k = D(G.KAYIT_AD)
kontrol("onayli alti satir gider, geri okunur", rc == 0 and sorted(o.yaz) == ["facebook", "instagram", "threads", "youtube"] and sorted(BUF) == ["pinterest", "tiktok"]
        and all(v["durum"] == "tamam" and v["okundu"] for v in k.values() if v["platform"] in G.MODUL) and len(k) == 6)
n = len(o.yaz), len(BUF)
kontrol("ikinci kosu hicbir seyi yeniden gondermez", kos(o) == 0 and (len(o.yaz), len(BUF)) == n)
once = DRIVE[f"{G.KLASOR}/{G.KAYIT_AD}"]
DURUM.update(b1={"status": "sent", "externalLink": "https://t/1"}, b2={"status": "sent", "externalLink": "https://t/2"})
rc = G.olc(G.ortak.Http(o, uyku=lambda s: None), "ANAHTAR1234", SIMDI)
kontrol("olc deftere yazmaz", rc == 0 and DRIVE[f"{G.KLASOR}/{G.KAYIT_AD}"] == once and any("https://t/1" in str(y) for y in LOG))
ad = next(y for y in DRIVE if "GUNLUK_YORUM" in y)
kontrol("yorumlar yalniz okunur: metin Drive'da, gunlukte yalniz sayi, ad hicbir yerde yok", DRIVE[ad].count("gelen") == 4 and DRIVE[ad].count("bizim") == 3 and "'=GIZLI" in DRIVE[ad]
        and "AD SOYAD" not in DRIVE[ad] + str(LOG) and "GIZLI" not in str(LOG) and "gelen 1, bizim 1" in str(LOG) and (len(o.yaz), len(BUF)) == n)
o.b = {"GET https://graph.instagram.com/v27.0/no9/comments": Y({"error": {"message": "izin yok"}}, 403)}
kontrol("yorum izni yoksa olcum surer", G.olc(G.ortak.Http(o, uyku=lambda s: None), "ANAHTAR1234", SIMDI) == 0 and "OKUNAMADI" in DRIVE[ad] and DRIVE[ad].count("gelen") == 3)
kontrol("izin hatasi platformu birakir, tekil hata birakmaz", "platform bu kosuda birakildi" in DRIVE[ad])
o.b = {"GET https://graph.instagram.com/v27.0/no9/comments": Y({"error": {"message": "yok"}}, 404)}
G.olc(G.ortak.Http(o, uyku=lambda s: None), "ANAHTAR1234", SIMDI)
kontrol("404 platformu birakmaz", "OKUNAMADI" in DRIVE[ad] and "birakildi" not in DRIVE[ad])
o.b, asil = {}, G.ortak.drive_yaz


def yorumda_hata(yol, veri):
    if "YORUM" in yol:
        raise RuntimeError("GIZLI")
    return asil(yol, veri)


G.ortak.drive_yaz = yorumda_hata
LOG.clear()
kontrol("yorum dosyasi yazilamazsa olcum yine PASS", G.olc(G.ortak.Http(o, uyku=lambda s: None), "ANAHTAR1234", SIMDI) == 0 and "GIZLI" not in str(LOG) and "yorum: OKUNAMADI" in str(LOG))
G.ortak.drive_yaz = asil
DURUM.update(b1={"status": "sent", "externalLink": "https://t/1"}, b2={"status": "error", "error": {"message": "red"}})
rc = kos(o)
k = D(G.KAYIT_AD)
kontrol("Buffer sonucu okunur: link ve hata uyarisi", rc == 1 and k["20261231-tiktok"]["link"] == "https://t/1" and k["20261231-pinterest"]["durum"] == "hata"
        and any("GUNLUK_HATA" in y for y in DRIVE))
DURUM.clear()

sifirla()
BUF.clear()
eski = PLAN[0]["metin"]
for x in PLAN:
    x["metin"] += "\nnew"
o = O()
kontrol("onaydan sonra degisen icerik gitmez", kos(o) == 0 and not o.yaz and not BUF)
for x in PLAN:
    x["metin"] = x["metin"][:-4]
assert PLAN[0]["metin"] == eski

for ad, bozuk, pl, kilit in (("IG yayin istegi zaman asimi", {"media_publish": TimeoutError()}, "instagram", True),
                             ("IG kapsayici reddi", {"POST https://graph.instagram.com/v27.0/7/media": Y({"error": {"message": "x"}}, 400)}, "instagram", False),
                             ("Threads yayin istegi zaman asimi", {"threads_publish": TimeoutError()}, "threads", True),
                             ("YouTube yukleme kopmasi", {"PUT ": TimeoutError()}, "youtube", True)):
    sifirla()
    o = O(bozuk)
    rc, k = kos(o), D(G.KAYIT_AD)
    o.b = {}
    onceki = list(o.yaz)
    kos(o)
    kontrol(f"{ad}: obur platformlar gider, {'kilitli kalir' if kilit else 'sonraki kosuda yeniden denenir'}",
            rc == 1 and len(onceki) == 3 and pl not in onceki and (f"20261231-{pl}" in k) == kilit and (pl in o.yaz) == (not kilit))

sifirla()
o = O(var={"instagram": [next(x for x in PLAN if x["platform"] == "instagram")["metin"]]})
kontrol("hesapta ayni metin varsa DUR", kos(o) == 1 and "instagram" not in o.yaz)
for _ in range(4):
    son = kos(o)
kontrol("kalan satir en cok 3 kez denenir, sonra susar", son == 0 and D(G.DENEME_AD)["20261231-instagram"]["sayi"] == 3)

sifirla()
DRIVE[next(x for x in PLAN if x["platform"] == "youtube")["medya"]["parcalar"][1]] = b"degisti"
o = O()
kontrol("dosya degismisse gitmez", kos(o) == 1 and "youtube" not in o.yaz and len(o.yaz) == 3)
sifirla()
o = O()
kontrol("20 saatten cok geciken gitmez, bildirilir", kos(o, SIMDI + timedelta(days=2)) == 1 and not o.yaz
        and all(v["durum"] == "kacti" for v in D(G.KAYIT_AD).values()))
sifirla()
o = O()
kontrol("gune ozel satir son saatinden sonra gitmez, obur ikisi gider", kos(o, G.zaman({"zaman": "2027-01-01 05:10"})) == 1 and sorted(o.yaz) == ["instagram", "youtube"]
        and {n for n, v in D(G.KAYIT_AD).items() if v["durum"] == "kacti"} == {f"20261231-{y}" for y in ("facebook", "threads", "tiktok")})
TKY, TSHA = f"{G.T.KAYIT_KLASOR}/{G.T.KAYIT_AD}", next(x for x in PLAN if x["platform"] == "tiktok")["medya"]["sha256"]


def tt_hata(n, defter=None):
    """Ilk n cagri zaman asimi; defter verilirse istek gitmis gibi TikTok defterine niyet yazilir."""
    CAG = []

    def f(*a):
        CAG.append(1)
        if len(CAG) <= n:
            if defter:
                DRIVE[TKY] = json.dumps(defter)
            raise G.Hata("Buffer API istegi basarisiz (ReadTimeout)", belirsiz=bool(defter))
        return "b1"
    G.tiktok_gonder = f
    return CAG


ESKI = {"0" * 64: {"post_id": "e"}}
sifirla()
DRIVE[TKY], CAG = json.dumps(ESKI), tt_hata(1)
kontrol("TikTok okuma istegi takilirsa ayni kosuda yeniden denenir", kos(O()) == 0 and len(CAG) == 2 and D(G.KAYIT_AD)["20261231-tiktok"]["durum"] == "sirada")
sifirla()
DRIVE[TKY], CAG = json.dumps(ESKI), tt_hata(9)
kontrol("TikTok hic gitmediyse kilit kalmaz", kos(O()) == 1 and len(CAG) == 3 and "20261231-tiktok" not in D(G.KAYIT_AD))
sifirla()
CAG = tt_hata(1, {**ESKI, TSHA: {"post_id": None}})
DRIVE[TKY] = json.dumps(ESKI)
rc = kos(O())
kontrol("TikTok istegi gitmis olabilirse kilitli kalir, yeniden denenmez", rc == 1 and len(CAG) == 1 and D(G.KAYIT_AD)["20261231-tiktok"]["durum"] == "niyet"
        and kos(O()) == 0 and len(CAG) == 1)
DRIVE[TKY] = "bozuk"
kontrol("TikTok defteri okunamazsa kilit acilmaz", not G.tiktok_gitmedi(TSHA))
del DRIVE[TKY]
kontrol("TikTok defteri yoksa kilit acilmaz", not G.tiktok_gitmedi(TSHA))
sifirla()
DRIVE[TKY], CAG = json.dumps(ESKI), tt_hata(0)
DRIVE[f"{G.KLASOR}/{G.KAYIT_AD}"] = json.dumps({"20261231-tiktok": {"kod": "x", "durum": "niyet", "platform": "tiktok", "sha256": TSHA, "bildirildi": True}})
kontrol("onceki kosudan kilitli kalan TikTok satiri, istek gitmediyse acilir ve gider", kos(O()) == 0 and len(CAG) == 1 and D(G.KAYIT_AD)["20261231-tiktok"]["durum"] == "sirada")
del DRIVE[TKY]
G.tiktok_gonder = sahte_tt
sifirla()
o = O()
GB, G.buffer_izle = G.buffer_izle, lambda *a: 1 / 0
kontrol("Buffer okunamazsa obur platformlar durmaz, hata bildirilir", kos(o) == 1 and len(o.yaz) == 4)
G.buffer_izle = GB
sifirla()
o = O()
OG, G.geri_oku = G.geri_oku, lambda *a: {}["yok"]
kontrol("beklenmeyen hata obur platformu durdurmaz, ikinci kez paylasilmaz", kos(o) == 1 and len(o.yaz) == 4 and kos(o) == 0 and len(o.yaz) == 4)
G.geri_oku = OG
sifirla()
o, BUF[:] = O(), []
kontrol("saatinden once yalniz Buffer satirlari siraya girer", kos(o, SIMDI - timedelta(days=1)) == 0 and not o.yaz and sorted(BUF) == ["pinterest", "tiktok"])
sifirla()
DRIVE[f"{G.KLASOR}/{G.KAYIT_AD}"] = "bozuk"
o = O()
try:
    kos(o)
    ok = False
except G.Hata:
    ok = not o.yaz
kontrol("bozuk defterde hicbir sey gitmez", ok)

# TikTok: hazir arac cagrisi; Pinterest: girdi gercek semaya uygun
sifirla()
CAGRI = {}


def calis(yol, planla, oturum, anahtar):
    CAGRI["plan"] = G.T.plan_oku(yol, datetime.now(timezone.utc) if False else SIMDI)
    return {"satirlar": [{"post_id": "p1", "sonuc": "sirada, geri okundu"}]}


G.T.calis = calis
tt = next(x for x in PLAN if x["platform"] == "tiktok")
with tempfile.TemporaryDirectory() as d:
    y = G.medya_indir(tt, d)
    pid = GERCEK_TT(G.ortak.Http(O()), "A", tt, y, SIMDI, d)
c = CAGRI["plan"][0]
kontrol("TikTok satiri hazir aracin plan kapisindan gecer, dosya birlesik, saat ileri", pid == "p1" and DRIVE[c["medya"]] == DOSYA["tiktok"] and c["zaman"] >= SIMDI + timedelta(minutes=44))
SEMA = json.loads((G.H.KOK / "data/sosyal/buffer/SEMA_CREATEPOST_20261216.json").read_text())["turler"]
pin = next(x for x in PLAN if x["platform"] == "pinterest")
tip = {"kind": "NON_NULL", "ofType": {"kind": "INPUT_OBJECT", "name": "CreatePostInput"}}
g1, g2 = G.pin_girdi(pin, "k", "p", "0" * 24, SIMDI), G.pin_girdi(pin, "k", "p", "0" * 24, SIMDI - timedelta(days=1))
kontrol("pin girdisi semaya uygun; vadesi gecmis hemen, ileri tarihli zamanli",
        not G.pb.sema_hatalari(g1, tip, SEMA.get) and not G.pb.sema_hatalari(g2, tip, SEMA.get) and g1["mode"] == "shareNow" and g2["mode"] == "customScheduled" and g2["dueAt"])

# medya deposu
sifirla()
with tempfile.TemporaryDirectory() as d:
    (Path(d) / "m/yayin").mkdir(parents=True)
    eski = Path(d) / "m/yayin" / ("a" * 32 + ".mp4")
    baska = Path(d) / "m/yayin" / ("b" * 32 + ".mp4")
    eski.write_bytes(b"1"), baska.write_bytes(b"1")
    (Path(d) / "agac").write_text(json.dumps({"truncated": False, "tree": [{"type": "blob", "path": "x", "size": 5}]}))
    G.medya_koy(PLAN, d, Path(d) / "m", Path(d) / "agac", {"q": {"kod": "1", "durum": "tamam", "genel": f"yayin/{'a' * 32}.mp4"}})
    kalan = {f.name for f in (Path(d) / "m/yayin").iterdir()}
kontrol("medya: IG ve Threads dosyasi konur, yalniz kendi paylasilmis dosyasi silinir", len(kalan) == 3 and baska.name in kalan and eski.name not in kalan)

import yaml  # noqa: E402
W = yaml.safe_load((G.H.KOK / ".github/workflows/gunluk-paylasim.yml").read_text())["jobs"]
kontrol("is akisi: onay isi sosyal-onay ortaminda, paylas onaya bagli, kilit yalniz paylasta", W["onay"]["environment"] == "sosyal-onay" and "onay" in W["paylas"]["needs"]
        and "concurrency" in W["paylas"] and "concurrency" not in W["onay"])
print(f"{sum(SONUC)}/{len(SONUC)} PASS")
sys.exit(0 if all(SONUC) else 1)
