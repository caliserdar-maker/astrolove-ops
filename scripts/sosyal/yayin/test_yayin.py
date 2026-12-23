#!/usr/bin/env python3
"""Kendi paylasim sistemi sahte testi. AG KAPALI: socket bastan engellenir; HTTP sahte oturum, rclone PATH'te sahte arac
(Drive = gecici klasor). Bilinen PASS: IG reel / karusel, Threads metin, FB reel + gorsel, YT short, kuru kosu (yazim 0),
onayla (ONAY + ozet + genel medya), izin cevir (token Drive'a, kod sirri silinir), token yenileme.
Bilinen FAIL: onaysiz, ozet farkli, medya farkli, media_publish 500 (tek deneme, BELIRSIZ), BEKLIYOR, 6 saat gec (KACTI),
anahtar kapali, son an DURUM dolu, sir sorguda, hata metninde token, yenileme hatasi uyari. Mutasyon: onay kapisi bozulunca test FAIL."""
import hashlib
import io
import json
import os
import shutil
import socket
import stat
import sys
import tempfile
import contextlib
import csv
import re
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
TMP = Path(tempfile.mkdtemp(prefix="yayin_test_"))
DRIVE = TMP / "drive"
BIN = TMP / "bin"
DRIVE.mkdir()
BIN.mkdir()
(BIN / "rclone").write_text(f"""#!{sys.executable}
import sys, shutil, os
D = {str(DRIVE)!r}
k, a = sys.argv[1], sys.argv[2:]
yol = lambda r: os.path.join(D, r.split(':', 1)[1])
if k == 'cat':
    p = yol(a[0])
    if not os.path.exists(p): sys.stderr.write('not found'); sys.exit(3)
    sys.stdout.write(open(p).read())
elif k == 'rcat':
    p = yol(a[0]); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(sys.stdin.read())
elif k == 'copy':
    import glob
    p = yol(a[0]); os.makedirs(a[1], exist_ok=True)
    for f in glob.glob(os.path.join(p, '*.jpg')): shutil.copyfile(f, os.path.join(a[1], os.path.basename(f)))
elif k == 'copyto':
    p = yol(a[0])
    if not os.path.exists(p): sys.stderr.write('not found'); sys.exit(3)
    shutil.copyfile(p, a[1])
else:
    sys.exit(9)
""")
(BIN / "rclone").chmod(0o755)
os.environ["PATH"] = f"{BIN}:{os.environ['PATH']}"
CONF = TMP / "rclone.conf"
CONF.write_text('[gdrive]\ntype = drive\nclient_id = cid\nclient_secret = GSECRET0123456789\ntoken = {"refresh_token": "GREFRESH0123456789"}\n')
os.environ.update(RCLONE_CONFIG=str(CONF), SOSYAL_TAKVIM_ID="SHEET1", GITHUB_ACTIONS="", OPS_ADMIN_TOKEN="ghADMIN0123456789",
                  YT_CLIENT_ID="ytcid", YT_CLIENT_SECRET="YTSECRET0123456789", IG_APP_ID="igapp", IG_APP_SECRET="IGSECRET0123456789")
VAYAR = TMP / "video_kaynak.json"
VAYAR.write_text(json.dumps({"klasor": "SOSYAL", "ad_kalibi": "{a}-and-{b}-pin-video.mp4", "kapak_klasor": "SOSYAL/KAPAK",
                             "kapak_kalibi": "{a}-and-{b}-kapak.jpg", "onay": "SERDAR_20261126"}))
os.environ["SOSYAL_VIDEO_KAYNAK"] = str(VAYAR)
GERCEK_ICERIK = json.loads((KOK.parents[2] / "config/sosyal_icerik.json").read_text())
ICAYAR = TMP / "icerik.json"
os.environ["SOSYAL_ICERIK_AYAR"] = str(ICAYAR)


def icerik_kapilari(acik):
    """Eski genel senaryolar kapilar kapaliyken (sistem davranisi), icerik senaryolari depodaki gercek ayarla kosar."""
    ICAYAR.write_text(json.dumps({**GERCEK_ICERIK, "kapilar": "acik" if acik else "kapali"}))


icerik_kapilari(False)
for k in ("RCLONE_CONFIG_GDRIVE_CLIENT_ID", "RCLONE_CONFIG_GDRIVE_CLIENT_SECRET"):
    os.environ.pop(k, None)

import ortak  # noqa: E402
import calis  # noqa: E402
import izin  # noqa: E402
import secim  # noqa: E402
import token_yenile  # noqa: E402

def jpeg(w, h, ek=b""):
    sof = b"\xff\xc0" + (17).to_bytes(2, "big") + b"\x08" + h.to_bytes(2, "big") + w.to_bytes(2, "big") + b"\x03" + b"\x01\x11\x00\x02\x11\x00\x03\x11\x00"
    return b"\xff\xd8" + b"\xff\xe0" + (4 + len(ek)).to_bytes(2, "big") + b"JF" + ek + sof + b"\xff\xd9"


JPG_A, JPG_B, JPG_23 = jpeg(1080, 1350, b"A"), jpeg(1080, 1350, b"B"), jpeg(1000, 1500, b"P")
TOK = {"instagram": "IGTOKEN_SAHTE_0123456789", "threads": "THTOKEN_SAHTE_0123456789",
       "facebook": "FBPAGETOKEN_SAHTE_0123456789", "youtube": "YTREFRESH_SAHTE_0123456789"}
SIRLAR = list(TOK.values()) + ["GSECRET0123456789", "GREFRESH0123456789", "ghADMIN0123456789", "YTSECRET0123456789",
                               "IGSECRET0123456789", "METASECRET0123456", "FBKISA_SAHTE_0001", "FBUZUN_SAHTE_0002", "GACCESS_SAHTE_99", "YTACCESS_SAHTE_99", "KODSAHTE123456", "IGYENI_SAHTE_0123456789"]
MEDIA = {}  # genel url -> bayt
SIMDI = datetime(2026, 12, 8, 10, 0, tzinfo=secim.TZ)
KANAL = {"instagram": ("ig_id", "1784"), "threads": ("th_id", "2555"), "facebook": ("page_id", "9001"),
         "youtube": ("kanal_id", "UCabc")}


class Y:
    def __init__(self, kod=200, j=None, basliklar=None, icerik=b""):
        self.status_code, self._j, self.headers, self.content = kod, j, basliklar or {}, icerik
        self.text = json.dumps(j) if j is not None else ""

    def json(self):
        if self._j is None:
            raise ValueError("bos")
        return self._j


class Oturum:
    def __init__(self, satirlar):
        self.baslik = secim.SUTUNLAR
        self.satirlar = [[r.get(c, "") for c in self.baslik] for r in satirlar]
        self.cagri = []
        self.publish_500 = False
        self.son_an_durum = False
        self.hata_tokenli = False
        self.yenile_hata = False
        self.kaydir = False
        self.fb = {"hesaplar": [], "hedef": ["9001"], "sayfa_token": True, "gecerli": True, "liste_hedef": None}
        self.yorum_hata = False
        self.kapak_hata = False
        self.tamam_yaz_hata = False
        self.yaz_kodlari = []      # values:batchUpdate POST'lari icin sirayla donecek hata kodlari (429/503/400...)
        self.yaz_baslik = {}       # o hata yanitlarinin basliklari (Retry-After)
        self.yaz_donustur = None   # (sutun, deger) -> Sheet'e gercekte giden deger (geri okuma FARK testi)

    def _hucre(self, rng):
        a1 = rng.split("!")[1]
        col = "".join(ch for ch in a1 if ch.isalpha())
        row = int("".join(ch for ch in a1 if ch.isdigit()))
        ci = 0
        for ch in col:
            ci = ci * 26 + ord(ch) - 64
        return row - 2, ci - 1

    def request(self, m, url, params=None, data=None, json=None, files=None, headers=None, timeout=None):
        self.cagri.append((m, url, dict(params or {}), data if isinstance(data, dict) else None, dict(headers or {}), json))
        if url.endswith("/thumbnails") or "thumbnails/set" in url:   # platform kapagi: giden bayt (lacivert kapak testi)
            self.kapak_bayt = getattr(self, "kapak_bayt", []) + [(url, files["source"].read() if files and "source" in files else data)]
        auth = (headers or {}).get("Authorization", "")
        if url.startswith("https://oauth2.googleapis.com/token"):
            if data.get("refresh_token") == "GREFRESH0123456789":
                return Y(j={"access_token": "GACCESS_SAHTE_99"})
            if data.get("grant_type") == "authorization_code":
                return Y(j={"refresh_token": TOK["youtube"], "access_token": "YTACCESS_SAHTE_99"})
            return Y(j={"access_token": "YTACCESS_SAHTE_99"})
        if url.startswith("https://sheets.googleapis.com"):
            assert auth == "Bearer GACCESS_SAHTE_99"
            if m == "GET" and "!" not in url:
                return Y(j={"values": [self.baslik] + self.satirlar})
            if m == "GET" and ":" in url.rsplit("/", 1)[1]:
                r, _ = self._hucre(url.rsplit("/", 1)[1].split(":")[0])
                row = list(self.satirlar[r])
                if self.kaydir:
                    row[0] = "999"
                if self.son_an_durum:
                    row[self.baslik.index("DURUM")] = "BEKLIYOR baska"
                return Y(j={"values": [row]})
            if m == "GET":
                r, c = self._hucre(url.rsplit("/", 1)[1])
                v = self.satirlar[r][c] if c < len(self.satirlar[r]) else ""
                if self.son_an_durum:
                    v = "BEKLIYOR baska"
                return Y(j={"values": [[v]]} if v else {})
            if self.tamam_yaz_hata and any(str(d["values"][0][0]).startswith("TAMAM") for d in json["data"]):
                return Y(500, {"error": {"message": "backend"}})
            if self.yaz_kodlari:
                return Y(self.yaz_kodlari.pop(0), {"error": {"message": "Quota exceeded for quota metric 'Write requests'"}},
                         basliklar=self.yaz_baslik)
            for d in json["data"]:
                r, c = self._hucre(d["range"])
                v = d["values"][0][0]
                self.satirlar[r][c] = self.yaz_donustur(self.baslik[c], v) if self.yaz_donustur else v
            return Y(j={"totalUpdatedCells": len(json["data"])})
        if url in MEDIA:
            return Y(icerik=MEDIA[url])
        if "graph.instagram.com" in url:
            if url.endswith("/refresh_access_token"):
                if self.yenile_hata:
                    return Y(400, {"error": {"message": f"bad token {params['access_token']} at {url}?access_token={params['access_token']}"}})
                return Y(j={"access_token": "IGYENI_SAHTE_0123456789", "expires_in": 5184000})
            if url.endswith("/access_token"):
                return Y(j={"access_token": TOK["instagram"], "expires_in": 5184000})
            assert auth.startswith("Bearer "), url
            if url.endswith("/me"):
                return Y(j={"user_id": "1784", "username": "astroloveart"})
            if url.endswith("/insights"):
                return Y(j={"data": [{"name": "views", "values": [{"value": 321}]}, {"name": "likes", "total_value": {"value": 7}}]})
            if url.endswith("/media_publish"):
                if self.publish_500:
                    return Y(500, {"error": {"message": f"oops {auth} {url}?access_token={TOK['instagram']}"}})
                return Y(j={"id": "IGMEDIA77"})
            if url.endswith("/media"):
                n = sum(1 for c in self.cagri if c[1].endswith("/media"))
                return Y(j={"id": f"C{n}"})
            return Y(j={"status_code": "FINISHED"})
        if url.startswith("https://api.instagram.com/oauth/access_token"):
            assert data["code"] == "KODSAHTE123456", data["code"]
            return Y(j={"access_token": "IGKISA_SAHTE_000111", "user_id": 5})
        if "graph.threads.net" in url:
            if url.endswith("/refresh_access_token"):
                assert params["grant_type"] == "th_refresh_token" and params["access_token"] == TOK["threads"]
                return Y(j={"access_token": "IGYENI_SAHTE_0123456789", "expires_in": 5184000})
            if url.endswith("/me"):
                return Y(j={"id": "2555", "username": "astroloveart"})
            if url.endswith("/threads_publish"):
                return Y(j={"id": "THPOST1"})
            if url.endswith("/threads"):
                assert "access_token" not in (data or {})
                return Y(j={"id": "THC1"})
            return Y(j={"status": "FINISHED"})
        if "rupload.facebook.com" in url:
            assert auth.startswith("OAuth ")
            return Y(j={"success": True})
        if "graph.facebook.com" in url and (url.endswith("/oauth/access_token") or url.endswith("/me/accounts")
                                            or url.endswith("/debug_token") or url.endswith(("/9001", "/9002", "/7777"))):
            if url.endswith("/oauth/access_token"):
                if params.get("grant_type") == "fb_exchange_token":
                    assert params["fb_exchange_token"] == "FBKISA_SAHTE_0001"
                    return Y(j={"access_token": "FBUZUN_SAHTE_0002"})
                assert params["code"] == "KODSAHTE123456"
                return Y(j={"access_token": "FBKISA_SAHTE_0001"})
            if url.endswith("/me/accounts"):
                assert auth == "Bearer FBUZUN_SAHTE_0002"
                return Y(j={"data": self.fb["hesaplar"]})
            if url.endswith("/debug_token"):
                assert params["input_token"] == "FBUZUN_SAHTE_0002" and params["access_token"] == "1609743017476204|METASECRET0123456"
                if not self.fb["gecerli"]:
                    return Y(j={"data": {"is_valid": False, "error": {"message": "Session has expired"}}})
                gs = [{"scope": "pages_show_list", "target_ids": self.fb["liste_hedef"] or self.fb["hedef"]}]
                if self.fb["hedef"] is not None:
                    gs.append({"scope": "pages_manage_posts", **({"target_ids": self.fb["hedef"]} if self.fb["hedef"] else {})})
                sc = ["pages_show_list"] + (["pages_manage_posts"] if self.fb["hedef"] is not None else [])
                return Y(j={"data": {"is_valid": True, "scopes": sc, "granular_scopes": gs, "data_access_expires_at": 1790000000}})
            assert auth == "Bearer FBUZUN_SAHTE_0002" and "access_token" in params["fields"].split(",")
            pid = url.rsplit("/", 1)[1]
            return Y(j={"id": pid, "name": "AstroLoveArt", **({"access_token": TOK["facebook"]} if self.fb["sayfa_token"] else {})})
        if "graph.facebook.com" in url and url.endswith("/me"):
            return Y(j={"id": "9001", "name": "AstroLoveArt"})
        if "graph.facebook.com" in url and url.endswith("/comments"):
            if self.yorum_hata:
                return Y(400, {"error": {"message": "comment blocked"}})
            return Y(j={"id": "CMT1"})
        if "graph.facebook.com" in url:
            if url.endswith("/video_reels"):
                return Y(j={"video_id": "FBV1"} if data["upload_phase"] == "start" else {"success": True})
            if url.endswith("/photos"):
                assert files and "source" in files
                assert set(data) <= {"caption", "published"}, f"/photos alanlari {sorted(data)}"   # 16 Ara: message degil caption (resmi v27.0)
                n = sum(1 for c in self.cagri if c[1].endswith("/photos"))
                return Y(j={"id": "PH1" if n == 1 else f"PH{n}", "post_id": "9001_55"})
            if url.endswith("/feed"):
                assert all(k.startswith("attached_media[") or k in ("message", "published") for k in data)
                return Y(j={"id": "9001_77"})
            if url.endswith("/thumbnails"):
                assert files and "source" in files and data.get("is_preferred") == "true"
                if self.kapak_hata:
                    return Y(400, {"error": {"message": "thumb blocked"}})
                return Y(j={"success": True})
        if url.startswith("https://www.googleapis.com/youtube/v3/channels"):
            assert auth == "Bearer YTACCESS_SAHTE_99"
            return Y(j={"items": [{"id": "UCabc", "snippet": {"title": "AstroLoveArt"}}]})
        if "googleapis.com/upload/youtube/v3/thumbnails/set" in url:
            assert params.get("videoId") and (headers or {}).get("Content-Type") == "image/jpeg"
            if self.kapak_hata:
                return Y(403, {"error": {"message": "forbidden"}})
            return Y(j={"items": [{"default": {}}]})
        if "googleapis.com/upload/youtube" in url and m == "POST":
            assert params["uploadType"] == "resumable"
            return Y(j={}, basliklar={"Location": "https://www.googleapis.com/upload/youtube/v3/videos?upload_id=SAHTEUP"})
        if url.startswith("https://www.googleapis.com/upload/youtube/v3/videos?upload_id="):
            return Y(j={"id": "YTVID1"})
        if url.startswith("https://api.github.com/repos/") and m == "DELETE":
            assert auth == "Bearer ghADMIN0123456789"
            return Y(204)
        raise AssertionError(f"beklenmeyen istek {m} {url}")


def drive_koy(yol, bayt):
    p = DRIVE / yol
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(bayt)


def kimlikleri_koy():
    for p, t in TOK.items():
        alan, deger = KANAL[p]
        sir = "refresh_token" if p == "youtube" else "token"
        drive_koy(f"ASTROLOVE/TEMP/SOSYAL_{p.upper()}_TOKEN.json", json.dumps({sir: t, alan: deger}).encode())


def satir(no, platform, tur, medya="", metin="Hello stars", saat=-1, onay=True, durum="", gorunurluk="", md5ler=None,
          link="", alt="", pano=""):
    s = {"satir_no": str(no), "tarih_saat_TR": (SIMDI + timedelta(hours=saat)).strftime("%Y-%m-%d %H:%M"),
         "platform": platform, "tur": tur, "medya": medya, "metin": metin, "link": link, "pano": pano, "yz_beyani": "hayir",
         "gorunurluk": gorunurluk, "DURUM": durum, "sonuc_no": "", "not": "", "alt_metin": alt}
    if onay:
        s["ONAY"] = "SERDAR_20261207"
        s["ONAY_OZET"] = secim.ozet(s, md5ler if md5ler is not None else
                                    [hashlib.md5((DRIVE / m).read_bytes()).hexdigest() for m in medya.split(";") if m])
    return s


def genel_url(bayt, ext):
    return f"https://caliserdar-maker.github.io/astrolove-media/yayin/{hashlib.md5(bayt).hexdigest()}{ext}"


def genel(no, i, ext, bayt, kaynak=None):
    """Onayla'nin koydugu herkese acik kopya (icerik adresli: yayin/<kaynak md5>.<uzanti>); kaynak verilirse icerik farkli."""
    MEDIA[genel_url(kaynak if kaynak is not None else bayt, ext)] = bayt


def kos(otr, *arg):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = calis.main(list(arg), http=ortak.Http(otr, uyku=lambda *_: None), simdi=SIMDI, uyku=lambda *_: None)
    return rc, out.getvalue()


def satir_al(otr, no):
    for r in otr.satirlar:
        if r[0] == str(no):
            return dict(zip(otr.baslik, r))


SONUC = []


def kontrol(ad, kosul):
    SONUC.append((ad, bool(kosul)))
    print(("PASS " if kosul else "FAIL ") + ad)


def sizinti_yok(*metinler):
    hepsi = "\n".join(metinler) + "".join(p.read_text(errors="ignore") for p in DRIVE.rglob("SOSYAL_HATA_*"))
    return not any(s in hepsi for s in SIRLAR)


def acik(**k):
    os.environ["SOSYAL_YAYIN_ACIK"] = "true"
    for a in calis.ANAHTAR.values():
        os.environ[a] = "true" if a in k.get("hepsi", calis.ANAHTAR.values()) else ""


def sifirla():
    shutil.rmtree(DRIVE)
    DRIVE.mkdir()
    MEDIA.clear()
    kimlikleri_koy()
    drive_koy("SOSYAL/cancer-and-libra-pin-video.mp4", b"REEL")
    drive_koy("SOSYAL/a.jpg", JPG_A)
    drive_koy("SOSYAL/b.jpg", JPG_B)
    drive_koy("SOSYAL/aries-and-leo-pin-video.mp4", b"SHORT")
    genel(1, 1, ".mp4", b"REEL")
    genel(2, 1, ".jpg", JPG_A)
    genel(2, 2, ".jpg", JPG_B)


def senaryo_ana():
    sifirla()
    acik()
    rows = [satir(1, "instagram", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4"), satir(2, "instagram", "karusel", "SOSYAL/a.jpg;SOSYAL/b.jpg"),
            satir(3, "threads", "metin"), satir(4, "facebook", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4"),
            satir(5, "facebook", "gorsel", "SOSYAL/a.jpg"), satir(6, "youtube", "short", "SOSYAL/aries-and-leo-pin-video.mp4", gorunurluk="private"),
            satir(7, "instagram", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4", onay=False),
            satir(8, "threads", "metin", durum="BEKLIYOR 2026-12-08T09:00"),
            satir(9, "threads", "metin", saat=-7), satir(10, "threads", "metin", saat=+2)]
    r11 = satir(11, "threads", "metin")
    r11["metin"] = "degisti"
    rows.append(r11)
    otr = Oturum(rows)
    rc, out = kos(otr, "yayin")
    d = {n: satir_al(otr, n) for n in range(1, 12)}
    kontrol("IG reel TAMAM", d[1]["DURUM"].startswith("TAMAM") and d[1]["sonuc_no"] == "IGMEDIA77")
    kontrol("IG karusel TAMAM", d[2]["DURUM"].startswith("TAMAM"))
    kontrol("Threads metin TAMAM", d[3]["DURUM"].startswith("TAMAM") and d[3]["sonuc_no"] == "THPOST1")
    kontrol("FB reel TAMAM", d[4]["DURUM"].startswith("TAMAM") and d[4]["sonuc_no"] == "FBV1")
    kontrol("FB gorsel TAMAM", d[5]["DURUM"].startswith("TAMAM") and d[5]["sonuc_no"] == "9001_55")
    kontrol("YT short TAMAM", d[6]["DURUM"].startswith("TAMAM") and d[6]["sonuc_no"] == "YTVID1")
    yt = [c for c in otr.cagri if "upload/youtube" in c[1] and c[0] == "POST"]
    kontrol("YT gorunurluk private gitti", len(yt) == 1 and yt[0][5]["status"]["privacyStatus"] == "private")
    kontrol("FAIL onaysiz yayinlanmadi", d[7]["DURUM"] == "")
    kontrol("FAIL BEKLIYOR atlandi", d[8]["DURUM"].startswith("BEKLIYOR 2026-12-08T09:00"))
    kontrol("FAIL 7 saat gec KACTI", d[9]["DURUM"].startswith("KACTI"))
    kontrol("zamani gelmeyen bekler", d[10]["DURUM"] == "")
    kontrol("FAIL onaydan sonra degisen satir yayinlanmadi", d[11]["DURUM"] == "")
    pub = [c for c in otr.cagri if c[1].endswith("/media_publish")]
    kontrol("media_publish tam 2 kez (2 IG satiri)", len(pub) == 2)
    kontrol("sorguda token yok (yayin)", all(not any(s in json.dumps(c[2]) + c[1] for s in SIRLAR) for c in otr.cagri))
    kontrol("cikis 1 (KACTI + OZET_FARKLI uyarisi)", rc == 1)
    uy = list(DRIVE.rglob("SOSYAL_HATA_*"))
    kontrol("uyari dosyasi yazildi", uy and "KACTI" in uy[0].read_text() and "OZET_FARKLI" in uy[0].read_text())
    kontrol("sizinti yok (ana)", sizinti_yok(out, json.dumps(otr.satirlar)))
    return otr


def senaryo_kuru():
    sifirla()
    acik(hepsi=[])
    otr = Oturum([satir(1, "instagram", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4"), satir(9, "threads", "metin", saat=-7)])
    rc, out = kos(otr, "yayin", "--kuru")
    yazim = [c for c in otr.cagri if c[0] != "GET" and "oauth2" not in c[1]]
    kontrol("kuru: yazim 0", not yazim and not list(DRIVE.rglob("SOSYAL_HATA_*")))
    kontrol("kuru: 'yayinlanirdi' yazdi", "KURU yayinlanirdi" in out)


def senaryo_kapali():
    sifirla()
    acik(hepsi=["YAYIN_FB"])
    otr = Oturum([satir(1, "instagram", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4")])
    kos(otr, "yayin")
    kontrol("FAIL anahtar kapali: yayin yok", satir_al(otr, 1)["DURUM"] == "" and not any("/media" in c[1] for c in otr.cagri))
    os.environ["SOSYAL_YAYIN_ACIK"] = ""
    acik_bos = calis.acik_platformlar()
    kontrol("ana anahtar kapali: platform 0", acik_bos == set())


def senaryo_medya_farkli():
    sifirla()
    acik()
    MEDIA.clear()
    genel(1, 1, ".mp4", b"BASKA", kaynak=b"REEL")
    otr = Oturum([satir(1, "instagram", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4")])
    rc, out = kos(otr, "yayin")
    kontrol("FAIL genel medya farkli: yayin yok", satir_al(otr, 1)["DURUM"] == "" and rc == 1 and "MEDYA" in out)


def senaryo_publish_500():
    sifirla()
    acik()
    otr = Oturum([satir(1, "instagram", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4")])
    otr.publish_500 = True
    rc, out = kos(otr, "yayin")
    d = satir_al(otr, 1)
    pub = [c for c in otr.cagri if c[1].endswith("/media_publish")]
    kontrol("FAIL publish 500: tek deneme", len(pub) == 1)
    kontrol("FAIL publish 500: HATA + BELIRSIZ", d["DURUM"].startswith("HATA") and d["not"].startswith("BELIRSIZ") and rc == 1)
    kontrol("FAIL publish 500: hata metninde token yok", sizinti_yok(out, json.dumps(otr.satirlar)))


def senaryo_son_an():
    sifirla()
    acik()
    otr = Oturum([satir(3, "threads", "metin")])
    otr.son_an_durum = True
    kos(otr, "yayin")
    kontrol("FAIL son an DURUM dolu: yayin yok", not any(c[1].endswith("/threads") for c in otr.cagri))


def senaryo_onayla():
    sifirla()
    s = satir(2, "instagram", "karusel", "SOSYAL/a.jpg;SOSYAL/b.jpg", onay=False)
    bozuk = satir(5, "instagram", "reel", "SOSYAL/yok.mp4", onay=False)
    otr = Oturum([s, bozuk])
    mk, plan = TMP / "media", TMP / "plan.json"
    rc, out = kos(otr, "onayla", "--satirlar", "2,5", "--onay", "SERDAR_20261207", "--medya-kok", str(mk),
                  "--asama", "hazirla", "--plan", str(plan))
    kontrol("onayla hazirla: takvime ONAY yazilmadi", satir_al(otr, 2)["ONAY"] == "" and plan.exists())
    kontrol("onayla hazirla: genel medya konuldu", (mk / f"yayin/{hashlib.md5(JPG_B).hexdigest()}.jpg").read_bytes() == JPG_B)
    kontrol("FAIL onayla: medyasi olmayan satir hazirlanmadi", rc == 1 and "5" not in json.loads(plan.read_text())["satirlar"])
    rc, out = kos(otr, "onayla", "--satirlar", "2,5", "--onay", "SERDAR_20261207", "--asama", "yaz", "--plan", str(plan))
    d = satir_al(otr, 2)
    md5 = [hashlib.md5(JPG_A).hexdigest(), hashlib.md5(JPG_B).hexdigest()]
    kontrol("onayla yaz: ONAY + ozet", d["ONAY"] == "SERDAR_20261207" and d["ONAY_OZET"] == secim.ozet(d, md5))
    kontrol("FAIL onayla yaz: hazirlanmayan satir onaylanmadi", satir_al(otr, 5)["ONAY"] == "" and rc == 1)
    otr2 = Oturum([satir(2, "instagram", "karusel", "SOSYAL/a.jpg;SOSYAL/b.jpg", onay=False, metin="sonradan degisti")])
    rc, _ = kos(otr2, "onayla", "--satirlar", "2", "--onay", "SERDAR_20261207", "--asama", "yaz", "--plan", str(plan))
    kontrol("FAIL onayla yaz: hazirliktan sonra degisen satir onaylanmadi", satir_al(otr2, 2)["ONAY"] == "" and rc == 1)
    rc2, _ = kos(otr, "onayla", "--satirlar", "2", "--onay", "serdar")
    kontrol("FAIL onayla: onay bicimi", rc2 == 2)

    # DUSUK-3 (Merkez incelemesi ORTA): medyali TAMAM satir -> atlanan kaydi medya md5'lerini tasir, yaz bu md5'lerle ozeti
    # yeniden hesaplar (md5 saklama / yeniden kullanim mutasyonlari bu testte FAIL olur)
    otr3 = Oturum([satir(2, "instagram", "karusel", "SOSYAL/a.jpg;SOSYAL/b.jpg", durum="TAMAM 2026-12-08 09:00")])
    plan3 = TMP / "plan_atla_md5.json"
    rc, out = kos(otr3, "onayla", "--satirlar", "2", "--onay", "SERDAR_20261207", "--medya-kok", str(mk),
                  "--asama", "hazirla", "--plan", str(plan3))
    pl3 = json.loads(plan3.read_text())
    kontrol("onayla hazirla: medyali TAMAM satir atlanir, atlanan kaydi medya md5'lerini tasir",
            rc == 0 and pl3.get("atlanan", {}).get("2") == {"ozet": satir_al(otr3, 2)["ONAY_OZET"], "md5": md5}
            and "2" not in pl3["satirlar"])
    rc, out = kos(otr3, "onayla", "--satirlar", "2", "--onay", "SERDAR_20261207", "--asama", "yaz", "--plan", str(plan3))
    kontrol("onayla yaz: medyali atlanan satir saklanan md5'lerle yeniden hesaplanan ozet ayni -> atlandi, cikis 0",
            rc == 0 and "satir 2: zaten ONAY SERDAR_20261207 ve paylasilmis" in out and "ONAYLANMADI" not in out)


def senaryo_onay_toplu():
    """16 Ara 429 olayi: ONAY + ONAY_OZET toplu (parti) yazim, 429/503 bekle-yeniden dene, geri okuma, yarim kalan onceki kosu."""
    import takvim as T
    ONAY = "SERDAR_20261216"

    def kur(n=7, ilk=3):
        sifirla()
        rows = [satir(i, "threads", "metin", metin=f"Hello stars {i}", onay=False) for i in range(ilk, ilk + n)]
        otr = Oturum(rows)
        plan = TMP / "p_toplu.json"
        plan.write_text(json.dumps({"onay": ONAY, "satirlar": {r["satir_no"]: {"ozet": secim.ozet(r, []), "md5": [], "genel": []}
                                                               for r in rows}}))
        return otr, rows, plan

    def yaz(otr, nolar, plan, uykular=None, olay=None):
        """uykular: Takvim'in bekledigi saniyeler; olay: bekleme sirasinda takvimi degistiren islev."""
        out = io.StringIO()

        def uy(s):
            if uykular is not None:
                uykular.append(s)
            if olay:
                olay()
        with contextlib.redirect_stdout(out):
            rc = calis.main(["onayla", "--satirlar", ",".join(nolar), "--onay", ONAY, "--asama", "yaz", "--plan", str(plan)],
                            http=ortak.Http(otr, uyku=uy), simdi=SIMDI, uyku=lambda *_: None)
        return rc, out.getvalue()

    def postlar(otr):
        return [c for c in otr.cagri if c[0] == "POST" and c[1].endswith("/values:batchUpdate")]

    def hepsi_onayli(otr, rows):
        return all(satir_al(otr, r["satir_no"])["ONAY"] == ONAY and satir_al(otr, r["satir_no"])["ONAY_OZET"] == secim.ozet(r, [])
                   for r in rows)

    nolar = [str(i) for i in range(3, 10)]
    otr, rows, plan = kur()
    rc, out = yaz(otr, nolar, plan)
    p = postlar(otr)
    kontrol("onay toplu: 7 satir TEK values:batchUpdate (14 hucre, RAW), hepsi ONAY'li, FARK 0",
            rc == 0 and len(p) == 1 and len(p[0][5]["data"]) == 14 and p[0][5]["valueInputOption"] == "RAW"
            and hepsi_onayli(otr, rows) and "FARK 0" in out and "parti 1: 7 satir yazildi: 3,4,5,6,7,8,9" in out)
    kontrol("onay toplu: geri okuma yazimdan SONRA tam sayfa okumasi (UNFORMATTED_VALUE)",
            any(c[0] == "GET" and c[2].get("valueRenderOption") == "UNFORMATTED_VALUE" for c in otr.cagri[otr.cagri.index(p[0]):]))

    eski = T.YAZ_PARTI
    T.YAZ_PARTI = 3
    try:
        otr, rows, plan = kur()
        rc, out = yaz(otr, nolar, plan)
        kontrol("onay toplu: parti siniri 3 -> 3+3+1 satir, 3 istek", rc == 0 and [len(c[5]["data"]) for c in postlar(otr)] == [6, 6, 2]
                and hepsi_onayli(otr, rows))
    finally:
        T.YAZ_PARTI = eski

    otr, rows, plan = kur()
    otr.yaz_kodlari, otr.yaz_baslik = [429], {"Retry-After": "45"}
    uy = []
    rc, out = yaz(otr, nolar, plan, uy)
    p = postlar(otr)
    kontrol("onay toplu: 429 + Retry-After 45 -> 45 sn bekle, AYNI parti yeniden, basari",
            rc == 0 and len(p) == 2 and p[0][5] == p[1][5] and uy == [45] and hepsi_onayli(otr, rows) and "FARK 0" in out)
    otr, rows, plan = kur()
    otr.yaz_kodlari = [503, 429]
    uy = []
    rc, out = yaz(otr, nolar, plan, uy)
    kontrol("onay toplu: 503 sonra 429 (Retry-After yok) -> 30, 60 sn bekle, 3. denemede basari", rc == 0 and uy == [30, 60]
            and len(postlar(otr)) == 3 and hepsi_onayli(otr, rows))

    otr, rows, plan = kur()
    otr.yaz_kodlari = [429, 429, 429, 429]
    uy = []
    rc, out = yaz(otr, nolar, plan, uy)
    kontrol("FAIL onay toplu: 429 dort kez -> DUR (cikis 2), 4 deneme, bekleme 30/60/120, ONAY yazilmadi",
            rc == 2 and "DUR:" in out and len(postlar(otr)) == 4 and uy == [30, 60, 120]
            and all(satir_al(otr, r["satir_no"])["ONAY"] == "" for r in rows))
    otr, rows, plan = kur()
    otr.yaz_kodlari = [503, 503, 503, 503]
    rc, out = yaz(otr, nolar, plan, [])
    kontrol("FAIL onay toplu: 503 dort kez -> DUR, mesaj 'yazim durumu belirsiz, geri okuyun'",
            rc == 2 and len(postlar(otr)) == 4 and "yazim durumu belirsiz, geri okuyun" in out)
    otr, rows, plan = kur()
    otr.yaz_kodlari = [400]
    uy = []
    rc, out = yaz(otr, nolar, plan, uy)
    kontrol("FAIL onay toplu: 400 (429/503 disi) -> yeniden deneme yok, DUR", rc == 2 and len(postlar(otr)) == 1 and uy == []
            and all(satir_al(otr, r["satir_no"])["ONAY"] == "" for r in rows))
    otr, rows, plan = kur()
    otr.yaz_kodlari = [500]
    rc, out = yaz(otr, nolar, plan, [])
    kontrol("FAIL onay toplu: 500 (belirsiz) -> yeniden deneme yok, DUR", rc == 2 and len(postlar(otr)) == 1)

    otr, rows, plan = kur()
    hedef = secim.ozet(rows[2], [])
    otr.yaz_donustur = lambda k, v: (v[:-1] + ("1" if v[-1] == "0" else "0")) if k == "ONAY_OZET" and v == hedef else v
    rc, out = yaz(otr, nolar, plan)
    kontrol("FAIL onay toplu: geri okumada ONAY_OZET bir satirda farkli -> FARK listesi, cikis 1",
            rc == 1 and f"FARK satir {rows[2]['satir_no']}: ONAY_OZET" in out and "FARK 1" in out)
    otr, rows, plan = kur()
    otr.yaz_donustur = lambda k, v: v + " " if k == "ONAY" else v
    rc, out = yaz(otr, nolar, plan)
    kontrol("FAIL onay toplu: geri okuma bayt bayt (sondaki bosluk da FARK)", rc == 1 and "FARK 7" in out)

    # yarim kalan onceki kosu (49813777861: 64 satir yazildi, 429 DUR): ilk 3 satir zaten ayni ONAY + ozet
    otr, rows, plan = kur()
    rc0, _ = yaz(otr, nolar[:3], plan)
    otr.cagri.clear()
    rc, out = yaz(otr, nolar, plan)
    p = postlar(otr)
    yazilan = {otr._hucre(d["range"])[0] for d in p[0][5]["data"]} if p else set()
    kontrol("onay toplu: yarim kalan kosu yeniden -> zaten ayni 3 satir yeniden yazilmaz, kalan 4 tek istekte, 7 satir geri okumada ayni",
            rc0 == 0 and rc == 0 and len(p) == 1 and len(p[0][5]["data"]) == 8 and yazilan == {3, 4, 5, 6}
            and out.count("yeniden yazilmaz") == 3 and hepsi_onayli(otr, rows) and "geri okuma 7 satir, FARK 0" in out)
    otr.cagri.clear()
    rc, out = yaz(otr, nolar, plan)
    kontrol("onay toplu: hepsi zaten ayniysa yazim istegi yok, geri okuma FARK 0", rc == 0 and not postlar(otr) and "FARK 0" in out)

    # ayni onayla paylasilmis (TAMAM) satir: hazirla + yaz atlar, hata degil; HATA satiri eskisi gibi ONAYLANMADI
    otr, rows, plan = kur(3)
    otr.satirlar[0][otr.baslik.index("ONAY")] = ONAY
    otr.satirlar[0][otr.baslik.index("ONAY_OZET")] = secim.ozet(rows[0], [])
    otr.satirlar[0][otr.baslik.index("DURUM")] = "TAMAM 2026-12-16 15:00"
    rc, out = kos(otr, "onayla", "--satirlar", "3,4,5", "--onay", ONAY, "--medya-kok", str(TMP / "m_toplu"),
                  "--asama", "hazirla", "--plan", str(TMP / "p_toplu_h.json"))
    ph = json.loads((TMP / "p_toplu_h.json").read_text())["satirlar"]
    kontrol("onay toplu hazirla: ayni onayla TAMAM satir atlandi (hata degil), digerleri hazir",
            rc == 0 and "3" not in ph and {"4", "5"} <= set(ph) and "satir 3: zaten ONAY" in out)
    rc, out = kos(otr, "onayla", "--satirlar", "3,4,5", "--onay", ONAY, "--asama", "yaz", "--plan", str(TMP / "p_toplu_h.json"))
    kontrol("onay toplu yaz: TAMAM satir dokunulmadi, 4-5 ONAY'li, cikis 0",
            rc == 0 and satir_al(otr, 3)["DURUM"].startswith("TAMAM") and satir_al(otr, 4)["ONAY"] == ONAY and satir_al(otr, 5)["ONAY"] == ONAY)

    def islenmis_kur(durum, bozuk=None):
        otr, rows, _ = kur(3)
        otr.satirlar[0][otr.baslik.index("ONAY")] = ONAY
        otr.satirlar[0][otr.baslik.index("ONAY_OZET")] = secim.ozet(rows[0], [])
        otr.satirlar[0][otr.baslik.index("DURUM")] = durum
        if bozuk:
            otr.satirlar[0][otr.baslik.index(bozuk[0])] = bozuk[1]
        rc, out = kos(otr, "onayla", "--satirlar", "3,4,5", "--onay", ONAY, "--medya-kok", str(TMP / "m_toplu"),
                      "--asama", "hazirla", "--plan", str(TMP / "p_toplu_i.json"))
        pl = json.loads((TMP / "p_toplu_i.json").read_text())
        return otr, rc, out, pl

    otr, rc, out, pl = islenmis_kur("TAMAM 2026-12-16 15:00", ("metin", "sonradan degisti"))
    kontrol("FAIL onay toplu hazirla: TAMAM satirin icerigi degisti (ozet farki) -> ONAYLANMADI, cikis 1, atlanmadi",
            rc == 1 and "satir 3: ONAYLANMADI" in out and "3" not in pl["satirlar"] and "3" not in pl.get("atlanan", {}))
    rc, out = kos(otr, "onayla", "--satirlar", "3,4,5", "--onay", ONAY, "--asama", "yaz", "--plan", str(TMP / "p_toplu_i.json"))
    kontrol("FAIL onay toplu yaz: icerigi degisen TAMAM satir -> ONAYLANMADI (cikis 1), ONAY/ozet dokunulmadi",
            rc == 1 and "satir 3: ONAYLANMADI" in out and satir_al(otr, 3)["ONAY_OZET"] != secim.ozet(satir_al(otr, 3), []))
    otr, rc, out, pl = islenmis_kur("BEKLIYOR 2026-12-16 15:00", ("platform", "myspace"))
    kontrol("FAIL onay toplu hazirla: BEKLIYOR satirda kapi hatasi (platform gecersiz) -> ONAYLANMADI, cikis 1",
            rc == 1 and "satir 3: ONAYLANMADI" in out and "platform gecersiz" in out and "3" not in pl.get("atlanan", {}))
    otr, rc, out, pl = islenmis_kur("BEKLIYOR 2026-12-16 15:00")
    kontrol("onay toplu hazirla: BEKLIYOR satir (kapilar + ozet ayni) atlanir, UYARI 'yarim kosu, elle bak', paylasildi denmez",
            rc == 0 and "yarim kosu, elle bak" in out and "satir 3: zaten ONAY SERDAR_20261216 ve paylasilmis" not in out
            and pl.get("atlanan", {}).get("3") == {"ozet": satir_al(otr, 3)["ONAY_OZET"], "md5": []})
    otr.satirlar[0][otr.baslik.index("metin")] = "yaz oncesi degisti"
    otr.satirlar[0][otr.baslik.index("ONAY_OZET")] = "0000000000000000"
    rc, out = kos(otr, "onayla", "--satirlar", "3,4,5", "--onay", ONAY, "--asama", "yaz", "--plan", str(TMP / "p_toplu_i.json"))
    kontrol("FAIL onay toplu yaz: hazirlikta atlanan satir sonradan degisti -> ONAYLANMADI, cikis 1",
            rc == 1 and "hazirlikta atlanan satir sonradan degisti" in out)

    # DUSUK-3: hazirlikta atlanan satir, yaz'dan once HATA oldu -> atlandi sayilmaz, ONAYLANMADI, cikis 1
    otr, rc0, _, pl = islenmis_kur("TAMAM 2026-12-16 15:00")
    oz0 = satir_al(otr, 3)["ONAY_OZET"]
    otr.satirlar[0][otr.baslik.index("DURUM")] = "HATA 2026-12-16 16:00"
    rc, out = kos(otr, "onayla", "--satirlar", "3,4,5", "--onay", ONAY, "--asama", "yaz", "--plan", str(TMP / "p_toplu_i.json"))
    kontrol("FAIL onay toplu yaz: hazirlikta atlanan (TAMAM) satir yaz oncesi HATA oldu -> atlandi sayilmaz, ONAYLANMADI, cikis 1",
            rc0 == 0 and "3" in pl.get("atlanan", {}) and rc == 1 and "satir 3: ONAYLANMADI (hazirlikta atlanan satir sonradan degisti)" in out
            and "satir 3: zaten ONAY" not in out and satir_al(otr, 3)["ONAY_OZET"] == oz0
            and satir_al(otr, 3)["DURUM"].startswith("HATA") and satir_al(otr, 4)["ONAY"] == ONAY)
    # DUSUK-3: icerik degisti ama kayitli ONAY_OZET ayni kaldi -> yeniden hesaplanan ozet farkli, ONAYLANMADI, cikis 1
    otr, rc0, _, pl = islenmis_kur("TAMAM 2026-12-16 15:00")
    oz0 = satir_al(otr, 3)["ONAY_OZET"]
    otr.satirlar[0][otr.baslik.index("metin")] = "yaz oncesi degisti, ozet hucresi eski"
    rc, out = kos(otr, "onayla", "--satirlar", "3,4,5", "--onay", ONAY, "--asama", "yaz", "--plan", str(TMP / "p_toplu_i.json"))
    kontrol("FAIL onay toplu yaz: atlanan satirin icerigi degisti, ONAY_OZET ayni -> yeniden hesaplanan ozet farki, ONAYLANMADI, cikis 1",
            rc0 == 0 and rc == 1 and "yeniden hesaplanan ozet" in out and "satir 3: zaten ONAY" not in out
            and satir_al(otr, 3)["ONAY_OZET"] == oz0 and secim.ozet(satir_al(otr, 3), []) != oz0)
    # eski bicim plan (atlanan = duz ozet metni) -> yeniden hesaplanamaz, ONAYLANMADI
    otr, rc0, _, pl = islenmis_kur("TAMAM 2026-12-16 15:00")
    pl["atlanan"]["3"] = pl["atlanan"]["3"]["ozet"]
    (TMP / "p_toplu_e.json").write_text(json.dumps(pl))
    rc, out = kos(otr, "onayla", "--satirlar", "3,4,5", "--onay", ONAY, "--asama", "yaz", "--plan", str(TMP / "p_toplu_e.json"))
    kontrol("FAIL onay toplu yaz: plan 'atlanan' eski bicim (md5 yok) -> ONAYLANMADI, cikis 1",
            rc == 1 and "eski/bozuk bicim" in out)

    otr, rows, plan = kur(2)
    otr.satirlar[0][otr.baslik.index("ONAY")] = ONAY
    otr.satirlar[0][otr.baslik.index("DURUM")] = "HATA 2026-12-16 15:00"
    rc, out = yaz(otr, ["3", "4"], plan)
    kontrol("FAIL onay toplu: ayni onayla HATA satiri atlanmaz, ONAYLANMADI (cikis 1), digeri yazilir",
            rc == 1 and "satir 3: ONAYLANMADI" in out and satir_al(otr, 4)["ONAY"] == ONAY)

    # bekleme sirasinda takvim degisti: icerik -> DUR, kayma (satir eklendi) -> DUR; ONAY yazilmaz
    otr, rows, plan = kur()
    otr.yaz_kodlari = [429]
    rc, out = yaz(otr, nolar, plan, olay=lambda: otr.satirlar[4].__setitem__(otr.baslik.index("metin"), "elle degisti"))
    kontrol("FAIL onay toplu: 429 beklemesinde satir icerigi degisti -> yeniden denemeden once DUR, ONAY yok",
            rc == 2 and "yazimdan hemen once" in out and len(postlar(otr)) == 1 and all(satir_al(otr, r["satir_no"])["ONAY"] == "" for r in rows))
    otr, rows, plan = kur()
    otr.yaz_kodlari = [429]
    rc, out = yaz(otr, nolar, plan, olay=lambda: otr.satirlar[2].__setitem__(otr.baslik.index("DURUM"), "BEKLIYOR 2026-12-16 15:01"))
    kontrol("FAIL onay toplu: 429 beklemesinde DURUM BEKLIYOR oldu -> yeniden denemeden once DUR (cikis 2), ONAY yok",
            rc == 2 and "satir 5: yazimdan hemen once" in out and len(postlar(otr)) == 1
            and all(satir_al(otr, r["satir_no"])["ONAY"] == "" for r in rows))
    otr, rows, plan = kur()
    otr.yaz_kodlari = [429]
    rc, out = yaz(otr, nolar, plan, olay=lambda: otr.satirlar.insert(0, ["2"] + [""] * (len(otr.baslik) - 1)))
    kontrol("FAIL onay toplu: 429 beklemesinde satir eklendi (kayma) -> DUR, ONAY yok",
            rc == 2 and "kaydi" in out and len(postlar(otr)) == 1 and not any(r[otr.baslik.index("ONAY")] for r in otr.satirlar))
    otr, rows, plan = kur()
    otr.yaz_kodlari = [429]

    def sutun_ekle():
        otr.baslik = ["yeni_sutun"] + list(otr.baslik)
    rc, out = yaz(otr, nolar, plan, olay=sutun_ekle)
    kontrol("FAIL onay toplu: 429 beklemesinde sutun eklendi (baslik kaydi) -> DUR, yeniden deneme yok",
            rc == 2 and "basligi degisti" in out and len(postlar(otr)) == 1)


def senaryo_inceleme_bulgulari():
    sifirla()
    acik()
    otr = Oturum([satir(3, "threads", "metin")])
    otr.kaydir = True
    rc, out = kos(otr, "yayin")
    kontrol("FAIL satir kaymasi: yayin yok + DUR uyarisi", not any(c[1].endswith("/threads") for c in otr.cagri) and rc == 1
            and "kaydi" in "".join(p.read_text() for p in DRIVE.rglob("SOSYAL_HATA_*")))
    sifirla()
    otr = Oturum([satir(3, "threads", "metin"), satir(4, "threads", "metin")])
    otr.tamam_yaz_hata = True
    rc, out = kos(otr, "yayin")
    uy = "".join(p.read_text() for p in DRIVE.rglob("SOSYAL_HATA_*"))
    d3 = satir_al(otr, 3)
    kontrol("FAIL TAMAM yazilamadi: HATA yazilmaz, YAYINLANDI uyarisi, kosu durur",
            d3["DURUM"].startswith("BEKLIYOR") and "YAYINLANDI no=THPOST1" in uy and satir_al(otr, 4)["DURUM"] == ""
            and sum(1 for c in otr.cagri if c[1].endswith("/threads_publish")) == 1)
    sifirla()
    eski = (SIMDI - timedelta(minutes=70)).strftime("%Y-%m-%dT%H:%M%z")
    otr = Oturum([satir(3, "threads", "metin", durum=f"BEKLIYOR {eski}")])
    rc, _ = kos(otr, "yayin")
    kontrol("FAIL eski BEKLIYOR: uyari, yayin yok", rc == 1 and "BEKLIYOR 1 saatten eski" in
            "".join(p.read_text() for p in DRIVE.rglob("SOSYAL_HATA_*")) and not any(c[1].endswith("/threads") for c in otr.cagri))
    kontrol("eski BEKLIYOR: UYARILDI isareti", "UYARILDI" in satir_al(otr, 3)["not"])
    rc2, _ = kos(otr, "yayin")
    kontrol("eski BEKLIYOR: ikinci kosuda tekrar uyari yok", rc2 == 0)
    sifirla()
    cok = (SIMDI - timedelta(minutes=150)).strftime("%Y-%m-%dT%H:%M%z")
    otr = Oturum([satir(3, "threads", "metin", durum=f"BEKLIYOR {cok}")])
    rc, _ = kos(otr, "yayin")
    kontrol("FAIL 150 dk eski BEKLIYOR da uyarir (zaman asimi boslugu yok)", rc == 1)
    sifirla()
    otr = Oturum([satir(3, "threads", "metin", saat=+5, onay=False)])
    otr.satirlar[0][otr.baslik.index("yz_beyani")] = ""
    rc, _ = kos(otr, "yayin")
    kontrol("gelecek tarihli eksik taslak uyari vermez", rc == 0 and not list(DRIVE.rglob("SOSYAL_HATA_*")))
    sifirla()
    genel(12, 1, ".jpg", JPG_A)
    drive_koy("SOSYAL/h916.jpg", jpeg(1080, 1920))
    genel(13, 1, ".jpg", jpeg(1080, 1920))
    otr = Oturum([satir(12, "threads", "gorsel", "SOSYAL/a.jpg"), satir(13, "instagram", "hikaye", "SOSYAL/h916.jpg")])
    rc, _ = kos(otr, "yayin")
    th = [c for c in otr.cagri if c[1].endswith("/threads") and c[0] == "POST"]
    ig = [c for c in otr.cagri if c[1].endswith("/media") and c[0] == "POST"]
    kontrol("Threads gorsel: IMAGE + image_url", rc == 0 and th and th[0][3]["media_type"] == "IMAGE" and th[0][3]["image_url"] == genel_url(JPG_A, ".jpg"))
    kontrol("IG hikaye: STORIES + image_url", ig and ig[0][3]["media_type"] == "STORIES" and "image_url" in ig[0][3])
    ortak.gizle("XYZTOKEN98765")
    t = ortak.temizle('{"access_token": "ABCDEF123456789", "refresh_token":"QWERTY987654321", "upload_url": "https://x/y"}')
    kontrol("temizle JSON anahtarlari", "ABCDEF123456789" not in t and "QWERTY987654321" not in t and "https://x/y" not in t)
    try:
        ortak.Http(type("O", (), {"request": lambda *a, **k: Y(418, {"weird": "LEAKVALUE123"})})()).iste("GET", "https://a.b/c")
    except ortak.Hata as e:
        kontrol("FAIL bilinmeyen hata govdesi metne girmez", "LEAKVALUE123" not in str(e))
    out = io.StringIO()
    os.environ["YT_CLIENT_ID"] = "ytcid"
    with contextlib.redirect_stdout(out):
        izin.main(["link", "youtube"])
    st = json.loads((DRIVE / "ASTROLOVE/TEMP/SOSYAL_IZIN_STATE_YOUTUBE.json").read_text())["state"]
    kontrol("izin link: link ve state loga yazilmaz, Drive'da", st not in out.getvalue() and "accounts.google.com" not in out.getvalue()
            and st in (DRIVE / "ASTROLOVE/TEMP/SOSYAL_IZIN_LINK_YOUTUBE.txt").read_text())


def senaryo_gizli_test():
    sifirla()
    os.environ["SOSYAL_YAYIN_ACIK"] = ""
    for x in calis.ANAHTAR.values():
        os.environ[x] = ""
    rows = [satir(20, "youtube", "short", "SOSYAL/aries-and-leo-pin-video.mp4", gorunurluk="private"),
            satir(21, "facebook", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4", gorunurluk="taslak"),
            satir(24, "facebook", "gorsel", "SOSYAL/a.jpg", gorunurluk="taslak"),
            satir(22, "instagram", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4"),
            satir(23, "youtube", "short", "SOSYAL/aries-and-leo-pin-video.mp4", gorunurluk="public"),
            satir(25, "facebook", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4")]
    genel(22, 1, ".mp4", b"REEL")
    otr = Oturum(rows)
    rc, out = kos(otr, "yayin", "--gizli-test", "20")
    yt = [c for c in otr.cagri if "upload/youtube" in c[1] and c[0] == "POST"]
    kontrol("gizli test YT: private yuklendi, ana anahtar kapaliyken", rc == 0 and satir_al(otr, 20)["DURUM"].startswith("TAMAM")
            and len(yt) == 1 and yt[0][5]["status"]["privacyStatus"] == "private")
    kontrol("gizli test YT: diger onayli satirlara dokunulmadi", all(satir_al(otr, n)["DURUM"] == "" for n in (21, 22, 23, 24, 25))
            and not any(c[1].endswith("/media") for c in otr.cagri))
    rc, out = kos(otr, "yayin", "--gizli-test", "21")
    fin = [c for c in otr.cagri if c[1].endswith("/video_reels") and (c[3] or {}).get("upload_phase") == "finish"]
    kontrol("gizli test FB reel: video_state=DRAFT", rc == 0 and len(fin) == 1 and fin[0][3]["video_state"] == "DRAFT")
    rc, out = kos(otr, "yayin", "--gizli-test", "24")
    ph = [c for c in otr.cagri if c[1].endswith("/photos")]
    kontrol("gizli test FB gorsel: published=false", rc == 0 and len(ph) == 1 and ph[0][3]["published"] == "false")
    for n, ad in (("23", "youtube public"), ("22", "instagram"), ("25", "facebook bos gorunurluk"), ("99", "olmayan satir")):
        once = len(otr.cagri)
        rc, out = kos(otr, "yayin", "--gizli-test", n)
        yazim = [c for c in otr.cagri[once:] if c[0] != "GET" and "oauth2" not in c[1]]
        kontrol(f"FAIL gizli test {ad}: DUR, yazim yok", rc == 2 and not yazim and "DUR" in out)
    otr2 = Oturum([satir(28, "youtube", "short", "SOSYAL/aries-and-leo-pin-video.mp4", gorunurluk="private", onay=False),
                   satir(29, "youtube", "short", "SOSYAL/aries-and-leo-pin-video.mp4", gorunurluk="private", saat=+3)])
    for n, ad in (("28", "onaysiz"), ("29", "zamani gelmemis")):
        rc, out = kos(otr2, "yayin", "--gizli-test", n)
        kontrol(f"FAIL gizli test {ad}: cikis 1 + 'yayinlanmadi'", rc == 1 and "yayinlanmadi" in out
                and not any("upload/youtube" in c[1] for c in otr2.cagri))
    sifirla()
    acik()
    otr = Oturum([satir(26, "facebook", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4")])
    kos(otr, "yayin")
    fin = [c for c in otr.cagri if c[1].endswith("/video_reels") and (c[3] or {}).get("upload_phase") == "finish"]
    kontrol("FB normal satir: PUBLISHED (gizli kip yalniz taslakta)", fin and fin[0][3]["video_state"] == "PUBLISHED")
    otr = Oturum([satir(27, "facebook", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4", gorunurluk="gizli")])
    rc, _ = kos(otr, "yayin")
    kontrol("FAIL FB gecersiz gorunurluk: GECERSIZ, yayin yok", rc == 1 and not any(c[1].endswith("/video_reels") for c in otr.cagri))


def senaryo_video_kaynak():
    import video_kaynak as V
    sifirla()
    eski = VAYAR.read_text()
    tam = json.loads(eski)
    kontrol("video kaynagi: dogru yol gecer", V.medya_hatasi("SOSYAL/cancer-and-libra-pin-video.mp4") == "")
    kontrol("video kaynagi: yol yardimcisi", V.yol("CANCER_LIBRA") == "SOSYAL/cancer-and-libra-pin-video.mp4")
    kontrol("video kaynagi: ayni burc cifti gecer", V.medya_hatasi("SOSYAL/leo-and-leo-pin-video.mp4") == "")
    kontrol("video kaynagi: JPEG kontrol disi", V.medya_hatasi("BASKA/a.jpg") == "")
    for yol, ad in (("ASTROLOVE/TEMP/SOSYAL_VIDEO_P_78_20261020/cancer-and-libra-astroloveart-reel.mp4", "eski mockup videosu"),
                    ("BASKA/cancer-and-libra-pin-video.mp4", "yanlis klasor"), ("SOSYAL/libra-and-cancer-pin-video.mp4", "alfabetik degil"),
                    ("SOSYAL/cancer-and-dragon-pin-video.mp4", "gecersiz burc"), ("SOSYAL/sub/cancer-and-libra-pin-video.mp4", "alt klasor"),
                    ("X/old-reel.mp4/", "sonda /"), ("SOSYAL/CANCER-and-libra-pin-video.MP4", "buyuk harf"), ("X/eski.mp4 ", "sonda bosluk")):
        kontrol(f"FAIL video kaynagi: {ad}", V.medya_hatasi(yol) != "")
    for bozuk, ad in (({**tam, "onay": ""}, "onay bos"), ({**tam, "klasor": ""}, "klasor bos"), ({**tam, "onay": "serdar"}, "onay bicimi"),
                      ({**tam, "ad_kalibi": ""}, "kalip bos"), ([1], "JSON nesne degil"), ("{bozuk", "JSON bozuk")):
        VAYAR.write_text(bozuk if isinstance(bozuk, str) else json.dumps(bozuk))
        kontrol(f"FAIL video kaynagi ayari {ad}: hicbir mp4 gecmez", V.medya_hatasi("SOSYAL/cancer-and-libra-pin-video.mp4") != "")
    VAYAR.write_text(json.dumps({**tam, "onay": ""}))
    acik()
    otr = Oturum([satir(30, "youtube", "short", "SOSYAL/aries-and-leo-pin-video.mp4", gorunurluk="private")])
    rc, _ = kos(otr, "yayin")
    kontrol("FAIL ayar onaysizken onayli video satiri yayinlanmaz (GECERSIZ)", rc == 1 and satir_al(otr, 30)["DURUM"] == ""
            and not any("upload/youtube" in c[1] for c in otr.cagri))
    otr = Oturum([satir(31, "facebook", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4", onay=False)])
    rc, _ = kos(otr, "onayla", "--satirlar", "31", "--onay", "SERDAR_20261207", "--asama", "hazirla", "--plan", str(TMP / "p31.json"))
    kontrol("FAIL ayar onaysizken onayla video satirini hazirlamaz", rc == 1 and "31" not in json.loads((TMP / "p31.json").read_text())["satirlar"])
    VAYAR.write_text(eski)
    gercek = json.loads((KOK.parents[2] / "config/sosyal_video_kaynak.json").read_text())
    kontrol("depodaki ayar: onayli E3 v2 seti (YAYIN alt klasoru, -e3.mp4), kapak klasoru, onay KARARLAR_20261216_17",
            gercek.get("klasor") == "OFIS/VIDEO15_E3_78_20261211_v2/YAYIN" and gercek.get("onay") == "SERDAR_20261216 (KARARLAR_20261216_17)"
            and gercek.get("ad_kalibi") == "{a}-and-{b}-e3.mp4" and gercek.get("kapak_klasor") == "OFIS/SOSYAL_KAPAK_78_20261216"
            and gercek.get("kapak_kalibi") == "{a}-and-{b}-astroloveart-kapak.jpg" and V.ONAY_RX.match(gercek["onay"]))
    # depodaki ayarla kalip kapisi: e3 yayin dosyasi gecer; -sessiz / -onizleme / baska klasor / eski 15s adi reddedilir
    VAYAR.write_text(json.dumps(gercek))
    try:
        D = "OFIS/VIDEO15_E3_78_20261211_v2"
        kontrol("gercek ayar: YAYIN/cancer-and-leo-e3.mp4 gecer, yol/kapak yardimcilari", V.medya_hatasi(f"{D}/YAYIN/cancer-and-leo-e3.mp4") == ""
                and V.yol("CANCER_LEO") == f"{D}/YAYIN/cancer-and-leo-e3.mp4" and V.video_cifti(f"{D}/YAYIN/leo-and-leo-e3.mp4") == ("leo", "leo")
                and V.kapak_yol("CANCER_LEO") == "OFIS/SOSYAL_KAPAK_78_20261216/cancer-and-leo-astroloveart-kapak.jpg"
                and V.kapak_hatasi(V.kapak_yol("CANCER_LEO")) == "")
        for yol, ad in ((f"{D}/YAYIN/cancer-and-leo-e3-sessiz.mp4", "-sessiz"), (f"{D}/SESSIZ/cancer-and-leo-e3-sessiz.mp4", "SESSIZ klasoru"),
                        (f"{D}/YAYIN/cancer-and-leo-e3-onizleme.mp4", "-onizleme"), (f"{D}/ONIZLEME/cancer-and-leo-e3-onizleme.mp4", "ONIZLEME klasoru"),
                        (f"{D}/cancer-and-leo-e3.mp4", "ust klasor"), (f"{D}/YAYIN/cancer-and-leo-astroloveart-15s.mp4", "eski 15s adi"),
                        (f"{D}/YAYIN/leo-and-cancer-e3.mp4", "alfabetik degil")):
            kontrol(f"FAIL gercek ayar video kalibi: {ad} reddedilir", V.medya_hatasi(yol) != "" and V.video_cifti(yol) is None)
        for onay in ("SERDAR_20261216 (KARARLAR_20261216_17) x", "SERDAR_20261216 KARARLAR_20261216_17", "SERDAR_20261216 ()",
                     "serdar_20261216 (KARARLAR_20261216_17)", "(KARARLAR_20261216_17)"):
            VAYAR.write_text(json.dumps({**gercek, "onay": onay}))
            kontrol(f"FAIL onay bicimi reddedilir: {onay!r}", V.medya_hatasi(f"{D}/YAYIN/cancer-and-leo-e3.mp4") != "")
        # O2: yalniz ASCII rakam ([0-9]) ve \Z (sonda "\n" kabul edilmez)
        for onay, ad in (("SERDAR_20261216 (KARARLAR_20261216_17)\n", "sonda satir sonu"), ("SERDAR_2026121٦", "Arapca-Hint rakami"),
                         ("SERDAR_20261216 (KARARLAR_20261216_１７)", "tam genislik rakam"), ("SERDAR_20261216\n", "kisa bicim + satir sonu")):
            kontrol(f"FAIL O2 ONAY_RX reddeder: {ad}", V.ONAY_RX.match(onay) is None)
        kontrol("O2 ONAY_RX: iki gecerli bicim gecer", bool(V.ONAY_RX.match("SERDAR_20261216")) and bool(V.ONAY_RX.match("SERDAR_20261216 (KARARLAR_20261216_17)")))
        VAYAR.write_text(json.dumps({**gercek, "onay": "SERDAR_2026121٦"}))
        kontrol("FAIL O2 ayarda Unicode rakamli onay: video gecmez", V.medya_hatasi(f"{D}/YAYIN/cancer-and-leo-e3.mp4") != "")
        VAYAR.write_text(json.dumps(gercek))
        kontrol("FAIL D2 eski gecici kapak klasoru reddedilir",
                V.kapak_hatasi("ASTROLOVE/TEMP/VIDEO_V9_20261012/KAPAK/cancer-and-leo-astroloveart-kapak.jpg") != "")
    finally:
        VAYAR.write_text(eski)


def senaryo_abd():
    sifirla()
    acik()
    # D1 (16 Ara): poster78 ilani (or. 4570143387 CANCER_LEO) linkli her satir PLAN78 notu ister; bu eski senaryo satirlari
    # (gorsel/reel, notsuz) poster78 disi ilan linkiyle kurulur (ilk yorum davranisi ayni)
    L = "https://astroloveart.etsy.com/listing/1"
    genel(41, 1, ".jpg", JPG_A)
    genel(43, 1, ".jpg", JPG_A)
    otr = Oturum([satir(40, "facebook", "gorsel", "SOSYAL/a.jpg", link=L), satir(41, "instagram", "gorsel", "SOSYAL/a.jpg", alt="Gold symbol on navy"),
                  satir(42, "youtube", "short", "SOSYAL/aries-and-leo-pin-video.mp4", gorunurluk="public"),
                  satir(43, "threads", "gorsel", "SOSYAL/a.jpg", pano="zodiac art")])
    rc, out = kos(otr, "yayin")
    yrm = [c for c in otr.cagri if c[1].endswith("/comments")]
    kontrol("FB: Etsy linki ilk yorum (gonderi no uzerine)", rc == 0 and len(yrm) == 1 and yrm[0][3]["message"] == L and "9001_55/comments" in yrm[0][1])
    fph = [c for c in otr.cagri if c[0] == "POST" and c[1].endswith("/photos")]
    kontrol("FB gorsel /photos: metin 'caption' alaninda (resmi v27.0), 'message' gonderilmez",
            len(fph) == 1 and fph[0][3].get("caption") == "Hello stars" and "message" not in fph[0][3])
    ig = [c for c in otr.cagri if c[1].endswith("/media") and c[0] == "POST"]
    kontrol("IG gorsel: alt_text gonderildi", ig and ig[0][3].get("alt_text") == "Gold symbol on navy")
    yt = [c for c in otr.cagri if "upload/youtube" in c[1] and c[0] == "POST"]
    kontrol("YT: defaultLanguage en, defaultAudioLanguage YOK (17 Ara tani: zxx 400), containsSyntheticMedia ACIKCA False (KARARLAR_20261216_58)",
            yt and yt[0][5]["snippet"]["defaultLanguage"] == "en" and "defaultAudioLanguage" not in yt[0][5]["snippet"]
            and yt[0][5]["status"].get("containsSyntheticMedia", "YOK") is False)
    th = [c for c in otr.cagri if c[1].endswith("/threads") and c[0] == "POST"]
    kontrol("Threads: topic_tag gonderildi", th and th[0][3].get("topic_tag") == "zodiac art")
    sifirla()
    otr = Oturum([satir(44, "facebook", "gorsel", "SOSYAL/a.jpg", link=L)])
    otr.yorum_hata = True
    rc, out = kos(otr, "yayin")
    d = satir_al(otr, 44)
    kontrol("FAIL FB ilk yorum hatasi: gonderi TAMAM kalir, uyari + not", d["DURUM"].startswith("TAMAM") and "UYARI ilk yorum" in d["not"]
            and rc == 1 and any("YAYINLANDI no=9001_55" in p.read_text() for p in DRIVE.rglob("SOSYAL_HATA_*")))
    sifirla()
    otr = Oturum([satir(45, "facebook", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4", gorunurluk="taslak", link=L)])
    kos(otr, "yayin", "--gizli-test", "45")
    kontrol("FB taslakta ilk yorum yok", not any(c[1].endswith("/comments") for c in otr.cagri))
    otr = Oturum([satir(46, "threads", "metin", pano="bad.tag")])
    rc, _ = kos(otr, "yayin")
    kontrol("FAIL Threads konu etiketinde '.' GECERSIZ", rc == 1 and not any(c[1].endswith("/threads") for c in otr.cagri))


def senaryo_abd2():
    import takvim
    eski = Oturum([satir(50, "threads", "metin")])
    eski.baslik = [c for c in secim.SUTUNLAR if c != "alt_metin"]
    eski.satirlar = [r[:-1] for r in eski.satirlar]
    acik()
    rc, out = kos(eski, "yayin")
    kontrol("eski 15 sutunlu takvim: DUR yok, yayin calisir", rc == 0 and "eksik sutun" not in out
            and any(c[1].endswith("/threads_publish") for c in eski.cagri))
    s0 = satir(51, "threads", "metin", onay=False)
    d = dict(s0); d.pop("alt_metin")
    kontrol("bos alt_metin onay ozetini degistirmez", secim.ozet(s0, []) == secim.ozet(d, []))
    kontrol("dolu alt_metin ozete girer", secim.ozet({**s0, "alt_metin": "x"}, []) != secim.ozet(s0, []))
    sifirla()
    otr = Oturum([satir(52, "facebook", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4", link="https://astroloveart.etsy.com/listing/1")])
    rc, _ = kos(otr, "yayin")
    yrm = [c for c in otr.cagri if c[1].endswith("/comments")]
    kontrol("FB reel: ilk yorum video no uzerine", rc == 0 and len(yrm) == 1 and "/FBV1/comments" in yrm[0][1])
    otr = Oturum([satir(53, "facebook", "gorsel", "SOSYAL/a.jpg", link="https://astroloveart.etsy.com/listing/1")])
    otr.satirlar[0][otr.baslik.index("not")] = "PLAN78 CANCER_LEO poster"
    otr.yorum_hata = True
    kos(otr, "yayin")
    kontrol("FB yorum hatasi: not sutunundaki plan izi korunur", satir_al(otr, 53)["not"].startswith("PLAN78 CANCER_LEO poster UYARI"))


def senaryo_fb_ai():
    """FB AI isareti YOK (Serdar 16 Ara, KARARLAR_20261216_58: "hicbir yerde AI etiketi yok"): yz_beyani=evet olsa da reel start/finish,
    /photos ve /feed'de is_ai_generated (ya da baska AI alani) gonderilmez; yayin normal TAMAM."""
    def _s(no, tur, medya, yz):
        s = satir(no, "facebook", tur, medya)
        s["yz_beyani"] = yz
        s["ONAY_OZET"] = secim.ozet(s, [hashlib.md5((DRIVE / m).read_bytes()).hexdigest() for m in medya.split(";") if m])
        return s

    def _ai_yok(otr):
        return not any("ai" in k_.lower() for c in otr.cagri if "graph.facebook.com" in c[1] for k_ in (c[3] or {}))

    V = "SOSYAL/cancer-and-libra-pin-video.mp4"
    sifirla()
    acik()
    otr = Oturum([_s(90, "reel", V, "evet"), _s(91, "gorsel", "SOSYAL/a.jpg", "evet"), _s(92, "reel", V, "hayir")])
    rc, out = kos(otr, "yayin")
    fin = [c[3] for c in otr.cagri if c[1].endswith("/video_reels") and c[3].get("upload_phase") == "finish"]
    kontrol("FB AI yok: yz_beyani=evet ve hayir reel finish'te is_ai_generated YOK, satirlar TAMAM", rc == 0 and len(fin) == 2
            and not any("is_ai_generated" in f for f in fin) and all(satir_al(otr, n)["DURUM"].startswith("TAMAM") for n in (90, 91, 92)))
    ph = [c for c in otr.cagri if c[1].endswith("/photos")]
    kontrol("FB AI yok: /photos (evet) alanlar yalniz caption + published; hicbir FB cagrisinda AI alani yok",
            len(ph) == 1 and set(ph[0][3]) == {"caption", "published"} and _ai_yok(otr))
    sifirla()
    otr = Oturum([_s(94, "karusel", "SOSYAL/a.jpg;SOSYAL/b.jpg", "evet")])
    rc, out = kos(otr, "yayin")
    fd = [c for c in otr.cagri if c[1].endswith("/feed")]
    kontrol("FB AI yok: karusel /photos + /feed (evet) AI alani yok", rc == 0 and len(fd) == 1 and _ai_yok(otr))
    senaryo_ai_hic()   # IG + Threads kanal duzeyi (senaryo listesine ayri eklenmedi: acik #174 ile ayni satir cakismasin)


class _KanalKayit:
    """Kanal modullerini dogrudan cagirmak icin kayitci sahte http (ag yok): her POST'un data'si kaydedilir."""
    def __init__(self):
        self.post, self.n = [], 0

    def iste(self, yontem, url, token=None, params=None, data=None, **_):
        if yontem == "POST":
            self.post.append((url, dict(data or {})))
            self.n += 1
            return {"id": f"C{self.n}"}, None
        return {"status_code": "FINISHED", "status": "FINISHED"}, None


def senaryo_ai_hic():
    """Serdar 16 Ara (KARARLAR_20261216_58): "hicbir yerde AI etiketi yok". IG ve Threads hicbir turde (reel, hikaye, gorsel,
    karusel ust + cocuk, metin, video) AI alani gondermez; yz_beyani=evet olsa da (yz_beyani K3 + ONAY_OZET sutunu olarak kalir)."""
    from kanal import instagram as IG, threads as TH
    g = [{"tip": "gorsel", "url": f"https://m.example/{i}.jpg"} for i in range(4)]
    v = [{"tip": "video", "url": "https://m.example/v.mp4"}]
    k_ig, k_th = {"token": "t", "ig_id": "1"}, {"token": "t", "th_id": "2"}

    def ig(tur, medya):
        h = _KanalKayit()
        IG.yayinla(h, k_ig, {"tur": tur, "metin": "m", "yz_beyani": "evet"}, medya, uyku=lambda *_: None)
        return [d for u, d in h.post if u.endswith("/media")]

    def th(tur, medya):
        h = _KanalKayit()
        TH.yayinla(h, k_th, {"tur": tur, "metin": "m", "yz_beyani": "evet"}, medya, uyku=lambda *_: None)
        return [d for u, d in h.post if u.endswith("/threads")]

    def ai_yok(c):
        return not any("ai" in k_.lower().split("_") for d in c for k_ in d)

    for tur, medya, n, tip in (("karusel", g, 5, "CAROUSEL"), ("gorsel", g[:1], 1, None), ("hikaye", g[:1], 1, "STORIES"),
                               ("hikaye", v, 1, "STORIES"), ("reel", v, 1, "REELS")):
        c = ig(tur, medya)
        kontrol(f"AI yok: IG {tur} ({medya[0]['tip']}) yz_beyani=evet iken is_ai_generated gonderilmez",
                len(c) == n and (tip is None or c[-1].get("media_type") == tip) and ai_yok(c) and not any("is_ai_generated" in d for d in c))
    for tur, medya, n, tip in (("karusel", g, 5, "CAROUSEL"), ("gorsel", g[:1], 1, "IMAGE"), ("metin", [], 1, "TEXT"), ("video", v, 1, "VIDEO")):
        c = th(tur, medya)
        kontrol(f"AI yok: Threads {tur} yz_beyani=evet iken is_made_with_ai gonderilmez",
                len(c) == n and c[-1].get("media_type") == tip and ai_yok(c) and not any("is_made_with_ai" in d for d in c))


def senaryo_fb_surum():
    """FB Graph API surumu (Merkez 16 Ara): varsayilan v27.0; graph + rupload adresleri /v27.0/; FB_API_VERSION ortam degiskeni gecerli;
    sosyal-yayin.yml yayin isinde FB_API_VERSION=v27.0 acik yazili."""
    import importlib
    import yaml
    from kanal import facebook as F
    eski = os.environ.pop("FB_API_VERSION", None)
    try:
        importlib.reload(F)
        importlib.reload(izin)
        kontrol("FB surum: kod varsayilani v27.0 (facebook + izin)", F.VER == "v27.0" and F.BASE.endswith("/v27.0")
                and F.RUPLOAD.endswith("/video-upload/v27.0") and izin.FB_G.endswith("/v27.0"))
        sifirla()
        acik()
        L = "https://astroloveart.etsy.com/listing/1"
        otr = Oturum([satir(96, "facebook", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4", link=L), satir(97, "facebook", "gorsel", "SOSYAL/a.jpg", link=L),
                      satir(98, "facebook", "karusel", "SOSYAL/a.jpg;SOSYAL/b.jpg")])
        rc, out = kos(otr, "yayin")
        fb = [c[1] for c in otr.cagri if "facebook.com" in c[1]]
        ucl = {u.rsplit("/", 1)[1] for u in fb}
        kontrol("FB surum: tum FB istekleri /v27.0/ (graph + rupload), v21 yok", rc == 0 and fb and all("/v27.0/" in u for u in fb)
                and not any("v21" in u for u in fb) and {"video_reels", "photos", "feed", "comments"} <= ucl
                and any(u.startswith("https://rupload.facebook.com/video-upload/v27.0/") for u in fb))
        os.environ["FB_API_VERSION"] = "v99.0"
        importlib.reload(F)
        sifirla()
        acik()
        otr = Oturum([satir(99, "facebook", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4")])
        rc, out = kos(otr, "yayin")
        fb = [c[1] for c in otr.cagri if "facebook.com" in c[1]]
        kontrol("FB surum: FB_API_VERSION ortam degiskeni gecerli (v99.0)", rc == 0 and fb and all("/v99.0/" in u for u in fb))
    finally:
        os.environ.pop("FB_API_VERSION", None)
        if eski is not None:
            os.environ["FB_API_VERSION"] = eski
        importlib.reload(F)
        importlib.reload(izin)
    y = yaml.safe_load((KOK.parents[2] / ".github/workflows/sosyal-yayin.yml").read_text())
    kontrol("yml: yayin isinde FB_API_VERSION=v27.0", y["jobs"]["yayin"]["env"].get("FB_API_VERSION") == "v27.0")

def senaryo_boyut():
    import medya as M
    f = TMP / "olc.jpg"
    for veri, beklenen, ad in ((JPG_A, (1080, 1350), "4:5"), (JPG_23, (1000, 1500), "2:3"), (b"JPG degil", None, "bozuk")):
        f.write_bytes(veri)
        kontrol(f"jpeg_boyut: {ad}", M.jpeg_boyut(f) == beklenen)
    def exifli(yon):   # CI'da Pillow yok: APP1 Exif elle (MM, IFD0, Orientation SHORT)
        tiff = b"MM\x00*\x00\x00\x00\x08" + (1).to_bytes(2, "big") + (0x0112).to_bytes(2, "big") + (3).to_bytes(2, "big") \
            + (1).to_bytes(4, "big") + yon.to_bytes(2, "big") + b"\x00\x00" + b"\x00\x00\x00\x00"
        app1 = b"Exif\x00\x00" + tiff
        return JPG_A[:2] + b"\xff\xe1" + (len(app1) + 2).to_bytes(2, "big") + app1 + JPG_A[2:]
    f.write_bytes(exifli(6))
    kontrol("FAIL jpeg_boyut: EXIF yon 6 reddedilir", M.jpeg_boyut(f) is None)
    f.write_bytes(exifli(1))
    kontrol("jpeg_boyut: EXIF yon 1 gecer", M.jpeg_boyut(f) == (1080, 1350))
    f.write_bytes(JPG_A[:2] + b"\xff\xff" + JPG_A[2:])
    kontrol("jpeg_boyut: 0xFF dolgu baytlari", M.jpeg_boyut(f) == (1080, 1350))
    sifirla()
    drive_koy("SOSYAL/p23.jpg", JPG_23)
    acik()
    for p in ("instagram", "facebook", "threads"):
        otr = Oturum([satir(60, p, "gorsel", "SOSYAL/p23.jpg")])
        genel(60, 1, ".jpg", JPG_23)
        rc, out = kos(otr, "yayin")
        kontrol(f"FAIL {p}: 2:3 pin gonderilmez (MEDYA)", rc == 1 and "1080x1350" in out and satir_al(otr, 60)["DURUM"] == ""
                and not any(c[0] == "POST" and ("/media" in c[1] or "/photos" in c[1] or c[1].endswith("/threads")) for c in otr.cagri))
    drive_koy("SOSYAL/h.jpg", jpeg(1080, 1920))
    genel(62, 1, ".jpg", jpeg(1080, 1920))
    otr = Oturum([satir(62, "instagram", "hikaye", "SOSYAL/h.jpg")])
    rc, _ = kos(otr, "yayin")
    kontrol("IG hikaye: 9:16 1080x1920 gecer", rc == 0 and satir_al(otr, 62)["DURUM"].startswith("TAMAM"))
    otr = Oturum([satir(61, "instagram", "gorsel", "SOSYAL/p23.jpg", onay=False)])
    rc, _ = kos(otr, "onayla", "--satirlar", "61", "--onay", "SERDAR_20261207", "--asama", "hazirla", "--plan", str(TMP / "p61.json"), "--medya-kok", str(TMP / "m61"))
    kontrol("FAIL onayla: 2:3 gorsel IG satiri hazirlanmaz", rc == 1 and "61" not in json.loads((TMP / "p61.json").read_text())["satirlar"])


def senaryo_yml():
    import yaml
    w = KOK.parents[2] / ".github/workflows"
    d = yaml.safe_load((w / "sosyal-yayin.yml").read_text())
    j, o = d["jobs"]["yayin"], d["jobs"]["onayla"]
    kontrol("yml: zamanli kosu anahtara bagli", "vars.SOSYAL_YAYIN_ACIK == 'true'" in j["if"] and "schedule" in j["if"])
    kontrol("yml: yayin isi onayla calistirmaz", "inputs.mod != 'onayla'" in j["if"] and "onayla" not in j["steps"][-1]["run"])
    kontrol("yml: onayla isi environment kapili, zamanli kosuda yok", o.get("environment") == "sosyal-onay"
            and "schedule" not in o["if"] and o["steps"][0]["name"] == "Onay kapisi var mi" and "SOSYAL_ONAY_KAPISI" in str(o["steps"][0]))
    kontrol("yml: ayri kilit gruplari", j["concurrency"]["group"] != o["concurrency"]["group"] and "concurrency" not in d)
    kontrol("yml: elle kuru varsayilan acik", d[True]["workflow_dispatch"]["inputs"]["kuru"]["default"] is True)
    kontrol("yml: gizli test girdisi bos varsayilan, yalniz dispatch", d[True]["workflow_dispatch"]["inputs"]["gizli_test_satir"]["default"] == ""
            and "workflow_dispatch" in str(j["steps"][-1]["env"]["GIZLI"]))
    adim = [x.get("name") for x in o["steps"]]
    kontrol("yml: ONAY yazimi medya push'undan sonra", adim.index("ONAY yaz (yalniz onayla, medya push'undan sonra)") > adim.index("Medya push (yalniz onayla)"))
    for f in ("sosyal-izin.yml", "sosyal-token-yenile.yml", "sosyal-olcum-kendi.yml", "sosyal-yayin.yml"):
        y = yaml.safe_load((w / f).read_text())
        girdiler = (y[True].get("workflow_dispatch") or {}).get("inputs") or {}
        kontrol(f"yml {f}: sir girdi degil", not any(k.upper().startswith(("OAUTH", "TOKEN", "SECRET", "KOD")) for k in girdiler))


def senaryo_http_kurali():
    h = ortak.Http(Oturum([]))
    try:
        h.iste("GET", "https://graph.instagram.com/v27.0/me", params={"access_token": "x" * 10})
        kontrol("FAIL sir sorguda reddedilir", False)
    except ortak.Hata:
        kontrol("FAIL sir sorguda reddedilir", True)
    ortak.gizle("SIRSIR123456")
    t = ortak.temizle("x https://a.b/c?access_token=SIRSIR123456&y=1 Bearer abcdefghijkl SIRSIR123456 code=ZZZ")
    kontrol("temizle: adres sorgusu, Bearer, sir, code", "SIRSIR123456" not in t and "abcdefghijkl" not in t and "ZZZ" not in t)


def senaryo_izin():
    sifirla()
    os.environ["OAUTH_KOD_IG"] = "KODSAHTE123456#_"
    otr = Oturum([])
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = izin.main(["cevir", "instagram"], http=ortak.Http(otr))
    k = json.loads((DRIVE / "ASTROLOVE/TEMP/SOSYAL_INSTAGRAM_TOKEN.json").read_text())
    kontrol("izin cevir IG: token + hesap Drive'da", rc == 0 and k["token"] == TOK["instagram"] and k["ig_id"] == "1784")
    kontrol("izin cevir IG: kod sirri silindi", any(c[0] == "DELETE" and c[1].endswith("/OAUTH_KOD_IG") for c in otr.cagri))
    kontrol("izin cevir IG: logda kod/token yok", sizinti_yok(out.getvalue()))
    os.environ.pop("OAUTH_KOD_IG")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = izin.main(["link", "youtube"])
    lk = (DRIVE / "ASTROLOVE/TEMP/SOSYAL_IZIN_LINK_YOUTUBE.txt")
    kontrol("izin link YT: link + state Drive'da, sir yok", rc == 0 and lk.exists() and lk.read_text().startswith("https://accounts.google.com")
            and "redirect_uri=https%3A%2F%2Fcaliserdar-maker.github.io%2Fastrolove-media%2Fapp%2Foauth.html" in lk.read_text()
            and "YTSECRET" not in lk.read_text() + out.getvalue())
    with contextlib.redirect_stdout(io.StringIO()):
        rc = izin.main(["cevir", "instagram"], http=ortak.Http(Oturum([])))
    kontrol("FAIL izin cevir: kod sirri yok", rc == 1)


def senaryo_fb_cevir():
    os.environ.update(META_APP_ID="1609743017476204", META_APP_SECRET="METASECRET0123456")

    def kos_fb(hesaplar, hedef, sayfa_token=True, page_id="", gecerli=True, liste_hedef=None):
        sifirla()
        (DRIVE / "ASTROLOVE/TEMP/SOSYAL_FACEBOOK_TOKEN.json").unlink()
        os.environ["OAUTH_KOD_FB"] = "KODSAHTE123456"
        os.environ["FB_PAGE_ID"] = page_id
        otr = Oturum([])
        otr.fb = {"hesaplar": hesaplar, "hedef": hedef, "sayfa_token": sayfa_token, "gecerli": gecerli, "liste_hedef": liste_hedef}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = izin.main(["cevir", "facebook"], http=ortak.Http(otr))
        f = DRIVE / "ASTROLOVE/TEMP/SOSYAL_FACEBOOK_TOKEN.json"
        k = json.loads(f.read_text()) if f.exists() else {}
        os.environ.pop("OAUTH_KOD_FB", None)
        os.environ["FB_PAGE_ID"] = ""
        return rc, k, out.getvalue(), otr

    rc, k, out, _ = kos_fb([{"id": "9001", "name": "AstroLoveArt", "access_token": TOK["facebook"]}], [])
    kontrol("FB cevir: /me/accounts dolu -> Sayfa token", rc == 0 and k.get("page_id") == "9001" and k.get("token") == TOK["facebook"])
    rc, k, out, otr = kos_fb([], ["9001"])
    kontrol("FB cevir: /me/accounts BOS -> debug_token secilen Sayfa -> Sayfa token (23 Kas FAIL senaryosu)",
            rc == 0 and k.get("page_id") == "9001" and k.get("token") == TOK["facebook"] and any(c[1].endswith("/debug_token") for c in otr.cagri))
    kontrol("FB cevir: logda sir yok", sizinti_yok(out))
    kontrol("FB cevir: veri erisim bitisi kaydedildi", k.get("veri_erisim_bitis") == "1790000000")
    rc, k, out, _ = kos_fb([], [], page_id="9001")
    kontrol("FB cevir: izin tum Sayfalara (target yok) + FB_PAGE_ID -> Sayfa token", rc == 0 and k.get("page_id") == "9001")
    rc, k, out, _ = kos_fb([], ["9001", "9002"], page_id="9002")
    kontrol("FB cevir: birden cok izinli Sayfa icinden FB_PAGE_ID", rc == 0 and k.get("page_id") == "9002")
    ciktilar = []
    for ad, arg in (("Sayfa token vermezse DUR (business_management onerisi)", dict(hesaplar=[], hedef=["9001"], sayfa_token=False)),
                    ("izin verilmeyen FB_PAGE_ID reddedilir", dict(hesaplar=[], hedef=["9001"], page_id="7777")),
                    ("birden cok izinli Sayfa + FB_PAGE_ID yok -> DUR", dict(hesaplar=[], hedef=["9001", "9002"])),
                    ("debug_token is_valid=false -> DUR", dict(hesaplar=[], hedef=["9001"], gecerli=False)),
                    ("yalniz pages_show_list hedefi olan Sayfa secilmez", dict(hesaplar=[], hedef=["9001"], liste_hedef=["7777"], page_id="7777")),
                    ("pages_manage_posts izni yok -> DUR", dict(hesaplar=[], hedef=None, liste_hedef=["9001"]))):
        rc, k, out, _ = kos_fb(**arg)
        ciktilar.append(out)
        kontrol(f"FAIL FB cevir: {ad}, Drive'a yazim yok", rc == 1 and not k and (not ad.startswith("Sayfa token") or "business_management" in out))
    kontrol("FB cevir: DUR ciktilarinda sir yok", sizinti_yok(*ciktilar))
    sifirla()
    os.environ["FB_CONFIG_ID"] = "CFG123"
    with contextlib.redirect_stdout(io.StringIO()):
        izin.main(["link", "facebook"])
    lk1 = (DRIVE / "ASTROLOVE/TEMP/SOSYAL_IZIN_LINK_FACEBOOK.txt").read_text()
    os.environ["FB_CONFIG_ID"] = ""
    with contextlib.redirect_stdout(io.StringIO()):
        izin.main(["link", "facebook"])
    lk2 = (DRIVE / "ASTROLOVE/TEMP/SOSYAL_IZIN_LINK_FACEBOOK.txt").read_text()
    kontrol("FB link: FB_CONFIG_ID varsa config_id, scope yok", "config_id=CFG123" in lk1 and "scope=" not in lk1)
    kontrol("FB link: config yoksa scope, business_management YOK (varsayilan)", "scope=" in lk2 and "business_management" not in lk2 and "config_id" not in lk2)
    os.environ["FB_ISLETME_IZNI"] = "true"
    with contextlib.redirect_stdout(io.StringIO()):
        izin.main(["link", "facebook"])
    os.environ["FB_ISLETME_IZNI"] = ""
    kontrol("FB link: FB_ISLETME_IZNI=true ise business_management", "business_management" in (DRIVE / "ASTROLOVE/TEMP/SOSYAL_IZIN_LINK_FACEBOOK.txt").read_text())
    for gun, beklenen in ((5, 1), (40, 0)):
        sifirla()
        bit = int((datetime.now(secim.TZ) + timedelta(days=gun)).timestamp())
        drive_koy("ASTROLOVE/TEMP/SOSYAL_FACEBOOK_TOKEN.json", json.dumps({"token": TOK["facebook"], "page_id": "9001", "veri_erisim_bitis": str(bit)}).encode())
        otr = Oturum([])
        with contextlib.redirect_stdout(io.StringIO()):
            rc = token_yenile.main(["facebook"], http=ortak.Http(otr))
        kontrol(f"{'FAIL ' if beklenen else ''}yenile FB: veri erisimi {gun} gun kala -> cikis {beklenen}", rc == beklenen)


def senaryo_yenile():
    sifirla()
    otr = Oturum([])
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = token_yenile.main(["instagram"], http=ortak.Http(otr))
    k = json.loads((DRIVE / "ASTROLOVE/TEMP/SOSYAL_INSTAGRAM_TOKEN.json").read_text())
    kontrol("yenile IG: yeni token Drive'a geri yazildi", rc == 0 and k["token"] == "IGYENI_SAHTE_0123456789" and k.get("bitis"))
    sifirla()
    otr = Oturum([])
    otr.yenile_hata = True
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = token_yenile.main(["instagram"], http=ortak.Http(otr))
    uy = list(DRIVE.rglob("SOSYAL_HATA_*"))
    kontrol("FAIL yenile hata: uyari + cikis 1", rc == 1 and uy)
    kontrol("FAIL yenile hata: token sizmadi", sizinti_yok(out.getvalue()))
    TD = DRIVE / "ASTROLOVE/TEMP"
    for p in ("instagram", "threads"):
        asil, yedek = TD / f"SOSYAL_{p.upper()}_TOKEN.json", TD / f"SOSYAL_{p.upper()}_TOKEN_ONCEKI.json"

        def dene(argv, yama=None):
            sifirla()
            o, o2 = Oturum([]), io.StringIO()
            geri = []
            for nesne, ad, f in yama(o) if yama else ():
                geri.append((nesne, ad, getattr(nesne, ad)))
                setattr(nesne, ad, f)
            try:
                with contextlib.redirect_stdout(o2):
                    r_ = token_yenile.main(argv, http=ortak.Http(o, uyku=lambda s_: None))
            finally:
                for nesne, ad, f in geri:
                    setattr(nesne, ad, f)
            return r_, o, o2.getvalue()

        rc, otr, _ = dene([p])
        kontrol(f"yenile {p}: eski kimlik yedekte, yenisi asil dosyada", rc == 0 and json.loads(yedek.read_text())["token"] == TOK[p]
                and json.loads(asil.read_text())["token"] == "IGYENI_SAHTE_0123456789")
        sifirla()
        once = asil.read_text()
        kanal = token_yenile.DOGRULA[p]

        def bozuk(http, k):
            raise ortak.Hata("yeni token gecersiz")
        rc, otr, _ = dene([p], lambda o: [(kanal, "kimlik_dogrula", bozuk)])
        kontrol(f"FAIL yenile {p}: yeni token dogrulanmazsa Drive'daki kimlik degismez", rc == 1 and asil.read_text() == once and not yedek.exists()
                and any(c[1].endswith("/refresh_access_token") for c in otr.cagri))
        kimlik_yaz = token_yenile.kimlik.yaz

        def yarim(pp, k):
            if k["token"] == "IGYENI_SAHTE_0123456789":
                return token_yenile.kimlik.drive_yaz(token_yenile.kimlik.yol(pp), "{yarim")
            return kimlik_yaz(pp, k)
        rc, otr, _ = dene([p], lambda o: [(token_yenile.kimlik, "yaz", yarim)])
        kontrol(f"FAIL yenile {p}: bozuk yazimda eski kimlik yerine konur", rc == 1 and json.loads(asil.read_text()) == json.loads(once))
        rc, otr, cik = dene([p, "--kuru"])
        kontrol(f"yenile {p} --kuru: yenileme istegi ve yazim yok, dogrulama var", rc == 0 and "KURU PASS" in cik and asil.read_text() == once
                and not yedek.exists() and otr.cagri and not any("refresh_access_token" in c[1] for c in otr.cagri))


def senaryo_istatistik_kontrol():
    import istatistik
    sifirla()
    r = satir(1, "instagram", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4", durum="TAMAM 2026-12-08T09:00")
    r["sonuc_no"] = "IGMEDIA77"
    otr = Oturum([r, satir(2, "threads", "metin")])
    with contextlib.redirect_stdout(io.StringIO()):
        rc = istatistik.main(http=ortak.Http(otr), simdi=SIMDI)
    csvs = list(DRIVE.rglob("SOSYAL_OLCUM_*.csv"))
    metin = csvs[0].read_text() if csvs else ""
    kontrol("istatistik: TAMAM satiri CSV'de (views 321, likes 7)", rc == 0 and "IGMEDIA77,views,321" in metin and ",likes,7" in metin)
    kontrol("istatistik: yazim yok (yalniz GET)", all(c[0] == "GET" or "oauth2" in c[1] for c in otr.cagri))
    acik(hepsi=["YAYIN_IG"])
    icerik_kapilari(True)
    with contextlib.redirect_stdout(io.StringIO()):
        rc = calis.main(["kontrol"], http=ortak.Http(Oturum([])))
    kontrol("kontrol IG: kimlik PASS", rc == 0)
    icerik_kapilari(False)
    with contextlib.redirect_stdout(io.StringIO()):
        rc = calis.main(["kontrol"], http=ortak.Http(Oturum([])))
    kontrol("FAIL kontrol: icerik kapilari kapali", rc == 1)
    drive_koy("ASTROLOVE/TEMP/SOSYAL_INSTAGRAM_TOKEN.json", json.dumps({"token": TOK["instagram"], "ig_id": "999"}).encode())
    with contextlib.redirect_stdout(io.StringIO()):
        rc = calis.main(["kontrol"], http=ortak.Http(Oturum([])))
    kontrol("FAIL kontrol: token baska hesaba ait", rc == 1)


# ---------------------------------------------------------------- 78 icerik kapilari (KARARLAR_280; 9-10 Ara)
AI = GERCEK_ICERIK["ai_cumlesi_kaldirildi"]   # 16 Ara: metinlerde YASAK (K3), platform AI isaretleri surer
IMG = {i: jpeg(1080, 1350, f"IG{i}".encode()) for i in range(1, 5)}
KAPAK_JPG = jpeg(1080, 1920, b"KAPAK")
MB = "https://caliserdar-maker.github.io/astrolove-media/"


def _lid(cift):
    import icerik
    return {c: i for i, c in icerik.poster78().items()}[cift]


def sifirla78(link_durum="active", yas_saat=1):
    import icerik
    sifirla()
    for cift in ("CANCER_LEO", "ARIES_LEO"):
        a, b = cift.lower().split("_")
        for i in range(1, 5):
            MEDIA[f"{MB}instagram/v6/{cift}/{a}-and-{b}-astroloveart-ig-{i}.jpg"] = IMG[i] if cift == "CANCER_LEO" else jpeg(1080, 1350, f"A{i}".encode())
        drive_koy(f"SOSYAL/{a}-and-{b}-pin-video.mp4", f"VIDEO_{cift}".encode())
        drive_koy(f"SOSYAL/KAPAK/{a}-and-{b}-kapak.jpg", KAPAK_JPG + cift.encode())
        genel(0, 0, ".mp4", f"VIDEO_{cift}".encode())
        genel(0, 0, ".jpg", KAPAK_JPG + cift.encode())
    if link_durum is not None:
        ids = {i: "active" for i in icerik.poster78()}
        ids[_lid("CANCER_LEO")] = link_durum
        drive_koy("ASTROLOVE/SOSYAL/LINK_DURUM.json", json.dumps(
            {"olcum": (SIMDI - timedelta(hours=yas_saat)).astimezone().isoformat(), "ilanlar": ids}).encode())


def satir78(no, platform, tur, cift="CANCER_LEO", saat=-1, onay=True, gorunurluk="", **deg):
    import icerik
    a, b = cift.lower().split("_")
    A, B = a.capitalize(), b.capitalize()
    k = tur == "karusel"
    s = {"satir_no": str(no), "tarih_saat_TR": (SIMDI + timedelta(hours=saat)).strftime("%Y-%m-%d %H:%M"),
         "platform": platform, "tur": tur, "medya": ";".join(icerik.karusel_yollari(cift)) if k else f"SOSYAL/{a}-and-{b}-pin-video.mp4",
         "kapak": "" if k else f"SOSYAL/KAPAK/{a}-and-{b}-kapak.jpg", "metin": f"{A} and {B} as one symbol\\n\\nTwo signs, one gold symbol.",
         "link": f"https://astroloveart.etsy.com/listing/{_lid(cift)}", "pano": "", "yz_beyani": "evet",
         "gorunurluk": gorunurluk or ("private" if platform == "youtube" else ""), "DURUM": "", "sonuc_no": "", "not": "",
         "alt_metin": "s1 || s2 || s3 || s4" if (k and platform == "instagram") else ""}
    s["metin"] = s["metin"].replace("\\\\n", "\\n")
    import plan78
    import metin_seti
    if (platform, tur) in [(x, y) for x, y, _ in plan78.SIRA7]:   # gercek 78 plan satiri: onayli set metni + PLAN78 notu (K8)
        st = metin_seti.oku()[cift]
        try:
            mz = metin_seti.mod()
        except ValueError:   # ayari bilerek bozan senaryolar
            mz = "hepsi"
        s["metin"] = plan78.metin_kur78(platform, tur, st, s["link"], mz)
        s["pano"] = st["threads_konu"] if platform == "threads" else st["youtube_etiket"] if platform == "youtube" else ""
        s["not"] = f"PLAN78 {cift} {'k' if k else 'v'}"
    s.update(deg)
    if onay:
        md5 = []
        for m in [x for x in s["medya"].split(";") if x] + ([s["kapak"]] if s["kapak"] else []):
            v = MEDIA.get(MB + m[6:]) if m.startswith("media:") else (DRIVE / m).read_bytes() if (DRIVE / m).exists() else b""
            md5.append(hashlib.md5(v).hexdigest())
        s["ONAY"] = "SERDAR_20261210"
        s["ONAY_OZET"] = secim.ozet(s, md5)
    return s


def senaryo_icerik_kapilari():
    import icerik
    icerik_kapilari(True)
    sifirla78()
    kontrol("K PASS: depodaki ayar kapilar acik, yz evet (platform AI isaretleri), ai_cumlesi YOK, kaldirilan cumle kayitli, muzik_atif hepsi",
            GERCEK_ICERIK["kapilar"] == "acik" and GERCEK_ICERIK["yz_beyani"] == "evet" and "ai_cumlesi" not in GERCEK_ICERIK
            and GERCEK_ICERIK["ai_cumlesi_kaldirildi"] == "We use AI tools to help create the artwork."
            and GERCEK_ICERIK.get("muzik_atif") == "hepsi")
    for p_, t_ in (("instagram", "karusel"), ("facebook", "karusel"), ("threads", "karusel"), ("instagram", "reel"),
                   ("facebook", "reel"), ("threads", "video"), ("youtube", "short")):
        kontrol(f"K PASS: gecerli {p_}/{t_}", icerik.dogrula(satir78(1, p_, t_)) == [] and secim.dogrula(satir78(1, p_, t_)) == [])
    kar = satir78(1, "instagram", "karusel")
    m4 = kar["medya"].split(";")
    vid = satir78(2, "instagram", "reel")
    vakalar = [
        ("K2 karusel 3 gorsel", dict(medya=";".join(m4[:3]), alt_metin=""), "K2 karusel 3"),
        ("K1 karusel baska ciftin gorseli", dict(medya=";".join(m4[:3] + [m4[3].replace("CANCER_LEO", "ARIES_LEO").replace("cancer-and-leo", "aries-and-leo")])), "K1 karusel"),
        ("K1 karusel sirasi bozuk", dict(medya=";".join([m4[1], m4[0]] + m4[2:])), "K1 karusel"),
        ("K1 karusel Drive gorseli (onayli set degil)", dict(medya=";".join(["SOSYAL/a.jpg"] * 4)), "K1 karusel"),
        ("K4 link poster78 disi (kupa ilani gibi)", dict(link="https://astroloveart.etsy.com/listing/1234567890"), "K4 link 1234567890"),
        ("K4 link bicimi (etsy.com/listing)", dict(link="https://www.etsy.com/listing/4570143387"), "K4 link aktif"),
        ("K3 yz_beyani hayir", dict(yz_beyani="hayir"), "K3 yz_beyani"),
        ("K3 kaldirilan AI cumlesi metinde", dict(metin=f"Cancer and Leo\n\n{AI}"), "K3 metinde"),
        ("K3 kaldirilan AI cumlesi kucuk harf", dict(metin="Cancer and Leo. we use ai tools to help create the artwork."), "K3 metinde"),
        ("K3 'AI' kelimesi", dict(metin="Cancer and Leo, designed with AI."), "K3 metinde"),
        ("K3 'ai-generated'", dict(metin="Cancer and Leo ai-generated art"), "K3 metinde"),
        ("K3 'artificial intelligence'", dict(metin="Cancer and Leo by Artificial Intelligence"), "K3 metinde"),
        ("K3 AI ifadesi alt metinde", dict(alt_metin="AI art of Cancer || 2 || 3 || 4"), "K3 metinde"),
        ("K4 kupa ifadesi", dict(metin="Cancer and Leo mug."), "K4 satilmayan"),
        ("K4 yildonumu (YD78) ifadesi alt metinde", dict(alt_metin="Our 1st anniversary print || 2 || 3 || 4"), "K4 satilmayan"),
        ("K2 tek gorsel turu planda yok", dict(tur="gorsel", medya=m4[0], alt_metin=""), "K2 instagram/gorsel"),
    ]
    for ad, deg, bek in vakalar:
        h = icerik.dogrula({**kar, **deg})
        kontrol(f"K FAIL: {ad}", any(x.startswith(bek) for x in h))
    vv = [("K1 video cifti != link cifti", dict(medya="SOSYAL/aries-and-leo-pin-video.mp4"), "K1 video cifti"),
          ("K1 kapak cifti != link cifti", dict(kapak="SOSYAL/KAPAK/aries-and-leo-kapak.jpg"), "K1 kapak cifti"),
          ("K1 kapak yok", dict(kapak=""), "K1 video satirinda kapak yok"),
          ("K1 kapak onayli klasorde degil", dict(kapak="BASKA/cancer-and-leo-kapak.jpg"), "K1 kapak onayli"),
          ("K2 iki MP4", dict(medya="SOSYAL/cancer-and-leo-pin-video.mp4;SOSYAL/cancer-and-leo-pin-video.mp4"), "K2 video satiri"),
          ("K1 video eski mockup seti", dict(medya="ASTROLOVE/TEMP/SOSYAL_VIDEO_P_78_20261020/cancer-and-leo-astroloveart-reel.mp4"), "K1 video onayli")]
    for ad, deg, bek in vv:
        h = icerik.dogrula({**vid, **deg})
        kontrol(f"K FAIL: {ad}", any(x.startswith(bek) for x in h))
    yt = satir78(3, "youtube", "short")
    ICAYAR.write_text(json.dumps({k: v for k, v in GERCEK_ICERIK.items() if k != "yt_kategori"}))
    kontrol("K FAIL: yt_kategori ayarda yok -> YouTube satiri gecersiz (varsayilan 22 yok)", any("yt_kategori" in x for x in icerik.dogrula(yt)))
    import kanal.youtube as _yt
    (TMP / "x.mp4").write_bytes(b"V")
    try:
        _yt.yayinla(ortak.Http(Oturum([])), {"refresh_token": TOK["youtube"], "kanal_id": "UCabc"}, yt,
                    [{"yerel": TMP / "x.mp4", "rol": "medya", "tip": "video"}])
        kontrol("K FAIL: yt_kategori yoksa YouTube yuklemesi baslamaz", False)
    except ortak.Hata as e:
        kontrol("K FAIL: yt_kategori yoksa YouTube yuklemesi baslamaz", "yt_kategori" in str(e))
    otr_y = Oturum([])
    try:
        _yt.yayinla(ortak.Http(otr_y), {"refresh_token": TOK["youtube"], "kanal_id": "UCabc"}, yt, [{"yerel": TMP / "x.mp4", "rol": "medya", "tip": "video"}])
    except ortak.Hata:
        pass
    kontrol("K FAIL: yt_kategori yoksa token / yukleme istegi hic gitmez", otr_y.cagri == [])
    icerik_kapilari(True)
    kontrol("K PASS: yt_kategori 26 ile YouTube satiri gecerli", icerik.dogrula(yt) == [])
    kontrol("K FAIL: karusel satirinda kapak", any(x.startswith("K2 karusel satirinda kapak") for x in icerik.dogrula({**kar, "kapak": vid["kapak"]})))
    eski = ICAYAR.read_text()
    ICAYAR.write_text("{bozuk")
    kontrol("K FAIL: ayar okunamazsa kapilar kapanmaz (fail closed)", icerik.dogrula(kar) == ["icerik ayari (config/sosyal_icerik.json) okunamadi"])
    ICAYAR.write_text(json.dumps({**GERCEK_ICERIK, "satilmayan_rx": ""}))
    kontrol("K FAIL: satilmayan deseni bos ayar reddedilir", any("deseni ayarda yok" in x for x in icerik.dogrula(kar)))
    ICAYAR.write_text(eski)
    # K5
    ld = {"olcum": (SIMDI - timedelta(hours=2)).isoformat(), "ilanlar": {_lid("CANCER_LEO"): "active"}}
    kontrol("K5 PASS: taze + active", icerik.link_durum_kapisi(kar, ld, SIMDI) == "")
    for ad, d_ in (("ilan inactive", {**ld, "ilanlar": {_lid("CANCER_LEO"): "inactive"}}),
                   ("ilan olcumde yok", {**ld, "ilanlar": {}}), ("31 saat bayat", {**ld, "olcum": (SIMDI - timedelta(hours=31)).isoformat()}),
                   ("zaman dilimsiz olcum", {**ld, "olcum": "2026-12-08T09:00:00"}), ("dosya yok", None),
                   ("gelecekten olcum", {**ld, "olcum": (SIMDI + timedelta(hours=3)).isoformat()})):
        kontrol(f"K5 FAIL: {ad}", icerik.link_durum_kapisi(kar, d_, SIMDI).startswith("K5"))
    icerik_kapilari(False)


def _ff(*arg):
    import subprocess
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *arg], capture_output=True)
    if r.returncode:
        raise AssertionError(r.stderr.decode()[:300])


def ffmpeg_hazir():
    k1, k2 = TMP / "kapak1.jpg", TMP / "kapak2.jpg"
    _ff("-f", "lavfi", "-i", "color=c=0x14213d:s=1080x1920", "-vf", "drawbox=x=290:y=660:w=500:h=500:color=0xd4af37:t=fill", "-frames:v", "1", "-q:v", "2", str(k1))
    _ff("-f", "lavfi", "-i", "color=c=0x14213d:s=1080x1920", "-vf", "drawbox=x=100:y=200:w=300:h=900:color=0xd4af37:t=fill", "-frames:v", "1", "-q:v", "2", str(k2))

    def vid(ad, bas, son, sure=16.2, olcu="1080x1920", gecis=False):   # onayli set VIDEO15_E3_78_20261211_v2 = 16.2 sn
        """gecis=True: onayli tasarim gibi kare 0-3 kapak, 4. kareden (0.13 sn) 0.5 sn crossfade ile sonraki sahne."""
        f = TMP / ad
        w, h = olcu.split("x")
        sc = f"scale={w}:{h},fps=30,format=yuv420p"
        orta = sure - 1.2 + (0.5 if gecis else 0)
        bir = "[a][b]xfade=transition=fade:duration=0.5:offset=0.13[ab];[ab][c]concat=n=2:v=1[v]" if gecis else "[a][b][c]concat=n=3:v=1[v]"
        _ff("-loop", "1", "-t", "0.6", "-i", str(bas), "-f", "lavfi", "-t", f"{orta}", "-i", f"color=c=0x802020:s={olcu}:r=30",
            "-loop", "1", "-t", "0.6", "-i", str(son), "-filter_complex",
            f"[0:v]{sc}[a];[1:v]{sc}[b];[2:v]{sc}[c];{bir}", "-map", "[v]", "-c:v", "libx264",
            "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p", str(f))
        return f
    return k1, k2, vid


def senaryo_kare_kapisi():
    import icerik
    icerik_kapilari(True)
    k1, k2, vid = ffmpeg_hazir()
    iyi = vid("iyi.mp4", k1, k1)
    kontrol("K6 PASS: ilk/son kare = kapak, 1080x1920, 16.2 sn (onayli set)", icerik.kare_kapisi(iyi, k1) == "")
    kontrol("K6 FAIL: gercek 15.0 sn video (eski Etsy siniri)", icerik.kare_kapisi(vid("on5.mp4", k1, k1, sure=15), k1).startswith("K6 video 15.00 sn (15.9-16.5"))
    # sure siniri (config video_sure_min/max = 15.9/16.5): olcum taklidi, kareler gercek iyi videodan
    gercek_olcu = icerik.video_olcu
    try:
        for x, bek in ((16.2, True), (15.9, True), (16.5, True), (15.0, False), (15.8, False), (16.6, False), (17.0, False)):
            icerik.video_olcu = lambda _y, x=x: (1080, 1920, x)
            r = icerik.kare_kapisi(iyi, k1)
            kontrol(f"K6 sure {x} sn -> {'PASS' if bek else 'FAIL'}", (r == "") if bek else r.startswith(f"K6 video {x:.2f} sn (15.9-16.5 sn olmali)"))
    finally:
        icerik.video_olcu = gercek_olcu
    # ayar yok / bozuk -> FAIL (fail closed, varsayilan yok)
    for ad, deg in (("video_sure_min yok", {"video_sure_min": None}), ("video_sure_max yok", {"video_sure_max": None}),
                    ("ikisi de yok", {"video_sure_min": None, "video_sure_max": None}), ("bozuk deger", {"video_sure_min": "x"}),
                    ("min > max", {"video_sure_min": 16.5, "video_sure_max": 15.9})):
        A = {**GERCEK_ICERIK, "kapilar": "acik", **deg}
        A = {k: v for k, v in A.items() if v is not None}
        ICAYAR.write_text(json.dumps(A))
        kontrol(f"K6 FAIL: ayarda sure araligi {ad}", icerik.kare_kapisi(iyi, k1).startswith("K6 video sure araligi ayarda"))
    icerik_kapilari(True)
    # Merkez karari 16 Ara 2026: ilk kareler olculmez (onayli tasarim kare 4'ten sonraki sahneye gecer; onay kosusu 49813777861)
    gv = vid("gecis.mp4", k1, k1, gecis=True)
    kontrol("K6 PASS: kare 0-3 kapak, sonra crossfade ile sonraki sahne, son kareler kapak (onayli tasarim)", icerik.kare_kapisi(gv, k1) == "")
    kontrol("K6 PASS: ilk kareler tamamen farkli, son kareler kapak (ilk kare K7'de)", icerik.kare_kapisi(vid("ilk.mp4", k2, k1), k1) == "")
    r = icerik.kare_kapisi(vid("gecis_son.mp4", k1, k2, gecis=True), k1)
    kontrol("K6 FAIL: crossfade'li video, son kareler kapak degil -> 'K6 son kareler kapaktan farkli (son X, esik 8.0)'",
            r.startswith("K6 son kareler kapaktan farkli (son ") and r.endswith(", esik 8.0)") and "ilk" not in r)
    for ad, v_, k_ in (("baska ciftin kapagi", iyi, k2), ("son kare kapak degil", vid("son.mp4", k1, k2), k1),
                       ("10 sn video", vid("kisa.mp4", k1, k1, sure=10), k1),
                       ("720x1280 video", vid("kucuk.mp4", k1, k1, olcu="720x1280"), k1),
                       ("bozuk video", TMP / "kapak1.jpg", k1)):
        kontrol(f"K6 FAIL: {ad}", icerik.kare_kapisi(v_, k_).startswith("K6"))
    # olculen esik (config kapak_kare_not): onayli kapak, yalniz sag burc adi silinmis kapakla video -> FAIL; dogru kapak -> PASS
    onayli = KOK.parents[2] / "sosyal/kapak_v1/onayli/kapak_gemini_leo.jpg"
    sag = TMP / "sag_ad_yok.jpg"
    _ff("-i", str(onayli), "-vf", "drawbox=x=660:y=1340:w=300:h=120:color=0x000b1e:t=fill", "-q:v", "2", str(sag))
    vo = vid("onayli.mp4", onayli, onayli)
    kontrol("K6 PASS: onayli kapak (Gemini Leo) ile video", icerik.kare_kapisi(vo, onayli) == "")
    kontrol("K6 FAIL: yalniz sag burc adi farkli kapak (eski ortalama olcutu 0.95 ile gecirirdi)", icerik.kare_kapisi(vo, sag).startswith("K6"))
    kontrol("K6 PASS: yalniz ilk kareler yerel farkli, bitis dogru (ilk kareler olculmez; 16 Ara karari)", icerik.kare_kapisi(vid("ilk_ad.mp4", sag, onayli), onayli) == "")
    kontrol("K6 FAIL: yalniz son kareler yerel farkli", icerik.kare_kapisi(vid("son_ad.mp4", onayli, sag), onayli).startswith("K6"))
    # Gerilim testi: onay kosusu 49813777861 (312 video satiri K6 "ilk 22-40, son ~1.1" ile reddedildi) icin 16 Ara laptop
    # olcumunun kare kare degerleri (_kare_kontrol/sonuc.json, onayli set VIDEO15_E3_78_20261211_v2, 486 kare). Kareler ve
    # blok_fark taklit edilir; kare_kapisi'nin kare secimi ve esik karsilastirmasi gercek.
    OLCULEN = {"CANCER_LEO": ("1.1 1.1 1.1 1.1 1.4 2.1 3.5 4.4 6.0 7.9 10.3 12.9 15.7 19.0 22.4", "1.1 " * 12),
               "SCORPIO_TAURUS": ("1.2 1.2 1.2 1.1 1.7 2.8 4.0 6.2 8.9 11.3 14.1 18.0 21.9 26.3 31.2", "1.1 " * 12),
               "SAGITTARIUS_SCORPIO": ("1.1 1.1 1.1 1.1 1.9 3.4 5.5 8.5 11.1 14.2 18.0 22.9 28.2 33.9 40.0", "1.1 " * 12),
               "LEO_SAGITTARIUS": ("1.1 1.1 1.1 1.1 1.5 2.3 3.1 4.6 6.5 8.2 10.4 13.0 15.9 19.2 22.6", "1.1 " * 12)}
    eski = (icerik._gri, icerik.video_olcu, icerik.blok_fark)
    try:
        icerik.video_olcu = lambda _y: (1080, 1920, 16.2)
        icerik._gri = lambda y, tum=False: b"".join(i.to_bytes(2, "big") for i in range(486)) if tum else bytes((255, 255))
        for c, (ilk_s, son_s) in OLCULEN.items():
            for son_ek, bek in ((None, True), (8.0, False), (7.9, True)):
                dz = [float(x) for x in ilk_s.split()] + [30.0] * (486 - 27) + [float(x) for x in son_s.split()]
                if son_ek is not None:
                    dz[-1] = son_ek
                icerik.blok_fark = lambda f, _k, dz=dz: dz[int.from_bytes(f, "big")]
                r = icerik.kare_kapisi("v.mp4", "k.jpg", esik=8.0)
                ad = f"K6 olculen {c} (ilk {max(float(x) for x in ilk_s.split()):.1f}, son kare {son_ek or 1.1})"
                kontrol(f"{ad} -> {'PASS' if bek else 'FAIL'}", (r == "") if bek else r == f"K6 son kareler kapaktan farkli (son {son_ek:.1f}, esik 8.0)")
    finally:
        icerik._gri, icerik.video_olcu, icerik.blok_fark = eski
    # K7 kapak kimligi: esik/pay olcum dosyasindan (k7_olc.py); dosya yoksa FAIL
    beyaz = TMP / "beyaz.jpg"
    _ff("-f", "lavfi", "-i", "color=c=white:s=1080x1920", "-frames:v", "1", str(beyaz))
    st = {"CANCER_LEO": k1, "ARIES_LEO": k2}
    O = olcum_sozluk(st, esik=4.0, pay=0.5, video=iyi)
    kontrol("K7 PASS: kendi cifti en yakin, < esik, ayrim >= pay", icerik.kimlik_kapisi(iyi, "CANCER_LEO", st, olcum=O, adet=2) == "")
    kontrol("K7 FAIL: olcum dosyasi yok -> kapali (esik elle yazilmaz)", icerik.kimlik_kapisi(iyi, "CANCER_LEO", st, olcum={}, adet=2).startswith("K7 esik olculmedi"))
    if icerik.olcum_oku() is None:
        kontrol("K7 FAIL: depodaki ayarda olcum dosyasi henuz yok (78 gercek set olculmedi) -> kapali",
                icerik.kimlik_kapisi(iyi, "CANCER_LEO", st, adet=2).startswith("K7 esik olculmedi"))
    else:   # olcum depoya girdiyse: ic tutarlilik (k7_olc formulu, 78, sonlu sayilar, video + kapak sha)
        kontrol("K7 depodaki olcum kaydi tutarli", icerik.olcum_hatasi(icerik.olcum_oku(), 78) == "")
    kontrol("K7 FAIL: yanlis cift videosu -> 'en cok CANCER_LEO kapagina benziyor'",
            icerik.kimlik_kapisi(iyi, "ARIES_LEO", st, olcum=O, adet=2).startswith("K7 video ilk karesi en cok CANCER_LEO"))
    for ad, cift, set_, olc in (("baska ciftin kapagi daha yakin (yanlis cift videosu)", "ARIES_LEO", st, O),
                                ("set eksik", "CANCER_LEO", {"CANCER_LEO": k1}, olcum_sozluk({"CANCER_LEO": k1}, 4.0, 0.5, iyi)),
                                ("kendi kapagi sette yok", "LEO_LEO", st, O),
                                ("kapak seti olculen setten farkli (sha256)", "CANCER_LEO", {"CANCER_LEO": k1, "ARIES_LEO": beyaz}, O)):
        kontrol(f"K7 FAIL: {ad}", icerik.kimlik_kapisi(iyi, cift, set_, olcum=olc, adet=2).startswith("K7"))
    # esitlik: iki ciftin kapagi ayni icerik -> alfabetik karar YOK, ayrim payi yetersiz
    ikiz = TMP / "kapak1_ikiz.jpg"
    ikiz.write_bytes(k1.read_bytes())
    s2 = {"ARIES_LEO": ikiz, "CANCER_LEO": k1}
    for c in ("ARIES_LEO", "CANCER_LEO"):
        kontrol(f"K7 FAIL: esit benzerlik ({c}) -> ayrim payi yetersiz", icerik.kimlik_kapisi(iyi, c, s2, olcum=olcum_sozluk(s2, 4.0, 0.5, iyi), adet=2)
                .startswith(("K7 ayrim payi", "K7 video ilk karesi")))
    # sinir: kendi fark 4-6 arasi (esik 4) -> FAIL
    sinir = TMP / "kapak1_sinir.jpg"   # kutu boyu ffmpeg surumune gore secilir: kendi fark 4-6 arasina dussun
    for hh in range(30, 200, 10):
        _ff("-i", str(k1), "-vf", f"drawbox=x=100:y=1300:w=880:h={hh}:color=0xd4af37:t=fill", "-q:v", "2", str(sinir))
        s3 = {"CANCER_LEO": sinir, "ARIES_LEO": beyaz}
        f3 = icerik.fark_tablosu(iyi, s3)["CANCER_LEO"]
        if 4.2 < f3 < 5.8:
            break
    kontrol(f"K7 FAIL sinir: kendi fark {f3:.2f} (4-6 arasi) >= esik 4", 4 < f3 < 6
            and icerik.kimlik_kapisi(iyi, "CANCER_LEO", s3, olcum=olcum_sozluk(s3, 4.0, 0.5, iyi), adet=2).startswith("K7 kendi CANCER_LEO farki"))
    kontrol("K7 FAIL gevsetme: olculen esik 6 olsa da tavan 4.0 (Serdar onayi olmadan gevsek esik yok)",
            icerik.kimlik_kapisi(iyi, "CANCER_LEO", s3, olcum=olcum_sozluk(s3, 6.0, 0.5, iyi), adet=2).startswith("K7 kendi CANCER_LEO farki"))
    ICAYAR.write_text(json.dumps({**GERCEK_ICERIK, "kapak_esik_ust_test": 1, "kapak_kimlik_esik_ust": 6.0}))
    kontrol("K7 sinir PASS: tavan 6 olan ayarda ayni kapak esik 6 ile gecer (yalniz esik farki)",
            icerik.kimlik_kapisi(iyi, "CANCER_LEO", s3, olcum=olcum_sozluk(s3, 6.0, 0.5, iyi), adet=2) == "")
    icerik_kapilari(True)
    # pay: 0 < (en yakin baska - kendi) < pay -> FAIL; pay kucukse PASS
    yk = TMP / "kapak1_pay.jpg"
    _ff("-i", str(k1), "-vf", "drawbox=x=100:y=1300:w=880:h=40:color=0xd4af37:t=fill", "-q:v", "2", str(yk))
    s4 = {"CANCER_LEO": k1, "ARIES_LEO": yk}
    f4 = icerik.fark_tablosu(iyi, s4)
    ayr = f4["ARIES_LEO"] - f4["CANCER_LEO"]
    kontrol(f"K7 FAIL pay: ayrim {ayr:.2f} (> 0) < pay {ayr + 0.5:.2f}", 0 < ayr and f4["CANCER_LEO"] < 3.0
            and icerik.kimlik_kapisi(iyi, "CANCER_LEO", s4, olcum=olcum_sozluk(s4, 3.0 + ayr + 0.5, ayr + 0.5, iyi), adet=2).startswith("K7 ayrim payi"))
    kontrol("K7 PASS pay: ayrim >= pay", icerik.kimlik_kapisi(iyi, "CANCER_LEO", s4, olcum=olcum_sozluk(s4, 3.0 + ayr / 2, ayr / 2, iyi), adet=2) == "")
    for ad, bozuk in (("NaN esik/pay", {**O, "esik": float("nan"), "pay": float("nan")}), ("elle esik 99 (formulle tutarsiz)", {**O, "esik": 99}),
                      ("adet 78 degil", {**O, "adet": 3}), ("video sha listesi yok", {k_: v for k_, v in O.items() if k_ != "video_sha256"}),
                      ("min_komsu <= max_kendi", {**O, "min_komsu": 3.0, "max_kendi": 3.5}),
                      ("sha listesinde fazladan cift", {**O, "kapak_sha256": {**O["kapak_sha256"], "LEO_LEO": "0" * 64}})):
        kontrol(f"K7 FAIL olcum kaydi: {ad}", icerik.kimlik_kapisi(iyi, "CANCER_LEO", st, olcum=bozuk, adet=2).startswith("K7"))
    # olcum kaydinda pozitiflik korumasi (M09): formulle tutarli ama sifir / negatif degerli kayit
    for ad, kay in (("max_kendi negatif (formulle tutarli)", {**O, "max_kendi": -0.5, "min_komsu": 0.5, "pay": 0.5, "esik": 0.0}),
                    ("pay sifir", {**O, "pay": 0.0, "esik": 3.5, "min_komsu": 3.5, "max_kendi": 3.5}),
                    ("max_kendi tam sifir (formulle tutarli)", {**O, "max_kendi": 0.0, "min_komsu": 1.0, "pay": 0.5, "esik": 0.5})):
        kontrol(f"K7 FAIL olcum kaydi: {ad} -> pozitif olmayan deger", icerik.olcum_hatasi(kay, 2) != ""
                and icerik.kimlik_kapisi(iyi, "CANCER_LEO", st, olcum=kay, adet=2).startswith("K7 olcum"))
    kontrol("K7 FAIL olcum kaydi: max_kendi negatif -> tam olarak pozitiflik mesaji",
            icerik.olcum_hatasi({**O, "max_kendi": -0.5, "min_komsu": 0.5, "pay": 0.5, "esik": 0.0}, 2).startswith("K7 olcum dosyasinda sonlu olmayan ya da pozitif olmayan"))
    # tavan ayari (M22): yoksa / metinse / sifirsa kapi kapali, cokme yok
    for ad, deg in (("yok", None), ("metin", "dort"), ("sifir", 0), ("NaN", float("nan"))):
        ay = {k_: v for k_, v in GERCEK_ICERIK.items() if k_ != "kapak_kimlik_esik_ust"}
        if deg is not None:
            ay["kapak_kimlik_esik_ust"] = deg
        ICAYAR.write_text(json.dumps(ay))
        try:
            m_ = icerik.kimlik_kapisi(iyi, "CANCER_LEO", st, olcum=O, adet=2)
        except Exception as e:
            m_ = f"ISTISNA {type(e).__name__}"
        kontrol(f"K7 FAIL tavan ayari {ad}: kapi kapali, cokme yok", m_.startswith("K7 esik ust siniri"))
    icerik_kapilari(True)
    kontrol("K7 FAIL: video olcumden sonra yeniden uretilmis (sha farkli)", icerik.kimlik_kapisi(iyi, "CANCER_LEO", st, olcum=olcum_sozluk(st, 4.0, 0.5, k1), adet=2)
            .startswith("K7 CANCER_LEO videosu olculen videodan farkli"))
    O2 = {**O, "ffmpeg": "ffmpeg version 0.0-baska"}
    kontrol("K7 FAIL: olcum baska ffmpeg surumuyle yapilmis -> yeniden olcum", icerik.kimlik_kapisi(iyi, "CANCER_LEO", st, olcum=O2, adet=2).startswith("K7 ffmpeg surumu"))
    kontrol("K7 depodaki ayar: adet 78, olcum yolu data/sosyal/olcum/K7_OLCUM.json, elle esik yok",
            GERCEK_ICERIK["kapak_kimlik_adet"] == 78 and GERCEK_ICERIK["kapak_kimlik_olcum"] == "data/sosyal/olcum/K7_OLCUM.json"
            and "kapak_kimlik_esik" not in GERCEK_ICERIK)
    # k7_olc: ayni yontemle olcum + ayrilamayan set DUR
    import k7_olc
    kd, vd = TMP / "k7k", TMP / "k7v"
    kd.mkdir(exist_ok=True)
    vd.mkdir(exist_ok=True)
    for c, k_ in (("cancer-and-leo", k1), ("aries-and-leo", k2), ("leo-and-leo", beyaz)):
        (kd / f"{c}-kapak.jpg").write_bytes(k_.read_bytes())
        (vd / f"{c}-pin-video.mp4").write_bytes(vid(f"olc_{c}.mp4", k_, k_).read_bytes())
    js, tb = TMP / "k7.json", TMP / "k7.csv"
    with contextlib.redirect_stdout(io.StringIO()) as o:
        rc = k7_olc.main(["--kapak-dizin", str(kd), "--video-dizin", str(vd), "--json", str(js), "--tablo", str(tb), "--adet", "3"])
    J = json.loads(js.read_text()) if js.exists() else {}
    kontrol("k7_olc: olcum JSON (esik = max kendi + yari aralik, pay = yari aralik, ffmpeg surumu) + tablo", rc == 0
            and abs(J.get("pay", 0) - (J.get("min_komsu", 0) - J.get("max_kendi", 0)) / 2) < 0.002 and len(J.get("video_sha256", {})) == 3
            and icerik.olcum_hatasi(J, 3) == ""
            and J.get("ffmpeg") == icerik.ffmpeg_surum() and J["ffmpeg"].startswith("ffmpeg version") and J.get("max_kendi", 9) < J.get("esik", 0) < J.get("min_komsu", 0)
            and abs(J["esik"] - J["max_kendi"] - J["pay"]) < 0.01 and len(J["kapak_sha256"]) == 3 and len(list(csv.DictReader(open(tb)))) == 3)
    kset = {"CANCER_LEO": kd / "cancer-and-leo-kapak.jpg", "ARIES_LEO": kd / "aries-and-leo-kapak.jpg", "LEO_LEO": kd / "leo-and-leo-kapak.jpg"}
    kontrol("k7_olc -> K7: olculen sette 3 video da kendi ciftiyle PASS, yanlis etiket FAIL",
            all(icerik.kimlik_kapisi(vd / f"{c}-pin-video.mp4", C, kset, olcum=J, adet=3) == "" for c, C in
                (("cancer-and-leo", "CANCER_LEO"), ("aries-and-leo", "ARIES_LEO"), ("leo-and-leo", "LEO_LEO")))
            and icerik.kimlik_kapisi(vd / "cancer-and-leo-pin-video.mp4", "ARIES_LEO", kset, olcum=J, adet=3).startswith("K7"))
    (kd / "leo-and-leo-kapak.jpg").write_bytes(k1.read_bytes())   # iki cift ayni kapak: ayrilamaz
    js.unlink(missing_ok=True)
    with contextlib.redirect_stdout(io.StringIO()) as o:
        rc = k7_olc.main(["--kapak-dizin", str(kd), "--video-dizin", str(vd), "--json", str(js), "--tablo", str(tb), "--adet", "3"])
    kontrol("FAIL k7_olc: ayrilamayan set -> DUR (1), JSON yazilmaz", rc == 1 and not js.exists() and "ayrilamiyor" in o.getvalue())
    with contextlib.redirect_stdout(io.StringIO()) as o:
        rc = k7_olc.main(["--kapak-dizin", str(kd), "--video-dizin", str(vd), "--json", str(js), "--tablo", str(tb)])
    kontrol("FAIL k7_olc: set 78 degil -> DUR (2)", rc == 2)
    icerik_kapilari(False)
    return k1, k2, iyi


def olcum_sozluk(kapaklar, esik, pay, video=None):
    """Test icin olcum kaydi (k7_olc.py ciktisi bicimi ve formulu: max_kendi = esik - pay, min_komsu = max_kendi + 2 pay).
    video: tum ciftlerin video sha256'i bu dosyanin (testte tek video)."""
    import icerik
    vs = hashlib.sha256(Path(video).read_bytes()).hexdigest() if video else "0" * 64
    return {"esik": esik, "pay": pay, "max_kendi": round(esik - pay, 6), "min_komsu": round(esik + pay, 6), "adet": len(kapaklar),
            "ffmpeg": icerik.ffmpeg_surum(), "video_sha256": {c: vs for c in kapaklar}, "kapak_sha256": {c: hashlib.sha256(Path(y).read_bytes()).hexdigest() for c, y in kapaklar.items()}}


def senaryo_yayin78():
    icerik_kapilari(True)
    sifirla78()
    acik()
    rows = [satir78(n, p_, t_) for n, (p_, t_) in enumerate((("instagram", "karusel"), ("facebook", "karusel"), ("threads", "karusel"),
            ("instagram", "reel"), ("facebook", "reel"), ("threads", "video"), ("youtube", "short")), start=70)]
    otr = Oturum(rows)
    rc, out = kos(otr, "yayin")
    kontrol("78 uctan uca: 7 satir TAMAM (ayni cift, tum platformlar)", rc == 0 and all(satir_al(otr, n)["DURUM"].startswith("TAMAM") for n in range(70, 77)))
    igm = [c for c in otr.cagri if c[1].endswith("/media") and c[0] == "POST"]
    cocuk = [c for c in igm if c[3].get("is_carousel_item") == "true"]
    kontrol("IG karusel: 4 cocuk, gorsel basina alt metin, CAROUSEL", len(cocuk) == 4 and [c[3]["alt_text"] for c in cocuk] == ["s1", "s2", "s3", "s4"]
            and any(c[3].get("media_type") == "CAROUSEL" for c in igm)
            and cocuk[0][3]["image_url"] == f"{MB}instagram/v6/CANCER_LEO/cancer-and-leo-astroloveart-ig-1.jpg")
    reel = [c for c in igm if c[3].get("media_type") == "REELS"]
    kontrol("IG reel: cover_url = cift kapagi (herkese acik kopya)", reel and reel[0][3].get("cover_url") == genel_url(KAPAK_JPG + b"CANCER_LEO", ".jpg"))
    ph = [c for c in otr.cagri if c[1].endswith("/photos")]
    fd = [c for c in otr.cagri if c[1].endswith("/feed")]
    kontrol("FB coklu foto: 4 foto published=false + tek /feed attached_media[0..3]", len(ph) == 4 and all(c[3]["published"] == "false" for c in ph)
            and len(fd) == 1 and sorted(k for k in fd[0][3] if k.startswith("attached_media")) == [f"attached_media[{i}]" for i in range(4)]
            and json.loads(fd[0][3]["attached_media[0]"])["media_fbid"] == "PH1" and fd[0][3]["published"] == "true")
    kontrol("FB coklu foto: link ilk yorum feed gonderisinde", any(c[1].endswith("/9001_77/comments") for c in otr.cagri))
    kontrol("FB reel: kapak /thumbnails is_preferred", any(c[1].endswith("/FBV1/thumbnails") for c in otr.cagri))
    th = [c for c in otr.cagri if c[1].endswith("/threads") and c[0] == "POST"]
    kontrol("Threads: karusel 4 cocuk + CAROUSEL, video VIDEO", sum(1 for c in th if c[3].get("is_carousel_item") == "true") == 4
            and any(c[3].get("media_type") == "CAROUSEL" for c in th) and any(c[3].get("media_type") == "VIDEO" for c in th))
    yt = [c for c in otr.cagri if "upload/youtube/v3/videos" in c[1] and c[0] == "POST"]
    kontrol("YT: hasPaidProductPlacement ACIKCA false + part, containsSyntheticMedia ACIKCA False (yz_beyani=evet satirda)",
            yt and yt[0][5]["paidProductPlacementDetails"] == {"hasPaidProductPlacement": False}
            and "paidProductPlacementDetails" in yt[0][2]["part"].split(",") and yt[0][5]["status"].get("containsSyntheticMedia", "YOK") is False and rows[-1]["yz_beyani"] == "evet")
    kontrol("YT: kapak thumbnails.set", any("thumbnails/set" in c[1] for c in otr.cagri))
    kontrol("YT: etiketler (pano) + kategori 26 + selfDeclaredMadeForKids false", yt[0][5]["snippet"].get("tags") == [x.strip() for x in rows[-1]["pano"].split(",")] and len(rows[-1]["pano"].split(",")) == 5
            and yt[0][5]["snippet"]["categoryId"] == "26" and yt[0][5]["status"]["selfDeclaredMadeForKids"] is False)
    kontrol("AI isareti IG (KARARLAR_20261216_58): karusel ust + cocuk ve reelde is_ai_generated YOK",
            igm and reel and not any("is_ai_generated" in c[3] for c in igm))
    kontrol("AI isareti Threads (KARARLAR_20261216_58): karusel ust + cocuk ve videoda is_made_with_ai YOK",
            th and not any("is_made_with_ai" in c[3] for c in th))
    kontrol("AI isareti FB (KARARLAR_20261216_58): foto/feed ve reel start/finish'te AI alani YOK, metinde AI cumlesi YOK",
            not any("ai" in k_.lower() for c in ph + fd for k_ in c[3]) and AI not in fd[0][3]["message"]
            and not any("is_ai_generated" in c[3] for c in otr.cagri if c[1].endswith("/video_reels")))
    # FB karusel taslak (gizli test): hicbir cagri herkese acik degil
    sifirla78()
    os.environ["SOSYAL_YAYIN_ACIK"] = ""
    otr = Oturum([satir78(85, "facebook", "karusel", gorunurluk="taslak")])
    rc, out = kos(otr, "yayin", "--gizli-test", "85")
    ph = [c for c in otr.cagri if c[1].endswith("/photos")]
    fd = [c for c in otr.cagri if c[1].endswith("/feed")]
    kontrol("FB karusel taslak: 4 foto + feed published=false, ilk yorum yok", rc == 0 and len(ph) == 4 and all(c[3]["published"] == "false" for c in ph)
            and len(fd) == 1 and fd[0][3]["published"] == "false" and not any(c[1].endswith("/comments") for c in otr.cagri))
    acik()
    # onayli ama gecersiz satir 6 saati gecince KACTI (her 30 dk tekrarlanan uyari yok)
    sifirla78()
    otr = Oturum([satir78(86, "instagram", "reel", saat=-7, medya="SOSYAL/aries-and-leo-pin-video.mp4")])
    rc, out = kos(otr, "yayin")
    kontrol("FAIL gecersiz + 6 saat gec: KACTI yazilir, yayin yok", satir_al(otr, 86)["DURUM"].startswith("KACTI") and not any(c[1].endswith("/media") for c in otr.cagri))
    acik(hepsi=["YAYIN_FB"])
    otr = Oturum([satir78(87, "instagram", "reel", saat=-7, medya="SOSYAL/aries-and-leo-pin-video.mp4")])
    kos(otr, "yayin")
    kontrol("gecersiz + gec ama platform anahtari kapali: satira dokunulmaz (KACTI yazilmaz)", satir_al(otr, 87)["DURUM"] == "")
    acik()
    # kapak hatasi: gonderi yayinda, TAMAM + uyari
    sifirla78()
    otr = Oturum([satir78(80, "youtube", "short"), satir78(81, "facebook", "reel")])
    otr.kapak_hata = True
    rc, out = kos(otr, "yayin")
    kontrol("FAIL kapak yazilamazsa: video TAMAM kalir, uyari", rc == 1 and satir_al(otr, 80)["DURUM"].startswith("TAMAM")
            and satir_al(otr, 81)["DURUM"].startswith("TAMAM") and "kapagi" in satir_al(otr, 80)["not"] + satir_al(otr, 81)["not"])
    # K5 yayin aninda
    for ad, kur in (("ilan aktif degil", dict(link_durum="inactive")), ("link durumu bayat", dict(yas_saat=40)), ("link durumu yok", dict(link_durum=None))):
        sifirla78(**kur)
        otr = Oturum([satir78(82, "threads", "karusel")])
        rc, out = kos(otr, "yayin")
        kontrol(f"K5 FAIL yayin: {ad} -> yayin yok, DURUM bos (sonra yeniden denenir)", rc == 1 and "LINK" in out
                and satir_al(otr, 82)["DURUM"] == "" and not any(c[0] == "POST" and "threads" in c[1] for c in otr.cagri))
    # K1 yayin aninda (onaydan sonra ayar/satir bozulmus)
    sifirla78()
    otr = Oturum([satir78(83, "instagram", "reel", medya="SOSYAL/aries-and-leo-pin-video.mp4")])
    rc, out = kos(otr, "yayin")
    kontrol("K1 FAIL yayin: video baska cift -> GECERSIZ, yayin yok", rc == 1 and "GECERSIZ" in out and not any(c[1].endswith("/media") for c in otr.cagri))
    # kuru kosu: K5 okunur, yazim yok
    sifirla78()
    otr = Oturum([satir78(84, "instagram", "karusel")])
    rc, out = kos(otr, "yayin", "--kuru")
    kontrol("kuru 78: 'yayinlanirdi', yazim 0", "KURU yayinlanirdi" in out and not [c for c in otr.cagri if c[0] != "GET" and "oauth2" not in c[1]])
    icerik_kapilari(False)


def git_kok(yol, buyuk=0):
    """astrolove-media checkout'u taklidi: git deposu, HEAD'de 'buyuk' baytlik yayin/ disi dosya (Pages toplam olcumu)."""
    import subprocess
    yol.mkdir(parents=True, exist_ok=True)
    g = ["git", "-C", str(yol), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(g + ["init", "-q"], check=True)
    (yol / "eski.bin").write_bytes(b"0" * buyuk)
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["commit", "-qm", "ilk"], check=True)
    return yol


def senaryo_onayla78():
    import icerik
    icerik_kapilari(True)
    k1, k2, iyi = senaryo_kare_kapisi_dosyalar()
    icerik_kapilari(True)
    sifirla78()
    drive_koy("SOSYAL/cancer-and-leo-pin-video.mp4", iyi.read_bytes())
    drive_koy("SOSYAL/KAPAK/cancer-and-leo-kapak.jpg", k1.read_bytes())
    drive_koy("SOSYAL/aries-and-leo-pin-video.mp4", iyi.read_bytes())
    drive_koy("SOSYAL/KAPAK/aries-and-leo-kapak.jpg", k2.read_bytes())
    rows = [satir78(90, "instagram", "reel", onay=False), satir78(91, "threads", "karusel", onay=False),
            satir78(92, "instagram", "reel", cift="ARIES_LEO", onay=False)]
    otr = Oturum(rows)
    mk, plan = TMP / "media78", TMP / "plan78.json"
    os.environ["MEDIA_AGAC_BAYT"] = "687000000"
    OLC = TMP / "K7_OLCUM_test.json"   # testte set 2 cift (CANCER_LEO, ARIES_LEO); olcum kaydi test degeri
    OLC.write_text(json.dumps({"esik": 4.0, "pay": 0.5, "max_kendi": 3.5, "min_komsu": 4.5, "adet": 2,
                               "video_sha256": {c: hashlib.sha256(iyi.read_bytes()).hexdigest() for c in ("CANCER_LEO", "ARIES_LEO")},
                               "ffmpeg": icerik.ffmpeg_surum(), "kapak_sha256": {"CANCER_LEO": hashlib.sha256(k1.read_bytes()).hexdigest(),
                                                                       "ARIES_LEO": hashlib.sha256(k2.read_bytes()).hexdigest()}}))
    ICT = {**GERCEK_ICERIK, "kapak_kimlik_adet": 2, "kapak_kimlik_olcum": str(OLC)}
    ICAYAR.write_text(json.dumps(ICT))
    rc, out = kos(otr, "onayla", "--satirlar", "90,91,92", "--onay", "SERDAR_20261210", "--medya-kok", str(mk), "--asama", "hazirla", "--plan", str(plan))
    pl = json.loads(plan.read_text())["satirlar"]
    vmd5, kmd5 = hashlib.md5(iyi.read_bytes()).hexdigest(), hashlib.md5(k1.read_bytes()).hexdigest()
    kontrol("K7 onayla: kapak seti bir kez indirildi, kendi cifti en yakin -> 90 hazir", "90" in pl and "K7" not in out.split("satir 90")[1].split("\n")[0])
    kontrol("onayla 78: video + kapak icerik adresli genel kopya, karusel kopyalanmaz (media:)",
            "90" in pl and sorted(pl["90"]["genel"]) == sorted([f"yayin/{vmd5}.mp4", f"yayin/{kmd5}.jpg"]) and (mk / f"yayin/{vmd5}.mp4").exists()
            and "91" in pl and pl["91"]["genel"] == [] and not (mk / "instagram").exists())
    kontrol("K6 FAIL onayla: son kareler kapaktan farkli -> ONAYLANMADI", "92" not in pl and "K6" in out and rc == 1)
    rc, out = kos(otr, "onayla", "--satirlar", "90,91,92", "--onay", "SERDAR_20261210", "--asama", "yaz", "--plan", str(plan))
    kay = json.loads((DRIVE / "ASTROLOVE/SOSYAL/YAYIN_MEDYA.json").read_text())
    kontrol("onayla yaz 78: ONAY + medya kaydi (yol -> satir)", satir_al(otr, 90)["ONAY"] == "SERDAR_20261210" and kay.get(f"yayin/{vmd5}.mp4") == ["90"]
            and satir_al(otr, 91)["ONAY"] == "SERDAR_20261210" and satir_al(otr, 92)["ONAY"] == "")
    d90 = satir_al(otr, 90)
    kontrol("onay ozeti kapak md5'ini icerir (kapak degisirse OZET_FARKLI)", d90["ONAY_OZET"] == secim.ozet(d90, [vmd5, kmd5])
            and d90["ONAY_OZET"] != secim.ozet(d90, [vmd5, hashlib.md5(k2.read_bytes()).hexdigest()]))
    ICAYAR.write_text(json.dumps(ICT))
    rc, out = kos(Oturum([satir78(96, "instagram", "reel", onay=False)]), "onayla", "--satirlar", "96", "--onay", "SERDAR_20261210",
                  "--medya-kok", str(TMP / "m96"), "--asama", "hazirla", "--plan", str(TMP / "p96.json"), "--kuru")
    ICAYAR.write_text(json.dumps({**ICT, "kapak_kimlik_adet": 78}))
    rc2, out2 = kos(Oturum([satir78(97, "instagram", "reel", onay=False)]), "onayla", "--satirlar", "97", "--onay", "SERDAR_20261210",
                    "--medya-kok", str(TMP / "m97"), "--asama", "hazirla", "--plan", str(TMP / "p97.json"), "--kuru")
    kontrol("FAIL K7 onayla: set/olcum 78 degil (2/78) -> ONAYLANMADI", rc == 0 and rc2 == 1 and "K7" in out2 and ("2/78" in out2 or "!= 78" in out2))
    ICAYAR.write_text(json.dumps(ICT))
    # tavan ayari metinse: video satiri ONAYLANMADI (K7), ayni kosudaki karusel satiri islenir (cokme yok)
    ICAYAR.write_text(json.dumps({**ICT, "kapak_kimlik_esik_ust": "dort"}))
    rc, out = kos(Oturum([satir78(98, "instagram", "reel", onay=False), satir78(99, "threads", "karusel", onay=False)]), "onayla",
                  "--satirlar", "98,99", "--onay", "SERDAR_20261210", "--medya-kok", str(TMP / "m98"), "--asama", "hazirla",
                  "--plan", str(TMP / "p98.json"))
    p98 = json.loads((TMP / "p98.json").read_text())["satirlar"] if (TMP / "p98.json").exists() else {}
    kontrol("FAIL K7 onayla: tavan ayari metin -> video satiri ONAYLANMADI, karusel satiri hazir (cokme yok)",
            rc == 1 and "98" not in p98 and "99" in p98 and "K7 esik ust siniri" in out)
    ICAYAR.write_text(json.dumps(ICT))
    # Pages butcesi
    os.environ["MEDIA_AGAC_BAYT"] = str(949_990_000)   # yayin/ disi agac sinira 10 KB kala: video kopyasi siniri asar
    otr2 = Oturum([satir78(93, "instagram", "reel", onay=False)])
    rc, out = kos(otr2, "onayla", "--satirlar", "93", "--onay", "SERDAR_20261210", "--medya-kok", str(TMP / "mbuyuk"),
                  "--asama", "hazirla", "--plan", str(TMP / "p93.json"))
    kontrol("FAIL onayla: Pages toplam siniri (agacin geri kalani dahil) asilirsa ONAYLANMADI", rc == 1 and "Pages butcesi asilir" in out
            and "93" not in json.loads((TMP / "p93.json").read_text())["satirlar"])
    os.environ["MEDIA_AGAC_BAYT"] = "687000000"
    rc, out = kos(otr2, "onayla", "--satirlar", "93", "--onay", "SERDAR_20261210", "--medya-kok", str(TMP / "mkucuk"),
                  "--asama", "hazirla", "--plan", str(TMP / "p93b.json"))
    kontrol("onayla: Pages toplam sinirin altindaysa hazirlanir", rc == 0 and "93" in json.loads((TMP / "p93b.json").read_text())["satirlar"])
    ICAYAR.write_text(json.dumps({k: v for k, v in ICT.items() if k != "pages_toplam_sinir_mb"}))
    rc, out = kos(otr2, "onayla", "--satirlar", "93", "--onay", "SERDAR_20261210", "--medya-kok", str(TMP / "mkucuk"),
                  "--asama", "hazirla", "--plan", str(TMP / "p93c.json"))
    kontrol("FAIL onayla: Pages siniri ayarda yoksa kapi kapali (fail closed)", rc == 1 and "ayarda yok" in out)
    ICAYAR.write_text(json.dumps(ICT))
    os.environ["MEDIA_AGAC_BAYT"] = ""
    rc, out = kos(otr2, "onayla", "--satirlar", "93", "--onay", "SERDAR_20261210", "--medya-kok", str(TMP / "mkucuk"),
                  "--asama", "hazirla", "--plan", str(TMP / "p93d.json"))
    kontrol("FAIL onayla: Pages agac olcumu yoksa ONAYLANMADI (kuru dahil)", rc == 1 and "olculemedi" in out)
    rc, out = kos(otr2, "onayla", "--satirlar", "93", "--onay", "SERDAR_20261210", "--medya-kok", str(TMP / "mkucuk"),
                  "--asama", "hazirla", "--plan", str(TMP / "p93e.json"), "--kuru")
    kontrol("FAIL onayla kuru: Pages olcumu yoksa kuru da 'onaylanirdi' demez", rc == 1 and "KURU onaylanirdi" not in out)
    import medya as _M
    agac = {"truncated": False, "tree": [{"type": "blob", "path": "pinterest/a.jpg", "size": 500}, {"type": "tree", "path": "pinterest"},
                                         {"type": "blob", "path": "yayin/" + "a" * 32 + ".mp4", "size": 9000}]}
    kontrol("agac_boyut: yayin/ disi blob toplami", _M.agac_boyut(json.dumps(agac)) == 500)
    for ad, bozuk in (("truncated", {**agac, "truncated": True}), ("truncated alani yok", {"tree": agac["tree"]}),
                      ("boyutsuz blob", {"truncated": False, "tree": [{"type": "blob", "path": "x.jpg"}]}), ("JSON degil", None)):
        try:
            _M.agac_boyut("{bozuk" if bozuk is None else json.dumps(bozuk))
            kontrol(f"FAIL agac_boyut: {ad} -> DUR", False)
        except ortak.Hata:
            kontrol(f"FAIL agac_boyut: {ad} -> DUR", True)
    os.environ["MEDIA_AGAC_BAYT"] = "687000000"
    # K5 onay aninda
    sifirla78(link_durum="inactive")
    drive_koy("SOSYAL/cancer-and-leo-pin-video.mp4", iyi.read_bytes())
    drive_koy("SOSYAL/KAPAK/cancer-and-leo-kapak.jpg", k1.read_bytes())
    otr3 = Oturum([satir78(94, "instagram", "reel", onay=False)])
    rc, out = kos(otr3, "onayla", "--satirlar", "94", "--onay", "SERDAR_20261210", "--medya-kok", str(TMP / "m94"), "--asama", "hazirla", "--plan", str(TMP / "p94.json"))
    kontrol("K5 FAIL onayla: ilan aktif degil -> ONAYLANMADI", rc == 1 and "K5" in out)
    icerik_kapilari(False)


_KARE = {}


def senaryo_kare_kapisi_dosyalar():
    if not _KARE:
        k1, k2, vid = ffmpeg_hazir()
        _KARE["d"] = (k1, k2, vid("iyi2.mp4", k1, k1))
    return _KARE["d"]


def senaryo_temizle():
    sifirla()
    mk = git_kok(TMP / "mtem")
    A, B_, C, D = ("yayin/" + x * 32 + e for x, e in (("a", ".mp4"), ("b", ".jpg"), ("c", ".mp4"), ("d", ".mp4")))
    for g in (A, B_, C, D, "yayin/" + "e" * 32 + ".jpg", "yayin/README.md", "yayin/202611/12_1.jpg"):
        (mk / g).parent.mkdir(parents=True, exist_ok=True)
        (mk / g).write_bytes(b"x")
    kayit = {A: ["1", "2"], B_: ["3"], C: ["4"], D: ["1", "3"], "../disari.mp4": ["1"], "yayin/" + "f" * 32 + ".mp4": ["2"]}
    drive_koy("ASTROLOVE/SOSYAL/YAYIN_MEDYA.json", json.dumps(kayit).encode())
    rows = [satir(1, "threads", "metin", durum="TAMAM 2026-12-08T09:00"), satir(2, "threads", "metin", durum="HATA 2026-12-08T09:00"),
            satir(3, "threads", "metin"), satir(4, "threads", "metin", durum="BEKLIYOR 2026-12-08T09:00")]
    otr = Oturum(rows)
    rc, out = kos(otr, "temizle", "--medya-kok", str(mk), "--kuru")
    kontrol("temizle kuru: hicbir dosya silinmez, kayit degismez", rc == 0 and all((mk / g).exists() for g in (A, B_, C, D))
            and f"KURU sil {A}" in out and json.loads((DRIVE / "ASTROLOVE/SOSYAL/YAYIN_MEDYA.json").read_text()) == kayit)
    rc, out = kos(otr, "temizle", "--medya-kok", str(mk))
    kay = json.loads((DRIVE / "ASTROLOVE/SOSYAL/YAYIN_MEDYA.json").read_text())
    kontrol("temizle: tum satirlari son durumda (TAMAM/HATA) olan dosya silinir, kayit push'tan once DEGISMEZ",
            not (mk / A).exists() and A in kay)
    kontrol("FAIL temizle: bekleyen (bos / BEKLIYOR) satirin medyasi silinmez", (mk / B_).exists() and (mk / C).exists())
    kontrol("FAIL temizle: paylasilan medya (IG reel TAMAM + Threads video bekliyor) silinmez", (mk / D).exists())
    kontrol("temizle: kayitta olmayan (sahipsiz) yayin/<md5> dosyasi silinir", not (mk / ("yayin/" + "e" * 32 + ".jpg")).exists() and "sahipsiz" in out)
    kontrol("FAIL temizle: desen disi yayin/ dosyasi (README, eski <no>_<i>) silinmez", (mk / "yayin/README.md").exists()
            and (mk / "yayin/202611/12_1.jpg").exists() and "desen disi" in out)
    kontrol("temizle: dosyasi zaten olmayan (push edilmis silme) son durumlu yol kayittan duser", "yayin/" + "f" * 32 + ".mp4" not in kay)
    kontrol("FAIL temizle: yayin/ disi kayit yolu atlanir", "../disari.mp4" in kay and "gecersiz yol" in out)
    rc, out = kos(otr, "temizle", "--medya-kok", str(mk))
    kay = json.loads((DRIVE / "ASTROLOVE/SOSYAL/YAYIN_MEDYA.json").read_text())
    kontrol("temizle 2. kosu: silinmis dosyanin yolu kayittan duser", A not in kay and B_ in kay)
    # kayit okunamazsa (gecici Drive hatasi) DUR: kayit ezilmez, dosya silinmez
    (DRIVE / "ASTROLOVE/SOSYAL/YAYIN_MEDYA.json").write_text("{bozuk")
    rc, out = kos(otr, "temizle", "--medya-kok", str(mk))
    kontrol("FAIL temizle: kayit bozuksa DUR, silme yok", rc == 2 and (mk / B_).exists())
    import calis as _c
    eski = _c.drive_oku
    _c.drive_oku = lambda y: (_ for _ in ()).throw(ortak.Hata("rclone cat: Failed to cat: googleapi: Error 500: backendError"))
    try:
        rc, out = kos(otr, "temizle", "--medya-kok", str(mk))
    finally:
        _c.drive_oku = eski
    kontrol("FAIL temizle: Drive gecici hatasi bos kayit sayilmaz (DUR)", rc == 2 and (mk / B_).exists() and "okunamadi" in out)
    sifirla()
    mk2 = git_kok(TMP / "mtem2")
    (mk2 / "yayin").mkdir()
    (mk2 / ("yayin/" + "9" * 32 + ".jpg")).write_bytes(b"x")
    rc, out = kos(Oturum([]), "temizle", "--medya-kok", str(mk2))
    kontrol("temizle: kayit dosyasi hic yoksa (ilk kurulum) sahipsiz silme YOK", rc == 0 and (mk2 / ("yayin/" + "9" * 32 + ".jpg")).exists())


def senaryo_link_kontrol():
    import icerik
    import link_kontrol as L
    ids = sorted(icerik.poster78())
    os.environ["ETSY_SHOP_ID"] = "39729443"

    class Api:
        """GET /shops/{id}/listings/active sahtesi: magazada 78 poster + 150 baska aktif ilan; limit 100 sayfa."""
        def __init__(self, cikar=(), kes=False, count_kay=False, sistem=False):
            self.aktif = [i for i in ids if i not in cikar] + [str(9_000_000_000 + k) for k in range(150)]
            self.kes, self.count_kay, self.sistem, self.cagri = kes, count_kay, sistem, []

        def get(self, path, params=None):
            self.cagri.append((path, dict(params or {})))
            if self.sistem:
                raise SystemExit("DUR: kota sert tabani: kalan 5 < 10")
            o, n = params["offset"], params["limit"]
            s = self.aktif[o:o + n]
            if self.kes and o >= 100:
                s = []
            c = len(self.aktif) + (1 if self.count_kay and o else 0)
            return {"count": c, "results": [{"listing_id": int(x), "state": "active"} for x in s]}
    f = DRIVE / "ASTROLOVE/SOSYAL/LINK_DURUM.json"
    sifirla()
    a = Api()
    with contextlib.redirect_stdout(io.StringIO()):
        rc = L.main(api=a, simdi=datetime(2026, 12, 9, 3, 0).astimezone())
    d = json.loads(f.read_text()) if f.exists() else {}
    kontrol("link_kontrol: aktif liste sayfali (3 istek, 228 ilan), 78 poster active, Drive'a yazildi", rc == 0 and len(a.cagri) == 3
            and all(c[0] == "/shops/39729443/listings/active" for c in a.cagri) and [c[1]["offset"] for c in a.cagri] == [0, 100, 200]
            and len(d.get("ilanlar", {})) == 78 and set(d["ilanlar"].values()) == {"active"})
    sifirla()
    with contextlib.redirect_stdout(io.StringIO()):
        rc = L.main(api=Api(cikar=(ids[0],)))
    kontrol("FAIL link_kontrol: aktif listede olmayan (silinmis/inactive) ilan -> cikis 1, digerleri yazilir",
            rc == 1 and json.loads(f.read_text())["ilanlar"][ids[0]] == "aktif_listede_yok" and json.loads(f.read_text())["ilanlar"][ids[1]] == "active")
    for ad, api in (("kesik okuma (2. sayfa bos, count 228)", Api(kes=True)), ("okuma sirasinda count degisti", Api(count_kay=True))):
        sifirla()
        with contextlib.redirect_stdout(io.StringIO()) as o:
            rc = L.main(api=api)
        d = json.loads(f.read_text()) if f.exists() else {}
        kontrol(f"FAIL link_kontrol: {ad} -> cikis 1, dosya 'kesik' isaretli yazilir (sistem durmaz, gorunen ilan aktif)",
                rc == 1 and d.get("kesik") and "KESIK" in o.getvalue() and list(d["ilanlar"].values()).count("active") >= 1)
    sifirla()
    with contextlib.redirect_stdout(io.StringIO()) as o:
        rc = L.main(api=Api(sistem=True))
    kontrol("FAIL link_kontrol: istemci DUR (SystemExit: kota tabani / 404) -> DUR (2), dosya yazilmaz", rc == 2 and not f.exists() and "DUR" in o.getvalue())
    os.environ["ETSY_SHOP_ID"] = ""
    with contextlib.redirect_stdout(io.StringIO()):
        rc = L.main(api=Api())
    kontrol("FAIL link_kontrol: ETSY_SHOP_ID yok -> DUR", rc == 2)


def senaryo_kontrol_yt():
    icerik_kapilari(True)
    acik(hepsi=["YAYIN_YT"])
    for gun, bek, ad in ((10, 0, "PASS 10 gunluk token -> In production"), (2, 1, "FAIL 2 gunluk token -> kanitlanamaz"), (None, 1, "FAIL olusturma yok")):
        sifirla()
        k = {"refresh_token": TOK["youtube"], "kanal_id": "UCabc"}
        if gun is not None:
            k["olusturma"] = (SIMDI - timedelta(days=gun)).isoformat()
        drive_koy("ASTROLOVE/TEMP/SOSYAL_YOUTUBE_TOKEN.json", json.dumps(k).encode())
        otr = Oturum([])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = calis.main(["kontrol"], http=ortak.Http(otr), simdi=SIMDI)
        kontrol(f"kontrol YT {ad}", rc == bek and "In production" in out.getvalue())
    icerik_kapilari(False)


def senaryo_plan78_yeni():
    import plan78
    icerik_kapilari(True)
    import video_kaynak
    gv = json.loads((KOK.parents[2] / "config/sosyal_video_kaynak.json").read_text())
    eski = video_kaynak.AYAR
    gercek_v = TMP / "gercek_v.json"
    gercek_v.write_text(json.dumps({**gv, "onay": ""}))   # onaysiz ayar davranisi (depodaki ayar 16 Ara'dan beri onayli)
    video_kaynak.AYAR = gercek_v
    out = TMP / "plan.csv"
    arg = ["--baslangic", "2026-12-14", "--cikti", str(out), "--ilk-no", "101", "--mevcut-en-buyuk", "2"]
    with contextlib.redirect_stdout(io.StringIO()) as o:
        rc = plan78.main(arg)
    kontrol("plan78: video seti onaysiz -> KAPI PASS, EKSIK (cikis 3), _EKSIK dosyasi", rc == 3 and "KAPI PASS" in o.getvalue()
            and not out.exists() and (TMP / "plan_EKSIK.csv").exists())
    vh = video_kaynak.medya_hatasi("ASTROLOVE/BASKA/cancer-and-leo-astroloveart-15s.mp4")
    kontrol("FAIL video kaynagi: onaysizken de yanlis klasor 'klasorunde degil' der (EKSIK'e gizlenmez)", "klasorunde degil" in vh
            and not plan78.EKSIK_RX.search(vh) and plan78.EKSIK_RX.search(video_kaynak.medya_hatasi(video_kaynak.yol("CANCER_LEO"))))
    gercek_v.write_text(json.dumps({**gv, "onay": "SERDAR_20261210"}))
    with contextlib.redirect_stdout(io.StringIO()) as o:
        rc = plan78.main(arg + ["--gunluk", "2"])
    r = list(csv.DictReader(open(out))) if out.exists() else []
    leo = [x for x in r if " CANCER_LEO " in x["not"] + " "]
    kontrol("plan78: onayli video setiyle cikis 0, 546 satir", rc == 0 and len(r) == 546, )
    kontrol("plan78: cift basina 7 (IG/FB/Threads karusel + IG/FB reel + Threads video + YT short)",
            Counter((x["platform"], x["tur"]) for x in leo) == Counter({("instagram", "karusel"): 1, ("facebook", "karusel"): 1, ("threads", "karusel"): 1,
                                                                       ("instagram", "reel"): 1, ("facebook", "reel"): 1, ("threads", "video"): 1, ("youtube", "short"): 1}))
    kar = [x for x in leo if x["tur"] == "karusel"]
    vid = [x for x in leo if x["tur"] != "karusel"]
    kontrol("plan78: ayni 4 gorsel 3 platformda, ayni video + kapak 4 platformda", len({x["medya"] for x in kar}) == 1 and len(kar[0]["medya"].split(";")) == 4
            and len({(x["medya"], x["kapak"]) for x in vid}) == 1 and vid[0]["kapak"].endswith("cancer-and-leo-astroloveart-kapak.jpg"))
    import icerik
    kontrol("plan78: hicbir satirda AI cumlesi/ifadesi yok, yz evet (platform isareti)", all(AI not in x["metin"] and not icerik.ai_cumlesi_bul(x["metin"])
            and x["yz_beyani"] == "evet" for x in r))
    kontrol("plan78: YouTube etiketleri pano'da (CSV etiketler)", [x["pano"] for x in leo if x["platform"] == "youtube"][0].startswith("cancer and leo compatibility"))
    th = [x["metin"] for x in leo if x["platform"] == "threads"][0]
    kontrol("plan78: Threads metninde ilan linki, digerlerinde adres yok", th.endswith(_lid_url("CANCER_LEO"))
            and all("http" not in x["metin"] for x in leo if x["platform"] != "threads"))
    kontrol("plan78: satilmayan urun ifadesi yok", not any(re.search(GERCEK_ICERIK["satilmayan_rx"], x["metin"] + x["alt_metin"]) for x in r))
    from zoneinfo import ZoneInfo as _Z
    et = [datetime.strptime(x["tarih_saat_TR"], "%Y-%m-%d %H:%M").replace(tzinfo=_Z("Europe/Istanbul")).astimezone(_Z("America/New_York")) for x in r]
    kontrol("plan78: hafta ici 10:00-12:00 ET", all(t_.weekday() < 5 and 10 <= t_.hour < 12 for t_ in et))
    # bilinen FAIL: metin bozulursa
    mk = TMP / "metin_bozuk"
    shutil.copytree(plan78.METIN, mk, dirs_exist_ok=True)
    f = mk / "THREADS_78.csv"
    rows = list(csv.DictReader(open(f, encoding="utf-8")))
    rows[0]["metin"] += " Perfect for Valentine’s Day, mug included."
    with open(f, "w", newline="", encoding="utf-8") as g:
        w = csv.DictWriter(g, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    with contextlib.redirect_stdout(io.StringIO()) as o:
        rc = plan78.main(arg + ["--metin-kok", str(mk), "--cikti", str(TMP / "pb.csv")])
    kontrol("FAIL plan78: sezonluk + kupa ifadesi kapida (cikis 1, _FAIL dosyasi)", rc == 1 and "K4 satilmayan" in o.getvalue()
            and "yasak/sezonluk" in o.getvalue() and (TMP / "pb_FAIL.csv").exists())
    with contextlib.redirect_stdout(io.StringIO()) as o:
        rc = plan78.main(arg + ["--gunluk", "3"])
    kontrol("FAIL plan78: desteklenmeyen gunluk sayi DUR", rc == 2)
    with contextlib.redirect_stdout(io.StringIO()) as o:
        rc = plan78.main(["--baslangic", "2026-12-14", "--cikti", str(out), "--ilk-no", "2", "--mevcut-en-buyuk", "2"])
    kontrol("FAIL plan78: satir_no cakismasi DUR", rc == 2 and "cakisir" in o.getvalue())
    for ifade, ad in (("Printed by Prodigi.", "tedarikci"), ("A free preview.", "free preview"), ("Happy New Year.", "yeni yil"),
                      ("Made for Easter.", "paskalya"), ("Photo Rag paper.", "Photo Rag"), ("Premium art", "premium"), ("Two signs — one", "uzun tire"),
                      ("by AstroLove", "AstroLove yalniz")):
        kontrol(f"FAIL plan78 yasak: {ad}", plan78.yasak_bul(ifade) != "")
    kontrol("plan78 yasak: Valentina adi, AstroLoveArt ve ilan no serbest", plan78.yasak_bul("Valentina by AstroLoveArt https://astroloveart.etsy.com/listing/4570143387") == "")
    video_kaynak.AYAR = eski
    icerik_kapilari(False)


def senaryo_plan78_78():
    """--duzen 78 (Serdar 16 Ara, KARARLAR_20261216_17): her gun 1 cift, 7 satir ayni gun; karusel 10:00 ET, video 19:00 ET,
    78 ardisik gun (hafta sonu dahil). Depodaki gercek video ayariyla (onayli)."""
    import plan78
    import video_kaynak
    from zoneinfo import ZoneInfo as _Z
    from datetime import date
    icerik_kapilari(True)
    eski = video_kaynak.AYAR
    gercek_v = TMP / "gercek_v78.json"
    gercek_v.write_text((KOK.parents[2] / "config/sosyal_video_kaynak.json").read_text())
    video_kaynak.AYAR = gercek_v
    try:
        out = TMP / "plan78d.csv"
        arg = ["--baslangic", "2026-12-17", "--cikti", str(out), "--ilk-no", "101", "--mevcut-en-buyuk", "2"]
        with contextlib.redirect_stdout(io.StringIO()) as o:
            rc = plan78.main(arg + ["--duzen", "78"])
        r = list(csv.DictReader(open(out, encoding="utf-8"))) if out.exists() else []
        kontrol("plan78 78: cikis 0, 546 satir, KAPI PASS, HAZIRLIK TAMAM (gercek onayli ayar)", rc == 0 and len(r) == 546
                and "KAPI PASS" in o.getvalue() and "HAZIRLIK TAMAM" in o.getvalue())
        tz = _Z("Europe/Istanbul"), _Z("America/New_York")
        et = lambda x: datetime.strptime(x["tarih_saat_TR"], "%Y-%m-%d %H:%M").replace(tzinfo=tz[0]).astimezone(tz[1])
        gunler_ = sorted({et(x).date() for x in r})
        kontrol("plan78 78: 78 ardisik ET gunu 2026-12-17 -> 2027-03-04, hafta sonu dahil", len(gunler_) == 78 and str(gunler_[0]) == "2026-12-17"
                and str(gunler_[-1]) == "2027-03-04" and any(g.weekday() >= 5 for g in gunler_))
        saat = {(x["platform"], x["tur"]): f"{et(x):%H:%M}" for x in r if " CANCER_LEO " in x["not"] + " "}
        kontrol("plan78 78: saatler karusel 10:00/10:05/10:10, video 19:00/19:05/19:10, YT 19:15 ET",
                saat == {("instagram", "karusel"): "10:00", ("facebook", "karusel"): "10:05", ("threads", "karusel"): "10:10",
                         ("instagram", "reel"): "19:00", ("facebook", "reel"): "19:05", ("threads", "video"): "19:10", ("youtube", "short"): "19:15"}
                and all(set(f"{et(x):%H}" for x in r if (x["tur"] == "karusel") == k) == {h} for k, h in ((True, "10"), (False, "19"))))
        gc = {}
        for x in r:
            gc.setdefault(et(x).date(), []).append(x)
        kontrol("plan78 78: her gun 7 satir, tek cift, IG/FB/Threads 1 karusel + 1 video, YT 1",
                all(len(v) == 7 and len({y["not"].split()[1] for y in v}) == 1
                    and Counter((y["platform"], y["tur"]) for y in v) == Counter([(p, t) for p, t, _ in plan78.SIRA7]) for v in gc.values()))
        kontrol("plan78 78: video satirlari onayli E3 yayin dosyasi + kapak", all(x["medya"].startswith("OFIS/VIDEO15_E3_78_20261211_v2/YAYIN/")
                and x["medya"].endswith("-e3.mp4") and x["kapak"].startswith("OFIS/SOSYAL_KAPAK_78_20261216/") for x in r if x["tur"] != "karusel"))
        kontrol("plan78 78: satir_no 101..646 ardisik", [int(x["satir_no"]) for x in r] == list(range(101, 647)))
        with contextlib.redirect_stdout(io.StringIO()) as o:
            rc = plan78.main(arg + ["--duzen", "78", "--gunluk", "2"])
        kontrol("FAIL plan78 78: --gunluk 2 DUR", rc == 2 and "yalniz --gunluk 1" in o.getvalue())
        # kapilar: temiz plan PASS; her bozukluk FAIL
        tam = plan78.plan(date(2026, 12, 17), 1, 101, duzen="78")
        h, eks = plan78.kapilar(tam, 1, "78")
        kontrol("plan78 78: kapilar(plan) temiz, eksik yok", h == [] and eks == [])
        h, _ = plan78.kapilar(tam, 1, "eski")
        kontrol("FAIL plan78 78: 78 plani eski duzen kapisinda FAIL (hafta sonu / 19:00)", any("10:00-12:00 ET disinda" in e for e in h))
        h, _ = plan78.kapilar(tam, 1, "156")
        kontrol("FAIL plan78 78: 78 plani 156 kapisinda FAIL", any("ardisik 156 gun degil" in e for e in h))
        h, _ = plan78.kapilar(plan78.plan(date(2026, 12, 17), 1, 101, duzen="156"), 1, "78")
        kontrol("FAIL plan78 78: 156 plani 78 kapisinda FAIL", any("ardisik 78 gun degil" in e for e in h))

        def _kopya(rows):
            return [dict(x) for x in rows]

        def _tr(x, gun=0, saat=None):
            t = et(x) + timedelta(days=gun)
            if saat:
                t = t.replace(hour=int(saat[:2]), minute=int(saat[3:]))
            x["tarih_saat_TR"] = t.astimezone(tz[0]).strftime("%Y-%m-%d %H:%M")

        ciftler = [x["_cift"] for x in tam if x["platform"] == "youtube"]
        # 1) bir gun dusurulur (2. gunun ciftinin 7 satiri silinir)
        gun_dus = [x for x in tam if x["_cift"] != ciftler[1]]
        # 2) bir satirin cifti degistirilir
        degis = _kopya(tam)
        hedef = next(x for x in degis if x["_cift"] == ciftler[0] and x["platform"] == "facebook" and x["_ic"] == "v")
        hedef["_cift"] = ciftler[5]
        # 3) karusel satiri pencere disina (11:00 ET)
        pencere = _kopya(tam)
        _tr(next(x for x in pencere if x["_cift"] == ciftler[3] and x["platform"] == "instagram" and x["_ic"] == "k"), saat="11:00")
        # 3b) video satiri 20:00 ET
        pencere_v = _kopya(tam)
        _tr(next(x for x in pencere_v if x["_cift"] == ciftler[3] and x["platform"] == "youtube"), saat="20:00")
        # 4) bir cift iki kez: son gunun cifti yerine 1. cift (ayni saatlerle)
        tekrar = _kopya(tam)
        for x in tekrar:
            if x["_cift"] == ciftler[-1]:
                x["_cift"] = ciftler[0]
        # 5) arada bos gun: son cift bir gun ileri
        bosluk = _kopya(tam)
        for x in bosluk:
            if x["_cift"] == ciftler[-1]:
                _tr(x, gun=1)
        # 6) video ertesi gune kayar (karusel ve video ayri gun)
        ayri = _kopya(tam)
        for x in ayri:
            if x["_cift"] == ciftler[10] and x["_ic"] == "v":
                _tr(x, gun=1)
        # 7) YouTube bir gun eksik
        yt_yok = [x for x in tam if not (x["_cift"] == ciftler[7] and x["platform"] == "youtube")]
        bozuklar = {
            "bir gun dusuruldu": (gun_dus, "ardisik 78 gun degil"),
            "bir satirin cifti degisti": (degis, "gunde birden cok cift"),
            "karusel 11:00 ET (pencere disi)": (pencere, "10:00-10:59 ET disinda"),
            "YouTube 20:00 ET (pencere disi)": (pencere_v, "19:00-19:59 ET disinda"),
            "bir cift iki kez": (tekrar, "2 farkli gunde"),
            "arada bos gun": (bosluk, "ardisik 78 gun degil"),
            "video ertesi gune kaydi": (ayri, "gunde birden cok cift"),
            "YouTube bir gun yok": (yt_yok, "youtube 0 (her gun tam 1 short)"),
        }
        for ad, (rows, desen) in bozuklar.items():
            h, _ = plan78.kapilar(rows, 1, "78")
            kontrol(f"FAIL plan78 78: {ad} -> kapi FAIL ({desen})", any(desen in e for e in h))
        # gun-platform SINIR: sinir 1'e indirilince (IG gunde 2) FAIL
        eski_s = dict(plan78.SINIR)
        plan78.SINIR["instagram"] = 1
        try:
            h, _ = plan78.kapilar(tam, 1, "78")
        finally:
            plan78.SINIR.clear()
            plan78.SINIR.update(eski_s)
        kontrol("FAIL plan78 78: gun-platform toplami SINIR'i asarsa FAIL", any("> gunluk sinir 1" in e for e in h))
        # gercek kod mutasyonu: kapi78 dallari bozulunca ilgili bozuk plan artik yakalanmamali
        import importlib.util
        kaynak = Path(plan78.__file__).read_text(encoding="utf-8")
        mutasyonlar = [
            ("ardisik gun kontrolu silindi", "if len(gs) != 78 or (gs and (gs[-1] - gs[0]).days != 77):", "if False:", "bir gun dusuruldu"),
            ("tek cift kontrolu silindi", "if len(gc[g]) != 1:", "if False:", "bir satirin cifti degisti"),
            ("saat penceresi silindi", "if t.hour != (10 if kar else 19):", "if False:", "karusel 11:00 ET (pencere disi)"),
            ("cift tek gun kontrolu silindi", "if len(v) != 1:", "if False:", "bir cift iki kez"),
        ]
        for ad, eski_k, yeni_k, hedef_ad in mutasyonlar:
            if kaynak.count(eski_k) != 1:
                kontrol(f"mutasyon plan78 78: {ad} (kaynakta bulunamadi)", False)
                continue
            spec = importlib.util.spec_from_loader("plan78_mut78", loader=None)
            mm = importlib.util.module_from_spec(spec)
            mm.__file__ = plan78.__file__
            exec(compile(kaynak.replace(eski_k, yeni_k), plan78.__file__, "exec"), mm.__dict__)
            rows, desen = bozuklar[hedef_ad]
            h, _ = mm.kapilar(rows, 1, "78")
            kontrol(f"mutasyon plan78 78: {ad} -> '{hedef_ad}' artik yakalanmaz (test FAIL verirdi)", not any(desen in e for e in h))
    finally:
        video_kaynak.AYAR = eski
        icerik_kapilari(False)


def senaryo_plan78_156():
    """--duzen 156 (Serdar 11 Ara, KARARLAR 64): hafta sonu dahil 156 ardisik gun; karusel ve video ayri gun; eski duzen varsayilan."""
    import plan78
    import video_kaynak
    from zoneinfo import ZoneInfo as _Z
    from datetime import date
    icerik_kapilari(True)
    gv = json.loads((KOK.parents[2] / "config/sosyal_video_kaynak.json").read_text())
    eski = video_kaynak.AYAR
    gercek_v = TMP / "gercek_v156.json"
    gercek_v.write_text(json.dumps({**gv, "onay": "SERDAR_20261210"}))
    video_kaynak.AYAR = gercek_v
    try:
        out = TMP / "plan156.csv"
        arg = ["--baslangic", "2026-12-14", "--cikti", str(out), "--ilk-no", "101", "--mevcut-en-buyuk", "2"]
        with contextlib.redirect_stdout(io.StringIO()) as o:
            rc = plan78.main(arg + ["--duzen", "156"])
        r = list(csv.DictReader(open(out))) if out.exists() else []
        kontrol("plan78 156: cikis 0, 546 satir, KAPI PASS", rc == 0 and len(r) == 546 and "KAPI PASS" in o.getvalue())
        tz = _Z("Europe/Istanbul"), _Z("America/New_York")
        et = lambda x: datetime.strptime(x["tarih_saat_TR"], "%Y-%m-%d %H:%M").replace(tzinfo=tz[0]).astimezone(tz[1])
        gunler_ = sorted({et(x).date() for x in r})
        kontrol("plan78 156: 156 ardisik gun, 2026-12-14 -> 2027-05-18", len(gunler_) == 156 and str(gunler_[0]) == "2026-12-14"
                and str(gunler_[-1]) == "2027-05-18" and (gunler_[-1] - gunler_[0]).days == 155)
        kontrol("plan78 156: hafta sonu gunleri var, saat 10:00-12:00 ET", any(g.weekday() >= 5 for g in gunler_)
                and all(10 <= et(x).hour < 12 for x in r))
        pg = Counter((et(x).date(), x["platform"]) for x in r)
        kontrol("plan78 156: IG/FB/Threads her gun tam 1 gonderi", all(pg[(g, p)] == 1 for g in gunler_ for p in ("instagram", "facebook", "threads")))
        tur = {}
        for x in r:
            tur.setdefault(et(x).date(), set()).add("k" if x["tur"] == "karusel" else "v")
        kontrol("plan78 156: her gun tek tur; 78 karusel + 78 video gunu", all(len(v) == 1 for v in tur.values())
                and Counter(min(v) for v in tur.values()) == Counter({"k": 78, "v": 78}))
        kontrol("plan78 156: YouTube yalniz video gunlerinde 1 (78)", sum(pg[(g, "youtube")] for g in gunler_) == 78
                and all(pg[(g, "youtube")] == (1 if tur[g] == {"v"} else 0) for g in gunler_))
        leo = [x for x in r if " CANCER_LEO " in x["not"] + " "]
        gk = {et(x).date() for x in leo if x["tur"] == "karusel"}
        gv_ = {et(x).date() for x in leo if x["tur"] != "karusel"}
        kontrol("plan78 156: ilk cift CANCER_LEO karusel 14 Ara, video 15 Ara", [str(g) for g in gk] == ["2026-12-14"] and [str(g) for g in gv_] == ["2026-12-15"])
        kontrol("plan78 156: satir_no 101..646 ardisik", [int(x["satir_no"]) for x in r] == list(range(101, 647)))
        # eski duzen varsayilan kalir (ayni girdi, --duzen yok): hafta ici, ~109 gun
        with contextlib.redirect_stdout(io.StringIO()):
            rc0 = plan78.main(arg)
        r0 = list(csv.DictReader(open(out))) if out.exists() else []
        g0 = {et(x).date() for x in r0}
        kontrol("plan78 156: --duzen verilmezse eski duzen (hafta ici, 78 gun)", rc0 == 0 and len(r0) == 546 and len(g0) == 78
                and all(g.weekday() < 5 for g in g0))
        with contextlib.redirect_stdout(io.StringIO()) as o:
            rc = plan78.main(arg + ["--duzen", "156", "--gunluk", "2"])
        kontrol("FAIL plan78 156: --gunluk 2 DUR", rc == 2 and "yalniz --gunluk 1" in o.getvalue())
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                plan78.main(arg + ["--duzen", "200"])
                bilinmeyen = False
            except SystemExit as e:
                bilinmeyen = e.code == 2
        kontrol("FAIL plan78: bilinmeyen --duzen reddedilir", bilinmeyen)
        # bilinen FAIL: kapi156 bozuk planlari yakalar
        tam = plan78.plan(date(2026, 12, 14), 1, 101, duzen="156")
        h, _ = plan78.kapilar(tam, 1, "156")
        kontrol("plan78 156: kapilar(plan) temiz", h == [])
        bozuk = [dict(x) for x in tam]
        ilk_v = next(x for x in bozuk if x["_cift"] == "CANCER_LEO" and x["_ic"] == "v" and x["platform"] == "instagram")
        ilk_v["tarih_saat_TR"] = next(x for x in bozuk if x["_cift"] == "CANCER_LEO" and x["_ic"] == "k")["tarih_saat_TR"][:10] + ilk_v["tarih_saat_TR"][10:]
        h, _ = plan78.kapilar(bozuk, 1, "156")
        kontrol("FAIL plan78 156: video karusel gunune kayarsa kapi FAIL", any("ayni gunde" in e for e in h) and any("instagram 2 gonderi" in e for e in h))
        eski_plan = plan78.plan(date(2026, 12, 14), 1, 101)
        h, _ = plan78.kapilar(eski_plan, 1, "156")
        kontrol("FAIL plan78 156: eski duzen plani 156 kapisindan gecmez", any("ardisik 156 gun degil" in e for e in h))
        h, _ = plan78.kapilar(tam, 1, "eski")
        kontrol("FAIL plan78: 156 plani eski duzen kapisinda hafta sonu FAIL", any("hafta ici" in e for e in h))
        # bilinen FAIL: kapi156'nin her dali icin tek bozukluk (inceleme ORTA 2)
        def _kaydir(rows, kosul, gun):
            out = [dict(x) for x in rows]
            for x in out:
                if kosul(x):
                    d = date.fromisoformat(x["tarih_saat_TR"][:10]) + timedelta(days=gun)
                    x["tarih_saat_TR"] = d.isoformat() + x["tarih_saat_TR"][10:]
            return out
        son = tam[-1]["_cift"]
        bozuklar = {
            "youtube karusel gununde": (_kaydir(tam, lambda x: x["_cift"] == "CANCER_LEO" and x["platform"] == "youtube", -1), "youtube 1 (yalniz video"),
            "bir gun threads 0": ([x for x in tam if not (x["_cift"] == "CANCER_LEO" and x["platform"] == "threads" and x["_ic"] == "v")], "threads 0 gonderi"),
            "arada bos gun": (_kaydir(tam, lambda x: x["_cift"] == son, 1), "ardisik 156 gun degil"),
            "video karuselden once": (_kaydir(_kaydir(tam, lambda x: x["_cift"] == "CANCER_LEO" and x["_ic"] == "k", 1),
                                              lambda x: x["_cift"] == "CANCER_LEO" and x["_ic"] == "v", -1), "CANCER_LEO karusel/video gunleri ardisik degil"),
        }
        for ad, (rows, desen) in bozuklar.items():
            h, _ = plan78.kapilar(rows, 1, "156")
            kontrol(f"FAIL plan78 156: {ad} -> kapi FAIL", any(desen in e for e in h))
        # gercek kod mutasyonu: plan78 kaynagi bozulup ayri modul olarak yuklenir; ilgili bozuk plan artik yakalanmamali
        import importlib.util
        kaynak = Path(plan78.__file__).read_text(encoding="utf-8")
        mutasyonlar = [
            ("gun-platform 'tam 1' -> '> 1'", "if pg[(g, p)] != 1:", "if pg[(g, p)] > 1:", "bir gun threads 0"),
            ("ardisik cift kontrolu silindi", "(min(v) - min(k)).days != 1:", "False:", "video karuselden once"),
            ("youtube yalniz video gunu silindi", "if pg[(g, \"youtube\")] != (1 if turler == {\"v\"} else 0):", "if False:", "youtube karusel gununde"),
        ]
        for ad, eski_s, yeni_s, hedef in mutasyonlar:
            if kaynak.count(eski_s) != 1:
                kontrol(f"mutasyon plan78 156: {ad} (kaynakta bulunamadi)", False)
                continue
            spec = importlib.util.spec_from_loader("plan78_mut", loader=None)
            mm = importlib.util.module_from_spec(spec)
            mm.__file__ = plan78.__file__
            exec(compile(kaynak.replace(eski_s, yeni_s), plan78.__file__, "exec"), mm.__dict__)
            rows, desen = bozuklar[hedef]
            h, _ = mm.kapilar(rows, 1, "156")
            kontrol(f"mutasyon plan78 156: {ad} -> '{hedef}' artik yakalanmaz (test FAIL verirdi)", not any(desen in e for e in h))
        # mutasyon: gunler() hafta sonunu atlarsa (eski davranis) 156 plani 156 gune ulasmaz
        gercek_g = plan78.gunler
        plan78.gunler = lambda bas, hafta_sonu=False: gercek_g(bas, False)
        try:
            m = plan78.plan(date(2026, 12, 14), 1, 101, duzen="156")
        finally:
            plan78.gunler = gercek_g
        h, _ = plan78.kapilar(m, 1, "156")
        kontrol("mutasyon plan78 156: hafta sonu atlanirsa kapi FAIL", any("ardisik 156 gun degil" in e for e in h))
    finally:
        video_kaynak.AYAR = eski
        icerik_kapilari(False)


def _lid_url(cift):
    return f"https://astroloveart.etsy.com/listing/{_lid(cift)}"


def senaryo_token_ortam():
    sifirla()
    os.environ["SOSYAL_YAYIN_ACIK"] = ""
    os.environ["SOSYAL_TOKEN_PLATFORMLAR"] = "instagram"
    otr = Oturum([])
    with contextlib.redirect_stdout(io.StringIO()):
        rc = token_yenile.main([], http=ortak.Http(otr))
    os.environ["SOSYAL_TOKEN_PLATFORMLAR"] = ""
    kontrol("token yenile: yayin anahtari kapaliyken SOSYAL_TOKEN_PLATFORMLAR ile yalniz IG yenilenir", rc == 0
            and any(c[1].endswith("/refresh_access_token") for c in otr.cagri) and not any("threads" in c[1] for c in otr.cagri))
    with contextlib.redirect_stdout(io.StringIO()) as o:
        rc = token_yenile.main([], http=ortak.Http(Oturum([])))
    kontrol("token yenile: degisken bos + anahtar kapali -> is yok", rc == 0 and "is yok" in o.getvalue())
    sifirla()
    acik(hepsi=["YAYIN_YT"])
    os.environ["SOSYAL_TOKEN_PLATFORMLAR"] = "instagram"
    otr = Oturum([])
    with contextlib.redirect_stdout(io.StringIO()):
        token_yenile.main([], http=ortak.Http(otr))
    os.environ["SOSYAL_TOKEN_PLATFORMLAR"] = ""
    kontrol("token yenile: degisken + acik yayin platformu birlesir (IG yenilenir, YT dogrulanir)", any(c[1].endswith("/refresh_access_token") for c in otr.cagri)
            and any("youtube/v3/channels" in c[1] for c in otr.cagri))


def senaryo_ig_surum():
    """IG API surumu (Merkez 16 Ara, graph.instagram.com): varsayilan v27.0 (kanal/instagram + izin /me); tum IG yayin istekleri /v27.0/;
    IG_API_VERSION ortam degiskeni gecerli; refresh_access_token surumsuz kalir; sosyal-yayin.yml yayin isinde IG_API_VERSION=v27.0."""
    import importlib
    import yaml
    from kanal import instagram as I
    eski = os.environ.pop("IG_API_VERSION", None)
    try:
        importlib.reload(I)
        kontrol("IG surum: kod varsayilani v27.0 (kanal/instagram)", I.BASE == "https://graph.instagram.com/v27.0")
        sifirla()
        acik()
        otr = Oturum([satir(81, "instagram", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4"), satir(82, "instagram", "gorsel", "SOSYAL/a.jpg"),
                      satir(83, "instagram", "karusel", "SOSYAL/a.jpg;SOSYAL/b.jpg")])
        rc, out = kos(otr, "yayin")
        ig = [c[1] for c in otr.cagri if "graph.instagram.com" in c[1]]
        kontrol("IG surum: tum IG yayin istekleri /v27.0/ (reel+gorsel+karusel: /media, media_publish, status_code), v21 yok", rc == 0 and ig
                and all(u.startswith("https://graph.instagram.com/v27.0/") for u in ig) and not any("v21" in u for u in ig)
                and sum(u.endswith("/media_publish") for u in ig) == 3 and any(u.endswith("/media") for u in ig)
                and sum(u.endswith("/media") for u in ig) == 5
                and all(satir_al(otr, n)["DURUM"].startswith("TAMAM") for n in (81, 82, 83)))
        if not (ig and all(u.startswith("https://graph.instagram.com/v27.0/") for u in ig) and sum(u.endswith("/media") for u in ig) == 5):
            print("  tani IG surum:", rc, sorted({u.rsplit("/", 1)[-1] if "/v27.0/" in u else u for u in ig}))
        otr = Oturum([])
        I.kimlik_dogrula(ortak.Http(otr), {"token": TOK["instagram"], "ig_id": "1784"})
        kontrol("IG surum: kimlik_dogrula /me -> https://graph.instagram.com/v27.0/me", [c[1] for c in otr.cagri] == ["https://graph.instagram.com/v27.0/me"])
        sifirla()
        os.environ["OAUTH_KOD_IG"] = "KODSAHTE123456#_"
        otr = Oturum([])
        with contextlib.redirect_stdout(io.StringIO()):
            rc = izin.main(["cevir", "instagram"], http=ortak.Http(otr))
        os.environ.pop("OAUTH_KOD_IG", None)
        kontrol("IG surum: izin cevir /me -> /v27.0/me, access_token surumsuz", rc == 0
                and any(c[1] == "https://graph.instagram.com/v27.0/me" for c in otr.cagri)
                and any(c[1] == "https://graph.instagram.com/access_token" for c in otr.cagri))
        sifirla()
        os.environ["SOSYAL_TOKEN_PLATFORMLAR"] = "instagram"
        otr = Oturum([])
        with contextlib.redirect_stdout(io.StringIO()):
            token_yenile.main([], http=ortak.Http(otr))
        os.environ["SOSYAL_TOKEN_PLATFORMLAR"] = ""
        kontrol("IG surum: refresh_access_token surumsuz (graph.instagram.com/refresh_access_token)",
                any(c[1] == "https://graph.instagram.com/refresh_access_token" for c in otr.cagri))
        os.environ["IG_API_VERSION"] = "v99.0"
        importlib.reload(I)
        sifirla()
        acik()
        otr = Oturum([satir(85, "instagram", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4")])
        rc, out = kos(otr, "yayin")
        ig = [c[1] for c in otr.cagri if "graph.instagram.com" in c[1]]
        kontrol("IG surum: IG_API_VERSION ortam degiskeni gecerli (v99.0)", rc == 0 and ig and all("/v99.0/" in u for u in ig))
        sifirla()
        os.environ["OAUTH_KOD_IG"] = "KODSAHTE123456#_"
        otr = Oturum([])
        with contextlib.redirect_stdout(io.StringIO()):
            rc = izin.main(["cevir", "instagram"], http=ortak.Http(otr))
        os.environ.pop("OAUTH_KOD_IG", None)
        kontrol("IG surum: izin /me IG_API_VERSION ortam degiskenini izler (v99.0)", rc == 0
                and any(c[1] == "https://graph.instagram.com/v99.0/me" for c in otr.cagri))
    finally:
        os.environ.pop("IG_API_VERSION", None)
        os.environ.pop("OAUTH_KOD_IG", None)
        if eski is not None:
            os.environ["IG_API_VERSION"] = eski
        importlib.reload(I)
    y = yaml.safe_load((KOK.parents[2] / ".github/workflows/sosyal-yayin.yml").read_text())
    kontrol("yml: yayin isinde IG_API_VERSION=v27.0", y["jobs"]["yayin"]["env"].get("IG_API_VERSION") == "v27.0")


def senaryo_yml78():
    import yaml
    w = KOK.parents[2] / ".github/workflows"
    d = yaml.safe_load((w / "sosyal-link-kontrol.yml").read_text())
    adim = [x.get("name") or x.get("uses") for x in d["jobs"]["oku"]["steps"]]
    kontrol("yml link-kontrol: kilit_bekle Etsy isteginden hemen once, actions: read, zamanli kosu anahtara bagli",
            adim.index("Etsy kilidi (sira bekle, iptal yok)") + 1 == adim.index("Ilan durumlari (aktif liste, sayfali)")
            and d["permissions"].get("actions") == "read" and "vars.SOSYAL_YAYIN_ACIK == 'true'" in d["jobs"]["oku"]["if"]
            and "ETSY_TOKEN" not in (w / "sosyal-link-kontrol.yml").read_text())
    y = yaml.safe_load((w / "sosyal-yayin.yml").read_text())
    o = [x.get("name") for x in y["jobs"]["onayla"]["steps"]]
    push = [x for x in y["jobs"]["onayla"]["steps"] if x.get("name") == "Medya push (yalniz onayla)"][0]["run"]
    kontrol("yml onayla: temizle -> hazirla -> push -> ONAY sirasi, ffmpeg kurulu", o.index("Temizle (yayinlanmis onay medyasi; kuruda yalniz liste)")
            < o.index("Hazirla (medya + plan; takvime yazim yok)") < o.index("Medya push (yalniz onayla)") and "ffmpeg (sabit surum, K7_OLCUM.json ile ayni)" in o)
    kontrol("yml onayla: push yalniz yayin/<md5>.<uzanti>, plan yoksa push yok", "^yayin/[0-9a-f]{32}\\.(jpg|jpeg|mp4)$" in push
            and push.index("onay_plan.json") < push.index("git add -A yayin"))
    tk = yaml.safe_load((w / "sosyal-token-yenile.yml").read_text())
    kontrol("yml token-yenile: SOSYAL_TOKEN_YENILE ile acilabilir (degisken tanimsiz = kapali)", "vars.SOSYAL_TOKEN_YENILE == 'true'" in tk["jobs"]["yenile"]["if"])


def mutasyon78():
    """Icerik kapisi bozulunca (dogrula her seyi gecirir) baska ciftin videosu yayinlanir: test bunu yakalamali."""
    import icerik
    eski = icerik.dogrula
    icerik.dogrula = lambda s, ids=None: []
    icerik_kapilari(True)
    sifirla78()
    acik()
    otr = Oturum([satir78(95, "instagram", "reel", medya="SOSYAL/aries-and-leo-pin-video.mp4")])
    kos(otr, "yayin")
    icerik.dogrula = eski
    icerik_kapilari(False)
    kontrol("mutasyon78: bozuk icerik kapisi (K1) test tarafindan yakalanir", satir_al(otr, 95)["DURUM"] != "")


DRIVE_SET_SHA256 = "265d34522479b52d6d88e298418793c87b39cd13dd8ba457f42d023e9fb41c9c"   # Drive OFIS/SOSYAL_YAYIN_20261216/SOSYAL_METIN_SETI_78_20261216.csv
MUZIK_SATIRI = "Music: ElevenLabs (Eleven Music)"


def senaryo_metin_seti78():
    """Onayli metin seti (Merkez 16 Ara): depodaki set muzik_atif=hepsi ile Drive dosyasini bayt bayt uretir; plan78 --duzen 78
    546 metni bu setle ayni; muzik_atif 3 deger; ISTISNA78 kurallari bilinen PASS + FAIL; kapi78_set mutasyonu."""
    import plan78
    import metin_seti
    import video_kaynak
    import icerik
    from datetime import date
    eski_v = video_kaynak.AYAR
    gercek_v = TMP / "gercek_v_ms.json"
    gercek_v.write_text((KOK.parents[2] / "config/sosyal_video_kaynak.json").read_text())
    video_kaynak.AYAR = gercek_v
    try:
        icerik_kapilari(True)
        kontrol("metin seti: sabit Drive sha256 modulle ayni", metin_seti.DRIVE_SHA256 == DRIVE_SET_SHA256 and metin_seti.MUZIK == MUZIK_SATIRI)
        b = {m: metin_seti.tam_set(m) for m in ("hepsi", "youtube", "yok")}
        kontrol("metin seti: muzik_atif=hepsi -> Drive SOSYAL_METIN_SETI_78_20261216.csv ile bayt bayt ayni (sha256)",
                hashlib.sha256(b["hepsi"]).hexdigest() == DRIVE_SET_SHA256)
        dr = {m: list(csv.DictReader(io.StringIO(b[m].decode("utf-8"), newline=""))) for m in b}
        vid = {"instagram_reel", "facebook_reel", "threads_video", "tiktok_video", "youtube_aciklama", "pinterest_video_aciklama"}
        say = {m: Counter(k for r_ in dr[m] for k, v in r_.items() if MUZIK_SATIRI in v) for m in dr}
        kontrol("metin seti hepsi: muzik satiri her video metninde (6 sutun x 78), gorsel/karusel/pin metninde yok",
                say["hepsi"] == Counter({k: 78 for k in vid}))
        kontrol("metin seti youtube: muzik satiri yalniz YouTube aciklamasinda (78)", say["youtube"] == Counter({"youtube_aciklama": 78}))
        kontrol("metin seti yok: muzik satiri hicbir metinde yok", not say["yok"] and len(dr["yok"]) == 78)
        kontrol("metin seti: muziksiz metin = muzikli metnin oneki (yalniz ek fark)",
                all(dr["hepsi"][i][k].startswith(dr["yok"][i][k].rsplit(" https://", 1)[0]) for i in range(78) for k in vid))
        kontrol("metin seti: hicbir metinde AI cumlesi/ifadesi yok", not any(icerik.ai_cumlesi_bul(v) for r_ in dr["hepsi"] for k, v in r_.items()
                                                                          if k not in ("cift", "etsy_link")))
        # depodaki dosya muzik satiri saklayamaz; sutun degisikligi DUR
        bozuk = TMP / "ms_bozuk.csv"
        ham = Path(metin_seti.DOSYA).read_text(encoding="utf-8")
        bozuk.write_text(ham.replace("link in bio.", "link in bio. " + MUZIK_SATIRI, 1), encoding="utf-8")
        try:
            metin_seti.oku(str(bozuk))
            kontrol("FAIL metin seti: muzik satiri saklanmis dosya reddedilir", False)
        except ValueError:
            kontrol("FAIL metin seti: muzik satiri saklanmis dosya reddedilir", True)
        bozuk.write_text(ham.replace("cift_anahtari,", "cift,", 1), encoding="utf-8")
        try:
            metin_seti.oku(str(bozuk))
            kontrol("FAIL metin seti: sutun adi degisirse DUR", False)
        except ValueError:
            kontrol("FAIL metin seti: sutun adi degisirse DUR", True)
        kol = {("instagram", "karusel"): "instagram_karusel", ("instagram", "reel"): "instagram_reel", ("facebook", "karusel"): "facebook_foto",
               ("facebook", "reel"): "facebook_reel", ("threads", "karusel"): "threads_karusel", ("threads", "video"): "threads_video"}
        for m in ("hepsi", "youtube", "yok"):
            ICAYAR.write_text(json.dumps({**GERCEK_ICERIK, "kapilar": "acik", "muzik_atif": m}))
            tam = plan78.plan(date(2026, 12, 17), 1, 101, duzen="78")
            h, eks = plan78.kapilar(tam, 1, "78")
            kontrol(f"plan78 78 muzik_atif={m}: kapilar PASS, eksik yok", h == [] and eks == [])
            ds = {r_["cift"]: r_ for r_ in dr[m]}
            esit = sum(1 for x in tam if x["metin"] == (ds[x["_cift"]]["youtube_baslik"] + "\n" + ds[x["_cift"]]["youtube_aciklama"]
                                                         if x["platform"] == "youtube" else ds[x["_cift"]][kol[(x["platform"], x["tur"])]])
                       and x["pano"] == (ds[x["_cift"]]["threads_konu"] if x["platform"] == "threads" else
                                         ds[x["_cift"]]["youtube_etiket"] if x["platform"] == "youtube" else "")
                       and x["link"] == ds[x["_cift"]]["etsy_link"])
            kontrol(f"plan78 78 muzik_atif={m}: 546 metin + pano + link Drive bicimindeki setle bayt bayt ayni", esit == 546 and len(tam) == 546)
            mz = Counter((x["platform"], x["tur"]) for x in tam if MUZIK_SATIRI in x["metin"])
            bek = ({("instagram", "reel"): 78, ("facebook", "reel"): 78, ("threads", "video"): 78, ("youtube", "short"): 78} if m == "hepsi"
                   else {("youtube", "short"): 78} if m == "youtube" else {})
            kontrol(f"plan78 78 muzik_atif={m}: muzik satiri yalniz beklenen video satirlarinda, karuselde hic yok", mz == Counter(bek))
            if m != "hepsi":
                ICAYAR.write_text(json.dumps({**GERCEK_ICERIK, "kapilar": "acik", "muzik_atif": "hepsi"}))
                h, _ = plan78.kapilar(tam, 1, "78")
                kontrol(f"FAIL plan78 78: muzik_atif={m} plani, ayar hepsi iken kapida FAIL", any("onayli setle ayni degil" in e for e in h)
                        and any("muzik satiri ayarla" in e for e in h))
        for bozuk_deger in ("", "evet", None, "Hepsi"):
            ayar_ = {**GERCEK_ICERIK, "kapilar": "acik", "muzik_atif": bozuk_deger}
            if bozuk_deger is None:
                ayar_.pop("muzik_atif")
            ICAYAR.write_text(json.dumps(ayar_))
            out = TMP / "plan78m.csv"
            with contextlib.redirect_stdout(io.StringIO()) as o:
                rc = plan78.main(["--baslangic", "2026-12-17", "--cikti", str(out), "--ilk-no", "101", "--mevcut-en-buyuk", "2", "--duzen", "78"])
            kontrol(f"FAIL plan78 78: muzik_atif {bozuk_deger!r} -> DUR (sessiz varsayilan yok)", rc == 2 and "muzik_atif" in o.getvalue())
        icerik_kapilari(True)
        tam = plan78.plan(date(2026, 12, 17), 1, 101, duzen="78")
        kontrol("plan78 78: temel plan kapida PASS (hepsi)", plan78.kapilar(tam, 1, "78")[0] == [])

        def bozuk_plan(platform, tur, f):
            rows = [dict(x) for x in tam]
            x = next(y for y in rows if y["_cift"] == "CANCER_LEO" and y["platform"] == platform and y["tur"] == tur)
            f(x)
            return rows

        def _m(eski_, yeni_):
            def f(x):
                assert eski_ in x["metin"], eski_
                x["metin"] = x["metin"].replace(eski_, yeni_, 1)
            return f
        ai = GERCEK_ICERIK["ai_cumlesi_kaldirildi"]
        vakalar = [
            ("IG karusel tek harf degisti", ("instagram", "karusel", _m("Swipe", "swipe")), "metin onayli setle ayni degil"),
            ("IG 6 hashtag", ("instagram", "karusel", _m("#couplegift", "#couplegift #extra")), "hashtag kurali (instagram <= 5"),
            ("IG link in bio silindi", ("instagram", "reel", _m("link in bio", "on Etsy")), "Instagram metninde 'link in bio' yok"),
            ("IG metninde adres", ("instagram", "karusel", _m("link in bio.", "link in bio. https://astroloveart.etsy.com")), "metinde adres var"),
            ("FB 4 hashtag", ("facebook", "karusel", _m("#personalizedgift", "#personalizedgift #extra")), "facebook hashtag kurali"),
            ("FB hashtag govdede", ("facebook", "karusel", _m("A personal gift", "A #personal gift")), "facebook hashtag kurali"),
            ("FB onayli Etsy arama cumlesi yok", ("facebook", "karusel", _m("Make it yours: search AstroLoveArt on Etsy.", "Make it yours.")),
             "Facebook metninde onayli Etsy arama cumlesi yok"),
            ("FB reel arama cumlesi yok", ("facebook", "reel", _m("Find it on Etsy: search AstroLoveArt.", "Find it on Etsy.")),
             "Facebook metninde onayli Etsy arama cumlesi yok"),
            ("FB 'link in bio'", ("facebook", "karusel", _m("Make it yours:", "Link in bio. Make it yours:")), "'link in bio' yalniz Instagram'da"),
            ("Threads hashtag", ("threads", "karusel", _m("as one?", "as one? #zodiac")), "threads metninde hashtag"),
            ("Threads link yok", ("threads", "karusel", _m(" https://", " ")), "Threads metninde yalniz ilan linki"),
            ("YT 4 hashtag", ("youtube", "short", _m("#zodiacart", "#zodiacart #extra")), "hashtag kurali (youtube <= 3"),
            ("YT onayli Etsy arama cumlesi yok", ("youtube", "short", _m("Make it yours: search AstroLoveArt on Etsy.", "Make it yours.")),
             "YouTube metninde onayli Etsy arama cumlesi yok"),
            ("YT baslik kalibi degisti", ("youtube", "short", _m("Compatibility Art, Two", "Compatibility Art: Two")), "YouTube basligi onayli kalip degil"),
            ("karusel metnine muzik satiri", ("instagram", "karusel", _m("link in bio.", "link in bio.\n\n" + MUZIK_SATIRI)), "muzik satiri ayarla"),
            ("reel muzik satiri silindi", ("instagram", "reel", _m("\n\n" + MUZIK_SATIRI, "")), "muzik satiri ayarla"),
            ("YT muzik satiri silindi", ("youtube", "short", _m("\n" + MUZIK_SATIRI, "")), "muzik satiri ayarla"),
            ("AI cumlesi eklendi", ("facebook", "reel", _m("Find it on Etsy", ai + " Find it on Etsy")), "K3 metinde AI"),
            ("uzun tire", ("instagram", "karusel", _m("Cancer and Leo, as one?", "Cancer and Leo — as one?")), "uzun/orta tire"),
            ("Threads pano degisti", ("threads", "video", lambda x: x.update(pano="Zodiac")), "pano onayli setle ayni degil"),
            ("YT etiket degisti", ("youtube", "short", lambda x: x.update(pano=x["pano"] + ",extra")), "pano onayli setle ayni degil"),
        ]
        for ad, (p_, t_, f), desen in vakalar:
            h, _ = plan78.kapilar(bozuk_plan(p_, t_, f), 1, "78")
            kontrol(f"FAIL plan78 78 metin: {ad} -> kapi FAIL ({desen})", any(desen in e for e in h))
        # eski kurallar eski duzende aynen: 78 setinin FB/YT/IG metni eski kapida FAIL (gevsetme yalniz --duzen 78)
        h, _ = plan78.kapilar(tam, 1, "eski")
        kontrol("FAIL eski duzen kapisi: 78 setinin FB hashtag / ilk yorum, YT kanal cumlesi, burc hashtag kurallari aynen",
                any("facebook metninde hashtag" in e for e in h) and any("ilk yorum cumlesiyle bitmiyor" in e for e in h)
                and any("YouTube kanal sayfasi cumlesi yok" in e for e in h) and any("burc adlari" in e for e in h)
                and any("4'ten az farkli kalip" in e for e in h))
        # mutasyon: kapi78_set cagrisi silinirse tek harf degisikligi yakalanmaz
        import importlib.util
        kaynak = Path(plan78.__file__).read_text(encoding="utf-8")
        for ad, eski_k, yeni_k, vaka in (("kapi78_set cagrisi silindi", "h += kapi78_set(satirlar)", "pass", 0),
                                          ("FB CTA kontrolu silindi", "if not any(c in t for c in FB78_CTA):", "if False:", 6),
                                          ("FB hashtag siniri silindi", "if len(etk) > FB78_HASHTAG or", "if False and", 4)):
            if kaynak.count(eski_k) != 1:
                kontrol(f"mutasyon metin78: {ad} (kaynakta bulunamadi)", False)
                continue
            mm = importlib.util.module_from_spec(importlib.util.spec_from_loader("plan78_mutms", loader=None))
            mm.__file__ = plan78.__file__
            exec(compile(kaynak.replace(eski_k, yeni_k), plan78.__file__, "exec"), mm.__dict__)
            ad_v, (p_, t_, f), desen = vakalar[vaka]
            h, _ = mm.kapilar(bozuk_plan(p_, t_, f), 1, "78")
            kontrol(f"mutasyon metin78: {ad} -> '{ad_v}' artik yakalanmaz (test FAIL verirdi)", not any(desen in e for e in h))
    finally:
        video_kaynak.AYAR = eski_v
        icerik_kapilari(False)


def senaryo_koruma78():
    """16 Ara koruma PR'i: (1) K8 onay + yayin aninda 78 plan satiri onayli setle bayt bayt, (2) plan78 --duzen 78 set sha256
    DRIVE_SHA256 degilse DUR (yazim yok), (3) runner + ffmpeg sabit, surum kapisi, (4) AI_METIN_RX tek basina 'ai' + #aiart."""
    import plan78
    import metin_seti
    import video_kaynak
    import icerik
    import k7_olc
    import yaml
    eski_v = video_kaynak.AYAR
    gercek_v = TMP / "gercek_v_kor.json"
    gercek_v.write_text((KOK.parents[2] / "config/sosyal_video_kaynak.json").read_text())
    eski_def = (metin_seti.oku.__defaults__, metin_seti.tam_set.__defaults__, metin_seti.DOSYA, metin_seti.DRIVE_SHA256)
    try:
        icerik_kapilari(True)
        video_kaynak.AYAR = gercek_v
        # --- (1) satir_kapi78: plan78 --duzen 78'in 546 satiri (takvime yapistirilacak bicim, _cift yok) hepsi PASS
        out = TMP / "plan78_kor.csv"
        arg = ["--baslangic", "2026-12-17", "--cikti", str(out), "--ilk-no", "1001", "--mevcut-en-buyuk", "1000", "--duzen", "78"]
        with contextlib.redirect_stdout(io.StringIO()) as o:
            rc = plan78.main(arg)
        r = list(csv.DictReader(open(out, encoding="utf-8"))) if out.exists() else []
        sonuc = [plan78.satir_kapi78(x) for x in r]
        kontrol("K8 satir_kapi78: plan78 78'in 546 takvim satiri 78 plan satiri olarak taninir ve onayli setle ayni (0 hata)",
                rc == 0 and len(r) == 546 and all(s_ == [] for s_ in sonuc))
        ornek = {(x["platform"], x["tur"]): x for x in r if x["not"].startswith("PLAN78 CANCER_LEO ")}
        kontrol("K8 satir_kapi78: not sonuna ek (UYARILDI) taninmayi bozmaz",
                plan78.satir_kapi78({**ornek[("instagram", "karusel")], "not": ornek[("instagram", "karusel")]["not"] + " UYARILDI"}) == [])
        kontrol("K8 satir_kapi78: PLAN78 notsuz, linki poster78 disi satir (eski test satiri) etkilenmez (None)",
                plan78.satir_kapi78({**ornek[("instagram", "karusel")], "not": "", "metin": "Hello stars",
                                     "link": "https://astroloveart.etsy.com/listing/1"}) is None
                and plan78.satir_kapi78({**ornek[("instagram", "karusel")], "not": "", "tur": "gorsel",
                                         "link": "https://astroloveart.etsy.com/listing/1"}) is None
                and plan78.satir_kapi78({"platform": "tiktok", "tur": "video", "not": "", "metin": "x", "link": ""}) is None)
        # D1 (16 Ara): poster78 linkli HER satir (platform/tur ne olursa olsun) gecerli PLAN78 notu ister
        d1 = {("instagram", "gorsel"): ornek[("instagram", "karusel")], ("facebook", "gorsel"): ornek[("facebook", "karusel")],
              ("threads", "metin"): ornek[("threads", "karusel")], ("tiktok", "video"): ornek[("instagram", "reel")],
              ("pinterest", "pin"): ornek[("instagram", "reel")], ("youtube", "video"): ornek[("youtube", "short")]}
        h_notsuz = {k_: plan78.satir_kapi78({**v_, "platform": k_[0], "tur": k_[1], "not": ""}) or [] for k_, v_ in d1.items()}
        kontrol("FAIL K8 D1: poster78 linkli, plan turu DISI satir (IG/FB gorsel, Threads metin, TikTok, Pinterest, YT video) notsuz -> hata",
                all(any("notu yok" in e and "plan turlerinden degil" in e for e in h_) for h_ in h_notsuz.values()))
        h_bicim = plan78.satir_kapi78({**ornek[("instagram", "karusel")], "tur": "gorsel", "not": "PLAN78 CANCER_LEO poster"}) or []
        h_notlu = {k_: plan78.satir_kapi78({**v_, "platform": k_[0], "tur": k_[1]}) or [] for k_, v_ in d1.items()}
        kontrol("FAIL K8 D1: poster78 linkli plan disi satir bicim disi notla da, gecerli PLAN78 notuyla da hata (plan turu degil)",
                any("notu yok" in e for e in h_bicim)
                and all(any("plan turlerinden degil" in e for e in h_) for h_ in h_notlu.values()))
        kontrol("K8 D1: poster78 linkli plan turu satiri gecerli PLAN78 notuyla gecer (7 tur, 0 hata)",
                all(plan78.satir_kapi78(v_) == [] for v_ in ornek.values()) and len(ornek) == 7)
        h0 = plan78.satir_kapi78({**ornek[("instagram", "karusel")], "not": ""}) or []
        h1 = plan78.satir_kapi78({**ornek[("youtube", "short")], "not": "PLAN78 CANCER_LEO poster"}) or []
        kontrol("FAIL K8 fail closed: not silinmis / bicim disi ama link poster78 + plan turu -> hata (kapi atlanamaz)",
                any("notu yok" in e for e in h0) and any("notu yok" in e for e in h1))
        kontrol("K8 satir_kapi78: not buyuk/kucuk harf fark etmez ('plan78 cancer_leo k')",
                plan78.satir_kapi78({**ornek[("instagram", "karusel")], "not": "plan78 cancer_leo k"}) == [])
        bozuk = (("IG karusel metni tek harf", ("instagram", "karusel"), lambda x: x.update(metin=x["metin"].replace("Cancer", "Cancar", 1)), "metin onayli setle ayni degil"),
                 ("FB reel muzik satiri silindi", ("facebook", "reel"), lambda x: x.update(metin=x["metin"].replace("\n\n" + MUZIK_SATIRI, "")), "metin onayli setle ayni degil"),
                 ("Threads pano", ("threads", "video"), lambda x: x.update(pano="Zodiac"), "pano onayli setle ayni degil"),
                 ("YT baslik", ("youtube", "short"), lambda x: x.update(metin="X" + x["metin"]), "YouTube basligi onayli kalip degil"),
                 ("link baska ilan", ("instagram", "reel"), lambda x: x.update(link=f"https://astroloveart.etsy.com/listing/{_lid('ARIES_LEO')}"), "poster78 ilani degil"),
                 ("not turu uyusmuyor", ("instagram", "reel"), lambda x: x.update({"not": "PLAN78 CANCER_LEO k"}), "tur reel ile uyusmuyor"),
                 ("cift baska (not)", ("instagram", "karusel"), lambda x: x.update({"not": "PLAN78 ARIES_LEO k"}), "metin onayli setle ayni degil"))
        for ad, k_, f, desen in bozuk:
            x = dict(ornek[k_])
            f(x)
            h = plan78.satir_kapi78(x) or []
            kontrol(f"FAIL K8 satir_kapi78: {ad} -> hata ({desen})", any(desen in e for e in h))
        _KOR["ornek"] = ornek
        bozuk_set = TMP / "SOSYAL_METIN_78_bozuk.csv"
        bozuk_ba = TMP / "SOSYAL_METIN_78_baska_cift.csv"
        with open(metin_seti.DOSYA, encoding="utf-8", newline="") as f_:
            rr = list(csv.DictReader(f_))
        for x in rr:   # yalniz CANCER_LEO Threads metninde tek harf
            if x["cift_anahtari"] == "CANCER_LEO":
                x["threads_metin"] = x["threads_metin"].replace("Cancer", "Cancar", 1)
        with open(bozuk_set, "w", encoding="utf-8", newline="") as f_:
            w_ = csv.DictWriter(f_, fieldnames=metin_seti.KOLONLAR)
            w_.writeheader()
            w_.writerows(rr)
        kontrol("K8 test hazirligi: bozuk set kopyasi gercekten farkli", bozuk_set.read_bytes() != Path(metin_seti.DOSYA).read_bytes())
        # ORTA-3: set DRIVE_SHA256 ile ayni degilse HER 78 satiri hata (baska ciftin metni degisse bile)
        for x in rr:
            x["threads_metin"] = x["threads_metin"].replace("Cancar", "Cancer", 1)
            if x["cift_anahtari"] == "ARIES_LEO":
                x["instagram_karusel"] = x["instagram_karusel"] + " "
        with open(bozuk_ba, "w", encoding="utf-8", newline="") as f_:
            w_ = csv.DictWriter(f_, fieldnames=metin_seti.KOLONLAR)
            w_.writeheader()
            w_.writerows(rr)
        metin_seti.DOSYA = str(bozuk_ba)
        hh = {k_: plan78.satir_kapi78(v_) for k_, v_ in ornek.items()}
        metin_seti.DOSYA = eski_def[2]
        kontrol("FAIL K8 set butunlugu: depodaki set DRIVE_SHA256 degil (ARIES_LEO metni degisti) -> CANCER_LEO'nun 7 satiri da hata",
                len(hh) == 7 and all(v_ and "DRIVE_SHA256" in v_[0] for v_ in hh.values())
                and plan78.satir_kapi78(ornek[("instagram", "karusel")]) == [])
        # --- (2) plan78 --duzen 78: set sha256 DRIVE_SHA256 degilse DUR, hicbir dosya yazilmaz
        for ad, kur in (("set dosyasi tek harf degisti", lambda: (setattr(metin_seti.oku, "__defaults__", (str(bozuk_set),)),
                                                              setattr(metin_seti.tam_set, "__defaults__", (str(bozuk_set),)),
                                                              setattr(metin_seti, "DOSYA", str(bozuk_set)))),
                        ("DRIVE_SHA256 farkli", lambda: setattr(metin_seti, "DRIVE_SHA256", "0" * 64))):
            kur()
            out2 = TMP / f"plan78_dur_{len(ad)}.csv"
            with contextlib.redirect_stdout(io.StringIO()) as o:
                rc = plan78.main(["--baslangic", "2026-12-17", "--cikti", str(out2), "--ilk-no", "1001", "--mevcut-en-buyuk", "1000", "--duzen", "78"])
            yazilan = list(TMP.glob(f"plan78_dur_{len(ad)}*"))
            kontrol(f"FAIL plan78 78 sha256: {ad} -> cikis 2 DUR, hicbir dosya yazilmadi",
                    rc == 2 and o.getvalue().startswith("DUR: onayli metin seti sha256") and "DRIVE_SHA256" in o.getvalue() and not yazilan)
            metin_seti.oku.__defaults__, metin_seti.tam_set.__defaults__, metin_seti.DOSYA, metin_seti.DRIVE_SHA256 = eski_def
        # --- (3) runner imaji + ffmpeg sabit, surum kapisi
        w = KOK.parents[2] / ".github/workflows"
        J = json.loads((KOK.parents[2] / "data/sosyal/olcum/K7_OLCUM.json").read_text())
        isler = {}
        for f in ("sosyal-k7-olcum.yml", "sosyal-yayin.yml"):
            y = yaml.safe_load((w / f).read_text())
            for jn, j in y["jobs"].items():
                isler[f"{f}:{jn}"] = (y.get("env") or {}, j)
        pin = {e.get("FFMPEG_APT") for e, _ in isler.values()}
        kontrol("yml sabit: k7-olcum ve yayin (yayin+onayla) runs-on ubuntu-26.04 (ubuntu-latest yok)",
                len(isler) == 3 and all(j["runs-on"] == "ubuntu-26.04" for _, j in isler.values()))
        kontrol("yml sabit: tek FFMPEG_APT, K7_OLCUM.json surumuyle ayni (epoch haric)",
                len(pin) == 1 and None not in pin and J["ffmpeg"] == "ffmpeg version " + next(iter(pin)).split(":", 1)[-1])
        kontrol("yml sabit: her iste ffmpeg sabit surumle kurulur ('ffmpeg=$FFMPEG_APT'), surumsuz kurulum yok",
                all(any('for p in $FFMPEG_PAKETLER; do P+=("$p=$FFMPEG_APT"); done' in (x.get("run") or "")
                        and 'apt-get install -y -qq "${P[@]}"' in (x.get("run") or "") for x in j["steps"])
                    and not any("install -y -qq ffmpeg " in (x.get("run") or "") for x in j["steps"]) for _, j in isler.values()))
        pk = {(e.get("FFMPEG_PAKETLER") or "") for e, _ in isler.values()}
        kontrol("yml sabit: FFMPEG_PAKETLER (ffmpeg + libav*/libsw*) tek liste ve icerik.FFMPEG_PAKETLER ile ayni",
                len(pk) == 1 and tuple(next(iter(pk)).split()) == icerik.FFMPEG_PAKETLER
                and {"libavutil60", "libavcodec62", "libavformat62", "libavfilter11", "libavdevice62", "libswscale9", "libswresample6"}
                <= set(icerik.FFMPEG_PAKETLER))
        APT = next(iter(pin))
        LIB = "\n".join(["ffmpeg version 8.0.1-3ubuntu2 Copyright (c) 2000-2025 the FFmpeg developers", "  built with gcc 15",
                         "libavutil      60.  8.100 / 60.  8.100", "libavcodec     62. 11.100 / 62. 11.100",
                         "libavformat    62.  3.100 / 62.  3.100", "libavdevice    62.  1.100 / 62.  1.100",
                         "libavfilter    11.  4.100 / 11.  4.100", "libswscale      9.  1.100 /  9.  1.100",
                         "libswresample   6.  1.100 /  6.  1.100"])
        tam = lambda pk_: APT
        kontrol("ffmpeg_kurulum_kapisi: tum paketler FFMPEG_APT + lib satirlari derleme = calisma -> ''",
                icerik.ffmpeg_kurulum_kapisi(APT, LIB, tam) == "")
        for ad, arg, desen in (("libavcodec62 baska surum", (APT, LIB, lambda pk_: "7:8.0.1-3ubuntu2.1" if pk_ == "libavcodec62" else APT), "libavcodec62 7:8.0.1-3ubuntu2.1"),
                               ("libswscale9 kurulu degil", (APT, LIB, lambda pk_: "" if pk_ == "libswscale9" else APT), "libswscale9 yok"),
                               ("lib derleme != calisma", (APT, LIB.replace("62. 11.100 / 62. 11.100", "62. 11.100 / 62. 12.100"), tam), "libavcodec derleme"),
                               ("lib satiri eksik", (APT, "\n".join(x for x in LIB.split("\n") if "libswresample" not in x), tam), "libswresample satiri yok"),
                               ("FFMPEG_APT tanimsiz", ("", LIB, tam), "FFMPEG_APT tanimsiz")):
            kontrol(f"FAIL ffmpeg_kurulum_kapisi: {ad}", desen in icerik.ffmpeg_kurulum_kapisi(*arg))
        kontrol("yml yayin + onayla: ffmpeg surum kapisi (k7_olc.py --surum-kontrol) her iki iste, Calistir/Hazirla adimindan once",
                all((lambda st: any("--surum-kontrol" in (x.get("run") or "") for x in st)
                     and [i for i, x in enumerate(st) if "--surum-kontrol" in (x.get("run") or "")][0]
                     < [i for i, x in enumerate(st) if "calis.py" in (x.get("run") or "")][0])(isler[f"sosyal-yayin.yml:{jn}"][1]["steps"])
                    for jn in ("yayin", "onayla")))
        kontrol("ffmpeg_surum_kapisi: olcumdeki surumle ayni -> ''", icerik.ffmpeg_surum_kapisi({"ffmpeg": icerik.ffmpeg_surum()}) == ""
                if icerik.ffmpeg_surum() else True)
        kontrol("FAIL ffmpeg_surum_kapisi: farkli surum / kayit yok -> hata",
                "!= K7_OLCUM.json" in icerik.ffmpeg_surum_kapisi({"ffmpeg": "ffmpeg version 6.1.1-3ubuntu5"})
                and "kayitli degil" in icerik.ffmpeg_surum_kapisi({}))
        eski_ff, eski_kk = dict(icerik._FFMPEG), icerik.ffmpeg_kurulum_kapisi
        icerik.ffmpeg_kurulum_kapisi = lambda apt, *a, **k: ""   # dpkg yok (test); kurulum kapisi yukarida ayrica
        try:
            icerik._FFMPEG["s"] = J["ffmpeg"]
            with contextlib.redirect_stdout(io.StringIO()) as o1:
                r1 = k7_olc.main(["--surum-kontrol"])
            icerik._FFMPEG["s"] = "ffmpeg version 9.0.2-6ubuntu2"
            with contextlib.redirect_stdout(io.StringIO()) as o2:
                r2 = k7_olc.main(["--surum-kontrol"])
            icerik.ffmpeg_kurulum_kapisi = lambda apt, *a, **k: "ffmpeg kurulumu sabit derleme degil: libavcodec62 yok"
            icerik._FFMPEG["s"] = J["ffmpeg"]
            with contextlib.redirect_stdout(io.StringIO()) as o3:
                r3 = k7_olc.main(["--surum-kontrol"])
        finally:
            icerik._FFMPEG.clear()
            icerik._FFMPEG.update(eski_ff)
            icerik.ffmpeg_kurulum_kapisi = eski_kk
        kontrol("k7_olc --surum-kontrol: depodaki K7_OLCUM.json surumunde cikis 0, farkli surumde cikis 1 + ::error::",
                r1 == 0 and r2 == 1 and "::error::" in o2.getvalue() and "9.0.2" in o2.getvalue())
        kontrol("FAIL k7_olc --surum-kontrol: surum ayni ama kurulum kapisi FAIL (lib paketi) -> cikis 1", r3 == 1 and "libavcodec62" in o3.getvalue())
        # --- (5) SOSYAL_TAKVIM_ID sir (secret): job env basliginda degisken degeri acik yaziliyordu (add-mask o adimi koruyamaz)
        tk_ = {}
        for f in sorted(w.glob("*.yml")):
            metin_ = f.read_text(encoding="utf-8")
            kontrol(f"yml {f.name}: vars.SOSYAL_TAKVIM_ID kullanilmaz (yalniz secrets)", "vars.SOSYAL_TAKVIM_ID" not in metin_) if "SOSYAL_TAKVIM_ID" in metin_ else None
            y = yaml.safe_load(metin_)
            for jn, j in (y.get("jobs") or {}).items():
                for kapsam in ((y.get("env") or {}), (j.get("env") or {}), *[(x.get("env") or {}) for x in j.get("steps") or []]):
                    if "SOSYAL_TAKVIM_ID" in kapsam:
                        tk_[f"{f.name}:{jn}"] = str(kapsam["SOSYAL_TAKVIM_ID"])
        kontrol("yml sir: SOSYAL_TAKVIM_ID yayin, onayla, olcum-kendi, takvim-yaz islerinde ${{ secrets.SOSYAL_TAKVIM_ID }}",
                {"sosyal-yayin.yml:yayin", "sosyal-yayin.yml:onayla", "sosyal-olcum-kendi.yml:olcum", "sosyal-takvim-yaz.yml:yaz"} <= set(tk_)
                and all(v_.strip() == "${{ secrets.SOSYAL_TAKVIM_ID }}" for v_ in tk_.values()))
        # --- (4) AI_METIN_RX
        var = ("Made with ai.", "AI art", "ai-generated", "#aiart", "#AIArt #zodiac", "#aiartwork", "#ai", "#AIgenerated", "an Ai symbol",
               "(AI)", "made by A.I.", "a.i. art", "A. I.", "Yapay zeka ile", "yapay zek\u00e2", "YAPAY ZEKA", "Midjourney render", "ChatGPT",
               "chat gpt",
               # D2 (16 Ara): Turkce ekli bicimler, YZ ile, DALL-E, Stable Diffusion
               "yapay zekayla", "yapay zekâyla", "yapay zekadan", "yapay zekanın", "YAPAY ZEKAYLA", "yapay zeka'yla",
               "yapay zekâ’dan", "Yapay Zekaya", "YZ ile", "YZ destekli", "YZ yardımıyla", "YZ tarafından",
               "DALL-E", "DALL·E 3", "dalle", "Dall E", "DALL-E 2 art", "Stable Diffusion", "stable-diffusion", "StableDiffusion",
               "Ai Weiwei and AI art",
               # ek (16 Ara, inceleme): buyuk harf YZ bicimleri, yapay[\s-]*zek, #yapayzeka
               "YZ İLE", "YZ DESTEKLİ", "YZ YARDIMIYLA", "YZ TARAFINDAN", "YZ ILE", "YZ DESTEKLI", "YZ İle",
               "yapayzeka", "yapay-zeka", "yapay  zekâ", "YAPAY ZEKA", "YAPAY-ZEKÂ", "Yapay\tZeka", "yapay zekâ",
               "#yapayzeka", "#yapayzekâ", "#YapayZeka", "#YAPAYZEKA", "#yapayzekasanat",
               # ek 2: kesme ekli YZ, cumle basi Yz
               "YZ'yle", "YZ’yla", "YZ'den", "YZ'dan", "YZ'nin", "YZ'nın", "YZ'de", "YZ'da", "YZ'ye", "YZ'ya",
               "Yz ile", "Yz destekli", "Yz'yle", "Bu görsel YZ'yle yapıldı")
        yok = ("said", "gain", "Aiden", "maintain", "Thai", "aisle", "fair", "Taiwan", "naive", "#zodiacart", "Kai", "AIR", "Hawaii",
               "Mumbai", "bonsai", "Dubai", "#thaiart", "#samuraiart", "#haiku", "Maia.", "I.A.",
               # D2: sanatci Ai Weiwei, tek basina / kucuk harf YZ, Dallas, diffusion tek basina
               "Ai Weiwei", "AI WEIWEI", "Ai-Weiwei", "ai wei wei", "Ai Weiwei's sunflower seeds", "YZ", "yz ile", "XYZ ile", "Dallas",
               "dally", "light diffusion", "stable base", "yz destekli", "yz yardımıyla", "XYZ İLE",
               "yapay çiçek", "#yapaycicek", "XYZ'den", "AYZ'ye", "yz'yle", "yz'den", "Yz", "YZ'ler")
        kacan = [t for t in var if not icerik.AI_METIN_RX.search(t)]
        yanlis = [t for t in yok if icerik.AI_METIN_RX.search(t)]
        kontrol(f"K3 AI_METIN_RX: ai, #ai*, A.I., yapay zeka/zek\u00e2 (+ ekli bicimler), YZ ile, Midjourney, ChatGPT, DALL-E, Stable Diffusion yakalanir (kacan {kacan})", not kacan)
        kontrol(f"K3 AI_METIN_RX: said, gain, Aiden, Thai, Hawaii, Mumbai, bonsai, Dubai, Kai, naive, #thaiart, #samuraiart, #haiku, Maia., I.A., Ai Weiwei, YZ, Dallas yakalanmaz (yanlis {yanlis})",
                not yanlis)
        hepsi_ = list(csv.DictReader(io.StringIO(metin_seti.tam_set("hepsi").decode("utf-8"), newline="")))
        kontrol("K3 AI_METIN_RX: onayli setin tum metinleri (78 x 16 sutun) ve plan78 546 satir (metin+alt+pano) temiz",
                len(hepsi_) == 78 and not any(icerik.AI_METIN_RX.search(v) for x in hepsi_ for v in x.values())
                and not any(icerik.AI_METIN_RX.search(icerik.metin_alanlari(x)) for x in r) and len(r) == 546)
    finally:
        metin_seti.oku.__defaults__, metin_seti.tam_set.__defaults__, metin_seti.DOSYA, metin_seti.DRIVE_SHA256 = eski_def
        video_kaynak.AYAR = eski_v
        icerik_kapilari(False)



_KOR = {}


def senaryo_koruma78_calis():
    """K8 calis.py yayin + onayla (sahte platform; ornek satirlar senaryo_koruma78'in plan78 ciktisindan)."""
    import metin_seti
    ornek = _KOR["ornek"]
    eski_dosya = metin_seti.DOSYA
    icerik_kapilari(True)
    try:
        # calis yayin + onayla (sahte platform): onayli setle ayni 78 satiri gecer, farkli olan reddedilir
        th = ornek[("threads", "karusel")]
        def s78(no, **deg):
            return satir78(no, "threads", "karusel", **{"metin": th["metin"], "pano": th["pano"], "not": th["not"], **deg})
        sifirla78()
        acik()
        otr = Oturum([s78(60), s78(61, metin=th["metin"].replace("Cancer", "Cancar", 1)), satir78(62, "threads", "karusel", **{"not": ""})])
        rc, out_ = kos(otr, "yayin")
        posts = [c for c in otr.cagri if c[0] == "POST" and c[1].endswith("/threads")]
        kontrol("K8 yayin: onayli setle ayni 78 satiri TAMAM", satir_al(otr, 60)["DURUM"].startswith("TAMAM"))
        kontrol("FAIL K8 yayin fail closed: PLAN78 notu silinmis (link poster78, plan turu) -> GECERSIZ, yayin yok",
                "notu yok" in out_ and satir_al(otr, 62)["DURUM"] == "")
        kontrol("FAIL K8 yayin: onayli (ONAY+OZET gecerli) ama setten farkli 78 satiri -> GECERSIZ K8, yayin yok, DURUM bos",
                rc == 1 and "K8 onayli setten farkli" in out_ and satir_al(otr, 61)["DURUM"] == ""
                and not any("Cancar" in json.dumps(c[3]) for c in posts))
        # onaydan sonra depodaki set degisti (satir ayni) -> yayin aninda red
        bozuk_set = TMP / "SOSYAL_METIN_78_bozuk.csv"
        metin_seti.DOSYA = str(bozuk_set)
        sifirla78()
        otr = Oturum([s78(63)])
        rc, out_ = kos(otr, "yayin")
        kontrol("FAIL K8 yayin: onaydan sonra onayli set dosyasi degisti -> satir yayinlanmaz",
                rc == 1 and "K8" in out_ and satir_al(otr, 63)["DURUM"] == "" and not any(c[0] == "POST" and c[1].endswith("/threads") for c in otr.cagri))
        metin_seti.DOSYA = eski_dosya
        sifirla78()
        os.environ["MEDIA_AGAC_BAYT"] = "687000000"
        otr = Oturum([s78(64, onay=False), s78(65, onay=False, pano="Zodiac"), satir78(66, "threads", "karusel", onay=False, **{"not": ""})])
        pl = TMP / "p_kor.json"
        rc, out_ = kos(otr, "onayla", "--satirlar", "64,65,66", "--onay", "SERDAR_20261216", "--medya-kok", str(TMP / "m_kor"),
                       "--asama", "hazirla", "--plan", str(pl))
        p_ = json.loads(pl.read_text())["satirlar"] if pl.exists() else {}
        kontrol("K8 onayla hazirla: setle ayni 78 satiri hazir", "64" in p_)
        kontrol("FAIL K8 onayla fail closed: PLAN78 notu silinmis 78 satiri -> ONAYLANMADI", "66" not in p_ and "notu yok" in out_)
        kontrol("FAIL K8 onayla hazirla: pano setten farkli -> ONAYLANMADI (plana girmez, ONAY yazilmaz)",
                rc == 1 and "65" not in p_ and "K8 onayli setten farkli" in out_ and "pano onayli setle ayni degil" in out_)
        rc, out_ = kos(otr, "onayla", "--satirlar", "64,65,66", "--onay", "SERDAR_20261216", "--asama", "yaz", "--plan", str(pl))
        kontrol("K8 onayla yaz: yalniz gecen satirlara ONAY", satir_al(otr, 64)["ONAY"] == "SERDAR_20261216" and satir_al(otr, 65)["ONAY"] == "")
        os.environ["MEDIA_AGAC_BAYT"] = ""
        # PLAN78 notsuz + poster78 linksiz eski test satiri (icerik kapilari kapali, eski sistem davranisi) etkilenmez
        icerik_kapilari(False)
        sifirla()
        acik()
        otr = Oturum([satir(69, "instagram", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4")])
        kos(otr, "yayin")
        kontrol("K8: poster78 linksiz, notsuz eski test satiri etkilenmez (TAMAM)", satir_al(otr, 69)["DURUM"].startswith("TAMAM"))
        # D1 (16 Ara): poster78 linkli, plan turu DISI (facebook/gorsel), notsuz satir -> yayin GECERSIZ, onayla ONAYLANMADI;
        # ayni satir poster78 disi linkle etkilenmez (kapilar kapali: yalniz K8 farki olculur)
        p78 = _lid_url("CANCER_LEO")
        sifirla()
        acik()
        genel(80, 1, ".jpg", JPG_A)
        otr = Oturum([satir(80, "facebook", "gorsel", "SOSYAL/a.jpg", link=p78), satir(81, "facebook", "gorsel", "SOSYAL/a.jpg",
                                                                                     link="https://astroloveart.etsy.com/listing/1")])
        rc, out_ = kos(otr, "yayin")
        ph = [c for c in otr.cagri if c[0] == "POST" and c[1].endswith("/photos")]
        kontrol("FAIL K8 D1 yayin: poster78 linkli facebook/gorsel notsuz -> GECERSIZ (notu yok), yayin yok, DURUM bos",
                rc == 1 and "notu yok" in out_ and "plan turlerinden degil" in out_ and satir_al(otr, 80)["DURUM"] == "" and len(ph) == 1)
        kontrol("K8 D1 yayin: ayni satir poster78 disi linkle etkilenmez (TAMAM)", satir_al(otr, 81)["DURUM"].startswith("TAMAM"))
        sifirla()
        otr = Oturum([satir(82, "facebook", "gorsel", "SOSYAL/a.jpg", link=p78, onay=False),
                      satir(83, "facebook", "gorsel", "SOSYAL/a.jpg", link="https://astroloveart.etsy.com/listing/1", onay=False)])
        pl = TMP / "p_d1.json"
        rc, out_ = kos(otr, "onayla", "--satirlar", "82,83", "--onay", "SERDAR_20261216", "--medya-kok", str(TMP / "m_d1"),
                       "--asama", "hazirla", "--plan", str(pl))
        p_ = json.loads(pl.read_text())["satirlar"] if pl.exists() else {}
        kontrol("FAIL K8 D1 onayla: poster78 linkli facebook/gorsel notsuz -> ONAYLANMADI (plana girmez)",
                rc == 1 and "82" not in p_ and "notu yok" in out_)
        kontrol("K8 D1 onayla: ayni satir poster78 disi linkle hazirlanir", "83" in p_)
        icerik_kapilari(True)
        # ORTA-2: yayin HATA'sinda not ezilmez (PLAN78 izi korunur -> sonraki yeniden onayda K8 yine calisir)
        sifirla78()
        otr = Oturum([satir78(68, "instagram", "reel")])
        otr.publish_500 = True
        kos(otr, "yayin")
        d68 = satir_al(otr, 68)
        kontrol("K8 _hata_yaz: HATA notu PLAN78 izinin SONUNA eklenir (PLAN78 CANCER_LEO v ... BELIRSIZ)",
                d68["DURUM"].startswith("HATA") and d68["not"].startswith("PLAN78 CANCER_LEO v ") and "BELIRSIZ" in d68["not"])
        # mutasyon: calis K8 cagrisi etkisizse farkli satir yayinlanir (test bunu yakalar)
        gercek = calis.set78_hatasi
        calis.set78_hatasi = lambda s: ""
        sifirla78()
        otr = Oturum([s78(67, metin=th["metin"].replace("Cancer", "Cancar", 1))])
        kos(otr, "yayin")
        calis.set78_hatasi = gercek
        kontrol("mutasyon K8: kapi etkisizse farkli 78 satiri yayinlanirdi (yukaridaki FAIL testi bunu yakalar)",
                satir_al(otr, 67)["DURUM"].startswith("TAMAM"))
    finally:
        metin_seti.DOSYA = eski_dosya
        os.environ["MEDIA_AGAC_BAYT"] = ""
        icerik_kapilari(False)


def mutasyon():
    """Onay kapisi bozulunca (ONAY_RX her seyi kabul) 'onaysiz yayinlanmadi' kontrolu FAIL vermeli."""
    import re
    eski = secim.ONAY_RX
    secim.ONAY_RX = re.compile(r".*")
    sifirla()
    acik()
    otr = Oturum([satir(7, "instagram", "reel", "SOSYAL/cancer-and-libra-pin-video.mp4", onay=False)])
    genel(7, 1, ".mp4", b"REEL")
    otr.satirlar[0][otr.baslik.index("ONAY_OZET")] = secim.ozet(satir_al(otr, 7), [hashlib.md5(b"REEL").hexdigest()])
    kos(otr, "yayin")
    secim.ONAY_RX = eski
    yakalandi = satir_al(otr, 7)["DURUM"] != ""
    kontrol("mutasyon: bozuk onay kapisi test tarafindan yakalanir", yakalandi)


def senaryo_ilk_yorum():
    """Tek seferlik ilk yorum modu (Serdar 17 Ara, KARARLAR_20261217_26) + FB izin kapsami pages_manage_engagement."""
    sifirla()
    L = "https://astroloveart.etsy.com/listing/1"

    def fb(no, durum="TAMAM 2026-12-17T18:12+0300", sonuc="9001_77", notu="PLAN78 X k UYARI ilk yorum yazilamadi: HTTP 403 (#200) x", platform="facebook", link=L):
        d = satir(no, platform, "gorsel", link=link, onay=False, durum=durum)
        d.update(sonuc_no=sonuc, **{"not": notu})
        return d
    otr = Oturum([fb(60), fb(61, notu="PLAN78 X k"), fb(62, durum=""), fb(63, platform="threads"),
                  fb(64, notu="UYARI ilk yorum x ILK_YORUM_TAMAM CMT0"), fb(65, link="")])
    rc, out = kos(otr, "ilk_yorum", "--satirlar", "60", "--kuru")
    kontrol("ilk_yorum kuru: yorum istegi yok, takvim degismez", rc == 0 and not any(c[1].endswith("/comments") for c in otr.cagri)
            and "ILK_YORUM_TAMAM" not in satir_al(otr, 60)["not"])
    rc, out = kos(otr, "ilk_yorum", "--satirlar", "60")
    yrm = [c for c in otr.cagri if c[1].endswith("/comments")]
    kontrol("ilk_yorum: link gonderi no uzerine tek yorum, nota iz", rc == 0 and len(yrm) == 1 and "/9001_77/comments" in yrm[0][1]
            and yrm[0][3]["message"] == L and satir_al(otr, 60)["not"].endswith("ILK_YORUM_TAMAM CMT1")
            and satir_al(otr, 60)["DURUM"].startswith("TAMAM"))
    rc, out = kos(otr, "ilk_yorum", "--satirlar", "60")
    kontrol("FAIL ilk_yorum ikinci kez: tekrar yorum yok", rc == 1 and len([c for c in otr.cagri if c[1].endswith("/comments")]) == 1)
    for no, ad in ((61, "uyari yok"), (62, "DURUM bos"), (63, "threads"), (64, "zaten yazilmis"), (65, "link bos"), (99, "takvimde yok")):
        n0 = len([c for c in otr.cagri if c[1].endswith("/comments")])
        rc, out = kos(otr, "ilk_yorum", "--satirlar", str(no))
        kontrol(f"FAIL ilk_yorum {ad}: yorum yok, cikis 1", rc == 1 and len([c for c in otr.cagri if c[1].endswith("/comments")]) == n0)
    for no, notu, ad in ((67, "PLAN78 X k UYARI ilk yorum yazilamadi: HTTP 500 sunucu", "izin hatasi yok (500)"),
                         (68, "PLAN78 X k UYARI ilk yorum yazilamadi: zaman asimi", "izin hatasi yok (zaman asimi)")):
        o = Oturum([fb(no, notu=notu)])
        rc, out = kos(o, "ilk_yorum", "--satirlar", str(no))
        kontrol(f"FAIL ilk_yorum {ad}: yorum yok, cikis 1", rc == 1 and not any(c[1].endswith("/comments") for c in o.cagri))
    o = Oturum([fb(69, notu="PLAN78 X k UYARI ilk yorum yazilamadi: (#200) izin")])
    rc, out = kos(o, "ilk_yorum", "--satirlar", "69")
    kontrol("ilk_yorum: yalniz (#200) yazan not da gecer", rc == 0 and satir_al(o, 69)["not"].endswith("ILK_YORUM_TAMAM CMT1"))
    from kanal import facebook as FBK
    o = Oturum([fb(70)])
    asil = FBK.yorum_yaz

    def araya_giren(*a, **k):   # yorum sirasinda baska kosu notu degistirir
        o.satirlar[0][o.baslik.index("not")] = "YENI NOT"
        return asil(*a, **k)
    FBK.yorum_yaz = araya_giren
    try:
        rc, out = kos(o, "ilk_yorum", "--satirlar", "70")
    finally:
        FBK.yorum_yaz = asil
    kontrol("ilk_yorum: not yazimindan once tazelenir (arada degisen not korunur)", rc == 0 and satir_al(o, 70)["not"] == "YENI NOT ILK_YORUM_TAMAM CMT1")
    otr2 = Oturum([fb(66)])
    otr2.yorum_hata = True
    rc, out = kos(otr2, "ilk_yorum", "--satirlar", "66")
    kontrol("FAIL ilk_yorum API hatasi: cikis 1, not degismez, sir yok", rc == 1 and "ILK_YORUM_TAMAM" not in satir_al(otr2, 66)["not"]
            and sizinti_yok(out))
    rc, out = kos(otr2, "ilk_yorum", "--satirlar", "x")
    kontrol("FAIL ilk_yorum satirlar sayi degil: DUR", rc == 2)
    os.environ["FB_CONFIG_ID"] = ""
    with contextlib.redirect_stdout(io.StringIO()):
        izin.main(["link", "facebook"])
    lk = (DRIVE / "ASTROLOVE/TEMP/SOSYAL_IZIN_LINK_FACEBOOK.txt").read_text()
    kontrol("FB link: scope pages_manage_engagement iceriyor (ilk yorum izni)", "pages_manage_engagement" in lk.replace("%2C", ","))
    import yaml
    d = yaml.safe_load((KOK.parents[2] / ".github/workflows/sosyal-yayin.yml").read_text())
    run = d["jobs"]["yayin"]["steps"][-1]["run"]
    kontrol("yml: ilk_yorum secenegi + satirlar bicim kapisi", "ilk_yorum" in d[True]["workflow_dispatch"]["inputs"]["mod"]["options"]
            and "yayin|kontrol|ilk_yorum" in run and '--satirlar "$SATIRLAR"' in run)



def senaryo_yt_tani():
    """yt_tani (17 Ara): yalniz baslangic istegi, PUT yok; varyant sonuclari dogru; ayrinti yalniz reason/location."""
    import icerik
    from ortak import Hata
    import importlib
    YT = importlib.import_module("kanal.youtube")
    istekler = []

    class SahteHttp:
        def iste(self, yontem, url, **kw):
            istekler.append((yontem, url, kw))
            g = kw.get("json_govde") or {}
            if "defaultAudioLanguage" in g.get("snippet", {}):
                h = Hata(f"{yontem} {url}: HTTP 400 Request contains an invalid argument.", kod=400)
                h.ayrinti = "INVALID_REQUEST_METADATA@None"
                raise h

            class R:
                headers = {"Location": "https://upload.example/oturum"}
            return {}, R()

    eski_erisim, eski_ayar = YT.erisim, icerik.ayar
    YT.erisim = lambda http, k: "sahte-token"
    icerik.ayar = lambda d=None: {"yt_kategori": "22"}
    eski_kilit = YT.TANI_KAPALI
    try:
        try:
            YT.tani(SahteHttp(), {}, {"satir_no": "9"}, 1)
            tani_kapali = False
        except Hata as e:
            tani_kapali = "KAPALI" in str(e)
        kontrol("FAIL youtube.tani KAPALI (inceleme 17 Ara): varsayilan kilit acik degil, hicbir istek gonderilmez",
                YT.TANI_KAPALI is True and tani_kapali and not istekler)
        YT.TANI_KAPALI = False   # asagidaki govde/varyant kontrolleri icin yalniz bu testte acilir
        s = {"satir_no": "9", "platform": "youtube", "tur": "short", "metin": "Baslik" + chr(10) + "Aciklama", "pano": "a,b", "gorunurluk": "public"}
        g, _ = YT.govde_kur(s, "22")
        kontrol("yt_tani: yayin govdesinde defaultAudioLanguage yok (duzeltilmis govde)", "defaultAudioLanguage" not in g["snippet"])
        g["snippet"]["defaultAudioLanguage"] = "zxx"   # bilinen FAIL ornegi: eski govde
        YT.govde_kur, eski_kur = (lambda satir_, kat: (g, "snippet,status,paidProductPlacementDetails")), YT.govde_kur
        try:
            out = dict(YT.tani(SahteHttp(), {}, s, 1234))
        finally:
            YT.govde_kur = eski_kur
        kontrol("yt_tani: eski govde (zxx) tam FAIL, yalniz defaultAudioLanguage cikinca PASS",
                out["tam"].startswith("FAIL") and "INVALID_REQUEST_METADATA" in out["tam"] and out["defaultAudioLanguage"] == "PASS"
                and all(v.startswith("FAIL") for k, v in out.items() if k not in ("defaultAudioLanguage",)))
        kontrol("yt_tani: PUT (video baytlari) hic gonderilmez, her istek resumable baslangic",
                istekler and all(y == "POST" and kw["params"]["uploadType"] == "resumable" and "govde" not in kw for y, u, kw in istekler)
                and len(istekler) == len(YT.TANI_VARYANT))
        kontrol("yt_tani: paidProductPlacementDetails varyanti part'tan da cikar",
                any(kw["params"]["part"] == "snippet,status" and "paidProductPlacementDetails" not in kw["json_govde"] for _, _, kw in istekler))
        istekler.clear()
        out = dict(YT.tani(SahteHttp(), {}, s, 1234))
        kontrol("yt_tani: duzeltilmis govdede tum varyantlar PASS", all(v == "PASS" for v in out.values()))

        class Yasak:   # 17 Ara: yt_tani KAPALI; takvim okumasi ya da HTTP istegi olursa test FAIL
            def oku(self):
                raise AssertionError("yt_tani kapaliyken takvim okundu")

            def __getattr__(self, ad):
                raise AssertionError(f"yt_tani kapaliyken istek: {ad}")
        try:
            calis.yt_tani(Yasak(), Yasak(), "9")
            kapali = False
        except calis.Hata as e:
            kapali = "KAPALI" in str(e)
        kontrol("FAIL yt_tani KAPALI (17 Ara yer tutucu videolar): hicbir istek ve takvim okumasi olmadan Hata",
                kapali and calis.YT_TANI_KAPALI is True)
        eski_gt = calis.T.google_token
        calis.T.google_token = lambda *a, **k: (_ for _ in ()).throw(AssertionError("yt_tani kapaliyken Google token istendi"))
        try:
            rc = calis.main(["yt_tani", "--satirlar", "9"], http=Yasak())
            main_ok = rc != 0
        except AssertionError:
            main_ok = False
        finally:
            calis.T.google_token = eski_gt
        kontrol("FAIL yt_tani main yolu (inceleme 17 Ara): Google token / takvim isteginden ONCE durur, cikis 0 degil", main_ok)
    finally:
        YT.erisim, icerik.ayar, YT.TANI_KAPALI = eski_erisim, eski_ayar, eski_kilit

def senaryo_nabiz():
    """nabiz.sh (17 Ara): sahte gh ile; ag yok, sleep 0."""
    import subprocess
    betik = KOK / "nabiz.sh"
    d = Path(tempfile.mkdtemp(dir=TMP))
    (d / "gh").write_text("""#!/usr/bin/env bash
echo "$*" >> "$NABIZ_LOG"
if [ "$1" = variable ]; then
  n=$(cat "$NABIZ_SAY" 2>/dev/null || echo 0); n=$((n+1)); echo $n > "$NABIZ_SAY"
  v=$(sed -n "${n}p" "$NABIZ_DEGER"); [ -n "$v" ] || v=$(tail -1 "$NABIZ_DEGER")
  [ "$v" = HATA ] && exit 1
  echo "$v"; exit 0
fi
if [ "$1" = workflow ] && [ -f "$NABIZ_TETIK_HATA" ]; then exit 1; fi
exit 0
""")
    (d / "gh").chmod(0o755)

    def kos_nabiz(degerler, tur="3", tetik_hata=False, ortam=None):
        for f in ("log", "say", "deger", "th"):
            (d / f).unlink(missing_ok=True)
        (d / "deger").write_text("".join(x + chr(10) for x in degerler))
        if tetik_hata:
            (d / "th").write_text("1")
        env = {**os.environ, "PATH": f"{d}{os.pathsep}{os.environ['PATH']}", "NABIZ_LOG": str(d / "log"), "NABIZ_SAY": str(d / "say"),
               "NABIZ_DEGER": str(d / "deger"), "NABIZ_TETIK_HATA": str(d / "th"), "GH_REPO": "o/r", "OKU_TOKEN": "x",
               "TUR": tur, "ARA_SN": "0", "REF": "main", **(ortam or {})}
        p = subprocess.run(["bash", str(betik)], env=env, capture_output=True, text=True, timeout=60)
        log = (d / "log").read_text().splitlines() if (d / "log").exists() else []
        return p.returncode, p.stdout + p.stderr, log
    yay = lambda log: [x for x in log if x.startswith("workflow run sosyal-yayin.yml")]
    zin = lambda log: [x for x in log if x.startswith("workflow run sosyal-yayin-nabiz.yml")]
    rc, out, log = kos_nabiz(["true"])
    kontrol("nabiz: anahtar acik -> TUR kez yayin (mod=yayin kuru=false) + 1 zincir", rc == 0 and len(yay(log)) == 3 and len(zin(log)) == 1
            and all("-f mod=yayin -f kuru=false" in x and "--ref main" in x for x in yay(log)))
    rc, out, log = kos_nabiz(["false"])
    kontrol("nabiz: anahtar kapali -> tetikleme yok, zincir yok, cikis 0", rc == 0 and not yay(log) and not zin(log))
    rc, out, log = kos_nabiz(["true", "false"])
    kontrol("nabiz: turda anahtar kapanir -> durur, zincir yok", rc == 0 and len(yay(log)) == 1 and not zin(log))
    rc, out, log = kos_nabiz(["true", "true", "true", "false"])
    kontrol("nabiz: son kontrolde kapali -> zincir yok", rc == 0 and len(yay(log)) == 3 and not zin(log))
    rc, out, log = kos_nabiz(["HATA"])
    kontrol("FAIL nabiz: anahtar okunamaz -> cikis 1, tetikleme yok", rc == 1 and not yay(log) and not zin(log))
    rc, out, log = kos_nabiz(["true"], tetik_hata=True)
    kontrol("FAIL nabiz: tetikleme hatasi -> uyari, turlar surer, zincir kurulamaz -> cikis 1", rc == 1 and len(yay(log)) == 3 and "tetiklenemedi" in out)
    rc, out, log = kos_nabiz(["true"], ortam={"OKU_TOKEN": ""})
    kontrol("FAIL nabiz: OKU_TOKEN bos -> cikis 1", rc == 1 and not log)
    rc, out, log = kos_nabiz(["true"], tur="0")
    kontrol("FAIL nabiz: TUR 0 -> cikis 1", rc == 1 and not log)
    import yaml
    y = yaml.safe_load((KOK.parents[2] / ".github/workflows/sosyal-yayin-nabiz.yml").read_text())
    j = y["jobs"]["nabiz"]
    kontrol("yml nabiz: actions write, tek kilit, iptal yok, sure TUR*ARA icinde", y["permissions"].get("actions") == "write"
            and y["concurrency"]["group"] == "sosyal-yayin-nabiz" and y["concurrency"]["cancel-in-progress"] is False
            and j["timeout-minutes"] * 60 > (int(j["steps"][-1]["env"]["TUR"]) - 1) * int(j["steps"][-1]["env"]["ARA_SN"]) + 600)
    s = (KOK.parents[2] / ".github/workflows/sosyal-yayin.yml").read_text()
    kontrol("yml: rclone surum satiri head kullanmaz (pipefail 141)", "rclone version | head" not in s and s.count("rclone version | sed -n 1p") == 2)



def senaryo_platform_kapak():
    """17 Ara: FB reel + YT short'a giden kapak lacivert 9:16, yalniz Merkez onayli sha256 manifestiyle ayniysa (Merkez inceleme #184).
    IG cover_url, takvim kapak sutunu ve ozet degismez. Bilinen FAIL: sha farkli / dosya yok / olcu yanlis -> onayli kapak + uyari;
    manifest ya da ayar yok -> sessizce onayli kapak (uyari yok). TAMAM notuna kapak: lacivert | kapak: onayli (yedek)."""
    import hashlib as H
    import video_kaynak as V
    icerik_kapilari(True)
    eski = VAYAR.read_text()
    taban = json.loads(eski)
    LAC = jpeg(1080, 1920, b"LACIVERT")
    ESKI = KAPAK_JPG + b"CANCER_LEO"
    MAN = TMP / "manifest_916.json"
    MAN.write_text(json.dumps({"cancer-and-leo-lacivert-916.jpg": H.sha256(LAC).hexdigest()}))

    def kos3(ayar, lac):
        VAYAR.write_text(json.dumps(ayar))
        sifirla78()
        if lac is not None:
            drive_koy("SOSYAL/LACIVERT/916/cancer-and-leo-lacivert-916.jpg", lac)
        acik()
        rows = [satir78(n, p_, t_) for n, (p_, t_) in enumerate((("instagram", "reel"), ("facebook", "reel"), ("youtube", "short")), start=70)]
        otr = Oturum(rows)
        rc, out = kos(otr, "yayin")
        kb = getattr(otr, "kapak_bayt", [])
        fb = [b for u, b in kb if u.endswith("/FBV1/thumbnails")]
        yt = [b for u, b in kb if "thumbnails/set" in u]
        reel = [c for c in otr.cagri if c[1].endswith("/media") and c[0] == "POST" and c[3].get("media_type") == "REELS"]
        tamam = all(satir_al(otr, n)["DURUM"].startswith("TAMAM") for n in range(70, 73))
        notlar = [satir_al(otr, n)["not"] for n in range(70, 73)]
        return rc, out, fb, yt, reel, tamam, notlar

    try:
        ayar = {**taban, "platform_kapak_klasor": "SOSYAL/LACIVERT/916", "platform_kapak_kalibi": "{a}-and-{b}-lacivert-916.jpg",
                "platform_kapak_manifest": str(MAN)}
        rc, out, fb, yt, reel, tamam, nt = kos3(ayar, LAC)
        kontrol("platform kapagi: manifestle ayni lacivert FB /thumbnails ve YT thumbnails.set'e gider, 3 satir TAMAM, uyari yok",
                rc == 0 and tamam and fb == [LAC] and yt == [LAC])
        kontrol("platform kapagi: gonderilen sha256 loglanir; FB/YT notu 'kapak: platform' (PLAN78 izi basta), IG notunda kapak yok",
                H.sha256(LAC).hexdigest() in out and nt[1].startswith("PLAN78 CANCER_LEO v") and nt[1].endswith("kapak: platform")
                and nt[2].endswith("kapak: platform") and "kapak:" not in nt[0])
        kontrol("platform kapagi: IG reel cover_url degismez (onayli kapagin genel kopyasi)", reel and reel[0][3].get("cover_url") == genel_url(ESKI, ".jpg"))
        rc, out, fb, yt, reel, tamam, nt = kos3(ayar, jpeg(1080, 1920, b"BASKA"))
        kontrol("FAIL platform kapagi: Drive'daki dosya manifest sha'siyla ayni degil -> onayli kapak + uyari, not 'kapak: onayli (yedek)'",
                rc == 1 and tamam and fb == [ESKI] and yt == [ESKI] and "sha256 onayli manifestle ayni degil" in out
                and nt[1].endswith("kapak: onayli (yedek)"))
        rc, out, fb, yt, reel, tamam, nt = kos3(ayar, None)
        kontrol("FAIL platform kapagi: lacivert dosya yok -> onayli kapak gider, satirlar TAMAM, uyari (cikis 1)",
                rc == 1 and tamam and fb == [ESKI] and yt == [ESKI] and "platform kapagi kullanilamadi" in out)
        rc, out, fb, yt, reel, tamam, nt = kos3(ayar, jpeg(1080, 1350, b"LACIVERT"))
        kontrol("FAIL platform kapagi: lacivert 1080x1920 degil -> onayli kapak gider + uyari", rc == 1 and tamam and fb == [ESKI] and yt == [ESKI])
        rc, out, fb, yt, reel, tamam, nt = kos3({**ayar, "platform_kapak_manifest": str(TMP / "yok.json")}, LAC)
        kontrol("platform kapagi: manifest yok -> sessizce onayli kapak (uyari yok, cikis 0), not 'kapak: onayli (yedek)'",
                rc == 0 and tamam and fb == [ESKI] and yt == [ESKI] and nt[1].endswith("kapak: onayli (yedek)"))
        rc, out, fb, yt, reel, tamam, nt = kos3(taban, LAC)
        kontrol("platform kapagi ayari yok -> onayli kapak, uyarisiz", rc == 0 and tamam and fb == [ESKI] and yt == [ESKI])
        VAYAR.write_text(json.dumps({**ayar, "platform_kapak_kalibi": "lacivert.jpg"}))
        kontrol("FAIL platform kapagi: kalipta {a}/{b} yok -> None", V.platform_kapak_yol("SOSYAL/KAPAK/cancer-and-leo-kapak.jpg") is None)
        kontrol("FAIL platform kapagi: onayli kapak klasoru disi -> None", V.platform_kapak_yol("BASKA/cancer-and-leo-kapak.jpg") is None)
        MAN.write_text(json.dumps({"cancer-and-leo-lacivert-916.jpg": "XYZ"}))
        kontrol("FAIL manifest: sha bicimi bozuk -> None", V.platform_kapak_sha("SOSYAL/LACIVERT/916/cancer-and-leo-lacivert-916.jpg") is None)
        gv = json.loads((KOK.parents[2] / "config/sosyal_video_kaynak.json").read_text())
        VAYAR.write_text(json.dumps(gv))
        kontrol("depodaki ayar: 9:16 platform kapagi = TikTok kapagi (onayli kapak klasoru, ayni dosya) + manifest yolu",
                V.platform_kapak_yol("OFIS/SOSYAL_KAPAK_78_20261216/scorpio-and-taurus-astroloveart-kapak.jpg")
                == "OFIS/SOSYAL_KAPAK_78_20261216/scorpio-and-taurus-astroloveart-kapak.jpg"
                and gv["platform_kapak_klasor"] == gv["kapak_klasor"] and gv["platform_kapak_kalibi"] == gv["kapak_kalibi"]
                and gv.get("platform_kapak_manifest") == "config/sosyal_platform_kapak_916.json"
                and "VIDEO_KAPAK_LACIVERT" not in gv["platform_kapak_klasor"])
        mp = KOK.parents[2] / "config/sosyal_platform_kapak_916.json"
        mj = json.loads(mp.read_text())
        burc = sorted(V.BURCLAR)
        beklenen_ad = {f"{a}-and-{b}-astroloveart-kapak.jpg" for i, a in enumerate(burc) for b in burc[i:]}
        kontrol("depodaki manifest: 78 girdi, her cift bir kez (TikTok kapak adi), 64 hex", len(mj) == 78 and set(mj) == beklenen_ad
                and all(re.fullmatch(r"[0-9a-f]{64}", v) for v in mj.values()) and len(set(mj.values())) == 78)
        y = (KOK.parents[2] / ".github/workflows/video-kapak-lacivert.yml").read_text()
        kontrol("yml lacivert: --immutable, sync yok, rclone surumu sabit (cikti klasoru artik video kapagi degil)",
                "--immutable" in y and "rclone sync" not in y and "install.sh" not in y)
    finally:
        VAYAR.write_text(eski)
        icerik_kapilari(False)


if __name__ == "__main__":
    try:
        for f in (senaryo_ana, senaryo_kuru, senaryo_kapali, senaryo_medya_farkli, senaryo_publish_500, senaryo_fb_ai, senaryo_fb_surum, senaryo_son_an,
                  senaryo_onayla, senaryo_onay_toplu, senaryo_inceleme_bulgulari, senaryo_gizli_test, senaryo_video_kaynak, senaryo_abd, senaryo_abd2, senaryo_boyut, senaryo_yml, senaryo_http_kurali, senaryo_izin, senaryo_fb_cevir, senaryo_yenile, senaryo_istatistik_kontrol, senaryo_icerik_kapilari, senaryo_kare_kapisi,
                  senaryo_yayin78, senaryo_onayla78, senaryo_temizle, senaryo_link_kontrol, senaryo_kontrol_yt, senaryo_plan78_yeni, senaryo_plan78_156, senaryo_plan78_78, senaryo_metin_seti78,
                  senaryo_token_ortam, senaryo_ig_surum, senaryo_ilk_yorum, senaryo_nabiz, senaryo_yt_tani, senaryo_platform_kapak, senaryo_yml78, senaryo_koruma78, senaryo_koruma78_calis, mutasyon, mutasyon78):
            try:
                f()
            except Exception as e:
                kontrol(f"{f.__name__} istisna {type(e).__name__}: {e}", False)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    bad = [a for a, ok in SONUC if not ok]
    print(f"\n{len(SONUC) - len(bad)}/{len(SONUC)} PASS")
    sys.exit(1 if bad else 0)
