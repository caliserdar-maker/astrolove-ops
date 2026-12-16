#!/usr/bin/env python3
"""78 cift yayin plani, yeni bicim (KARARLAR_20261209_280; Merkez gorevi 9-10 Ara 2026). KURU: YAZMA YOK, yalniz CSV + ozet.
Serdar kararlari: her cift icin AYNI icerik tum platformlarda. Cift basina 7 satir (78 x 7 = 546):
  karusel (IG v6 4'lu set, ig-1..ig-4, 1080x1350; media:instagram/v6): Instagram karusel, Facebook coklu foto, Threads karusel
  video (15 sn dikey, ilk/son kare cift kapagi; config/sosyal_video_kaynak.json): Instagram Reel, Facebook Reel, Threads video,
  YouTube Short; kapak sutunu = cift kapagi (IG cover_url, FB /thumbnails, YT thumbnails.set).
Metin: data/sosyal/metin/*_78.csv (platform basina), ABD denetimi kurallari (Serdar 25 Kas): IG <= 5 hashtag (iki burc dahil) +
"link in bio"; FB hashtag yok + "Link in the first comment." (link ilk yorumda); YouTube kanca baslik (5 kalip) + <= 3 hashtag +
kanal sayfasi cumlesi; metinde adres yok (Threads haric: Threads metninde link gorunur, 500 karakter). Her metinde ayni AI beyani
(config/sosyal_icerik.json ai_cumlesi; yz_beyani=evet, YouTube containsSyntheticMedia=true). Link: ayni ciftin poster78 ilani.
Sira: pin78_takvim.ONCELIK + data/sosyal/pinterest/SIRA_78.csv. Gunde --gunluk (1-2) cift, yalniz hafta ici (ET), 10:00-12:00 ET.
--duzen 156 (Serdar 11 Ara, KARARLAR 64; KARARLAR_280'in "yalniz hafta ici" kuralinin yerine gecer; varsayilan eski duzen):
  hafta sonu dahil her gun, cift basina 2 ardisik gun: 1. gun karusel (IG/FB/Threads), 2. gun video (IG/FB reel, Threads video,
  YouTube Short). IG/FB/Threads her gun 1 gonderi; YouTube yalniz video gunlerinde (78). 78 x 2 = 156 ardisik gun, 546 satir.
  --gunluk yalniz 1. Saatler eski duzenin 1. cift saatleri (10:00-12:00 ET).
--duzen 78 (Serdar 16 Ara 2026, KARARLAR_20261216_17; onayli set VIDEO15_E3_78_20261211_v2; hedef kitle ABD, saatler ET):
  hafta sonu dahil HER gun tam 1 cift, ciftin 7 satiri AYNI gun; 78 ardisik gun, 78 x 7 = 546 satir. --gunluk yalniz 1.
  Karusel (IG/FB/Threads) 10:00/10:05/10:10 ET; video (IG reel, FB reel, Threads video) 19:00/19:05/19:10 ET; YouTube Short
  19:15 ET. Saat penceresi kapisi: karusel 10:00-10:59 ET, video 19:00-19:59 ET (19:xx ET = ertesi gun 01:xx/02:xx TR; gun ET'ye gore).
  Saat gerekcesi: Buffer 2026 calismasi (https://buffer.com/resources/best-time-to-post-social-media/): Instagram hafta ici
  09:00, Facebook 08:00-12:00, Threads 07:00-12:00 -> karusel sabah 10:00 ET; aksam Reels/Shorts icin guclu (Buffer: YouTube
  Shorts hafta ici aksam, TikTok 18:00-23:00; ContentStudio https://contentstudio.io/blog/best-time-to-post-on-social-media :
  Instagram ikinci pencere 18:00-20:00) -> video 19:00 ET. Kapi78: 78 ardisik gun (bosluk yok), her gun IG/FB/Threads tam
  1 karusel + 1 video, YouTube tam 1, gunun 7 satiri ayni cift, her cift tam 1 gun, gun-platform toplami <= SINIR.
Kapilar (PASS/FAIL): satir sayisi + cift basina 7 tur, secim.dogrula (icerik K1-K4 dahil) her satirda, yasak/sezon/uzun tire,
"AstroLove" yalniz yok, hashtag/link kurallari, uzunluk sinirlari, saat penceresi, gunluk sinir, YouTube baslik cesitliligi.
Video seti onaysizsa (config onay bos) video satirlarinin kaynak hatalari 'EKSIK' sayilir (plan yazilir, takvime yazilmaz).
Cikis: 0 kapi PASS + eksik yok; 3 kapi PASS ama EKSIK; 1 kapi FAIL; 2 DUR.
Kullanim: plan78.py --baslangic 2026-12-14 --cikti PLAN.csv --ilk-no 101 --mevcut-en-buyuk 2 [--gunluk 1]"""
import argparse
import csv
import os
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icerik  # noqa: E402
import secim  # noqa: E402
import video_kaynak  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
METIN = os.path.join(KOK, "data/sosyal/metin")
ONCELIK = ['CANCER_LEO', 'SCORPIO_TAURUS', 'PISCES_VIRGO', 'CANCER_LIBRA']   # pin78_takvim.py ile ayni
TR, ET = ZoneInfo("Europe/Istanbul"), ZoneInfo("America/New_York")
# (platform, tur, icerik) ve cift sirasina (j = gun icindeki 0/1) gore ET saati; hepsi 10:00-12:00 ET icinde
SIRA7 = [("instagram", "karusel", "k"), ("facebook", "karusel", "k"), ("threads", "karusel", "k"),
         ("instagram", "reel", "v"), ("facebook", "reel", "v"), ("threads", "video", "v"), ("youtube", "short", "v")]
SAAT = {0: ["10:00", "10:05", "10:10", "11:00", "11:05", "11:10", "11:15"],
        1: ["10:30", "10:35", "10:40", "11:30", "11:35", "11:40", "11:45"]}
SINIR = {"instagram": 25, "facebook": 25, "threads": 25, "youtube": 6}   # guvenli ust sinir (IG 50/24s; YT kota; tahmin pay)
YT_KALIP = ["{A} + {B} as One Symbol? Zodiac Couple Gift Idea",
            "What {A} and {B} Look Like as One Sign | Couple Gift for Him or Her",
            "{A} and {B} Combined Zodiac Symbol | Personalized Gift for Couples",
            "One Symbol for {A} + {B}? Zodiac Gift for Boyfriend or Girlfriend",
            "{A} x {B}: Two Signs, One Symbol | Anniversary Gift Idea"]
FB_LINK = "Link in the first comment."
YT_LINK = "Shop link is on our channel page."
IG_LINK_RX = re.compile(r"(?i)link in (?:the |our )?bio")


def _etsy_yasak():
    """Tek kaynak etsy_common.METIN_KESIN + METIN_BAGLAM; modul calistirilmadan (ag/requests yok) sabit olarak okunur."""
    import ast
    agac = ast.parse(open(os.path.join(KOK, "scripts/etsy/etsy_common.py"), encoding="utf-8").read())
    d = {}
    for n in agac.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and getattr(n.targets[0], "id", "") in ("METIN_KESIN", "METIN_BAGLAM"):
            d[n.targets[0].id] = ast.literal_eval(n.value)
    if set(d) != {"METIN_KESIN", "METIN_BAGLAM"} or not d["METIN_KESIN"]:
        raise SystemExit("DUR: etsy_common METIN_KESIN / METIN_BAGLAM okunamadi")
    return d["METIN_KESIN"] + d["METIN_BAGLAM"]


SEZON = (r"\bvalentine(?:'s|’s|s)?\b|\bchristmas\b|\bxmas\b|\bholidays?\b|\bblack\s+friday\b|\bcyber\s+monday\b|"
         r"\bmother(?:'s|’s|s)?\s+day\b|\bfather(?:'s|’s|s)?\s+day\b|\bhalloween\b|\beaster\b|\bnew\s+year\b|"
         r"\b14\s*(?:th\s+)?(?:of\s+)?feb(?:ruary)?\b|\bfeb(?:ruary)?\s+14\b|(?<![/\d])\b20\d\d\b")
YASAK = [("sezonluk", re.compile(SEZON, re.I)), ("AstroLove (Art'siz)", re.compile(r"(?i)astrolove(?!art)")),
         ("uzun/orta tire", re.compile("[–—]")), ("premium / long-lasting", re.compile(r"(?i)\bpremium\b|\blong[\s-]lasting\b"))] + \
        [(ad, re.compile(rx, re.I)) for ad, rx in _etsy_yasak()]


def yasak_bul(t):
    for ad, rx in YASAK:
        m = rx.search(t)
        if m:
            return f"{ad} '{m.group(0)}'"
    return ""


def sira():
    with open(os.path.join(KOK, "data/sosyal/pinterest/SIRA_78.csv"), encoding="utf-8") as f:
        s = [r["cift"] for r in sorted(csv.DictReader(f), key=lambda r: int(r["sira"]))]
    return ONCELIK + [c for c in s if c not in ONCELIK]


def metinler(kok=METIN):
    out = {}
    for ad in ("IG_KARUSEL_78", "IG_REEL_78", "FACEBOOK_78", "THREADS_78", "YOUTUBE_SHORTS_78"):
        with open(os.path.join(kok, ad + ".csv"), encoding="utf-8") as f:
            for r in csv.DictReader(f):
                k = (ad, r["cift_anahtari"].strip())
                if k in out:
                    raise ValueError(f"metin dosyasinda tekrar: {k}")
                out[k] = r
    return out


def etiketler(cift, platform):
    a, b = [x.lower() for x in cift.split("_", 1)]
    burc = [f"#{a}"] + ([f"#{b}"] if b != a else [])
    if platform == "youtube":   # en cok 3, burc adlari dahil
        return burc + ["#zodiaccouple"]
    return burc + ["#zodiaccouple", "#astrologygift", "#personalizedgift"]   # instagram: en cok 5, ikisi burc


def _paragraflar(t):
    return [p.strip() for p in (t or "").strip().split("\n\n") if p.strip()]


def _hashtagsiz(t):
    return [p for p in _paragraflar(t) if not all(w.startswith("#") for w in p.split())]


def metin_kur(platform, tur, m, cift, i, link, ai):
    A, B = [x.capitalize() for x in cift.split("_", 1)]
    if platform == "instagram":
        p = _hashtagsiz(m[("IG_KARUSEL_78" if tur == "karusel" else "IG_REEL_78", cift)]["caption"])
        return "\n\n".join(p + [ai, " ".join(etiketler(cift, platform))])
    if platform == "facebook":
        r = m[("FACEBOOK_78", cift)]
        p = _hashtagsiz(r["gonderi_metni"] if tur == "karusel" else r["reel_caption"])
        return "\n\n".join(p + [ai, FB_LINK])
    if platform == "threads":
        return "\n\n".join([m[("THREADS_78", cift)]["metin"].strip(), ai, link])
    r = m[("YOUTUBE_SHORTS_78", cift)]
    baslik = YT_KALIP[i % len(YT_KALIP)].format(A=A, B=B)
    return "\n".join([baslik] + ["\n\n".join(_hashtagsiz(r["aciklama"]) + [YT_LINK, ai, " ".join(etiketler(cift, platform))])])


DUZENLER = ("eski", "156", "78")
SAAT78 = ["10:00", "10:05", "10:10", "19:00", "19:05", "19:10", "19:15"]   # SIRA7 sirasiyla (duzen 78), ET


def gunler(bas, hafta_sonu=False):
    """bas gununden itibaren hafta ici gunler (ET haftasi; saatler 10-12 ET oldugu icin TR gunu ile ayni); hafta_sonu: her gun."""
    g = bas
    while True:
        if hafta_sonu or g.weekday() < 5:
            yield g
        g += timedelta(days=1)


def plan(bas, gunluk, ilk_no=1, metin_kok=METIN, duzen="eski"):
    if duzen not in DUZENLER:
        raise ValueError(f"duzen {duzen!r} desteklenmiyor {DUZENLER}")
    if duzen in ("156", "78") and gunluk != 1:
        raise ValueError(f"duzen {duzen} yalniz --gunluk 1")
    ayar = icerik.ayar()
    ai = ayar.get("ai_cumlesi") or ""
    mt = metinler(metin_kok)
    ids = {c: lid for lid, c in icerik.poster78().items()}
    ciftler = sira()
    satirlar = []
    gg = gunler(bas, hafta_sonu=(duzen in ("156", "78")))
    for k, c in enumerate(ciftler):
        if k % gunluk == 0:
            gun = next(gg)
            gun_v = next(gg) if duzen == "156" else gun   # 156: video ertesi gun (karusel gunu ile ayri)
        j = k % gunluk
        link = f"https://astroloveart.etsy.com/listing/{ids[c]}"
        kar = icerik.karusel_yollari(c, ayar)
        try:
            vid, kap = video_kaynak.yol(c), video_kaynak.kapak_yol(c)
        except ValueError:
            vid = kap = ""
        alt = " || ".join(mt[("IG_KARUSEL_78", c)][f"alt_metin_{x}"].strip() for x in range(1, 5))
        for (platform, tur, ic), hh in zip(SIRA7, SAAT78 if duzen == "78" else SAAT[j]):
            t = datetime.combine(gun_v if ic == "v" else gun, datetime.strptime(hh, "%H:%M").time(), tzinfo=ET).astimezone(TR)
            satirlar.append({"tarih_saat_TR": t.strftime("%Y-%m-%d %H:%M"), "platform": platform, "tur": tur,
                             "medya": ";".join(kar) if ic == "k" else vid, "kapak": "" if ic == "k" else kap,
                             "metin": metin_kur(platform, tur, mt, c, k, link, ai), "link": link,
                             "pano": (mt[("THREADS_78", c)]["konu_etiketi"].strip() if platform == "threads" else
                                      mt[("YOUTUBE_SHORTS_78", c)]["etiketler"].strip() if platform == "youtube" else ""),
                             "yz_beyani": ayar.get("yz_beyani") or "", "gorunurluk": "public" if platform == "youtube" else "",
                             "alt_metin": alt if (ic == "k" and platform == "instagram") else "",
                             "ONAY": "", "ONAY_OZET": "", "DURUM": "", "sonuc_no": "", "not": f"PLAN78 {c} {ic}",
                             "_cift": c, "_ic": ic})
    satirlar.sort(key=lambda s: (s["tarih_saat_TR"], s["platform"]))
    for k, s in enumerate(satirlar):
        s["satir_no"] = str(ilk_no + k)
    return satirlar


DUZEN_AD = {"eski": "hafta ici", "156": "156 gun hafta sonu dahil", "78": "78 gun hafta sonu dahil (10:00/19:00 ET)"}
EKSIK_RX = re.compile(r"kaynagi onayli degil \(Serdar onayi")   # yalniz onay eksigi; klasor/kalip/cift hatalari FAIL


def kapilar(satirlar, gunluk, duzen="eski"):
    """(hatalar, eksikler). Eksik: yalniz video seti onaysizken video kaynak hatalari."""
    h, eksik = [], []
    if duzen not in DUZENLER:
        return [f"duzen {duzen!r} desteklenmiyor"], eksik
    if duzen == "156":
        h += kapi156(satirlar)
    if duzen == "78":
        h += kapi78(satirlar)
    v_onay = bool(video_kaynak.ONAY_RX.match((video_kaynak.ayar().get("onay") or "").strip()))
    if len(satirlar) != 78 * 7:
        h.append(f"satir sayisi {len(satirlar)} != 546")
    say = Counter((s["_cift"], s["platform"], s["tur"]) for s in satirlar)
    if any(v != 1 for v in say.values()) or len(say) != 78 * 7 or len({s["_cift"] for s in satirlar}) != 78:
        h.append("cift/platform/tur tekrar ya da eksik (cift basina 7)")
    gunp = Counter((et_zaman(s).date().isoformat(), s["platform"], s["tur"]) for s in satirlar)   # gun ET'ye gore (78: 19:xx ET = TR ertesi gun)
    for (g, p, tr), v in gunp.items():
        if v > min(gunluk, SINIR[p]):
            h.append(f"{g} {p}/{tr}: {v} gonderi > {gunluk}")
    yt = []
    for s in satirlar:
        n, t, p = s["satir_no"], s["metin"], s["platform"]
        for e in secim.dogrula(s):
            (eksik if (not v_onay and s["_ic"] == "v" and EKSIK_RX.search(e)) else h).append(f"satir {n} {p}/{s['tur']}: {e}")
        y = yasak_bul(t + "\n" + s.get("alt_metin", ""))
        if y:
            h.append(f"satir {n}: yasak/sezonluk ifade {y}")
        adres = re.findall(r"https?://\S+", t)
        if p == "threads":
            if adres != [s["link"]]:
                h.append(f"satir {n}: Threads metninde yalniz ilan linki olmali")
        elif adres:
            h.append(f"satir {n}: metinde adres var (IG bio, FB ilk yorum, YT kanal sayfasi)")
        if IG_LINK_RX.search(t) and p != "instagram":
            h.append(f"satir {n}: 'link in bio' yalniz Instagram'da")
        if p == "instagram" and not IG_LINK_RX.search(t):
            h.append(f"satir {n}: Instagram metninde 'link in bio' yok")
        etk = re.findall(r"#\w+", t)
        a_, b_ = [x.lower() for x in s["_cift"].split("_", 1)]
        if p in ("instagram", "youtube"):
            sinir = 5 if p == "instagram" else 3
            if len(etk) > sinir or f"#{a_}" not in etk or f"#{b_}" not in etk:
                h.append(f"satir {n}: hashtag kurali ({p} <= {sinir}, burc adlari)")
        if p in ("facebook", "threads") and etk:
            h.append(f"satir {n}: {p} metninde hashtag")
        if p == "facebook" and not t.rstrip().endswith(FB_LINK):
            h.append(f"satir {n}: Facebook metni ilk yorum cumlesiyle bitmiyor")
        if p == "youtube":
            ilk = t.splitlines()[0]
            yt.append(ilk)
            if re.search(r"[<>]", ilk) or len(ilk) > 100:
                h.append(f"satir {n}: YouTube basligi < > ya da > 100")
            if YT_LINK not in t:
                h.append(f"satir {n}: YouTube kanal sayfasi cumlesi yok")
        if p == "instagram" and s["tur"] == "karusel" and len(secim.alt_parcalari(s)) != 4:
            h.append(f"satir {n}: Instagram karuselinde 4 alt metin yok")
        et = et_zaman(s)
        if duzen == "78":
            pass   # saat penceresi kapi78'de (karusel 10:xx, video 19:xx ET)
        elif (et.weekday() >= 5 and duzen != "156") or not (10 <= et.hour < 12):
            h.append(f"satir {n}: saat {'hafta ici ' if duzen != '156' else ''}10:00-12:00 ET disinda ({et:%a %H:%M} ET)")
    if len({re.sub(r"\b(?:" + "|".join(video_kaynak.BURCLAR) + r")\b", "", x, flags=re.I) for x in yt}) < min(4, len(yt)):
        h.append("YouTube basliklarinda 4'ten az farkli kalip")
    return h, eksik


def et_zaman(s):
    return datetime.strptime(s["tarih_saat_TR"], "%Y-%m-%d %H:%M").replace(tzinfo=TR).astimezone(ET)


def kapi78(satirlar):
    """78 gunluk duzen (KARARLAR_20261216_17): 78 ardisik ET gunu (bosluk yok), her gun IG/FB/Threads tam 1 karusel + 1 video,
    YouTube tam 1 (short), gunun 7 satiri ayni cift, her cift tam 1 gunde, gun-platform toplami <= SINIR; saat penceresi
    karusel 10:00-10:59 ET, video 19:00-19:59 ET."""
    h = []
    gun = lambda s: et_zaman(s).date()
    gs = sorted({gun(s) for s in satirlar})
    if len(gs) != 78 or (gs and (gs[-1] - gs[0]).days != 77):
        h.append(f"78 duzen: {len(gs)} farkli gun, ardisik 78 gun degil")
    pt = Counter((gun(s), s["platform"], "k" if s["tur"] == "karusel" else "v") for s in satirlar)
    pg = Counter((gun(s), s["platform"]) for s in satirlar)
    gc = {}
    for s in satirlar:
        gc.setdefault(gun(s), set()).add(s["_cift"])
    for g in gs:
        for p in ("instagram", "facebook", "threads"):
            for ic in ("k", "v"):
                if pt[(g, p, ic)] != 1:
                    h.append(f"78 duzen: {g} {p} {'karusel' if ic == 'k' else 'video'} {pt[(g, p, ic)]} (her gun tam 1)")
        if pt[(g, "youtube", "v")] != 1 or pt[(g, "youtube", "k")] != 0:
            h.append(f"78 duzen: {g} youtube {pg[(g, 'youtube')]} (her gun tam 1 short)")
        for p, sinir in SINIR.items():
            if pg[(g, p)] > sinir:
                h.append(f"78 duzen: {g} {p} {pg[(g, p)]} > gunluk sinir {sinir}")
        if len(gc[g]) != 1:
            h.append(f"78 duzen: {g} gunde birden cok cift ({', '.join(sorted(gc[g]))})")
    cg = {}
    for s in satirlar:
        cg.setdefault(s["_cift"], set()).add(gun(s))
    for c, v in sorted(cg.items()):
        if len(v) != 1:
            h.append(f"78 duzen: {c} {len(v)} farkli gunde (tam 1 gun)")
    if len(cg) != 78:
        h.append(f"78 duzen: {len(cg)} farkli cift != 78")
    for s in satirlar:
        t, kar = et_zaman(s), s["tur"] == "karusel"
        if t.hour != (10 if kar else 19):
            h.append(f"78 duzen: satir {s.get('satir_no', '?')} {s['platform']}/{s['tur']} {t:%H:%M} ET "
                     f"{'10:00-10:59' if kar else '19:00-19:59'} ET disinda")
    return h


def kapi156(satirlar):
    """156 gunluk duzen: 156 ardisik gun (bosluk yok), IG/FB/Threads her gun tam 1 gonderi, bir gunde tek icerik turu
    (karusel ya da video), YouTube yalniz video gunlerinde tam 1, her ciftin karusel gunu + 1 = video gunu."""
    h = []
    gun = lambda s: date.fromisoformat(s["tarih_saat_TR"][:10])   # 10-12 ET = 17-19 TR (EDT) / 18-20 TR (EST): TR gunu ET gunu ile ayni
    gs = sorted({gun(s) for s in satirlar})
    if len(gs) != 156 or (gs and (gs[-1] - gs[0]).days != 155):
        h.append(f"156 duzen: {len(gs)} farkli gun, ardisik 156 gun degil")
    pg = Counter((gun(s), s["platform"]) for s in satirlar)
    for g in gs:
        for p in ("instagram", "facebook", "threads"):
            if pg[(g, p)] != 1:
                h.append(f"156 duzen: {g} {p} {pg[(g, p)]} gonderi (her gun tam 1)")
        turler = {s["_ic"] for s in satirlar if gun(s) == g}
        if len(turler) != 1:
            h.append(f"156 duzen: {g} karusel ve video ayni gunde")
        if pg[(g, "youtube")] != (1 if turler == {"v"} else 0):
            h.append(f"156 duzen: {g} youtube {pg[(g, 'youtube')]} (yalniz video gununde 1)")
    cg = {}
    for s in satirlar:
        cg.setdefault((s["_cift"], s["_ic"]), set()).add(gun(s))
    for c in sorted({s["_cift"] for s in satirlar}):
        k, v = cg.get((c, "k"), set()), cg.get((c, "v"), set())
        if len(k) != 1 or len(v) != 1 or (min(v) - min(k)).days != 1:
            h.append(f"156 duzen: {c} karusel/video gunleri ardisik degil")
    return h


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--baslangic", required=True)
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--gunluk", type=int, default=1, help="gunde kac cift (1-2)")
    ap.add_argument("--metin-kok", default=METIN)
    ap.add_argument("--duzen", choices=DUZENLER, default="eski",
                    help="eski: hafta ici, cift basina 1 gun (varsayilan); 156: hafta sonu dahil, karusel ve video ayri gun; "
                         "78: hafta sonu dahil her gun 1 cift (karusel 10:00 ET, video 19:00 ET)")
    ap.add_argument("--ilk-no", type=int, required=True, help="takvimdeki en buyuk satir_no'dan buyuk olmali")
    ap.add_argument("--mevcut-en-buyuk", type=int, required=True, help="takvimdeki en buyuk satir_no (cakisma kapisi)")
    x = ap.parse_args(argv)
    if x.duzen in ("156", "78") and x.gunluk != 1:
        print(f"DUR: --duzen {x.duzen} yalniz --gunluk 1")
        return 2
    if not 1 <= x.gunluk <= len(SAAT):
        print(f"DUR: gunluk {x.gunluk} desteklenmiyor (1-{len(SAAT)})")
        return 2
    if x.ilk_no <= x.mevcut_en_buyuk:
        print(f"DUR: --ilk-no {x.ilk_no} takvimdeki en buyuk satir_no {x.mevcut_en_buyuk} ile cakisir")
        return 2
    try:
        satirlar = plan(date.fromisoformat(x.baslangic), x.gunluk, x.ilk_no, x.metin_kok, x.duzen)
    except (ValueError, KeyError, OSError) as e:
        print(f"DUR: {type(e).__name__} {e}")
        return 2
    h, eksik = kapilar(satirlar, x.gunluk, x.duzen)
    kok, uz = os.path.splitext(x.cikti)
    yol = x.cikti if (not h and not eksik) else f"{kok}_{'FAIL' if h else 'EKSIK'}{uz}"   # takvime yapistirilmasin
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=secim.SUTUNLAR, extrasaction="ignore")
        w.writeheader()
        w.writerows(satirlar)
    son = max(s["tarih_saat_TR"] for s in satirlar)
    print(f"PLAN78 satir {len(satirlar)} | {x.gunluk} cift/gun, {DUZEN_AD[x.duzen]} | {satirlar[0]['tarih_saat_TR'][:10]} -> {son[:10]}")
    es = {e.split(" ", 2)[1] for e in eksik}
    print(f"PLAN78 eksik: {len(es)} satir (video seti onayi yok: video satirlari); ornek: {eksik[0] if eksik else '-'}")
    for e in h[:20]:
        print(f"FAIL {e}")
    print("KAPI " + ("PASS" if not h else f"FAIL ({len(h)})"))
    print(f"PLAN78 dosya {yol}")
    print("HAZIRLIK " + ("TAMAM" if not eksik else f"EKSIK ({len(es)} satir): takvime YAZILMAZ"))
    if h:
        return 1
    return 0 if not eksik else 3


if __name__ == "__main__":
    sys.exit(main())
