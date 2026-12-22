#!/usr/bin/env python3
"""siparis_v2 ailesi (siparis_v2 | pw_ornek | sahte_ornek) GIRDI ON DENETIMI (5 Ara 2026, Siparis-Hatti-Kusursuz; R-84-2 / R-84-4).
siparis-yardimci.yml `siparis_v2_on_denetim` isinde kosar: o iste Drive / rclone sirri YOKTUR ve siparis_v2 isi `needs` ile bu ise baglidir.
Kotu dispatch girdisinde is FAIL olur, siparis_v2 isi hic baslamaz: RCLONE_CONF_B64 / GOOGLE_CLIENT_SECRET runner'a inmez (GitHub sirlari is
basinda runner'a indirir; ayni isteki adim sirasi bunu onlemez, temkinli varsayim). Yalniz STANDART KUTUPHANE (sistem python3, kurulum yok).
Kurallar siparis_v2 isinin "O2 senaryo / kusur mod kapisi" ve "Girdi (KISISEL.json) + maske" adimlarindaki DISPATCH-YALNIZ kurallarla AYNI;
o adimlar DEGISMEDI (savunma derinligi: ikisi de kosar). Tutarlilik testi: test_hat_kusursuz.py (yml Girdi adiminin bash kosusuyla karar
tablosu karsilastirilir; ayri kural bu dosyada degisirse test FAIL).
Girdi: ortam MOD, RK, FMT, CO, ID_, GH, SEN, KUS, SK (yml adim env'i, inputs'tan; SK = sahte_kisisel, 5 Ara Siparis-Test-Kosusu C) + RC_ (receipt; yml adimi onayli jq kalibiyla okur ve maskeler,
receipt_log_kapi R2; betik olay dosyasini OKUMAZ; RC_ tanimsizsa ret). Deger BASILMAZ:
yalniz ::add-mask:: ve sebep. Cikis 0 = gecti, 1 = ret. ORTAMA YAZMAZ (runner ortam / cikti / yol dosyalarina yazim yok; R-78-1 testi arar).
Kullanim: python3 scripts/siparis_onizle/siparis_v2_on_denetim.py"""
import json
import os
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
SENARYO_KAT = KOK / "data" / "pod" / "sahte_senaryo.json"
KUSUR_KAT = KOK / "data" / "pod" / "sahte_kusur.json"
MODLAR = ("siparis_v2", "pw_ornek", "sahte_ornek")
# FORMAT ADLARI TEK KAYNAK (5 Ara 2026, Serdar KARARLAR_20261205_21): kesit_olcum, siparis_v2_girdi, sahte_ornek_girdi buradan alir.
# Yeni Etsy adlari ESKI adlarin BIREBIR esdegeri (ayni teslim turu, ayni kurallar); eski adlar SILINMEZ (suren siparisler).
FORMAT_ESDEGER = {"Digital, Your Names": "Personalized Digital", "Printed, Your Names": "Personalized Print"}   # yeni ad -> eski ad
BASKI = ("Print", "Personalized Print", "Printed, Your Names")                                     # 100 MB, kirmizi nokta baski kurali
DIJITAL = ("Digital File", "Digital, No Names", "Personalized Digital", "Digital, Your Names")      # 20 MB, kirmizi nokta dijital kurali
FORMATLAR = BASKI + DIJITAL                                                          # kabul edilen tum Etsy Format adlari
NONAME_FMT = "Digital, No Names"
KANVAS = ("Canvas Print",)   # 19 Ara KV (KARARLAR_20261219_2): Etsy Format "Canvas Print". BASKI / FORMATLAR'da DEGIL: poster motorlari ve girdi
#   kapilari kanvas formatini dogrudan reddeder (fail-closed). Kanvas yolu yalniz scripts/siparis_otomatik/otomatik_girdi.karar (turetilmis KISISEL).
RENKLER = ("MIDNIGHT_BLUE", "PURE_WHITE")
SENARYO_RE = re.compile(r"[A-Z][A-Z0-9]{1,5}[a-z]?")                  # yml: ^[A-Z][A-Z0-9]{1,5}[a-z]?$
KUSUR_RE = re.compile(r"[A-Z]{1,2}[0-9]{1,2}")                         # yml: ^[A-Z]{1,2}[0-9]{1,2}$
TANI_RE = re.compile(r"[A-Z]+_[A-Z]+:[0-9A]+x?[0-9]*")                 # yml: ^[A-Z]+_[A-Z]+:[0-9A]+x?[0-9]*$
RECEIPT_RE = re.compile(r"[0-9]+")                                     # yml: ^[0-9]+$


def renk_format_izinli(renk, fmt):
    """4 Ara Secenek A (Serdar): MIDNIGHT_BLUE her format; PURE_WHITE yalniz baski (BASKI: Print | Personalized Print | Printed, Your Names). siparis-yardimci.yml
    Girdi adiminin renk case'i ile AYNI kural (5 Ara R-79-1: siparis_v2_girdi, sahte_ornek_girdi ve bu on denetim ayni fonksiyonu kullanir)."""
    return renk == "MIDNIGHT_BLUE" or (renk == "PURE_WHITE" and fmt in BASKI)


def denetle(e, receipt, senaryo_kat=SENARYO_KAT, kusur_kat=KUSUR_KAT):
    """e: MOD, RK, FMT, CO, ID_, GH, SEN, KUS, SK (str). Doner '' (gecti) ya da ret sebebi (deger icermez)."""
    g = {k: str(e.get(k) or "") for k in ("MOD", "RK", "FMT", "CO", "ID_", "GH", "SEN", "KUS", "SK")}
    sk = g["SK"]
    mod, rk, fmt, co, id_, gh, sen, kus = (g[k] for k in ("MOD", "RK", "FMT", "CO", "ID_", "GH", "SEN", "KUS"))
    rc = str(receipt or "")
    if gh:
        return "hedef girdisi verilmez (gizli klasor girdide YOK)"
    if sen or kus:                                                     # O2 (KARARLAR_20261204_242): gercek siparis kusur / senaryo kipine GIREMEZ
        if mod != "sahte_ornek" or rc:
            return "senaryo / kusur yalniz mod=sahte_ornek ve receipt bos"
        if sen:
            if not SENARYO_RE.fullmatch(sen):
                return "senaryo kimligi gecersiz"
            if sen not in json.loads(Path(senaryo_kat).read_text(encoding="utf-8")).get("senaryolar", {}):
                return "senaryo katalogda yok"
        if kus:
            if not KUSUR_RE.fullmatch(kus):
                return "kusur kimligi gecersiz"
            kk = json.loads(Path(kusur_kat).read_text(encoding="utf-8")).get("kusurlar", {})
            if kus not in kk:
                return "kusur katalogda yok"
            if rk != "MIDNIGHT_BLUE":
                return "kusur yalniz MIDNIGHT_BLUE"
            gs = str(((kk[kus] or {}).get("gerekli") or {}).get("senaryo") or "")
            if gs and gs != sen:
                return f"kusur {kus} senaryo {gs} ister"
    if sk:                                                             # 5 Ara (Siparis-Test-Kosusu C): rastgele SAHTE isim / mesaj; gercek siparis GIREMEZ
        if mod != "sahte_ornek" or rc or sen or kus:                   # No Names'te yok sayilir (gercek siparis gibi; sahte_ornek_girdi)
            return "sahte_kisisel yalniz mod=sahte_ornek; receipt / senaryo / kusur bos"
    if mod == "siparis_v2":
        if not RECEIPT_RE.fullmatch(rc):
            return "receipt (yalniz rakam)"
    elif mod == "pw_ornek":
        if rc:
            return "pw_ornek: receipt VERILMEZ (sahte veri)"
        if rk != "PURE_WHITE":
            return "pw_ornek yalniz PURE_WHITE"
    elif mod == "sahte_ornek":
        if rc:
            return "sahte_ornek: receipt VERILMEZ (sahte veri)"
    else:
        return "mod siparis_v2 | pw_ornek | sahte_ornek"
    if not TANI_RE.fullmatch(co):
        return "tani = CIFT:OLCU"
    if fmt not in BASKI + DIJITAL:
        return "format " + " | ".join(FORMATLAR)
    if id_ not in ("", "A", "B"):
        return "isim_duzen bos | A | B"
    if id_ and fmt != NONAME_FMT:
        return "isim_duzen A / B yalniz Digital, No Names"
    if rk not in RENKLER:
        return "renk MIDNIGHT_BLUE | PURE_WHITE"
    if not renk_format_izinli(rk, fmt):
        return "PURE_WHITE yalniz baski (" + " | ".join(BASKI) + ")"
    return ""


def receipt_oku():
    """RC_ ortam degiskeni (yml adimi: RC_=$(jq -r '.inputs.receipt // empty' ...), maskeli). Tanimsizsa None (ret)."""
    return os.environ.get("RC_")


def main():
    rc = receipt_oku()
    if rc:
        print("::add-mask::" + rc.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A"))
    if rc is None:
        print("::error::RC_ tanimsiz (on denetim receipt'i yml adimindan alir)")
        return 1
    h = denetle(os.environ, rc)
    if h:
        print(f"::error::{h}")
        return 1
    print("girdi on denetimi tamam (Drive / rclone sirri bu iste yok)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
