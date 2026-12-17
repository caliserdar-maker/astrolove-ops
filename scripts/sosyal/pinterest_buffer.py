#!/usr/bin/env python3
"""Pinterest pilotu, Buffer GraphQL API uzerinden (KARARLAR_20261216_68; Serdar 16 Ara 2026 "Evet yap").

Bir cift icin iki pin: 1 gorsel pin (Pinterest v6 sembol cercevesi p2, 1000x1500; Merkez 17 Ara: karusel kapagi DEGIL, "?" ve
"Swipe to reveal" Pinterest'te anlamsiz) + 1 video pini (onayli 15 sn video, ilk kare cift kapagi).
Metinler onayli sosyal metin setinden (data/sosyal/metin/SOSYAL_METIN_78.csv, metin_seti):
  gorsel : baslik = pinterest_baslik, aciklama = pinterest_aciklama
  video  : baslik = youtube_baslik (gorselden FARKLI), aciklama = pinterest_video_aciklama (+ muzik atfi, ayara gore)
  pano   : pinterest_pano adli MEVCUT Pinterest panosu (yoksa DUR; pano olusturulmaz)
  link   : ayni ciftin poster78 ilani https://astroloveart.etsy.com/listing/<id>
Kapilar (her biri test_pinterest_buffer.py'de PASS + FAIL):
  - metinde AI cumlesi / ifadesi yok (icerik.ai_cumlesi_bul = AI_METIN_RX + kaldirilan cumle), satilmayan urun ifadesi yok
  - AI / sentetik etiketi GONDERILMEZ (KARARLAR_58): createPost'ta aiAssisted alani hic yok; girdide AI/sentetik adli anahtar DUR
  - girdi semasi: gonderilecek her alan salt okuma introspection'a (CreatePostInput agaci) karsi denetlenir (kuru kipte de);
    iki girdi de gonderimden ONCE denetlenir (yarim gonderi yok)
  - tekrar yok: kanaldaki TUM durumlardaki gonderilerden ayni Etsy ilanina (listing id; alan adi/www/slug/sorgu/sondaki
    / farki onemsiz) giden ayni turde (image/video, harf farki onemsiz) pin varsa o pin ATLANIR, eksik olan gonderilir; ikisi de
    varsa DUR; bilinmeyen varlik turu ya da okunamayan alan DUR. Okuma alanlari canli introspection ile denetlenir (OKUMA_GEREK)
  - medya AI metaverisi (C2PA / JUMBF / XMP / IPTC DigitalSourceType / arac izi) varsa DUR (ai_metaveri)
  - video sha256 = data/sosyal/olcum/K7_OLCUM.json video_sha256[cift]; MP4 marka isom/mp41/mp42/avc1
  - baslik <= 100, aciklama <= 500 karakter; iki pinin basligi ve aciklamasi farkli
  - link poster78 ilani; gorsel = ciftin Pinterest v6 p2 sembol cercevesi (PIN_GORSEL_KALIP); video = onayli setten ve ayni cift (video_kaynak)
  - gunluk ust sinir 10: Istanbul gece yarisindan beri bu Pinterest kanalinda olusturulan gonderi + yeni pin <= 10
  - tek organizasyon, tek bagli (kilitsiz) Pinterest kanali
Kipler: --kuru (varsayilan): yalniz okuma + plan; medya yukleme ve gonderi YOK. Anahtarsiz kuru: kapilar + canli sema.
        --pilot: medya Buffer'a yuklenir (tek istekte dosya, tus), gonderiler shareNow ile olusturulur, sonuc izlenir.
Anahtar: ortam BUFFER_API_KEY (GitHub secret); hicbir cikti, dosya ya da hata metnine yazilmaz (ortak.gizle + temizle).
Takvim (KARARLAR_20261216_78): --takvim data/sosyal/pinterest/BUFFER_TAKVIM.csv [--kuru] [--adet 2] [--erken]
        vadesi gelen (Istanbul saati) ve Buffer'da henuz olmayan satirlari (ilan + tur) sirayla, kosu basina en cok --adet pin
        shareNow ile gonderir. Buffer kuyrugu (ucretsiz plan zamanli gonderi siniri) KULLANILMAZ; zamanlama Actions'tadir.
        --kuru: anahtarla salt okuma (kanal, pano, mevcut pinler, sinirlar), yazim yok. --erken: vadesi gelmemis siradaki satir.
Kullanim: pinterest_buffer.py --cift LEO_LIBRA [--pilot] [--cikti SONUC.json]"""
import csv
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import tempfile
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "yayin"))
import icerik  # noqa: E402
import metin_seti  # noqa: E402
import ortak  # noqa: E402
import video_kaynak  # noqa: E402
from ortak import Hata  # noqa: E402

API = "https://api.buffer.com"
YUKLEME = "https://uploads.buffer.com/uploads"
MEDIA_BASE = os.environ.get("MEDIA_BASE", "https://caliserdar-maker.github.io/astrolove-media").rstrip("/")
GUNLUK_SINIR = 10
BASLIK_MAX, ACIKLAMA_MAX = 100, 500
GORSEL_MAX, VIDEO_MAX = 10 * 1024 * 1024, 100 * 1024 * 1024   # Buffer gorsel 10 MB; tek istek siniri 100 MB
IST = ZoneInfo("Europe/Istanbul")
MEDYA_ONEK = "media:"
MP4_MARKA = {b"isom", b"mp41", b"mp42", b"avc1"}
CIFT_RX = re.compile(r"^[A-Z]+_[A-Z]+$")
PIN_GORSEL_KALIP = "media:pinterest/v6/{a}-and-{b}-zodiac-wall-art-astroloveart-p2.jpg"


def pin_gorseli(cift):
    a, b = cift.lower().split("_", 1)
    return PIN_GORSEL_KALIP.format(a=a, b=b)


# ---------------------------------------------------------------- plan + kapilar (saf)
def pinler(cift):
    if not CIFT_RX.match(cift or ""):
        raise Hata(f"cift bicimi gecersiz: {cift!r}")
    ids = {c: lid for lid, c in icerik.poster78().items()}
    if cift not in ids:
        raise Hata(f"{cift} poster78 ilani degil")
    setler = metin_seti.oku()
    if cift not in setler:
        raise Hata(f"{cift} onayli metin setinde yok")
    s, m = setler[cift], metin_seti.mod()
    link = f"https://astroloveart.etsy.com/listing/{ids[cift]}"
    return [
        {"tur": "gorsel", "cift": cift, "baslik": s["pinterest_baslik"].strip(),
         "aciklama": metin_seti.metin(s, "pinterest_aciklama", m).strip(), "pano": s["pinterest_pano"].strip(),
         "link": link, "medya": pin_gorseli(cift)},
        {"tur": "video", "cift": cift, "baslik": s["youtube_baslik"].strip(),
         "aciklama": metin_seti.metin(s, "pinterest_video_aciklama", m).strip(), "pano": s["pinterest_pano"].strip(),
         "link": link, "medya": video_kaynak.yol(cift)},
    ]


def kapilar(pl):
    """Hata listesi (bos = gecerli)."""
    d = icerik.ayar()
    h = []
    if d.get("_bozuk"):
        return ["icerik ayari okunamadi"]
    rx = d.get("satilmayan_rx") or ""
    if not rx:
        h.append("satilmayan_rx ayarda yok")
    for p in pl:
        ad = p["tur"]
        if not p["baslik"] or len(p["baslik"]) > BASLIK_MAX:
            h.append(f"{ad}: baslik bos ya da {BASLIK_MAX} karakterden uzun ({len(p['baslik'])})")
        if not p["aciklama"] or len(p["aciklama"]) > ACIKLAMA_MAX:
            h.append(f"{ad}: aciklama bos ya da {ACIKLAMA_MAX} karakterden uzun ({len(p['aciklama'])})")
        if not p["pano"]:
            h.append(f"{ad}: pano adi bos")
        metin = "\n".join((p["baslik"], p["aciklama"], p["pano"]))
        ai = icerik.ai_cumlesi_bul(metin, d)
        if ai:
            h.append(f"{ad}: metinde AI cumlesi/ifadesi var: '{ai}'")
        if rx:
            mm = re.search(rx, metin)
            if mm:
                h.append(f"{ad}: satilmayan urun ifadesi: '{mm.group(0)}'")
        lid, lc = icerik.link_cifti(p["link"])
        if not lid or lc != p["cift"]:
            h.append(f"{ad}: link ayni ciftin poster78 ilani degil")
        if ad == "gorsel":
            if p["medya"] != pin_gorseli(p["cift"]) or not p["medya"].startswith(MEDYA_ONEK):
                h.append("gorsel: medya ciftin Pinterest v6 p2 sembol cercevesi degil")
        elif ad == "video":
            vc = video_kaynak.video_cifti(p["medya"])
            if vc is None or "_".join(vc).upper() != p["cift"]:
                h.append(f"video: {video_kaynak.medya_hatasi(p['medya']) or 'onayli setten ve ayni ciftten degil'}")
        else:
            h.append(f"bilinmeyen pin turu {ad}")
    if len(pl) == 2:
        if pl[0]["baslik"].casefold() == pl[1]["baslik"].casefold():
            h.append("gorsel ve video pin basligi ayni")
        if pl[0]["aciklama"].casefold() == pl[1]["aciklama"].casefold():
            h.append("gorsel ve video pin aciklamasi ayni")
    return h


def gonderi_girdisi(p, kanal_id, pano_sid, varlik_id):
    """createPost girdisi. aiAssisted ALANI YOK (AI/sentetik etiketi gonderilmez, KARARLAR_58). Yalniz belgedeki alanlar:
    image {id}; video {id, metadata {thumbnailOffset}} (developers.buffer.com/examples/create-video-post); mode shareNow ve
    needsApproval semada (ShareMode enum; needsApproval NON_NULL zorunlu). Gonderilmeden once sema_dogrula ile denetlenir."""
    if p["tur"] == "gorsel":
        varlik = {"image": {"id": varlik_id}}
    else:
        varlik = {"video": {"id": varlik_id, "metadata": {"thumbnailOffset": 0}}}
    return {"text": p["aciklama"], "channelId": kanal_id, "schedulingType": "automatic", "mode": "shareNow",
            "needsApproval": False, "assets": [varlik],
            "metadata": {"pinterest": {"title": p["baslik"], "url": p["link"], "boardServiceId": pano_sid}}}


AI_SOZCUK = {"ai", "synthetic", "generated", "artificial", "genai"}
SOZCUK_RX = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|[0-9]+")


def _ai_anahtar(k):
    """camelCase / snake_case anahtar sozcuklere bolunur (isAiGenerated, ai_assisted, containsSyntheticMedia yakalanir;
    thumbnailOffset, email, details yakalanmaz)."""
    return any(t.lower() in AI_SOZCUK for t in SOZCUK_RX.findall(k))


def ai_anahtarlari(girdi):
    """Girdi agacindaki AI/sentetik isaretli anahtar adlari (bos = temiz)."""
    out = []
    if isinstance(girdi, dict):
        for k, v in girdi.items():
            if _ai_anahtar(k):
                out.append(k)
            out += ai_anahtarlari(v)
    elif isinstance(girdi, list):
        for v in girdi:
            out += ai_anahtarlari(v)
    return out


SKALER = {"Boolean": bool, "Int": int, "Float": (int, float)}


def sema_hatalari(deger, tip, turu_al, yol="input"):
    """Salt okuma introspection'a karsi girdi denetimi. tip: {kind, name, ofType}; turu_al(ad) -> __type kaydi."""
    if tip["kind"] == "NON_NULL":
        if deger is None:
            return [f"{yol}: zorunlu alan bos"]
        return sema_hatalari(deger, tip["ofType"], turu_al, yol)
    if deger is None:
        return []
    if tip["kind"] == "LIST":
        if not isinstance(deger, list):
            return [f"{yol}: liste degil"]
        return [h for i, v in enumerate(deger) for h in sema_hatalari(v, tip["ofType"], turu_al, f"{yol}[{i}]")]
    t = turu_al(tip["name"])
    if not t:
        return [f"{yol}: tur {tip['name']} semada yok"]
    if t["kind"] == "INPUT_OBJECT":
        if not isinstance(deger, dict):
            return [f"{yol}: nesne degil"]
        alan = {f["name"]: f["type"] for f in t.get("inputFields") or []}
        h = [f"{yol}.{k}: semada yok ({tip['name']})" for k in deger if k not in alan]
        h += [f"{yol}.{k}: zorunlu alan eksik" for k, ft in alan.items() if ft["kind"] == "NON_NULL" and k not in deger]
        for k, v in deger.items():
            if k in alan:
                h += sema_hatalari(v, alan[k], turu_al, f"{yol}.{k}")
        return h
    if t["kind"] == "ENUM":
        ok = {e["name"] for e in t.get("enumValues") or []}
        return [] if deger in ok else [f"{yol}: {deger!r} {tip['name']} degeri degil"]
    if t["kind"] == "SCALAR":
        bek = SKALER.get(tip["name"], str)
        if isinstance(deger, bool) and bek is not bool:
            return [f"{yol}: {tip['name']} bekleniyor"]
        return [] if isinstance(deger, bek) else [f"{yol}: {tip['name']} bekleniyor"]
    return [f"{yol}: girdi turu degil ({t['kind']})"]


# ---------------------------------------------------------------- okuma semasi (tekrar korumasi ve izleme bu alanlara dayanir)
# Olculen sema: data/sosyal/buffer/SEMA_OKUMA_20261216.json (salt okuma introspection). Kosuda CANLI introspection ile denetlenir;
# eksik tur / alan / arguman / enum degeri / birlesim uyesi -> DUR (sessiz varsayim yok).
OKUMA_GEREK = {
    "Query": {"alan": ["account", "channels", "posts", "post", "assets"], "arg": {"posts": ["first", "after", "input"]}},
    "Account": {"alan": ["organizations"]}, "Organization": {"alan": ["id"]},
    "Channel": {"alan": ["id", "service", "name", "isDisconnected", "isLocked", "metadata"]},
    "ChannelMetadata": {"olasi": ["PinterestMetadata"]}, "PinterestMetadata": {"alan": ["boards"]},
    "PinterestBoard": {"alan": ["serviceId", "name"]}, "Service": {"deger": ["pinterest"]},
    "PostsInput": {"girdi": ["organizationId", "filter"]},
    "PostsFiltersInput": {"girdi": ["channelIds", "status", "createdAt"]}, "DateTimeComparator": {"girdi": ["start"]},
    "PostStatus": {"deger": ["sent", "error"]},
    "PostsResults": {"alan": ["edges", "pageInfo"]}, "PostsEdge": {"alan": ["node"]},
    "PaginationPageInfo": {"alan": ["hasNextPage", "endCursor"]},
    "Post": {"alan": ["id", "status", "assets", "metadata", "externalLink", "error"]},
    "Asset": {"alan": ["type", "id", "status"]}, "AssetType": {"deger": ["image", "video"]},
    "PostMetadata": {"olasi": ["PinterestPostMetadata"]}, "PinterestPostMetadata": {"alan": ["url"]},
    "PostPublishingError": {"alan": ["message"]}, "PostInput": {"girdi": ["id"]},
    "AssetsInput": {"girdi": ["organizationId", "ids"]}, "AssetsConnection": {"alan": ["edges"]},
    "AssetsEdge": {"alan": ["node"]}, "AssetStatus": {"deger": ["ready", "failed"]},
    "Mutation": {"alan": ["createPost"]}, "PostActionPayload": {"olasi": ["PostActionSuccess"]},
    "PostActionSuccess": {"alan": ["post"]}, "MutationError": {"alan": ["message"]},
}
LISTING_RX = re.compile(r"(?i)^https?://(?:[a-z0-9-]+\.)*etsy\.com/(?:[a-z]{2}(?:-[a-z]{2})?/)?listing/([0-9]+)(?:[/?#].*)?$")
TUR_ESLE = {"gorsel": "image", "video": "video"}


def listing_id(url):
    """Etsy ilan no (alan adi, www, magaza alt alani, buyuk/kucuk harf, dil yolu, slug, sondaki /, sorgu ve #'ten bagimsiz)."""
    m = LISTING_RX.match((url or "").strip())
    return m.group(1) if m else None


def okuma_hatalari(turu_al):
    h = []
    for ad, g in OKUMA_GEREK.items():
        t = turu_al(ad)
        if not t:
            h.append(f"{ad} semada yok")
            continue
        alan = {f["name"]: f for f in t.get("fields") or []}
        girdi = {f["name"] for f in t.get("inputFields") or []}
        h += [f"{ad}.{a} yok" for a in g.get("alan", []) if a not in alan]
        h += [f"{ad}.{a} (girdi) yok" for a in g.get("girdi", []) if a not in girdi]
        deger = {e["name"] for e in t.get("enumValues") or []}
        h += [f"{ad} degeri {d} yok" for d in g.get("deger", []) if d not in deger]
        olasi = {x["name"] for x in t.get("possibleTypes") or []}
        h += [f"{ad} uyesi {o} yok" for o in g.get("olasi", []) if o not in olasi]
        for a, argler in g.get("arg", {}).items():
            var = {x["name"] for x in (alan.get(a) or {}).get("args") or []}
            h += [f"{ad}.{a}({x}) yok" for x in argler if x not in var]
    return h


# ---------------------------------------------------------------- medya AI metaverisi (Serdar: hicbir gonderide AI etiketi yok)
# Pinterest C2PA / IPTC DigitalSourceType gorunce kendiliginden "AI modified" etiketi koyar. Gorselde SOS oncesi basliklar, MP4'te
# mdat disindaki tum kutular taranir; bulunursa DUR (metaveri soyulmaz, onayli dosya degismez).
AI_META_DESEN = [b"c2pa", b"jumb", b"digitalsourcetype", b"trainedalgorithmicmedia", b"xmpmeta", b"ns.adobe.com/xap",
                 b"cai.manifest", b"contentcredentials", b"synthid", b"openai", b"midjourney", b"dall-e", b"dall\xc2\xb7e",
                 b"stable diffusion", b"stablediffusion", b"firefly", b"made with ai", b"ai generated", b"ai-generated"]
MP4_UUID_AI = {bytes.fromhex("d8fec3d61b0e483c92975828877ec481"): "C2PA uuid", bytes.fromhex("be7acfcb97a942e89c71999491e3afac"): "XMP uuid"}


def _desen(b):
    k = b.lower()
    return [d.decode("utf-8", "replace") for d in AI_META_DESEN if d in k]


def ai_metaveri(yol, tur):
    """Bulunan AI / kaynak metaverisi isaretleri (bos = temiz). Okunamayan yapi da isaret sayilir (fail closed)."""
    v = Path(yol).read_bytes()
    out = []
    if tur == "gorsel":
        i = 2
        while True:
            if i + 4 > len(v) or v[i] != 0xFF:
                return out + ["JPEG basligi okunamadi"]
            m = v[i + 1]
            if m == 0xDA:                                   # SOS: goruntu verisi basliyor
                return out
            if m in (0x01,) or 0xD0 <= m <= 0xD7:
                i += 2
                continue
            n = int.from_bytes(v[i + 2:i + 4], "big")
            seg = v[i + 4:i + 2 + n]
            if m == 0xEB:
                out.append("APP11 (JUMBF/C2PA)")
            if m == 0xE1 and seg.startswith(b"http://ns.adobe.com/xap/1.0/"):
                out.append("XMP (APP1)")
            out += [f"{d} (segment 0x{m:02X})" for d in _desen(seg)]
            i += 2 + n
    i = 0
    while i < len(v):
        if i + 8 > len(v):
            return out + ["MP4 kutu yapisi okunamadi"]
        n, tip = int.from_bytes(v[i:i + 4], "big"), v[i + 4:i + 8]
        bas = 8
        if n == 1:
            n, bas = int.from_bytes(v[i + 8:i + 16], "big"), 16
        elif n == 0:
            n = len(v) - i
        if n < bas or i + n > len(v):
            return out + ["MP4 kutu yapisi okunamadi"]
        if tip in (b"c2pa", b"jumb", b"XMP_"):
            out.append(f"{tip.decode('latin-1')} kutusu")
        if tip == b"uuid" and v[i + bas:i + bas + 16] in MP4_UUID_AI:
            out.append(MP4_UUID_AI[v[i + bas:i + bas + 16]])
        if tip != b"mdat":
            out += [f"{d} ({tip.decode('latin-1')} kutusu)" for d in _desen(v[i + bas:i + n])]
        i += n
    return out


# ---------------------------------------------------------------- API anahtari
# Pilot 49890215200 (16 Ara): anahtarli ilk istek UnicodeEncodeError ile gitmedi; secret degerinde latin-1 disi gorunmez karakter
# (BOM / sifir genislikli) oldugu cikarimi. HTTP basligi ASCII olmali; gorunmez karakterler atilir, kalan ASCII disi DUR.
GORUNMEZ = "\ufeff\u200b\u200c\u200d\u2060\u00a0"


def anahtar_temizle(anahtar):
    """Bas/son bosluk ve gorunmez karakterler (BOM, sifir genislikli, NBSP) atilir. ASCII disi ya da bosluk/kontrol karakteri
    kalirsa DUR; hata metninde DEGER YOK, yalniz konum ve Unicode kategorisi. Bos -> ''."""
    if not anahtar:
        return ""
    ortak.gizle(anahtar)
    a = "".join(c for c in anahtar if c not in GORUNMEZ).strip()
    kotu = [(i, unicodedata.category(c)) for i, c in enumerate(a) if not (c.isascii() and c.isprintable() and not c.isspace())]
    if kotu:
        raise Hata(f"BUFFER_API_KEY gecersiz karakter iceriyor (uzunluk {len(a)}; konum/kategori {kotu[:3]}); secret yeniden kaydedilmeli")
    if a != anahtar:
        ortak.log(f"BUFFER_API_KEY: {len(anahtar) - len(a)} gorunmez/bosluk karakteri atildi (deger yazilmaz)")
    ortak.gizle(a)
    return a


# ---------------------------------------------------------------- Buffer istemcisi
class Buffer:
    TIP = "kind name ofType{kind name ofType{kind name ofType{kind name ofType{kind name}}}}"

    def __init__(self, http, anahtar=None):
        """anahtar None: yalniz kimliksiz salt okuma introspection (anahtarsiz kuru is)."""
        if anahtar:
            ortak.gizle(anahtar)
        self.http, self._a = http, anahtar
        self._tur = {}

    def tur(self, ad):
        """Salt okuma introspection (__type), onbellekli."""
        if ad not in self._tur:
            q = ("query($n:String!){__type(name:$n){kind name enumValues{name} possibleTypes{name} inputFields{name type{%s}} "
                 "fields{name args{name}}}}" % self.TIP)
            self._tur[ad] = self.gql(q, {"n": ad}, kimlik=False)["__type"]
        return self._tur[ad]

    def okuma_dogrula(self):
        h = okuma_hatalari(self.tur)
        if h:
            raise Hata("okuma semasi: " + " | ".join(h[:10]))

    def sema_dogrula(self, girdiler):
        h = []
        for i, g in enumerate(girdiler):
            h += sema_hatalari(g, {"kind": "NON_NULL", "ofType": {"kind": "INPUT_OBJECT", "name": "CreatePostInput"}},
                               self.tur, f"pin{i + 1}")
        if h:
            raise Hata("sema: " + " | ".join(h[:10]))

    def _h(self, **ek):
        if not self._a:
            raise Hata("BUFFER_API_KEY yok")
        return {"Authorization": f"Bearer {self._a}", **ek}

    def gql(self, sorgu, degisken=None, yazim=False, kimlik=True):
        bas = {"Content-Type": "application/json"}
        if kimlik or self._a:
            bas = self._h(**bas)
        try:
            r = self.http.post(API, json={"query": sorgu, "variables": degisken or {}}, headers=bas, timeout=ortak.HTTP_TIMEOUT)
        except UnicodeEncodeError:
            raise Hata("Buffer API istegi gonderilemedi: basliklarda ASCII disi karakter (istek gitmedi)") from None
        except Exception as e:  # noqa: BLE001
            raise Hata(f"Buffer API istegi basarisiz ({type(e).__name__})", belirsiz=yazim) from None
        if r.status_code == 429:
            raise Hata("Buffer API hiz siniri (429)")
        try:
            j = r.json()
        except ValueError:
            raise Hata(f"Buffer API HTTP {r.status_code}, JSON degil", belirsiz=yazim) from None
        if not isinstance(j, dict):
            raise Hata(f"Buffer API HTTP {r.status_code}, beklenmeyen yanit", belirsiz=yazim)
        if j.get("errors"):
            raise Hata("Buffer API hatasi: " + "; ".join(str(e.get("message"))[:200] for e in j["errors"]))
        if r.status_code != 200 or not isinstance(j.get("data"), dict):
            raise Hata(f"Buffer API HTTP {r.status_code}", belirsiz=yazim)
        return j["data"]

    def org(self):
        o = self.gql("query{account{organizations{id name}}}")["account"]["organizations"]
        if len(o) != 1:
            raise Hata(f"{len(o)} organizasyon (tam 1 bekleniyor)")
        return o[0]["id"]

    def pinterest_kanali(self, org):
        q = ("query($o:OrganizationId!){channels(input:{organizationId:$o}){id service name isDisconnected isLocked "
             "metadata{... on PinterestMetadata{boards{serviceId name}}}}}")
        k = [c for c in self.gql(q, {"o": org})["channels"] if c["service"] == "pinterest"]
        if len(k) != 1:
            raise Hata(f"{len(k)} Pinterest kanali (tam 1 bekleniyor)")
        if k[0]["isDisconnected"] or k[0]["isLocked"]:
            raise Hata("Pinterest kanali kopuk ya da kilitli")
        return k[0]

    def _durumlar(self):
        return sorted(e["name"] for e in self.tur("PostStatus")["enumValues"])

    def kanal_pinleri(self, org, kanal_id):
        """Kanaldaki TUM durumlardaki (PostStatus enumunun hepsi acikca istenir) gonderiler, Etsy ilan no'suna gore:
        ({lid: {"image": [(post_id, durum)], "video": [...], "bilinmeyen": [post_id]}}, okunan gonderi sayisi).
        Okunamayan alan -> DUR. Etsy ilanina gitmeyen gonderi yok sayilir."""
        q = ("query($i:PostsInput!,$a:String){posts(first:100,after:$a,input:$i){edges{node{id status assets{type} "
             "metadata{__typename ... on PinterestPostMetadata{url}}}}pageInfo{hasNextPage endCursor}}}")
        filtre = {"channelIds": [kanal_id], "status": self._durumlar()}
        out, imlec, sayi = {}, None, 0
        for _ in range(50):
            d = self.gql(q, {"i": {"organizationId": org, "filter": filtre}, "a": imlec})["posts"]
            for e in d["edges"]:
                n = e.get("node") or {}
                sayi += 1
                if not all(k in n for k in ("id", "status", "assets", "metadata")):
                    raise Hata(f"gonderi alanlari okunamadi ({n.get('id')}); tekrar korumasi kurulamadi")
                lid = listing_id((n["metadata"] or {}).get("url"))
                if not lid:
                    continue
                kayit = out.setdefault(lid, {"image": [], "video": [], "bilinmeyen": []})
                turler = [str((a or {}).get("type") or "").strip().lower() for a in n["assets"] or []]
                if not turler or any(t not in ("image", "video") for t in turler):
                    kayit["bilinmeyen"].append(n["id"])
                    continue
                for t in set(turler):
                    kayit[t].append((n["id"], n["status"]))
            if not d["pageInfo"]["hasNextPage"]:
                return out, sayi
            imlec = d["pageInfo"]["endCursor"]
            if not imlec:
                raise Hata("sayfa imleci yok; tekrar korumasi okunamadi")
        raise Hata("kanal gonderileri 5000'den fazla, tekrar korumasi okunamadi")

    def mevcut_pinler(self, org, kanal_id, lid):
        """Ayni Etsy ilanina giden gonderiler ({"image"|"video": [(post_id, durum)]}, okunan sayi). Bilinmeyen varlik turu DUR."""
        hepsi, sayi = self.kanal_pinleri(org, kanal_id)
        k = hepsi.get(lid) or {"image": [], "video": [], "bilinmeyen": []}
        if k["bilinmeyen"]:
            raise Hata(f"ayni ilana giden gonderi {k['bilinmeyen'][0]} varlik turu bilinmiyor; DUR")
        return {"image": k["image"], "video": k["video"]}, sayi

    def sinirlar(self):
        """Organizasyon plan sinirlari (bilgi; okunamazsa None). Takvim Buffer kuyrugunu kullanmaz (shareNow)."""
        try:
            o = self.gql("query{account{organizations{id limits{scheduledPosts channels}}}}")["account"]["organizations"]
            return o[0].get("limits") if len(o) == 1 else None
        except Hata:
            return None

    def bugun_sayisi(self, org, kanal_id, simdi):
        bas = simdi.astimezone(IST).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
        q = ("query($i:PostsInput!){posts(first:100,input:$i){edges{node{id status}}pageInfo{hasNextPage}}}")
        d = self.gql(q, {"i": {"organizationId": org, "filter": {"channelIds": [kanal_id], "status": self._durumlar(),
                                                                "createdAt": {"start": bas.isoformat().replace("+00:00", "Z")}}}})
        if d["posts"]["pageInfo"]["hasNextPage"]:
            raise Hata("bugunku gonderi sayisi 100'den fazla")
        return len(d["posts"]["edges"])

    def yukle(self, org, yol, ad):
        """Tek istekte tus yuklemesi. Yanit bicimi resmi belgeden (https://developers.buffer.com/guides/hosting-media.md,
        "Upload a file in one request", 16 Ara 2026 okundu): "When every byte arrives, the upload is finished and the reply is
        201 Created with the asset" (govde JSON: id, type, mimeType, size, status, source, thumbnail); Location basligi tus
        adresidir, varlik id'si degildir ("keep the asset id instead"). Govde JSON degilse ya da id yoksa DUR (Location
        varsa metinde belirtilir: yukleme bitmis, varlik id'si okunamamis olabilir)."""
        boy = Path(yol).stat().st_size
        meta = ",".join(f"{k} {base64.b64encode(v.encode()).decode()}" for k, v in (("filename", ad), ("organizationId", org)))
        try:
            with open(yol, "rb") as f:
                r = self.http.post(YUKLEME, data=f, timeout=600, headers=self._h(**{
                    "Tus-Resumable": "1.0.0", "Content-Type": "application/offset+octet-stream",
                    "Upload-Length": str(boy), "Upload-Metadata": meta}))
        except Exception as e:  # noqa: BLE001
            raise Hata(f"yukleme istegi basarisiz ({type(e).__name__})") from None
        bas = getattr(r, "headers", None) or {}
        if r.status_code == 429:
            raise Hata(f"yukleme hiz siniri (429, Retry-After {bas.get('Retry-After', '?')})")
        if r.status_code not in (200, 201):
            raise Hata(f"yukleme HTTP {r.status_code}: {r.text[:200]}")
        konum = " (Location basligi var: yukleme bitmis, varlik id'si okunamadi; Buffer'da sahipsiz varlik kalabilir)" \
            if bas.get("Location") else ""
        try:
            a = r.json()
        except ValueError:
            raise Hata(f"yukleme yaniti JSON degil (HTTP {r.status_code}){konum}") from None
        if not isinstance(a, dict) or not a.get("id"):
            raise Hata(f"yukleme yaniti varlik id'si icermiyor{konum}")
        bek = 5
        for _ in range(8):
            if a.get("status") == "ready":
                return a["id"]
            if a.get("status") == "failed":
                raise Hata(f"varlik islenemedi: {ad}")
            time.sleep(bek)
            bek = min(bek * 2, 60)
            e = self.gql("query($i:AssetsInput!){assets(input:$i){edges{node{id status}}}}",
                         {"i": {"organizationId": org, "ids": [a["id"]]}})["assets"]["edges"]
            a = e[0]["node"] if e else {"id": a["id"], "status": "?"}
        raise Hata(f"varlik hazir olmadi: {ad}")

    def gonder(self, girdi):
        q = ("mutation($i:CreatePostInput!){createPost(input:$i){__typename ... on PostActionSuccess{post{id status}} "
             "... on MutationError{message}}}")
        d = self.gql(q, {"i": girdi}, yazim=True)["createPost"]
        if not isinstance(d, dict) or d.get("__typename") != "PostActionSuccess":
            raise Hata(f"createPost {(d or {}).get('__typename')}: {(d or {}).get('message')}")
        return d["post"]["id"]

    def durum(self, pid):
        q = "query($i:PostInput!){post(input:$i){id status externalLink error{message}}}"
        return self.gql(q, {"i": {"id": pid}})["post"]


# ---------------------------------------------------------------- medya
def medya_indir(http, p, dizin):
    if p["tur"] == "gorsel":
        url = f"{MEDIA_BASE}/{p['medya'][len(MEDYA_ONEK):]}"
        r = http.get(url, timeout=ortak.HTTP_TIMEOUT)
        if r.status_code != 200:
            raise Hata(f"gorsel indirilemedi HTTP {r.status_code}")
        hedef = Path(dizin) / Path(p["medya"]).name
        hedef.write_bytes(r.content)
    else:
        hedef = Path(dizin) / Path(p["medya"]).name
        ortak.drive_indir(p["medya"], hedef)
    b = hedef.read_bytes()[:12]
    boy = hedef.stat().st_size
    if p["tur"] == "gorsel" and (not b.startswith(b"\xff\xd8\xff") or boy > GORSEL_MAX):
        raise Hata(f"gorsel JPEG degil ya da {GORSEL_MAX} bayttan buyuk")
    if p["tur"] == "video":
        if b[4:8] != b"ftyp" or b[8:12] not in MP4_MARKA or boy > VIDEO_MAX:
            raise Hata(f"video MP4 degil ya da {VIDEO_MAX} bayttan buyuk")
        bek = video_sha(p["cift"])
        if hashlib.sha256(hedef.read_bytes()).hexdigest() != bek:
            raise Hata("video sha256 onayli setin olcum kaydindan (K7_OLCUM video_sha256) farkli")
    am = ai_metaveri(hedef, p["tur"])
    if am:
        raise Hata(f"{p['tur']} medyasinda AI/kaynak metaverisi: {sorted(set(am))[:5]} (Pinterest AI etiketi koyar)")
    return hedef


def video_sha(cift):
    try:
        d = json.loads((icerik.KOK / "data/sosyal/olcum/K7_OLCUM.json").read_text())
        return d["video_sha256"][cift]
    except (OSError, ValueError, KeyError, TypeError):
        raise Hata(f"onayli video sha256 kaydi okunamadi ({cift})") from None


# ---------------------------------------------------------------- akis
YER_TUTUCU = "0" * 24


def calis(cift, pilot, http, anahtar, simdi=None, bekle=time.sleep, izle_sn=300, kaydet=lambda s: None):
    """kaydet(sonuc): plan hazir olunca, her createPost'tan hemen sonra ve sonda cagrilir (kismi sonuc kaybolmaz).
    Anahtarsiz kuru: kapilar + canli okuma/girdi semasi denetimi (kimliksiz introspection); hesap, kanal, pano, tekrar ve
    gunluk sayi pilot isinde yazimdan ONCE okunur. Pilot anahtarsiz calismaz."""
    simdi = simdi or datetime.now(timezone.utc)
    anahtar = anahtar_temizle(anahtar)
    pl = pinler(cift)
    h = kapilar(pl)
    if h:
        raise Hata("kapi: " + " | ".join(h))
    b = Buffer(http, anahtar or None)
    b.okuma_dogrula()
    sonuc = {"cift": cift, "kip": "pilot" if pilot else "kuru",
             "pinler": [{k: p[k] for k in ("tur", "baslik", "aciklama", "link", "medya")} for p in pl]}

    def denetle(kanal_id, pano_sid, idler):
        girdi = [gonderi_girdisi(p, kanal_id, pano_sid, i) for p, i in zip(pl, idler)]
        b.sema_dogrula(girdi)
        ai = [k for g in girdi for k in ai_anahtarlari(g)]
        if ai:
            raise Hata(f"girdide AI/sentetik isaretli alan var: {ai}")
        return girdi

    if not anahtar:
        if pilot:
            raise Hata("BUFFER_API_KEY yok (pilot anahtar ister)")
        denetle(YER_TUTUCU, YER_TUTUCU, [YER_TUTUCU] * len(pl))
        sonuc["hesap_okuma"] = "atlandi: anahtarsiz kuru (kanal, pano, tekrar, gunluk sayi pilot isinde yazimdan once)"
        kaydet(sonuc)
        return sonuc
    org = b.org()
    kanal = b.pinterest_kanali(org)
    panolar = [x for x in ((kanal.get("metadata") or {}).get("boards") or [])
               if x["name"].strip().casefold() == pl[0]["pano"].casefold()]
    if len(panolar) != 1:
        raise Hata(f"pano '{pl[0]['pano']}' Pinterest'te {len(panolar)} adet (tam 1 olmali; pano olusturulmaz)")
    lid = listing_id(pl[0]["link"])
    var, okunan = b.mevcut_pinler(org, kanal["id"], lid)
    gidecek = []
    for p, s in zip(pl, sonuc["pinler"]):
        ayni = var[TUR_ESLE[p["tur"]]]
        if ayni:
            s["atlandi"] = f"bu ilan icin {TUR_ESLE[p['tur']]} pin Buffer'da zaten var: {ayni[0][0]} ({ayni[0][1]})"
        else:
            gidecek.append((p, s))
    sonuc.update(kanal=kanal["name"], pano=panolar[0]["name"], okunan_gonderi=okunan,
                 eslesen={k: [x[0] for x in v] for k, v in var.items()})
    if not gidecek:
        kaydet(sonuc)
        raise Hata("iki pin de bu ilan icin Buffer'da zaten var; gonderilecek pin yok")
    sayi = b.bugun_sayisi(org, kanal["id"], simdi)
    sonuc["bugun_onceki"] = sayi
    if sayi + len(gidecek) > GUNLUK_SINIR:
        raise Hata(f"gunluk ust sinir: bugun {sayi} + {len(gidecek)} > {GUNLUK_SINIR}")
    denetle(kanal["id"], panolar[0]["serviceId"], [YER_TUTUCU] * len(pl))   # kuru kipte de; yuklemeden ONCE
    kaydet(sonuc)
    if not pilot:
        return sonuc
    with tempfile.TemporaryDirectory() as dz:
        yerel = [medya_indir(http, p, dz) for p, _ in gidecek]   # once medya indirilip denetlenir (sha, AI metaverisi)
        for (p, s), y in zip(gidecek, yerel):
            s["medya_sha256"] = hashlib.sha256(y.read_bytes()).hexdigest()
            s["ai_metaveri"] = "yok"
        varlik = [b.yukle(org, y, y.name) for y in yerel]         # sonra hepsi yuklenir; hata olursa hic pin yok
        for (p, s), vid in zip(gidecek, varlik):
            s["post_id"] = b.gonder(gonderi_girdisi(p, kanal["id"], panolar[0]["serviceId"], vid))
            ortak.log(f"{p['tur']} pin olusturuldu: {s['post_id']}")
            kaydet(sonuc)
    son = time.monotonic() + izle_sn
    while True:
        for _, s in gidecek:
            if s.get("durum") in ("sent", "error"):
                continue
            d = b.durum(s["post_id"])
            s.update(durum=d["status"], pin_link=d.get("externalLink"), hata=(d.get("error") or {}).get("message"))
        if all(s.get("durum") in ("sent", "error") for _, s in gidecek) or time.monotonic() > son:
            break
        bekle(15)
    kaydet(sonuc)
    return sonuc


# ---------------------------------------------------------------- takvim (KARARLAR_20261216_78)
TAKVIM_ALAN = ["sira", "tarih", "saat", "cift", "tur"]
PILOT_CIFT = "LEO_LIBRA"          # pilot (run 49899073067) iki pini zaten gonderdi; takvimde yok
TAKVIM_HARIC = {("CANCER_LEO", "gorsel")}   # Merkez 17 Ara: ilanda 16-17 Ara'da acilmis 2 "Combined Zodiac Symbol" pini var
TAKVIM_ADET_MAX = 4               # kosu basina ust sinir (yetisme dahil)
PIN_ARASI_SN = 90                 # ardisik shareNow pinleri arasi bekleme (inceleme DUSUK-2)
TARIH_RX, SAAT_RX = re.compile(r"^2[0-9]{3}-[01][0-9]-[0-3][0-9]$"), re.compile(r"^[0-2][0-9]:[0-5][0-9]$")


def takvim_oku(yol):
    """Takvim satirlari (sira, zaman (UTC), cift, tur). Kapilar: baslik, bicim, sira 1..N artan, zaman artan ve tekrarsiz,
    her poster78 cifti (pilot haric) tam bir gorsel + bir video satiri (TAKVIM_HARIC disinda), pilot cifti yok. Hata -> DUR."""
    with open(yol, encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        if r.fieldnames != TAKVIM_ALAN:
            raise Hata(f"takvim basligi {r.fieldnames} (beklenen {TAKVIM_ALAN})")
        satir = list(r)
    out, h, gorulen, onceki = [], [], set(), None
    for n, x in enumerate(satir, 1):
        if x["sira"] != str(n):
            h.append(f"satir {n}: sira {x['sira']!r}")
        if not TARIH_RX.match(x["tarih"] or "") or not SAAT_RX.match(x["saat"] or ""):
            h.append(f"satir {n}: tarih/saat bicimi")
            continue
        try:
            z = datetime.strptime(f"{x['tarih']} {x['saat']}", "%Y-%m-%d %H:%M").replace(tzinfo=IST).astimezone(timezone.utc)
        except ValueError:
            h.append(f"satir {n}: gecersiz tarih/saat")
            continue
        if onceki and z <= onceki:
            h.append(f"satir {n}: zaman artan degil")
        onceki = z
        if x["tur"] not in ("gorsel", "video"):
            h.append(f"satir {n}: tur {x['tur']!r}")
        if (x["cift"], x["tur"]) in gorulen:
            h.append(f"satir {n}: {x['cift']} {x['tur']} tekrar")
        gorulen.add((x["cift"], x["tur"]))
        out.append({"sira": n, "zaman": z, "tarih": x["tarih"], "saat": x["saat"], "cift": x["cift"], "tur": x["tur"]})
    ciftler = set(icerik.poster78().values()) - {PILOT_CIFT}
    bek = {(c, t) for c in ciftler for t in ("gorsel", "video")} - TAKVIM_HARIC
    if gorulen - bek:
        h.append(f"takvimde fazla/yanlis satir: {sorted(gorulen - bek)[:3]}")
    if bek - gorulen:
        h.append(f"takvimde eksik satir: {sorted(bek - gorulen)[:3]} (toplam {len(bek - gorulen)})")
    if h:
        raise Hata("takvim: " + " | ".join(h[:8]))
    return out


def takvim_calis(yol, kuru, http, anahtar, adet=2, erken=False, simdi=None, bekle=time.sleep, izle_sn=300,
                 kaydet=lambda s: None):
    """Vadesi gelen (erken: siradaki) ve Buffer'da ayni ilan + turde pini olmayan satirlar sirayla, en cok `adet` pin.
    Her pin oncesi ciftin iki pini birlikte kapilardan gecer (pilotla ayni kapilar). Gunluk ust sinir 10 aynen."""
    simdi = simdi or datetime.now(timezone.utc)
    if not 1 <= adet <= TAKVIM_ADET_MAX:
        raise Hata(f"adet 1..{TAKVIM_ADET_MAX} olmali")
    anahtar = anahtar_temizle(anahtar)
    if not anahtar:
        raise Hata("BUFFER_API_KEY yok (takvim anahtar ister)")
    satirlar = takvim_oku(yol)
    b = Buffer(http, anahtar)
    b.okuma_dogrula()
    org = b.org()
    kanal = b.pinterest_kanali(org)
    pano_adi = {pinler(x["cift"])[0]["pano"].casefold() for x in satirlar}
    if len(pano_adi) != 1:
        raise Hata(f"takvim tek panoya gitmeli, metin setinde {len(pano_adi)} pano")
    panolar = [x for x in ((kanal.get("metadata") or {}).get("boards") or []) if x["name"].strip().casefold() in pano_adi]
    if len(panolar) != 1:
        raise Hata(f"pano Pinterest'te {len(panolar)} adet (tam 1 olmali; pano olusturulmaz)")
    var, okunan = b.kanal_pinleri(org, kanal["id"])
    ids = {c: lid for lid, c in icerik.poster78().items()}
    bekleyen, gonderilmis, vadeli, hatali = [], 0, 0, []
    for x in satirlar:
        k = var.get(ids[x["cift"]]) or {"image": [], "video": [], "bilinmeyen": []}
        if k["bilinmeyen"]:
            raise Hata(f"{x['cift']} ilanina giden gonderi {k['bilinmeyen'][0]} varlik turu bilinmiyor; DUR")
        if x["zaman"] <= simdi:
            vadeli += 1
        if k[TUR_ESLE[x["tur"]]]:
            gonderilmis += 1
            # hata durumundaki pin yeniden denenmez (tekrar riski); her kosunun sonucunda ayrica listelenir (inceleme ORTA-2)
            hatali += [f"{x['sira']} {x['cift']} {x['tur']} {pid}" for pid, d in k[TUR_ESLE[x["tur"]]] if d == "error"]
            continue
        if x["zaman"] <= simdi or erken:
            bekleyen.append(x)
    sayi = b.bugun_sayisi(org, kanal["id"], simdi)
    kalan_gun = max(0, GUNLUK_SINIR - sayi)
    secilen = bekleyen[:min(adet, kalan_gun)]
    sonuc = {"kip": "takvim-kuru" if kuru else "takvim", "simdi_utc": simdi.isoformat(), "kanal": kanal["name"],
             "pano": panolar[0]["name"], "satir": len(satirlar), "vadesi_gelen": vadeli, "buffer_da_olan": gonderilmis,
             "bekleyen_vadeli": len([x for x in bekleyen if x["zaman"] <= simdi]), "okunan_gonderi": okunan,
             "bugun_onceki": sayi, "sinirlar": b.sinirlar(), "buffer_hata": hatali,
             "siradaki": [f"{x['sira']} {x['tarih']} {x['saat']} {x['cift']} {x['tur']}" for x in satirlar
                          if x["zaman"] > simdi and not (var.get(ids[x["cift"]]) or {}).get(TUR_ESLE[x["tur"]])][:4],
             "pinler": []}
    if bekleyen and not kalan_gun:
        sonuc["not"] = f"gunluk ust sinir {GUNLUK_SINIR} doldu; bekleyenler yarin"
    for x in secilen:
        pl = pinler(x["cift"])
        h = kapilar(pl)
        if h:
            raise Hata(f"{x['cift']} kapi: " + " | ".join(h))
        p = next(q for q in pl if q["tur"] == x["tur"])
        girdi = gonderi_girdisi(p, kanal["id"], panolar[0]["serviceId"], YER_TUTUCU)
        b.sema_dogrula([girdi])
        if ai_anahtarlari(girdi):
            raise Hata(f"girdide AI/sentetik isaretli alan var: {ai_anahtarlari(girdi)}")
        sonuc["pinler"].append({"sira": x["sira"], "cift": x["cift"], "plan": f"{x['tarih']} {x['saat']}",
                                **{k: p[k] for k in ("tur", "baslik", "link", "medya")}})
    kaydet(sonuc)
    if kuru or not secilen:
        return sonuc
    with tempfile.TemporaryDirectory() as dz:
        for n, (x, s) in enumerate(zip(secilen, sonuc["pinler"])):
            if n:
                bekle(PIN_ARASI_SN)
            p = next(q for q in pinler(x["cift"]) if q["tur"] == x["tur"])
            y = medya_indir(http, p, dz)
            s["medya_sha256"] = hashlib.sha256(y.read_bytes()).hexdigest()
            s["ai_metaveri"] = "yok"
            vid = b.yukle(org, y, y.name)
            s["post_id"] = b.gonder(gonderi_girdisi(p, kanal["id"], panolar[0]["serviceId"], vid))
            ortak.log(f"{x['sira']} {x['cift']} {x['tur']} pin olusturuldu: {s['post_id']}")
            kaydet(sonuc)
    son = time.monotonic() + izle_sn
    while True:
        for s in sonuc["pinler"]:
            if s.get("durum") in ("sent", "error"):
                continue
            d = b.durum(s["post_id"])
            s.update(durum=d["status"], pin_link=d.get("externalLink"), hata=(d.get("error") or {}).get("message"))
        if all(s.get("durum") in ("sent", "error") for s in sonuc["pinler"]) or time.monotonic() > son:
            break
        bekle(15)
    kaydet(sonuc)
    return sonuc


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cift")
    ap.add_argument("--pilot", action="store_true", help="medya yukle + gonder (yoksa kuru)")
    ap.add_argument("--takvim", help="takvim CSV (data/sosyal/pinterest/BUFFER_TAKVIM.csv)")
    ap.add_argument("--kuru", action="store_true", help="takvim: salt okuma, yazim yok")
    ap.add_argument("--adet", type=int, default=2)
    ap.add_argument("--erken", action="store_true", help="takvim: vadesi gelmemis siradaki satir(lar)")
    ap.add_argument("--cikti")
    a = ap.parse_args(argv)
    if bool(a.cift) == bool(a.takvim):
        ap.error("--cift ya da --takvim (biri)")
    import requests
    son = {}

    def kaydet(s):
        son["s"] = s
        if a.cikti:
            Path(a.cikti).write_text(ortak.temizle(json.dumps(s, ensure_ascii=False, indent=2)), encoding="utf-8")

    try:
        if a.takvim:
            s = takvim_calis(a.takvim, a.kuru, requests.Session(), os.environ.get("BUFFER_API_KEY", ""), adet=a.adet,
                             erken=a.erken, kaydet=kaydet)
        else:
            s = calis(a.cift, a.pilot, requests.Session(), os.environ.get("BUFFER_API_KEY", ""), kaydet=kaydet)
    except Exception as e:  # noqa: BLE001 - Hata disi istisnada da kismi sonuc + hata yazilir
        metin = str(e) if isinstance(e, Hata) else f"{type(e).__name__}: {ortak.temizle(str(e))[:200]}"
        ortak.log(f"DUR: {metin}")
        s = son.get("s") or ({"kip": "takvim"} if a.takvim else {"cift": a.cift, "kip": "pilot" if a.pilot else "kuru"})
        s["hata"] = metin
        kaydet(s)
        ortak.log(json.dumps(s, ensure_ascii=False, indent=2))
        return 1
    ortak.log(json.dumps(s, ensure_ascii=False, indent=2))
    if (a.pilot or (a.takvim and not a.kuru)) and not all(p.get("durum") == "sent" for p in s["pinler"] if "atlandi" not in p):
        ortak.log("UYARI: gonderilen pinlerin hepsi 'sent' degil")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
