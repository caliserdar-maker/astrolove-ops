#!/usr/bin/env python3
"""Onayli TikTok videolarini Buffer'da ileri tarihli gonderi olarak siraya koyar (saatinde Buffer yayinlar).

Plan: data/sosyal/tiktok/PLAN.csv, satir basina bir video:
  sira,tarih,saat (Istanbul),medya (Drive yolu, .mp4),sha256,metin,kapak_ms (kapak karesi),onay (SERDAR_YYYYMMDD_<kod>)
  Serdar o videoyu, metni ve saati gormeden satir eklenmez; sha256 onun gordugu dosyanindir. <kod> = onay_kodu(satir): tarih, saat,
  dosya, metin ya da kapak sonradan degisirse onay DUSER. Kodlari --onay-kodu yazar (onay yerine gecmez). Bos plan gecerlidir.
Kipler: --kuru (varsayilan) hesap okunur, plan yazilir, YAZIM YOK. --planla: indir, denetle, yukle, createPost (customScheduled), geri oku.
Kapilar (test_tiktok_buffer.py, her biri PASS + FAIL):
  - plan bicimi; onay; zaman artan; ayni metin ya da ayni dosya iki kez yok; yeni gonderi en az PAY_DK sonrasi, en cok GUN_MAX gun
  - metin: <= 2200 karakter, <= 5 hashtag (support.buffer.com/article/559, 23 Ara 2026 okundu), uzun/orta tire yok, link yok,
    marka "AstroLoveArt", AI ifadesi ve satilmayan urun ifadesi yok, magaza yasak listesi (etsy_common.METIN_KESIN + METIN_BAGLAM)
  - tekrar: (1) kayit defteri (Drive KAYIT: sha256 -> post_id; createPost'tan ONCE niyet yazilir): defterdeki dosya bir daha
    GONDERILMEZ, Buffer'da silinmis / metni ya da saati degismis olsa da yalniz raporlanir; (2) kanaldaki TUM durumlardaki
    gonderilerde ayni metin ya da ayni dakikada baska gonderi varsa o satir gonderilmez, raporlanir
  - Buffer, TikTok Studio'da zamanlanmis videolari GORMEZ (son kayitli gun 27 Ara 2026): ILK_GUN'den onceki satir DUR
  - yalniz bizim kanal (KANAL_ID + ad), tek, bagli, kilitsiz, sirasi durdurulmamis; siradaki + yeni <= hesabin sinirina (limits.scheduledPosts)
  - dosya: sha256 = plan, MP4, AI/kaynak metaverisi yok, 9:16, H.264/HEVC, 3 sn - 10 dk, kapak karesi videonun icinde
  - canli Buffer semasi; girdide AI/sentetik isaretli alan yok (KARARLAR_20261216_58)
Hata durumundaki ya da saati gecmis satir YENIDEN DENENMEZ, sonucta listelenir. Silme / duzenleme yoktur.
Yanit belirsizse (istek gitmis olabilir) DUR; niyet defterde kaldigi icin ayni dosya ikinci kez gonderilmez. Buffer'da gonderinin
acilmadigi GOZLE gorulduyse defterden (Drive) o sha256 satiri elle silinir, sonra yeniden kosulur.
Bakim isteyen satir varsa cikis kodu 2.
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
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "etsy"))
import pinterest_buffer as pb  # noqa: E402
from etsy_common import METIN_BAGLAM, METIN_KESIN  # noqa: E402

Hata, ortak, icerik = pb.Hata, pb.ortak, pb.icerik
ALAN = ["sira", "tarih", "saat", "medya", "sha256", "metin", "kapak_ms", "onay"]
METIN_MAX, HASHTAG_MAX = 2200, 5
PAY_DK, GUN_MAX = 30, 60
SURE_MIN, SURE_MAX = 3.0, 600.0
SHA_RX = re.compile(r"[0-9a-f]{64}")
ONAY_RX = re.compile(r"SERDAR_(20[0-9]{6})_([0-9a-f]{10})")
KANAL_ID, KANAL_AD = "6b1a58125ead0a865d7d88f6", "astroloveart"   # canli okuma 23 Ara 2026; yeniden baglanip degisirse DUR
ILK_GUN = "2026-12-28"
MUZIK = "Music: ElevenLabs (Eleven Music)"   # config/sosyal_icerik.json muzik_atif; baska muzikte gerekmez, yalniz not
# Link yasagi surer. TEK istisna: CC BY 3.0 muzik ad satiri, satirin TAMAMI birebir ayniysa ve bir kez geciyorsa (Merkez 24 Ara 2026).
MUZIK_CC = ('Music: Haydn, "Lark" Quartet Op. 64 No. 5, Musopen String Quartet (Musopen, CC BY 3.0, edited) '
            "creativecommons.org/licenses/by/3.0")
# Yalniz bu yanitlar "gonderi acilmadi" sayilir; digerleri (UnexpectedError, RestProxyError, bos yanit, GraphQL hatasi) belirsizdir.
KESIN_RET = tuple(f"createPost {t}:" for t in ("LimitReachedError", "InvalidInputError", "UnauthorizedError", "NotFoundError")) + \
    ("Buffer API hiz siniri (429)",)
KAYIT_KLASOR, KAYIT_AD = "ASTROLOVE/SOSYAL", "TIKTOK_KAYIT.json"
MEDYA_RX = re.compile(r"(?:[^/\\:\x00-\x1f]+/)+[^/\\:\x00-\x1f]+\.mp4")
LINK_RX = re.compile(r"(?i)https?://|www\.|\b[a-z0-9-]+\.(?:com|net|org|me|ly|shop|ee|co|io|bio|link|store)\b|\b[a-z0-9-]+\.[a-z]{2,}/")
MARKA_RX = re.compile(r"(?i)([#@]?)astro[\s_-]*love(?!rs?\b)\w*")
SAYI = r"(?:[0-9]{2,3}|hundred|decades)"
OMUR_RX = re.compile(r"(?i)\b(?:lasts?|lasting|resistant|vivid|fades?|fading|colou?rs?|inks?|archival)\b[^.!?\n]{0,40}\b" + SAYI + r"\b"
                     r"[^.!?\n]{0,14}\byears?\b|\b" + SAYI + r"\b[^.!?\n]{0,14}\byears?\b[^.!?\n]{0,20}\b(?:colou?rs?|inks?|print|fade|vivid)\b")
OKUMA_GEREK = {"Channel": ["id", "service", "name", "isDisconnected", "isLocked", "isQueuePaused"],
               "Post": ["id", "status", "text", "dueAt", "channelId", "error", "externalLink", "via"],
               "OrganizationLimits": ["scheduledPosts"]}
KANAL_Q = ("query($o:OrganizationId!){channels(input:{organizationId:$o}){id service name isDisconnected isLocked "
           "isQueuePaused}}")
SINIR_Q = "query{account{organizations{id limits{scheduledPosts}}}}"
GONDERI = "id status text dueAt channelId externalLink via error{message}"
LISTE_Q = "query($i:PostsInput!,$a:String){posts(first:100,after:$a,input:$i){edges{node{%s}}pageInfo{hasNextPage endCursor}}}" % GONDERI
TEK_Q = "query($i:PostInput!){post(input:$i){%s}}" % GONDERI


def duz(t):
    """Metin karsilastirmasi: bosluk ve harf farki onemsiz."""
    return " ".join(unicodedata.normalize("NFC", t or "").split()).casefold()


def onay_kodu(x):
    """Onayin bagli oldugu icerik: gun, saat, dosya, metin, kapak karesi."""
    return hashlib.sha256(json.dumps([x[k] for k in ("tarih", "saat", "sha256", "metin", "kapak_ms")],
                                     ensure_ascii=False).encode()).hexdigest()[:10]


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
    if any(unicodedata.category(c) in ("Cf", "Cc") and c not in "\n\u200d" for c in t) or re.search(r"\w\u200d|\u200d\w", t):
        h.append("metinde gorunmez karakter var")
    satirlar = t.split("\n")
    if satirlar.count(MUZIK_CC) == 1:
        satirlar.remove(MUZIK_CC)
    if LINK_RX.search("\n".join(satirlar)):
        h.append("metinde link var")
    if any(m.group(0).lower()[1:] != "astroloveart" if m.group(1) else m.group(0) != "AstroLoveArt" for m in MARKA_RX.finditer(t)):
        h.append("marka adi 'AstroLoveArt' yazilmali")
    ai = icerik.ai_cumlesi_bul(t, d)
    if ai:
        h.append(f"AI ifadesi: {ai!r}")
    m = re.search(d["satilmayan_rx"], t)
    if m:
        h.append(f"satilmayan urun ifadesi: {m.group(0)!r}")
    m = OMUR_RX.search(t)
    if m:
        h.append(f"omur yili iddiasi: {m.group(0)!r}")
    for ad, rx in METIN_KESIN + METIN_BAGLAM:
        m = re.search(rx, t, re.I)
        if m:
            h.append(f"yasak ifade ({ad}): {m.group(0)!r}")
    return h


def plan_oku(yol, simdi, onaysiz=False):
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
            h += [] if onaysiz else [f"satir {n}: onay yok ya da gecersiz"]
        else:
            if o.group(2) != onay_kodu(x) and not onaysiz:
                h.append(f"satir {n}: onay bu icerige ait degil (onaydan sonra degismis)")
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
        if x["tarih"] < ILK_GUN:
            h.append(f"satir {n}: {ILK_GUN} oncesi TikTok Studio'da dolu olabilir")
        out.append(dict(x, sira=n, zaman=z))
    if h:
        raise Hata("plan: " + " | ".join(h[:6]))
    return out


def girdi_kur(x, kanal_id, varlik_id):
    return {"text": x["metin"], "channelId": kanal_id, "schedulingType": "automatic", "mode": "customScheduled",
            "dueAt": x["zaman"].strftime("%Y-%m-%dT%H:%M:%S.000Z"), "needsApproval": False,
            "assets": [{"video": {"id": varlik_id, "metadata": {"thumbnailOffset": int(x["kapak_ms"])}}}]}


def video_olc(yol):
    """ffprobe -> (genislik, yukseklik, sure, codec). Dondurme (rotation) yan verisi varsa DUR."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-show_format", "-of", "json",
                            str(yol)], capture_output=True, text=True, timeout=120, check=True)
        d = json.loads(r.stdout)
        s = d["streams"][0]
        if any("rotation" in y for y in s.get("side_data_list") or []):
            raise Hata("videoda dondurme bilgisi var")
        if s.get("sample_aspect_ratio", "1:1") not in ("1:1", "0:1", "N/A"):
            raise Hata("video pikselleri kare degil")
        return int(s["width"]), int(s["height"]), float(s.get("duration") or d["format"]["duration"]), s["codec_name"]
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
    g, yk, sure, codec = video_olc(y)
    if codec not in ("h264", "hevc"):
        raise Hata(f"satir {x['sira']}: video codec {codec} (H.264 ya da HEVC olmali)")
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
        if k[0]["id"] != KANAL_ID or k[0]["name"] != KANAL_AD:
            raise Hata("Buffer'daki TikTok hesabi bizim kayitli hesabimiz degil")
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


def kayit_oku(var):
    """Kayit defteri (Drive): {sha256: {"post_id": id | None, "plan": ...}}. Dosya yoksa ancak kanalda API ile acilmis gonderi
    de yoksa bos baslar; okunamayan ya da bozuk defter -> DUR."""
    if KAYIT_AD not in ortak.rclone("lsf", f"{ortak.RCLONE_REMOTE}:{KAYIT_KLASOR}", "--files-only").splitlines():
        if any(n.get("via") == "api" for n in var):
            raise Hata("kayit defteri yok ama kanalda API gonderisi var; defter bulunmadan yazilmaz")
        return {}
    try:
        k = json.loads(ortak.drive_oku(f"{KAYIT_KLASOR}/{KAYIT_AD}"))
    except ValueError:
        k = None
    if not isinstance(k, dict) or not all(SHA_RX.fullmatch(a) and isinstance(v, dict) and "post_id" in v for a, v in k.items()):
        raise Hata("kayit defteri bozuk")
    bilinen, niyet = {v["post_id"] for v in k.values()}, any(v["post_id"] is None for v in k.values())
    yabanci = [n["id"] for n in var if n.get("via") == "api" and n["id"] not in bilinen]
    if yabanci and not niyet:
        raise Hata(f"kanalda defterde olmayan API gonderisi var ({yabanci[0]}); defter eksik")
    return k


def kayit_yaz(k):
    ortak.drive_yaz(f"{KAYIT_KLASOR}/{KAYIT_AD}", json.dumps(k, ensure_ascii=False, sort_keys=True, indent=1))


def ayir(plan, var, kayit, simdi):
    """(gidecek, durum listesi). `bakim` dolu satir elle bakim ister (cikis kodu 2); hicbir bakim satiri gonderilmez."""
    gidecek, liste = [], []
    for x in plan:
        s = {"sira": x["sira"], **({} if MUZIK in x["metin"] or MUZIK_CC in x["metin"].split("\n") else {"not": f"metinde '{MUZIK}' yok"}), "plan": f"{x['tarih']} {x['saat']}", "medya": x["medya"]}
        liste.append(s)
        eski = kayit.get(x["sha256"])
        ayni = [n for n in var if duz(n["text"]) == duz(x["metin"])]
        if eski is not None:
            bul = [n for n in var if n["id"] == eski["post_id"]] if eski["post_id"] else ayni
            if not bul:
                s.update(sonuc="defterde var, Buffer'da yok; yeniden gonderilmez",
                         bakim="silinmis ya da yaniti belirsiz kalmis; Buffer'a bakilmali")
                continue
            n = bul[0]
            s.update(sonuc="zaten var", post_id=n["id"], durum=n["status"], link=n.get("externalLink"))
            if n["status"] not in ("scheduled", "sending", "sent"):
                s["bakim"] = f"durum {n['status']}: {(n.get('error') or {}).get('message') or 'yayinlanmayacak'}"
            elif duz(n["text"]) != duz(x["metin"]) or (n["status"] != "sent" and zaman(n["dueAt"]) != x["zaman"]):
                s["bakim"] = "Buffer'daki metin ya da saat plandan farkli"
            elif n["status"] != "sent" and x["zaman"] < simdi - timedelta(hours=1):
                s["bakim"] = f"saati gecti ama durum hala {n['status']}"
            continue
        if ayni:
            s.update(sonuc="gonderilmedi", bakim=f"ayni metinli baska gonderi var ({ayni[0]['id']}, {ayni[0]['status']})")
        elif x["zaman"] < simdi + timedelta(minutes=PAY_DK):
            s.update(sonuc="gonderilmedi", bakim="saati gecti")
        elif x["zaman"] > simdi + timedelta(days=GUN_MAX):
            s["sonuc"] = f"{GUN_MAX} gunden uzak, bekliyor"
        else:
            c = [n for n in var if n["dueAt"] and abs((zaman(n["dueAt"]) - x["zaman"]).total_seconds()) < 60]
            if c:
                s.update(sonuc="gonderilmedi", bakim=f"ayni dakikada baska gonderi var ({c[0]['id']}, {c[0]['status']})")
            else:
                s["sonuc"] = "siraya konacak"
                gidecek.append((x, s))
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
    kayit = kayit_oku(var)
    gidecek, liste = ayir(plan, var, kayit, simdi)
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
            kayit[x["sha256"]] = {"post_id": None, "plan": s["plan"], "niyet_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            kayit_yaz(kayit)                                       # niyet once deftere: yanit kaybolsa da ikinci gonderi olmaz
            s["sonuc"] = "istek gonderiliyor, sonuc henuz belirsiz"
            kaydet(sonuc)
            try:
                s["post_id"] = b.gonder(girdi_kur(x, kanal["id"], vid))
            except Hata as e:
                if not e.belirsiz and str(e).startswith(KESIN_RET):   # Buffer acikca reddetti: gonderi yok, niyet silinir
                    del kayit[x["sha256"]]
                    kayit_yaz(kayit)
                    s["sonuc"] = "Buffer reddetti, gonderilmedi"
                    kaydet(sonuc)
                raise
            kayit[x["sha256"]]["post_id"] = s["post_id"]
            s["sonuc"] = "siraya kondu, geri okunuyor"
            kaydet(sonuc)
            kayit_yaz(kayit)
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
    k.add_argument("--onay-kodu", action="store_true", help="satirlarin onay kodlarini yazar (ag yok)")
    ap.add_argument("--cikti")
    a = ap.parse_args(argv)
    if a.onay_kodu:
        for x in plan_oku(a.plan, datetime.now(timezone.utc), onaysiz=True):
            print(x["sira"], x["tarih"], x["saat"], onay_kodu(x))
        return 0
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
    sorun = [s for s in son.get("satirlar", []) if s.get("bakim")]
    if not rc and sorun:
        ortak.log(f"UYARI: {len(sorun)} satir bakim istiyor")
        rc = 2
    return rc


if __name__ == "__main__":
    sys.exit(main())
