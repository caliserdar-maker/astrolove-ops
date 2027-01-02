#!/usr/bin/env python3
"""Gunluk paylasim sistemi (Serdar 31 Ara 2026: "hepsi bugun baslayacak, hergun bir paylasim istiyorum"; "tum urunlerimizi kapsayacak").

Plan: data/sosyal/gunluk/PLAN.json (satir = bir platformda bir paylasim), yayindaki ilanlar: ILANLAR.json, zamanli kosu anahtari: AYAR.json.
  denetle   plan + metin kapilari (ag yok)
  kuru      denetle + medyayi Drive'dan indirip olcer + hesaplari okur; hicbir yere yazmaz
  onayla    --satirlar a,b | hepsi: YALNIZ sosyal-onay ortaminda (Serdar'in GitHub onayi). Satirin icerik kodunu Drive ONAY defterine yazar
  medya     vadesi gelen onayli Instagram / Threads dosyasini astrolove-media/yayin/<md5> olarak kopyalar, paylasilmislari siler
  paylas    vadesi gelen onayli satirlari paylasir, TikTok ve Pinterest satirlarini saatiyle Buffer sirasina koyar, geri okur
  olc       paylasilmis satirlarin sayilarini okur, Drive'a CSV yazar (salt okuma)
Kapilar: (1) onay kodu: metin, medya, saat, link ya da platform degisirse onay DUSER; defterde kodu olmayan satir hicbir kosulda gitmez.
(2) tekrar: istekten ONCE KAYIT defterine niyet; niyet ya da sonuc varsa yeniden gitmez; ayni dosya ya da ayni metin ayni platforma iki kez
gitmez; hesabin son gonderilerinde ayni metin varsa DUR. Yazan istek yeniden denenmez. (3) saati AZAMI_GEC_SA'den cok gecen satir
gonderilmez, bildirilir. Kanal cagrilari hazir modullerdir (kanal/*.py, tiktok_buffer.py, pinterest_buffer.py)."""
import argparse
import csv
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hikaye_film as H  # noqa: E402
import istatistik  # noqa: E402
import kimlik  # noqa: E402
import medya as M  # noqa: E402
import ortak  # noqa: E402
import tiktok_buffer as T  # noqa: E402
from kanal import facebook, instagram, threads, youtube  # noqa: E402
from ortak import Hata, log  # noqa: E402

pb = T.pb
VERI = H.KOK / "data/sosyal/gunluk"
KLASOR, ONAY_AD, KAYIT_AD, DENEME_AD = "ASTROLOVE/SOSYAL", "GUNLUK_ONAY.json", "GUNLUK_KAYIT.json", "GUNLUK_DENEME.json"
DENEME_MAX = 3                                                     # paylasimdan ONCE kalan satir en cok 3 kosuda denenir
MODUL = {"instagram": instagram, "facebook": facebook, "threads": threads, "youtube": youtube}
BUFFER = ("tiktok", "pinterest")
TUR = {"instagram": {"reel", "gorsel"}, "facebook": {"reel", "gorsel"}, "threads": {"gorsel", "video", "metin"}, "youtube": {"short"},
       "tiktok": {"video"}, "pinterest": {"gorsel", "video"}}
ALAN = ("no", "platform", "zaman", "tur", "urun", "ilan", "metin", "baslik", "link", "pano", "alt_metin", "medya", "son")
METIN_MAX = {"instagram": 2200, "facebook": 2200, "threads": 500, "youtube": 2200, "tiktok": 2200, "pinterest": 500}
AZAMI_GEC_SA, SIRA_GUN = 20, 1                                    # Buffer sirasina en erken 1 gun once: sonradan degisen onay eski metni birakmaz
LINK = "https://astroloveart.etsy.com/listing/{}"
VIDEO = {"reel", "short", "video"}


def oku_json(ad):
    return json.loads((VERI / ad).read_text(encoding="utf-8"))


def kod(x):
    """Onayin bagli oldugu icerik: satirin butun alanlari."""
    return hashlib.sha256(json.dumps([x[a] for a in ALAN], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def zaman(x):
    return datetime.strptime(x["zaman"], "%Y-%m-%d %H:%M").replace(tzinfo=pb.IST).astimezone(timezone.utc)


def son_an(x):
    """Bu andan sonra paylasilmaz. Gune ozel metinde ("tonight") satirin son alani, yoksa saatinden AZAMI_GEC_SA sonra."""
    return zaman({"zaman": x["son"]}) if x["son"] else zaman(x) + timedelta(hours=AZAMI_GEC_SA)


def tur_medya(x):
    return "video" if x["tur"] in VIDEO else "gorsel"


# ---------------------------------------------------------------- plan
def plan_hatalari(plan, ilanlar, kiyas=None):
    """kiyas: {bas, bitis, ilanlar}; o tarihler arasinda bu ilanlar tek tek tanitilmaz (poster kiyasi, Merkez 31 Ara 2026)."""
    h, nolar, gun, metin, dosya, son = [], set(), set(), set(), set(), {}
    for i, x in enumerate(plan, 1):
        ad = f"satir {i} ({x.get('no')})"
        if set(x) != set(ALAN):
            h.append(f"{ad}: alanlar farkli {sorted(set(x) ^ set(ALAN))}")
            continue
        p, ek = x["platform"], []
        if p not in TUR or x["tur"] not in TUR[p]:
            h.append(f"{ad}: platform / tur")
            continue
        try:
            z = zaman(x)
            if not z < son_an(x) <= z + timedelta(hours=AZAMI_GEC_SA):
                ek.append("son saati, zaman ile zaman + 20 saat arasinda olmali")
        except ValueError:
            h.append(f"{ad}: zaman bicimi")
            continue
        if not x["son"] and re.search(r"\b(tonight|today|tomorrow|midnight|(?:last|first) (?:night|day) of the year|new year.?s (?:eve|day))\b", f"{x['metin']} {x['baslik']} {x['alt_metin']}", re.I):
            ek.append("gune ozel sozde son saati zorunlu")
        if x["no"] in nolar or not re.fullmatch(r"[0-9]{8}-[a-z]+", x["no"]) or x["no"] != f"{x['zaman'][:10].replace('-', '')}-{p}":
            ek.append("no (YYYYMMDD-platform, tekrarsiz)")
        if (p, x["zaman"][:10]) in gun:
            ek.append("ayni gun ayni platformda ikinci paylasim")
        t = T.duz(x["metin"])
        if (p, t) in metin:
            ek.append("ayni metin ayni platformda ikinci kez")
        if p in son:
            if z <= son[p][0]:
                ek.append("zaman artan degil")
            if x["urun"] == son[p][1]:
                ek.append("ayni urun art arda")
        nolar.add(x["no"]), gun.add((p, x["zaman"][:10])), metin.add((p, t))
        son[p] = (z, x["urun"])
        m = x["medya"]
        if x["tur"] == "metin":
            ek += ["metin gonderisinde medya olmaz"] if m else []
        else:
            if not isinstance(m, dict) or set(m) != {"parcalar", "sha256", "bayt"} or not T.SHA_RX.fullmatch(m["sha256"]) or not m["parcalar"] \
                    or any(".." in y or y.startswith("/") for y in m["parcalar"]):
                ek.append("medya bicimi")
            else:
                if (p, m["sha256"]) in dosya:
                    ek.append("ayni dosya ayni platformda ikinci kez")
                dosya.add((p, m["sha256"]))
        # ilan: yalniz yayindaki ilana link; metindeki tek link (yalniz YouTube) o ilanin temiz linki olmali
        if x["ilan"]:
            if kiyas and kiyas["bas"] <= x["zaman"][:10] <= kiyas["bitis"] and x["ilan"] in kiyas["ilanlar"]:
                ek.append(f"ilan {x['ilan']} poster kiyasinda, {kiyas['bitis']} gunune kadar tanitilmaz")
            if x["ilan"] not in ilanlar:
                ek.append(f"ilan {x['ilan']} yayindaki ilanlar listesinde yok")
            if x["link"] != LINK.format(x["ilan"]):
                ek.append("link ilanin temiz linki degil")
        elif x["link"]:
            ek.append("ilansiz satirda link")
        if p == "pinterest" and not (x["link"] and x["pano"] and 0 < len(x["baslik"]) <= 100):
            ek.append("pinde link, pano ve 1-100 karakter baslik zorunlu")
        satirlar = x["metin"].split("\n")
        if p == "youtube":
            if x["link"] and satirlar.count(x["link"]) != 1:
                ek.append("YouTube metninde ilan linki tam bir kez olmali")
            satirlar = [s for s in satirlar if s != x["link"]]
            if not 0 < len(satirlar[0]) <= 100 or re.search(r"[<>]", x["metin"]):
                ek.append("YouTube basligi 1-100 karakter, < > yok")
        ek += T.metin_hatalari("\n".join(satirlar))
        for alan in ("baslik", "alt_metin"):
            if x[alan]:
                ek += [f"{alan}: {y}" for y in T.metin_hatalari(x[alan])]
        if len(x["metin"]) > METIN_MAX[p]:
            ek.append(f"metin {METIN_MAX[p]} karakterden uzun")
        if re.search(r"\b(Lena|Serdar)\b", "\n".join((x["metin"], x["baslik"], x["alt_metin"]))):
            ek.append("kisi adi")
        h += [f"{ad}: {y}" for y in ek]
    return h


def plan_oku():
    plan = oku_json("PLAN.json")
    il = oku_json("ILANLAR.json")
    h = plan_hatalari(plan, il["yayinda"], il["kiyas"])
    if h:
        raise Hata("plan: " + " | ".join(h)[:280])
    return plan


# ---------------------------------------------------------------- defterler (Drive)
def defter_oku(ad):
    if ad not in ortak.rclone("lsf", f"{ortak.RCLONE_REMOTE}:{KLASOR}", "--files-only").splitlines():
        return {}
    try:
        d = json.loads(ortak.drive_oku(f"{KLASOR}/{ad}"))
    except ValueError:
        d = None
    if not isinstance(d, dict) or not all(isinstance(v, dict) and "kod" in v for v in d.values()):
        raise Hata(f"{ad} bozuk; hicbir sey paylasilmaz")
    return d


def defter_yaz(ad, d):
    ortak.drive_yaz(f"{KLASOR}/{ad}", json.dumps(d, ensure_ascii=False, sort_keys=True, indent=1))
    if defter_oku(ad) != d:
        raise Hata(f"{ad} geri okunamadi")


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sirada(plan, onay, kayit, simdi, deneme=None):
    """(gidecek, gec kalan). Yalniz onay defterindeki kodu birebir tutan ve kaydi olmayan satir. Buffer satiri SIRA_GUN once siraya girer."""
    git, gec = [], []
    for x in plan:
        if x["no"] in kayit or (onay.get(x["no"]) or {}).get("kod") != kod(x):
            continue
        d = (deneme or {}).get(x["no"]) or {}
        if d.get("kod") == kod(x) and d.get("sayi", 0) >= DENEME_MAX:
            continue
        z = zaman(x)
        if simdi + timedelta(minutes=45 if x["platform"] == "tiktok" and x["son"] else 0) > son_an(x):   # TikTok en erken 45 dk sonraya girer
            gec.append(x)
        elif z <= simdi or (x["platform"] in BUFFER and z - simdi <= timedelta(days=SIRA_GUN)):
            git.append(x)
    return git, gec


# ---------------------------------------------------------------- medya
def medya_indir(x, dizin):
    """Parcalari birlestirir; sha256, tur, olcu, metaveri ve ses kurali denetlenir."""
    if x["tur"] == "metin":
        return None
    m, tm = x["medya"], tur_medya(x)
    hedef = Path(dizin) / f"{x['no']}{'.mp4' if tm == 'video' else '.jpg'}"
    if not hedef.exists():
        with open(hedef, "wb") as f:
            for i, y in enumerate(m["parcalar"]):
                p = Path(dizin) / f"p{i}"
                ortak.drive_indir(y, p, timeout=600)
                f.write(p.read_bytes())
                p.unlink()
    v = hedef.read_bytes()
    if len(v) != m["bayt"] or hashlib.sha256(v).hexdigest() != m["sha256"]:
        raise Hata(f"{x['no']}: onaylanan dosya degil (boyut / sha256)")
    am = pb.ai_metaveri(hedef, tm)
    if am:
        raise Hata(f"{x['no']}: kaynak metaverisi var {sorted(set(am))[:3]}")
    if tm == "gorsel":
        o = M.jpeg_boyut(hedef)
        bek = {"pinterest": 1.5}.get(x["platform"], 1.25)
        if not o or o[0] < 1000 or abs(o[1] / o[0] - bek) > .01:
            raise Hata(f"{x['no']}: gorsel olcusu {o}")
        return hedef
    g, yk, sure, codec = T.video_olc(hedef)
    if g * 16 != yk * 9 or g < 1080 or codec != "h264" or not 5 <= sure <= 60:
        raise Hata(f"{x['no']}: video {g}x{yk} {codec} {sure:.1f} sn")
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(hedef)],
                       capture_output=True, text=True, timeout=120)
    ses, ad_satiri = r.stdout.split(), x["metin"].split("\n").count(T.MUZIK_CC)
    if r.returncode or ses not in ([], ["aac"]) or bool(ses) != (ad_satiri == 1):
        raise Hata(f"{x['no']}: sesli filmde muzik ad satiri tam bir kez olmali (ses {ses}, satir {ad_satiri})")
    return hedef


def genel(x, yerel):
    return M.genel_yol(ortak.md5_dosya(yerel), yerel)


def medya_koy(git, dizin, kok, agac, kayit):
    """Vadesi gelen Instagram / Threads dosyalari herkese acik adrese; bu sistemin paylasilmis dosyalari silinir."""
    kok = Path(kok)
    if not (kok / "yayin").is_dir():
        raise Hata("medya deposunun yayin/ klasoru yok")
    gerek = {}
    for x in git:
        if x["platform"] in M.GENEL_PLATFORM and x["tur"] != "metin":
            try:
                y = medya_indir(x, dizin)
            except Hata as e:                                  # obur satirlari durdurmaz; paylas adimi bildirir
                log(f"medya HATA {x['no']}: {e}")
                continue
            gerek[genel(x, y)] = y
    for v in kayit.values():
        if v.get("durum") == "tamam" and v.get("genel") and v["genel"] not in gerek and SAHIP.fullmatch(v["genel"]):
            (kok / v["genel"]).unlink(missing_ok=True)
    for yol, y in gerek.items():
        shutil.copyfile(y, kok / yol)
    toplam = M.agac_boyut(Path(agac).read_text()) + sum(f.stat().st_size for f in (kok / "yayin").rglob("*") if f.is_file())
    if toplam > H.PAGES_MAX:
        raise Hata(f"medya deposu siniri asilir ({toplam // 10**6} MB)")
    log(f"medya: {len(gerek)} dosya, depo {toplam // 10**6} MB")


SAHIP = re.compile(r"yayin/[0-9a-f]{32}\.(?:jpg|mp4)")


# ---------------------------------------------------------------- hesaptan okuma
def son_metinler(http, pl, k):
    if pl == "instagram":
        return [m for _, m, _ in H.ig_son(http, k)]
    if pl == "youtube":
        return [b for _, b, _ in H.yt_son(http, k)]
    if pl == "threads":
        j, _ = http.iste("GET", f"{threads.BASE}/{k['th_id']}/threads", token=k["token"], params={"fields": "id,text", "limit": "50"})
        a = "text"
    else:
        j, _ = http.iste("GET", f"{facebook.BASE}/{k['page_id']}/posts", token=k["token"], params={"fields": "id,message", "limit": "50"})
        a = "message"
    if not isinstance(j.get("data"), list):
        raise Hata(f"{pl} son gonderileri okunamadi")
    return [x.get(a) or "" for x in j["data"]]


def karsilik(x):
    return x["metin"].split("\n")[0] if x["platform"] == "youtube" else x["metin"]


def geri_oku(http, x, k, no, uyku):
    """(link, acik mi, not) platformun kendi kaydindan."""
    p = x["platform"]
    if p == "youtube":
        return H.geri_oku(http, p, k, no, x["metin"], uyku)
    if p == "instagram":
        j, _ = http.iste("GET", f"{instagram.BASE}/{no}", token=k["token"], params={"fields": "id,permalink,caption"})
        return j.get("permalink"), T.duz(j.get("caption")) == T.duz(x["metin"]) and bool(j.get("permalink")), ""
    if p == "threads":
        j, _ = http.iste("GET", f"{threads.BASE}/{no}", token=k["token"], params={"fields": "id,permalink,text"})
        return j.get("permalink"), T.duz(j.get("text")) == T.duz(x["metin"]) and bool(j.get("permalink")), ""
    alan = "permalink_url,description,status" if x["tur"] == "reel" else "permalink_url,message,is_published"
    for _ in range(20):
        j, _ = http.iste("GET", f"{facebook.BASE}/{no}", token=k["token"], params={"fields": alan})
        durum = (j.get("status") or {}).get("video_status") if x["tur"] == "reel" else ("ready" if j.get("is_published") else "?")
        if durum in ("ready", "error"):
            break
        uyku(15)
    link = j.get("permalink_url") or ""
    link = "https://www.facebook.com" + link if link.startswith("/") else link
    metin = j.get("description") if x["tur"] == "reel" else j.get("message")
    return link, durum == "ready" and T.duz(metin) == T.duz(x["metin"]), f"durum {durum}"


# ---------------------------------------------------------------- paylasim
def dogrudan(http, x, yerel, k, uyku):
    """IG / FB / Threads / YouTube: hazir kanal modulu. (no, genel yol)"""
    p, g, medya = x["platform"], None, []
    if yerel:
        m = {"kaynak": yerel.name, "yerel": yerel, "tip": tur_medya(x), "rol": "medya", "url": None}
        if p in M.GENEL_PLATFORM:
            g = genel(x, yerel)
            m["url"] = f"{M.MEDIA_BASE}/{g}"
            H.genel_bekle(http, m["url"], ortak.md5_dosya(yerel), uyku, azami=1500)
        medya = [m]
        if p == "youtube":
            kp = yerel.with_suffix(".kapak.jpg")
            H.kapak_cikar(yerel, kp)
            medya.append({"kaynak": kp.name, "yerel": kp, "tip": "gorsel", "rol": "kapak", "url": None})
    satir = {"tur": x["tur"], "metin": x["metin"], "pano": x["pano"], "alt_metin": x["alt_metin"], "gorunurluk": "public",
             "link": x["link"] if p == "facebook" else ""}
    return satir, medya, g


def niyet_silinir(p, e, sha=None):
    """Yalniz gonderinin KESIN acilmadigi hatada niyet silinir (sonraki kosu yeniden dener); suphede niyet kalir."""
    if e.belirsiz and p != "tiktok":                              # tiktokta kanit aracin kendi defteridir
        return False
    if p in ("instagram", "youtube"):
        return H.niyet_silinir(p, e)
    if p == "threads":
        return "threads_publish" not in str(e)
    if p == "tiktok":
        return tiktok_gitmedi(sha)
    return False


def tiktok_gitmedi(sha):
    """TikTok araci kendi defterine niyeti createPost'tan ONCE yazar. Defter okunuyor ve dosya defterde yoksa istek gonderilmedi."""
    try:
        if T.KAYIT_AD not in ortak.rclone("lsf", f"{ortak.RCLONE_REMOTE}:{T.KAYIT_KLASOR}", "--files-only").splitlines():
            return False
        k = json.loads(ortak.drive_oku(f"{T.KAYIT_KLASOR}/{T.KAYIT_AD}"))
    except (ValueError, Hata):
        return False
    return bool(sha) and isinstance(k, dict) and bool(k) and sha not in k


def pin_girdi(x, kanal_id, pano, varlik, simdi):
    g = pb.gonderi_girdisi({"tur": x["tur"], "aciklama": x["metin"], "baslik": x["baslik"], "link": x["link"]}, kanal_id, pano, varlik)
    if zaman(x) > simdi + timedelta(minutes=5):
        g.update(mode="customScheduled", dueAt=zaman(x).strftime("%Y-%m-%dT%H:%M:%S.000Z"))
    return g


class Pin(T.TikTok):
    """Ayni okuma kodu; kanal Pinterest."""
    def kanal(self, org):
        return self.pinterest_kanali(org)


def pin_ac(b):
    b.okuma_dogrula()
    org = b.org()
    k = b.kanal(org)
    return org, k, {y["name"].strip().casefold(): y["serviceId"] for y in (k.get("metadata") or {}).get("boards") or []}


def pin_gonder(b, x, yerel, simdi, once):
    org, k, panolar = pin_ac(b)
    if x["pano"].casefold() not in panolar:
        raise Hata(f"pano yok: {x['pano']} (var olanlar: {', '.join(sorted(panolar))[:150]})")
    if any(T.duz(n["text"]) == T.duz(x["metin"]) for n in b.gonderiler(org, k["id"])):
        raise Hata("ayni metinli pin Buffer'da var; gonderilmedi")
    pano = panolar[x["pano"].casefold()]
    b.sema_dogrula([pin_girdi(x, k["id"], pano, pb.YER_TUTUCU, simdi)])
    v = b.yukle(org, yerel, yerel.name)
    once()
    return b.gonder(pin_girdi(x, k["id"], pano, v, simdi))


def tiktok_gonder(http, anahtar, x, yerel, simdi, dizin):
    """tiktok_buffer.calis oldugu gibi kullanilir (kendi defteri, kapilari ve geri okumasi)."""
    z = max(zaman(x), simdi + timedelta(minutes=T.PAY_DK + 15)).astimezone(pb.IST)
    s = {"sira": "1", "tarih": z.strftime("%Y-%m-%d"), "saat": z.strftime("%H:%M"), "medya": x["medya"]["parcalar"][0],
         "sha256": x["medya"]["sha256"], "metin": x["metin"], "kapak_ms": "0"}
    s["onay"] = f"SERDAR_{simdi.astimezone(pb.IST):%Y%m%d}_{T.onay_kodu(s)}"      # onay bu cagridan once ONAY defterinden dogrulandi
    if len(x["medya"]["parcalar"]) > 1:                          # Drive'a parca parca konmus film: birlesigi tek dosya olur
        s["medya"] = f"SOSYAL_GUNLUK/BIRLESIK/{x['no']}.mp4"
        ortak.rclone("copyto", str(yerel), f"{ortak.RCLONE_REMOTE}:{s['medya']}", timeout=900)
    yol = Path(dizin) / "tiktok.csv"
    with open(yol, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, T.ALAN)
        w.writeheader()
        w.writerow(s)
    r = T.calis(yol, True, http.o, anahtar)["satirlar"][0]
    if not r.get("post_id") or r.get("bakim"):
        raise Hata(f"TikTok: {r.get('sonuc')} {r.get('bakim', '')}", belirsiz=True)
    return r["post_id"]


def paylas_bir(http, x, yerel, kayit, anahtar, simdi, dizin, uyku):
    p, no, g, link, notu, acik = x["platform"], x["no"], None, None, "", None

    def niyet():
        kayit[no] = {"kod": kod(x), "durum": "niyet", "platform": p, "tur": x["tur"], "sha256": (x["medya"] or {}).get("sha256"), "utc": utc()}
        defter_yaz(KAYIT_AD, kayit)

    if x["medya"] and any(v.get("platform") == p and v.get("sha256") == x["medya"]["sha256"] for v in kayit.values()):
        raise Hata("bu dosya bu platformda daha once paylasilmis")
    try:
        if p in BUFFER:
            if p == "tiktok":
                niyet()
                for i in range(3):                               # okuma istegi takilirsa ayni kosuda 2 kez daha denenir; istek gittiyse asla
                    try:
                        gid = tiktok_gonder(http, anahtar, x, yerel, simdi, dizin)
                        break
                    except Hata as e:
                        if i == 2 or "API istegi basarisiz" not in str(e) or not tiktok_gitmedi(x["medya"]["sha256"]):
                            raise
                        uyku(20)
            else:
                gid = pin_gonder(Pin(http.o, pb.anahtar_temizle(anahtar)), x, yerel, simdi, niyet)
            kayit[no].update(durum="sirada", gonderi=gid)
            defter_yaz(KAYIT_AD, kayit)
            log(f"{no}: Buffer sirasinda ({x['zaman']})")
            return
        k = kimlik.oku(p)
        MODUL[p].kimlik_dogrula(http, k)
        if any(T.duz(m) == T.duz(karsilik(x)) for m in son_metinler(http, p, k)):
            raise Hata("ayni metinli gonderi hesapta zaten var")
        satir, medya, g = dogrudan(http, x, yerel, k, uyku)
        niyet()
        gid = MODUL[p].yayinla(http, k, satir, medya, uyku)
    except Hata as e:
        if (kayit.get(no) or {}).get("durum") == "niyet" and niyet_silinir(p, e, kayit[no]["sha256"]):
            del kayit[no]
            defter_yaz(KAYIT_AD, kayit)
        raise
    if isinstance(gid, tuple):
        gid, notu = gid
    kayit[no].update(durum="tamam", gonderi=gid, genel=g)
    if notu:
        kayit[no]["not"] = ortak.temizle(notu)[:200]
    defter_yaz(KAYIT_AD, kayit)
    link, acik, ek = geri_oku(http, x, k, gid, uyku)
    kayit[no].update(link=link, okundu=bool(acik))
    defter_yaz(KAYIT_AD, kayit)
    log(f"{no}: {link} | {'CANLI, metin ayni' if acik else 'DOGRULANAMADI'} {ek} {notu}")
    if not acik:
        raise Hata("paylasildi ama canli kaydi dogrulanamadi; hesaba bakilmali")


def buffer_izle(http, anahtar, kayit, yaz=True):
    """Buffer sirasindaki satirlarin sonucu: sent -> tamam + link; error -> hata."""
    h, bek = [], {n: v for n, v in kayit.items() if v.get("durum") == "sirada"}
    if not bek:
        return h
    b = pb.Buffer(http.o, pb.anahtar_temizle(anahtar))
    for n, v in bek.items():
        d = b.durum(v["gonderi"]) or {}
        if d.get("status") == "sent":
            v.update(durum="tamam", link=d.get("externalLink"), okundu=True)
            log(f"{n}: yayinlandi {d.get('externalLink')}")
        elif d.get("status") not in ("scheduled", "sending"):
            v.update(durum="hata", hata=str((d.get("error") or {}).get("message"))[:200])
            h.append(f"{n}: Buffer durumu {d.get('status')}: {v['hata']}")
    if yaz:
        defter_yaz(KAYIT_AD, kayit)
    return h


def uyari(satirlar, simdi):
    """Drive ASTROLOVE/SOSYAL/GUNLUK_HATA_<gun>.md; kosu da FAIL olur (GitHub e-postasi)."""
    yol = f"{KLASOR}/GUNLUK_HATA_{simdi.astimezone(pb.IST):%Y%m%d}.md"
    try:
        eski = ortak.drive_oku(yol)
    except Hata:
        eski = "# Gunluk paylasim hatalari\n"
    ortak.drive_yaz(yol, eski + "".join(f"- {utc()} {ortak.temizle(s)}\n" for s in satirlar))


def paylas(http, dizin, anahtar, simdi, uyku=time.sleep):
    plan, onay, kayit, deneme = plan_oku(), defter_oku(ONAY_AD), defter_oku(KAYIT_AD), defter_oku(DENEME_AD)
    try:
        hata = buffer_izle(http, anahtar, kayit)
    except Exception as e:                                      # Buffer okunamazsa obur platformlar durmaz
        hata = [f"Buffer sirasi okunamadi: {ortak.temizle(str(e))[:200]}"]
    acilan = [n for n, v in kayit.items() if v.get("platform") == "tiktok" and v.get("durum") == "niyet" and tiktok_gitmedi(v.get("sha256"))]
    for n in acilan:
        del kayit[n]
        log(f"{n}: onceki kosuda istek hic gonderilmemis (TikTok defterinde yok), satir yeniden denenir")
    if acilan:
        defter_yaz(KAYIT_AD, kayit)
    git, gec = sirada(plan, onay, kayit, simdi, deneme)
    basla = time.monotonic()
    for x in gec:
        kayit[x["no"]] = {"kod": kod(x), "durum": "kacti", "platform": x["platform"], "utc": utc()}
        hata.append(f"{x['no']}: son saati gecti, paylasilmadi")
    if gec:
        defter_yaz(KAYIT_AD, kayit)
    for x in git:
        try:
            paylas_bir(http, x, medya_indir(x, dizin), kayit, anahtar, simdi + timedelta(seconds=time.monotonic() - basla), dizin, uyku)
        except Exception as e:                                  # bir platformun hatasi obur platformu durdurmaz; niyet yazildiysa satir kilitli kalir
            e = ortak.temizle(f"{'' if isinstance(e, Hata) else type(e).__name__ + ': '}{e}")
            hata.append(f"{x['no']}: {e}")
            log(f"HATA {x['no']}: {e}")
            if x["no"] not in kayit:
                d = deneme.get(x["no"]) or {}
                deneme[x["no"]] = {"kod": kod(x), "sayi": (d.get("sayi", 0) if d.get("kod") == kod(x) else 0) + 1, "hata": str(e)[:200]}
                defter_yaz(DENEME_AD, deneme)
    belirsiz = [n for n, v in kayit.items() if v.get("durum") == "niyet" and not v.get("bildirildi")]
    for n in belirsiz:                                         # bir kez bildirilir; satir elle cozulene kadar kilitli kalir
        kayit[n]["bildirildi"] = True
        hata.append(f"{n}: sonuc belirsiz; hesaba bakilmadan yeniden paylasilmaz")
    if belirsiz:
        defter_yaz(KAYIT_AD, kayit)
    log(f"{len(git)} satir islendi, {len(hata)} hata")
    if hata:
        uyari(hata, simdi)
    return 1 if hata else 0


# ---------------------------------------------------------------- kuru, onay, olcum
def kuru(http, dizin, anahtar, simdi):
    """Salt okuma: her satirin dosyasi ve platform hesabi."""
    plan, kayit, onay = plan_oku(), defter_oku(KAYIT_AD), defter_oku(ONAY_AD)
    hata, hesap = [], {}
    for x in plan:
        if x["no"] in kayit or simdi > son_an(x):
            continue
        p = x["platform"]
        try:
            medya_indir(x, dizin)
            if p in BUFFER:
                if p not in hesap:
                    b = (Pin if p == "pinterest" else T.TikTok)(http.o, pb.anahtar_temizle(anahtar))
                    b.okuma_dogrula()
                    org = b.org()
                    k = b.kanal(org)
                    hesap[p] = (b, k, [n["text"] for n in b.gonderiler(org, k["id"])])
                b, k, metinler = hesap[p]
                if p == "pinterest":
                    panolar = {y["name"].strip().casefold(): y["serviceId"] for y in (k.get("metadata") or {}).get("boards") or []}
                    if x["pano"].casefold() not in panolar:
                        raise Hata(f"pano yok: {x['pano']}; var olanlar: {', '.join(sorted(panolar))}")
                    b.sema_dogrula([pin_girdi(x, k["id"], panolar[x["pano"].casefold()], pb.YER_TUTUCU, simdi)])
            else:
                if p not in hesap:
                    k = kimlik.oku(p)
                    MODUL[p].kimlik_dogrula(http, k)
                    hesap[p] = (None, k, son_metinler(http, p, k))
                metinler = hesap[p][2]
            if any(T.duz(m) == T.duz(karsilik(x)) for m in metinler):
                raise Hata("ayni metin hesapta zaten var")
            log(f"PASS {x['no']} {x['zaman']} {x['urun']} kod {kod(x)} {'ONAYLI' if (onay.get(x['no']) or {}).get('kod') == kod(x) else 'onay bekliyor'}")
        except Hata as e:
            hata.append(x["no"])
            log(f"FAIL {x['no']}: {e}")
    return 1 if hata else 0


def onayla(satirlar, kosu):
    plan, onay, kayit = {x["no"]: x for x in plan_oku()}, defter_oku(ONAY_AD), defter_oku(KAYIT_AD)
    secilen = [n for n in plan if n not in kayit] if satirlar == "hepsi" else satirlar.split(",")
    yok = [n for n in secilen if n not in plan]
    if yok or not secilen:
        raise Hata(f"planda olmayan ya da bos satir: {yok}")
    for n in secilen:
        onay[n] = {"kod": kod(plan[n]), "utc": utc(), "kosu": kosu}
    defter_yaz(ONAY_AD, onay)
    log(f"{len(secilen)} satir onay defterinde: {', '.join(secilen)}")
    return 0


FB_METRIK = ("blue_reels_play_count", "fb_reels_total_plays", "post_video_avg_time_watched", "post_video_view_time", "post_video_social_actions")


def sayilar(http, p, no, k):
    if p != "facebook":
        return istatistik.oku(http, {"platform": p, "sonuc_no": no}, k)
    out = {}
    for m in FB_METRIK:                                         # tek tek: kaldirilmis bir metrik oburlerini dusurmesin
        try:
            out.update(istatistik._insights(http, f"{facebook.BASE}/{no}/video_insights", k["token"], m))
        except Hata as e:
            out[m] = f"OKUNAMADI: {str(e)[:80]}"
    return out


def yorumlar(http, p, no, k):
    """Gonderiye gelen yorumlar, YALNIZ GET: [zaman, metin, bizim mi]. Yorumcunun adi istenmez ve yazilmaz."""
    if p == "youtube":
        t = youtube.erisim(http, k)
        j, _ = http.iste("GET", f"{youtube.API}/youtube/v3/commentThreads", token=t,
                         params={"part": "snippet", "videoId": no, "maxResults": 100, "textFormat": "plainText"})
        y = [x["snippet"]["topLevelComment"]["snippet"] for x in j.get("items", [])]
        return [[x.get("publishedAt", ""), x.get("textDisplay", ""), (x.get("authorChannelId") or {}).get("value") == k.get("kanal_id")] for x in y]
    if p == "threads":
        j, _ = http.iste("GET", f"{threads.BASE}/{no}/conversation", token=k["token"], params={"fields": "text,timestamp,is_reply_owned_by_me"})
        return [[x.get("timestamp", ""), x.get("text", ""), x.get("is_reply_owned_by_me") is True] for x in j.get("data", [])]
    if p == "instagram":
        j, _ = http.iste("GET", f"{instagram.BASE}/{no}/comments", token=k["token"], params={"fields": "text,timestamp,from{id}"})
        return [[x.get("timestamp", ""), x.get("text", ""), str((x.get("from") or {}).get("id")) == str(k["ig_id"])] for x in j.get("data", [])]
    j, _ = http.iste("GET", f"{facebook.BASE}/{no}/comments", token=k["token"], params={"fields": "message,created_time,from{id}", "filter": "stream", "limit": 100})
    return [[x.get("created_time", ""), x.get("message", ""), str((x.get("from") or {}).get("id")) == str(k["page_id"])] for x in j.get("data", [])]


def yorum_oku(http, kayit, kim, simdi):
    """Yorum metni YALNIZ Drive'a yazilir; depo ve kosu gunlugu herkese acik oldugu icin gunluge yalniz sayi duser.
    Yanit yazmaz. Izin yoksa OKUNAMADI satiri dusulur, olcum surer."""
    out, kapali = [], set()                                     # izin hatasinda o platform bu kosuda birakilir
    for n, v in sorted(kayit.items(), reverse=True):
        p = v.get("platform")
        if v.get("durum") != "tamam" or p not in MODUL or not kim.get(p) or p in kapali:
            continue
        try:
            y = yorumlar(http, p, str(v["gonderi"]), kim[p])
        except Exception as e:  # noqa: BLE001
            izin = getattr(e, "kod", None) in (400, 401, 403)
            out.append([n, p, "OKUNAMADI", "platform bu kosuda birakildi" if izin else "", "", v.get("link")])
            log(f"yorum {n}: OKUNAMADI {type(e).__name__}")
            if izin:
                kapali.add(p)
            continue
        out += [[n, p, "bizim" if b else "gelen", z, ("'" if (m or "").strip()[:1] in tuple("=+-@") else "") + (m or ""), v.get("link")] for z, m, b in y]
        log(f"yorum {n}: gelen {sum(not b for _, _, b in y)}, bizim {sum(bool(b) for _, _, b in y)}")
    b = io.StringIO()
    csv.writer(b).writerows([["no", "platform", "kimden", "zaman", "yorum", "link"], *out])
    ortak.drive_yaz(f"{KLASOR}/OLCUM/GUNLUK_YORUM_{simdi.astimezone(pb.IST):%Y%m%d}.csv", b.getvalue())


def olc(http, anahtar, simdi):
    kayit, out, kim = defter_oku(KAYIT_AD), [], {}
    try:                                                        # TikTok / Pinterest sirasinin sonucu zamanli kosu kapaliyken de buradan okunur
        izle = buffer_izle(http, anahtar, kayit, yaz=False)   # deftere yalniz kilitli paylas isi yazar
    except Exception as e:
        izle = [f"Buffer sirasi okunamadi: {ortak.temizle(str(e))[:200]}"]
    for y in izle:
        log(f"HATA {y}")
    for n, v in sorted(kayit.items()):
        p = v.get("platform")
        if v.get("durum") != "tamam" or p not in MODUL:
            continue                                            # TikTok ve Pinterest sayilari Buffer'in kendi olcumunden okunur
        try:
            kim.setdefault(p, None)
            kim[p] = kim[p] or kimlik.oku(p)
            for ad, d in sayilar(http, p, str(v["gonderi"]), kim[p]).items():
                out.append([n, p, ad, d, v.get("link")])
        except Hata as e:
            out.append([n, p, "OKUNAMADI", str(e)[:120], v.get("link")])
    b = io.StringIO()
    csv.writer(b).writerows([["no", "platform", "metrik", "deger", "link"], *out])
    ortak.drive_yaz(f"{KLASOR}/OLCUM/GUNLUK_OLCUM_{simdi.astimezone(pb.IST):%Y%m%d}.csv", b.getvalue())
    log(b.getvalue())
    try:
        yorum_oku(http, kayit, kim, simdi)
    except Exception as e:  # noqa: BLE001                      yorum eki olcumu dusurmez; metin gunluge yazilmaz
        log(f"yorum: OKUNAMADI {type(e).__name__}")
    return 1 if izle else 0


def main(argv=None, http=None, simdi=None):
    import os
    ap = argparse.ArgumentParser()
    ap.add_argument("adim", choices=["denetle", "acik", "kuru", "onayla", "medya", "paylas", "olc"])
    ap.add_argument("--dizin")
    ap.add_argument("--satirlar", default="")
    ap.add_argument("--medya-kok")
    ap.add_argument("--agac")
    a = ap.parse_args(argv)
    simdi, anahtar = simdi or datetime.now(timezone.utc), os.environ.get("BUFFER_API_KEY", "")
    try:
        if a.adim == "denetle":
            log(f"plan PASS: {len(plan_oku())} satir")
            return 0
        if a.adim == "acik":
            print("true" if oku_json("AYAR.json").get("zamanli_paylasim") is True else "false")
            return 0
        if a.adim == "onayla":
            if os.environ.get("SOSYAL_ONAY_KAPISI") != "serdar":
                raise Hata("sosyal-onay kapisi yok; onay yazilmaz")
            return onayla(a.satirlar, os.environ.get("GITHUB_RUN_ID", ""))
        http = http or ortak.Http()
        if a.adim == "olc":
            return olc(http, anahtar, simdi)
        dizin = a.dizin or tempfile.mkdtemp()
        Path(dizin).mkdir(parents=True, exist_ok=True)
        if a.adim == "kuru":
            return kuru(http, dizin, anahtar, simdi)
        if a.adim == "medya":
            kayit = defter_oku(KAYIT_AD)
            medya_koy(sirada(plan_oku(), defter_oku(ONAY_AD), kayit, simdi, defter_oku(DENEME_AD))[0], dizin, a.medya_kok, a.agac, kayit)
            return 0
        return paylas(http, dizin, anahtar, simdi)
    except Exception as e:  # noqa: BLE001
        log(f"DUR: {e if isinstance(e, Hata) else type(e).__name__ + ' ' + str(e)[:200]}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
