#!/usr/bin/env python3
"""Siparis otomasyonu ortak yardimcilari (5 Ara 2026, KARARLAR_20261205_51/52/54/71/72/75). Yalniz standart kutuphane.

- iz(receipt): opak HMAC izi (SIPARIS_IZ_ANAHTARI; mevcut is akislarindaki SIPARIS_IZI ile AYNI hesap: sha256, ilk 16 hane).
  Anahtar yoksa ya da receipt rakam degilse "" doner (cagiran DUR verir: izsiz cift islem kontrolu yapilamaz).
- maske(v): GitHub ::add-mask:: satiri (%, CR, LF kacisli). Deger BASKA yerde basilmaz.
- Yol tablosu (TEK KAYNAK): renk + teslim -> uretim yolu. Uretim motorlari ve kapi esikleri DEGISMEZ; bu tablo yalniz mevcut
  onayli yonlendirmeyi (siparis-giris.yml yonlendir isi + siparis-yardimci.yml siparis_v2 renk case'i, 4 Ara Secenek A) yazar.
- csv_satir_ekle(): Drive'daki sabit CSV'ye satir ekler (indir, ekle, yukle, geri oku; 3 deneme). Satirda isim / mesaj / receipt YOK
  (receipt yalniz gizli SIPARIS_LINKLER dosyasinda, gorev tanimi madde 5).
"""
import csv
import hashlib
import hmac
import io
import json
import os
import random
import subprocess
import time
from pathlib import Path

RENKLER = ("MIDNIGHT_BLUE", "DEEP_BLACK", "PURE_WHITE", "CHAMPAGNE_IVORY", "WARM_PARCHMENT")
# siparis-giris.yml olcu secenekleri (choice; baska deger dispatch'te reddedilir) == siparis_v2 kesit_olcum INC tablosu anahtarlari
OLCULER = ("5x7", "8x10", "11x14", "12x16", "12x18", "16x20", "16x24", "18x24", "20x30", "24x30", "24x36", "A4", "A3", "A2")
# 19 Ara KV (KARARLAR_20261219_6 / _19): kanvas boylari poster adlariyla AYNI; Printify bp 937'de olmayan 5x7 / A4 / A3 / A2 ve 12x18 KAPALI.
# kanvas.YER anahtarlari ile ayni (test esitligi denetler).
KANVAS_OLCULER = ("8x10", "11x14", "12x16", "16x20", "16x24", "18x24", "20x30", "24x30", "24x36")
KANVAS_URETIM_FMT = "Printed, Your Names"   # kanvas siparisinde poster motoru bu formatla (ayni olcu, baski) kosar; kanvas dosyasi bekle.py'de
KANVAS_SAGLAYICI = "Printify bp 937 Matte Canvas 0.75: ABD / Kanada / diger dunya SwiftPOD (39); AB / GB / Kuzey-Baltik / AU / TR Jondo (105)"
YOL_V2 = "siparis_v2"          # siparis-yardimci.yml mod=siparis_v2 (Etsy girdi denetimi + 1:1 kesit + halka kapilari)
YOL_GIRIS = "giris"            # siparis-giris.yml (DB / PW dijital: yeni yol; CI / WP: eski yol -> siparis-dijital)
BOYUT_SINIRI = {"baski": 100_000_000, "dijital": 20_000_000}     # 19 Kas Serdar karar 1 (Printful 100 MB, Etsy 20 MB); kesit_olcum ile ayni
LINK_BASLIK = ["tarih_utc", "etiket", "renk", "olcu", "teslim", "sonuc", "sure_sn", "linkler", "kosu", "yol"]
OLCUM_BASLIK = ["tarih", "tur", "cift", "renk", "olcu", "yol", "kosu", "baslat_utc", "drive_dosya_utc", "kosu_bitis_utc",
                "uretim_sure", "toplam_kosu_sure", "sonuc", "ucretli_api", "merkez_not"]   # OFIS/SIPARIS_HAT_OLCUM.csv (Drive'daki baslik)


def iz(receipt, anahtar=None):
    k = os.environ.get("SIPARIS_IZ_ANAHTARI", "") if anahtar is None else anahtar
    r = str(receipt or "")
    if not k or not r.isdigit():
        return ""
    return hmac.new(k.encode(), r.encode(), hashlib.sha256).hexdigest()[:16]


def maske(v):
    return "::add-mask::" + str(v).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def yol_sec(renk, teslim, no_names=False):
    """-> (yol, sebep). sebep bos degilse URETILMEZ (belirsiz; Merkez / Serdar karari).
    MIDNIGHT_BLUE her teslim ve PURE_WHITE baski: siparis_v2. DEEP_BLACK her teslim ve PURE_WHITE dijital: siparis-giris yeni yol.
    CHAMPAGNE_IVORY, WARM_PARCHMENT: siparis-giris eski yol (siparis-dijital). No Names yalniz MIDNIGHT_BLUE'da onayli (2 Ara)."""
    if renk not in RENKLER:
        return "", "renk bilinmiyor"
    if teslim not in BOYUT_SINIRI:
        return "", "teslim bilinmiyor"
    if no_names and renk != "MIDNIGHT_BLUE":
        return "", "No Names yalniz MIDNIGHT_BLUE (diger renkte onayli yol yok: Merkez karari gerekir)"
    if renk == "MIDNIGHT_BLUE" or (renk == "PURE_WHITE" and teslim == "baski"):
        return YOL_V2, ""
    return YOL_GIRIS, ""


def utc(t=None):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() if t is None else t))


def rclone(*a, check=True, cikti=False):
    r = subprocess.run(["rclone", *a], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"rclone {a[0]} cikis {r.returncode}")   # hata metni basilmaz (yol / receipt icerebilir)
    return r.stdout if cikti else r.returncode


def uzak_var(uzak):
    """True / False (ust klasor okundu, dosya yok) / None (okunamadi: cagiran DUR verir; bos varsayilanla devam YOK, 26 Eki dersi)."""
    ust, ad = uzak.rsplit("/", 1)
    r = subprocess.run(["rclone", "lsjson", ust, "--files-only"], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    try:
        return ad in {x.get("Name") for x in json.loads(r.stdout or "[]")}
    except ValueError:
        return None


def csv_satir_ekle(uzak, baslik, satir, tmp, deneme=3):
    """uzak (gdrive:...) CSV'ye tek satir ekler. Fail-closed: dosya listede varsa okunmasi ZORUNLU (okunamazsa yazim yok, False);
    yoksa baslikla olusturulur. Yukleme sonrasi geri okunur: eski icerik aynen basta + yeni satir var; CSV_DOGRULA_SN (varsayilan 20)
    sonra yeniden okunur (es zamanli ekleme ezdiyse yeniden eklenir). Satirda deger kontrolu cagirana aittir."""
    tmp = Path(tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    yerel = tmp / "ekle.csv"
    s = io.StringIO()
    csv.writer(s, lineterminator="\n").writerow([satir.get(k, "") for k in baslik])
    yeni = s.getvalue()
    bekle_sn = float(os.environ.get("CSV_DOGRULA_SN", "20"))

    def oku():
        if yerel.exists():
            yerel.unlink()
        if rclone("copyto", uzak, str(yerel), check=False) != 0 or not yerel.exists():
            return None
        return yerel.read_text(encoding="utf-8")

    for _ in range(deneme):
        var = uzak_var(uzak)
        if var is None:
            return False
        eski = oku() if var else ""
        if eski is None or (var and not eski.strip()):
            return False                                       # listede var ama okunamadi / bos: ustune yazma YOK
        if eski and not eski.endswith("\n"):
            eski += "\n"
        if not eski:
            s2 = io.StringIO()
            csv.writer(s2, lineterminator="\n").writerow(baslik)
            eski = s2.getvalue()
        yerel.write_text(eski + yeni, encoding="utf-8")
        if rclone("copyto", str(yerel), uzak, check=False) != 0:
            return False
        geri = oku()
        if geri is None or not geri.startswith(eski) or yeni not in geri:
            time.sleep(random.uniform(2, 6))
            continue
        time.sleep(bekle_sn)
        geri = oku()
        if geri is not None and yeni in geri:
            return True
        time.sleep(random.uniform(2, 6))                       # es zamanli ekleme bizimkini ezdi: yeniden ekle
    return False


