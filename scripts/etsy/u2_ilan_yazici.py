#!/usr/bin/env python3
"""U2 YENI URUN PILOT ILAN YAZICI (Merkez 18 Ara 2026; U2 pilotlari). Tek SPEC JSON -> tek Etsy ilani. Belge: docs/U2_ILAN_YAZICI.md.

Modlar:
  kuru    YALNIZ GET (her yazma cagrisi istemcide SystemExit). SPEC kapilari (ag oncesi) + magaza dogrulamasi (taksonomi nitelikleri,
          kargo profili, hazirlik tanimi, iade politikasi, bolum, ayni baslikli ilan) + yazilacak HER istegin plani -> OUT/DURUM.json,
          OUT/RAPOR.md. --listing-id verilirse o ilan salt okunur ve SPEC ile karsilastirilir (yayin oncesi kontrol). Kapi FAIL -> cikis 1.
  taslak  ETSY'YE YAZAR (yalniz TASLAK). Ortamda U2_ILAN_ONAY=taslak yoksa hicbir istek gitmez. createDraftListing (tek POST, 5xx'te
          yeniden gonderilmez) -> envanter -> gorseller (sirali, kapak ilk) -> video -> dijital dosyalar -> kisisellestirme -> nitelikler
          -> tam geri okuma + SPEC karsilastirmasi (FAIL = DUR). Her yazim asamasindan sonra state okunur: "active" -> TEK acil PATCH
          {"state": "inactive"} (kosu basina bir kez; camstd_taslak.Kilitli emsali) + geri okuma + DUR (cikis 2) + ::error::. Bunun disinda
          updateListing (PATCH / PUT /shops/x/listings/<id>) TASLAK MODUNDA HIC GONDERILMEZ (CLAUDE.md 7 Eyl: updateListing taslagi yayina
          alir; Serdar 18 Ara: yeni ilan en cok DRAFT); hicbir yazma govdesinde "state" ya da "renew" iceren alan gitmez (taslak_govde_kapi).
          --listing-id: yarim kalan taslaga devam (draft + ayni baslik olmali; her asama once okunur, eksikse yazilir, uyusmayan yari dolu
          asama -> DUR; silme yok). Pilotta (taslak / yayin) her gorsel / video / dosyada SPEC sha256 zorunlu.
  yayin   YALNIZ SERDAR'IN ACIK ONAYIYLA (Serdar 18 Ara: hicbir yeni ilan yayinlanmayacak). Token / istek oncesi: U2_SERDAR_ONAY_KAYDI bicimi
          KARARLAR_<YYYYMMDD>_<no>, U2_ILAN_ONAY=yayin:<listing_id>, U2_KARARLAR_YOL (Drive AstroLove_KARARLAR_<ayni tarih>_*) ve yerel kopyasi
          U2_KARARLAR_DOSYA icinde 'yayin:<listing_id>' (okunamazsa DUR), SPEC klasorundeki ILAN_IZI.json ayni ilan. Is akisinda ayri job
          (environment serdar-yayin). Once taslak geri okumasi SPEC ile birebir (state draft); sonra yalniz PATCH {"state": "active"}; iki
          ardisik okuma active + yeniden karsilastirma.
SPEC yollari SPEC klasorune hapsedilir (mutlak / '..' / klasor disi FAIL); dijital dosya uzantisi .pdf .zip .png .jpg .jpeg.
AI beyan notu (Merkez 18 Ara, taslak / pilot): digital -> artwork_notu "dijital" (ARTWORK_NOTE_DIJITAL, artwork_kabul_dijital baglami), physical
-> "poster" (ARTWORK_NOTE, artwork_kabul); uyusmazlik FAIL.
Tum istekler ortak istemciden (etsy_common.Etsy._call / post_file): html_coz, RU kapisi, AI beyan kapisi (SPEC artwork_notu baglaminda), metin
yasak kapisi (yazimlarda ENGEL), kota sert tabani KOTA_SINIRI (10) her istekten once ve sonra.
Tek Etsy kosusu kilidi is akisinda (kilit_bekle.py). Sir loga yazilmaz (TokenStore maskeler).
Kullanim: u2_ilan_yazici.py --mod kuru|taslak|yayin --spec SPEC.json --out OUT [--listing-id N] [--onay-kontrol]
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE, U2_ILAN_ONAY, U2_SERDAR_ONAY_KAYDI, U2_KARARLAR_YOL, U2_KARARLAR_DOSYA."""
import argparse
import hashlib
import html
import itertools
import json
import os
import re
import struct
import sys
import time
import urllib.parse
from pathlib import Path, PurePosixPath, PureWindowsPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as EC  # noqa: E402
from etsy_common import (ARTWORK_NOTE, ARTWORK_NOTE_DIJITAL, KOTA_SINIRI, Etsy, TokenStore, artwork_kabul,  # noqa: E402
                         artwork_kabul_dijital, beyan_var, html_coz, mask, metin_yasak_kapisi)
import camstd_taslak as CT  # noqa: E402  (boyut, sha256, para, baslik_haritasi, hazirlik_eslesir, SaltOkur: ayni olculmus yollar)
import cam_std_etsy_oku as OKU  # noqa: E402  (sayfali / duz salt okuma, kesik okuma DUR)

ONAY = "U2_ILAN_ONAY"                       # taslak: "taslak"; yayin: "yayin:<listing_id>"
SERDAR_KAYIT = "U2_SERDAR_ONAY_KAYDI"       # yayin: Serdar'in acik onayinin KARARLAR kaydi (bos -> yayin YOK)
KARAR_DOSYA = "U2_KARARLAR_DOSYA"           # yayin: KARARLAR dosyasinin yerel kopyasi (is akisi Drive'dan kilitten ONCE indirir)
KARAR_YOL = "U2_KARARLAR_YOL"               # yayin: o dosyanin Drive yolu (ad + tarih kontrolu)
SERDAR_KAYIT_RX = re.compile(r"KARARLAR_(20[0-9]{6})_[0-9]{1,4}")                     # fullmatch (is akisi ile ayni bicim)
# Inceleme #192 tur 2 Y1: KARARLAR dosyasi YALNIZ Drive kokundeki AstroLove_Kayit klasorunden (depoda bu klasorun baska yolu yok; SPEC
# klasorune yazilmis sahte KARARLAR dosyasi kabul edilmez). Is akisi girdi kapisi ayni deseni kullanir.
KARAR_KLASOR = "AstroLove_Kayit"
KARAR_YOL_RX = re.compile(r"AstroLove_Kayit/AstroLove_KARARLAR_(20[0-9]{6})_[A-Za-z0-9_.-]+")   # fullmatch
# Onay satiri: ayni satirda kayit kimligi (KARARLAR_<tarih>_<no>, sozcuk sinirli) VE "SERDAR_ONAY yayin:<listing_id>" (yayin / yayın; listing_id
# tam sayi, sonrasi bosluk ya da satir sonu); ayni satirda olumsuzluk / erteleme sozcugu varsa DUR.
_I = "[iI\u0130\u0131]"                        # i I İ ı (Turkce buyuk / kucuk i)
OLUMSUZ_RX = re.compile(rf"(?<!\w)(?:red\w*|de[g\u011f\u011e]{_I}l\w*|yap{_I}lmayacak\w*|sorulacak\w*|bekle\w*|{_I}ptal\w*|not|no|"
                        rf"cancel\w*|reject\w*)(?!\w)", re.I)
IZ_AD = "ILAN_IZI.json"                     # taslak / yayin kosusunun listing_id izi (is akisi SPEC klasorune yazar; sonraki kosu okur)
SEMA = "u2-ilan-v1"
BASLIK_MAX, BASLIK_KELIME_UYARI = 140, 15    # 15 ve ustu kelime: uyari (brief: baslik 15 kelimeden az)
ETIKET_SAY, ETIKET_MAX, SKU_MAX, ALT_MAX = 13, 20, 32, 250
GORSEL_MAX, KISA_KENAR_MIN = 20, 2000        # etsy_aktif_denetim.py:22 (kisa kenar < 2000 FAIL); kapak tam kare
DOSYA_MAX, DOSYA_BAYT = 5, 20 * 1024 * 1024  # Etsy dijital: en cok 5 dosya x 20 MB
VIDEO_SN, VIDEO_MAX_BAYT = (5.0, 15.0), 100 * 1024 * 1024
TALIMAT_MAX, KISISEL_KARAKTER_MAX = 120, 1024
KISISEL_SORU_MAX = 45                        # OAS 3.0.0 question_text 1..45 (by_taslak_hazirlik.py:166)
VARYASYON_TUR_MAX, VARYASYON_DEGER_MAX = 3, 70   # Etsy ekrani (Merkez 18 Ara, ekranda dogrulandi): en cok 3 tur, tur basina 70 secenek
DOSYA_UZANTI = (".pdf", ".zip", ".png", ".jpg", ".jpeg")   # dijital dosya beyaz listesi
SHA_RX = re.compile(r"[0-9a-f]{64}")
KOMB_MAX = {1: 4900, 2: 4900, 3: 2500}       # tur sayisi -> en cok kombinasyon
KOMB_FIYATLI_MAX = 400                       # ayri fiyatli varyasyonda en cok kombinasyon
CUSTOM_PID = (513, 514)                      # Etsy ozel varyasyon ozellikleri (pod_listing_create.py:396)
WHO = {"i_did", "someone_else", "collective"}
WHEN = {"made_to_order", "2020_2026"}        # yeni urun: dijital77.py WHEN_MADE_IZIN (oas 3.0.0 alt kumesi)
STOK = 999
# AI beyan notu (Merkez 18 Ara, yalniz taslak / pilot): dijital -> YALNIZ ARTWORK_NOTE_DIJITAL (artwork_kabul_dijital baglami: poster / cam notu
# ve AI sozcugu kabul edilmez); fiziksel -> poster ARTWORK_NOTE aynen. SPEC tur ile not uyusmazsa FAIL; baska not (cam dahil) FAIL.
NOTLAR = {"poster": (ARTWORK_NOTE, artwork_kabul), "dijital": (ARTWORK_NOTE_DIJITAL, artwork_kabul_dijital)}
TUR_NOT = {"digital": "dijital", "physical": "poster"}
TUM = ("baslik", "aciklama", "etiket", "alt", "kisisel", "varyasyon", "malzeme", "dosya_adi", "video_adi")
YASAK = [   # (ad, desen, alanlar; None = tum musteri metni). Brief U2 + CLAUDE.md Urun metni; etsy_common METIN_KESIN ayrica ENGEL modunda
    ("premium", r"\bpremium\b", None),
    ("long-lasting", r"\blong[\s-]?lasting\b", None),
    ("Hahnemuhle", r"hahnem(?:u|\u00fc|ue)hle", None),
    ("giclee", r"gicl(?:e|\u00e9)e", None),
    ("museum", r"\bmuseum\b", None),
    ("uzun/orta tire", r"[\u2012\u2013\u2014\u2015\u2212]", None),
    ("AI", r"\bAI\b|artificial\s+intelligence", None),
    ("tescilli marka", r"\b(?:i\s?phone|i\s?pad|canva|cricut|good\s?notes|procreate|notability|kindle|samsung)\b", None),
    ("his & hers", r"\bhis\s*(?:&|and|n|'n')\s*hers\b", None),
    ("compatibility", r"\bcompatib(?:le|ility|ilities)\b", ("baslik", "etiket", "alt", "varyasyon", "dosya_adi", "video_adi", "kisisel")),
    ("yalniz AstroLove (marka AstroLoveArt)", r"AstroLove(?!Art)", None),
    ("Drive / dis link", r"drive\.google|docs\.google|goo\.gl|bit\.ly", None),
    ("yer tutucu", r"[{}]|\bTODO\b|\bXXX\b|lorem\s+ipsum", None),
]
UYARI_DESEN = [("compatibility (aciklamada)", r"\bcompatib(?:le|ility|ilities)\b", ("aciklama",))]
_YASAK_RX = [(a, re.compile(d, re.I), al) for a, d, al in YASAK]
_UYARI_RX = [(a, re.compile(d, re.I), al) for a, d, al in UYARI_DESEN]
YASAK_ANAHTAR = re.compile(r"^state$|renew", re.I)   # taslak modunda hicbir yazma govdesinde gitmez (state / should_auto_renew / renew)


def log(m):
    print(m, flush=True)


# ------------------------------------------------------------------ dosya olcumleri
def mp4_sure(p):
    """MP4 sure (sn): moov/mvhd kutusundan (ffprobe gerekmez). Okunamazsa None."""
    try:
        with open(p, "rb") as f:
            boy = os.fstat(f.fileno()).st_size
            ofs = 0
            while ofs + 8 <= boy:
                f.seek(ofs)
                bas = f.read(8)
                n, tur = struct.unpack(">I4s", bas)
                h = 8
                if n == 1:
                    n = struct.unpack(">Q", f.read(8))[0]; h = 16
                elif n == 0:
                    n = boy - ofs
                if n < h:
                    return None
                if tur == b"moov":
                    moov = f.read(min(n - h, 64 * 1024 * 1024))
                    i = 0
                    while i + 8 <= len(moov):
                        m, t2 = struct.unpack(">I4s", moov[i:i + 8])
                        if m < 8:
                            return None
                        if t2 == b"mvhd":
                            v = moov[i + 8]
                            if v == 1:
                                ts, du = struct.unpack(">IQ", moov[i + 28:i + 40])
                            else:
                                ts, du = struct.unpack(">II", moov[i + 20:i + 28])
                            return du / ts if ts else None
                        i += m
                    return None
                ofs += n
    except (OSError, struct.error, IndexError):
        return None
    return None


def mime(p):
    return {".pdf": "application/pdf", ".zip": "application/zip", ".png": "image/png", ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg", ".mp4": "video/mp4"}.get(Path(p).suffix.lower(), "application/octet-stream")


# ------------------------------------------------------------------ SPEC
def spec_yukle(yol):
    p = Path(yol)
    S = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(S, dict):
        raise SystemExit("DUR-ON: SPEC kok nesnesi sozluk degil")
    return S, p.resolve().parent


def _yol(kok, d):
    """SPEC klasoru hapsi (inceleme O2): bos, mutlak (posix / windows / surucu), '..' iceren ya da resolve() sonrasi (symlink dahil)
    SPEC klasoru disina cikan yol -> None (cagiran FAIL yazar)."""
    s = str(d or "")
    if not s.strip() or any(ord(c) < 32 for c in s):
        return None
    pp, pw = PurePosixPath(s), PureWindowsPath(s)
    if pp.is_absolute() or pw.is_absolute() or pw.drive or pw.root or ".." in pp.parts or ".." in pw.parts:
        return None
    k = Path(kok).resolve()
    try:
        r = (k / s).resolve()
    except (OSError, RuntimeError):
        return None
    if r == k or not r.is_relative_to(k):
        return None
    return r


def _alan_metinleri(S):
    """(alan, metin) listesi: musteriye gorunen tum metinler."""
    m = [("baslik", S.get("baslik") or ""), ("aciklama", S.get("aciklama") or "")]
    m += [("etiket", t) for t in S.get("etiketler") or [] if isinstance(t, str)]
    m += [("malzeme", t) for t in S.get("malzemeler") or [] if isinstance(t, str)]
    m += [("alt", g.get("alt") or "") for g in S.get("gorseller") or [] if isinstance(g, dict)]
    k = S.get("kisisellestirme") or {}
    if isinstance(k, dict):
        m += [("kisisel", k.get("soru") or ""), ("kisisel", k.get("talimat") or "")]
    for v in S.get("varyasyonlar") or []:
        if isinstance(v, dict):
            m.append(("varyasyon", v.get("ad") or ""))
            m += [("varyasyon", (d or {}).get("ad") or "") for d in v.get("degerler") or [] if isinstance(d, dict)]
    m += [("dosya_adi", (d or {}).get("ad") or Path(str((d or {}).get("dosya") or "")).name) for d in S.get("dosyalar") or [] if isinstance(d, dict)]
    if isinstance(S.get("video"), dict):
        m.append(("video_adi", S["video"].get("ad") or ""))
    return m


def yasak_tara(S):
    """-> (hata, uyari). Yasak ifade / marka / tire / AI / yer tutucu."""
    h, u = [], []
    for alan, metin in _alan_metinleri(S):
        for ad, rx, alanlar in _YASAK_RX:
            if (alanlar is None or alan in alanlar) and rx.search(metin):
                h.append(f"{alan}: yasak '{ad}' ({rx.search(metin).group(0)!r})")
        for ad, rx, alanlar in _UYARI_RX:
            if alan in alanlar and rx.search(metin):
                u.append(f"{alan}: '{ad}' (brief: compatibility yalniz baslik/etikette yasak; aciklamada kontrol et)")
    return sorted(set(h)), sorted(set(u))


def kombinasyon(V):
    n = 1
    for v in V:
        n *= len(v.get("degerler") or [])
    return n


def kapilar(S, kok, mod="kuru"):  # noqa: C901
    """Ag oncesi tum SPEC kapilari. -> dict(hata, uyari, gorseller[(rank, yol, alt, sha, (w,h))], video (yol, sha, sn) | None,
    dosyalar[(rank, yol, ad, bayt, sha)]). mod taslak / yayin (pilot): her gorsel / video / dosyada SPEC sha256 ZORUNLU (K3); kuruda
    eksik sha256 UYARI (olculen deger uyariya ve plana yazilir)."""
    h, u = [], []

    def sha_kapi(ad, spec_sha, s):
        if spec_sha in (None, ""):
            (h if mod in ("taslak", "yayin") else u).append(f"{ad}: sha256 SPEC'te yok (pilotta zorunlu; olculen {s})")
        elif not (isinstance(spec_sha, str) and SHA_RX.fullmatch(spec_sha.lower())):
            h.append(f"{ad}: sha256 bicimi gecersiz (64 hex)")
        elif spec_sha.lower() != s:
            h.append(f"{ad}: sha256 SPEC ile uyusmuyor")
    R = dict(hata=h, uyari=u, gorseller=[], video=None, dosyalar=[])
    if S.get("sema") != SEMA:
        h.append(f"sema '{S.get('sema')}' (beklenen {SEMA})")
    tur = S.get("tur")
    if tur not in ("digital", "physical"):
        h.append(f"tur '{tur}' (digital | physical)")
    t = S.get("baslik") or ""
    if not isinstance(t, str) or not t.strip():
        h.append("baslik bos")
    elif len(t) > BASLIK_MAX:
        h.append(f"baslik {len(t)} > {BASLIK_MAX} karakter")
    if isinstance(t, str) and len(t.split()) >= BASLIK_KELIME_UYARI:
        u.append(f"baslik {len(t.split())} kelime (brief: 15 kelimeden az)")
    d = S.get("aciklama") or ""
    if not isinstance(d, str) or not d.strip():
        h.append("aciklama bos")
    tags = S.get("etiketler")
    if not isinstance(tags, list) or len(tags) != ETIKET_SAY:
        h.append(f"etiket sayisi {len(tags) if isinstance(tags, list) else '-'} ({ETIKET_SAY} olmali)")
        tags = tags if isinstance(tags, list) else []
    if len({str(x).strip().lower() for x in tags}) != len(tags):
        h.append("tekrarli etiket")
    for x in tags:
        if not isinstance(x, str) or not x.strip():
            h.append("bos / metin olmayan etiket")
        elif len(x) > ETIKET_MAX:
            h.append(f"etiket '{x}' {len(x)} > {ETIKET_MAX}")
        elif not re.fullmatch(r"[A-Za-z0-9 ']+", x):
            h.append(f"etiket '{x}': harf/rakam/bosluk/kesme disi karakter")
    for alan in ("malzemeler",):
        if S.get(alan) is not None and not (isinstance(S[alan], list) and all(isinstance(x, str) and x.strip() for x in S[alan])):
            h.append(f"{alan} metin listesi degil")
    try:
        fiyat = float(S.get("fiyat"))
        if not 0.20 <= fiyat <= 50000:
            h.append(f"fiyat {fiyat} (0.20 - 50000)")
    except (TypeError, ValueError):
        h.append("fiyat sayi degil")
    if not isinstance(S.get("taxonomy_id"), int) or S["taxonomy_id"] <= 0:
        h.append("taxonomy_id tamsayi degil")
    if S.get("who_made") not in WHO:
        h.append(f"who_made '{S.get('who_made')}' {sorted(WHO)}")
    if S.get("when_made") not in WHEN:
        h.append(f"when_made '{S.get('when_made')}' {sorted(WHEN)}")
    if not isinstance(S.get("is_supply"), bool):
        h.append("is_supply bool degil")
    sku = S.get("sku")
    if sku is not None and (not isinstance(sku, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,%d}" % SKU_MAX, sku)):
        h.append(f"sku gecersiz (A-Z 0-9 _ -, en cok {SKU_MAX})")
    if S.get("bolum_id") is not None and not isinstance(S["bolum_id"], int):
        h.append("bolum_id tamsayi degil")
    # AI beyan: aciklamada SPEC artwork_notu cumlesi birebir (etsy_common AI beyan kapisi createDraftListing'i bu baglamda denetler)
    notu = S.get("artwork_notu")
    if notu not in NOTLAR:
        h.append(f"artwork_notu '{notu}' (dijital | poster; baska not Merkez karari)")
    elif tur in TUR_NOT and notu != TUR_NOT[tur]:
        h.append(f"artwork_notu '{notu}' tur '{tur}' ile uyusmuyor (digital -> dijital, physical -> poster)")
    elif isinstance(d, str):
        cumle, ctx = NOTLAR[notu]
        with ctx():
            if not beyan_var(d, "en") or EC._beyan_norm(cumle["en"]) not in EC._beyan_norm(d):
                h.append(f"aciklamada '{notu}' ARTWORK NOTE cumlesi birebir yok")
    # nitelikler (id'ler kuru/taslakta taksonomiden cozulur)
    N = S.get("nitelikler")
    if not isinstance(N, list):
        h.append("nitelikler liste degil")
        N = []
    for n in N:
        if not (isinstance(n, dict) and isinstance(n.get("ad"), str) and n["ad"].strip() and isinstance(n.get("degerler"), list)
                and n["degerler"] and all(isinstance(x, str) and x.strip() for x in n["degerler"])):
            h.append(f"nitelik bicimi {n}")
    if len({str((n or {}).get("ad", "")).lower() for n in N}) != len(N):
        h.append("tekrarli nitelik")
    # tur ozel
    V = S.get("varyasyonlar") or []
    if tur == "digital":
        if not isinstance(S.get("made_to_order"), bool):
            h.append("digital: made_to_order bool degil")
        elif S["made_to_order"] != (S.get("when_made") == "made_to_order"):
            h.append("digital: made_to_order ile when_made uyusmuyor (made_to_order -> when_made made_to_order)")
        if V:
            h.append("digital ilanda varyasyon olmaz")
        for a in ("kargo_profili_id", "islem_suresi"):
            if S.get(a) is not None:
                h.append(f"digital ilanda {a} olmaz")
        if S.get("iade_politikasi_id") is not None and not isinstance(S["iade_politikasi_id"], int):
            h.append("iade_politikasi_id tamsayi degil")
    elif tur == "physical":
        for a in ("kargo_profili_id", "iade_politikasi_id"):
            if not isinstance(S.get(a), int):
                h.append(f"physical: {a} tamsayi degil")
        isl = S.get("islem_suresi") or {}
        if not (isinstance(isl, dict) and isinstance(isl.get("min"), int) and isinstance(isl.get("max"), int) and 1 <= isl["min"] <= isl["max"]):
            h.append("physical: islem_suresi {min, max} gecersiz")
        if S.get("dosyalar"):
            h.append("physical ilanda dijital dosya olmaz")
        if S.get("made_to_order") is not None:
            h.append("made_to_order yalniz digital ilanda")
    # varyasyonlar
    if not isinstance(V, list):
        h.append("varyasyonlar liste degil"); V = []
    if V:
        if len(V) > VARYASYON_TUR_MAX:
            h.append(f"varyasyon turu {len(V)} > {VARYASYON_TUR_MAX}")
        if len({str((v or {}).get("ad", "")).lower() for v in V}) != len(V):
            h.append("tekrarli varyasyon turu")
        fiyatli = [v for v in V if isinstance(v, dict) and v.get("fiyatli")]
        for v in V:
            if not (isinstance(v, dict) and isinstance(v.get("ad"), str) and v["ad"].strip() and isinstance(v.get("degerler"), list) and v["degerler"]):
                h.append(f"varyasyon bicimi {v}"); continue
            if v.get("property_id") is not None and not isinstance(v["property_id"], int):
                h.append(f"varyasyon {v['ad']}: property_id tamsayi degil")
            if len(v["degerler"]) > VARYASYON_DEGER_MAX:
                h.append(f"varyasyon {v['ad']}: {len(v['degerler'])} secenek > {VARYASYON_DEGER_MAX}")
            adlar = [str((x or {}).get("ad") or "").strip() for x in v["degerler"]]
            if not all(adlar) or len({a.lower() for a in adlar}) != len(adlar):
                h.append(f"varyasyon {v['ad']}: bos / tekrarli deger")
            for x in v["degerler"]:
                fy = (x or {}).get("fiyat")
                if v.get("fiyatli"):
                    if not isinstance(fy, (int, float)) or isinstance(fy, bool) or not 0.20 <= fy <= 50000:
                        h.append(f"varyasyon {v['ad']}/{(x or {}).get('ad')}: fiyat gecersiz")
                elif fy is not None:
                    h.append(f"varyasyon {v['ad']}: fiyatsiz turde deger fiyati var (fiyat yalniz boya gore)")
        if len(fiyatli) > 1:
            h.append("fiyat yalniz BOY'a gore: birden fazla fiyatli varyasyon turu")
        for v in fiyatli:
            if not re.fullmatch(r"\s*(size|boy|dimensions?)\s*", str(v.get("ad")), re.I):
                h.append(f"fiyat yalniz BOY'a gore: fiyatli tur '{v.get('ad')}' boy degil")
        n_k = kombinasyon([v for v in V if isinstance(v, dict)])
        sinir = KOMB_MAX.get(len(V), 0)
        if n_k > sinir:
            h.append(f"kombinasyon {n_k} > {sinir} ({len(V)} tur)")
        if fiyatli and n_k > KOMB_FIYATLI_MAX:
            h.append(f"ayri fiyatli kombinasyon {n_k} > {KOMB_FIYATLI_MAX}")
    # kisisellestirme
    k = S.get("kisisellestirme")
    if k is not None:
        if not isinstance(k, dict):
            h.append("kisisellestirme sozluk degil")
        else:
            if k.get("zorunlu") is not False:
                h.append("kisisellestirme zorunlu false olmali (required false)")
            if not (isinstance(k.get("talimat"), str) and k["talimat"].strip()):
                h.append("kisisellestirme talimati bos")
            elif len(k["talimat"]) > TALIMAT_MAX:
                h.append(f"kisisellestirme talimati {len(k['talimat'])} > {TALIMAT_MAX}")
            if not (isinstance(k.get("soru"), str) and k["soru"].strip()):
                h.append("kisisellestirme sorusu bos")
            elif len(k["soru"]) > KISISEL_SORU_MAX:
                h.append(f"kisisellestirme sorusu {len(k['soru'])} > {KISISEL_SORU_MAX} karakter")
            if not (isinstance(k.get("en_cok_karakter"), int) and 1 <= k["en_cok_karakter"] <= KISISEL_KARAKTER_MAX):
                h.append(f"kisisellestirme en_cok_karakter 1..{KISISEL_KARAKTER_MAX} olmali")
    # gorseller
    G = S.get("gorseller")
    if not isinstance(G, list) or not 1 <= len(G) <= GORSEL_MAX:
        h.append(f"gorsel sayisi {len(G) if isinstance(G, list) else '-'} (1..{GORSEL_MAX})")
        G = G if isinstance(G, list) else []
    shalar = []
    for i, g in enumerate(G, 1):
        if not isinstance(g, dict):
            h.append(f"gorsel {i}: bicim"); continue
        p = _yol(kok, g.get("dosya"))
        alt = g.get("alt") or ""
        if p is None:
            h.append(f"gorsel {i}: yol gecersiz / SPEC klasoru disinda ({str(g.get('dosya'))[:80]})"); continue
        if not p.is_file():
            h.append(f"gorsel {i}: dosya yok {p.name}"); continue
        if p.suffix.lower() not in (".jpg", ".jpeg", ".png"):
            h.append(f"gorsel {i} {p.name}: jpg/png degil")
        bo = CT.boyut(p)
        if not bo:
            h.append(f"gorsel {i} {p.name}: boyut okunamadi"); bo = (0, 0)
        elif min(bo) < KISA_KENAR_MIN:
            h.append(f"gorsel {i} {p.name}: kisa kenar {min(bo)} < {KISA_KENAR_MIN} px")
        if i == 1 and bo[0] != bo[1]:
            h.append(f"kapak (gorsel 1) {p.name}: tam kare degil {bo[0]}x{bo[1]}")
        if len(alt) > ALT_MAX:
            h.append(f"gorsel {i}: alt metin {len(alt)} > {ALT_MAX}")
        s = CT.sha256(p)
        sha_kapi(f"gorsel {i} {p.name}", g.get("sha256"), s)
        shalar.append(s)
        R["gorseller"].append((i, p, alt, s, tuple(bo)))
    if len(set(shalar)) != len(shalar):
        h.append("ayni gorsel iki kez")
    # video
    vd = S.get("video")
    if vd is not None:
        p = _yol(kok, (vd or {}).get("dosya")) if isinstance(vd, dict) else None
        if p is None:
            h.append("video: yol gecersiz / SPEC klasoru disinda / bicim")
        elif not p.is_file():
            h.append("video dosyasi yok")
        else:
            sn = mp4_sure(p)
            if p.suffix.lower() != ".mp4":
                h.append(f"video {p.name}: mp4 degil")
            if p.stat().st_size >= VIDEO_MAX_BAYT:
                h.append(f"video {p.name}: >= 100 MB")
            if sn is None:
                h.append(f"video {p.name}: sure okunamadi (mvhd)")
            elif not VIDEO_SN[0] <= sn <= VIDEO_SN[1]:
                h.append(f"video {p.name}: sure {sn:.2f} sn ({VIDEO_SN[0]:.0f}-{VIDEO_SN[1]:.0f} sn olmali)")
            s = CT.sha256(p)
            sha_kapi(f"video {p.name}", vd.get("sha256"), s)
            R["video"] = (p, s, sn)
    # dijital dosyalar
    F = S.get("dosyalar") or []
    if tur == "digital":
        if not isinstance(F, list) or not 1 <= len(F) <= DOSYA_MAX:
            h.append(f"dijital dosya sayisi {len(F) if isinstance(F, list) else '-'} (1..{DOSYA_MAX})")
            F = F if isinstance(F, list) else []
        adlar = []
        for i, f in enumerate(F, 1):
            if not isinstance(f, dict):
                h.append(f"dosya {i}: bicim"); continue
            p = _yol(kok, f.get("dosya"))
            if p is None:
                h.append(f"dosya {i}: yol gecersiz / SPEC klasoru disinda ({str(f.get('dosya'))[:80]})"); continue
            ad = str(f.get("ad") or p.name)
            if not p.is_file():
                h.append(f"dosya {i}: yok {p.name}"); continue
            if p.suffix.lower() not in DOSYA_UZANTI or Path(ad).suffix.lower() != p.suffix.lower():
                h.append(f"dosya {i} {ad}: uzanti {p.suffix!r} / ad uzantisi {Path(ad).suffix!r} ({' '.join(DOSYA_UZANTI)}; ikisi ayni olmali)")
            if re.search(r"[/\\\x00-\x1f]", ad):
                h.append(f"dosya {i}: adda gecersiz karakter (/ \\ ya da kontrol karakteri)")
            n = p.stat().st_size
            if n > DOSYA_BAYT:
                h.append(f"dosya {i} {ad}: {n} bayt > 20 MB")
            if n == 0:
                h.append(f"dosya {i} {ad}: bos")
            s = CT.sha256(p)
            sha_kapi(f"dosya {i} {ad}", f.get("sha256"), s)
            adlar.append(ad.lower())
            R["dosyalar"].append((i, p, ad, n, s))
        if len(set(adlar)) != len(adlar):
            h.append("tekrarli dijital dosya adi")
    yh, yu = yasak_tara(S)
    h += yh
    u += yu
    if not h:   # ortak metin yasak kapisi ENGEL modunda (tedarikci adi, cotton, OBA, kisi adi ...), ag oncesi
        try:
            metin_yasak_kapisi("POST", "/shops/0/listings", data={k_: v_ for k_, v_ in govde_olustur(S, {}).items() if isinstance(v_, str)},
                               json_body={"q": kisisel_sorular(S), "alt": [g[2] for g in R["gorseller"]],
                                          "v": [(v.get("ad"), [x.get("ad") for x in v.get("degerler")]) for v in V]}, mod="ENGEL")
        except SystemExit as e:
            h.append(str(e.code)[:300])
    return R


# ------------------------------------------------------------------ yuk (payload)
def kisisel_sorular(S):
    k = S.get("kisisellestirme")
    if not isinstance(k, dict):
        return []
    return [dict(question_type="text_input", question_text=k.get("soru"), instructions=k.get("talimat"), required=False,
                 max_allowed_characters=k.get("en_cok_karakter"))]


def govde_olustur(S, M):
    """createDraftListing govdesi. state / should_auto_renew / renew YOK (taslak_govde_kapi)."""
    b = {"quantity": S.get("adet") or STOK, "title": S.get("baslik"), "description": S.get("aciklama"), "price": S.get("fiyat"),
         "who_made": S.get("who_made"), "when_made": S.get("when_made"), "taxonomy_id": S.get("taxonomy_id"),
         "type": "download" if S.get("tur") == "digital" else "physical", "is_supply": "true" if S.get("is_supply") else "false",
         "tags": ",".join(S.get("etiketler") or [])}
    if S.get("malzemeler"):
        b["materials"] = ",".join(S["malzemeler"])
    if S.get("bolum_id"):
        b["shop_section_id"] = S["bolum_id"]
    if S.get("tur") == "physical":
        b.update(shipping_profile_id=S.get("kargo_profili_id"), return_policy_id=S.get("iade_politikasi_id"),
                 readiness_state_id=M.get("hazirlik") or "<hazirlik tanimi (kuru: okunacak)>")
    elif S.get("iade_politikasi_id"):
        b["return_policy_id"] = S["iade_politikasi_id"]
    return b


def govde_envanter(S, M):
    pv_plan = M.get("varyasyon") or []
    tur_fiz = S.get("tur") == "physical"
    ofr = lambda fy: dict(price=fy, quantity=S.get("adet") or STOK, is_enabled=True,   # noqa: E731
                          **({"readiness_state_id": M.get("hazirlik")} if tur_fiz else {}))
    sku = S.get("sku") or ""
    if not pv_plan:
        prods = [dict(sku=sku, property_values=[], offerings=[ofr(S.get("fiyat"))])]
        pop = []
    else:
        prods = []
        for komb in itertools.product(*[[(p, d) for d in p["degerler"]] for p in pv_plan]):
            fy = next((d["fiyat"] for p, d in komb if p["fiyatli"]), S.get("fiyat"))
            pvs = [dict(property_id=p["property_id"], property_name=p["ad"], values=[d["ad"]],
                        **({"value_ids": [d["value_id"]]} if d.get("value_id") else {})) for p, d in komb]
            prods.append(dict(sku=sku, property_values=pvs, offerings=[ofr(fy)]))
        pop = [p["property_id"] for p in pv_plan if p["fiyatli"]]
    b = dict(products=prods, price_on_property=pop, quantity_on_property=[], sku_on_property=[])
    if tur_fiz:
        b["readiness_state_on_property"] = []
    return b


def nitelik_govde(M):
    return [(n["property_id"], {"value_ids": ",".join(str(i) for i in n["value_ids"]), "values": ",".join(n["values"])})
            for n in M.get("nitelik") or []]


# ------------------------------------------------------------------ istemci
def _anahtarlar(g):
    if g is None:
        return []
    if isinstance(g, (bytes, str)):
        t = g.decode("utf-8", "replace") if isinstance(g, bytes) else g
        if t.lstrip().startswith("{"):
            try:
                return _anahtarlar(json.loads(t))
            except ValueError:
                return ["<okunamadi>"]
        return list(urllib.parse.parse_qs(t, keep_blank_values=True))
    if isinstance(g, dict):
        return [str(k) for k in g] + [x for v in g.values() for x in _anahtarlar(v) if isinstance(v, (dict, list, tuple))]
    if isinstance(g, (list, tuple)):
        return [x for v in g for x in _anahtarlar(v) if isinstance(v, (dict, list, tuple))]
    return ["<okunamadi>"]


def taslak_govde_kapi(method, path, *govdeler):
    """Serdar 18 Ara (yeni ilan en cok DRAFT) + CLAUDE.md 7 Eyl (updateListing taslagi yayina alir): taslak modunda updateListing
    (PATCH ya da PUT /shops/x/listings/<id>), renew / activate / publish yolu ve govdede state / *renew* anahtari -> SystemExit, istek yok."""
    m, yol = str(method).upper(), EC._kanonik_yol(path)
    if m == "PATCH" or (m in ("PUT", "POST") and re.search(r"/listings/\d+/?$", yol)) or re.search(r"renew|activat|publish", yol):
        raise SystemExit(f"YASAK (taslak): {method} {path} (updateListing / yayina alabilecek yol taslak modunda gonderilmez)")
    bul = sorted({k for g in govdeler for k in _anahtarlar(g) if YASAK_ANAHTAR.search(k) or k == "<okunamadi>"})
    if bul:
        raise SystemExit(f"YASAK (taslak): {method} {path} govdede state/renew alani {bul}")


class U2Istemci(CT.SaltOkur):
    """mod kuru: YALNIZ GET. mod taslak: createDraftListing (yalniz taslak_olustur icinde) + o ilanin alt uclari; updateListing YOK;
    tek istisna acil_inaktif(): active gorulurse kosu basina tek PATCH {"state": "inactive"} (camstd_taslak.Kilitli emsali).
    mod yayin: YALNIZ PATCH /shops/x/listings/<lid> {"state": "active"} (yayinla icinde). Tum istekler artwork baglaminda."""
    mod = "kuru"
    lid = None
    notu = "poster"
    _olustur = False
    _yayin = False
    _acil = False
    _acil_kullanildi = False
    acil_kanca = None          # tek_taslak verir: yazim kilidinin on okumasi kendi taslagimizi active gorurse acil kapatma hemen calisir

    def _ctx(self):
        return NOTLAR.get(self.notu, NOTLAR["poster"])[1]()

    def _canli_durum(self, ilan):
        st = super()._canli_durum(ilan)
        if st == "active" and self.mod == "taslak" and self.lid and int(ilan) == int(self.lid) and self.acil_kanca:
            self.acil_kanca("yazim oncesi okuma")      # PATCH inactive + DUR (cikis 2): kilit yazimi durdurunca ilan yayinda KALMAZ
        return st

    def _izin(self, m, path, kw):
        if self.mod == "taslak" and self._acil:
            # ACIL GERI ALMA (inceleme O5; emsal camstd_taslak.Kilitli): yalniz acil_inaktif() icinde, kosu basina TEK istek,
            # yalniz bu taslagin PATCH {"state": "inactive"}'i. Baska hicbir PATCH taslak modunda yok (taslak_govde_kapi asagida).
            if not (self.lid and m == "PATCH" and re.match(rf"^/shops/\d+/listings/{int(self.lid)}$", path)
                    and kw.get("data") == {"state": "inactive"} and kw.get("json_body") is None and not kw.get("params")):
                raise SystemExit(f"YASAK (taslak acil): yalniz PATCH /shops/x/listings/{self.lid} {{'state': 'inactive'}}; {m} {path}")
            return
        if self.mod == "taslak":
            taslak_govde_kapi(m, path, kw.get("data"), kw.get("json_body"), kw.get("params"))
            ok = [("POST", r"^/shops/\d+/listings$")] if self._olustur else []
            if self.lid:
                L = int(self.lid)
                ok += [("PUT", rf"^/listings/{L}/inventory$"), ("POST", rf"^/shops/\d+/listings/{L}/images$"),
                       ("POST", rf"^/shops/\d+/listings/{L}/videos$"), ("POST", rf"^/shops/\d+/listings/{L}/files$"),
                       ("POST", rf"^/shops/\d+/listings/{L}/personalization$"), ("PUT", rf"^/shops/\d+/listings/{L}/properties/\d+$")]
        elif self.mod == "yayin" and self._yayin and self.lid:
            ok = [("PATCH", rf"^/shops/\d+/listings/{int(self.lid)}$")]
            if kw.get("data") != {"state": "active"} or kw.get("json_body") is not None or kw.get("params"):
                raise SystemExit("YASAK (yayin): PATCH govdesi yalniz {'state': 'active'}")
        else:
            ok = []
        if not any(m == x and re.match(p, path) for x, p in ok):
            raise SystemExit(f"YASAK yazma ({self.mod}): {m} {path}")

    def _call(self, method, path, **kw):
        m = str(method).upper()
        if m != "GET":
            self._izin(m, path, kw)
            metin_yasak_kapisi(m, path, html_coz(kw.get("data")), html_coz(kw.get("json_body")), mod="ENGEL")
        with self._ctx():
            r = Etsy._call(self, method, path, **kw)
        self.kota()
        return r

    def post_file(self, path, files, data=None, tekrar=1):
        self._izin("POST", path, {"data": data})
        metin_yasak_kapisi("POST", path, html_coz(data), mod="ENGEL")
        with self._ctx():
            r = Etsy.post_file(self, path, files, data, tekrar=1)   # tekrar yok: hata yanitinda cift yukleme riski
        self.kota()
        return r

    def taslak_olustur(self, shop, body):
        self._olustur = True
        try:
            return self._call("POST", f"/shops/{shop}/listings", data=body, tek=True)
        finally:
            self._olustur = False

    def acil_inaktif(self, shop):
        """Taslak modunda bir yazimdan sonra state active okundu: TEK PATCH {"state": "inactive"} (kosu basina bir kez)."""
        if self.mod != "taslak" or not self.lid or self._acil_kullanildi:
            raise SystemExit("YASAK (taslak acil): acil inactive yalniz taslak modunda, islenen taslakta ve kosu basina bir kez")
        self._acil_kullanildi = True
        self._acil = True
        try:
            return self._call("PATCH", f"/shops/{shop}/listings/{int(self.lid)}", data={"state": "inactive"}, tek=True)   # 5xx'te yeniden yok
        finally:
            self._acil = False

    def yayinla(self, shop, lid):
        self._yayin = True
        try:
            return self._call("PATCH", f"/shops/{shop}/listings/{int(lid)}", data={"state": "active"}, tek=True)
        finally:
            self._yayin = False


# ------------------------------------------------------------------ magaza dogrulama (salt okuma)
def _ad_eslesir(p, ad):
    a = str(ad).strip().lower()
    return a in (str(p.get("name") or "").strip().lower(), str(p.get("display_name") or "").strip().lower())


def magaza_dogrula(api, shop, S):  # noqa: C901
    """-> M: dict(hata, nitelik[{property_id, ad, value_ids, values}], varyasyon[...], hazirlik, okunan{...}, basliklar)."""
    h = []
    M = dict(hata=h, nitelik=[], varyasyon=[], hazirlik=None, okunan={})
    api.get(f"/shops/{shop}")
    M["okunan"]["kota_bas"] = api.remaining
    tx = S.get("taxonomy_id")
    props = (api.get(f"/seller-taxonomy/nodes/{tx}/properties") or {}).get("results") or [] if isinstance(tx, int) else []
    M["okunan"]["taksonomi_ozellik"] = [(p.get("property_id"), p.get("name"), bool(p.get("is_required")), bool(p.get("supports_variations")))
                                        for p in props]
    if isinstance(tx, int) and not props:
        h.append(f"taksonomi {tx}: ozellik listesi bos / okunamadi")
    for n in S.get("nitelikler") or []:
        es = [p for p in props if _ad_eslesir(p, n.get("ad"))]
        if len(es) != 1:
            h.append(f"nitelik '{n.get('ad')}': taksonomide {len(es)} eslesme (1 olmali)"); continue
        p = es[0]
        olasi = {str(v.get("name") or "").strip().lower(): v.get("value_id") for v in p.get("possible_values") or []}
        if not olasi:
            h.append(f"nitelik '{n.get('ad')}': serbest metin nitelik (deger listesi yok) desteklenmiyor"); continue
        ids = [olasi.get(str(x).strip().lower()) for x in n.get("degerler") or []]
        if None in ids:
            h.append(f"nitelik '{n.get('ad')}': deger bu kategoride yok {[x for x, i in zip(n['degerler'], ids) if i is None]}"); continue
        M["nitelik"].append(dict(property_id=p.get("property_id"), ad=p.get("name"), value_ids=ids, values=list(n["degerler"])))
    # varyasyon ozellikleri: SPEC property_id > taksonomide ayni adli varyasyon ozelligi > ozel 513 / 514
    ozel = list(CUSTOM_PID)
    for v in S.get("varyasyonlar") or []:
        pid = v.get("property_id")
        es = [p for p in props if p.get("supports_variations") and (p.get("property_id") == pid if pid else _ad_eslesir(p, v.get("ad")))]
        if pid in CUSTOM_PID:
            p = None
            ozel = [x for x in ozel if x != pid]
        elif es:
            p = es[0]; pid = p.get("property_id")
        elif pid:
            h.append(f"varyasyon '{v.get('ad')}': property_id {pid} bu kategoride varyasyon ozelligi degil"); continue
        elif ozel:
            p, pid = None, ozel.pop(0)
        else:
            h.append(f"varyasyon '{v.get('ad')}': ozel varyasyon ozelligi kalmadi (513/514 kullanildi)"); continue
        olasi = {str(x.get("name") or "").strip().lower(): x.get("value_id") for x in (p or {}).get("possible_values") or []}
        M["varyasyon"].append(dict(property_id=pid, ad=v.get("ad"), fiyatli=bool(v.get("fiyatli")),
                                   degerler=[dict(ad=d.get("ad"), fiyat=d.get("fiyat"), value_id=olasi.get(str(d.get("ad")).strip().lower()))
                                             for d in v.get("degerler") or []]))
    vp = [v["property_id"] for v in M["varyasyon"]]
    if len(set(vp)) != len(vp):
        h.append(f"varyasyon ozellikleri cakisiyor {vp}")
    kapsanan = {n["property_id"] for n in M["nitelik"]} | {v["property_id"] for v in M["varyasyon"]}
    zor = [p.get("name") for p in props if p.get("is_required") and p.get("property_id") not in kapsanan]
    if zor:
        h.append(f"zorunlu nitelik secilmedi {zor}")
    if S.get("tur") == "physical":
        kp = S.get("kargo_profili_id")
        sp = api.get(f"/shops/{shop}/shipping-profiles/{kp}", ok404=True) if isinstance(kp, int) else None
        M["okunan"]["kargo_profili"] = dict(id=kp, ad=(sp or {}).get("title"), cikis=(sp or {}).get("origin_country_iso"),
                                            hedef=CT.profil_hedef(sp) if sp else None)
        if not sp:
            h.append(f"kargo profili {kp} magazada yok")
        haz, _ = OKU.liste(api, f"/shops/{shop}/readiness-state-definitions")
        isl = S.get("islem_suresi") or {}
        U = {"hazirlik": (isl.get("min"), isl.get("max"))}
        es = [x for x in haz if CT.hazirlik_eslesir(x, U) is True]
        if any(CT.hazirlik_eslesir(x, U) is None for x in haz):
            h.append("hazirlik tanimi gun araligi okunamadi")
        M["okunan"]["hazirlik"] = [(x.get("readiness_state_id"), x.get("readiness_state"), x.get("min_processing_days"),
                                    x.get("max_processing_days")) for x in haz]
        if len(es) == 1:
            M["hazirlik"] = es[0].get("readiness_state_id")
        else:
            h.append(f"islem suresi {isl.get('min')}-{isl.get('max')} gun (made_to_order) icin {len(es)} hazirlik tanimi (1 olmali; "
                     f"olusturma bu betikte yok, Merkez karari)")
    if S.get("iade_politikasi_id") is not None:
        iade, _ = OKU.duz(api, f"/shops/{shop}/policies/return")
        x = [r for r in iade if r.get("return_policy_id") == S["iade_politikasi_id"]]
        M["okunan"]["iade"] = [(r.get("return_policy_id"), r.get("accepts_returns"), r.get("accepts_exchanges")) for r in iade]
        if not x:
            h.append(f"iade politikasi {S['iade_politikasi_id']} magazada yok")
    if S.get("bolum_id") is not None:
        bol, _ = OKU.liste(api, f"/shops/{shop}/sections")
        if S["bolum_id"] not in [b.get("shop_section_id") for b in bol]:
            h.append(f"bolum {S['bolum_id']} magazada yok")
    M["sayilar"] = {}
    M["basliklar"] = CT.baslik_haritasi(api, shop, M["sayilar"])
    return M


def _bnorm(t):
    """Ayni baslik karsilastirmasi (inceleme K2): HTML varligi cozulur, bosluklar tek bosluk, casefold."""
    return " ".join(html.unescape(str(t or "")).split()).casefold()


def ayni_baslik(M, baslik):
    """Magazadaki (draft + inactive + active) normalize edilmis ayni baslikli ilanlar -> [(listing_id, state)]."""
    n = _bnorm(baslik)
    return sorted({(x[0], x[1]) for k, v in (M.get("basliklar") or {}).items() if _bnorm(k) == n for x in v}, key=str)


def istek_tahmini(S, K, M):
    """Taslak kosusu istek tahmini (yazimlar + state okumalari + geri okuma; magaza okumasi zaten yapildi)."""
    yaz = 1 + 2 + 1 + len(K["gorseller"]) + (2 if K["video"] else 1) + (1 + len(K["dosyalar"])) + 2 + len(M.get("nitelik") or [])
    return yaz + (yaz - 1) + 8 + 12 + 6      # (yaz - 1): taslaga her yazimdan once canli durum okumasi (etsy_common yazim kilidi)


def plan_listesi(S, K, M, shop, lid="<yeni>"):
    """Yazilacak HER istek (kuru DURUM 'plan')."""
    P = []
    if lid == "<yeni>":
        P.append(dict(yontem="POST", yol=f"/shops/{shop}/listings", ad="createDraftListing", govde=govde_olustur(S, M)))
    P.append(dict(yontem="PUT", yol=f"/listings/{lid}/inventory", ad="updateListingInventory", govde=govde_envanter(S, M)))
    for r, p, alt, s, bo in K["gorseller"]:
        P.append(dict(yontem="POST", yol=f"/shops/{shop}/listings/{lid}/images", ad="uploadListingImage",
                      govde=dict(dosya=p.name, sha256=s, boyut=list(bo), rank=r, alt_text=alt)))
    if K["video"]:
        p, s, sn = K["video"]
        P.append(dict(yontem="POST", yol=f"/shops/{shop}/listings/{lid}/videos", ad="uploadListingVideo",
                      govde=dict(dosya=p.name, sha256=s, sure_sn=round(sn or 0, 2), name=video_adi(S))))
    for r, p, ad, n, s in K["dosyalar"]:
        P.append(dict(yontem="POST", yol=f"/shops/{shop}/listings/{lid}/files", ad="uploadListingFile",
                      govde=dict(dosya=p.name, name=ad, rank=r, bayt=n, sha256=s)))
    if kisisel_sorular(S):
        P.append(dict(yontem="POST", yol=f"/shops/{shop}/listings/{lid}/personalization", ad="updateListingPersonalization",
                      govde={"personalization_questions": kisisel_sorular(S)}))
    for pid, b in nitelik_govde(M):
        P.append(dict(yontem="PUT", yol=f"/shops/{shop}/listings/{lid}/properties/{pid}", ad="updateListingProperty", govde=b))
    return P


def video_adi(S):
    return (S.get("video") or {}).get("ad") or f"AstroLoveArt_{S.get('sku') or 'video'}.mp4"


# ------------------------------------------------------------------ geri okuma + karsilastirma
def geri_oku(api, shop, lid, video_var, en_cok=6, bekle=10):
    for tur in range(1, en_cok + 1):
        ims = sorted(((api.get(f"/listings/{lid}/images") or {}).get("results") or []), key=lambda x: x.get("rank") or 0)
        vids = (api.get(f"/listings/{lid}/videos", ok404=True) or {}).get("results") or []
        if all(x.get("full_width") for x in ims) and (vids or not video_var):
            break
        if tur < en_cok:
            time.sleep(bekle)
    return dict(L=api.get(f"/listings/{lid}") or {}, inv=api.get(f"/listings/{lid}/inventory") or {}, ims=ims, vids=vids,
                files=(api.get(f"/shops/{shop}/listings/{lid}/files", ok404=True) or {}).get("results") or [],
                per=(api.get(f"/listings/{lid}/personalization", ok404=True) or {}).get("personalization_questions") or [],
                props=(api.get(f"/shops/{shop}/listings/{lid}/properties") or {}).get("results") or [])


def _inv_ozet(inv, readiness=False):
    out = []
    for p in inv.get("products") or []:
        o = (p.get("offerings") or [{}])[0]
        out.append((tuple(sorted((pv.get("property_id"), tuple(pv.get("values") or [])) for pv in p.get("property_values") or [])),
                    round(float(CT.para(o.get("price")) or 0), 2), o.get("quantity"), o.get("is_enabled") is not False,
                    p.get("sku") or "", o.get("readiness_state_id") if readiness else None))
    return sorted(out)


def _per_ozet(Q):
    return [(q.get("question_text"), q.get("instructions") or None, bool(q.get("required")), q.get("max_allowed_characters"),
             q.get("question_type")) for q in Q]


def karsilastir(S, K, M, G, state="draft"):
    """Geri okuma G ile SPEC -> {kontrol: bool}."""
    L, fiz = G["L"], S.get("tur") == "physical"
    bek_inv = govde_envanter(S, M)
    Kt = {
        f"state {state}": L.get("state") == state,
        "baslik": html.unescape(L.get("title") or "") == S.get("baslik"),
        "aciklama": html.unescape(L.get("description") or "").strip() == str(S.get("aciklama") or "").strip(),
        "13 etiket": sorted(html.unescape(x) for x in L.get("tags") or []) == sorted(S.get("etiketler") or []),
        "malzeme": sorted(x.lower() for x in L.get("materials") or []) == sorted(x.lower() for x in S.get("malzemeler") or []),
        "who when supply kategori tur": (L.get("who_made"), L.get("when_made"), bool(L.get("is_supply")), L.get("taxonomy_id"),
                                         L.get("listing_type") or L.get("type"))
        == (S.get("who_made"), S.get("when_made"), bool(S.get("is_supply")), S.get("taxonomy_id"), "download" if not fiz else "physical"),
        "bolum": L.get("shop_section_id") == S.get("bolum_id"),
        "envanter (urun, deger, fiyat, stok, sku)": _inv_ozet(G["inv"], fiz) == _inv_ozet(bek_inv, fiz),
        "fiyat yalniz boya gore (price_on_property)": sorted(G["inv"].get("price_on_property") or []) == sorted(bek_inv["price_on_property"]),
        f"{len(K['gorseller'])} gorsel sira + boyut": [(i.get("rank"), i.get("full_width"), i.get("full_height")) for i in G["ims"]]
        == [(r, bo[0], bo[1]) for r, _, _, _, bo in K["gorseller"]],
        "gorsel alt metin": [html.unescape(i.get("alt_text") or "") for i in G["ims"]] == [a for _, _, a, _, _ in K["gorseller"]],
        "video": len(G["vids"]) == (1 if K["video"] else 0)
        and not any(str(v.get("video_state") or "").lower() in ("failed", "deleted", "error") for v in G["vids"]),
        "dijital dosyalar (ad + sira)": [f.get("filename") for f in sorted(G["files"], key=lambda f: f.get("rank") or 0)]
        == [ad for _, _, ad, _, _ in K["dosyalar"]],
        "kisisellestirme": _per_ozet(G["per"]) == _per_ozet(kisisel_sorular(S))
        and ("is_personalizable" not in L or bool(L.get("is_personalizable")) == bool(kisisel_sorular(S))),
        "nitelikler": sorted((p.get("property_id"), tuple(sorted(p.get("value_ids") or []))) for p in G["props"]
                             if p.get("property_id") in {n["property_id"] for n in M.get("nitelik") or []})
        == sorted((n["property_id"], tuple(sorted(n["value_ids"]))) for n in M.get("nitelik") or []),
    }
    if fiz:
        Kt["kargo + iade + islem suresi"] = (L.get("shipping_profile_id"), L.get("return_policy_id")) == \
            (S.get("kargo_profili_id"), S.get("iade_politikasi_id"))
    elif S.get("iade_politikasi_id"):
        Kt["iade"] = L.get("return_policy_id") == S.get("iade_politikasi_id")
    return Kt


# ------------------------------------------------------------------ durum / rapor
class Durum:
    def __init__(self, out, mod, S, spec_yol):
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.D = dict(mod=mod, sema=SEMA, sku=S.get("sku"), baslik=S.get("baslik"), spec_sha256=CT.sha256(spec_yol) if spec_yol else None,
                      kosu=os.environ.get("GITHUB_RUN_ID", "yerel"), listing_id=None, asamalar=[], hata=[], uyari=[], sonuc="BASLADI")

    def kaydet(self):
        (self.out / "DURUM.json").write_text(json.dumps(self.D, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
        if self.D["mod"] in ("taslak", "yayin") and self.D.get("listing_id") not in (None, ""):   # K2: is akisi SPEC klasorune yazar
            (self.out / IZ_AD).write_text(json.dumps(dict(sema=SEMA, sku=self.D.get("sku"), baslik=self.D.get("baslik"),
                                                          listing_id=self.D["listing_id"], mod=self.D["mod"], kosu=self.D.get("kosu")),
                                                     indent=1, ensure_ascii=False), encoding="utf-8")
        D = self.D
        md = [f"# U2 ilan yazici: {D['mod']} | {D['sonuc']}", "", f"- SKU: {D.get('sku')} | listing_id: {D.get('listing_id')}",
              f"- baslik: {D.get('baslik')}", f"- kota: {D.get('kota')}"]
        if D.get("link"):
            md.append(f"- link: {D['link']}")
        md += ["", "## Kapi hatalari"] + ([f"- {x}" for x in D["hata"]] or ["- yok"])
        md += ["", "## Uyarilar"] + ([f"- {x}" for x in D["uyari"]] or ["- yok"])
        if D.get("kontrol"):
            md += ["", "## Geri okuma"] + [f"- {'PASS' if v else 'FAIL'} {k}" for k, v in D["kontrol"].items()]
        if D.get("plan"):
            md += ["", f"## Yazilacak istekler ({len(D['plan'])})"] + [f"{i}. {p['yontem']} {p['yol']} ({p['ad']})" for i, p in enumerate(D["plan"], 1)]
        md += ["", "## Asamalar"] + [f"- {a}" for a in D["asamalar"]]
        (self.out / "RAPOR.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    def asama(self, a):
        self.D["asamalar"].append(a)
        log(a)
        self.kaydet()


def dur(D, mesaj, kod=None):
    D.D["sonuc"] = "DUR"
    D.D["hata"].append(mesaj)
    D.kaydet()
    raise SystemExit(kod if kod is not None else mesaj)


# ------------------------------------------------------------------ modlar
def kuru(api, shop, S, K, D, listing_id=None):
    D.D["hata"] += K["hata"]
    M = magaza_dogrula(api, shop, S)
    D.D["hata"] += M["hata"]
    D.D["okunan"] = M["okunan"]
    D.D["ilan_sayilari"] = M["sayilar"]
    ayni = ayni_baslik(M, S.get("baslik"))
    D.D["ayni_baslik"] = ayni
    if listing_id:
        lid = int(listing_id)
        D.D["listing_id"] = lid
        if [x for x in ayni if int(x[0]) != lid]:
            D.D["hata"].append(f"ayni baslikli baska ilan {ayni}")
        G = geri_oku(api, shop, lid, bool(K["video"]), en_cok=1)
        Kt = karsilastir(S, K, M, G)
        D.D["kontrol"] = Kt
        D.D["hata"] += [f"geri okuma FAIL: {k}" for k, v in Kt.items() if not v]
        D.D["plan"] = [dict(yontem="PATCH", yol=f"/shops/{shop}/listings/{lid}", ad="updateListing (YALNIZ yayin modu, Serdar onayi)",
                            govde={"state": "active"})]
    else:
        if ayni:
            D.D["hata"].append(f"ayni baslikli ilan var {ayni} (taslak yeni ilan acmaz; --listing-id ile devam)")
        D.D["plan"] = plan_listesi(S, K, M, shop)
        D.D["istek_tahmini"] = istek_tahmini(S, K, M)
    D.D["kota"] = api.remaining
    D.D["sonuc"] = "FAIL" if D.D["hata"] else "PASS"
    D.kaydet()
    log(f"KURU {D.D['sonuc']} | hata {len(D.D['hata'])} | uyari {len(D.D['uyari'])} | plan {len(D.D.get('plan') or [])} istek | kota {api.remaining}")
    for x in D.D["hata"]:
        log(f"::error::{x}")
    return 1 if D.D["hata"] else 0


def taslak(api, shop, S, K, D, listing_id=None):  # noqa: C901
    if K["hata"]:
        D.D["hata"] += K["hata"]; dur(D, f"DUR-ON: SPEC kapilari {K['hata'][:5]}")
    api.mod, api.notu = "taslak", S["artwork_notu"]
    M = magaza_dogrula(api, shop, S)
    D.D["okunan"] = M["okunan"]
    if M["hata"]:
        D.D["hata"] += M["hata"]; dur(D, f"DUR: magaza dogrulamasi {M['hata'][:5]}")
    tahmin = istek_tahmini(S, K, M)
    D.D["istek_tahmini"] = tahmin
    if api.remaining is None or int(api.remaining) < tahmin + KOTA_SINIRI:
        dur(D, f"DUR: kota {api.remaining} < tahmini istek {tahmin} + {KOTA_SINIRI}")
    title = S["baslik"]
    ayni = ayni_baslik(M, title)
    lid = int(listing_id) if listing_id else None

    def acil(adim):
        """Serdar 18 Ara: yeni ilan en cok DRAFT. Active goruldu -> TEK PATCH {"state": "inactive"} + geri okuma; her durumda DUR (cikis 2)."""
        st2 = "?"
        try:
            api.acil_inaktif(shop)
            st2 = (api.get(f"/listings/{lid}", ok404=True) or {}).get("state")
        except BaseException as e:  # noqa: BLE001 PATCH / okuma hatasi da DUR (cikis 2)
            st2 = f"hata {type(e).__name__}: {str(e)[:200]}"
        D.D["acil_inactive"] = dict(adim=adim, sonra=st2)
        print(f"::error::ACIL: listing {lid} '{adim}' sonrasi ACTIVE -> acil inactive (simdi {st2}). TUM IS DURDU.", flush=True)
        if st2 != "inactive":
            print(f"::error::ACIL BASARISIZ: listing {lid} hala {st2}; Etsy panelinden elle inactive / draft yapilmali.", flush=True)
        dur(D, f"DUR: {lid} {adim} sonrasi state active (beklenen draft); acil inactive sonrasi {st2}", kod=2)

    api.acil_kanca = acil

    def state_oku(adim):
        L = None
        for i in range(6):
            L = api.get(f"/listings/{lid}", ok404=True)
            if L:
                break
            time.sleep(5 * (i + 1))
        if not L:
            dur(D, f"DUR: /listings/{lid} okunamadi ({adim})")
        st = L.get("state")
        D.asama(f"{adim}: state={st} kota={api.remaining}")
        if st == "active":
            acil(adim)
        if st != "draft":
            dur(D, f"DUR: {lid} {adim} sonrasi state {st} (beklenen draft)")
        return L

    if lid:   # devam: yalniz ayni baslikli, draft, bu ilan
        if [x for x in ayni if int(x[0]) != lid]:
            dur(D, f"DUR: ayni baslikli baska ilan {ayni}; dokunulmadi")
        L0 = api.get(f"/listings/{lid}", ok404=True)
        if not L0 or L0.get("state") != "draft" or html.unescape(L0.get("title") or "") != title or L0.get("taxonomy_id") != S["taxonomy_id"]:
            dur(D, f"DUR: {lid} draft / baslik / kategori SPEC ile uyusmuyor; dokunulmadi")
        api.lid = lid
        D.D["listing_id"] = lid
        D.asama(f"0 devam: var olan taslak {lid}")
    else:
        if ayni:
            dur(D, f"DUR: ayni baslikli ilan var {ayni}; yeni taslak acilmadi (--listing-id ile devam ya da elle kontrol)")
        D.D["listing_id"] = "BELIRSIZ"; D.kaydet()       # POST'tan ONCE: kopmada sonraki kosu baslik taramasiyla bulur
        try:
            js = api.taslak_olustur(shop, govde_olustur(S, M)) or {}
        except SystemExit as e:
            m_ = re.search(r"-> (\d{3})", str(e.code))
            if m_ and 400 <= int(m_.group(1)) < 500:
                D.D["listing_id"] = "ACILMADI (Etsy reddetti)"
            D.D["hata"].append(str(e.code)[:300]); D.D["sonuc"] = "DUR"; D.kaydet()
            raise
        lid = js.get("listing_id")
        if not lid:
            dur(D, "DUR: createDraftListing listing_id donmedi")
        api.lid = lid
        D.D["listing_id"] = lid
        D.asama(f"1 createDraftListing: {lid}")
        state_oku("1 olusturma")
    D.D["link"] = f"https://www.etsy.com/your/shops/me/listing-editor/edit/{lid}"
    # 2 envanter
    bek = govde_envanter(S, M)
    inv = api.get(f"/listings/{lid}/inventory") or {}
    fiz = S["tur"] == "physical"
    if _inv_ozet(inv, fiz) != _inv_ozet(bek, fiz) or sorted(inv.get("price_on_property") or []) != sorted(bek["price_on_property"]):
        api.put_json(f"/listings/{lid}/inventory", bek)
        state_oku("2 envanter")
    else:
        D.asama("2 envanter: zaten SPEC ile ayni")
    # 3 gorseller (kapak ilk; yari dolu / uyusmayan galeri -> DUR, silme yok)
    ims = sorted(((api.get(f"/listings/{lid}/images") or {}).get("results") or []), key=lambda x: x.get("rank") or 0)
    bek_g = [(r, bo[0], bo[1]) for r, _, _, _, bo in K["gorseller"]]
    if not ims:
        t0 = time.time()
        for r, p, alt, s, bo in K["gorseller"]:
            d = {"rank": str(r)}
            if alt:
                d["alt_text"] = alt
            with open(p, "rb") as fh:
                api.post_file(f"/shops/{shop}/listings/{lid}/images", files={"image": (p.name, fh, mime(p))}, data=d)
            g = time.time() - t0
            log(f"gorsel [{r}/{len(K['gorseller'])}] gecen {g:.0f} sn | %{100 * r // len(K['gorseller'])}")
        state_oku("3 gorseller")
    elif [(i.get("rank"), i.get("full_width"), i.get("full_height")) for i in ims] == bek_g:
        D.asama("3 gorseller: zaten SPEC ile ayni")
    else:
        dur(D, f"DUR: {lid} galeride SPEC ile uyusmayan {len(ims)} gorsel var; dokunulmadi (silme yok)")
    # 4 video
    vids = (api.get(f"/listings/{lid}/videos", ok404=True) or {}).get("results") or []
    if K["video"] and not vids:
        p = K["video"][0]
        with open(p, "rb") as fh:
            api.post_file(f"/shops/{shop}/listings/{lid}/videos", files={"video": (p.name, fh, "video/mp4")}, data={"name": video_adi(S)})
        state_oku("4 video")
    elif len(vids) != (1 if K["video"] else 0):
        dur(D, f"DUR: {lid} video sayisi {len(vids)} SPEC ile uyusmuyor; dokunulmadi")
    else:
        D.asama("4 video: yazim gerekmiyor")
    # 5 dijital dosyalar
    if S["tur"] == "digital":
        fl = sorted(((api.get(f"/shops/{shop}/listings/{lid}/files", ok404=True) or {}).get("results") or []), key=lambda f: f.get("rank") or 0)
        if not fl:
            for r, p, ad, n, s in K["dosyalar"]:
                with open(p, "rb") as fh:
                    api.post_file(f"/shops/{shop}/listings/{lid}/files", files={"file": (ad, fh, mime(p))}, data={"name": ad, "rank": str(r)})
                log(f"dosya [{r}/{len(K['dosyalar'])}] {ad} {n} bayt")
            state_oku("5 dosyalar")
        elif [f.get("filename") for f in fl] == [ad for _, _, ad, _, _ in K["dosyalar"]]:
            D.asama("5 dosyalar: zaten SPEC ile ayni")
        else:
            dur(D, f"DUR: {lid} dijital dosyalar SPEC ile uyusmuyor {[f.get('filename') for f in fl]}; dokunulmadi")
    # 6 kisisellestirme
    Q = kisisel_sorular(S)
    per = (api.get(f"/listings/{lid}/personalization", ok404=True) or {}).get("personalization_questions") or []
    if Q and _per_ozet(per) != _per_ozet(Q):
        api.post_json(f"/shops/{shop}/listings/{lid}/personalization", {"personalization_questions": Q})
        state_oku("6 kisisellestirme")
    elif not Q and per:
        dur(D, f"DUR: {lid} SPEC kisisellestirmesiz ama ilanda {len(per)} soru var; dokunulmadi")
    else:
        D.asama("6 kisisellestirme: yazim gerekmiyor")
    # 7 nitelikler
    NIT = nitelik_govde(M)
    for pid, b in NIT:
        api.put(f"/shops/{shop}/listings/{lid}/properties/{pid}", b)
    if NIT:
        state_oku("7 nitelikler")
    # 8 tam geri okuma
    G = geri_oku(api, shop, lid, bool(K["video"]))
    Kt = karsilastir(S, K, M, G)
    D.D["kontrol"] = Kt
    D.D["kota"] = api.remaining
    kotu = [k for k, v in Kt.items() if not v]
    log(f"::warning::TASLAK {lid} state={G['L'].get('state')} | kontrol {len(Kt) - len(kotu)}/{len(Kt)} | FAIL {kotu} | kota {api.remaining}")
    if G["L"].get("state") == "active":
        acil("8 geri okuma")
    if kotu:
        dur(D, f"FAIL geri okuma {lid}: {kotu}")
    D.D["sonuc"] = "PASS (TASLAK)"
    D.kaydet()
    return 0


def bugun_istanbul():
    """Europe/Istanbul bugunun tarihi (date). tz verisi yoksa sabit UTC+3 (Turkiye 2016'dan beri yaz saati uygulamiyor)."""
    import datetime as dt
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("Europe/Istanbul")
    except Exception:  # noqa: BLE001 tzdata yok
        tz = dt.timezone(dt.timedelta(hours=3))
    return dt.datetime.now(tz).date()


def onay_satiri_var(metin, kayit, lid):
    """Inceleme #192 tur 2 Y1 b-c: KARARLAR metninde AYNI satirda kayit kimligi + 'SERDAR_ONAY yayin:<lid>' ve olumsuzluk sozcugu yok."""
    kimlik = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(kayit)}(?![0-9A-Za-z_])")
    onay = re.compile(rf"(?<![\w-])SERDAR_ONAY[ \t]+yay[i\u0131]n:{int(lid)}(?=[ \t]|$)")
    return any(kimlik.search(s) and onay.search(s) and not OLUMSUZ_RX.search(s) for s in str(metin).splitlines())


def serdar_kaydi_dogrula(lid, kok=None):
    """YAYIN KILIDI (inceleme O1 + #192 tur 2 Y1; Serdar 18 Ara: hicbir ilan Serdar onayi olmadan active olmaz). Hepsi Etsy / token oncesi:
    (a) U2_SERDAR_ONAY_KAYDI bicimi KARARLAR_<YYYYMMDD>_<no>, tarih gecerli takvim tarihi ve bugun ya da dun (Europe/Istanbul);
    (b) U2_KARARLAR_YOL = AstroLove_Kayit/AstroLove_KARARLAR_<ayni tarih>_* (baska klasor FAIL);
    (c) U2_KARARLAR_DOSYA = o dosyanin yerel kopyasi (is akisi kilitten ONCE indirir; SPEC klasoru icinde olamaz); AYNI satirda kayit kimligi
        ve 'SERDAR_ONAY yayin:<listing_id>' (yayın da olur; sonrasi bosluk / satir sonu), o satirda olumsuzluk / erteleme sozcugu yok.
    Okuma yolu yok / bos / okunamaz -> DUR (guvenli taraf). -> kayit."""
    k = os.environ.get(SERDAR_KAYIT, "")
    if not k.strip():
        raise SystemExit(f"DUR: yayin modu yalniz Serdar'in acik onayiyla ({SERDAR_KAYIT} bos); hicbir istek gonderilmedi")
    m = SERDAR_KAYIT_RX.fullmatch(k)
    if not m:
        raise SystemExit(f"DUR: {SERDAR_KAYIT} bicimi KARARLAR_<YYYYMMDD>_<no> degil; hicbir istek gonderilmedi")
    import datetime as dt
    try:
        tarih = dt.datetime.strptime(m.group(1), "%Y%m%d").date()
    except ValueError:
        raise SystemExit(f"DUR: kayit tarihi {m.group(1)} gecerli takvim tarihi degil; hicbir istek gonderilmedi")
    bugun = bugun_istanbul()
    if tarih not in (bugun, bugun - dt.timedelta(days=1)):
        raise SystemExit(f"DUR: kayit tarihi {m.group(1)} bugun ya da dun degil (Europe/Istanbul {bugun:%Y%m%d}); hicbir istek gonderilmedi")
    yol = os.environ.get(KARAR_YOL, "")
    ym = KARAR_YOL_RX.fullmatch(yol)
    if not ym or any(x in (".", "..") for x in yol.split("/")):
        raise SystemExit(f"DUR: {KARAR_YOL} {KARAR_KLASOR}/AstroLove_KARARLAR_<YYYYMMDD>_* degil; Serdar onayi okunamadi, hicbir istek gonderilmedi")
    if ym.group(1) != m.group(1):
        raise SystemExit(f"DUR: KARARLAR dosyasi tarihi {ym.group(1)} kayit tarihi {m.group(1)} ile uyusmuyor; hicbir istek gonderilmedi")
    dosya = os.environ.get(KARAR_DOSYA, "")
    p = Path(dosya) if dosya.strip() else None
    if p is not None and kok is not None:
        try:
            if p.resolve().is_relative_to(Path(kok).resolve()):
                raise SystemExit(f"DUR: KARARLAR dosyasi SPEC klasoru icinde; Serdar onayi kabul edilmez, hicbir istek gonderilmedi")
        except OSError:
            p = None
    try:
        metin = p.read_text(encoding="utf-8", errors="replace") if p is not None and p.is_file() else ""
    except OSError:
        metin = ""
    if not metin.strip():
        raise SystemExit(f"DUR: KARARLAR dosyasi okunamadi / bos ({KARAR_DOSYA}); Serdar onayi dogrulanamadi, hicbir istek gonderilmedi")
    if not onay_satiri_var(metin, k, lid):
        raise SystemExit(f"DUR: KARARLAR dosyasinda ayni satirda '{k}' + 'SERDAR_ONAY yayin:{int(lid)}' (olumsuzluk sozcugu olmadan) yok; "
                         f"Serdar onayi yok, hicbir istek gonderilmedi")
    return k


def iz_kontrol(kok, mod, lid):
    """Inceleme K2: SPEC klasorundeki ILAN_IZI.json (onceki taslak / yayin kosusunun listing_id'si; is akisi yazar) -> hata metni ya da None.
    taslak yeni ilan: iz sayi / BELIRSIZ ise yeni taslak acilmaz. --listing-id: iz sayi ise ayni olmali. yayin: iz ZORUNLU ve ayni ilan."""
    p = Path(kok) / IZ_AD
    iz = None
    if p.exists():
        try:
            iz = json.loads(p.read_text(encoding="utf-8")).get("listing_id")
        except (OSError, ValueError, AttributeError):
            return f"{IZ_AD} okunamadi (bozuk)"
    sayi = isinstance(iz, int) and not isinstance(iz, bool)
    if mod == "yayin":
        if not (sayi and lid and iz == int(lid)):
            return f"{IZ_AD} listing_id {iz!r} yayinlanacak ilan {lid} degil (yayin yalniz bu SPEC'in taslak kosusunun ilanina)"
        return None
    if lid:
        if sayi and iz != int(lid):
            return f"{IZ_AD}: bu SPEC'in ilani {iz}, --listing-id {lid} farkli"
        return None
    if sayi or iz == "BELIRSIZ":
        return f"{IZ_AD}: bu SPEC icin onceki kosu ilan acti / acmis olabilir ({iz}); yeni taslak acilmaz (--listing-id ile devam ya da elle kontrol)"
    return None


def yayin(api, shop, S, K, D, listing_id, kok=None):
    try:
        kayit = serdar_kaydi_dogrula(listing_id, kok)
    except SystemExit as e:
        dur(D, str(e.code))
    if K["hata"]:
        D.D["hata"] += K["hata"]; dur(D, f"DUR-ON: SPEC kapilari {K['hata'][:5]}")
    lid = int(listing_id)
    D.D["listing_id"], D.D["serdar_onay_kaydi"] = lid, kayit
    api.mod, api.notu, api.lid = "yayin", S["artwork_notu"], lid
    M = magaza_dogrula(api, shop, S)
    if M["hata"]:
        D.D["hata"] += M["hata"]; dur(D, f"DUR: magaza dogrulamasi {M['hata'][:5]}")
    ayni = ayni_baslik(M, S["baslik"])
    if [x for x in ayni if int(x[0]) != lid]:
        dur(D, f"DUR: ayni baslikli baska ilan {ayni}")
    if api.remaining is None or int(api.remaining) < 40 + KOTA_SINIRI:
        dur(D, f"DUR: kota {api.remaining} < 40 + {KOTA_SINIRI}")
    G = geri_oku(api, shop, lid, bool(K["video"]), en_cok=1)
    Kt = karsilastir(S, K, M, G, state="draft")
    D.D["kontrol_once"] = Kt
    kotu = [k for k, v in Kt.items() if not v]
    if kotu:
        dur(D, f"DUR: taslak geri okumasi SPEC ile ayni degil {kotu}; yayina alinmadi")
    D.asama(f"on kontrol PASS ({len(Kt)}/{len(Kt)}); PATCH state=active")
    api.yayinla(shop, lid)
    onceki = None
    for _ in range(4):
        time.sleep(10)
        st = (api.get(f"/listings/{lid}", ok404=True) or {}).get("state")
        D.asama(f"geri okuma: state {st}")
        if st == "active" and onceki == "active":
            break
        onceki = st
    G2 = geri_oku(api, shop, lid, bool(K["video"]), en_cok=1)
    Kt2 = karsilastir(S, K, M, G2, state="active")
    D.D["kontrol"] = Kt2
    D.D["kota"] = api.remaining
    D.D["link"] = (G2["L"].get("url") or f"https://www.etsy.com/listing/{lid}")
    kotu = [k for k, v in Kt2.items() if not v]
    if kotu:
        dur(D, f"FAIL yayin sonrasi geri okuma {lid}: {kotu}")
    D.D["sonuc"] = "PASS (ACTIVE)"
    D.kaydet()
    return 0


def istemci():
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    mask(k); mask(s)
    store = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    return U2Istemci(store)


def main(argv=None, api=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mod", required=True, choices=("kuru", "taslak", "yayin"))
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", default="_out")
    ap.add_argument("--listing-id", default="")
    ap.add_argument("--onay-kontrol", action="store_true", help="yalniz onay + KARARLAR + SPEC + iz kapilari (token / istek / cikti yok); kilitten ONCE")
    a = ap.parse_args(argv)
    lid = a.listing_id.strip()
    if lid and not re.fullmatch(r"[1-9][0-9]{0,14}", lid):
        raise SystemExit("DUR: --listing-id gecersiz")
    onay = os.environ.get(ONAY, "")
    # onay kapilari: token / istemci / istek YOK
    if a.mod == "taslak" and onay != "taslak":
        raise SystemExit(f"DUR: taslak icin ortamda {ONAY}=taslak yok; hicbir istek gonderilmedi")
    if a.mod == "yayin":
        if not os.environ.get(SERDAR_KAYIT, "").strip():
            raise SystemExit(f"DUR: yayin modu yalniz Serdar'in acik onayiyla ({SERDAR_KAYIT} bos); hicbir istek gonderilmedi")
        if not lid or onay != f"yayin:{lid}":
            raise SystemExit(f"DUR: yayin icin --listing-id ve {ONAY}=yayin:<listing_id> gerekli; hicbir istek gonderilmedi")
    S, kok = spec_yukle(a.spec)
    if a.mod == "yayin":
        serdar_kaydi_dogrula(lid, kok)
    K = kapilar(S, kok, a.mod)
    iz_h = iz_kontrol(kok, a.mod, lid or None)
    if a.onay_kontrol:
        if a.mod != "kuru" and (K["hata"] or iz_h):
            raise SystemExit(f"DUR-ON: {(K['hata'] + ([iz_h] if iz_h else []))[:5]} (kilit / token / istek yok)")
        log(f"onay kontrolu PASS ({a.mod})")
        return 0
    D = Durum(a.out, a.mod, S, a.spec)
    if iz_h:
        D.D["hata"].append(iz_h)
        if a.mod != "kuru":
            dur(D, f"DUR-ON: {iz_h} (token / istek yok)")
    D.D["uyari"] += K["uyari"]
    for x in K["uyari"]:
        log(f"::warning::{x}")
    if K["hata"] and a.mod != "kuru":
        D.D["hata"] += K["hata"]
        dur(D, f"DUR-ON: SPEC kapilari {K['hata'][:5]} (token / istek yok)")
    api = api or istemci()
    api.notu = S.get("artwork_notu") if S.get("artwork_notu") in NOTLAR else "poster"
    shop = os.environ["ETSY_SHOP_ID"]
    if a.mod == "kuru":
        api.mod = "kuru"
        return kuru(api, shop, S, K, D, lid or None)
    if a.mod == "taslak":
        return taslak(api, shop, S, K, D, lid or None)
    return yayin(api, shop, S, K, D, lid, kok)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit as e:
        if isinstance(e.code, str):
            print(f"::error::{e.code[:900]}", flush=True)
            raise SystemExit(1)
        raise
