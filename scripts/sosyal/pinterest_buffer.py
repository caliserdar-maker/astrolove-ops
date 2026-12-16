#!/usr/bin/env python3
"""Pinterest pilotu, Buffer GraphQL API uzerinden (KARARLAR_20261216_68; Serdar 16 Ara 2026 "Evet yap").

Bir cift icin iki pin: 1 gorsel pin (IG v6 karusel kapagi ig-1) + 1 video pini (onayli 15 sn video, ilk kare cift kapagi).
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
  - tekrar yok: kanalda ayni linkli ayni turde (image/video) gonderi varsa (durum ne olursa olsun) DUR
  - video sha256 = data/sosyal/olcum/K7_OLCUM.json video_sha256[cift]; MP4 marka isom/mp41/mp42/avc1
  - baslik <= 100, aciklama <= 500 karakter; iki pinin basligi ve aciklamasi farkli
  - link poster78 ilani; gorsel = ciftin onayli IG v6 ig-1'i; video = onayli setten ve ayni cift (video_kaynak)
  - gunluk ust sinir 10: Istanbul gece yarisindan beri bu Pinterest kanalinda olusturulan gonderi + yeni pin <= 10
  - tek organizasyon, tek bagli (kilitsiz) Pinterest kanali
Kipler: --kuru (varsayilan): yalniz okuma (hesap, kanal, pano, gunluk sayi) + plan; medya yukleme ve gonderi YOK.
        --pilot: medya Buffer'a yuklenir (tek istekte dosya, tus), gonderiler shareNow ile olusturulur, sonuc izlenir.
Anahtar: ortam BUFFER_API_KEY (GitHub secret); hicbir cikti, dosya ya da hata metnine yazilmaz (ortak.gizle + temizle).
Kullanim: pinterest_buffer.py --cift LEO_LIBRA [--pilot] [--cikti SONUC.json]"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import tempfile
import time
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
    kar = icerik.karusel_yollari(cift)
    if not kar:
        raise Hata("karusel ayari eksik (config/sosyal_icerik.json)")
    return [
        {"tur": "gorsel", "cift": cift, "baslik": s["pinterest_baslik"].strip(),
         "aciklama": metin_seti.metin(s, "pinterest_aciklama", m).strip(), "pano": s["pinterest_pano"].strip(),
         "link": link, "medya": kar[0]},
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
            kar = icerik.karusel_yollari(p["cift"], d)
            if not kar or p["medya"] != kar[0] or not p["medya"].startswith(MEDYA_ONEK):
                h.append("gorsel: medya ciftin onayli IG v6 ig-1 gorseli degil")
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


# ---------------------------------------------------------------- Buffer istemcisi
class Buffer:
    def __init__(self, http, anahtar):
        if not anahtar:
            raise Hata("BUFFER_API_KEY yok")
        ortak.gizle(anahtar)
        self.http, self._a = http, anahtar
        self._tur = {}

    TIP = "kind name ofType{kind name ofType{kind name ofType{kind name ofType{kind name}}}}"

    def tur(self, ad):
        """Salt okuma introspection (__type), onbellekli."""
        if ad not in self._tur:
            q = "query($n:String!){__type(name:$n){kind name enumValues{name} inputFields{name type{%s}}}}" % self.TIP
            self._tur[ad] = self.gql(q, {"n": ad})["__type"]
        return self._tur[ad]

    def sema_dogrula(self, girdiler):
        h = []
        for i, g in enumerate(girdiler):
            h += sema_hatalari(g, {"kind": "NON_NULL", "ofType": {"kind": "INPUT_OBJECT", "name": "CreatePostInput"}},
                               self.tur, f"pin{i + 1}")
        if h:
            raise Hata("sema: " + " | ".join(h[:10]))

    def mevcut_pinler(self, org, kanal_id, link):
        """Kanaldaki tum gonderilerden ayni linkli olanlar: [(post_id, varlik turu, durum)] (tekrar korumasi)."""
        q = ("query($i:PostsInput!,$a:String){posts(first:100,after:$a,input:$i){edges{node{id status assets{type} "
             "metadata{... on PinterestPostMetadata{url}}}}pageInfo{hasNextPage endCursor}}}")
        out, imlec = [], None
        for _ in range(50):
            d = self.gql(q, {"i": {"organizationId": org, "filter": {"channelIds": [kanal_id]}}, "a": imlec})["posts"]
            for e in d["edges"]:
                n = e["node"]
                if ((n.get("metadata") or {}).get("url") or "").strip() == link:
                    out += [(n["id"], a.get("type"), n["status"]) for a in (n.get("assets") or [])] or [(n["id"], None, n["status"])]
            if not d["pageInfo"]["hasNextPage"]:
                return out
            imlec = d["pageInfo"]["endCursor"]
        raise Hata("kanal gonderileri 5000'den fazla, tekrar korumasi okunamadi")

    def _h(self, **ek):
        return {"Authorization": f"Bearer {self._a}", **ek}

    def gql(self, sorgu, degisken=None, yazim=False):
        try:
            r = self.http.post(API, json={"query": sorgu, "variables": degisken or {}},
                               headers=self._h(**{"Content-Type": "application/json"}), timeout=ortak.HTTP_TIMEOUT)
        except Exception as e:  # noqa: BLE001
            raise Hata(f"Buffer API istegi basarisiz ({type(e).__name__})", belirsiz=yazim) from None
        if r.status_code == 429:
            raise Hata("Buffer API hiz siniri (429)")
        try:
            j = r.json()
        except ValueError:
            raise Hata(f"Buffer API HTTP {r.status_code}, JSON degil", belirsiz=yazim) from None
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

    def bugun_sayisi(self, org, kanal_id, simdi):
        bas = simdi.astimezone(IST).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
        q = ("query($i:PostsInput!){posts(first:100,input:$i){edges{node{id status}}pageInfo{hasNextPage}}}")
        d = self.gql(q, {"i": {"organizationId": org, "filter": {"channelIds": [kanal_id],
                                                                "createdAt": {"start": bas.isoformat().replace("+00:00", "Z")}}}})
        if d["posts"]["pageInfo"]["hasNextPage"]:
            raise Hata("bugunku gonderi sayisi 100'den fazla")
        return len(d["posts"]["edges"])

    def yukle(self, org, yol, ad):
        boy = Path(yol).stat().st_size
        meta = ",".join(f"{k} {base64.b64encode(v.encode()).decode()}" for k, v in (("filename", ad), ("organizationId", org)))
        try:
            with open(yol, "rb") as f:
                r = self.http.post(YUKLEME, data=f, timeout=600, headers=self._h(**{
                    "Tus-Resumable": "1.0.0", "Content-Type": "application/offset+octet-stream",
                    "Upload-Length": str(boy), "Upload-Metadata": meta}))
        except Exception as e:  # noqa: BLE001
            raise Hata(f"yukleme istegi basarisiz ({type(e).__name__})") from None
        if r.status_code == 429:
            raise Hata(f"yukleme hiz siniri (429, Retry-After {(getattr(r, 'headers', None) or {}).get('Retry-After', '?')})")
        if r.status_code not in (200, 201):
            raise Hata(f"yukleme HTTP {r.status_code}: {r.text[:200]}")
        try:
            a = r.json()
        except ValueError:
            raise Hata(f"yukleme yaniti JSON degil (HTTP {r.status_code})") from None
        if not isinstance(a, dict) or not a.get("id"):
            raise Hata("yukleme yaniti varlik id'si icermiyor")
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
        if d.get("__typename") != "PostActionSuccess":
            raise Hata(f"createPost {d.get('__typename')}: {d.get('message')}")
        return d["post"]["id"]

    def durum(self, pid):
        q = "query($i:PostInput!){post(input:$i){id status externalLink sentAt error{message}}}"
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
    return hedef


def video_sha(cift):
    try:
        d = json.loads((icerik.KOK / "data/sosyal/olcum/K7_OLCUM.json").read_text())
        return d["video_sha256"][cift]
    except (OSError, ValueError, KeyError, TypeError):
        raise Hata(f"onayli video sha256 kaydi okunamadi ({cift})") from None


# ---------------------------------------------------------------- akis
def calis(cift, pilot, http, anahtar, simdi=None, bekle=time.sleep, izle_sn=300, kaydet=lambda s: None):
    """kaydet(sonuc): her createPost'tan hemen sonra ve sonda cagrilir (kismi sonuc kaybolmaz)."""
    simdi = simdi or datetime.now(timezone.utc)
    pl = pinler(cift)
    h = kapilar(pl)
    if h:
        raise Hata("kapi: " + " | ".join(h))
    b = Buffer(http, anahtar)
    org = b.org()
    kanal = b.pinterest_kanali(org)
    panolar = [x for x in ((kanal.get("metadata") or {}).get("boards") or [])
               if x["name"].strip().casefold() == pl[0]["pano"].casefold()]
    if len(panolar) != 1:
        raise Hata(f"pano '{pl[0]['pano']}' Pinterest'te {len(panolar)} adet (tam 1 olmali; pano olusturulmaz)")
    var = b.mevcut_pinler(org, kanal["id"], pl[0]["link"])
    for p in pl:
        tur = "image" if p["tur"] == "gorsel" else "video"
        ayni = [x for x in var if x[1] in (tur, None)]
        if ayni:
            raise Hata(f"{p['tur']} pin bu link icin Buffer'da zaten var ({ayni[0][0]}, {ayni[0][2]}); tekrar gonderilmez")
    sayi = b.bugun_sayisi(org, kanal["id"], simdi)
    if sayi + len(pl) > GUNLUK_SINIR:
        raise Hata(f"gunluk ust sinir: bugun {sayi} + {len(pl)} > {GUNLUK_SINIR}")
    sonuc = {"cift": cift, "kip": "pilot" if pilot else "kuru", "kanal": kanal["name"], "pano": panolar[0]["name"],
             "bugun_onceki": sayi, "pinler": []}
    for p in pl:
        sonuc["pinler"].append({k: p[k] for k in ("tur", "baslik", "aciklama", "link", "medya")})
    girdi = [gonderi_girdisi(p, kanal["id"], panolar[0]["serviceId"], "0" * 24) for p in pl]
    b.sema_dogrula(girdi)                      # kuru kipte de: gonderilecek her alan semada mi
    ai = [k for g in girdi for k in ai_anahtarlari(g)]
    if ai:
        raise Hata(f"girdide AI/sentetik isaretli alan var: {ai}")
    kaydet(sonuc)
    if not pilot:
        return sonuc
    with tempfile.TemporaryDirectory() as dz:
        yerel = [medya_indir(http, p, dz) for p in pl]          # once iki medya da indirilip denetlenir
        varlik = [b.yukle(org, y, y.name) for y in yerel]       # sonra ikisi de yuklenir; hata olursa hic pin yok
        # ayni girdi agaci yuklemeden ONCE (yukarida, yer tutucu id ile) semaya ve AI anahtar taramasina karsi denetlendi:
        # iki pin de gecmeden hicbir medya yuklenmez, hicbir gonderi gitmez (yarim gonderi yok)
        girdi = [gonderi_girdisi(p, kanal["id"], panolar[0]["serviceId"], vid) for p, vid in zip(pl, varlik)]
        for p, s, g in zip(pl, sonuc["pinler"], girdi):
            s["post_id"] = b.gonder(g)
            ortak.log(f"{p['tur']} pin olusturuldu: {s['post_id']}")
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
    ap.add_argument("--cift", required=True)
    ap.add_argument("--pilot", action="store_true", help="medya yukle + gonder (yoksa kuru)")
    ap.add_argument("--cikti")
    a = ap.parse_args(argv)
    import requests
    son = {}

    def kaydet(s):
        son["s"] = s
        if a.cikti:
            Path(a.cikti).write_text(ortak.temizle(json.dumps(s, ensure_ascii=False, indent=2)), encoding="utf-8")

    try:
        s = calis(a.cift, a.pilot, requests.Session(), os.environ.get("BUFFER_API_KEY", ""), kaydet=kaydet)
    except Hata as e:
        ortak.log(f"DUR: {e}")
        if "s" in son:                          # kismi sonuc (or. ilk pin gitti, ikincisi hata) kaybolmaz
            son["s"]["hata"] = str(e)
            kaydet(son["s"])
            ortak.log(json.dumps(son["s"], ensure_ascii=False, indent=2))
        return 1
    ortak.log(json.dumps(s, ensure_ascii=False, indent=2))
    if a.pilot and not all(p.get("durum") == "sent" for p in s["pinler"]):
        ortak.log("UYARI: pinlerin hepsi 'sent' degil")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
