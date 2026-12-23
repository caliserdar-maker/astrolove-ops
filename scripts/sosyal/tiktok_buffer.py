#!/usr/bin/env python3
"""Onayli TikTok videolarini Buffer'da ileri tarihli gonderi olarak siraya koyar (saatinde Buffer yayinlar).

Plan: data/sosyal/tiktok/PLAN.csv, satir basina bir video:
  sira,tarih,saat (Istanbul),medya (Drive yolu, .mp4),sha256,metin,kapak_ms (kapak karesi),onay (SERDAR_YYYYMMDD)
  Serdar o videoyu ve metni gormeden satir eklenmez; sha256 onun gordugu dosyanindir. Bos plan gecerlidir (is yok).
Kipler: --kuru (varsayilan) hesap okunur, plan yazilir, YAZIM YOK. --planla: indir, denetle, yukle, createPost (customScheduled), geri oku.
Kapilar (test_tiktok_buffer.py, her biri PASS + FAIL):
  - plan bicimi; onay; zaman artan; ayni metin ya da ayni dosya iki kez yok; yeni gonderi en az PAY_DK sonrasi, en cok GUN_MAX gun
  - metin: <= 2200 karakter, <= 5 hashtag (support.buffer.com/article/559, 23 Ara 2026 okundu), uzun/orta tire yok, link yok,
    marka "AstroLoveArt", AI ifadesi ve satilmayan urun ifadesi yok, magaza kesin yasak listesi (etsy_common.METIN_KESIN)
  - tekrar: kanaldaki TUM durumlardaki gonderilerde ayni metin varsa satir atlanir; ayni dakikada BASKA metinli gonderi varsa DUR
  - tek TikTok kanali, bagli, kilitsiz, sirasi durdurulmamis; siradaki + yeni <= hesabin sinirina (limits.scheduledPosts)
  - dosya: sha256 = plan, MP4, AI/kaynak metaverisi yok, 9:16, 3 sn - 10 dk, kapak karesi videonun icinde
  - canli Buffer semasi; girdide AI/sentetik isaretli alan yok (KARARLAR_20261216_58)
Hata durumundaki ya da saati gecmis satir YENIDEN DENENMEZ, sonucta listelenir. Silme / duzenleme yoktur.
Yanit belirsizse (istek gitmis olabilir) DUR; yeni kosu once kanali okudugu icin ayni gonderi ikinci kez acilmaz.
Anahtar: ortam BUFFER_API_KEY, hicbir ciktiya yazilmaz."""
import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "etsy"))
import pinterest_buffer as pb  # noqa: E402
from etsy_common import METIN_KESIN  # noqa: E402

Hata, ortak, icerik = pb.Hata, pb.ortak, pb.icerik
ALAN = ["sira", "tarih", "saat", "medya", "sha256", "metin", "kapak_ms", "onay"]
METIN_MAX, HASHTAG_MAX = 2200, 5
PAY_DK, GUN_MAX = 30, 60
SURE_MIN, SURE_MAX = 3.0, 600.0
SHA_RX = re.compile(r"[0-9a-f]{64}")
ONAY_RX = re.compile(r"SERDAR_(20[0-9]{6})")
MEDYA_RX = re.compile(r"(?:[^/\\:\x00-\x1f]+/)+[^/\\:\x00-\x1f]+\.mp4")
LINK_RX = re.compile(r"(?i)https?://|www\.|\b[a-z0-9-]+\.(?:com|net|org|me|ly|shop)\b")
MARKA_RX = re.compile(r"(?i)astro\s*love(?!art)|astroloveart")
OKUMA_GEREK = {"Channel": ["id", "service", "name", "isDisconnected", "isLocked", "isQueuePaused"],
               "Post": ["id", "status", "text", "dueAt", "channelId", "error", "externalLink"],
               "OrganizationLimits": ["scheduledPosts"]}
KANAL_Q = ("query($o:OrganizationId!){channels(input:{organizationId:$o}){id service name isDisconnected isLocked "
           "isQueuePaused}}")
SINIR_Q = "query{account{organizations{id limits{scheduledPosts}}}}"
GONDERI = "id status text dueAt channelId externalLink error{message}"
LISTE_Q = "query($i:PostsInput!,$a:String){posts(first:100,after:$a,input:$i){edges{node{%s}}pageInfo{hasNextPage endCursor}}}" % GONDERI
TEK_Q = "query($i:PostInput!){post(input:$i){%s}}" % GONDERI


def duz(t):
    """Metin karsilastirmasi: bosluk ve harf farki onemsiz."""
    return " ".join((t or "").split()).casefold()


def zaman(t):
    """ISO metni -> UTC datetime; bos -> None."""
    if not t:
        return None
    try:
        z = datetime.fromisoformat(t.replace("Z", "+00:00"))
    except ValueError:
        raise Hata(f"Buffer zamani okunamadi: {t!r}") from None
    if z.tzinfo is None:
        raise Hata(f"Buffer zamani dilimsiz: {t!r}")
    return z.astimezone(timezone.utc)


def metin_hatalari(t):
    d = icerik.ayar()
    if d.get("_bozuk") or not d.get("satilmayan_rx"):
        return ["icerik ayari okunamadi"]
    h = []
    if not t.strip():
        return ["metin bos"]
    if len(t.encode("utf-16-le")) // 2 > METIN_MAX:
        h.append(f"metin {METIN_MAX} karakterden uzun")
    n = len(re.findall(r"#\w+", t))
    if n > HASHTAG_MAX:
        h.append(f"{n} hashtag (en cok {HASHTAG_MAX})")
    if LINK_RX.search(t):
        h.append("metinde link var")
    if any(m.group(0) != "AstroLoveArt" for m in MARKA_RX.finditer(re.sub(r"[#@]\w+", " ", t))):
        h.append("marka adi 'AstroLoveArt' yazilmali")
    ai = icerik.ai_cumlesi_bul(t, d)
    if ai:
        h.append(f"AI ifadesi: {ai!r}")
    m = re.search(d["satilmayan_rx"], t)
    if m:
        h.append(f"satilmayan urun ifadesi: {m.group(0)!r}")
    for ad, rx in METIN_KESIN:
        m = re.search(rx, t, re.I)
        if m:
            h.append(f"yasak ifade ({ad}): {m.group(0)!r}")
    return h


def plan_oku(yol, simdi):
    with open(yol, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f, strict=True)
        if r.fieldnames != ALAN:
            raise Hata(f"plan basligi {r.fieldnames} (beklenen {ALAN})")
        ham = list(r)
    out, h, metinler, dosyalar, onceki = [], [], set(), set(), None
    for n, x in enumerate(ham, 1):
        if None in x or None in x.values():
            h.append(f"satir {n}: sutun sayisi")
            continue
        if x["sira"] != str(n):
            h.append(f"satir {n}: sira {x['sira']!r}")
        o = ONAY_RX.fullmatch(x["onay"])
        try:
            if not o or datetime.strptime(o.group(1), "%Y%m%d").date() > simdi.astimezone(pb.IST).date():
                raise ValueError
        except ValueError:
            h.append(f"satir {n}: onay yok ya da gecersiz")
        if not SHA_RX.fullmatch(x["sha256"]):
            h.append(f"satir {n}: sha256 bicimi")
        if not MEDYA_RX.fullmatch(x["medya"]) or ".." in x["medya"].split("/"):
            h.append(f"satir {n}: medya yolu")
        if not re.fullmatch(r"[0-9]{1,6}", x["kapak_ms"]):
            h.append(f"satir {n}: kapak_ms")
        h += [f"satir {n}: {m}" for m in metin_hatalari(x["metin"])]
        for deger, gorulen, ad in ((duz(x["metin"]), metinler, "metin"), (x["sha256"], dosyalar, "dosya")):
            if deger in gorulen:
                h.append(f"satir {n}: ayni {ad} daha once var")
            gorulen.add(deger)
        try:
            if not pb.TARIH_RX.match(x["tarih"]) or not pb.SAAT_RX.match(x["saat"]):
                raise ValueError
            z = datetime.strptime(f"{x['tarih']} {x['saat']}", "%Y-%m-%d %H:%M").replace(tzinfo=pb.IST).astimezone(timezone.utc)
        except ValueError:
            h.append(f"satir {n}: tarih/saat")
            continue
        if onceki and z <= onceki:
            h.append(f"satir {n}: zaman artan degil")
        onceki = z
        out.append(dict(x, sira=n, zaman=z))
    if h:
        raise Hata("plan: " + " | ".join(h[:6]))
    return out


def girdi_kur(x, kanal_id, varlik_id):
    return {"text": x["metin"], "channelId": kanal_id, "schedulingType": "automatic", "mode": "customScheduled",
            "dueAt": x["zaman"].strftime("%Y-%m-%dT%H:%M:%S.000Z"), "needsApproval": False,
            "assets": [{"video": {"id": varlik_id, "metadata": {"thumbnailOffset": int(x["kapak_ms"])}}}]}


def video_olc(yol):
    """ffprobe -> (genislik, yukseklik, sure). Dondurme (rotation) yan verisi varsa DUR."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-show_format", "-of", "json",
                            str(yol)], capture_output=True, text=True, timeout=120, check=True)
        d = json.loads(r.stdout)
        s = d["streams"][0]
        if any("rotation" in y for y in s.get("side_data_list") or []):
            raise Hata("videoda dondurme bilgisi var")
        return int(s["width"]), int(s["height"]), float(d["format"]["duration"])
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError):
        raise Hata("video olculemedi (ffprobe)") from None


def dosya_hazirla(x, dizin):
    y = Path(dizin) / f"{x['sira']}.mp4"
    ortak.drive_indir(x["medya"], y)
    v = y.read_bytes()
    if hashlib.sha256(v).hexdigest() != x["sha256"]:
        raise Hata(f"satir {x['sira']}: dosya onaylanan dosya degil (sha256 farkli)")
    if v[4:8] != b"ftyp" or len(v) > pb.VIDEO_MAX:
        raise Hata(f"satir {x['sira']}: MP4 degil ya da {pb.VIDEO_MAX} bayttan buyuk")
    am = pb.ai_metaveri(y, "video")
    if am:
        raise Hata(f"satir {x['sira']}: videoda AI/kaynak metaverisi: {sorted(set(am))[:4]}")
    g, yk, sure = video_olc(y)
    if g * 16 != yk * 9 or g < 720:
        raise Hata(f"satir {x['sira']}: video {g}x{yk} (dikey 9:16, en az 720 genislik olmali)")
    if not SURE_MIN <= sure <= SURE_MAX:
        raise Hata(f"satir {x['sira']}: video {sure:.1f} sn")
    if int(x["kapak_ms"]) >= sure * 1000:
        raise Hata(f"satir {x['sira']}: kapak karesi videonun disinda")
    return y


class TikTok(pb.Buffer):
    def okuma_dogrula(self):
        h = [f"{t}.{a} yok" for t, alan in OKUMA_GEREK.items()
             for a in alan if a not in {f["name"] for f in (self.tur(t) or {}).get("fields") or []}]
        if h:
            raise Hata("okuma semasi: " + " | ".join(h[:8]))

    def kanal(self, org):
        k = [c for c in self.gql(KANAL_Q, {"o": org})["channels"] if c["service"] == "tiktok"]
        if len(k) != 1:
            raise Hata(f"{len(k)} TikTok kanali (tam 1 bekleniyor)")
        if k[0]["isDisconnected"] or k[0]["isLocked"] or k[0]["isQueuePaused"]:
            raise Hata("TikTok kanali kopuk, kilitli ya da sirasi durdurulmus")
        return k[0]

    def sira_siniri(self):
        o = self.gql(SINIR_Q)["account"]["organizations"]
        n = (o[0].get("limits") or {}).get("scheduledPosts") if len(o) == 1 else None
        if type(n) is not int or n < 1:
            raise Hata("hesabin sira siniri okunamadi")
        return n

    def gonderiler(self, org, kanal_id):
        """Kanalin tum durumlardaki gonderileri. Okunamayan alan / sayfa -> DUR (tekrar korumasi buna dayanir)."""
        durumlar = self._durumlar()
        if not {"scheduled", "sending", "sent", "error", "draft"} <= set(durumlar):
            raise Hata("gonderi durumlari beklenenden farkli")
        out, imlec = [], None
        for _ in range(50):
            d = self.gql(LISTE_Q, {"i": {"organizationId": org, "filter": {"channelIds": [kanal_id], "status": durumlar}},
                                   "a": imlec})["posts"]
            for e in d["edges"]:
                n = e.get("node") or {}
                if not all(k in n for k in ("id", "status", "text", "dueAt")) or n.get("channelId") != kanal_id:
                    raise Hata("gonderi alanlari okunamadi; tekrar korumasi kurulamadi")
                out.append(n)
            if not d["pageInfo"]["hasNextPage"]:
                return out
            imlec = d["pageInfo"]["endCursor"]
            if not imlec:
                raise Hata("sayfa imleci yok; tekrar korumasi okunamadi")
        raise Hata("kanal gonderileri 5000'den fazla")

    def tek(self, pid):
        return self.gql(TEK_Q, {"i": {"id": pid}})["post"]


def ayir(plan, var, simdi):
    """(gidecek, durum listesi). Ayni metin varsa atlanir; ayni dakikada baska gonderi varsa DUR."""
    gidecek, liste = [], []
    for x in plan:
        ayni = [n for n in var if duz(n["text"]) == duz(x["metin"])]
        kayit = {"sira": x["sira"], "plan": f"{x['tarih']} {x['saat']}", "medya": x["medya"]}
        if ayni:
            liste.append(dict(kayit, sonuc="zaten var", post_id=ayni[0]["id"], durum=ayni[0]["status"],
                              link=ayni[0].get("externalLink"), hata=(ayni[0].get("error") or {}).get("message"),
                              saat_farkli=ayni[0]["status"] == "scheduled" and zaman(ayni[0]["dueAt"]) != x["zaman"]))
            continue
        if x["zaman"] < simdi + timedelta(minutes=PAY_DK):
            liste.append(dict(kayit, sonuc="saati gecti, GONDERILMEDI"))
            continue
        if x["zaman"] > simdi + timedelta(days=GUN_MAX):
            liste.append(dict(kayit, sonuc=f"{GUN_MAX} gunden uzak, bekliyor"))
            continue
        cakisan = [n for n in var if n["dueAt"] and abs((zaman(n["dueAt"]) - x["zaman"]).total_seconds()) < 60]
        if cakisan:
            raise Hata(f"satir {x['sira']}: ayni dakikada baska gonderi var ({cakisan[0]['id']}, {cakisan[0]['status']})")
        liste.append(dict(kayit, sonuc="siraya konacak"))
        gidecek.append((x, liste[-1]))
    return gidecek, liste


def geri_oku(b, x, kanal_id, pid):
    d = b.tek(pid) or {}
    fark = [ad for ad, ok in (("durum", d.get("status") == "scheduled"), ("kanal", d.get("channelId") == kanal_id),
                              ("metin", duz(d.get("text")) == duz(x["metin"])), ("saat", zaman(d.get("dueAt")) == x["zaman"])) if not ok]
    if fark:
        raise Hata(f"satir {x['sira']}: geri okuma farkli {fark} (post {pid}, durum {d.get('status')}); Buffer'da elle bakilmali")


def calis(yol, planla, http, anahtar, simdi=None, kaydet=lambda s: None):
    simdi = simdi or datetime.now(timezone.utc)
    plan = plan_oku(yol, simdi)
    anahtar = pb.anahtar_temizle(anahtar)
    if not anahtar:
        raise Hata("BUFFER_API_KEY yok")
    b = TikTok(http, anahtar)
    b.okuma_dogrula()
    org = b.org()
    kanal = b.kanal(org)
    sinir = b.sira_siniri()
    var = b.gonderiler(org, kanal["id"])
    sirada = sum(n["status"] in ("scheduled", "sending", "needs_approval") for n in var)
    gidecek, liste = ayir(plan, var, simdi)
    yer = max(0, sinir - sirada)
    for _, s in gidecek[yer:]:
        s["sonuc"] = "sira dolu, yer acilinca"
    gidecek = gidecek[:yer]
    sonuc = {"kip": "planla" if planla else "kuru", "kanal": kanal["name"], "sira_siniri": sinir, "sirada": sirada,
             "okunan_gonderi": len(var), "satirlar": liste}
    for x, _ in gidecek:
        g = girdi_kur(x, kanal["id"], pb.YER_TUTUCU)
        b.sema_dogrula([g])
        if pb.ai_anahtarlari(g):
            raise Hata(f"girdide AI/sentetik isaretli alan var: {pb.ai_anahtarlari(g)}")
    kaydet(sonuc)
    if not planla or not gidecek:
        return sonuc
    with tempfile.TemporaryDirectory() as dz:
        dosyalar = [dosya_hazirla(x, dz) for x, _ in gidecek]     # hepsi denetlenmeden hicbir sey yuklenmez
        for (x, s), y in zip(gidecek, dosyalar):
            vid = b.yukle(org, y, Path(x["medya"]).name)
            s["sonuc"] = "gonderildi, yanit bekleniyor"
            kaydet(sonuc)
            s["post_id"] = b.gonder(girdi_kur(x, kanal["id"], vid))
            s["sonuc"] = "siraya kondu, geri okunuyor"
            kaydet(sonuc)
            geri_oku(b, x, kanal["id"], s["post_id"])
            s["sonuc"] = "sirada, geri okundu"
            kaydet(sonuc)
    return sonuc


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", default=str(icerik.KOK / "data/sosyal/tiktok/PLAN.csv"))
    k = ap.add_mutually_exclusive_group()
    k.add_argument("--kuru", action="store_true", help="varsayilan: yazim yok")
    k.add_argument("--planla", action="store_true", help="Buffer sirasina yazar")
    ap.add_argument("--cikti")
    a = ap.parse_args(argv)
    import requests
    son = {"kip": "planla" if a.planla else "kuru"}

    def kaydet(s):
        son.update(s)
        if a.cikti:
            Path(a.cikti).write_text(ortak.temizle(json.dumps(son, ensure_ascii=False, indent=2)), encoding="utf-8")

    rc = 0
    try:
        kaydet(calis(a.plan, a.planla, requests.Session(), os.environ.get("BUFFER_API_KEY", ""), kaydet=kaydet))
    except Exception as e:  # noqa: BLE001 - beklenmeyen istisnada da kismi sonuc yazilir
        kaydet({"hata": str(e) if isinstance(e, Hata) else f"{type(e).__name__}: {ortak.temizle(str(e))[:200]}"})
        rc = 1
    ortak.log(json.dumps(son, ensure_ascii=False, indent=2))
    sorun = [s for s in son.get("satirlar", []) if s.get("durum") == "error" or s.get("saat_farkli") or "GONDERILMEDI" in s["sonuc"]]
    if not rc and sorun:
        ortak.log(f"UYARI: {len(sorun)} satir bakim istiyor")
        rc = 2
    return rc


if __name__ == "__main__":
    sys.exit(main())
