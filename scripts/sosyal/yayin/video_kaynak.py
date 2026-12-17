#!/usr/bin/env python3
"""Video ve video kapagi kaynagi kapisi.
Karar (Serdar 9-10 Ara 2026, KARARLAR_20261209_280): tum kanallarda video = 15 sn dikey video, ilk ve son kare cift kapagi
(lacivert, buyuk altin sembol, burc isaretleri ve adlari); krem acilis yok. 25 Kas "Pinterest videosu" karari bunun yerine gecti.
Yapilandirma: config/sosyal_video_kaynak.json {"klasor", "ad_kalibi", "kapak_klasor", "kapak_kalibi", "onay": "SERDAR_YYYYMMDD[ (KARARLAR_YYYYMMDD_N)]"}.
klasor ya da onay bossa HICBIR .mp4 medya gecerli degildir (onayla da yayin da GECERSIZ). Kapak ayni kurallarla (kapak klasoru +
kalip; onay ayni). Cift alfabetik (kucuk harf), ayni burc cifti dahil 78.
Kullanim: video_kaynak.py yol CANCER_LIBRA | kapak CANCER_LIBRA  -> takvime yazilacak Drive yolu."""
import json
import os
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[3]
AYAR = Path(os.environ.get("SOSYAL_VIDEO_KAYNAK", KOK / "config/sosyal_video_kaynak.json"))
BURCLAR = ["aquarius", "aries", "cancer", "capricorn", "gemini", "leo", "libra", "pisces", "sagittarius", "scorpio",
           "taurus", "virgo"]
# onay kaydi: SERDAR_YYYYMMDD, istege bagli tek karar notu " (KARARLAR_YYYYMMDD_N)" (16 Ara); baska ek / bicim kabul edilmez
# [0-9] (\d Unicode rakam kabul eder) ve \Z ($ sondaki "\n"i kabul eder): yalniz ASCII rakam, satir sonu eki yok
ONAY_RX = re.compile(r"^SERDAR_20[0-9]{6}(?: \(KARARLAR_20[0-9]{6}_[0-9]+\))?\Z")


def ayar():
    try:
        d = json.loads(AYAR.read_text())
    except (OSError, ValueError):
        d = None
    if not isinstance(d, dict):  # okunamayan / bicimsiz ayar: kapali (hicbir video gecmez)
        return {"klasor": "", "ad_kalibi": "", "kapak_klasor": "", "kapak_kalibi": "", "onay": ""}
    return d


def _cift(a, b):
    a, b = a.lower(), b.lower()
    if a not in BURCLAR or b not in BURCLAR:
        raise ValueError(f"gecersiz burc: {a}/{b}")
    if a > b:
        raise ValueError(f"cift alfabetik degil: {a}-{b} (dogrusu {b}-{a})")
    return a, b


def _yol(cift_anahtari, klasor_k, kalip_k):
    d = ayar()
    a, b = cift_anahtari.split("_", 1)
    a, b = _cift(a, b)
    if not (d.get(klasor_k) and d.get(kalip_k)):
        raise ValueError(f"video kaynagi tanimli degil (config/sosyal_video_kaynak.json {klasor_k} bos)")
    return f"{d[klasor_k].rstrip('/')}/{d[kalip_k].format(a=a, b=b)}"


def yol(cift_anahtari):
    return _yol(cift_anahtari, "klasor", "ad_kalibi")


def kapak_yol(cift_anahtari):
    return _yol(cift_anahtari, "kapak_klasor", "kapak_kalibi")


def _eslestir(medya_yolu, klasor_k, kalip_k, ad):
    """(hata, (a, b)) -> hata bos ise cift."""
    d = ayar()
    klasor, kalip, onay = (d.get(klasor_k) or "").rstrip("/"), d.get(kalip_k) or "", (d.get("onay") or "").strip()
    if not klasor or not kalip:
        return f"{ad} kaynagi onayli degil (15 sn video seti klasoru/kalibi config/sosyal_video_kaynak.json'da yok)", None
    klasor_y, dosya = medya_yolu.rsplit("/", 1) if "/" in medya_yolu else ("", medya_yolu)
    if klasor_y != klasor:
        return f"{ad} onayli 15 sn video seti klasorunde degil", None
    rx = "^" + re.escape(kalip).replace(r"\{a\}", "(?P<a>[a-z]+)").replace(r"\{b\}", "(?P<b>[a-z]+)") + "$"
    m = re.match(rx, dosya)
    if not m:
        return f"{ad} adi 15 sn video seti kalibina uymuyor", None
    try:
        c = _cift(m.group("a"), m.group("b"))
    except ValueError as e:
        return str(e), None
    if not ONAY_RX.match(onay):   # klasor ve kalip once: onaysizken de yol hatalari gizlenmez (plan78 EKSIK ayrimi)
        return f"{ad} kaynagi onayli degil (Serdar onayi config/sosyal_video_kaynak.json'da yok)", None
    return "", c


def _bicim(medya_yolu):
    if medya_yolu.rstrip() != medya_yolu or medya_yolu.endswith(("/", ".")):
        return "medya yolu bosluk, '/' ya da '.' ile bitemez"
    return ""


def medya_hatasi(medya_yolu):
    """MP4 medya icin hata metni (bos = gecerli). MP4 degilse kontrol yok."""
    b = _bicim(medya_yolu)
    if b:
        return b
    if Path(medya_yolu).suffix.lower() != ".mp4":  # medya.tip ile ayni olcut
        return ""
    return _eslestir(medya_yolu, "klasor", "ad_kalibi", "video")[0]


def video_cifti(medya_yolu):
    h, c = _eslestir(medya_yolu, "klasor", "ad_kalibi", "video")
    return None if h else c


def kapak_hatasi(kapak_yolu):
    """Video kapagi (JPEG) icin hata metni (bos = gecerli)."""
    b = _bicim(kapak_yolu)
    if b:
        return b
    if Path(kapak_yolu).suffix.lower() not in (".jpg", ".jpeg"):
        return "kapak JPEG degil"
    return _eslestir(kapak_yolu, "kapak_klasor", "kapak_kalibi", "kapak")[0]


def kapak_cifti(kapak_yolu):
    h, c = _eslestir(kapak_yolu, "kapak_klasor", "kapak_kalibi", "kapak")
    return None if h else c


def platform_kapak_yol(kapak_yolu):
    """Platform kapagi (Serdar 17 Ara 2026: video platformlarinda lacivert "<A> & <B>, as one?" 9:16 kapak). Takvimdeki onayli
    kapak (kapak_klasor) ciftinden ayni ciftin lacivert kapaginin Drive yolu; tanimsiz / eslesmez ise None (yayin eski kapakla
    surer). Takvim kapak sutunu, ONAY_OZET ve K6/K7 kapilari degismez: bu dosya yalniz platforma giden kapak dosyasidir."""
    c = kapak_cifti(kapak_yolu)
    d = ayar()
    klasor, kalip = (d.get("platform_kapak_klasor") or "").rstrip("/"), d.get("platform_kapak_kalibi") or ""
    if not c or not klasor or "{a}" not in kalip or "{b}" not in kalip:
        return None
    return f"{klasor}/{kalip.format(a=c[0], b=c[1])}"


def platform_kapak_sha(platform_yolu):
    """Merkez onayli manifest (config platform_kapak_manifest, depo kokune gore; {dosya adi: sha256}) icinde bu lacivert kapagin
    sha256'si; manifest / girdi yoksa None (platform kapagi kullanilmaz)."""
    d = ayar()
    m = (d.get("platform_kapak_manifest") or "").strip()
    if not m or not platform_yolu:
        return None
    try:
        j = json.loads((KOK / m).read_text())
    except (OSError, ValueError):
        return None
    v = j.get(platform_yolu.rsplit("/", 1)[-1]) if isinstance(j, dict) else None
    return v if isinstance(v, str) and re.fullmatch(r"[0-9a-f]{64}", v) else None


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] in ("yol", "kapak"):
        try:
            print(yol(sys.argv[2]) if sys.argv[1] == "yol" else kapak_yol(sys.argv[2]))
        except ValueError as e:
            print(f"DUR: {e}")
            sys.exit(1)
    else:
        print("kullanim: video_kaynak.py yol|kapak CANCER_LIBRA")
        sys.exit(2)
