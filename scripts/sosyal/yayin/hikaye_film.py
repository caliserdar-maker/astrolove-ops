#!/usr/bin/env python3
"""Hikaye filmi (Haydn'li Boga-Basak), TEK SEFERLIK paylasim: Instagram reel + YouTube short (Serdar 24 Ara 2026, Soru 121 "Evet").

Eski 78'lik takvimden (SOSYAL_TAKVIM, calis.py) ve SOSYAL_YAYIN_ACIK anahtarindan bagimsizdir; onlara dokunmaz. Kanal cagrilari ayni
modullerdir (kanal/instagram.py, kanal/youtube.py). TikTok bu betikte paylasilmaz: yalniz birlesik dosyasi Drive'a konur, siraya
tiktok_buffer.py koyar.
  hazirla   parcalari Drive'dan indirir, birlestirir, denetler (sha256, boyut, metaveri, olcu, metin); --yaz ile TikTok mp4'u Drive'a koyar
  kontrol   hesaplari okur (dogru hesap mi, film zaten paylasilmis mi); yazim yok
  medya     Instagram filmini astrolove-media/yayin/<md5>.mp4 olarak kopyalar (Pages butcesi denetlenir)
  yayinla   --platform instagram|youtube: tek paylasim, sonra hesaptan geri okur
Iki kez paylasim korumasi: (1) Drive defteri KAYIT, istekten ONCE niyet yazilir; niyet ya da sonuc varsa yeniden PAYLASILMAZ;
(2) hesabin son gonderilerinde ayni metin / baslik varsa DUR. Belirsiz yanitta niyet kalir. Yazan istek yeniden denenmez."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kimlik  # noqa: E402
import medya as M  # noqa: E402
import ortak  # noqa: E402
import tiktok_buffer as T  # noqa: E402
from kanal import instagram, youtube  # noqa: E402
from ortak import Hata, log  # noqa: E402

KOK = Path(__file__).resolve().parents[3]
VERI = KOK / "data/sosyal/hikaye/HAYDN_TAURUS_VIRGO.json"
KAYIT_KLASOR, KAYIT_AD = "ASTROLOVE/SOSYAL", "HIKAYE_FILM_KAYIT.json"
YT_LINK = "https://astroloveart.etsy.com/listing/4570226386"      # Boga-Basak poster ilani (data/pod/pod78_ids.csv)
PLATFORM = ("instagram", "youtube")
SURE = (14.0, 15.5)
PAGES_MAX = 950_000_000                                            # config/sosyal_icerik.json pages_toplam_sinir_mb
MODUL = {"instagram": instagram, "youtube": youtube}


def veri():
    return json.loads(VERI.read_text(encoding="utf-8"))


def metin_denetle(pl, t):
    """TikTok aracinin metin kapisi (marka, yasak ifade, AI, link, en cok 5 etiket) + muzik ad satiri tam bir kez. Link yalniz YouTube'da ilan satiri."""
    satirlar = t.split("\n")
    h = []
    if satirlar.count(T.MUZIK_CC) != 1:
        h.append("muzik ad satiri tam bir kez olmali")
    if pl == "youtube":
        if satirlar.count(YT_LINK) != 1:
            h.append("ilan linki tam bir kez olmali")
        satirlar = [s for s in satirlar if s != YT_LINK]
        if not 0 < len(satirlar[0]) <= 100:
            h.append("baslik 1-100 karakter olmali")
        if any(c in t for c in "<>"):
            h.append("YouTube metninde < > olamaz")
    h += T.metin_hatalari("\n".join(satirlar))
    if h:
        raise Hata(f"{pl} metni: " + " | ".join(h))


def film_denetle(yol, x):
    v = Path(yol).read_bytes()
    if len(v) != x["bayt"] or hashlib.sha256(v).hexdigest() != x["sha256"]:
        raise Hata(f"{Path(yol).name}: onaylanan film degil (boyut / sha256 farkli)")
    am = T.pb.ai_metaveri(yol, "video")
    if am:
        raise Hata(f"{Path(yol).name}: kaynak metaverisi var: {sorted(set(am))[:4]}")
    g, y, sure, codec = T.video_olc(yol)
    if (g, y, codec) != (1080, 1920, "h264") or not SURE[0] <= sure <= SURE[1]:
        raise Hata(f"{Path(yol).name}: {g}x{y} {codec} {sure:.1f} sn (beklenen 1080x1920 h264 {SURE[0]}-{SURE[1]} sn)")
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(yol)],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0 or r.stdout.split() != ["aac"]:
        raise Hata(f"{Path(yol).name}: tek AAC ses kanali yok")


def kapak_cikar(film, hedef):
    """Filmin ilk karesi (poster) -> JPEG (YouTube kapagi, en cok 2 MB)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(film), "-frames:v", "1", "-q:v", "2", str(hedef)],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0 or not 0 < Path(hedef).stat().st_size < 2_000_000:
        raise Hata("kapak karesi cikarilamadi")


def film_yolu(dizin, ad):
    return Path(dizin) / f"film_{ad}.mp4"


def hazirla(dizin, yaz):
    d = veri()
    for pl in PLATFORM:
        metin_denetle(pl, d["metin"][pl])
    Path(dizin).mkdir(parents=True, exist_ok=True)
    for ad, x in d["filmler"].items():
        hedef = film_yolu(dizin, ad)
        with open(hedef, "wb") as f:
            for i in range(d["parca"]):
                p = Path(dizin) / f"film_{ad}.p{i}"
                ortak.drive_indir(f"{d['drive_klasor']}/{p.name}", p, timeout=600)
                f.write(p.read_bytes())
                p.unlink()
        film_denetle(hedef, x)
        log(f"{ad}: film tamam ({x['bayt']} bayt, sha256 ayni)")
    if yaz:
        uzak = f"{ortak.RCLONE_REMOTE}:{d['drive_klasor']}/film_tiktok.mp4"
        ortak.rclone("copyto", str(film_yolu(dizin, "tiktok")), uzak, timeout=900)
        geri = Path(dizin) / "geri.mp4"
        ortak.drive_indir(f"{d['drive_klasor']}/film_tiktok.mp4", geri, timeout=600)
        film_denetle(geri, d["filmler"]["tiktok"])
        geri.unlink()
        log("tiktok: birlesik film Drive'da, geri okundu")
        kapak_cikar(film_yolu(dizin, "youtube"), Path(dizin) / "deneme.jpg")
        log("youtube: kapak karesi cikiyor")


# ---------------------------------------------------------------- defter
def kayit_oku():
    if KAYIT_AD not in ortak.rclone("lsf", f"{ortak.RCLONE_REMOTE}:{KAYIT_KLASOR}", "--files-only").splitlines():
        return {}
    try:
        k = json.loads(ortak.drive_oku(f"{KAYIT_KLASOR}/{KAYIT_AD}"))
    except ValueError:
        k = None
    if not isinstance(k, dict) or not all(p in PLATFORM and isinstance(v, dict) and v.get("durum") in ("niyet", "tamam") for p, v in k.items()):
        raise Hata("paylasim defteri bozuk")
    return k


def kayit_yaz(k):
    metin = json.dumps(k, ensure_ascii=False, sort_keys=True, indent=1)
    ortak.drive_yaz(f"{KAYIT_KLASOR}/{KAYIT_AD}", metin)
    if kayit_oku() != k:
        raise Hata("paylasim defteri geri okunamadi")


# ---------------------------------------------------------------- hesaptan okuma
def ig_son(http, k):
    j, _ = http.iste("GET", f"{instagram.BASE}/{k['ig_id']}/media", token=k["token"], params={"fields": "id,caption,permalink", "limit": "50"})
    if not isinstance(j.get("data"), list):
        raise Hata("Instagram son gonderileri okunamadi")
    return [(x["id"], x.get("caption") or "", x.get("permalink")) for x in j["data"]]


def yt_son(http, k):
    t = youtube.erisim(http, k)
    j, _ = http.iste("GET", f"{youtube.API}/youtube/v3/channels", token=t, params={"part": "contentDetails", "id": k["kanal_id"]})
    try:
        liste = j["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    except (KeyError, IndexError):
        raise Hata("YouTube yukleme listesi okunamadi") from None
    j, _ = http.iste("GET", f"{youtube.API}/youtube/v3/playlistItems", token=t, params={"part": "snippet", "playlistId": liste, "maxResults": "50"})
    if not isinstance(j.get("items"), list):
        raise Hata("YouTube yukleme listesi okunamadi")
    return [(x["snippet"]["resourceId"]["videoId"], x["snippet"]["title"], None) for x in j["items"]]


def tekrar_var_mi(http, pl, k, metin):
    """Hesabin son 50 gonderisinde bu film varsa no'su; yoksa None."""
    if pl == "instagram":
        return next((i for i, m, _ in ig_son(http, k) if T.duz(m) == T.duz(metin)), None)
    return next((i for i, b, _ in yt_son(http, k) if T.duz(b) == T.duz(metin.split("\n")[0])), None)


def geri_oku(http, pl, k, no, metin, uyku=time.sleep):
    """(link, herkese acik mi, not): platformun kendi API kaydi. Girissiz canli sayfa kontrolu ayrica gozle yapilir."""
    if pl == "instagram":
        j, _ = http.iste("GET", f"{instagram.BASE}/{no}", token=k["token"], params={"fields": "id,permalink,caption,media_product_type"})
        if T.duz(j.get("caption")) != T.duz(metin) or not j.get("permalink"):
            raise Hata("Instagram geri okuma farkli (metin / link)")
        return j["permalink"], j.get("media_product_type") == "REELS", f"tur {j.get('media_product_type')}"
    t = youtube.erisim(http, k)
    for i in range(20):
        j, _ = http.iste("GET", f"{youtube.API}/youtube/v3/videos", token=t, params={"part": "status,snippet,processingDetails", "id": no})
        x = (j.get("items") or [{}])[0]
        st = x.get("status") or {}
        if st.get("uploadStatus") in ("processed", "failed", "rejected", "deleted"):
            break
        uyku(15)
    if T.duz((x.get("snippet") or {}).get("title")) != T.duz(metin.split("\n")[0]):
        raise Hata("YouTube geri okuma farkli (baslik)")
    ek = f"gorunurluk {st.get('privacyStatus')}, islem {st.get('uploadStatus')}"
    neden = st.get("rejectionReason") or st.get("failureReason")
    return f"https://www.youtube.com/shorts/{no}", st.get("privacyStatus") == "public" and st.get("uploadStatus") == "processed", ek + (f", neden {neden}" if neden else "")


# ---------------------------------------------------------------- adimlar
def kontrol(http):
    d, kayit = veri(), kayit_oku()
    for pl in PLATFORM:
        k = kimlik.oku(pl)
        MODUL[pl].kimlik_dogrula(http, k)
        no = tekrar_var_mi(http, pl, k, d["metin"][pl])
        log(f"{pl}: hesap dogru; defter {(kayit.get(pl) or {}).get('durum', 'bos')}; hesapta bu film {'VAR ' + no if no else 'yok'}")


def medya_koy(dizin, kok, agac):
    """astrolove-media calisma kopyasina yayin/<md5>.mp4. Toplam = yayin/ disi (GitHub trees API yaniti `agac`) + yerel yayin/ (calis.py
    temizle silmeleri dahil; is akisi yayin/ klasorunu tam indirir) + film. Sinir degismez."""
    x = veri()["filmler"]["instagram"]
    kaynak = film_yolu(dizin, "instagram")
    film_denetle(kaynak, x)
    yol = M.genel_yol(ortak.md5_dosya(kaynak), kaynak)
    if not (Path(kok) / "yayin").is_dir():
        raise Hata("medya deposunun yayin/ klasoru yok; boyut olculemedi")
    yerel = {str(f.relative_to(kok)): f.stat().st_size for f in (Path(kok) / "yayin").rglob("*") if f.is_file()}
    toplam = M.agac_boyut(Path(agac).read_text()) + sum(yerel.values()) + (0 if yol in yerel else x["bayt"])
    if toplam > PAGES_MAX:
        raise Hata(f"medya deposu siniri asilir ({toplam // 10**6} MB)")
    hedef = Path(kok) / yol
    hedef.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(kaynak, hedef)
    log(f"medya: {yol} (depo {toplam // 10**6} MB)")
    return yol


def genel_bekle(http, url, md5, uyku=time.sleep, azami=900):
    """Pages dosyayi yayinlayana kadar bekler; inen dosya bizimkiyle bayt bayt ayni olmali."""
    t = 0
    while True:
        try:
            r = http.o.request("GET", url, timeout=120)
            if r.status_code == 200 and hashlib.md5(r.content).hexdigest() == md5:
                return
            son = f"HTTP {r.status_code}"
        except Exception as e:  # noqa: BLE001
            son = type(e).__name__
        if t >= azami:
            raise Hata(f"herkese acik film adresi hazir olmadi ({son})")
        uyku(20)
        t += 20


def niyet_silinir(pl, e):
    """Niyet yalniz paylasimin KESIN olmadigi hatada silinir. Instagram: media_publish'ten onceki belirsiz olmayan her hata (kapsayici tek basina
    paylasim degildir). YouTube: yalniz baslangic POST'unun 4xx reddi ya da token hatasi; film gonderimi (PUT) hatasinda ve "yukleme adresi
    donmedi" durumunda niyet KALIR (basarili baslangic istegi bile kanalda kayit acabiliyor; youtube.tani notu, 17 Ara)."""
    if e.belirsiz:
        return False
    if pl == "instagram":
        return "media_publish" not in str(e)
    red = e.kod is not None and 400 <= e.kod < 500
    return red and str(e).startswith((f"POST {youtube.API}/upload/youtube/v3/videos:", f"POST {youtube.TOKEN_URL}:"))


def yayinla(http, pl, dizin, uyku=time.sleep):
    d = veri()
    metin = d["metin"][pl]
    metin_denetle(pl, metin)
    film = film_yolu(dizin, pl)
    film_denetle(film, d["filmler"][pl])
    kayit = kayit_oku()
    k = kimlik.oku(pl)
    MODUL[pl].kimlik_dogrula(http, k)
    eski = kayit.get(pl)
    if eski and eski["durum"] == "niyet":
        raise Hata(f"{pl}: onceki paylasimin sonucu belirsiz; hesaba gozle bakilmadan yeniden paylasilmaz")
    if not eski:
        var = tekrar_var_mi(http, pl, k, metin)
        if var:
            raise Hata(f"{pl}: bu film hesapta zaten var ({var}); yeniden paylasilmadi")
        m = {"kaynak": film.name, "yerel": film, "tip": "video", "rol": "medya", "url": None}
        ek = []
        if pl == "instagram":
            md5 = ortak.md5_dosya(film)
            m["url"] = f"{M.MEDIA_BASE}/{M.genel_yol(md5, film)}"
            genel_bekle(http, m["url"], md5, uyku)
            satir = {"tur": "reel", "metin": metin}
        else:
            kapak = Path(dizin) / "kapak.jpg"                       # filmin ilk karesi = poster
            kapak_cikar(film, kapak)
            ek = [{"kaynak": "kapak.jpg", "yerel": kapak, "tip": "gorsel", "rol": "kapak", "url": None}]
            satir = {"tur": "short", "metin": metin, "pano": d["yt_etiket"], "gorunurluk": "public"}
        kayit[pl] = {"durum": "niyet", "sha256": d["filmler"][pl]["sha256"], "utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        kayit_yaz(kayit)
        try:
            no = MODUL[pl].yayinla(http, k, satir, [m, *ek], uyku)
        except Hata as e:
            if niyet_silinir(pl, e):
                del kayit[pl]
                kayit_yaz(kayit)
            raise
        if isinstance(no, tuple):
            log(f"{pl}: UYARI {no[1]}")
            no = no[0]
        log(f"{pl}: paylasildi, no {no}")
        eski = kayit[pl] = dict(kayit[pl], durum="tamam", no=no)
        kayit_yaz(kayit)
    else:
        log(f"{pl}: daha once paylasilmis; yalniz geri okunuyor")
    link, acik, notu = geri_oku(http, pl, k, eski["no"], metin, uyku)
    if eski.get("link") != link:
        eski["link"] = link
        kayit_yaz(kayit)
    log(f"{pl}: {link} | {'HERKESE ACIK' if acik else 'HERKESE ACIK DEGIL'} | {notu}")
    if not acik:
        raise Hata(f"{pl}: gonderi henuz herkese acik gorunmuyor ({notu})")
    return link


def main(argv=None, http=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("adim", choices=["hazirla", "kontrol", "medya", "yayinla"])
    ap.add_argument("--dizin", required=True)
    ap.add_argument("--yaz", action="store_true")
    ap.add_argument("--platform", choices=PLATFORM)
    ap.add_argument("--medya-kok")
    ap.add_argument("--agac")
    a = ap.parse_args(argv)
    try:
        if a.adim == "hazirla":
            hazirla(a.dizin, a.yaz)
        elif a.adim == "medya":
            if not (a.medya_kok and a.agac):
                raise Hata("--medya-kok ve --agac gerekli")
            medya_koy(a.dizin, a.medya_kok, a.agac)
        else:
            http = http or ortak.Http()
            if a.adim == "kontrol":
                kontrol(http)
            elif not a.platform:
                raise Hata("--platform gerekli")
            else:
                yayinla(http, a.platform, a.dizin)
    except Exception as e:  # noqa: BLE001
        log(f"DUR: {e if isinstance(e, Hata) else type(e).__name__ + ' ' + str(e)[:200]}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
