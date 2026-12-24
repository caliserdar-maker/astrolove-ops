#!/usr/bin/env python3
"""hikaye_film sahte testi. AG KAPALI (socket + alt surec); Drive, Instagram, YouTube ve ffprobe taklit. Kanal modulleri GERCEK calisir."""
import hashlib
import json
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import requests  # noqa: F401 - ssl, socket sinifini yuklenirken ister; ag bundan sonra kapanir


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag / alt surec acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hikaye_film as H  # noqa: E402

YML = (H.KOK / ".github/workflows/hikaye-film.yml").read_text()
GERCEK = H.veri()
SONUC = []


def kontrol(ad, ok):
    SONUC.append((ad, bool(ok)))
    print(("PASS " if ok else "FAIL ") + ad)


def kutu(tip, g):
    return (len(g) + 8).to_bytes(4, "big") + tip + g


def mp4(ic, ek=b""):
    return kutu(b"ftyp", b"mp42\x00\x00\x00\x00isommp42") + ek + kutu(b"mdat", ic * 20)


FILM = {a: mp4(a.encode()) for a in ("instagram", "youtube", "tiktok")}
VERI = dict(GERCEK, filmler={a: {"bayt": len(v), "sha256": hashlib.sha256(v).hexdigest()} for a, v in FILM.items()}, parca=2)
H.veri = lambda: VERI
DRIVE = {}


def drive_sifirla(kayit=None):
    DRIVE.clear()
    for a, v in FILM.items():
        DRIVE[f"{VERI['drive_klasor']}/film_{a}.p0"], DRIVE[f"{VERI['drive_klasor']}/film_{a}.p1"] = v[:30], v[30:]
    DRIVE["ASTROLOVE/TEMP/SOSYAL_INSTAGRAM_TOKEN.json"] = json.dumps({"token": "IGSIR123456", "ig_id": "77"})
    DRIVE["ASTROLOVE/TEMP/SOSYAL_YOUTUBE_TOKEN.json"] = json.dumps({"refresh_token": "YTSIR123456", "kanal_id": "UC1"})
    if kayit is not None:
        DRIVE[DEFTER] = json.dumps(kayit)


DEFTER = f"{H.KAYIT_KLASOR}/{H.KAYIT_AD}"


def rclone(*a, girdi=None, timeout=None):
    if a[0] == "lsf":
        assert a[1] == "gdrive:ASTROLOVE/SOSYAL", a
        return "".join(k.split("/")[-1] + "\n" for k in DRIVE if k.startswith("ASTROLOVE/SOSYAL/"))
    if a[0] == "copyto" and a[2].startswith("gdrive:"):
        DRIVE[a[2][7:]] = Path(a[1]).read_bytes()
        return ""
    if a[0] == "copyto":
        Path(a[2]).write_bytes(DRIVE[a[1][7:]])
        return ""
    if a[0] == "cat":
        return DRIVE[a[1][7:]]
    if a[0] == "rcat":
        DRIVE[a[1][7:]] = girdi
        return ""
    raise AssertionError(a)


H.ortak.rclone = rclone
OLCU, SES = [(1080, 1920, 14.9, "h264")], ["aac\n"]
H.T.video_olc = lambda y: OLCU[0]


def run(k, **a):
    if k[0] == "ffprobe":
        return subprocess.CompletedProcess(k, 0, SES[0], "")
    if k[0] == "ffmpeg":
        Path(k[-1]).write_bytes(b"\xff\xd8kapak")
        return subprocess.CompletedProcess(k, 0, "", "")
    raise AssertionError(k)


H.subprocess.run = run
H.log = lambda m: LOG.append(m)
LOG = []


class Yanit:
    def __init__(self, j=None, kod=200, icerik=b"", basliklar=None):
        self._j, self.status_code, self.content, self.headers, self.text = j, kod, icerik, basliklar or {}, ""

    def json(self):
        if self._j is None:
            raise ValueError
        return self._j


class Oturum:
    """Instagram ve YouTube'un bilinen davranisi: paylasilan kayit listede ve tek okumada geri gelir."""

    def __init__(self, bozuk=None, ig=(), yt=(), yt_durum="public", yt_islem="processed", hesap="77", genel=FILM["instagram"]):
        self.bozuk, self.ig, self.yt = bozuk or {}, list(ig), list(yt)
        self.yt_durum, self.yt_islem, self.hesap, self.genel = yt_durum, yt_islem, hesap, genel
        self.yazim, self.kap = [], None

    def request(self, yontem, url, params=None, data=None, json=None, files=None, headers=None, timeout=None):
        u, p = url.split("?")[0], params or {}
        for parca, y in self.bozuk.items():
            if parca in f"{yontem} {u}":
                if isinstance(y, Exception):
                    raise y
                return y
        if u.startswith(H.M.MEDIA_BASE):
            return Yanit(icerik=self.genel)
        if "graph.instagram.com" in u:
            if u.endswith("/me"):
                return Yanit({"user_id": self.hesap, "username": "astroloveart"})
            if u.endswith("/77/media") and yontem == "GET":
                return Yanit({"data": self.ig})
            if u.endswith("/77/media"):
                self.kap = data
                return Yanit({"id": "kap1"})
            if u.endswith("/kap1"):
                return Yanit({"status_code": "FINISHED"})
            if u.endswith("/media_publish"):
                self.yazim.append(("instagram", self.kap))
                self.ig.append({"id": "ig9", "caption": self.kap["caption"], "permalink": "https://www.instagram.com/reel/abc/"})
                return Yanit({"id": "ig9"})
            return Yanit(dict(next(x for x in self.ig if u.endswith("/" + x["id"])), media_product_type="REELS"))
        if u.endswith("/token"):
            return Yanit({"access_token": "YTERISIM1234"})
        if u.endswith("/channels"):
            return Yanit({"items": [{"id": "UC1", "snippet": {"title": "AstroLoveArt"}, "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]})
        if u.endswith("/playlistItems"):
            return Yanit({"items": [{"snippet": {"title": t, "resourceId": {"videoId": i}}} for i, t in self.yt]})
        if "/upload/youtube/v3/videos" in u:
            self.govde = json
            return Yanit({}, basliklar={"Location": "https://yukle/1"})
        if u == "https://yukle/1":
            self.yazim.append(("youtube", self.govde, data))
            self.yt.append(("yt9", self.govde["snippet"]["title"]))
            return Yanit({"id": "yt9"})
        if "/thumbnails/set" in u:
            return Yanit({"items": [{}]})
        if u.endswith("/videos"):
            return Yanit({"items": [{"snippet": {"title": dict(self.yt)[p["id"]]}, "status": {"privacyStatus": self.yt_durum, "uploadStatus": self.yt_islem}}]})
        raise AssertionError((yontem, u))


H.youtube.os.environ.update(YT_CLIENT_ID="istemci", YT_CLIENT_SECRET="ISTEMCISIR1")


def kos(pl, o, d=None):
    d = d or tempfile.mkdtemp()
    for a, v in FILM.items():
        H.film_yolu(d, a).write_bytes(v)
    return H.yayinla(H.ortak.Http(o, uyku=lambda *_: None), pl, d, uyku=lambda *_: None)


def dur(ad, bek, f, *a):
    try:
        f(*a)
    except H.Hata as e:
        kontrol(f"{ad} -> DUR ({str(e)[:70]})", bek in str(e))
    else:
        kontrol(f"{ad} -> DUR bekleniyordu, gecti", False)


# --- gercek metinler ve veri dosyasi
for pl in H.PLATFORM:
    m = GERCEK["metin"][pl]
    H.metin_denetle(pl, m)
    kontrol(f"{pl} metni kapidan gecer; muzik satiri tam", H.T.MUZIK_CC in m.split("\n"))
    dur(f"{pl} muzik satiri yok", "muzik", H.metin_denetle, pl, m.replace(H.T.MUZIK_CC, ""))
    dur(f"{pl} muzik satiri degismis", "muzik", H.metin_denetle, pl, m.replace("CC BY 3.0", "CC BY 4.0"))
    dur(f"{pl} baska link", "link", H.metin_denetle, pl, m + "\nhttps://etsy.com/shop/x")
    dur(f"{pl} yasak ifade", "yasak", H.metin_denetle, pl, m + "\npremium paper")
    dur(f"{pl} 6 etiket", "hashtag", H.metin_denetle, pl, m + " #a #b #c #d")
dur("Instagram'da ilan linki", "link", H.metin_denetle, "instagram", GERCEK["metin"]["instagram"] + "\n" + H.YT_LINK)
dur("YouTube ilan linki baska ilan", "ilan linki", H.metin_denetle, "youtube", GERCEK["metin"]["youtube"].replace("4570226386", "4570226387"))
kontrol("ilan Boga-Basak", "4570226386,TAURUS_VIRGO" in (H.KOK / "data/pod/pod78_ids.csv").read_text())
kontrol("etiketler 500 karakterden kisa", len(GERCEK["yt_etiket"]) < 450)

# --- hazirla
drive_sifirla()
with tempfile.TemporaryDirectory() as d:
    H.hazirla(d, True)
    kontrol("hazirla: birlesik dosyalar ayni, TikTok filmi Drive'da", all(H.film_yolu(d, a).read_bytes() == v for a, v in FILM.items())
            and DRIVE[f"{VERI['drive_klasor']}/film_tiktok.mp4"] == FILM["tiktok"] and not list(Path(d).glob("*.p*")))
drive_sifirla()
DRIVE[f"{VERI['drive_klasor']}/film_youtube.p1"] += b"x"
dur("parca bozuk", "onaylanan film degil", H.hazirla, tempfile.mkdtemp(), False)
drive_sifirla()
OLCU[0] = (1080, 1350, 14.9, "h264")
dur("olcu yanlis", "1080x1350", H.hazirla, tempfile.mkdtemp(), False)
OLCU[0] = (1080, 1920, 14.9, "h264")
SES[0] = ""
dur("sessiz film", "AAC", H.hazirla, tempfile.mkdtemp(), False)
SES[0] = "aac\n"
kirli = mp4(b"x", ek=kutu(b"uuid", bytes.fromhex("d8fec3d61b0e483c92975828877ec481") + b"c2pa"))
y = Path(tempfile.mkdtemp()) / "k.mp4"
y.write_bytes(kirli)
dur("C2PA damgali film", "metaverisi", H.film_denetle, y, {"bayt": len(kirli), "sha256": hashlib.sha256(kirli).hexdigest()})

# --- yayinla: bilinen PASS
drive_sifirla()
o = Oturum()
kontrol("Instagram paylasildi, link okundu", kos("instagram", o) == "https://www.instagram.com/reel/abc/" and len(o.yazim) == 1)
md5 = hashlib.md5(FILM["instagram"]).hexdigest()
kontrol("Instagram istegi: reel, metin aynen, adres md5'li, AI alani yok", o.kap == {"media_type": "REELS", "caption": VERI["metin"]["instagram"],
        "video_url": f"{H.M.MEDIA_BASE}/yayin/{md5}.mp4"})
kontrol("YouTube paylasildi, link okundu", kos("youtube", o) == "https://www.youtube.com/shorts/yt9" and len(o.yazim) == 2)
g = o.yazim[1][1]
kontrol("YouTube istegi: herkese acik, metin aynen, film bayt bayt", g["status"]["privacyStatus"] == "public" and g["snippet"]["description"] == VERI["metin"]["youtube"]
        and o.yazim[1][2] == FILM["youtube"])
k = json.loads(DRIVE[DEFTER])
kontrol("defter: ikisi de tamam, no ve link var", all(k[p]["durum"] == "tamam" and k[p]["no"] and k[p]["link"] for p in H.PLATFORM))
kos("instagram", o), kos("youtube", o)
kontrol("ikinci kosu: tekrar paylasmaz", len(o.yazim) == 2)

# --- iki kez paylasim ve belirsizlik
for pl, no in (("instagram", {"ig": [{"id": "e1", "caption": VERI["metin"]["instagram"], "permalink": "x"}]}),
               ("youtube", {"yt": [("e1", VERI["metin"]["youtube"].split("\n")[0])]})):
    drive_sifirla()
    o = Oturum(**no)
    dur(f"{pl}: hesapta ayni film", "zaten var", kos, pl, o)
    kontrol(f"{pl}: hesapta varken yazim yok, defter bos", not o.yazim and DEFTER not in DRIVE)
    drive_sifirla({pl: {"durum": "niyet"}})
    o = Oturum()
    dur(f"{pl}: niyet kalmis", "belirsiz", kos, pl, o)
    kontrol(f"{pl}: niyet varken yazim yok", not o.yazim)
durum = lambda pl: json.loads(DRIVE.get(DEFTER, "{}")).get(pl, {}).get("durum")  # noqa: E731
for ad, pl, bozuk, kalan in (
        ("media_publish baglanti koptu", "instagram", {"POST https://graph.instagram.com/v27.0/77/media_publish": OSError("koptu")}, "niyet"),
        ("media_publish 400", "instagram", {"77/media_publish": Yanit({"error": {"message": "limit", "code": 4}}, 400)}, "niyet"),
        ("kapsayici reddi", "instagram", {"POST https://graph.instagram.com/v27.0/77/media": Yanit({"error": {"message": "red"}}, 400)}, None),
        ("kapsayici ERROR", "instagram", {"/kap1": Yanit({"status_code": "ERROR"})}, None),
        ("yukleme baslangici 400", "youtube", {"/upload/youtube/v3/videos": Yanit({"error": {"message": "red"}}, 400)}, None),
        ("yukleme koptu", "youtube", {"PUT https://yukle/1": OSError("koptu")}, "niyet"),
        ("yukleme 503", "youtube", {"PUT https://yukle/1": Yanit({}, 503)}, "niyet"),
        ("yukleme 400", "youtube", {"PUT https://yukle/1": Yanit({"error": {"message": "red"}}, 400)}, "niyet"),
        ("yukleme 308", "youtube", {"PUT https://yukle/1": Yanit({}, 308)}, "niyet"),
        ("yukleme adresi yok", "youtube", {"/upload/youtube/v3/videos": Yanit({})}, "niyet")):
    drive_sifirla()
    o = Oturum(bozuk=bozuk)
    dur(ad, "", kos, pl, o)
    kontrol(f"{ad}: defter {kalan or 'temiz'}", durum(pl) == kalan)
drive_sifirla()
dur("yanlis hesap", "baska hesaba", kos, "instagram", Oturum(hesap="78"))
o = Oturum(genel=b"baska dosya")
dur("herkese acik adreste baska dosya", "hazir olmadi", kos, "instagram", o)
kontrol("yanlis dosyada yazim yok", not o.yazim and o.kap is None)
DRIVE[DEFTER] = "bozuk"
dur("defter bozuk", "defteri bozuk", kos, "youtube", Oturum())
for ad, ek in (("ozel", {"yt_durum": "private"}), ("reddedildi", {"yt_islem": "rejected"}), ("islem bitmedi", {"yt_islem": "uploaded"})):
    drive_sifirla()
    o = Oturum(**ek)
    dur(f"YouTube {ad}: herkese acik denmez", "herkese acik gorunmuyor", kos, "youtube", o)
    kontrol(f"YouTube {ad}: kayit tamam, yeniden paylasilmaz", durum("youtube") == "tamam" and len(o.yazim) == 1)

# --- medya deposu
with tempfile.TemporaryDirectory() as d:
    H.film_yolu(d, "instagram").write_bytes(FILM["instagram"])
    a, kok = Path(d) / "agac.json", Path(d) / "m"

    def agac(boyut, kesik=False):
        a.write_text(json.dumps({"truncated": kesik, "tree": [{"type": "blob", "path": "x", "size": boyut}, {"type": "blob", "path": "yayin/eski.mp4", "size": 10**9}]}))

    agac(5)
    dur("yayin klasoru yok", "olculemedi", H.medya_koy, d, kok, a)
    (kok / "yayin").mkdir(parents=True)
    kontrol("medya: md5 adli kopya; silinmis eski yayin dosyasi sayilmaz", (kok / H.medya_koy(d, kok, a)).read_bytes() == FILM["instagram"])
    n = len(FILM["instagram"])
    agac(H.PAGES_MAX - n)
    kontrol("medya: tam sinirda gecer, ikinci kez kopya sayilmaz", H.medya_koy(d, kok, a))
    agac(H.PAGES_MAX - n + 1)
    dur("medya deposu 1 bayt fazla", "siniri", H.medya_koy, d, kok, a)
    (kok / "yayin" / "baska.mp4").write_bytes(b"1")
    agac(H.PAGES_MAX - n)
    dur("yerel yayin dosyasi sayilir", "siniri", H.medya_koy, d, kok, a)
    agac(5, True)
    dur("medya agaci kesik", "kesik", H.medya_koy, d, kok, a)

# --- is akisi: paylasim yalniz Serdar onayli iste, yalniz main, Etsy sirasi yok
is_denetle, is_paylas = YML.split("\n  paylas:\n")
kontrol("yayinla adimi yalniz onayli iste", "yayinla --platform" not in is_denetle and is_paylas.count("yayinla --platform") == 2
        and "\n    environment: sosyal-onay\n" in is_paylas and "SOSYAL_ONAY_KAPISI" in is_paylas)
kontrol("paylas yalniz main + kip=yayinla", "if: github.ref == 'refs/heads/main' && inputs.kip == 'yayinla'" in is_paylas)
kontrol("Etsy kilidi ve zamanli kosu yok", "kilit_bekle" not in YML and "etsy-token" not in YML and "schedule" not in YML)
kontrol("loglarda sir yok", not any(s in " ".join(map(str, LOG)) for s in ("IGSIR", "YTSIR", "YTERISIM", "ISTEMCISIR")))

kotu = [a for a, ok in SONUC if not ok]
print(f"{len(SONUC) - len(kotu)}/{len(SONUC)} PASS")
sys.exit(1 if kotu else 0)
