#!/usr/bin/env python3
"""Galeri yeni altin: eski altin kartlari Etsy Open API v3 ile yeni altin kartlarla degistirir (Serdar 4 Ara: KARARLAR_20261204_203
"Ayni yontemle tum ilanlari derhal guncelle", _236 "her sey kodla"). Chrome yontemi kurallari aynen (KARARLAR_20261204_205 / _206).
Galeri (rank): 1 kapak, 2 Two Signs, 3 W03_KISISEL, 4 Digital/Print, 5 Step, 6 W06_GENEL, 7 W07_MB, 8 W08_DB, 9 W09_PW, 10 W10_WP,
11 W11_CI. Video ayri, degismez. Primary color (property 200) baglari: MB->W07, DB->W08, PW->W09, WP->W10, CI->W11.
Degisen kartlar: 7 kartli ilan W03 + W06-W11; 4 kartli (AQUARIUS_SAGITTARIUS, CAPRICORN_CAPRICORN, SAGITTARIUS_SCORPIO) W06-W09;
5 kartli SAGITTARIUS_SAGITTARIUS W03 + W06-W09. Baslik, fiyat, etiket, aciklama, varyasyon degerleri, kapak (rank 1) ve video
DEGISMEZ; updateListing / listing PATCH / envanter yazimi YOK (CLAUDE.md 7 Eyl: updateListing taslagi yayina alir).

Girdiler:
  --kaynak data/galeri_yeni_altin/galeri_api_kaynak.csv (cift, ilan_no, kart, rank, drive_yol, sha256, kaynak): W06-W09
      ESLEME_46270077860 (sha256 dolu), W03 / W10 / W11 DURUM_46243503818 PASS (+ SAGITTARIUS_SAGITTARIUS W03 46243032662_1);
      sha256 bos satirin sha'si kuru kosuda olculur ve PLAN'a donar (yazim plan sha'si ile karsilastirir).
  --dosya-dir: Drive dosyalari drive_yol ile ayni goreli yolda (rclone copy gdrive: --files-from).
  --yedek-dir: 29 Kas canli galeri yedegi TEMP/POSTER_GALERI_V11_YEDEK/20261129_070727/<ilan>_<CIFT>/GALERI.json. BEKLENEN ESKI DURUM
      = bu yedekle TAM esitlik (11 gorsel kimligi rank sirasiyla + 5 renk bagi). Farkliysa ilana dokunulmaz (HATA).
      Olcum 4 Ara (galeri-v11-yedek-oku 47401496269, damga 20261204_184828): dokunulmamis SAGITTARIUS_SAGITTARIUS = yedek (11 + 5 ayni).
  --ilanlar virgullu listing_id (girdi listesi, sira korunur); --tek <listing_id> tek ilan kipi (listede olmali).
Modlar:
  --kuru: ETSY SALT OKUMA (yd_envanter_oku.salt_okur: GET disi DUR). Ilan basina: kota kapisi, okuma (ilan, kararli galeri, baglar,
      video), beklenen eski durum kapisi, dosya kapisi (var, JPEG 3000x2250, sha256 = kaynak (doluysa), kartlar birbirinden farkli:
      cift MSE >= FARK), eski canli gorsel CDN'den indirilir ve yeni dosyayla MSE olculur (bilgi; eski ~ yeni ise HATA: zaten yeni).
      HAZIR ilanlar PLAN_GALERI_API.json'a; plan_damga = <kosu>_<sha256(plan girdileri) ilk 12>.
  yazim (--confirm GALERI_API + --plan + --plan-damga): ilan basina sira (her adim geri okunur):
      1. ONCE kaydi (11 kimlik rank sirasiyla, alt metin, baglar, video) yerel + Drive (--kayit-uzak); canli = plan kapisi.
      2. yeni kartlar rank = (en buyuk rank + 1) ile sona yuklenir (8 Kas olcumu: sona ekleme; overwrite YOK), alt metin = degisen eski
         gorselin alt metni; cift yukleme yok (eski78 yukle_guvenli). Galeri geri okunur: ilk 11 ONCE ile ayni, yeniler var.
      3. icerik dogrulama: yuklenen her gorselin url_fullxfull'u CDN'den indirilir, ilanin yerel yeni kartlariyla MSE (400x300 RGB):
         en iyi = hedef kart, en iyi MSE <= ESIK_MSE (20), ikinci en iyi >= KAT (5) x en iyi ve ikinci - en iyi >= FARK (40),
         eslesme birebir (kartlar birbirinden farkli).
      4. renk baglari TEK variation-images POST'u (belge: "overwrites all existing variation images"): degisen kartin rengi yeni
         kimlige, digerleri aynen; kararli geri okuma = hedef.
      5. eski kartlar silinir (yalniz ONCE'deki degisen rank kimlikleri; bagli gorsel silinmez: baglar 4'te tasindi).
      6. sira: hedef 11'li liste (degisen rank -> yeni kimlik). Oturmamissa rank 1..11 icin listing_image_id + rank + alt_text POST'u
         (eski78 sira adimi; en fazla 2 gecis). Rank yazimi renk baglarini silebilir (19 Eyl olcumu): baglar EN SONDA yeniden
         okunur, hedef degilse yeniden yazilir.
      7. son dogrulama harfi harfine: 11 kimlik rank sirasiyla = hedef, rank 1..11, alt metinler = hedef, baglar = hedef (5),
         video kimlikleri = ONCE, state active. SONRA kaydi (11 kimlik + url) yerel + Drive.
      ZATEN: canli yedekten farkli ama degismeyen rank'lar yedek kimligi, degisen rank'lar icerikce hedef yeni kart, baglar dogru
      (Chrome ile ya da onceki kosuda bitmis ilan): dokunulmaz, HATA sayilmaz (yarida kalan kosu ayni listeyle surdurulur).
      Herhangi bir adim tutmazsa GERI ALMA: silinen eski kartlar listing_image_id ile yeniden baglanir (belge: "You can assign a
      previously deleted image ... using the deleted image's image ID"), baglar ONCE'ye, bu kosunun yukledigi kimlikler silinir,
      sira ONCE'ye, baglar yeniden; ONCE ile birebir dogrulanir -> HATA, sonraki ilana gecilir. Geri alma tutmazsa DUR (kosu durur,
      elle bakilmali). Ust uste ARDISIK_HATA_DUR (3) ilan HATA -> DUR (kalanlar KALAN).
Kota: ilan baslamadan kalan >= en kotu istek tahmini + KOTA_SINIRI (10); degilse KALAN, kosu durur (sonra kaldigi yerden).
Etsy kilidi is akisinda (kilit_bekle.py). Cikti --out: PLAN_GALERI_API.json (kuru), RAPOR.json, RAPOR.md, SONUC.csv,
ilanlar/<ilan>/ONCE.json, SONRA.json, ARA.json. Kayit Drive'a gider (acik depoya ilan disi veri girmez).
Kullanim: galeri_api.py --kaynak K.csv --yedek-dir Y --dosya-dir D --ilanlar 1,2 --out O --kuru
          galeri_api.py ... --confirm GALERI_API --plan PLAN.json --plan-damga <kosu>_<sha12> [--tek ID] [--azami-ilan N]"""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "etsy"))
import cl_galeri_degistir as G  # noqa: E402
import eski78_gorsel_yukle as Y  # noqa: E402
from etsy_common import KOTA_SINIRI  # noqa: E402  (Serdar 15 ve 24 Eki: 10; degistirilmez)

ONAY = "GALERI_API"
PLAN_AD = "PLAN_GALERI_API.json"
RENK_PID = 200
N = 11
KART_RANK = {"W03_KISISEL": 3, "W06_GENEL": 6, "W07_MB": 7, "W08_DB": 8, "W09_PW": 9, "W10_WP": 10, "W11_CI": 11}
RENK_RANK = {"Midnight Blue": 7, "Deep Black": 8, "Pure White": 9, "Warm Parchment": 10, "Champagne Ivory": 11}
SET7 = ("W03_KISISEL", "W06_GENEL", "W07_MB", "W08_DB", "W09_PW", "W10_WP", "W11_CI")
SET4 = ("W06_GENEL", "W07_MB", "W08_DB", "W09_PW")
SET5 = ("W03_KISISEL",) + SET4
ISTISNA = {"AQUARIUS_SAGITTARIUS": SET4, "CAPRICORN_CAPRICORN": SET4, "SAGITTARIUS_SCORPIO": SET4, "SAGITTARIUS_SAGITTARIUS": SET5}
ESIK_MSE, KAT, FARK = 20.0, 5.0, 40.0      # icerik eslesmesi (gorev metni, Merkez Chrome eslestir.py esikleri)
OLCU = (400, 300)                          # MSE olcegi (3000x2250 -> 400x300, 4:3)
ARDISIK_HATA_DUR = 3
SIRA_GECIS = 2
CDN_TEKRAR, CDN_BEKLE = 6, 5               # yeni yuklenen gorselin CDN'de hazir olmasi (Etsy belge: asenkron isleme)
DRIVE_AD = re.compile(r"^OFIS/GALERI_YENI_ALTIN/(?P<c>[A-Z]+_[A-Z]+)/\d+_\d+/yeni/(?P=c)_(?P<k>W\d\d_[A-Z]+)_YENI_TUM_ALTIN\.jpg$")
CDN = Y.cdn_indir                          # test: sahte CDN


def log(m):
    print(m, flush=True)


def jdump(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256_b(b):
    return hashlib.sha256(b).hexdigest()


class Geri(Exception):
    """yazim sirasinda tutarsizlik: geri alma gerekir"""


class Dur(Exception):
    """kosu durur (geri alma tutmadi / kota)"""


# ---------------------------------------------------------------- girdi
def beklenen_set(cift):
    return ISTISNA.get(cift, SET7)


def kaynak_oku(yol):
    """-> {cift: {"ilan": id, "kart": {kart: satir}}}; bicim hatasi SystemExit (kosu baslamaz)."""
    K = {}
    for r in csv.DictReader(open(yol, encoding="utf-8")):
        c, k = r["cift"], r["kart"]
        m = DRIVE_AD.match(r["drive_yol"])
        if (k not in KART_RANK or str(KART_RANK[k]) != str(r["rank"]) or not re.fullmatch(r"\d{6,12}", r["ilan_no"])
                or not m or m.group("c") != c or m.group("k") != k or not re.fullmatch(r"([0-9a-f]{64})?", r.get("sha256") or "")):
            raise SystemExit(f"DUR: kaynak satiri bicimi: {c} {k} {r['drive_yol'][:90]}")
        d = K.setdefault(c, dict(ilan=r["ilan_no"], kart={}))
        if d["ilan"] != r["ilan_no"] or k in d["kart"]:
            raise SystemExit(f"DUR: kaynak {c}: ilan no farkli ya da {k} iki kez")
        d["kart"][k] = r
    return K


def kartlar_sirali(d):
    return sorted(d["kart"], key=lambda k: KART_RANK[k])


# ---------------------------------------------------------------- gorsel karsilastirma
def kucuk(b):
    import numpy as np
    from PIL import Image
    im = Image.open(io.BytesIO(b)).convert("RGB").resize(OLCU, Image.Resampling.BOX)
    return np.asarray(im, dtype="float32")


def mse(a, b):
    import numpy as np
    return float(np.mean((a - b) ** 2))


def yerel_fark(yerel):
    """kartlar birbirinden farkli: en kucuk cift MSE >= FARK. -> (en kucuk, cift)"""
    ks = sorted(yerel)
    en = (None, None)
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            m = mse(yerel[a], yerel[b])
            if en[0] is None or m < en[0]:
                en = (round(m, 2), (a, b))
    return en


def eslesme(yeni, yerel, hedef):
    """yeni: {image_id: dizi}; yerel: {kart: dizi}; hedef: {image_id: kart}. -> (sorun listesi, ayrinti)"""
    sorun, ayr, bulunan = [], {}, {}
    for iid, a in yeni.items():
        s = sorted((mse(a, v), k) for k, v in yerel.items())
        (m1, k1), (m2, _) = s[0], (s[1] if len(s) > 1 else (float("inf"), None))
        ayr[str(iid)] = dict(hedef=hedef[iid], en_iyi=k1, mse1=round(m1, 2), mse2=round(m2, 2))
        bulunan[iid] = k1
        if k1 != hedef[iid]:
            sorun.append(f"{iid}: en iyi eslesme {k1} (hedef {hedef[iid]}, MSE {m1:.1f})")
        elif m1 > ESIK_MSE:
            sorun.append(f"{iid} {k1}: MSE {m1:.1f} > {ESIK_MSE}")
        elif not (m2 >= KAT * m1 and m2 - m1 >= FARK):
            sorun.append(f"{iid} {k1}: ikinci en iyi {m2:.1f} ayirt etmiyor (>= {KAT} x {m1:.1f} ve fark >= {FARK} gerekir)")
    if sorted(bulunan.values()) != sorted(hedef.values()):
        sorun.append("eslesme birebir degil (iki gorsel ayni karta)")
    return sorun, ayr


def cdn_dizi(url):
    """yeni yuklenen gorsel CDN'de gecikmeli hazir olabilir: CDN_TEKRAR deneme."""
    son = ""
    for i in range(CDN_TEKRAR):
        if i:
            time.sleep(CDN_BEKLE)
        try:
            return kucuk(CDN(url))
        except Exception as e:   # noqa: BLE001
            son = str(e)[:120]
    raise Geri(f"CDN indirilemedi ({son})")


# ---------------------------------------------------------------- canli okuma ve imzalar
def oku(api, shop, lid):
    L = api.get(f"/listings/{lid}") or {}
    g = Y.stabil_galeri(api, lid)
    return dict(state=L.get("state"), galeri=g, baglar=G.var_img(api, shop, lid),
                video=sorted(int(v.get("video_id") or 0) for v in G.videolar(api, lid)))


def ids(g):
    return [x.get("listing_image_id") for x in g]


def g_imza(g):
    return [(x.get("rank"), x.get("listing_image_id")) for x in g]


def b_imza(b):
    return sorted((int(x.get("property_id") or 0), int(x.get("value_id") or 0), int(x.get("image_id") or 0)) for x in b or [])


def renk_adlari(yedek):
    return {int(x["value_id"]): x.get("value") for x in yedek.get("baglar") or []}


def eski_durum_sorun(c, yedek):
    """beklenen eski durum: state active, 11 gorsel rank 1..11, kimlikler = 29 Kas yedegi, baglar = yedek (5, property 200,
    renk -> RENK_RANK gorseli)."""
    s = []
    if c["state"] != "active":
        s.append(f"state {c['state']} (active degil)")
    g = c["galeri"]
    if len(g) != N or [x.get("rank") for x in g] != list(range(1, N + 1)):
        return s + [f"galeri {len(g)} gorsel / rank {[x.get('rank') for x in g]} (11 ve 1..11 beklenir)"]
    y = sorted(yedek.get("gorseller") or [], key=lambda x: x.get("rank") or 0)
    if g_imza(g) != [(x.get("rank"), x.get("listing_image_id")) for x in y]:
        fark = [r for (r, i), (_, j) in zip(g_imza(g), [(x.get("rank"), x.get("listing_image_id")) for x in y]) if i != j]
        s.append(f"canli galeri 29 Kas yedeginden farkli (rank {fark or 'sayi'}); eski kartlarda degil, dokunulmaz")
    if b_imza(c["baglar"]) != b_imza(yedek.get("baglar")):
        s.append("renk baglari 29 Kas yedeginden farkli")
    ad, rid = renk_adlari(yedek), {x.get("rank"): x.get("listing_image_id") for x in g}
    if len(c["baglar"]) != len(RENK_RANK) or any(int(x.get("property_id") or 0) != RENK_PID for x in c["baglar"]):
        s.append(f"renk bagi {len(c['baglar'])} kayit / property 200 disi (5 beklenir)")
    for x in c["baglar"]:
        n = ad.get(int(x.get("value_id") or 0))
        if n not in RENK_RANK or x.get("image_id") != rid.get(RENK_RANK[n]):
            s.append(f"bag {n or x.get('value_id')} rank {RENK_RANK.get(n)} gorseline degil")
    return s


def zaten_sorun(c, once_ids, kartlar, yerel, video=None):
    """ZATEN (yeni kartlar zaten yerinde; ilana dokunulmaz): state active, 11 gorsel rank 1..11, degismeyen rank'lar ONCE kimligi,
    degisen rank'lar ONCE'den farkli VE icerigi hedef yeni kart (eslesme esikleri), 5 bag RENK_RANK gorseline, video ayni (biliniyorsa).
    Alt metin aranmaz (Chrome yuklemesi alt metinsiz). -> sorun listesi (bos = ZATEN)"""
    g = c["galeri"]
    if c["state"] != "active" or len(g) != N or [x.get("rank") for x in g] != list(range(1, N + 1)):
        return ["state / gorsel sayisi / rank"]
    degisen = {KART_RANK[k]: k for k in kartlar}
    s = [f"rank {x['rank']}" for x in g if (x.get("listing_image_id") == once_ids[x["rank"] - 1]) == (x["rank"] in degisen)]
    if s:
        return ["kimlikler: " + ", ".join(s)]
    rid = {x.get("rank"): x for x in g}
    try:
        e, _ = eslesme({rid[r]["listing_image_id"]: cdn_dizi(rid[r].get("url_fullxfull")) for r in degisen}, yerel,
                       {rid[r]["listing_image_id"]: k for r, k in degisen.items()})
    except Geri as x:
        return [str(x)]
    if e:
        return e
    ad = {x.get("value"): x.get("image_id") for x in c["baglar"]}
    if len(c["baglar"]) != len(RENK_RANK) or any(ad.get(n) != rid[r]["listing_image_id"] for n, r in RENK_RANK.items()):
        return ["renk baglari hedef rank'larda degil"]
    if video is not None and c["video"] != sorted(video):
        return ["video farkli"]
    return []


# ---------------------------------------------------------------- istek tahmini
def istek_tahmini(k=7):
    """Kod yollarindan sayim, k = degisen kart (O = G.OKUMA_TEKRAR). Yazim istekleri en kotu 3 gonderim (5xx tekrari);
    yukleme (yukle_guvenli) 2 deneme x (2 gonderim + O okuma). GET 5xx / 429 kisa tekrarlari dahil degil (eski78 sozlesmesi)."""
    O = G.OKUMA_TEKRAR
    okuma = 1 + O + 1 + 1
    yukle = k * 2 * (2 + O) + 2 * O
    bag = 3 + O
    sil = k * 3 + O
    sira = O + SIRA_GECIS * (N * 3 + O)
    son_bag = O + 3 + O
    son = O + 1 + 1 + 1
    basari = okuma + yukle + bag + sil + sira + son_bag + son
    geri = O + 1 + k * 3 + 3 + O + k * 3 + O + SIRA_GECIS * (N * 3 + O) + O + 3 + O + O + 1 + 1
    return dict(kuru=okuma, yaz_en_az=okuma + k + 2 + 1 + 1 + k + 1 + 1 + 1 + 4, yaz_en_kotu=basari + geri, okuma_tekrar=O)


# ---------------------------------------------------------------- Drive kaydi
def drive_kayit(uzak, yerel_dir, ad):
    """ilan kaydini hemen Drive'a (kosu yarida olse de ONCE / ARA / SONRA kalir). Hata yazimi durdurmaz (sonda tum cikti kopyalanir)."""
    if not uzak:
        return
    try:
        p = subprocess.run(["rclone", "copy", str(yerel_dir), f"{uzak}/ilanlar/{ad}", "-q"], capture_output=True, text=True, timeout=120)
        if p.returncode != 0:
            log(f"    UYARI: Drive kaydi yazilamadi ({ad}): {p.stderr.strip()[:120]}")
    except Exception as e:   # noqa: BLE001
        log(f"    UYARI: Drive kaydi yazilamadi ({ad}): {str(e)[:120]}")


def yaz_json(yol, x):
    Path(yol).write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- yazim
def hedef_kur(gd, yuklenen):
    """-> (hedef kimlik listesi rank 1..11, hedef alt metinler, hedef baglar)"""
    once = {r: (i, a) for r, i, a in gd["once"]}
    rk = {KART_RANK[k]: yid for k, yid in yuklenen.items()}
    hid = [rk.get(r, once[r][0]) for r in range(1, N + 1)]
    halt = [Y.alt_norm(once[r][1]) for r in range(1, N + 1)]   # yeni kartin alt metni = degisen eski gorselinki
    rid = dict(zip(range(1, N + 1), hid))
    hb = [dict(property_id=p, value_id=v, image_id=rid[RENK_RANK[ad]]) for p, v, _, ad in gd["baglar"]]
    return hid, halt, hb


def bag_yaz(api, shop, lid, hb):
    api.post_json(f"/shops/{shop}/listings/{lid}/variation-images", {"variation_images": hb})
    return G.kararli(lambda: G.var_img(api, shop, lid), lambda v: b_imza(v) == b_imza(hb))


def sira_kur(api, shop, lid, hid, halt):
    """hedef sira oturmamissa rank 1..11 yeniden yazilir (en fazla SIRA_GECIS). -> sorun (bos = oturdu)"""
    def sorun(g):
        s = []
        if [x.get("rank") for x in g] != list(range(1, len(g) + 1)) or ids(g) != hid:
            s.append(f"sira {g_imza(g)} hedef {hid}")
        if [Y.alt_norm(x.get("alt_text")) for x in g] != halt:
            s.append("alt metinler hedeften farkli")
        return s
    g = Y.stabil_galeri(api, lid)   # tek kararli okuma: oturmamissa beklemeden yazilir (7 kartli ilanda W03 her zaman tasinir)
    if not sorun(g):
        return []
    for gecis in range(1, SIRA_GECIS + 1):
        for r in range(1, N + 1):
            api.post_file(f"/shops/{shop}/listings/{lid}/images", files=Y.sira_govde(hid[r - 1], r, halt[r - 1]))
        g = G.kararli(lambda: G.galeri(api, lid), lambda g: not sorun(g))
        if not sorun(g):
            log(f"    sira {gecis}. geciste oturdu")
            return []
        log(f"    sira gecis {gecis} oturmadi: {sorun(g)[:1]}")
    return sorun(g)


def geri_al(api, shop, lid, gd, yuklenen, silinen):
    """ONCE durumuna dondur. -> sorun listesi (bos = ONCE ile birebir)"""
    once = {r: (i, a) for r, i, a in gd["once"]}
    oid = [once[r][0] for r in range(1, N + 1)]
    oalt = [Y.alt_norm(once[r][1]) for r in range(1, N + 1)]
    ob = [dict(property_id=p, value_id=v, image_id=i) for p, v, i, _ in gd["baglar"]]
    rk = {i: r for r, (i, _) in once.items()}
    sorun = []
    for adim, f in (
        ("silinen eski kartlar yeniden baglanir", lambda: [api.post_file(f"/shops/{shop}/listings/{lid}/images",
                                                                         files=Y.sira_govde(i, rk[i], once[rk[i]][1]))
                                                          for i in silinen if i not in ids(G.galeri(api, lid))]),
        ("baglar ONCE'ye", lambda: bag_yaz(api, shop, lid, ob)),
        ("yeni kartlar silinir", lambda: [api.delete(f"/shops/{shop}/listings/{lid}/images/{i}", ok404=True)
                                          for i in yuklenen.values() if i in ids(G.galeri(api, lid))]),
        ("sira ONCE'ye", lambda: sorun.extend(sira_kur(api, shop, lid, oid, oalt))),
        ("baglar ONCE'ye (son)", lambda: bag_yaz(api, shop, lid, ob)),
    ):
        try:
            f()
        except Exception as e:   # noqa: BLE001 (SystemExit dahil degil: kota tabani asagida)
            sorun.append(f"geri alma {adim}: {str(e)[:160]}")
        except SystemExit as e:
            sorun.append(f"geri alma {adim}: {str(e.code)[:160]}")
    try:
        c = oku(api, shop, lid)
        if ids(c["galeri"]) != oid or [x.get("rank") for x in c["galeri"]] != list(range(1, N + 1)):
            sorun.append(f"geri alma sonrasi galeri ONCE degil ({g_imza(c['galeri'])})")
        if b_imza(c["baglar"]) != b_imza(ob):
            sorun.append("geri alma sonrasi baglar ONCE degil")
        if c["video"] != gd["video"]:
            sorun.append("geri alma sonrasi video farkli")
    except (Exception, SystemExit) as e:   # noqa: BLE001
        sorun.append(f"geri alma dogrulama okumasi: {str(getattr(e, 'code', None) or e)[:160]}")
    return sorun


def yaz_ilan(api, shop, lid, gd, dosya_dir, ilan_dir, uzak):
    """-> dict(sonuc PASS | HATA (geri alindi / yazim yok) | DUR (geri alma tutmadi), sorun, yeni)"""
    ad = f"{lid}_{gd['cift']}"
    yaz_json(ilan_dir / "ONCE.json", dict(gd, ts_utc=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())))
    drive_kayit(uzak, ilan_dir, ad)
    kartlar = gd["kartlar"]
    yuklenen, silinen, yazildi = {}, [], False
    ara = lambda adim: (yaz_json(ilan_dir / "ARA.json", dict(adim=adim, yuklenen=yuklenen, silinen=silinen)),   # noqa: E731
                        drive_kayit(uzak, ilan_dir, ad))
    try:
        # 1. canli = plan (ilan basina, yazimdan hemen once)
        c = oku(api, shop, lid)
        if [[x.get("rank"), x.get("listing_image_id"), Y.alt_norm(x.get("alt_text"))] for x in c["galeri"]] != gd["once"] \
                or b_imza(c["baglar"]) != b_imza([dict(property_id=p, value_id=v, image_id=i) for p, v, i, _ in gd["baglar"]]) \
                or c["video"] != gd["video"] or c["state"] != "active":
            return dict(sonuc="HATA", sorun=["canli durum kuru plandan farkli (canli != plan); yazim yok"], yeni={})
        once_ids = [i for _, i, _ in gd["once"]]
        alt0 = {r: a for r, _, a in gd["once"]}
        # 2. yukleme (sona)
        bilinen = set(once_ids)
        for k in kartlar:
            yol = Path(dosya_dir) / gd["dosyalar"][k]["drive_yol"]
            b = yol.read_bytes()
            if sha256_b(b) != gd["dosyalar"][k]["sha256"]:
                raise Geri(f"{k}: yerel dosya sha256 plandan farkli")
            yazildi = True
            yid, _ = Y.yukle_guvenli(api, shop, lid, yol, yol.name, alt0[KART_RANK[k]], bilinen, rank=N + len(yuklenen) + 1)
            yuklenen[k] = yid; bilinen.add(yid); ara(f"yukle {k}")
            log(f"    yuklendi {k} -> {yid}")
        g = G.kararli(lambda: G.galeri(api, lid), lambda g: set(ids(g)) == bilinen)
        g = Y.stabil_galeri(api, lid)
        if set(ids(g)) != bilinen or len(g) != N + len(kartlar):
            raise Geri(f"yukleme sonrasi galeri {len(g)} gorsel, kimlik kumesi beklenen degil")
        if ids(g)[:N] != once_ids:
            raise Geri("yukleme sonrasi ilk 11 gorsel ONCE sirasinda degil")
        # 3. icerik dogrulama
        url = {x.get("listing_image_id"): x.get("url_fullxfull") for x in g}
        yerel = {k: kucuk((Path(dosya_dir) / gd["dosyalar"][k]["drive_yol"]).read_bytes()) for k in kartlar}
        s, ayr = eslesme({yid: cdn_dizi(url[yid]) for yid in yuklenen.values()}, yerel, {yid: k for k, yid in yuklenen.items()})
        yaz_json(ilan_dir / "ESLESME.json", ayr)
        if s:
            raise Geri("icerik: " + "; ".join(s)[:300])
        # 4. renk baglari yeni kimliklere
        hid, halt, hb = hedef_kur(gd, yuklenen)
        v = bag_yaz(api, shop, lid, hb)
        if b_imza(v) != b_imza(hb):
            raise Geri(f"renk bagi geri okumasi hedef degil ({len(v)} kayit)")
        ara("bag")
        # 5. eski kartlar silinir (bagli degiller)
        for k in kartlar:   # baglar 4'te hedefle birebir dogrulandi: silinen eski kart bagli degil
            oid = once_ids[KART_RANK[k] - 1]
            try:
                api.delete(f"/shops/{shop}/listings/{lid}/images/{oid}")
            except SystemExit as e:
                if str(e.code).startswith("DUR: kota"):
                    raise
                raise Geri(f"silme reddi {k} ({oid}): {str(e.code)[:120]}")
            silinen.append(oid); ara(f"sil {k}")
        g = G.kararli(lambda: G.galeri(api, lid), lambda g: set(ids(g)) == set(hid))
        if set(ids(g)) != set(hid) or len(g) != N:
            raise Geri(f"silme sonrasi galeri {len(g)} gorsel, hedef kimlik kumesi degil")
        # 6. sira, sonra baglar yeniden
        s = sira_kur(api, shop, lid, hid, halt)
        if s:
            raise Geri("sira: " + "; ".join(s)[:300])
        v = G.var_img(api, shop, lid)
        if b_imza(v) != b_imza(hb):
            log("    sira sonrasi baglar hedef degil; yeniden yaziliyor")
            v = bag_yaz(api, shop, lid, hb)
            if b_imza(v) != b_imza(hb):
                raise Geri("son renk bagi yazimi tutmadi")
        # 7. son dogrulama
        c = oku(api, shop, lid)
        s = []
        if ids(c["galeri"]) != hid or [x.get("rank") for x in c["galeri"]] != list(range(1, N + 1)):
            s.append(f"son okuma sira {g_imza(c['galeri'])} != hedef {hid}")
        if [Y.alt_norm(x.get("alt_text")) for x in c["galeri"]] != halt:
            s.append("son okuma alt metinler hedeften farkli")
        if b_imza(c["baglar"]) != b_imza(hb):
            s.append("son okuma baglar hedef degil")
        if c["video"] != gd["video"]:
            s.append(f"son okuma video {c['video']} != ONCE {gd['video']}")
        if c["state"] != "active":
            s.append(f"son okuma state {c['state']}")
        if s:
            raise Geri("; ".join(s)[:300])
        yaz_json(ilan_dir / "SONRA.json", dict(galeri=[[x.get("rank"), x.get("listing_image_id"), x.get("url_fullxfull")]
                                                      for x in c["galeri"]], baglar=b_imza(c["baglar"]), video=c["video"],
                                              yuklenen=yuklenen, silinen=silinen, state=c["state"],
                                              ts_utc=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())))
        drive_kayit(uzak, ilan_dir, ad)
        return dict(sonuc="PASS", sorun=[], yeni=yuklenen)
    except (Geri, Y.Dur, SystemExit, Exception) as e:   # noqa: BLE001
        m = str(getattr(e, "code", None) or e)[:300]
        if m.startswith("DUR: kota") and not yuklenen and not silinen:
            return dict(sonuc="KALAN", sorun=[m + " (ilan degismedi)"], yeni={})
        if not yazildi and not yuklenen:
            return dict(sonuc="HATA", sorun=[m + " (yazim yok, ilan degismedi)"], yeni={})
        log(f"    HATA: {m[:200]} -> geri alma")
        gs = geri_al(api, shop, lid, gd, yuklenen, silinen)
        ara("geri alma " + ("TAMAM" if not gs else "TUTMADI"))
        if gs:
            return dict(sonuc="DUR", sorun=[m] + gs, yeni=yuklenen)
        return dict(sonuc="HATA", sorun=[m, "GERI ALINDI (ONCE ile birebir)"], yeni=yuklenen)


# ---------------------------------------------------------------- kuru (plan)
def plan_girdisi(lid, cift, c, kartlar, dosyalar):
    ad = renk_adlari_canli(c)
    return dict(ilan=lid, cift=cift, kartlar=list(kartlar), dosyalar=dosyalar,
                once=[[x.get("rank"), x.get("listing_image_id"), Y.alt_norm(x.get("alt_text"))] for x in c["galeri"]],
                baglar=sorted([int(x.get("property_id") or 0), int(x.get("value_id") or 0), int(x.get("image_id") or 0),
                               ad[int(x.get("value_id") or 0)]] for x in c["baglar"]),
                video=c["video"])


def renk_adlari_canli(c):
    return {int(x.get("value_id") or 0): x.get("value") for x in c["baglar"]}


def plan_sha(girdiler):
    return hashlib.sha256(jdump(girdiler).encode()).hexdigest()


def plan_yukle(yol, damga):
    p = json.loads(Path(yol).read_text(encoding="utf-8"))
    if not re.fullmatch(r"\d+_[0-9a-f]{12}", damga or ""):
        raise SystemExit("DUR: plan_damga bicimi <kuru_kosu>_<sha256 ilk 12>")
    if p.get("plan_damga") != damga or plan_sha(p.get("girdiler") or {})[:12] != damga.split("_", 1)[1]:
        raise SystemExit(f"DUR: {PLAN_AD} plan_damga / sha256 ile ayni degil; yazim yok")
    return p


def dosya_kapisi(d, dosya_dir):
    """-> (sorun, dosyalar {kart: {drive_yol, sha256}}, yerel dizi)"""
    from PIL import Image
    s, dos, yerel = [], {}, {}
    for k in kartlar_sirali(d):
        r = d["kart"][k]
        yol = Path(dosya_dir) / r["drive_yol"]
        if not yol.is_file():
            s.append(f"{k}: dosya yok ({r['drive_yol'][-60:]})"); continue
        b = yol.read_bytes(); h = sha256_b(b)
        if r.get("sha256") and r["sha256"] != h:
            s.append(f"{k}: sha256 kaynaktan farkli")
        try:
            im = Image.open(io.BytesIO(b))
            if im.format != "JPEG" or im.size != (3000, 2250):
                s.append(f"{k}: {im.format} {im.size} (JPEG 3000x2250 beklenir)")
        except Exception as e:   # noqa: BLE001
            s.append(f"{k}: acilmadi {str(e)[:60]}"); continue
        dos[k] = dict(drive_yol=r["drive_yol"], sha256=h)
        yerel[k] = kucuk(b)
    if len(yerel) >= 2:
        m, cift = yerel_fark(yerel)
        if m < FARK:
            s.append(f"yerel kartlar birbirine cok yakin: {cift} MSE {m} < {FARK}")
    return s, dos, yerel


# ---------------------------------------------------------------- kosu
def ilan_listesi(a, K):
    L = [x for x in (a.ilanlar or "").split(",") if x]
    if not L or len(set(L)) != len(L) or not all(re.fullmatch(r"\d{6,12}", x) for x in L):
        raise SystemExit("DUR: --ilanlar virgullu, tekrarsiz listing_id listesi olmali")
    if a.tek:
        if a.tek not in L:
            raise SystemExit("DUR: --tek ilani --ilanlar listesinde degil")
        L = [a.tek]
    ic = {d["ilan"]: c for c, d in K.items()}
    yok = [x for x in L if x not in ic]
    if yok:
        raise SystemExit(f"DUR: kaynakta olmayan ilan: {yok}")
    return [(x, ic[x]) for x in L]


def calistir(api, shop, a):
    out = Path(a.out); (out / "ilanlar").mkdir(parents=True, exist_ok=True)
    yazim = not a.kuru
    K = kaynak_oku(a.kaynak)
    kaynak_sha = sha256_b(Path(a.kaynak).read_bytes())
    L = ilan_listesi(a, K)
    plan = plan_yukle(a.plan, a.plan_damga) if yazim else None
    if yazim and plan.get("kaynak_sha256") != kaynak_sha:
        raise SystemExit("DUR: kaynak CSV kuru plandakinden farkli; yazim yok")
    satir, girdiler, dur, ardisik, baslayan = [], {}, None, 0, 0
    t0 = time.time()
    for n, (lid, cift) in enumerate(L, 1):
        d = K[cift]
        kartlar = kartlar_sirali(d)
        t = istek_tahmini(len(kartlar))
        s = dict(ilan=lid, cift=cift, durum="", neden=[], kart=len(kartlar), istek=None, yeni="")
        satir.append(s)
        c0 = api.calls
        ilan_dir = out / "ilanlar" / f"{lid}_{cift}"; ilan_dir.mkdir(parents=True, exist_ok=True)
        try:
            if dur:
                s.update(durum="KALAN", neden=[dur]); continue
            if yazim and a.azami_ilan and baslayan >= a.azami_ilan:
                s.update(durum="KALAN", neden=[f"parca siniri {a.azami_ilan} ilan"]); continue
            if tuple(kartlar) != beklenen_set(cift):
                s.update(durum="HATA", neden=[f"kart seti {kartlar} kurala uymuyor (beklenen {list(beklenen_set(cift))})"])
            else:
                yp = Path(a.yedek_dir) / f"{lid}_{cift}" / "GALERI.json"
                gerek = (t["yaz_en_kotu"] if yazim else t["kuru"]) + KOTA_SINIRI
                if not yp.is_file():
                    s.update(durum="HATA", neden=[f"29 Kas yedegi yok ({yp.parent.name}/GALERI.json)"])
                elif api.remaining is not None and int(api.remaining) < gerek:
                    dur = f"kota: kalan {api.remaining} < en kotu {gerek - KOTA_SINIRI} + {KOTA_SINIRI}; ilan baslamadi"
                    s.update(durum="KALAN", neden=[dur])
                else:
                    api.kota_kapisi(f"ilan {lid}")
                    yedek = json.loads(yp.read_text(encoding="utf-8"))
                    ds, dos, yerel = dosya_kapisi(d, a.dosya_dir)
                    c = oku(api, shop, lid)
                    es = eski_durum_sorun(c, yedek)
                    gd = (plan.get("girdiler") or {}).get(lid) if yazim else None
                    yid = [x.get("listing_image_id") for x in sorted(yedek.get("gorseller") or [], key=lambda x: x.get("rank") or 0)]
                    video = gd["video"] if gd else ([int(v.get("video_id") or 0) for v in yedek["videolar"]] if "videolar" in yedek else None)
                    z = zaten_sorun(c, yid, kartlar, yerel, video) if es and not ds and len(yid) == N else ["zaten degil"]
                    if not z:
                        s.update(durum="ZATEN", neden=["yeni kartlar zaten yerinde (icerik eslesti); dokunulmadi"])
                    elif ds or es:
                        s.update(durum="HATA", neden=es + ds)
                    elif not yazim:
                        # eski canli gorsel ~ yeni kart mi (zaten yeni?) + olcum (bilgi)
                        rid = {x.get("rank"): x for x in c["galeri"]}
                        olc, zaten = {}, []
                        for k in kartlar:
                            x = rid[KART_RANK[k]]
                            try:
                                m = round(mse(kucuk(CDN(x.get("url_fullxfull"))), yerel[k]), 2)
                            except Exception as e:   # noqa: BLE001
                                m = f"indirilemedi {str(e)[:60]}"
                            olc[k] = m
                            if isinstance(m, float) and m <= ESIK_MSE:
                                zaten.append(k)
                        yaz_json(ilan_dir / "ESKI_YENI_MSE.json", dict(mse=olc, yerel_en_yakin=yerel_fark(yerel)))
                        if zaten:
                            s.update(durum="HATA", neden=[f"canli eski gorsel yeni kartla ayni gorunuyor (MSE <= {ESIK_MSE}): {zaten}"])
                        else:
                            girdiler[lid] = plan_girdisi(lid, cift, c, kartlar, dos)
                            yaz_json(ilan_dir / "ONCE.json", girdiler[lid])
                            s.update(durum="PLAN", neden=[f"eski-yeni MSE {olc}"])
                    else:
                        if gd is None:
                            s.update(durum="HATA", neden=["ilan kuru planda yok; yazim yok"])
                        elif gd["dosyalar"] != dos or gd["kartlar"] != kartlar:
                            s.update(durum="HATA", neden=["dosya sha256 / kart seti kuru plandan farkli; yazim yok"])
                        else:
                            baslayan += 1
                            R = yaz_ilan(api, shop, lid, gd, a.dosya_dir, ilan_dir, a.kayit_uzak)
                            s.update(durum=R["sonuc"], neden=R["sorun"], yeni=" ".join(f"{k}={v}" for k, v in R["yeni"].items()))
                            if R["sonuc"] == "DUR":
                                dur = f"ilan {lid} geri alma tutmadi; kosu durdu (elle bakilmali)"
                            elif R["sonuc"] == "KALAN":
                                dur = f"ilan {lid} kota; kosu durdu"
        except (Y.Dur, SystemExit, Exception) as e:   # noqa: BLE001 okuma hatasi / kota tabani (yazim oncesi)
            m = str(getattr(e, "code", None) or e)[:300]
            if m.startswith("DUR: kota"):
                s.update(durum="KALAN", neden=[m]); dur = f"ilan {lid} kota; kosu durdu"
            else:
                s.update(durum="HATA", neden=[m])
        finally:
            if s["istek"] is None:
                s["istek"] = api.calls - c0
            if s["durum"] == "HATA":
                ardisik += 1
                if yazim and ardisik >= ARDISIK_HATA_DUR and not dur:   # kuru: tum liste olculur (yazim yok)
                    dur = f"ust uste {ardisik} ilan HATA; kosu durdu"
            elif s["durum"] in ("PASS", "PLAN", "ZATEN"):
                ardisik = 0
            yaz_json(ilan_dir / "SONUC.json", s)
            e = time.time() - t0
            log(f"{lid} {cift} {s['durum']} | istek {s['istek']}" + (f" | {s['neden'][0][:160]}" if s["neden"] else "")
                + f" | kota {api.remaining}")
            log(f"ETA: {n}/{len(L)} ilan | gecen {e / 60:.1f} dk | kalan {e / n * (len(L) - n) / 60:.1f} dk | %{100 * n // len(L)}")
    return satir, girdiler, kaynak_sha


def rapor(satir, girdiler, kaynak_sha, a, api, out):
    say = {}
    for s in satir:
        say[s["durum"]] = say.get(s["durum"], 0) + 1
    R = dict(mod="kuru" if a.kuru else "yazim", kosu=a.kosu, sayilar=say, istek=api.calls, kalan_kota=api.remaining,
             istek_tahmini_7=istek_tahmini(7), esikler=dict(ESIK_MSE=ESIK_MSE, KAT=KAT, FARK=FARK, OLCU=OLCU), ilanlar=satir)
    if a.kuru:
        R["plan_damga"] = f"{a.kosu}_{plan_sha(girdiler)[:12]}"
        yaz_json(out / PLAN_AD, dict(plan_damga=R["plan_damga"], kosu=a.kosu, kaynak_sha256=kaynak_sha, girdiler=girdiler))
    yaz_json(out / "RAPOR.json", R)
    with open(out / "RAPOR.md", "w", encoding="utf-8") as f:
        f.write(f"# Galeri yeni altin API {R['mod']} ({a.kosu})\n\n" + " | ".join(f"{k} {v}" for k, v in sorted(say.items()))
                + f"\n\nistek {api.calls} | kalan kota {api.remaining}" + (f" | plan_damga {R['plan_damga']}" if a.kuru else "")
                + "\n\n## Ilanlar\n" + "".join(f"- {s['ilan']} {s['cift']} {s['durum']} kart {s['kart']} istek {s['istek']}"
                                                + (f" yeni {s['yeni']}" if s["yeni"] else "")
                                                + (f": {'; '.join(s['neden'])[:300]}" if s["neden"] else "") + "\n" for s in satir))
    with open(out / "SONUC.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ilan", "cift", "durum", "kart", "istek", "yeni", "neden"], extrasaction="ignore")
        w.writeheader()
        w.writerows(dict(s, neden="; ".join(s["neden"])[:400]) for s in satir)
    log(f"GALERI_API {R['mod']}: " + " ".join(f"{k}={v}" for k, v in sorted(say.items()))
        + f" | istek {api.calls} kalan kota {api.remaining}" + (f" | plan_damga {R['plan_damga']}" if a.kuru else ""))
    return R


def arg(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kaynak", default=str(KOK / "data" / "galeri_yeni_altin" / "galeri_api_kaynak.csv"))
    ap.add_argument("--yedek-dir", required=True); ap.add_argument("--dosya-dir", required=True)
    ap.add_argument("--ilanlar", required=True); ap.add_argument("--tek", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--kuru", action="store_true"); ap.add_argument("--confirm", default="")
    ap.add_argument("--plan", default=""); ap.add_argument("--plan-damga", default="")
    ap.add_argument("--azami-ilan", type=int, default=0, help="yazim: kosu basina en fazla N ilan (0 = sinirsiz)")
    ap.add_argument("--kayit-uzak", default="", help="ilan kaydi her adimda bu Drive yoluna (rclone)")
    ap.add_argument("--kosu", default=os.environ.get("GITHUB_RUN_ID", "0"))
    a = ap.parse_args(argv)
    if not a.kuru and (a.confirm != ONAY or not a.plan or not a.plan_damga):
        raise SystemExit(f"DUR: yazim icin --confirm {ONAY} + --plan + --plan-damga (ya da --kuru)")
    if a.kuru and a.confirm:
        raise SystemExit("DUR: --kuru ile --confirm birlikte verilmez")
    return a


def sonlandir(api, shop, a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    satir, girdiler, ks = calistir(api, shop, a)
    rapor(satir, girdiler, ks, a, api, out)
    if not a.kuru:
        return 0 if satir and all(s["durum"] in ("PASS", "ZATEN") for s in satir) else 1
    return 0 if satir and all(s["durum"] in ("PLAN", "ZATEN") for s in satir) else 1


def main(argv=None):
    a = arg(argv)
    from etsy_common import Etsy, TokenStore, mask
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", ""); mask(k); mask(s)
    st = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if st.needs_refresh():
        st.refresh()
    api = Etsy(st); shop = os.environ["ETSY_SHOP_ID"]
    if a.kuru:   # kuru: yazma yontemleri kapali
        from yd_envanter_oku import salt_okur
        salt_okur(api)
    return sonlandir(api, shop, a)


if __name__ == "__main__":
    sys.exit(main())
