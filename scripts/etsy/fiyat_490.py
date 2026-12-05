#!/usr/bin/env python3
"""Fiyat 490: 78 poster ilaninda "Digital, No Names" Format seceneginin fiyati 4.99 -> 4.90 USD (Serdar 5 Ara 2026,
KARARLAR_20261205_16: "kisisellestirilemeyen tum ilan fiyatlari suan 4.99. 4.90 olacak."). Oteki seceneklerin fiyati, adedi, SKU'su,
gorunurlugu (is_enabled), ozellik degerleri, sirasi ve *_on_property listeleri DEGISMEZ. Aciklamada (EN) "4.99" geciyorsa ayni
akista yalniz "4.99" -> "4.90" (baska karakter degismez); baslik / etiket / RU ceviride gecerse ilan HATA (yazilmaz, raporlanir).

Ilan listesi: data/pod/pod78_ids.csv (78 poster ilani; hat_envanter_oku / dijital_fiyat_390 ile ayni kaynak); --ilanlar bu listenin alt
kumesi olmali. Secenek: Format ozelligi (property_name "Format") degeri --secenek ile TAM esit (harf, bosluk, virgul); ilanin Format
degerleri arasinda tam olarak bir kez bulunmali, buyuk/kucuk harf ve bosluk/virgul farkiyla benzer ikinci bir deger olmamali.
Hedef urunler = Format degeri secenek olan urunlerin hepsi (renk x boy); her birinde tek teklif, fiyat 4.99 USD (amount 499 / divisor
100). Format property_id price_on_property icinde olmali (fiyat Format'a gore degisebilmeli). Tutmazsa ilan HATA (dokunulmaz).
Para birimi: GET /shops/{shop} currency_code USD olmali (ornament_kargo.py:198 deseni) ve her hedef teklifte currency_code USD.

Okuma uclari (hepsi depoda olculmus): GET /shops/{shop}; GET /listings/{id}; GET /listings/{id}/inventory?max_variations_supported=3
(dijital_fiyat_390.py:30, 24 Eki 78 ilan yazimi; parametresiz PUT 409, REFERANS_ILAN_CL.md:49); GET /shops/{shop}/listings/{id}/
variation-images (dijital_fiyat_390: 30 PUT sonrasi baglar ayni, Drive DIJITAL_390_YAZ.json); GET /listings/{id}/translations/ru
(ok404; etsy_common._canli_ceviri); GET /listings/{id}/personalization (ok404; hat_envanter_oku.py:128, 4 Ara 78 ilan olcumu; soru metni,
talimat ve secenek etiketlerinde 4.99 sayimi, Merkez 5 Ara). Yazim uclari: PUT /listings/{id}/inventory?max_variations_supported=3 (updateListingInventory,
JSON govde; dijital_fiyat_390 ile ayni govde kurali) ve yalniz aciklamada 4.99 varsa PATCH /shops/{shop}/listings/{id} {description}.
Tum istekler ortak istemciden (etsy_common.Etsy._call: metin yasak kapisi, RU kapisi, AI beyan kapisi, kota sert tabani 10).
updateListing TASLAGI yayina alir (CLAUDE.md 7 Eyl): state active olmayan ilan HATA, yazilmaz.

Kanonik envanter = GET inventory yaniti, product_id / offering_id anahtarlari cikarilmis (PUT urunleri yeniden kurar, kimlikler degisir;
baska her alan dahil, sira dahil). Plan ve BITTI esitligi value_ids DAHIL; yazim sonrasi dogrulama value_ids HARIC (Etsy PUT'ta
value_id yenileyebilir: print_fiyat_v2.py:73, kupa_zam_1114.py:73, pod_inventory_update.py:262 "4 renk bagsiz kaldi"):
kanonik(sonra) == kanonik(once) + yalniz hedef tekliflerin price.amount'u 490. Renk baglari ADA gore (ozellik, deger adi, image_id;
dijital_fiyat_390.renk_haritasi deseni); PUT sonrasi farkliysa ayni adlarla yeni value_id'lere TEK variation-images POST'u ile geri yazilir
(kupa_zam_1114.py:292 / dijital_fiyat_390 deseni) ve yeniden okunur; tutmazsa FAIL. Ilan ozeti (state, baslik, aciklama sha256'si
(HTML varligi cozulmus, \r\n -> \n; etsy_common.html_coz B6), etiketler, kisisellestirme alanlari), RU ceviri ve kisisellestirme
sorulari ayni. Urun sayisi URUN_N (210 = 4 Ara hat_envanter_oku olcumu: 78 ilan 16380 satir) olmali (kesik okuma PUT'ta urun siler).
Aciklama degisecekse yeni metinde AI beyani (etsy_common.beyan_var) kuruda ve yazim oncesi aranir (yoksa HATA; PUT'tan sonra PATCH
reddi olmasin).

Modlar:
  --kuru: ETSY SALT OKUMA (yd_envanter_oku.salt_okur: GET disi istek DUR). Ilan basina kota kapisi + 4 GET (+ kosu basinda 1 magaza GET).
      Kapilar -> HAZIR / HATA / ZATEN. Ilan basina KURU_ONCE.json (tam okuma, Drive'da yedek). PLAN_FIYAT_490.json + plan_damga
      (<kosu>_<sha256(girdiler) ilk 12>). Aciklama / metin "4.99" sayimi RAPOR'da.
  yazim (--confirm FIYAT_490 --plan PLAN --plan-damga D): ilan basina (ilk FAIL / HATA'da kosu DUR, kalanlar KALAN; kuru planda
      HAZIR olmayan ilan okunmaz, yazilmaz: ATLANDI, kosu surer, cikis 1):
      0. sure (kilit anindan --t0, ILAN_DK > --azami-dk ise baslamaz) ve kota (kalan >= ISTEK_YAZ + KOTA_SINIRI; ilk okumadan sonra yine).
      1. YARIM kaydi varsa HATA (onceki kosu bu ilanda yazim yapip bitiremedi; elle bakilip silinir). BITTI kaydi varsa canli kanonik
         envanter + ozet BITTI'deki "sonra" ile birebir ise ZATEN, degilse HATA.
      2. canli okuma = plan (kanonik envanter sha256, ozet, aciklama sha256, renk baglari, RU sha256, hedef urun dizinleri); tek fark HATA.
      3. ONCE.json (yazim oncesi tam envanter yedegi) yerel + Drive (--kayit-uzak); Drive'a yazilamazsa yazim yok (HATA).
      4. YARIM/<ilan>.json yerel (yazimdan ONCE; PASS'te silinir, aksi halde is akisi Drive FIYAT_490/YARIM'a koyar).
      5. PUT govde = canli envanterin birebir kopyasi, yalniz hedef tekliflerin price'i YENI. 6. geri okuma (en fazla OKUMA_TEKRAR):
         kanonik envanter = beklenen, baglar / ozet / RU ayni. 7. aciklama degisecekse PATCH {description} + geri okuma (aciklama = plandaki
         yeni metin, baska her sey ayni). 8. PASS: BITTI/<ilan>.json (sonra sha256'lari), SONRA.json, YARIM silinir.
      Birden fazla ilanli yazim --pilot-rapor ister: ayni plan_damga ile tek ilanlik PASS yazim kosusunun RAPOR.json'u; --pilot-onay =
      pilot kosusunun numarasi (Serdar PILOT onayi; CLAUDE.md toplu yazim madde 2, galeri_api.py:828 deseni).
Kesinti (SIGTERM / SIGINT; BaseException, galeri_api.py:143 deseni, `except Exception` yutmaz): ilan FAIL (yazim basladiysa YARIM kalir)
ya da HATA, kalanlar KALAN, RAPOR yazilir. Token yenilemesi korumali bolum: sinyal bolum bitince islenir (galeri_api.korumali deseni;
yeni refresh token dosyaya yazilmadan kesilmesin).
Cikti --out: PLAN_FIYAT_490.json (kuru), RAPOR.json, RAPOR.md, ilanlar/<ilan>/(KURU_ONCE|ONCE|SONRA|PUT).json, BITTI/, YARIM/.
Kullanim: fiyat_490.py --out O --kuru [--ilanlar 1,2] [--secenek "Digital, No Names"]
          fiyat_490.py --out O --confirm FIYAT_490 --plan P.json --plan-damga <kosu>_<sha12> (--tek ID | --pilot-rapor R --pilot-onay K)
          [--durum-dir D] [--kayit-uzak gdrive:...] [--t0 EPOCH --azami-dk DK] [--kosu ID]
Cikis: 0 = kuru: tum ilanlar HAZIR / ZATEN; yazim: tum ilanlar PASS / ZATEN. 1 = diger."""
import argparse
import copy
import csv
import hashlib
import html
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "etsy"))
from etsy_common import KOTA_SINIRI, beyan_var  # noqa: E402  (KOTA_SINIRI: Serdar 15 ve 24 Eki: 10; degistirilmez)

ONAY = "FIYAT_490"
PLAN_AD = "PLAN_FIYAT_490.json"
FORMAT_AD = "Format"
SECENEK = "Digital, No Names"          # Etsy'deki ad AYNEN (siparis-yardimci.yml:25)
ESKI, YENI = 4.99, 4.90                 # KARARLAR_20261205_16
PARA = "USD"
BOLEN = 100
INV_YOL = "/listings/{lid}/inventory?max_variations_supported=3"
IDS_YOL = KOK / "data" / "pod" / "pod78_ids.csv"
IDS_N = 78
URUN_N = 210                            # ilan basina urun: 4 Ara hat_envanter_oku (Drive HAT_TAMAMLAMA_20261204 ENVANTER_OZET: 16380 / 78)
UCUCU = ("product_id", "offering_id")   # PUT sonrasi Etsy yeniden atar
ON_PROP = ("price_on_property", "quantity_on_property", "sku_on_property", "readiness_state_on_property")
OKUMA_TEKRAR, OKUMA_BEKLE = 3, 5
ISTEK_KURU = 5                          # listing + inventory + variation-images + RU + personalization
ISTEK_YAZ = 53                          # 5 okuma + PUT + 3x5 dogrulama + bag POST + 3x5 + PATCH + 3x5 (PUT hatasi yolu 11)
ILAN_DK, ILAN_DK_KURU = 4, 1            # en kotu ilan suresi (dk): ~53 istek x ~1 sn + 3 x 2 x 5 sn bekleme
FIYAT_NOKTA = re.compile(r"(?<![0-9.,])4\.99(?![0-9])")
FIYAT_VIRGUL = re.compile(r"(?<![0-9.,])4,99(?![0-9])")


def log(m):
    try:
        print(m, flush=True)
    except OSError:
        pass


def jdump(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha(x):
    return hashlib.sha256((x if isinstance(x, str) else jdump(x)).encode("utf-8")).hexdigest()


def yaz_json(yol, x):
    Path(yol).parent.mkdir(parents=True, exist_ok=True)
    Path(yol).write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf-8")


def simdi():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())


# ---------------------------------------------------------------- saf kurallar
def kanon(x, vid=True):
    """product_id / offering_id disinda her alan, sira korunur. vid=False: value_ids de cikarilir (yazim sonrasi dogrulama)."""
    if isinstance(x, dict):
        return {k: kanon(v, vid) for k, v in x.items() if k not in UCUCU and (vid or k != "value_ids")}
    if isinstance(x, list):
        return [kanon(v, vid) for v in x]
    return x


def _norm(s):
    return re.sub(r"[\s,]+", " ", str(s)).strip().casefold()


def secim(inv, secenek):
    """-> (hedef dizinleri, format property_id, hatalar). Hedef = Format degeri secenek'e TAM esit urunler."""
    h, urunler = [], inv.get("products") or []
    if not urunler:
        return [], None, ["envanter bos"]
    pids, degerler, hedef, vids = set(), set(), [], set()
    for i, p in enumerate(urunler):
        fv = [pv for pv in p.get("property_values") or [] if pv.get("property_name") == FORMAT_AD]
        if len(fv) != 1 or len(fv[0].get("values") or []) != 1:
            h.append(f"urun {i}: tek Format degeri yok")
            continue
        pids.add(fv[0].get("property_id"))
        v = fv[0]["values"][0]
        degerler.add(v)
        if v == secenek:
            hedef.append(i)
            vids.add(tuple(fv[0].get("value_ids") or []))
    if len(pids) != 1:
        h.append(f"Format property_id tek degil: {sorted(map(str, pids))}")
    pid = next(iter(pids)) if len(pids) == 1 else None
    benzer = sorted(v for v in degerler if _norm(v) == _norm(secenek))
    if secenek not in degerler:
        h.append(f"'{secenek}' Format degeri bulunamadi (degerler: {sorted(degerler)})")
    elif len(benzer) > 1:
        h.append(f"'{secenek}' ile benzer birden cok Format degeri: {benzer}")
    if hedef and len(vids) != 1:
        h.append(f"hedef Format degerinin value_ids'i tek degil: {sorted(vids)}")
    if pid is not None and pid not in (inv.get("price_on_property") or []):
        h.append(f"Format ({pid}) price_on_property icinde degil: {inv.get('price_on_property')} (fiyat Format'a gore degismiyor)")
    for i in hedef:
        offs = urunler[i].get("offerings") or []
        if len(offs) != 1:
            h.append(f"urun {i}: teklif sayisi {len(offs)} (1 bekleniyordu)")
            continue
        pr = offs[0].get("price") or {}
        if not isinstance(pr, dict) or pr.get("divisor") != BOLEN or (pr.get("currency_code") or "") != PARA:
            h.append(f"urun {i}: fiyat bicimi beklenmeyen {pr}")
        elif pr.get("amount") != round(ESKI * BOLEN):
            h.append(f"urun {i}: fiyat {pr.get('amount')}/{pr.get('divisor')} ({ESKI} degil)")
    return hedef, pid, h


def beklenen(inv0, hedef):
    """kanonik(once) + yalniz hedef tekliflerin price.amount'u YENI."""
    e = copy.deepcopy(kanon(inv0, vid=False))
    for i in hedef:
        pr = e["products"][i]["offerings"][0]["price"]
        pr["amount"] = round(YENI * pr["divisor"])
    return e


def para(p):
    return round(float(p.get("amount") or 0) / float(p.get("divisor") or BOLEN), 2) if isinstance(p, dict) else round(float(p or 0), 2)


def govde(inv, hedef):
    """updateListingInventory govdesi: canli envanterin birebir kopyasi (dijital_fiyat_390.govde kurali), yalniz hedef fiyati YENI."""
    hset, urunler = set(hedef), []
    for i, pr in enumerate(inv.get("products") or []):
        pvs = []
        for pv in pr.get("property_values") or []:
            d = {"property_id": pv.get("property_id"), "values": list(pv.get("values") or [])}
            if pv.get("property_name"):
                d["property_name"] = pv["property_name"]
            if pv.get("scale_id"):
                d["scale_id"] = pv["scale_id"]
            if pv.get("value_ids"):
                d["value_ids"] = list(pv["value_ids"])
            pvs.append(d)
        offs = []
        for o in pr.get("offerings") or []:
            off = {"price": YENI if i in hset else para(o.get("price")), "quantity": o.get("quantity"),
                   "is_enabled": bool(o.get("is_enabled"))}
            if o.get("readiness_state_id"):
                off["readiness_state_id"] = o["readiness_state_id"]
            offs.append(off)
        urunler.append({"sku": pr.get("sku") or "", "property_values": pvs, "offerings": offs})
    body = {"products": urunler}
    for k in ON_PROP:
        if inv.get(k):
            body[k] = list(inv[k])
    return body


def fark(a, b, yol="", n=8):
    """ilk n farkin yolu (rapor)."""
    out = []
    if type(a) is not type(b):
        return [f"{yol or '/'}: {str(a)[:60]} != {str(b)[:60]}"]
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if len(out) >= n:
                break
            if k not in a or k not in b:
                out.append(f"{yol}/{k}: {'yok' if k not in a else 'var'} != {'yok' if k not in b else 'var'}")
            else:
                out += fark(a[k], b[k], f"{yol}/{k}", n - len(out))
    elif isinstance(a, list):
        if len(a) != len(b):
            return [f"{yol}: uzunluk {len(a)} != {len(b)}"]
        for i, (x, y) in enumerate(zip(a, b)):
            if len(out) >= n:
                break
            out += fark(x, y, f"{yol}[{i}]", n - len(out))
    elif a != b:
        out.append(f"{yol}: {str(a)[:60]} != {str(b)[:60]}")
    return out[:n]


def metin_say(s):
    s = str(s or "")
    return {"nokta": len(FIYAT_NOKTA.findall(s)), "virgul": len(FIYAT_VIRGUL.findall(s)), "ham": s.count("4.99") + s.count("4,99")}


def ilan_ozet(L):
    """yazimin degistirmemesi gereken ilan alanlari (aciklama ayrica sha256 ile)."""
    return {"state": L.get("state"), "title": L.get("title"), "tags": list(L.get("tags") or []),
            "description_sha": sha(ac_norm(L.get("description"))),
            **{k: L.get(k) for k in ("is_personalizable", "personalization_is_required", "personalization_char_count_max",
                                     "personalization_instructions")}}


def ac_norm(s):
    """aciklama karsilastirmasi: HTML varligi cozulmus (etsy_common.html_coz gonderirken cozer, GET kacisli dondurebilir), \r\n -> \n."""
    return html.unescape(str(s or "")).replace("\r\n", "\n")


def baglar(rows):
    return sorted([int(r.get("property_id") or 0), int(r.get("value_id") or 0), int(r.get("image_id") or 0)] for r in rows or [])


def deger_adlari(inv):
    """(property_id, value_id) -> deger adi."""
    ad = {}
    for p in inv.get("products") or []:
        for pv in p.get("property_values") or []:
            for v, i in zip(pv.get("values") or [], pv.get("value_ids") or []):
                ad[(int(pv.get("property_id") or 0), int(i))] = v
    return ad


def baglar_ad(inv, rows):
    """renk baglari ADA gore: [property_id, deger adi, image_id] (value_id PUT'ta yenilenebilir)."""
    ad = deger_adlari(inv)
    return sorted([int(r.get("property_id") or 0), ad.get((int(r.get("property_id") or 0), int(r.get("value_id") or 0)),
                                                         f"?{r.get('value_id')}"), int(r.get("image_id") or 0)] for r in rows or [])


def sorular(pers):
    return [dict(q=q.get("question_text"), t=q.get("instructions"), s=[o.get("label") for o in (q.get("options") or [])])
            for q in ((pers or {}).get("personalization_questions") or [])]


def metin_kapisi(L, ru, pers=None):
    """-> (yeni aciklama ya da None, sayim, hatalar). Yalniz EN aciklamada "4.99" -> "4.90"; baska alanda fiyat metni HATA."""
    d = str(L.get("description") or "")
    say = {"aciklama": metin_say(d), "baslik": metin_say(L.get("title")), "etiket": metin_say(" | ".join(L.get("tags") or [])),
           "kisisel_talimat": metin_say(L.get("personalization_instructions")),
           "ru_aciklama": metin_say((ru or {}).get("description")), "ru_baslik": metin_say((ru or {}).get("title")),
           "ru_etiket": metin_say(" | ".join((ru or {}).get("tags") or [])),
           "kisisel_soru": metin_say(" | ".join(str(x) for q in sorular(pers) for x in (q["q"], q["t"], *q["s"]) if x))}
    h = []
    for alan, s in say.items():
        if alan != "aciklama" and (s["nokta"] or s["virgul"]):
            h.append(f"{alan}: fiyat metni {s} (yalniz EN aciklama yazilir; Merkez karari gerekir)")
    if say["aciklama"]["virgul"]:
        h.append(f"aciklama: '4,99' bicimi {say['aciklama']['virgul']} kez (belirsiz; Merkez karari gerekir)")
    yeni = FIYAT_NOKTA.sub("4.90", d) if say["aciklama"]["nokta"] else None
    if yeni is not None and (len(yeni) != len(d) or sum(a != b for a, b in zip(d, yeni)) != say["aciklama"]["nokta"]):
        h.append("aciklama degisimi yalniz '9' -> '0' karakteri olmali")   # 4.99 -> 4.90: yer basina tek karakter
    if yeni is not None and not beyan_var(yeni, "en"):
        h.append("aciklamada AI beyani yok: PATCH ortak istemcide reddedilir (etsy_common.ai_beyan_kapisi); Merkez karari gerekir")
    return yeni, say, h


# ---------------------------------------------------------------- Etsy okuma
def oku(api, shop, lid):
    return {"listing": api.get(f"/listings/{lid}") or {},
            "inventory": api.get(INV_YOL.format(lid=lid)) or {},
            "vimg": (api.get(f"/shops/{shop}/listings/{lid}/variation-images", ok404=True) or {}).get("results") or [],
            "ru": api.get(f"/listings/{lid}/translations/ru", ok404=True),
            "pers": api.get(f"/listings/{lid}/personalization", ok404=True)}


def imza(c):
    """canli okumanin plan / BITTI karsilastirma imzasi."""
    return {"inv_sha": sha(kanon(c["inventory"])), "ozet_sha": sha(ilan_ozet(c["listing"])), "baglar": baglar(c["vimg"]),
            "baglar_ad": baglar_ad(c["inventory"], c["vimg"]),
            "ru_sha": sha((c["ru"] or {}).get("description") or "") if c["ru"] else None,
            "ru_ozet_sha": sha({k: (c["ru"] or {}).get(k) for k in ("title", "description", "tags")}) if c["ru"] else None,
            "pers_sha": sha(sorular(c.get("pers")))}


def ilan_degerlendir(c, secenek):
    """-> (kayit, hatalar); kayit plana girer."""
    L, inv = c["listing"], c["inventory"]
    hedef, pid, h = secim(inv, secenek)
    if L.get("state") != "active":
        h.append(f"state {L.get('state')} (active degil; updateListing taslagi yayina alir, yazilmaz)")
    yeni_ac, say, mh = metin_kapisi(L, c["ru"], c.get("pers"))
    h += mh
    urun_n = len(inv.get("products") or [])
    if urun_n != URUN_N:
        h.append(f"urun sayisi {urun_n} ({URUN_N} bekleniyordu; kesik okuma ya da farkli yapi, PUT urun silebilir)")
    hset = set(hedef)
    diger = sorted({i for i, p in enumerate(inv.get("products") or []) if i not in hset
                    for o in p.get("offerings") or [] if (o.get("price") or {}).get("amount") == round(ESKI * BOLEN)})
    k = dict(imza(c), hedef=hedef, hedef_n=len(hedef), urun_n=urun_n, format_pid=pid, diger_499_n=len(diger),
             aciklama_yeni_sha=sha(yeni_ac) if yeni_ac is not None else None, metin=say, state=L.get("state"))
    return k, h


# ---------------------------------------------------------------- plan / pilot
def plan_yukle(yol, damga):
    p = json.loads(Path(yol).read_text(encoding="utf-8"))
    if not re.fullmatch(r"\d+_[0-9a-f]{12}", damga or ""):
        raise SystemExit("DUR: plan_damga bicimi <kuru_kosu>_<sha256 ilk 12>")
    if p.get("plan_damga") != damga or sha(p.get("girdiler") or {})[:12] != damga.split("_", 1)[1] \
            or str(p.get("kosu")) != damga.split("_", 1)[0]:
        raise SystemExit(f"DUR: {PLAN_AD} plan_damga / sha256 ile ayni degil; yazim yok")
    return p


def pilot_kapisi(yol, damga, L, onay):
    if not yol:
        raise SystemExit("DUR: toplu yazim icin --pilot-rapor (tek ilanlik PASS pilot kosusunun RAPOR.json'u) gerekir; once --tek ile pilot")
    R = json.loads(Path(yol).read_text(encoding="utf-8"))
    il = R.get("ilanlar") or []
    if R.get("mod") != "yazim" or R.get("plan_damga") != damga or len(il) != 1 or il[0].get("durum") != "PASS":
        raise SystemExit("DUR: pilot raporu gecersiz (yazim, ayni plan_damga, tek ilan, PASS olmali)")
    if il[0].get("ilan") not in L:
        raise SystemExit("DUR: pilot ilani bu kosunun listesinde degil")
    if not onay or str(onay) != str(R.get("kosu")):
        raise SystemExit("DUR: --pilot-onay pilot kosusunun numarasi olmali (Serdar PILOT onayi, canli sayfa)")


def ids_oku():
    ids = [r["listing_id"].strip() for r in csv.DictReader(open(IDS_YOL, encoding="utf-8")) if (r.get("listing_id") or "").strip()]
    if len(ids) != IDS_N or len(set(ids)) != IDS_N:
        raise SystemExit(f"DUR: pod78_ids.csv {len(ids)} satir ({IDS_N} tekil bekleniyordu)")
    return ids


def ilan_listesi(a):
    tum = ids_oku()
    if a.ilanlar:
        L = [x for x in a.ilanlar.split(",") if x]
        if not L or len(set(L)) != len(L) or not all(re.fullmatch(r"\d{6,12}", x) for x in L):
            raise SystemExit("DUR: --ilanlar virgullu, tekrarsiz listing_id listesi olmali")
        dis = [x for x in L if x not in tum]
        if dis:
            raise SystemExit(f"DUR: 78 poster listesinde olmayan ilan: {dis[:5]}")
    else:
        L = tum
    return L


# ---------------------------------------------------------------- Drive kaydi
def drive_kayit(uzak, yerel_dir, ad):
    """ilan kaydi hemen Drive'a (galeri_api.drive_kayit deseni) sir_koru taramasindan sonra. uzak bos -> True (yerel test / kuru)."""
    if not uzak:
        return True
    try:
        t = subprocess.run([sys.executable, str(KOK / "scripts" / "guvenlik" / "sir_koru.py"), "tara", "--sir-json",
                            os.environ.get("TOKEN_FILE", ""), str(yerel_dir)], capture_output=True, text=True, timeout=120)
        if t.returncode != 0:
            log(f"    UYARI: ilan kaydinda sir bulgusu ({ad}); Drive'a yazilmadi")
            return False
        p = subprocess.run(["rclone", "copy", str(yerel_dir), f"{uzak}/ilanlar/{ad}", "-q"], capture_output=True, text=True, timeout=120)
        if p.returncode != 0:
            log(f"    UYARI: Drive kaydi yazilamadi ({ad}): {p.stderr.strip()[:120]}")
        return p.returncode == 0
    except Exception as e:   # noqa: BLE001
        log(f"    UYARI: Drive kaydi yazilamadi ({ad}): {str(e)[:120]}")
        return False


# ---------------------------------------------------------------- yazim
def dogrula(c1, inv_bek, k0, ozet_bek):
    """-> hatalar (bos = tutuyor). Renk bagi farki "BAG:" ile baslar (onarilabilir tek tur)."""
    f = []
    if kanon(c1["inventory"], vid=False) != inv_bek:
        f.append("envanter beklenenden farkli: " + "; ".join(fark(inv_bek, kanon(c1["inventory"], vid=False))))
    i1 = imza(c1)
    if i1["baglar_ad"] != k0["baglar_ad"]:
        f.append(f"BAG: renk baglari (ada gore) degisti: {k0['baglar_ad']} -> {i1['baglar_ad']}")
    if ilan_ozet(c1["listing"]) != ozet_bek:
        f.append("ilan ozeti degisti: " + "; ".join(fark(ozet_bek, ilan_ozet(c1["listing"]))))
    if i1["ru_ozet_sha"] != k0["ru_ozet_sha"]:
        f.append("RU ceviri degisti")
    if i1["pers_sha"] != k0["pers_sha"]:
        f.append("kisisellestirme sorulari degisti")
    return f


def geri_oku(api, shop, lid, inv_bek, k0, ozet_bek):
    c1, f = None, ["okunmadi"]
    for n in range(OKUMA_TEKRAR):
        if n:
            time.sleep(OKUMA_BEKLE)
        c1 = oku(api, shop, lid)
        f = dogrula(c1, inv_bek, k0, ozet_bek)
        if not f:
            break
    return c1, f


def yaz_ilan(api, shop, lid, pk, a, ilan_dir, out):
    """-> (durum, neden listesi). pk = plandaki kayit (HAZIR)."""
    c0 = oku(api, shop, lid)
    k0, h0 = ilan_degerlendir(c0, a.secenek)
    if api.remaining is None or int(api.remaining) < ISTEK_YAZ + KOTA_SINIRI:
        return "KALAN", [f"kota: kalan {api.remaining} < {ISTEK_YAZ} + {KOTA_SINIRI} (okuma sonrasi); ilan baslamadi"]
    if h0:
        return "HATA", ["canli kapi: " + "; ".join(h0)]
    farklar = [x for x in ("inv_sha", "ozet_sha", "baglar", "ru_sha", "ru_ozet_sha", "pers_sha", "hedef", "format_pid", "aciklama_yeni_sha")
               if k0.get(x) != pk.get(x)]
    if farklar:
        return "HATA", [f"canli okuma plandan farkli ({', '.join(farklar)}); yazim yok"]
    yaz_json(ilan_dir / "ONCE.json", dict(ilan=lid, ts_utc=simdi(), **c0))
    if not drive_kayit(a.kayit_uzak, ilan_dir, lid):
        return "HATA", ["ONCE yedegi Drive'a yazilamadi; yazim yok"]
    yaz_json(out / "YARIM" / f"{lid}.json", dict(ilan=lid, plan_damga=a.plan_damga, kosu=a.kosu, ts_utc=simdi(),
                                                 adim="PUT oncesi"))
    hedef = k0["hedef"]
    body = govde(c0["inventory"], hedef)
    yaz_json(ilan_dir / "PUT.json", body)
    inv_bek, ozet0 = beklenen(c0["inventory"], hedef), ilan_ozet(c0["listing"])
    try:
        api.put_json(INV_YOL.format(lid=lid), body)
    except SystemExit as e:
        try:
            c1 = oku(api, shop, lid)
            yaz_json(ilan_dir / "SONRA.json", dict(ilan=lid, ts_utc=simdi(), **c1))
            durum = "envanter degismedi" if kanon(c1["inventory"], False) == kanon(c0["inventory"], False) else "ENVANTER DEGISTI"
        except SystemExit as e2:
            durum = f"geri okuma hatasi {str(e2)[:160]}"
        drive_kayit(a.kayit_uzak, ilan_dir, lid)
        return "FAIL", [f"PUT hatasi: {str(e)[:400]}", f"PUT sonrasi: {durum}"]
    c1, f = geri_oku(api, shop, lid, inv_bek, k0, ozet0)
    yaz_json(ilan_dir / "SONRA.json", dict(ilan=lid, ts_utc=simdi(), **(c1 or {})))
    neden = [f"{len(hedef)} teklif {ESKI:.2f} -> {YENI:.2f}"]
    if f and all(x.startswith("BAG:") for x in f):
        ad, cift = {}, set()
        for (pid_, vid_), v in deger_adlari(c1["inventory"]).items():
            if (pid_, v) in ad and ad[(pid_, v)] != vid_:
                cift.add((pid_, v))
            ad[(pid_, v)] = vid_
        hedef_bag = [{"property_id": pid_, "value_id": ad.get((pid_, v)), "image_id": img} for pid_, v, img in k0["baglar_ad"]]
        if any((x["property_id"], v) in cift for x, (_, v, _i) in zip(hedef_bag, k0["baglar_ad"])):
            drive_kayit(a.kayit_uzak, ilan_dir, lid)
            return "FAIL", neden + [f"renk bagi onarilamaz (ayni ad iki value_id): {sorted(cift)}"]
        if any(x["value_id"] is None for x in hedef_bag):
            drive_kayit(a.kayit_uzak, ilan_dir, lid)
            return "FAIL", neden + ["renk bagi onarilamaz (yeni envanterde ayni ad yok): " + " | ".join(f)]
        try:
            api.post_json(f"/shops/{shop}/listings/{lid}/variation-images", {"variation_images": hedef_bag})
        except SystemExit as e:
            drive_kayit(a.kayit_uzak, ilan_dir, lid)
            return "FAIL", neden + [f"renk bagi geri yazimi hatasi: {str(e)[:300]}"]
        c1, f = geri_oku(api, shop, lid, inv_bek, k0, ozet0)
        yaz_json(ilan_dir / "SONRA.json", dict(ilan=lid, ts_utc=simdi(), **(c1 or {})))
        neden.append("renk baglari PUT sonrasi degisti, ada gore geri yazildi")
    if f:
        drive_kayit(a.kayit_uzak, ilan_dir, lid)
        return "FAIL", neden + ["envanter yazimi dogrulanmadi: " + " | ".join(f)]
    if pk.get("aciklama_yeni_sha"):
        d0 = str(c0["listing"].get("description") or "")
        yeni = FIYAT_NOKTA.sub("4.90", d0)
        if sha(yeni) != pk["aciklama_yeni_sha"]:
            drive_kayit(a.kayit_uzak, ilan_dir, lid)
            return "FAIL", neden + ["yeni aciklama plandakinden farkli; PATCH yok"]
        try:
            api.patch(f"/shops/{shop}/listings/{lid}", {"description": yeni})
        except SystemExit as e:
            drive_kayit(a.kayit_uzak, ilan_dir, lid)
            return "FAIL", neden + [f"aciklama PATCH hatasi: {str(e)[:300]} (fiyat yazildi, aciklama eski)"]
        ozet1 = dict(ozet0, description_sha=sha(ac_norm(yeni)))
        c1, f = geri_oku(api, shop, lid, inv_bek, k0, ozet1)
        yaz_json(ilan_dir / "SONRA.json", dict(ilan=lid, ts_utc=simdi(), **(c1 or {})))
        if f:
            drive_kayit(a.kayit_uzak, ilan_dir, lid)
            return "FAIL", neden + ["aciklama yazimi dogrulanmadi: " + " | ".join(f)]
        neden.append(f"aciklama {pk['metin']['aciklama']['nokta']} yer 4.99 -> 4.90")
    # bag onarimindan / PATCH'ten sonra son okuma tam dogrulandi (geri_oku); BITTI bu okumadan
    i1 = imza(c1)
    yaz_json(out / "BITTI" / f"{lid}.json", dict(ilan=lid, plan_damga=a.plan_damga, kosu=a.kosu, ts_utc=simdi(),
                                                  sonra_inv_sha=i1["inv_sha"], sonra_ozet_sha=i1["ozet_sha"], baglar=i1["baglar"],
                                                  ru_ozet_sha=i1["ru_ozet_sha"], pers_sha=i1["pers_sha"]))
    (out / "YARIM" / f"{lid}.json").unlink()
    drive_kayit(a.kayit_uzak, ilan_dir, lid)
    return "PASS", neden


def bitti_sorun(c, b):
    i = imza(c)
    return [x for x, y in (("sonra_inv_sha", "inv_sha"), ("sonra_ozet_sha", "ozet_sha"), ("baglar", "baglar"),
                           ("ru_ozet_sha", "ru_ozet_sha"), ("pers_sha", "pers_sha")) if b.get(x) != i.get(y)]


# ---------------------------------------------------------------- kosu
def calistir(api, shop, a):
    out = Path(a.out)
    (out / "ilanlar").mkdir(parents=True, exist_ok=True)
    yazim = not a.kuru
    L = ilan_listesi(a)
    plan = plan_yukle(a.plan, a.plan_damga) if yazim else None
    if yazim:
        g = plan["girdiler"]
        if g.get("secenek") != a.secenek or g.get("eski") != ESKI or g.get("yeni") != YENI or g.get("ilanlar") != L:
            raise SystemExit("DUR: kuru plan girdileri (secenek / eski / yeni / ilan listesi) bu kosuyla ayni degil; yazim yok")
        if a.tek:
            if a.tek not in L:
                raise SystemExit("DUR: --tek ilani ilan listesinde degil")
            L = [a.tek]
        if len(L) > 1:
            pilot_kapisi(a.pilot_rapor, a.plan_damga, L, a.pilot_onay)
    S = api.get(f"/shops/{shop}") or {}
    if (S.get("currency_code") or "").upper() != PARA:
        raise SystemExit(f"DUR: magaza para birimi {S.get('currency_code')} ({PARA} degil)")
    t0 = a.t0 or time.time()
    satir, girdi_ilan, dur = [], {}, None
    durum_dir = Path(a.durum_dir) if a.durum_dir else None
    for n, lid in enumerate(L, 1):
        s = dict(ilan=lid, durum="", neden=[], hedef_n=None, metin=None)
        satir.append(s)
        ilan_dir = out / "ilanlar" / lid
        ilan_dir.mkdir(parents=True, exist_ok=True)
        c_n = api.calls
        try:
            if dur:
                s.update(durum="KALAN", neden=[dur]); continue
            dk = ILAN_DK if yazim else ILAN_DK_KURU
            if (time.time() - t0) / 60 + dk > a.azami_dk:
                dur = f"sure: kilitten bu yana {(time.time() - t0) / 60:.0f} dk + ilan {dk} dk > {a.azami_dk}; ilan baslamadi"
                s.update(durum="KALAN", neden=[dur]); continue
            gerek = (ISTEK_YAZ if yazim else ISTEK_KURU) + KOTA_SINIRI
            if api.remaining is None or int(api.remaining) < gerek:
                dur = f"kota: kalan {api.remaining} < {gerek - KOTA_SINIRI} + {KOTA_SINIRI}; ilan baslamadi"
                s.update(durum="KALAN", neden=[dur]); continue
            api.kota_kapisi(f"ilan {lid}")
            yk = durum_dir / "YARIM" / f"{lid}.json" if durum_dir else None
            if yk and yk.is_file():
                s.update(durum="HATA", neden=[f"YARIM kaydi var ({yk.read_text(encoding='utf-8')[:160]}); elle bakilmali"])
                if yazim:
                    dur = f"onceki ilan {lid} HATA"
                continue
            bp = durum_dir / "BITTI" / f"{lid}.json" if durum_dir else None
            if bp and bp.is_file():
                c = oku(api, shop, lid)
                bs = bitti_sorun(c, json.loads(bp.read_text(encoding="utf-8")))
                if not bs:
                    s.update(durum="ZATEN", neden=["onceki PASS kaydiyla (BITTI) birebir; dokunulmadi"])
                    girdi_ilan[lid] = dict(durum="ZATEN")
                else:
                    s.update(durum="HATA", neden=[f"BITTI kaydi var ama canli farkli: {bs}"])
                    girdi_ilan[lid] = dict(durum="HATA")
                    if yazim:
                        dur = f"onceki ilan {lid} HATA"
                continue
            if not yazim:
                c = oku(api, shop, lid)
                yaz_json(ilan_dir / "KURU_ONCE.json", dict(ilan=lid, ts_utc=simdi(), **c))
                k, h = ilan_degerlendir(c, a.secenek)
                s.update(hedef_n=k["hedef_n"], metin=k["metin"], diger_499_n=k["diger_499_n"], durum="HATA" if h else "HAZIR",
                         neden=h or [f"{k['hedef_n']} / {k['urun_n']} urun '{a.secenek}' {ESKI:.2f} -> {YENI:.2f}"
                                     + (f"; aciklama {k['metin']['aciklama']['nokta']} yer" if k["aciklama_yeni_sha"] else "")])
                girdi_ilan[lid] = dict(k, durum=s["durum"])
                continue
            pk = (plan["girdiler"].get("ilan") or {}).get(lid) or {}
            if pk.get("durum") != "HAZIR":   # kuruda bilinen HATA / KALAN: okunmaz, yazilmaz, kosu durmaz (Merkez plani gormus)
                s.update(durum="ATLANDI", neden=[f"kuru planda HAZIR degil ({pk.get('durum') or 'degerlendirilmedi: KALAN'}); okunmadi, yazilmadi"])
                continue
            s["hedef_n"], s["metin"] = pk.get("hedef_n"), pk.get("metin")
            d, neden = yaz_ilan(api, shop, lid, pk, a, ilan_dir, out)
            s.update(durum=d, neden=neden)
            if d in ("FAIL", "HATA"):
                dur = f"onceki ilan {lid} {d}"
            elif d == "KALAN":
                dur = neden[0]
        except (SystemExit, Exception, Kesinti) as e:   # noqa: BLE001 requests zaman asimi / baglanti hatasi da (RAPOR yazilsin)
            s.update(durum="FAIL" if yazim and (out / "YARIM" / f"{lid}.json").is_file() else "HATA",
                     neden=[f"istisna {type(e).__name__}: {str(e)[:400]}"])
            if yazim or isinstance(e, Kesinti):
                dur = f"onceki ilan {lid} {s['durum']}" + (" (kesinti)" if isinstance(e, Kesinti) else "")
        finally:
            s["istek"] = api.calls - c_n
            g = time.time() - t0
            log(f"[{n}/{len(L)}] {100 * n // len(L)}% gecen {g:.0f}s kalan ~{g / n * (len(L) - n):.0f}s | {lid} {s['durum']} "
                f"| {'; '.join(s['neden'])[:200]} | kota {api.remaining}")
    return satir, girdi_ilan


def rapor(a, satir, girdi_ilan, api):
    out = Path(a.out)
    say = {}
    for s in satir:
        say[s["durum"]] = say.get(s["durum"], 0) + 1
    tamam = all(s["durum"] in (("HAZIR", "ZATEN") if a.kuru else ("PASS", "ZATEN")) for s in satir) and bool(satir)
    R = dict(mod="kuru" if a.kuru else "yazim", kosu=a.kosu, secenek=a.secenek, eski=ESKI, yeni=YENI, sayim=say,
             durum="PASS" if tamam else "FAIL", istek=api.calls, kota_son=api.remaining, ilanlar=satir,
             aciklamada_4_99=[s["ilan"] for s in satir if (s.get("metin") or {}).get("aciklama", {}).get("nokta")],
             metinde_4_99=[s["ilan"] for s in satir if any(v.get("nokta") or v.get("virgul") for v in (s.get("metin") or {}).values())],
             diger_teklif_4_99=[s["ilan"] for s in satir if s.get("diger_499_n")])
    if a.kuru:
        girdiler = dict(secenek=a.secenek, eski=ESKI, yeni=YENI, ilanlar=[s["ilan"] for s in satir], ilan=girdi_ilan)
        R["plan_damga"] = f"{a.kosu}_{sha(girdiler)[:12]}"
        yaz_json(out / PLAN_AD, dict(plan_damga=R["plan_damga"], kosu=a.kosu, girdiler=girdiler))
    else:
        R["plan_damga"] = a.plan_damga
    yaz_json(out / "RAPOR.json", R)
    md = [f"# FIYAT_490 {R['mod']} {a.kosu}", "",
          f"Secenek '{a.secenek}' {ESKI} -> {YENI} {PARA} | durum {R['durum']} | sayim {say} | istek {api.calls} | kalan kota "
          f"{api.remaining} | plan_damga {R['plan_damga']}", "",
          f"Aciklamada 4.99 olan ilan: {len(R['aciklamada_4_99'])} | herhangi metin alaninda 4.99/4,99: {len(R['metinde_4_99'])} | "
          f"hedef disinda 4.99 teklifi olan ilan: {len(R['diger_teklif_4_99'])} (rapor; yazilmaz)", "",
          "| ilan | durum | hedef urun | neden |", "|---|---|---|---|"]
    md += [f"| {s['ilan']} | {s['durum']} | {s.get('hedef_n')} | {'; '.join(s['neden'])[:300].replace('|', '/')} |" for s in satir]
    (out / "RAPOR.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    log(f"OZET durum {R['durum']} sayim {say} istek {api.calls} kota {api.remaining} plan_damga {R['plan_damga']}")
    return 0 if tamam else 1


def arglar(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--ilanlar", default="")
    ap.add_argument("--secenek", default=SECENEK)
    ap.add_argument("--kuru", action="store_true")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--plan", default="")
    ap.add_argument("--plan-damga", default="")
    ap.add_argument("--tek", default="")
    ap.add_argument("--pilot-rapor", default="")
    ap.add_argument("--pilot-onay", default="")
    ap.add_argument("--durum-dir", default="")
    ap.add_argument("--kayit-uzak", default="")
    ap.add_argument("--t0", type=float, default=0)
    ap.add_argument("--azami-dk", type=float, default=60)
    ap.add_argument("--kosu", default=os.environ.get("GITHUB_RUN_ID", "0"))
    a = ap.parse_args(argv)
    if not re.fullmatch(r"\d+", str(a.kosu)):
        raise SystemExit("DUR: --kosu rakam olmali")
    if a.kuru and (a.confirm or a.plan or a.plan_damga or a.tek or a.pilot_rapor):
        raise SystemExit("DUR: kuru kosuda confirm / plan / tek / pilot verilmez")
    if not a.kuru and (a.confirm != ONAY or not a.plan or not a.plan_damga):
        raise SystemExit(f"DUR: yazim icin --confirm {ONAY} --plan --plan-damga gerekir")
    if not a.secenek or a.secenek != a.secenek.strip():
        raise SystemExit("DUR: --secenek bos ya da basinda / sonunda bosluk var")
    return a


class Kesinti(BaseException):
    """SIGTERM / SIGINT (is akisi iptali): o anki ilan FAIL / HATA, kalanlar KALAN, RAPOR yazilir. BaseException: `except Exception`
    bloklari (drive_kayit, etsy_common._belle) iptali yutmasin (inceleme 2. tur O1; galeri_api.py:143)."""


_KORUMA = {"n": 0, "bekleyen": None}


def _sinyal(no, _f):
    for x in (signal.SIGINT, signal.SIGTERM):
        signal.signal(x, signal.SIG_IGN)
    if _KORUMA["n"]:
        _KORUMA["bekleyen"] = no
        return
    raise Kesinti(f"sinyal {no}")


def korumali(f):
    """f sirasinda Kesinti atilmaz, bitince atilir (token yenileme: yeni refresh token dosyaya yazilmadan kesilmesin)."""
    def g(*a, **k):
        _KORUMA["n"] += 1
        try:
            return f(*a, **k)
        finally:
            _KORUMA["n"] -= 1
            if not _KORUMA["n"] and _KORUMA["bekleyen"] is not None:
                no, _KORUMA["bekleyen"] = _KORUMA["bekleyen"], None
                raise Kesinti(f"sinyal {no} (korumali bolumden sonra)")
    return g


def main(argv=None):
    a = arglar(argv)
    if __name__ == "__main__":
        for x in (signal.SIGINT, signal.SIGTERM):
            signal.signal(x, _sinyal)
    from etsy_common import Etsy, TokenStore, mask
    k_, s_ = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    mask(k_); mask(s_)
    store = TokenStore(os.environ["TOKEN_FILE"], k_, s_)
    store.refresh = korumali(store.refresh)   # Etsy._erken_yenile / _yenile de bu ornek ozniteligini cagirir
    if store.needs_refresh():
        store.refresh()
    api = Etsy(store)
    if a.kuru:
        from yd_envanter_oku import salt_okur
        salt_okur(api)
    satir, girdi_ilan = calistir(api, os.environ["ETSY_SHOP_ID"], a)
    return rapor(a, satir, girdi_ilan, api)


if __name__ == "__main__":
    sys.exit(main())
