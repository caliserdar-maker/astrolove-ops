"""Icerik takvimi satirlari: sema, onay ozeti, secim (plan 4.2, 4.4, 4.7). Saf fonksiyonlar (ag yok).

Takvim: Drive Google Sheet SOSYAL_TAKVIM (depoya yazilmaz). Ilk satir baslik; sutun adlari asagidaki SUTUNLAR.
Durum makinesi (tekrar paylasim korumasi, publish.py modeli):
  bos       -> zamani geldiyse ve onayliysa yayinla (once BEKLIYOR yazilir)
  BEKLIYOR  -> ATLA (onceki kosu yarim kaldi; elle bakilir, otomatik yeniden deneme YOK; 1 saatten eskiyse bir kez uyari)
  TAMAM / HATA / KACTI -> atla
Onay: ONAY = SERDAR_<YYYYMMDD>; ONAY_OZET = onay anindaki satir + medya md5 ozeti; farkliysa yayin YOK."""
import hashlib
import json
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import icerik
import video_kaynak

TZ = ZoneInfo("Europe/Istanbul")
SUTUNLAR = ["satir_no", "tarih_saat_TR", "platform", "tur", "medya", "metin", "link", "pano", "yz_beyani",
            "gorunurluk", "ONAY", "ONAY_OZET", "DURUM", "sonuc_no", "not", "alt_metin", "kapak"]
OPSIYONEL = {"alt_metin", "kapak"}   # eski takvimde sutun yoksa bos kabul edilir (takvim.oku DUR vermez)
OZET_ALANLARI = ["satir_no", "tarih_saat_TR", "platform", "tur", "medya", "metin", "link", "pano", "yz_beyani",
                 "gorunurluk", "alt_metin", "kapak"]
TURLER = {
    "instagram": {"reel", "karusel", "hikaye", "gorsel"},
    "facebook": {"reel", "gorsel", "karusel"},
    "threads": {"metin", "gorsel", "video", "karusel"},
    "youtube": {"short"},
}
PENCERE_SAAT = 6
ONAY_RX = re.compile(r"^SERDAR_20\d{6}$")
SON_DURUMLAR = ("TAMAM", "HATA", "KACTI")


def medya_listesi(satir):
    return [m.strip() for m in (satir.get("medya") or "").split(";") if m.strip()]


def alt_parcalari(satir):
    """alt_metin: tek metin (tum gorseller) ya da ' || ' ile medya sirasinda gorsel basina metin."""
    a = (satir.get("alt_metin") or "").strip()
    return [x.strip() for x in a.split("||")] if a else []


def ozet(satir, md5ler):
    """Onay anindaki icerigin ozeti (16 hex). md5ler: medya_listesi sirasiyla Drive md5."""
    d = {k: (satir.get(k) or "").strip() for k in OZET_ALANLARI}
    for k in OPSIYONEL:   # bos opsiyonel alan ozete girmez: sutun eklenmeden once onaylanan satirlarin ozeti degismez
        if not d.get(k):
            d.pop(k, None)
    d["_md5"] = list(md5ler)   # medya sirasiyla; kapak varsa listenin sonunda kapagin md5'i (medya.indir)
    return hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def zaman(satir):
    t = (satir.get("tarih_saat_TR") or "").strip()
    try:
        return datetime.strptime(t, "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
    except ValueError:
        return None


def dogrula(satir):
    """Bicim hatasi listesi (bos = gecerli)."""
    h = []
    p, tur = (satir.get("platform") or "").strip(), (satir.get("tur") or "").strip()
    if p not in TURLER:
        h.append(f"platform gecersiz: {p!r}")
    elif tur not in TURLER[p]:
        h.append(f"{p} icin tur gecersiz: {tur!r}")
    if zaman(satir) is None:
        h.append("tarih_saat_TR bicimi YYYY-MM-DD HH:MM degil")
    if not (satir.get("satir_no") or "").strip().isdigit():
        h.append("satir_no sayi degil")
    m = medya_listesi(satir)
    if tur == "metin" and m:
        h.append("metin turunde medya olmaz")
    if tur != "metin" and not m:
        h.append("medya yok")
    if tur == "karusel" and not 2 <= len(m) <= 10:
        h.append("karusel 2-10 medya")
    if tur not in ("karusel",) and len(m) > 1:
        h.append("bu turde tek medya")
    for mm in m:
        vh = video_kaynak.medya_hatasi(mm)
        if vh:
            h.append(vh)
    if (satir.get("yz_beyani") or "").strip() not in ("evet", "hayir"):
        h.append("yz_beyani evet/hayir degil")
    if p == "youtube" and (satir.get("gorunurluk") or "").strip() not in ("public", "private", "unlisted"):
        h.append("youtube gorunurluk public/private/unlisted degil")
    if p == "facebook" and (satir.get("gorunurluk") or "").strip() not in ("", "public", "taslak"):
        h.append("facebook gorunurluk bos/public/taslak degil")
    altlar = alt_parcalari(satir)
    if any(len(a) > 1000 for a in altlar):
        h.append("alt_metin 1000 karakteri asiyor")
    if len(altlar) > 1 and len(altlar) != len(m):
        h.append(f"alt_metin parca sayisi ({len(altlar)}) medya sayisina ({len(m)}) esit degil")
    kp = (satir.get("kapak") or "").strip()
    if kp:
        if tur not in ("reel", "short", "video"):
            h.append("kapak yalniz video satirinda")
        kh = video_kaynak.kapak_hatasi(kp)
        if kh:
            h.append(kh)
    if p == "youtube" and len(((satir.get("metin") or "").splitlines() or [""])[0]) > 100:
        h.append("youtube basligi (ilk satir) 100 karakteri asiyor")
    if p == "youtube" and len(satir.get("pano") or "") > 500:
        h.append("youtube etiketleri (pano) 500 karakteri asiyor")
    if p == "youtube" and len(satir.get("metin") or "") > 5000:
        h.append("youtube aciklamasi 5000 karakteri asiyor")
    h += icerik.dogrula(satir)
    if p == "threads" and (satir.get("pano") or "").strip():
        etk = satir["pano"].strip()
        if not 1 <= len(etk) <= 50 or re.search(r"[.&]", etk):
            h.append("threads konu etiketi (pano) 1-50 karakter, '.' ve '&' yok")
    if p == "threads" and len(satir.get("metin") or "") > 500:
        h.append("threads metni 500 karakteri asiyor")
    if p == "instagram" and len(satir.get("metin") or "") > 2200:
        h.append("instagram metni 2200 karakteri asiyor")
    return h


def karar(satir, simdi, acik, md5ler=None):
    """Bir satir icin karar: (kod, aciklama). kod: YAYINLA, BEKLE, ATLA, KACTI, ONAYSIZ, OZET_FARKLI, GECERSIZ, KAPALI.
    md5ler None ise ozet kontrolu yapilmaz (cagiran medya md5'lerini okuyup tekrar sormali)."""
    durum = (satir.get("DURUM") or "").strip()
    if durum:
        return ("ATLA", f"durum {durum.split()[0]}")
    t = zaman(satir)
    if t is not None and t > simdi:
        return ("BEKLE", "zamani gelmedi")
    h = dogrula(satir)
    if h:
        if (ONAY_RX.match((satir.get("ONAY") or "").strip()) and t is not None and simdi - t > timedelta(hours=PENCERE_SAAT)
                and (satir.get("platform") or "").strip() in acik):   # kapali platformun satirina dokunulmaz
            return ("KACTI", f"gecersiz ve {PENCERE_SAAT} saatten gec: " + "; ".join(h))   # uyari her 30 dk'da tekrarlanmaz
        return ("GECERSIZ", "; ".join(h))
    if satir["platform"].strip() not in acik:
        return ("KAPALI", f"{satir['platform']} anahtari kapali")
    if not ONAY_RX.match((satir.get("ONAY") or "").strip()):
        return ("ONAYSIZ", "ONAY yok ya da bicim SERDAR_YYYYMMDD degil")
    if simdi - t > timedelta(hours=PENCERE_SAAT):
        return ("KACTI", f"{PENCERE_SAAT} saatten gec")
    if md5ler is not None and ozet(satir, md5ler) != (satir.get("ONAY_OZET") or "").strip():
        return ("OZET_FARKLI", "onaydan sonra satir ya da medya degisti")
    return ("YAYINLA", "")
