#!/usr/bin/env python3
"""pinterest_buffer sahte testi. AG KAPALI: socket bastan engellenir; Buffer API, yukleme, medya indirme ve Drive (ortak.drive_indir)
taklit. Gercek veri: onayli metin seti, poster78, config (salt okuma).
Bilinen PASS: kuru (yazim yok), anahtarsiz kuru (yalniz kimliksiz introspection), pilot (2 yukleme + 2 createPost, aiAssisted yok,
Pinterest title/url/boardServiceId, shareNow, sent + pin linki), kismi yeniden kosu (var olan atlanir, eksik gider), anahtar ciktida
yok, gun baslangici Istanbul gece yarisi, temiz JPEG/MP4 (mdat / SOS sonrasi desen yanlis pozitif vermez).
Sema: data/sosyal/buffer/SEMA_CREATEPOST_20261216.json + SEMA_OKUMA_20261216.json (gercek introspection olcumu, 16 Ara).
Bilinen FAIL: AI ifadesi (baslik ve aciklama), satilmayan urun ifadesi, ayni baslik, ayni aciklama, uzun baslik, baska ciftin linki,
yanlis gorsel, baska ciftin videosu, pano yok, gunluk sinir, 2 Pinterest kanali, kopuk kanal, 2 organizasyon, anahtar yok, createPost
hatasi, MP4 olmayan video, JPEG olmayan gorsel, GraphQL errors, ikinci pilot (iki pin de var), tekrar eslesmesi (IMAGE, sonda /, utm, www.etsy.com +
slug, buyuk harf alan adi, dil yolu), bilinmeyen varlik turu, okunamayan alan, okuma semasi eksikleri, anahtarsiz pilot, medya AI
metaverisi (APP11, XMP, DigitalSourceType, OpenAI izi, C2PA/XMP uuid, c2pa kutusu, kesik dosya), tus yaniti (bos govde + Location,
id yok), Hata disi istisna."""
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


def seg(m, govde):
    return bytes([0xFF, m]) + (len(govde) + 2).to_bytes(2, "big") + govde


def jpeg(*ek):
    """Gecerli segment yapili kucuk JPEG: SOI, APP0 JFIF, [ek segmentler], SOS (goruntu verisinde AI desenleri: taranmaz)."""
    return b"\xff\xd8" + seg(0xE0, b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00") + b"".join(ek) + \
        seg(0xDA, b"\x00" * 10) + b"veri c2pa jumb xmpmeta veri" + b"\xff\xd9"


def kutu(tip, govde):
    return (len(govde) + 8).to_bytes(4, "big") + tip + govde


def mp4(*ek, mdat=b"x c2pa DigitalSourceType jumb x"):
    """ftyp + moov (Lavf) + [ek kutular] + mdat (icinde AI desenleri: mdat taranmaz, yanlis pozitif olmamali)."""
    return kutu(b"ftyp", b"mp42\x00\x00\x00\x00isommp42") + kutu(b"moov", kutu(b"udta", b"\xa9tooLavf60.16.100")) + \
        b"".join(ek) + kutu(b"mdat", mdat)


JPEG = jpeg()
MP4 = mp4()
import hashlib  # noqa: E402
MP4_SHA = hashlib.sha256(MP4).hexdigest()
_K = Path(__file__).resolve().parents[2] / "data/sosyal/buffer"
SEMA = {**json.loads((_K / "SEMA_CREATEPOST_20261216.json").read_text())["turler"],
        **json.loads((_K / "SEMA_OKUMA_20261216.json").read_text())["turler"]}
LINK = "https://astroloveart.etsy.com/listing/4570198669"


def eski(tur="image", url=LINK, status="sent", pid="eski1", **ek):
    return dict({"id": pid, "status": status, "assets": [{"type": tur}],
                 "metadata": {"__typename": "PinterestPostMetadata", "url": url}}, **ek)
SONUC = []


class Yanit:
    def __init__(self, kod, j=None, icerik=b"", headers=None):
        self.status_code, self._j, self.content, self.headers = kod, j, icerik, headers or {}
        self.text = json.dumps(j) if j is not None else ""

    def json(self):
        if self._j is None:
            raise ValueError
        return self._j


class SahteHttp:
    def __init__(self, **ayar):
        self.a = dict(org=1, kanallar=None, bugun=0, gonder_hata=None, gorsel=JPEG, gql_hata=None, sema=SEMA, mevcut=(),
                      yukleme_yanit=None, gonder_hata_sira=None, gonder_yanit=None,
                      gorsel_yol="pinterest/v6/leo-and-libra-zodiac-wall-art-astroloveart-p2.jpg")
        self.a.update(ayar)
        self.yukleme, self.gonderi, self.sorgular, self.posts_girdi, self.kimliksiz = [], [], [], None, []

    def _kanallar(self):
        if self.a["kanallar"] is not None:
            return self.a["kanallar"]
        return [{"id": "tk1", "service": "tiktok", "name": "astroloveart", "isDisconnected": False, "isLocked": False,
                 "metadata": {}},
                {"id": "pk1", "service": "pinterest", "name": "astroloveart", "isDisconnected": False, "isLocked": False,
                 "metadata": {"boards": [{"serviceId": "B999", "name": "Other Board"},
                                         {"serviceId": "B123", "name": "Zodiac Compatibility Art"}]}}]

    def get(self, url, timeout=None):
        assert url == P.MEDIA_BASE + "/" + self.a["gorsel_yol"], url
        return Yanit(200, icerik=self.a["gorsel"])

    def post(self, url, json=None, data=None, headers=None, timeout=None):
        if "Authorization" not in headers:
            assert url == P.API and "__type(" in json["query"], "kimliksiz istek yalniz introspection olabilir"
            self.kimliksiz.append(json["variables"]["n"])
        else:
            assert headers["Authorization"] == f"Bearer {ANAHTAR}"
        if url == P.YUKLEME:
            govde = data.read()
            assert headers["Upload-Length"] == str(len(govde))
            self.yukleme.append(headers["Upload-Metadata"])
            if self.a["yukleme_yanit"]:
                return self.a["yukleme_yanit"]
            return Yanit(201, {"id": f"as{len(self.yukleme)}", "status": "ready"})
        assert url == P.API, url
        q, v = json["query"], json["variables"]
        self.sorgular.append(q)
        if self.a["gql_hata"]:
            return Yanit(200, {"errors": [{"message": self.a["gql_hata"]}]})
        if "__type(" in q:
            return Yanit(200, {"data": {"__type": self.a["sema"].get(v["n"])}})
        if "account{organizations" in q:
            return Yanit(200, {"data": {"account": {"organizations": [{"id": f"o{i}", "name": "x"} for i in range(self.a["org"])]}}})
        if "channels(" in q:
            return Yanit(200, {"data": {"channels": self._kanallar()}})
        if "posts(" in q and "createdAt" not in json_dump(v):
            self.mevcut_girdi = v
            return Yanit(200, {"data": {"posts": {"edges": [{"node": n} for n in self.a["mevcut"]],
                                                  "pageInfo": {"hasNextPage": False, "endCursor": None}}}})
        if "posts(" in q:
            self.posts_girdi = v["i"]
            return Yanit(200, {"data": {"posts": {"edges": [{"node": {"id": f"p{i}", "status": "sent"}}
                                                            for i in range(self.a["bugun"])], "pageInfo": {"hasNextPage": False}}}})
        if "createPost" in q:
            self.gonderi.append(v["i"])
            if self.a["gonder_yanit"] is not None:
                return Yanit(200, {"data": {"createPost": self.a["gonder_yanit"]}})
            if self.a["gonder_hata"] and (self.a["gonder_hata_sira"] in (None, len(self.gonderi))):
                return Yanit(200, {"data": {"createPost": {"__typename": "InvalidInputError", "message": self.a["gonder_hata"]}}})
            return Yanit(200, {"data": {"createPost": {"__typename": "PostActionSuccess",
                                                       "post": {"id": f"post{len(self.gonderi)}", "status": "sending"}}}})
        if "post(input" in q:
            pid = v["i"]["id"]
            return Yanit(200, {"data": {"post": {"id": pid, "status": "sent", "sentAt": "x", "error": None,
                                                 "externalLink": f"https://www.pinterest.com/pin/{pid}/"}}})
        raise AssertionError("beklenmeyen sorgu: " + q[:80])


def json_dump(v):
    return json.dumps(v)


def drive_sahte(icerik=MP4):
    def f(yol, hedef):
        assert yol.startswith("OFIS/VIDEO15_E3_78_20261211_v2/YAYIN/"), yol
        Path(hedef).write_bytes(icerik)
    return f


P.ortak.drive_indir = drive_sahte()
P.video_sha = lambda cift: MP4_SHA if cift == "LEO_LIBRA" else "yok"
P.time.sleep = lambda *_: None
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
kontrol("kuru: gorsel Pinterest v6 p2 sembol cercevesi, video onayli set",
        s["pinler"][0]["medya"] == "media:pinterest/v6/leo-and-libra-zodiac-wall-art-astroloveart-p2.jpg"
        and s["pinler"][1]["medya"] == "OFIS/VIDEO15_E3_78_20261211_v2/YAYIN/leo-and-libra-e3.mp4")
kontrol("gun baslangici Istanbul gece yarisi (21:00Z onceki gun)",
        h.posts_girdi["filter"]["createdAt"]["start"] == "2026-12-15T21:00:00Z" and h.posts_girdi["filter"]["channelIds"] == ["pk1"])

# --- PASS: pilot
h, s = calis(pilot=True)
kontrol("pilot: 2 yukleme, 2 createPost", len(h.yukleme) == 2 and len(h.gonderi) == 2)
g, v = h.gonderi
kontrol("pilot: girdide AI/sentetik adli anahtar yok (derin tarama)", not any(P.ai_anahtarlari(x) for x in h.gonderi)
        and not any(P._ai_anahtar(k) for x in h.gonderi for k in json.dumps(x).replace('"', " ").split()))
kontrol("pilot: yalniz belgedeki varlik alanlari", g["assets"] == [{"image": {"id": "as1"}}]
        and v["assets"] == [{"video": {"id": "as2", "metadata": {"thumbnailOffset": 0}}}])
kontrol("pilot: girdiler gercek semaya (SEMA_CREATEPOST) uygun", not any(P.sema_hatalari(
    x, {"kind": "NON_NULL", "ofType": {"kind": "INPUT_OBJECT", "name": "CreatePostInput"}}, SEMA.get) for x in h.gonderi))
kontrol("pilot: Pinterest metadata title/url/boardServiceId",
        all(x["metadata"]["pinterest"]["boardServiceId"] == "B123" and x["metadata"]["pinterest"]["url"].endswith("/4570198669")
            for x in h.gonderi)
        and g["metadata"]["pinterest"]["title"] == s["pinler"][0]["baslik"] and v["metadata"]["pinterest"]["title"] == s["pinler"][1]["baslik"])
kontrol("pilot: kanal pk1, shareNow, automatic, onaysiz", all(x["channelId"] == "pk1" and x["mode"] == "shareNow"
                                                             and x["schedulingType"] == "automatic" and x["needsApproval"] is False
                                                             for x in h.gonderi))
kontrol("pilot: metin = aciklama", g["text"] == s["pinler"][0]["aciklama"] and v["text"] == s["pinler"][1]["aciklama"])
kontrol("pilot: sent + pin linki", all(p["durum"] == "sent" and p["pin_link"].startswith("https://www.pinterest.com/pin/") for p in s["pinler"]))
kontrol("pilot: anahtar sonucta yok", ANAHTAR not in json.dumps(s) and ANAHTAR not in P.ortak.temizle(f"x {ANAHTAR} y"))

kaydedilen = []
hk = SahteHttp()
P.calis("LEO_LIBRA", True, hk, ANAHTAR, simdi=SIMDI, bekle=lambda *_: None, izle_sn=1,
        kaydet=lambda s: kaydedilen.append(json.dumps(s)))
kontrol("kaydet: her createPost'tan sonra (1. pin id'li ara kayit var)",
        any('"post1"' in k and '"post2"' not in k for k in kaydedilen) and '"post2"' in kaydedilen[-1])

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
pin_degistir(0, medya="media:instagram/v6/LEO_LIBRA/leo-and-libra-astroloveart-ig-1.jpg")
dur("karusel kapagi ig-1 gorsel", "sembol cercevesi")
pin_degistir(0, medya="media:pinterest/v6/leo-and-libra-zodiac-wall-art-astroloveart-p1.jpg")
dur("p1 gorsel", "sembol cercevesi")
pin_degistir(0, medya="media:pinterest/v6/aries-and-leo-zodiac-wall-art-astroloveart-p2.jpg")
dur("baska ciftin p2 gorseli", "sembol cercevesi")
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

# tekrar korumasi (2. tur B1: listing id eslesmesi, harf / sondaki / / utm / www farki, tum durumlar, bilinmeyen tur DUR)
h1 = SahteHttp(mevcut=[eski("image")])
_, s1 = calis(http=h1, pilot=True)
kontrol("kismi yeniden kosu: gorsel var -> yalniz video gider", len(h1.gonderi) == 1 and "video" in h1.gonderi[0]["assets"][0]
        and "atlandi" in s1["pinler"][0] and s1["pinler"][1]["durum"] == "sent" and len(h1.yukleme) == 1)
h2 = SahteHttp(mevcut=[eski("video", status="error")])
calis(http=h2, pilot=True)
kontrol("video error durumunda bile var sayilir -> yalniz gorsel gider", len(h2.gonderi) == 1 and "image" in h2.gonderi[0]["assets"][0])
dur("iki pin de var -> DUR", "iki pin de", http=SahteHttp(mevcut=[eski("image"), eski("video", pid="eski2")]), pilot=True)
for ad, node in [("tur IMAGE (buyuk harf)", eski("IMAGE")), ("url sonda /", eski(url=LINK + "/")),
                 ("url utm", eski(url=LINK + "?utm_source=pinterest&utm_medium=social")),
                 ("www.etsy.com + slug", eski(url="https://www.etsy.com/listing/4570198669/leo-and-libra-zodiac-art")),
                 ("buyuk harf alan adi", eski(url="HTTPS://AstroLoveArt.Etsy.com/listing/4570198669#x")),
                 ("dil yolu", eski(url="https://www.etsy.com/de/listing/4570198669"))]:
    hm = SahteHttp(mevcut=[node, eski("video", pid="eski2")])
    dur(f"tekrar: {ad} + video var", "iki pin de", http=hm, pilot=True)
    kontrol(f"tekrar: {ad}: yukleme ve gonderi yok", not hm.yukleme and not hm.gonderi)
hb = SahteHttp(mevcut=[eski(url="https://www.etsy.com/listing/45701986690"), eski(url="https://astroloveart.etsy.com/listing/4570143815")])
calis(http=hb, pilot=True)
kontrol("baska ilan (ek rakamli id dahil) engellemez", len(hb.gonderi) == 2)
dur("ayni ilanda bilinmeyen tur (document) -> DUR", "turu bilinmiyor", http=SahteHttp(mevcut=[eski("document")]))
dur("ayni ilanda varliksiz gonderi -> DUR", "turu bilinmiyor", http=SahteHttp(mevcut=[eski(assets=[])]))
dur("okunamayan alan (metadata yok) -> DUR", "okunamadi",
    http=SahteHttp(mevcut=[{"id": "x", "status": "sent", "assets": [{"type": "image"}]}]))
hd = SahteHttp()
calis(http=hd)
kontrol("tekrar sorgusu tum PostStatus degerlerini acikca ister",
        hd.mevcut_girdi["i"]["filter"]["status"] == sorted(e["name"] for e in SEMA["PostStatus"]["enumValues"])
        and hd.mevcut_girdi["i"]["filter"]["channelIds"] == ["pk1"])
_, sk = calis(http=SahteHttp(mevcut=[eski(url="https://x.example/a")] * 3))
kontrol("kuru sonucta okunan_gonderi ve eslesen", sk["okunan_gonderi"] == 3 and sk["eslesen"] == {"image": [], "video": []})
kontrol("listing_id: tam eslesme", P.listing_id("https://www.etsy.com/listing/4570198669/") == "4570198669"
        and P.listing_id("https://etsy.example.com/listing/4570198669") is None and P.listing_id("") is None)

# okuma semasi (canli introspection; eksikse DUR)
for ad, deg in [("Post.metadata alani yok", ("Post", "fields", "metadata")),
                ("PinterestPostMetadata.url yok", ("PinterestPostMetadata", "fields", "url")),
                ("PostsFiltersInput.status yok", ("PostsFiltersInput", "inputFields", "status")),
                ("AssetType image yok", ("AssetType", "enumValues", "image")),
                ("PaginationPageInfo.endCursor yok", ("PaginationPageInfo", "fields", "endCursor")),
                ("PostMetadata uyesi PinterestPostMetadata yok", ("PostMetadata", "possibleTypes", "PinterestPostMetadata"))]:
    sm = copy.deepcopy(SEMA)
    sm[deg[0]][deg[1]] = [x for x in sm[deg[0]][deg[1]] if x["name"] != deg[2]]
    hs = SahteHttp(sema=sm)
    dur(f"okuma semasi: {ad}", "okuma semasi", http=hs, pilot=True)
    kontrol(f"okuma semasi: {ad}: hesap okunmadi, yazim yok", not hs.yukleme and not hs.gonderi
            and not any("account{" in q for q in hs.sorgular))
sm = copy.deepcopy(SEMA)
del sm["PinterestPostMetadata"]
dur("okuma semasi: tur tamamen yok", "PinterestPostMetadata semada yok", http=SahteHttp(sema=sm))

# anahtarsiz kuru (2. tur B4) ve anahtarsiz pilot
ha = SahteHttp()
_, sa = calis(http=ha, anahtar="")
kontrol("anahtarsiz kuru: yalniz kimliksiz introspection, hesap okunmaz", ha.kimliksiz and not any(
    "account{" in q or "posts(" in q or "channels(" in q for q in ha.sorgular) and "atlandi" in sa["hesap_okuma"])
dur("anahtarsiz pilot", "BUFFER_API_KEY yok", anahtar="", pilot=True)
sm = copy.deepcopy(SEMA)
sm["ShareMode"]["enumValues"] = [{"name": "addToQueue"}]
dur("anahtarsiz kuru da semayi denetler", "ShareMode degeri degil", http=SahteHttp(sema=sm), anahtar="")

# medya AI metaverisi (2. tur B2)
import tempfile as _tf  # noqa: E402
C2PA_UUID = bytes.fromhex("d8fec3d61b0e483c92975828877ec481")
XMP_UUID = bytes.fromhex("be7acfcb97a942e89c71999491e3afac")
ornek = [("gorsel", "temiz JPEG (SOS sonrasi desen sayilmaz)", JPEG, False),
         ("gorsel", "APP11 JUMBF/C2PA", jpeg(seg(0xEB, b"JP\x00\x01jumbc2pa")), True),
         ("gorsel", "APP1 XMP", jpeg(seg(0xE1, b"http://ns.adobe.com/xap/1.0/\x00<x:xmpmeta/>")), True),
         ("gorsel", "Exif icinde DigitalSourceType", jpeg(seg(0xE1, b"Exif\x00\x00 Iptc4xmpExt:DigitalSourceType=trainedAlgorithmicMedia")), True),
         ("gorsel", "COM icinde OpenAI izi", jpeg(seg(0xFE, b"Created by OpenAI")), True),
         ("gorsel", "kesik JPEG", b"\xff\xd8\xff\xe0\x00", True),
         ("video", "temiz MP4 (mdat icindeki desen sayilmaz)", MP4, False),
         ("video", "C2PA uuid kutusu", mp4(kutu(b"uuid", C2PA_UUID + b"manifest")), True),
         ("video", "XMP uuid kutusu", mp4(kutu(b"uuid", XMP_UUID + b"<x:xmpmeta/>")), True),
         ("video", "c2pa kutusu", mp4(kutu(b"c2pa", b"\x00" * 8)), True),
         ("video", "moov/udta icinde DigitalSourceType", kutu(b"ftyp", b"isom\x00\x00\x00\x00") + kutu(b"moov", kutu(b"udta", b"DigitalSourceType trainedAlgorithmicMedia")) + kutu(b"mdat", b"x"), True),
         ("video", "kesik kutu", MP4[:-3], True)]
with _tf.TemporaryDirectory() as dz:
    for tur, ad, veri, kirli in ornek:
        y = Path(dz) / "m.bin"
        y.write_bytes(veri)
        bulunan = P.ai_metaveri(y, tur)
        kontrol(f"metaveri {tur}: {ad} -> {'DUR' if kirli else 'temiz'} ({bulunan[:2]})", bool(bulunan) == kirli)
hx = SahteHttp(gorsel=jpeg(seg(0xEB, b"JP\x00\x01jumbc2pa")))
dur("pilot: gorselde C2PA -> DUR", "AI/kaynak metaverisi", http=hx, pilot=True)
kontrol("metaveri DUR'unda yukleme ve gonderi yok", not hx.yukleme and not hx.gonderi)
kirli_mp4 = mp4(kutu(b"uuid", C2PA_UUID + b"m"))
P.ortak.drive_indir = drive_sahte(kirli_mp4)
_vs = P.video_sha
P.video_sha = lambda c: hashlib.sha256(kirli_mp4).hexdigest()
hx = SahteHttp()
dur("pilot: videoda C2PA (sha esit olsa bile) -> DUR", "AI/kaynak metaverisi", http=hx, pilot=True)
kontrol("video metaveri DUR'unda gorsel de yuklenmez", not hx.yukleme and not hx.gonderi)
P.video_sha = _vs
sifirla()
_, sp = calis(pilot=True)
kontrol("pilot sonucunda medya sha256 ve ai_metaveri=yok", all(p["ai_metaveri"] == "yok" and len(p["medya_sha256"]) == 64
                                                              for p in sp["pinler"]))

# tus yukleme yaniti (2. tur B3)
dur("yukleme 201 bos govde + Location", "Location basligi var",
    http=SahteHttp(yukleme_yanit=Yanit(201, headers={"Location": "https://uploads.buffer.com/uploads/abc"})), pilot=True)
dur("yukleme 201 JSON ama id yok + Location", "id'si icermiyor",
    http=SahteHttp(yukleme_yanit=Yanit(201, {"status": "ready"}, headers={"Location": "https://uploads.buffer.com/uploads/abc"})),
    pilot=True)
hp = SahteHttp(yukleme_yanit=Yanit(201, {"id": "asP", "status": "ready", "type": "image"}, headers={"Location": "u"}))
calis(http=hp, pilot=True)
kontrol("belgedeki 201 + asset JSON (Location olsa da) id govdeden alinir", all(
    (g["assets"][0].get("image") or g["assets"][0].get("video"))["id"] == "asP" for g in hp.gonderi))

# main: Hata disi istisna (createPost basarili ama post alani yok -> KeyError)
import os as _os2, types as _ty2  # noqa: E401,E402
_os2.environ["BUFFER_API_KEY"] = ANAHTAR
sys.modules["requests"] = _ty2.SimpleNamespace(Session=lambda: SahteHttp(gonder_yanit={"__typename": "PostActionSuccess"}))
with _tf.TemporaryDirectory() as dz:
    yol = Path(dz) / "SONUC.json"
    rc = P.main(["--cift", "LEO_LIBRA", "--pilot", "--cikti", str(yol)])
    ic = yol.read_text(encoding="utf-8") if yol.exists() else ""
kontrol("main: Hata disi istisnada da hata alani yazilir (KeyError), rc 1", rc == 1 and '"hata": "KeyError' in ic)
sys.modules["requests"] = _ty2.SimpleNamespace(Session=lambda: SahteHttp(mevcut=[eski("image")]))
with _tf.TemporaryDirectory() as dz:
    yol = Path(dz) / "SONUC.json"
    rc = P.main(["--cift", "LEO_LIBRA", "--pilot", "--cikti", str(yol)])
    ic = json.loads(yol.read_text(encoding="utf-8"))
kontrol("main: kismi yeniden kosu rc 0 (atlanan gorsel, giden video sent)", rc == 0 and "atlandi" in ic["pinler"][0]
        and ic["pinler"][1]["durum"] == "sent")

# sema
import copy as _c  # noqa: E402
sm = _c.deepcopy(SEMA)
sm["ShareMode"]["enumValues"] = [{"name": "addToQueue"}]
hs = SahteHttp(sema=sm)
dur("sema: shareNow enumda yok (kuru)", "ShareMode degeri degil", http=hs)
sm = _c.deepcopy(SEMA)
sm["PinterestPostMetadataInput"]["inputFields"] = [f for f in sm["PinterestPostMetadataInput"]["inputFields"] if f["name"] != "boardServiceId"]
hs = SahteHttp(sema=sm)
dur("sema: boardServiceId semadan kalkti (pilot)", "semada yok", http=hs, pilot=True)
kontrol("sema DUR'unda yukleme ve gonderi yok", not hs.yukleme and not hs.gonderi)
sm = _c.deepcopy(SEMA)
sm["VideoMetadataInput"]["inputFields"] = [f for f in sm["VideoMetadataInput"]["inputFields"] if f["name"] != "thumbnailOffset"]
hs = SahteHttp(sema=sm)
dur("sema: thumbnailOffset yok -> video reddi gorsel gitmeden", "thumbnailOffset", http=hs, pilot=True)
kontrol("video sema hatasinda gorsel pin de gitmez", not hs.gonderi)
sm = _c.deepcopy(SEMA)
sm["CreatePostInput"]["inputFields"].append({"name": "yeniZorunlu", "type": {"kind": "NON_NULL", "name": None,
                                                                               "ofType": {"kind": "SCALAR", "name": "String"}}})
dur("sema: yeni zorunlu alan", "zorunlu alan eksik", http=SahteHttp(sema=sm))

# AI anahtari (mutasyon: girdiye isAiGenerated eklenirse)
orj_girdi = P.gonderi_girdisi
def _ai_girdi(*a):
    g = orj_girdi(*a)
    g["metadata"]["pinterest"]["isAiGenerated"] = False
    return g
P.gonderi_girdisi = _ai_girdi
sm = _c.deepcopy(SEMA)
sm["PinterestPostMetadataInput"]["inputFields"].append({"name": "isAiGenerated", "type": {"kind": "SCALAR", "name": "Boolean", "ofType": None}})
hs = SahteHttp(sema=sm)
dur("girdide isAiGenerated (semada olsa bile)", "AI/sentetik", http=hs, pilot=True)
kontrol("AI anahtari DUR'unda gonderi yok", not hs.gonderi)
P.gonderi_girdisi = orj_girdi

# kismi gonderi + yukleme hatalari
hx = SahteHttp(gonder_hata="video rejected", gonder_hata_sira=2)
dur("ikinci createPost hatasi", "video rejected", http=hx, pilot=True)
dur("yukleme 429", "Retry-After 30", http=SahteHttp(yukleme_yanit=Yanit(429, {"e": 1}, headers={"Retry-After": "30"})), pilot=True)
yj = Yanit(201)
dur("yukleme yaniti JSON degil", "JSON degil", http=SahteHttp(yukleme_yanit=yj), pilot=True)
P.ortak.drive_indir = drive_sahte(b"\x00\x00\x00\x18ftypqt  " + b"0" * 100)
dur("MP4 markasi qt", "MP4 degil", pilot=True)
P.ortak.drive_indir = drive_sahte(MP4 + b"x")
dur("video sha256 onayli setten farkli", "sha256", pilot=True)
sifirla()

# main: kismi sonuc dosyasi (1. pin gitti, 2. hata)
import os as _os, tempfile as _t, types as _ty  # noqa: E401,E402
_os.environ["BUFFER_API_KEY"] = ANAHTAR
sys.modules["requests"] = _ty.SimpleNamespace(Session=lambda: SahteHttp(gonder_hata="video rejected", gonder_hata_sira=2))
with _t.TemporaryDirectory() as dz:
    yol = Path(dz) / "SONUC.json"
    rc = P.main(["--cift", "LEO_LIBRA", "--pilot", "--cikti", str(yol)])
    icerik_ = yol.read_text(encoding="utf-8") if yol.exists() else ""
kontrol("main: hata yolunda kismi sonuc yazilir (post1 + hata), rc 1",
        rc == 1 and '"post1"' in icerik_ and "video rejected" in icerik_ and ANAHTAR not in icerik_)

# API anahtari temizligi (pilot 49890215200: UnicodeEncodeError)
for ad, ham in [("BOM", "\ufeff" + ANAHTAR), ("sonda satir sonu", ANAHTAR + "\r\n"), ("sifir genislikli", ANAHTAR[:5] + "\u200b" + ANAHTAR[5:]),
                ("NBSP + bosluk", " \u00a0" + ANAHTAR + " ")]:
    hk = SahteHttp()
    _, sk = calis(http=hk, anahtar=ham)
    kontrol(f"anahtar temizlenir ({ad}): istekler temiz anahtarla", "okunan_gonderi" in sk and any("account{" in q for q in hk.sorgular))
for ad, ham in [("Turkce harf", ANAHTAR[:5] + "\u0131" + ANAHTAR[5:]), ("ortada bosluk", ANAHTAR[:5] + " " + ANAHTAR[5:]),
                ("ortada sekme", ANAHTAR[:5] + "\t" + ANAHTAR[5:])]:
    try:
        P.anahtar_temizle(ham)
        kontrol(f"anahtar gecersiz ({ad}) -> DUR bekleniyordu", False)
    except P.Hata as e:
        kontrol(f"anahtar gecersiz ({ad}) -> DUR, deger metinde yok", "gecersiz karakter" in str(e) and ANAHTAR[:5] not in str(e))


class _Kodlamaz(SahteHttp):
    def post(self, *a, **k):
        raise UnicodeEncodeError("latin-1", "x", 0, 1, "ordinal not in range(256)")


dur("istek basliginda ASCII disi -> acik mesaj", "ASCII disi karakter", http=_Kodlamaz())

# ================================================================ TAKVIM (KARARLAR_20261216_78)
import csv as _csv  # noqa: E402
TAKVIM = P.icerik.KOK / "data/sosyal/pinterest/BUFFER_TAKVIM.csv"
SATIR = P.takvim_oku(TAKVIM)
kontrol("takvim: depodaki CSV kapidan gecer (153 satir, 77 cift x gorsel+video - CANCER_LEO gorsel, pilot yok)",
        len(SATIR) == 153 and "LEO_LIBRA" not in {x["cift"] for x in SATIR}
        and ("CANCER_LEO", "gorsel") not in {(x["cift"], x["tur"]) for x in SATIR}
        and ("CANCER_LEO", "video") in {(x["cift"], x["tur"]) for x in SATIR})
kontrol("takvim: gunde en cok 4 pin (gunluk ust sinir 10'un altinda)",
        max(sum(1 for x in SATIR if x["tarih"] == t) for t in {x["tarih"] for x in SATIR}) <= 4)
IDS = {c: lid for lid, c in P.icerik.poster78().items()}


class TakvimHttp(SahteHttp):
    def get(self, url, timeout=None):
        assert url.startswith(P.MEDIA_BASE + "/pinterest/v6/") and url.endswith("-p2.jpg"), url
        self.indirilen = getattr(self, "indirilen", []) + [url]
        return Yanit(200, icerik=self.a["gorsel"])


def plink(cift):
    return f"https://astroloveart.etsy.com/listing/{IDS[cift]}"


P.video_sha = lambda cift: MP4_SHA
P.ortak.drive_indir = drive_sahte()
T_SIMDI = datetime(2026, 12, 18, 14, 0, tzinfo=timezone.utc)   # 17:00 TR: 1. ve 2. satir vadeli (12:30, 16:30)


def tk(http=None, kuru=False, yol=TAKVIM, **kw):
    http = http or TakvimHttp()
    kw.setdefault("simdi", T_SIMDI)
    return http, P.takvim_calis(yol, kuru, http, kw.pop("anahtar", ANAHTAR), bekle=lambda *_: None, izle_sn=1, **kw)


def tdur(ad, beklenen, **kw):
    try:
        tk(**kw)
    except P.Hata as e:
        kontrol(f"{ad} -> DUR ({str(e)[:90]})", beklenen in str(e))
        return
    kontrol(f"{ad} -> DUR bekleniyordu, gecti", False)


h, s = tk(kuru=True)
kontrol("takvim kuru: yazim yok", not h.yukleme and not h.gonderi)
kontrol("takvim kuru: 2 vadeli satir planlanir (1 ve 2), sira ve tur dogru",
        [(p["sira"], p["cift"], p["tur"]) for p in s["pinler"]] == [(1, SATIR[0]["cift"], "gorsel"), (2, SATIR[1]["cift"], "gorsel")])
kontrol("takvim kuru: gorsel = ciftin p2 sembol cercevesi, link ciftin ilani",
        all(p["medya"] == P.pin_gorseli(p["cift"]) and p["link"] == plink(p["cift"]) for p in s["pinler"]))
kontrol("takvim kuru: sayaclar (vadesi gelen 2, Buffer'da 0)", s["vadesi_gelen"] == 2 and s["buffer_da_olan"] == 0)

h, s = tk()
kontrol("takvim: 2 yukleme + 2 createPost, shareNow, pano B123", len(h.yukleme) == 2 and len(h.gonderi) == 2 and all(
    g["mode"] == "shareNow" and g["metadata"]["pinterest"]["boardServiceId"] == "B123" for g in h.gonderi))
kontrol("takvim: gorsel varlik image, link ve baslik satirin ciftinden",
        all(g["assets"][0].keys() == {"image"} for g in h.gonderi)
        and [g["metadata"]["pinterest"]["url"] for g in h.gonderi] == [plink(SATIR[0]["cift"]), plink(SATIR[1]["cift"])]
        and h.gonderi[0]["metadata"]["pinterest"]["title"] == P.pinler(SATIR[0]["cift"])[0]["baslik"])
kontrol("takvim: indirilen gorseller p2", [u.rsplit("/", 1)[1] for u in h.indirilen] == [
    Path(P.pin_gorseli(SATIR[0]["cift"])).name, Path(P.pin_gorseli(SATIR[1]["cift"])).name])
kontrol("takvim: girdide AI anahtari yok", not any(P.ai_anahtarlari(g) for g in h.gonderi))
kontrol("takvim: sent + pin linki", all(p["durum"] == "sent" and p["pin_link"] for p in s["pinler"]))

# tekrar korumasi: 1. satir Buffer'da var -> yalniz 2. gider; sonraki kosu hic gondermez
h, s = tk(http=TakvimHttp(mevcut=[eski("image", url=plink(SATIR[0]["cift"]))]))
kontrol("takvim: Buffer'da olan satir atlanir, eksik gider", [g["metadata"]["pinterest"]["url"] for g in h.gonderi] == [plink(SATIR[1]["cift"])])
h, s = tk(http=TakvimHttp(mevcut=[eski("image", url=plink(SATIR[0]["cift"]), pid="a"),
                                    eski("image", url=plink(SATIR[1]["cift"]) + "?utm=x", pid="b", status="error")]))
kontrol("takvim: hepsi Buffer'da (hata durumu dahil) -> gonderi yok, yeniden deneme yok", not h.gonderi and not s["pinler"])
h, s = tk(http=TakvimHttp(mevcut=[eski("video", url=plink(SATIR[0]["cift"]))]))
kontrol("takvim: ayni ilanin VIDEOSU gorsel satirini engellemez", len(h.gonderi) == 2)
h, s = tk(http=TakvimHttp(mevcut=[eski("image", url=plink(SATIR[0]["cift"]), pid="hp1", status="error"),
                                    eski("video", url=plink(SATIR[100]["cift"]), pid="hp2", status="sent")]))
kontrol("takvim: Buffer'da error durumundaki pin sonucta listelenir, yeniden denenmez",
        s["buffer_hata"] == [f"1 {SATIR[0]['cift']} gorsel hp1"] and [p["sira"] for p in s["pinler"]] == [2])
h, s = tk()
kontrol("takvim: hata yoksa buffer_hata bos", s["buffer_hata"] == [])
_bek = []
P.takvim_calis(TAKVIM, False, TakvimHttp(), ANAHTAR, adet=3, simdi=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
               bekle=_bek.append, izle_sn=0)
kontrol("takvim: ardisik pinler arasi 90 sn (3 pin -> 2 bekleme, ilk pinden once yok)", _bek[:2] == [90, 90] and _bek.count(90) == 2)

# adet / erken / yetisme / gunluk sinir
h, s = tk(adet=1)
kontrol("takvim: adet 1 -> yalniz 1. satir", len(h.gonderi) == 1 and s["pinler"][0]["sira"] == 1)
h, s = tk(adet=1, erken=True, simdi=datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc))
kontrol("takvim: erken + adet 1 -> vadesi gelmemis 1. satir", len(h.gonderi) == 1 and s["pinler"][0]["sira"] == 1)
h, s = tk(simdi=datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc))
kontrol("takvim: vadesi gelmeyen satir gonderilmez", not h.gonderi and s["vadesi_gelen"] == 0)
h, s = tk(adet=4, simdi=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc))
kontrol("takvim: yetisme sirayla, kosu basina adet kadar (4)", [p["sira"] for p in s["pinler"]] == [1, 2, 3, 4])
h, s = tk(http=TakvimHttp(bugun=9), adet=2)
kontrol("takvim: gunluk sinir 9 -> yalniz 1 pin", len(h.gonderi) == 1)
h, s = tk(http=TakvimHttp(bugun=10))
kontrol("takvim: gunluk sinir dolu -> gonderi yok, not", not h.gonderi and "gunluk ust sinir" in s.get("not", ""))
tdur("takvim: adet 5", "adet 1..", adet=5)
tdur("takvim: anahtar yok", "BUFFER_API_KEY yok", anahtar="")
tdur("takvim: bilinmeyen varlik turu", "varlik turu bilinmiyor",
     http=TakvimHttp(mevcut=[eski("document", url=plink(SATIR[5]["cift"]))]))
k = SahteHttp()._kanallar()
k[1]["metadata"]["boards"] = [{"serviceId": "B999", "name": "Other Board"}]
tdur("takvim: pano yok", "pano olusturulmaz", http=TakvimHttp(kanallar=k))
hx = TakvimHttp(gonder_hata="board not found", gonder_hata_sira=2)
tdur("takvim: 2. createPost hatasi", "board not found", http=hx)
kontrol("takvim: hata oncesi 1. pin gitmis, 2. denenmis", len(hx.gonderi) == 2)
P.ortak.drive_indir = drive_sahte()
tdur("takvim: JPEG olmayan gorsel", "JPEG degil", http=TakvimHttp(gorsel=b"<html>"))
orj_pinler = P.pinler
P.pinler = lambda c: [dict(x, medya="media:instagram/v6/X/x-ig-1.jpg") if x["tur"] == "gorsel" else x for x in orj_pinler(c)]
hx = TakvimHttp()
tdur("takvim: karusel kapagi gorseli", "sembol cercevesi", http=hx)
kontrol("takvim: kapi DUR'unda gonderi yok", not hx.gonderi)
P.pinler = orj_pinler

# takvim CSV kapilari
import tempfile as _tf  # noqa: E402
ham = TAKVIM.read_text(encoding="utf-8").splitlines()


def bozuk(ad, beklenen, satirlar):
    with _tf.TemporaryDirectory() as dz:
        y = Path(dz) / "T.csv"
        y.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
        tdur(f"takvim CSV: {ad}", beklenen, yol=y)


bozuk("eksik satir", "eksik satir", ham[:-1])
bozuk("tekrar satir", "tekrar", ham + [f"154,2027-01-26,10:00,{SATIR[0]['cift']},gorsel"])
bozuk("pilot cifti", "fazla/yanlis", ham + ["154,2027-01-26,10:00,LEO_LIBRA,gorsel"])
bozuk("haric CANCER_LEO gorsel", "fazla/yanlis", ham + ["154,2027-01-26,10:00,CANCER_LEO,gorsel"])
bozuk("CANCER_LEO video eksik", "eksik satir", [r for r in ham if not r.endswith("CANCER_LEO,video")])
bozuk("zaman artan degil", "zaman artan degil", [ham[0], ham[2], ham[1]] + ham[3:])
bozuk("baslik", "basligi", ["sira,tarih,saat,cift"] + [",".join(r.split(",")[:4]) for r in ham[1:]])
bozuk("tur", "tur", ham[:-1] + [ham[-1].replace("video", "reel")])
bozuk("saat bicimi", "bicimi", ham[:1] + [ham[1].replace("12:30", "12.30")] + ham[2:])

# main --takvim
_os.environ["BUFFER_API_KEY"] = ANAHTAR
sys.modules["requests"] = _ty.SimpleNamespace(Session=lambda: TakvimHttp())
with _tf.TemporaryDirectory() as dz:
    yol = Path(dz) / "S.json"
    rc = P.main(["--takvim", str(TAKVIM), "--kuru", "--cikti", str(yol)])
    j = json.loads(yol.read_text(encoding="utf-8"))
kontrol("main --takvim --kuru: rc 0, kip takvim-kuru, anahtar yok", rc == 0 and j["kip"] == "takvim-kuru" and ANAHTAR not in json.dumps(j))

bas = sum(1 for _, k in SONUC if not k)
print(f"\n{len(SONUC) - bas}/{len(SONUC)} PASS")
sys.exit(1 if bas else 0)
