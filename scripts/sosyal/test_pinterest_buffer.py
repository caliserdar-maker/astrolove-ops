#!/usr/bin/env python3
"""pinterest_buffer sahte testi. AG KAPALI: socket bastan engellenir; Buffer API, yukleme, medya indirme ve Drive (ortak.drive_indir)
taklit. Gercek veri: onayli metin seti, poster78, config (salt okuma).
Bilinen PASS: kuru (yazim yok), pilot (2 yukleme + 2 createPost, aiAssisted yok, Pinterest title/url/boardServiceId, shareNow, sent +
pin linki), anahtar ciktida yok, gun baslangici Istanbul gece yarisi.
Bilinen FAIL: AI ifadesi (baslik ve aciklama), satilmayan urun ifadesi, ayni baslik, ayni aciklama, uzun baslik, baska ciftin linki,
yanlis gorsel, baska ciftin videosu, pano yok, gunluk sinir, 2 Pinterest kanali, kopuk kanal, 2 organizasyon, anahtar yok, createPost
hatasi, MP4 olmayan video, JPEG olmayan gorsel, GraphQL errors."""
import copy
import json
import socket
import sys
from datetime import datetime, timezone
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinterest_buffer as P  # noqa: E402

ANAHTAR = "SAHTEBUFFERANAHTARI_0123456789"
JPEG = b"\xff\xd8\xff\xe0" + b"0" * 100
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"0" * 100
SONUC = []


class Yanit:
    def __init__(self, kod, j=None, icerik=b""):
        self.status_code, self._j, self.content = kod, j, icerik
        self.text = json.dumps(j) if j is not None else ""

    def json(self):
        if self._j is None:
            raise ValueError
        return self._j


class SahteHttp:
    def __init__(self, **ayar):
        self.a = dict(org=1, kanallar=None, bugun=0, gonder_hata=None, gorsel=JPEG, gql_hata=None)
        self.a.update(ayar)
        self.yukleme, self.gonderi, self.sorgular, self.posts_girdi = [], [], [], None

    def _kanallar(self):
        if self.a["kanallar"] is not None:
            return self.a["kanallar"]
        return [{"id": "tk1", "service": "tiktok", "name": "astroloveart", "isDisconnected": False, "isLocked": False,
                 "metadata": {}},
                {"id": "pk1", "service": "pinterest", "name": "astroloveart", "isDisconnected": False, "isLocked": False,
                 "metadata": {"boards": [{"serviceId": "B999", "name": "Other Board"},
                                         {"serviceId": "B123", "name": "Zodiac Compatibility Art"}]}}]

    def get(self, url, timeout=None):
        assert url.startswith(P.MEDIA_BASE + "/instagram/v6/"), url
        return Yanit(200, icerik=self.a["gorsel"])

    def post(self, url, json=None, data=None, headers=None, timeout=None):
        assert headers["Authorization"] == f"Bearer {ANAHTAR}"
        if url == P.YUKLEME:
            govde = data.read()
            assert headers["Upload-Length"] == str(len(govde))
            self.yukleme.append(headers["Upload-Metadata"])
            return Yanit(201, {"id": f"as{len(self.yukleme)}", "status": "ready"})
        assert url == P.API, url
        q, v = json["query"], json["variables"]
        self.sorgular.append(q)
        if self.a["gql_hata"]:
            return Yanit(200, {"errors": [{"message": self.a["gql_hata"]}]})
        if "account{organizations" in q:
            return Yanit(200, {"data": {"account": {"organizations": [{"id": f"o{i}", "name": "x"} for i in range(self.a["org"])]}}})
        if "channels(" in q:
            return Yanit(200, {"data": {"channels": self._kanallar()}})
        if "posts(" in q:
            self.posts_girdi = v["i"]
            return Yanit(200, {"data": {"posts": {"edges": [{"node": {"id": f"p{i}", "status": "sent"}}
                                                            for i in range(self.a["bugun"])], "pageInfo": {"hasNextPage": False}}}})
        if "createPost" in q:
            self.gonderi.append(v["i"])
            if self.a["gonder_hata"]:
                return Yanit(200, {"data": {"createPost": {"__typename": "InvalidInputError", "message": self.a["gonder_hata"]}}})
            return Yanit(200, {"data": {"createPost": {"__typename": "PostActionSuccess",
                                                       "post": {"id": f"post{len(self.gonderi)}", "status": "sending"}}}})
        if "post(input" in q:
            pid = v["i"]["id"]
            return Yanit(200, {"data": {"post": {"id": pid, "status": "sent", "sentAt": "x", "error": None,
                                                 "externalLink": f"https://www.pinterest.com/pin/{pid}/"}}})
        raise AssertionError("beklenmeyen sorgu: " + q[:80])


def drive_sahte(icerik=MP4):
    def f(yol, hedef):
        assert yol.startswith("OFIS/VIDEO15_E3_78_20261211_v2/YAYIN/"), yol
        Path(hedef).write_bytes(icerik)
    return f


P.ortak.drive_indir = drive_sahte()
SIMDI = datetime(2026, 12, 16, 20, 0, tzinfo=timezone.utc)
ORJ_PINLER = P.pinler
ORJ_OKU = P.metin_seti.oku


def kontrol(ad, kosul):
    SONUC.append((ad, bool(kosul)))
    print(("PASS " if kosul else "FAIL ") + ad)


def calis(http=None, pilot=False, anahtar=ANAHTAR):
    http = http or SahteHttp()
    return http, P.calis("LEO_LIBRA", pilot, http, anahtar, simdi=SIMDI, bekle=lambda *_: None, izle_sn=1)


def dur(ad, beklenen, **kw):
    try:
        calis(**kw)
    except P.Hata as e:
        kontrol(f"{ad} -> DUR ({str(e)[:90]})", beklenen in str(e))
        return
    kontrol(f"{ad} -> DUR bekleniyordu, gecti", False)


def metin_degistir(**deg):
    def oku():
        s = copy.deepcopy(ORJ_OKU())
        s["LEO_LIBRA"].update(deg)
        return s
    P.metin_seti.oku = oku


def pin_degistir(i, **deg):
    def f(cift):
        pl = ORJ_PINLER(cift)
        pl[i].update(deg)
        return pl
    P.pinler = f


def sifirla():
    P.metin_seti.oku = ORJ_OKU
    P.pinler = ORJ_PINLER
    P.ortak.drive_indir = drive_sahte()


# --- PASS: kuru
h, s = calis()
kontrol("kuru: yukleme yok, createPost yok", not h.yukleme and not h.gonderi and not any("mutation" in q for q in h.sorgular))
kontrol("kuru: 2 pin, gorsel + video", [p["tur"] for p in s["pinler"]] == ["gorsel", "video"])
kontrol("kuru: basliklar ve aciklamalar farkli",
        s["pinler"][0]["baslik"] != s["pinler"][1]["baslik"] and s["pinler"][0]["aciklama"] != s["pinler"][1]["aciklama"])
kontrol("kuru: link LEO_LIBRA poster78 ilani", all(p["link"] == "https://astroloveart.etsy.com/listing/4570198669" for p in s["pinler"]))
kontrol("kuru: pano Zodiac Compatibility Art", s["pano"] == "Zodiac Compatibility Art")
kontrol("kuru: gorsel ig-1, video onayli set",
        s["pinler"][0]["medya"] == "media:instagram/v6/LEO_LIBRA/leo-and-libra-astroloveart-ig-1.jpg"
        and s["pinler"][1]["medya"] == "OFIS/VIDEO15_E3_78_20261211_v2/YAYIN/leo-and-libra-e3.mp4")
kontrol("gun baslangici Istanbul gece yarisi (21:00Z onceki gun)",
        h.posts_girdi["filter"]["createdAt"]["start"] == "2026-12-15T21:00:00Z" and h.posts_girdi["filter"]["channelIds"] == ["pk1"])

# --- PASS: pilot
h, s = calis(pilot=True)
kontrol("pilot: 2 yukleme, 2 createPost", len(h.yukleme) == 2 and len(h.gonderi) == 2)
g, v = h.gonderi
kontrol("pilot: aiAssisted alani hic yok", all("aiAssisted" not in x for x in h.gonderi))
kontrol("pilot: Pinterest metadata title/url/boardServiceId",
        all(x["metadata"]["pinterest"]["boardServiceId"] == "B123" and x["metadata"]["pinterest"]["url"].endswith("/4570198669")
            for x in h.gonderi)
        and g["metadata"]["pinterest"]["title"] == s["pinler"][0]["baslik"] and v["metadata"]["pinterest"]["title"] == s["pinler"][1]["baslik"])
kontrol("pilot: kanal pk1, shareNow, automatic, onaysiz", all(x["channelId"] == "pk1" and x["mode"] == "shareNow"
                                                             and x["schedulingType"] == "automatic" and x["needsApproval"] is False
                                                             for x in h.gonderi))
kontrol("pilot: gorsel image as1, video as2 (thumbnailOffset 0)",
        g["assets"] == [{"image": {"id": "as1", "metadata": {"altText": s["pinler"][0]["baslik"]}}}]
        and v["assets"][0]["video"]["id"] == "as2" and v["assets"][0]["video"]["metadata"]["thumbnailOffset"] == 0)
kontrol("pilot: metin = aciklama", g["text"] == s["pinler"][0]["aciklama"] and v["text"] == s["pinler"][1]["aciklama"])
kontrol("pilot: sent + pin linki", all(p["durum"] == "sent" and p["pin_link"].startswith("https://www.pinterest.com/pin/") for p in s["pinler"]))
kontrol("pilot: anahtar sonucta yok", ANAHTAR not in json.dumps(s) and ANAHTAR not in P.ortak.temizle(f"x {ANAHTAR} y"))

# --- FAIL
metin_degistir(pinterest_baslik="Leo and Libra AI generated art")
dur("baslikta AI ifadesi", "AI cumlesi")
metin_degistir(pinterest_video_aciklama="Made with Midjourney, a gift.")
dur("video aciklamasinda Midjourney", "AI cumlesi")
metin_degistir(pinterest_aciklama="Leo and Libra coffee mug gift")
dur("satilmayan urun (mug)", "satilmayan")
sifirla()
s0 = ORJ_OKU()["LEO_LIBRA"]
metin_degistir(youtube_baslik=s0["pinterest_baslik"])
dur("ayni baslik", "basligi ayni")
pin_degistir(1, aciklama=ORJ_PINLER("LEO_LIBRA")[0]["aciklama"])
dur("ayni aciklama", "aciklamasi ayni")
sifirla()
metin_degistir(pinterest_baslik="x" * 101)
dur("101 karakter baslik", "baslik bos ya da")
sifirla()
pin_degistir(0, link="https://astroloveart.etsy.com/listing/4570143815")
dur("baska ciftin linki", "link ayni ciftin")
pin_degistir(0, medya="media:instagram/v6/LEO_LIBRA/leo-and-libra-astroloveart-ig-2.jpg")
dur("ig-2 gorsel", "ig-1")
pin_degistir(1, medya="OFIS/VIDEO15_E3_78_20261211_v2/YAYIN/aries-and-leo-e3.mp4")
dur("baska ciftin videosu", "video:")
sifirla()
k = SahteHttp()._kanallar()
k[1]["metadata"]["boards"] = [{"serviceId": "B999", "name": "Other Board"}]
dur("pano yok (olusturulmaz)", "pano olusturulmaz", http=SahteHttp(kanallar=k))
dur("gunluk sinir 9 + 2 > 10", "gunluk ust sinir", http=SahteHttp(bugun=9))
h8 = SahteHttp(bugun=8)
calis(http=h8)
kontrol("gunluk sinir 8 + 2 = 10 gecer", True)
k = SahteHttp()._kanallar()
dur("2 Pinterest kanali", "Pinterest kanali", http=SahteHttp(kanallar=k + [dict(k[1], id="pk2")]))
k[1]["isDisconnected"] = True
dur("kopuk kanal", "kopuk", http=SahteHttp(kanallar=k))
dur("2 organizasyon", "organizasyon", http=SahteHttp(org=2))
dur("anahtar yok", "BUFFER_API_KEY", anahtar="")
dur("GraphQL errors", "Buffer API hatasi", http=SahteHttp(gql_hata="Unauthorized"))
hx = SahteHttp(gonder_hata="board not found")
dur("createPost hatasi", "createPost InvalidInputError", http=hx, pilot=True)
kontrol("createPost hatasinda ikinci pin denenmez", len(hx.gonderi) == 1)
P.ortak.drive_indir = drive_sahte(b"not an mp4 file at all")
hm = SahteHttp()
dur("MP4 olmayan video", "MP4 degil", http=hm, pilot=True)
kontrol("medya hatasinda hic yukleme ve pin yok", not hm.yukleme and not hm.gonderi)
sifirla()
dur("JPEG olmayan gorsel", "JPEG degil", http=SahteHttp(gorsel=b"<html>"), pilot=True)

bas = sum(1 for _, k in SONUC if not k)
print(f"\n{len(SONUC) - bas}/{len(SONUC)} PASS")
sys.exit(1 if bas else 0)
