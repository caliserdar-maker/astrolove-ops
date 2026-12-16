"""Icerik kapilari (KARARLAR_20261209_280; Merkez gorevi 9-10 Ara 2026). Ayar: config/sosyal_icerik.json (kapilar=acik).
Serdar kararlari: her cift icin ayni icerik tum platformlarda; gorsel = IG v6 4'lu karusel (ig-1..ig-4, 1080x1350); video = 15 sn
dikey, son kareler cift kapagi (K6); video kapagi her platformda cift kapagi; AI beyani her platformda dogru ve tutarli; satilmayan
urun (kupa, YD78) yok; link = ayni ciftin aktif poster ilani.

Kapilar (her biri bilinen PASS + FAIL testli, test_yayin.py senaryo_icerik*):
  K1 cift / kapak eslesmesi : link ilani, medya ve kapak AYNI cifte ait (dosya adlarindan + data/pod/pod78_ids.csv)
  K2 medya sayisi            : karusel tam 4 gorsel (ig-1..ig-4 sirayla, onayli IG v6 seti); video satiri tam 1 MP4 + 1 kapak
  K3 AI beyani               : yz_beyani = ayardaki deger (platform AI isareti yok, KARARLAR_20261216_58); metinde AI cumlesi YOK (Serdar 16 Ara:
                               semboller elle cizildi, AI yalniz mockup; eski "her metinde ayni AI cumlesi" kurali kaldirildi)
  K4 satilmayan urun yok     : metin / alt metin / konu etiketinde kupa ve yildonumu (YD78) ifadesi yok; link yalniz poster78 ilani
  K5 link aktif              : yayin ve onay aninda LINK_DURUM.json (sosyal-link-kontrol, Etsy salt okuma) taze ve ilan 'active'
  K6 kapak karesi            : (onayla) videonun son 12 karesi cift kapagiyla ayni (15x15 blok farkinin en buyugu < esik;
                               esik onayli kapakla olculdu, config kapak_kare_not). Ilk kareler OLCULMEZ (Merkez karari 16 Ara
                               2026): onayli tasarimda kare 0-3 kapak, ~4. kareden sonraki sahneye gecis var; videonun onayli
                               set oldugu K1 (klasor/ad) ve K7 (video sha256 = olculen onayli video; ilk kare kendi cifti) ile,
                               metin K8 ile bayt bayt korunur. Video 1080x1920, sure config
                               video_sure_min..video_sure_max (onayli set 16.2 sn +- 0.3; config video_sure_not)
  K7 kapak kimligi           : (onayla) video ilk karesi 150x200 RGB ile 78 cift kapagina kiyaslanir; en yakin kendi cifti, < esik ve
                               en yakin baska ciftle arasinda >= pay; esik/pay 78 gercek setten olculur (k7_olc.py; config kapak_kimlik_not)
AI isareti (Serdar 16 Ara, KARARLAR_20261216_58: "hicbir yerde AI etiketi yok"): hicbir kanalda gonderilmez (YT
containsSyntheticMedia acikca false); yz_beyani yalniz K3 + ONAY_OZET sutunu. Metinde AI cumlesi yasagi (AI_METIN_RX) surer.
Sinir: K1 cifti dosya adlarindan okur; kapak goruntusunun gercekten o cifti gosterdigi (OCR) olculmez, kapak uretim QC'sinde.
Saf fonksiyonlar; K6 yerel ffmpeg/ffprobe cagirir (ag yok)."""
import csv
import json
import math
import os
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import video_kaynak

KOK = Path(__file__).resolve().parents[3]
AYAR = Path(os.environ.get("SOSYAL_ICERIK_AYAR", KOK / "config/sosyal_icerik.json"))
IZINLI = {("instagram", "karusel"), ("instagram", "reel"), ("facebook", "karusel"), ("facebook", "reel"),
          ("threads", "karusel"), ("threads", "video"), ("youtube", "short")}
VIDEO_TUR = {"reel", "short", "video"}
LINK_RX = re.compile(r"^https://astroloveart\.etsy\.com/listing/(\d+)$")


def ayar():
    """Okunamayan ayar KAPALI sayilmaz: kapilar acik kalir ve her satir 'ayar okunamadi' ile reddedilir (fail closed)."""
    try:
        d = json.loads(AYAR.read_text())
    except (OSError, ValueError):
        d = None
    if not isinstance(d, dict):
        return {"kapilar": "acik", "_bozuk": True}
    return d


def acik(d=None):
    return (d or ayar()).get("kapilar") != "kapali"


def poster78():
    """listing_id -> cift (data/pod/pod78_ids.csv; 78 poster ilani)."""
    with open(KOK / "data/pod/pod78_ids.csv", encoding="utf-8") as f:
        return {r["listing_id"].strip(): r["cift"].strip() for r in csv.DictReader(f)}


def link_cifti(link, ids=None):
    m = LINK_RX.match((link or "").strip())
    if not m:
        return None, None
    return m.group(1), (ids if ids is not None else poster78()).get(m.group(1))


def karusel_yollari(cift, d=None):
    d = d or ayar()
    a, b = cift.lower().split("_", 1)
    kok, kalip = (d.get("karusel_kok") or "").rstrip("/"), d.get("karusel_kalip") or ""
    n = int(d.get("karusel_adet") or 0)
    if not (kok and kalip and n):
        return []
    return [f"{kok}/{kalip.format(CIFT=cift, a=a, b=b, i=i)}" for i in range(1, n + 1)]


# Tek basina "ai" kelimesi (buyuk/kucuk harf fark etmez; "said", "gain", "Aiden", "Hawaii" icinde DEGIL; sanatci adi "Ai Weiwei" DEGIL),
# "#ai..." etiketleri (#aiart, #ai, #aigenerated; "#thaiart", "#haiku" DEGIL), "A.I.", "yapay zeka/zeka" ve Turkce ekli bicimleri
# (zekayla, zekadan, zekanin, zeka'yla), "YZ ile/destekli/yardimiyla/tarafindan" (yalniz BUYUK harf YZ + bu sozcuklerden biri: tek
# basina "YZ" bas harf, kod ya da baska kisaltma olabilir, yakalanmaz), arac adlari Midjourney, ChatGPT, DALL-E (DALL-E, DALL·E,
# DALL E, dalle) ve Stable Diffusion.
AI_METIN_RX = re.compile(r"(?i:\bai\b(?![\s-]*wei[\s-]?wei\b)|#ai\w*|\ba\.\s?i\.?(?!\w)|artificial intelligence"
                         r"|\bai[\s-]+(?:generated|assisted|tools?|art)\b"
                         r"|\byapay[\s-]*zek(?:a\u0302?|\u00e2)['\u2019]?\w*|\bmidjourney\b|\bchat\s?gpt\b"
                         r"|\bdall[\s\-\u00b7\u2027\u2022]?e\b|\bstable[\s-]?diffusion\b)"
                         # YZ / Yz (cumle basi) yalniz; tamamen kucuk "yz ile" yakalanmaz. re.IGNORECASE I/i <-> \u0130/\u0131
                         # eslemedigi icin buyuk harf bicimler (noktali \u0130 ve ASCII I) acikca yazili. Kesme ekleri: YZ'yle, YZ'den ...
                         r"|\bY[Zz](?:\s+(?:ile|destekli|yard\u0131m\u0131yla|taraf\u0131ndan"
                         r"|[\u0130I]le|Destekl[\u0130Ii]|Yard\u0131m\u0131yla|Taraf\u0131ndan"
                         r"|[\u0130I]LE|DESTEKL[\u0130I]|YARDIMIYLA|TARAFINDAN)"
                         r"|['\u2019](?:yle|yla|den|dan|nin|n\u0131n|de|da|ye|ya))\b")


def ai_cumlesi_bul(t, d=None):
    """K3 (Serdar 16 Ara 2026): metinde AI cumlesi YOK. Semboller elle cizildi, AI yalniz mockup; platform AI isaretleri
    hicbir kanalda gonderilmez (KARARLAR_20261216_58; YT containsSyntheticMedia acikca false).
    Kaldirilan cumle (ayar ai_cumlesi_kaldirildi) ve genel AI ifadeleri aranir; bulunan ifade ya da ''."""
    d = ayar() if d is None else d
    eski = (d.get("ai_cumlesi_kaldirildi") or "").strip()
    if eski and eski.lower() in (t or "").lower():
        return eski
    m = AI_METIN_RX.search(t or "")
    return m.group(0) if m else ""


def metin_alanlari(s):
    return "\n".join((s.get(k) or "") for k in ("metin", "alt_metin", "pano"))


def dogrula(s, ids=None):
    """K1-K4 hata listesi (bos = gecerli). kapilar=kapali ise bos."""
    d = ayar()
    if not acik(d):
        return []
    if d.get("_bozuk"):
        return ["icerik ayari (config/sosyal_icerik.json) okunamadi"]
    h = []
    p, tur = (s.get("platform") or "").strip(), (s.get("tur") or "").strip()
    if (p, tur) not in IZINLI:
        h.append(f"K2 {p}/{tur} planda yok (izinli: karusel + reel/video/short)")
    lid, cift = link_cifti(s.get("link"), ids)
    if not lid:
        h.append("K4 link aktif poster ilani bicimi degil (https://astroloveart.etsy.com/listing/<id>)")
    elif not cift:
        h.append(f"K4 link {lid} poster78 ilani degil (satilmayan / baska urun)")
    medya = [m.strip() for m in (s.get("medya") or "").split(";") if m.strip()]
    kapak = (s.get("kapak") or "").strip()
    if tur == "karusel":
        bek = karusel_yollari(cift, d) if cift else []
        if len(medya) != int(d.get("karusel_adet") or 0):
            h.append(f"K2 karusel {len(medya)} gorsel (tam {d.get('karusel_adet')} olmali)")
        elif cift and medya != bek:
            h.append("K1 karusel gorselleri bu ciftin onayli IG v6 seti degil ya da sira ig-1..ig-4 degil")
        if kapak:
            h.append("K2 karusel satirinda kapak olmaz")
    elif tur in VIDEO_TUR:
        if len(medya) != 1 or not medya[0].lower().endswith(".mp4"):
            h.append(f"K2 video satiri tam 1 MP4 olmali ({len(medya)} medya)")
        elif cift:
            vc = video_kaynak.video_cifti(medya[0])
            if vc is None:
                h.append(f"K1 {video_kaynak.medya_hatasi(medya[0]) or 'video onayli 15 sn setten degil'}")
            elif "_".join(vc).upper() != cift:
                h.append(f"K1 video cifti {'_'.join(vc).upper()} != link cifti {cift}")
        if not kapak:
            h.append("K1 video satirinda kapak yok (Reels cover / YT thumbnail cift kapagi olmali)")
        elif cift:
            kh = video_kaynak.kapak_hatasi(kapak)
            kc = video_kaynak.kapak_cifti(kapak)
            if kh:
                h.append(f"K1 {kh}")
            elif "_".join(kc).upper() != cift:
                h.append(f"K1 kapak cifti {'_'.join(kc).upper()} != link cifti {cift}")
    if p == "youtube" and not str(d.get("yt_kategori") or "").strip().isdigit():
        h.append("K2 yt_kategori ayarda yok (YouTube kategorisi varsayilanla gonderilmez)")
    yz = (s.get("yz_beyani") or "").strip()
    if yz != d.get("yz_beyani"):
        h.append(f"K3 yz_beyani '{yz}' != ayar '{d.get('yz_beyani')}' (tum platformlarda ayni olmali)")
    if d.get("ai_cumlesi"):
        h.append("K3 ayarda ai_cumlesi var: AI cumlesi metinlere eklenmez (Serdar karari 16 Ara; ai_cumlesi_kaldirildi)")
    ai = ai_cumlesi_bul(metin_alanlari(s), d)
    if ai:
        h.append(f"K3 metinde AI cumlesi/ifadesi var: '{ai}' (beyan yalniz platform alaninda)")
    rx = d.get("satilmayan_rx") or ""
    try:
        m = re.search(rx, metin_alanlari(s)) if rx else None
    except re.error:
        m, rx = None, ""
        h.append("K4 satilmayan_rx gecersiz")
    if not rx:
        h.append("K4 satilmayan urun deseni ayarda yok")
    elif m:
        h.append(f"K4 satilmayan urun ifadesi: '{m.group(0)}'")
    return h


def link_durum_kapisi(s, durum, simdi):
    """K5: durum = LINK_DURUM.json icerigi (dict) ya da None. Hata metni ya da ''."""
    d = ayar()
    if not acik(d):
        return ""
    lid, _ = link_cifti(s.get("link"))
    if not lid:
        return "K5 link bicimi"
    if not isinstance(durum, dict):
        return "K5 link durumu okunamadi (sosyal-link-kontrol kosmadi?)"
    try:
        t = datetime.fromisoformat(str(durum.get("olcum")))
        if t.tzinfo is None:
            raise ValueError
    except ValueError:
        return "K5 link durumu zamani okunamadi"
    yas = simdi.astimezone(timezone.utc) - t.astimezone(timezone.utc)
    if yas > timedelta(hours=float(d.get("link_taze_saat") or 0)) or yas < timedelta(minutes=-5):
        return f"K5 link durumu bayat ({int(yas.total_seconds() // 3600)} saat)"
    st = (durum.get("ilanlar") or {}).get(lid)
    if st != "active":
        return f"K5 ilan {lid} aktif degil ({st or 'olcumde yok'})"
    return ""


W, H, BLOK = 270, 480, 15
SON_KARE = 12   # son 12 kare saf kapak (onayli set VIDEO15_E3_78_20261211_v2, 16 Ara olcumu: 4 ciftte son 12 kare 1.1).
# Ilk kareler K6'da olculmez: onayli sette yalniz kare 0-3 kapak (1.1), ~4. kareden sonraki sahneye gecis (kare 14: 22-40);
# eski "kare 0-17 saf kapak" notu yanlisti, onay kosusu 49813777861'de 312 video satirinin hepsi bu yuzden K6'dan kaldi.


def _gri(yol, tum=False):
    """ffmpeg ile gri, 270x480 kareler (bayt). tum=False: yalniz ilk kare."""
    arg = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(yol), "-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo"]
    if not tum:
        arg += ["-frames:v", "1"]
    r = subprocess.run(arg + ["-"], capture_output=True, timeout=300)
    if r.returncode != 0 or not r.stdout or len(r.stdout) % (W * H):
        raise ValueError(f"ffmpeg okuyamadi ({r.returncode})")
    return r.stdout


def _rgb(yol, w=150, h=200):
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(yol), "-vf", f"scale={w}:{h},format=rgb24", "-frames:v", "1",
                        "-f", "rawvideo", "-"], capture_output=True, timeout=120)
    if r.returncode != 0 or len(r.stdout) != w * h * 3:
        raise ValueError(f"ffmpeg okuyamadi ({r.returncode})")
    return r.stdout


_KAPAK_ONBELLEK = {}


_FFMPEG = {}


def ffmpeg_surum():
    """`ffmpeg -version` ilk satiri. K7 olcutu ffmpeg surumune bagli (10 Ara: ayni vaka yerel 6.1.1'de 5.01, Actions runner'inda 3.17)."""
    if "s" not in _FFMPEG:
        try:
            r = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, timeout=30)
            _FFMPEG["s"] = (r.stdout.splitlines() or [""])[0].split(" Copyright")[0].strip() if r.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            _FFMPEG["s"] = ""
    return _FFMPEG["s"]


def ffmpeg_surum_kapisi(olcum=None):
    """sosyal-yayin (yayin + onayla isleri): runner ffmpeg surumu K7_OLCUM.json'daki surumle ayni olmali ('' = ayni).
    K7 olcutu surume bagli; farkli surumde DUR (is akisi acik hata verir)."""
    olcum = olcum if olcum is not None else olcum_oku()
    bek = (olcum or {}).get("ffmpeg") or ""
    if not bek:
        return "K7_OLCUM.json yok ya da ffmpeg surumu kayitli degil"
    simdi = ffmpeg_surum()
    if simdi != bek:
        return f"ffmpeg surumu '{simdi or '-'}' != K7_OLCUM.json '{bek}' (runner imaji / ffmpeg sabitlemesi bozuk); DUR"
    return ""


# Sabit ffmpeg kurulumu (sosyal-yayin + sosyal-k7-olcum, apt "<paket>=$FFMPEG_APT"): ffmpeg ve kullandigi kutuphane paketleri AYNI
# derleme (ubuntu-26.04 resolute Release 7:8.0.1-3ubuntu2). K7_OLCUM.json yalniz "ffmpeg version" satirini kaydeder; kutuphane
# satirlari icin: paket surumleri = FFMPEG_APT (dpkg) ve `ffmpeg -version` lib satirlarinda derleme = calisma surumu.
FFMPEG_PAKETLER = ("ffmpeg", "libavutil60", "libavcodec62", "libavformat62", "libavfilter11", "libavdevice62", "libswscale9",
                   "libswresample6")
FFMPEG_KUTUPHANE = ("libavutil", "libavcodec", "libavformat", "libavdevice", "libavfilter", "libswscale", "libswresample")
_LIB_RX = re.compile(r"^(lib[a-z]+)\s+([0-9][0-9.\s]*?)\s*/\s*([0-9][0-9.\s]*?)\s*$")


def ffmpeg_kurulum_kapisi(apt, cikti=None, sorgu=None):
    """'' = kurulum sabit derleme. apt: FFMPEG_APT (or. 7:8.0.1-3ubuntu2). cikti: `ffmpeg -version` metni; sorgu(paket) -> dpkg surumu
    (testte enjekte). Kontrol: her FFMPEG_PAKETLER paketi apt surumunde; her FFMPEG_KUTUPHANE lib satiri var ve derleme = calisma."""
    if not apt:
        return "FFMPEG_APT tanimsiz (is akisi env'i); kurulum dogrulanamadi"
    if sorgu is None:
        def sorgu(pk):
            r = subprocess.run(["dpkg-query", "-W", "-f=${Version}", pk], capture_output=True, text=True, timeout=30)
            return r.stdout.strip() if r.returncode == 0 else ""
    if cikti is None:
        try:
            cikti = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, timeout=30).stdout
        except (OSError, subprocess.SubprocessError):
            cikti = ""
    h = [f"{pk} {sorgu(pk) or 'yok'} != {apt}" for pk in FFMPEG_PAKETLER if sorgu(pk) != apt]
    lib = {}
    for sat in (cikti or "").splitlines():
        m = _LIB_RX.match(sat.strip())
        if m:
            lib[m.group(1)] = (re.sub(r"\s", "", m.group(2)), re.sub(r"\s", "", m.group(3)))
    h += [f"{k} satiri yok" for k in FFMPEG_KUTUPHANE if k not in lib]
    h += [f"{k} derleme {v[0]} != calisma {v[1]}" for k, v in sorted(lib.items()) if v[0] != v[1]]
    return ("ffmpeg kurulumu sabit derleme degil: " + "; ".join(h)) if h else ""


def olcum_hatasi(olcum, adet):
    """K7 olcum kaydinin ic tutarliligi ('' = gecerli): sayilar sonlu ve pozitif, adet = ayar, esik = max_kendi + pay,
    pay = (min_komsu - max_kendi) / 2 (k7_olc formulu), min_komsu > max_kendi, kapak ve video sha256'lari adet kadar."""
    try:
        s = {k: float(olcum[k]) for k in ("esik", "pay", "max_kendi", "min_komsu")}
        n = int(olcum["adet"])
        ks, vs = dict(olcum["kapak_sha256"]), dict(olcum["video_sha256"])
    except (KeyError, TypeError, ValueError):
        return "K7 olcum dosyasi bicim disi"
    if not all(math.isfinite(v) for v in s.values()) or min(s.values()) <= 0:
        return "K7 olcum dosyasinda sonlu olmayan ya da pozitif olmayan deger"
    if n != adet or len(ks) != adet or set(ks) != set(vs):
        return f"K7 olcum adedi {n} / kapak {len(ks)} / video {len(vs)} != {adet}"
    if s["min_komsu"] <= s["max_kendi"] or abs(s["pay"] - (s["min_komsu"] - s["max_kendi"]) / 2) > 0.002 \
            or abs(s["esik"] - (s["max_kendi"] + s["pay"])) > 0.002:
        return "K7 olcum kaydi k7_olc formuluyle tutarsiz (elle yazilmis olabilir)"
    return ""


def olcum_oku(d=None):
    """K7 olcum dosyasi (k7_olc.py yazar). Yoksa / bozuksa None."""
    d = d or ayar()
    yol = d.get("kapak_kimlik_olcum") or ""
    if not yol:
        return None
    try:
        j = json.loads((KOK / yol).read_text())
    except (OSError, ValueError):
        return None
    return j if isinstance(j, dict) else None


def _sha(yol):
    import hashlib
    return hashlib.sha256(Path(yol).read_bytes()).hexdigest()


def fark_tablosu(video, kapaklar):
    """{CIFT: video ilk karesi ile kapak arasi 150x200 RGB ortalama mutlak fark}. k7_olc.py ile AYNI yontem."""
    v = _rgb(video)
    fark = {}
    for c, y in kapaklar.items():
        anahtar = (str(y), Path(y).stat().st_mtime_ns, Path(y).stat().st_size)
        if anahtar not in _KAPAK_ONBELLEK:
            _KAPAK_ONBELLEK[anahtar] = _rgb(y)
        k = _KAPAK_ONBELLEK[anahtar]
        fark[c] = sum(abs(x - z) for x, z in zip(v, k)) / len(k)
    return fark


def kimlik_kapisi(video, cift, kapaklar, olcum=None, adet=None):
    """K7: kapaklar = {CIFT: yerel kapak yolu} (tum set). Hata metni ya da ''.
    PASS: en yakin kapak kendi cifti, kendi fark < esik, (en yakin BASKA cift - kendi) >= pay (esitlikte alfabetik karar yok).
    esik / pay ve kapak sha256'lari olcum dosyasindan (k7_olc.py, 78 gercek set); dosya yoksa ya da set farkliysa FAIL."""
    d = ayar()
    olcum = olcum if olcum is not None else olcum_oku(d)
    adet = int(adet if adet is not None else d.get("kapak_kimlik_adet") or 0)
    if not olcum:
        return "K7 esik olculmedi (data/sosyal/olcum/K7_OLCUM.json yok; k7_olc.py 78 gercek video + kapak setinde kosulur)"
    oh = olcum_hatasi(olcum, adet)
    if oh:
        return oh
    esik, pay = float(olcum["esik"]), float(olcum["pay"])
    try:   # metin / gecersiz deger cokertmez: yalniz bu satir FAIL (fail closed), diger satirlar islenir
        ust = float(d.get("kapak_kimlik_esik_ust") or 0)
    except (TypeError, ValueError):
        ust = 0.0
    if not math.isfinite(ust) or ust <= 0:
        return "K7 esik ust siniri ayarda yok ya da gecersiz"
    esik = min(esik, ust)   # kapi gevsetme yasagi: olcum Merkez dayanagindan (4.0) gevsek esik veremez
    sha = dict(olcum["kapak_sha256"])
    vsha = dict(olcum["video_sha256"])
    if not olcum.get("ffmpeg") or olcum.get("ffmpeg") != ffmpeg_surum():
        return f"K7 ffmpeg surumu olcumden farkli ({olcum.get('ffmpeg') or '-'} / simdi {ffmpeg_surum() or '-'}); ayni ortamda yeniden olcum"
    if len(kapaklar) != adet or cift not in kapaklar:
        return f"K7 kapak seti eksik ({len(kapaklar)}/{adet}, {cift} {'var' if cift in kapaklar else 'yok'})"
    try:
        farkli = sorted(c for c, y in kapaklar.items() if sha.get(c) != _sha(y))
        if farkli or set(sha) != set(kapaklar):
            return f"K7 kapak seti olculen setten farkli ({len(farkli)} kapak; yeniden olcum gerekir)"
        if vsha.get(cift) != _sha(video):
            return f"K7 {cift} videosu olculen videodan farkli (yeniden uretilmis; yeniden olcum gerekir)"
        fark = fark_tablosu(video, kapaklar)
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        return f"K7 kare okunamadi: {e}"
    kendi = fark[cift]
    baska = min((f, c) for c, f in fark.items() if c != cift) if len(fark) > 1 else (float("inf"), "-")
    if baska[0] < kendi:
        return f"K7 video ilk karesi en cok {baska[1]} kapagina benziyor ({baska[0]:.2f}); kendi {cift} {kendi:.2f}"
    if kendi >= esik:
        return f"K7 kendi {cift} farki {kendi:.2f} >= esik {esik}"
    if baska[0] - kendi < pay:
        return f"K7 ayrim payi yetersiz: en yakin baska {baska[1]} {baska[0]:.2f} - kendi {kendi:.2f} < pay {pay}"
    return ""


def blok_fark(a, b):
    """15x15 bloklarin ortalama mutlak farkinin EN BUYUGU (yerel fark ortalamada kaybolmaz: yanlis burc adi gibi)."""
    m = 0.0
    for by in range(0, H, BLOK):
        for bx in range(0, W, BLOK):
            s = 0
            for y in range(by, by + BLOK):
                o = y * W + bx
                s += sum(abs(x - z) for x, z in zip(a[o:o + BLOK], b[o:o + BLOK]))
            m = max(m, s / (BLOK * BLOK))
    return m


def video_olcu(yol):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                        "-of", "json", str(yol)], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise ValueError("ffprobe okuyamadi")
    j = json.loads(r.stdout)
    st = (j.get("streams") or [{}])[0]
    return int(st.get("width") or 0), int(st.get("height") or 0), float((j.get("format") or {}).get("duration") or 0)


def kare_kapisi(video, kapak, esik=None):
    """K6: hata metni ya da ''. Video 1080x1920; sure config video_sure_min <= sure <= video_sure_max (onayli set
    VIDEO15_E3_78_20261211_v2 = 16.2 sn, +- 0.3; dayanak config video_sure_not); ayar yok ya da bozuksa FAIL (varsayilan yok).
    Son 12 karenin HER BIRI kapakla blok farki < esik (esik config kapak_kare_esik; olcum notu orada); kapaksiz bitis
    burada yakalanir. Ilk kareler olculmez (Merkez karari 16 Ara 2026): onayli tasarim ~4. kareden sonraki sahneye gecer;
    videonun onayli setin kendisi oldugu K1 (klasor/ad) ve K7 (video sha256 = olculen onayli video, ilk kare kendi cifti)
    ile korunur."""
    d = ayar()
    esik = float(esik if esik is not None else d.get("kapak_kare_esik") or 0)
    if esik <= 0:
        return "K6 esik ayarda yok"
    try:
        smin, smax = float(d["video_sure_min"]), float(d["video_sure_max"])
    except (KeyError, TypeError, ValueError):
        return "K6 video sure araligi ayarda yok (config video_sure_min / video_sure_max)"
    if not (math.isfinite(smin) and math.isfinite(smax) and 0 < smin <= smax):
        return f"K6 video sure araligi ayarda gecersiz ({smin}-{smax})"
    try:
        w, h, sure = video_olcu(video)
        if (w, h) != (1080, 1920):
            return f"K6 video {w}x{h} (1080x1920 olmali)"
        if not smin <= sure <= smax:
            return f"K6 video {sure:.2f} sn ({smin:g}-{smax:g} sn olmali)"
        k = _gri(kapak)
        v = _gri(video, tum=True)
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        return f"K6 kare okunamadi: {e}"
    n = len(k)
    kareler = [v[i:i + n] for i in range(0, len(v), n)]
    if len(kareler) < SON_KARE:
        return f"K6 kare sayisi az ({len(kareler)})"
    son = max(blok_fark(f, k) for f in kareler[-SON_KARE:])
    if son >= esik:
        return f"K6 son kareler kapaktan farkli (son {son:.1f}, esik {esik})"
    return ""
