#!/usr/bin/env python3
"""Format adlari (Serdar 5 Ara 2026 "Evet", KARARLAR_20261205_21): 78 poster ilaninda Format secenek degerleri yeniden adlandirilir:
"Digital, No Names" (ayni) / "Personalized Digital" -> "Digital, Your Names" / "Personalized Print" -> "Printed, Your Names"
(her ad en cok 20 karakter, parantez yok: Etsy duzenleyici siniri, Merkez 5 Ara). Urunler, teklifler, fiyat, adet, SKU, gorunurluk,
oteki ozellik degerleri ve sira BIREBIR korunur. EN aciklamada eski adlarin her gecisi (tam ad, harf / rakam siniri) yeni adla degisir,
baska karakter degismez (degisiklik sayisi planda). Baslik, etiket, RU ceviri ya da kisisellestirme sorularinda (soru metni, talimat,
secenek etiketi) eski ad gecerse ilan HATA (bu kod yazmaz; kisisellestirme POST'u bu ilanlarda olculmedi; "Leave blank for Digital,
No Names." eski ad icermez, aynen kalir). Fiyat 490 (scripts/etsy/fiyat_490.py, #87) ile ayni desen ve ortak parcalar (import F).

SIPARIS HATTI KAPISI (Merkez plani KARARLAR_20261205_21 sira 1-2): yazimdan once main'deki siparis hatti yeni adlari VE eski adlari
(ad degisiminden once verilmis siparislerin makbuzunda eski ad kalir; inceleme 1. tur Y2) kabul etmeli, yoksa ad yazimi reddedilir
(siparis durmasin): --hat-kok altinda (is akisi origin/main'den `git show` ile koyar)
  scripts/siparis_onizle/kesit_olcum.py: FORMATLAR + BASKI_FORMATLAR "Printed, Your Names" ve "Personalized Print"; FORMATLAR +
      DIJITAL_FORMATLAR "Digital, Your Names", "Personalized Digital", "Digital, No Names" (ast ile, tam dize; ad bir kez atanmali);
  .github/workflows/siparis-yardimci.yml: tek `case "$FMT" in` satiri; baski adlari TT=baski, dijital adlari TT=dijital dalinda; bir ad
      yalniz bir dalda, glob desenli dal yok (bash ilk eslesen dali secer).
Kuruda kapi sonucu RAPOR'a yazilir (kuru durmaz); yazimda kapi FAIL -> DUR (Etsy istegi yok).

Hedef secimi: her urunde tek Format degeri; ilanin Format degerleri TAM {Digital, No Names, Personalized Digital, Personalized Print}
(farkliysa HATA; tam yeni ad kumesi ise BITTI kaydi yoksa HATA), her eski ad tek value_ids, urun sayisi F.URUN_N (210), Format'a bagli
varyasyon gorseli yok (value_id degisir, onarilamaz). SIRA KAPISI (KARARLAR_20261205_21 "Fiyat 4,90 once gider"): "Digital, No Names"
tekliflerinin hepsi 4.90 olmali (fiyat_490 bitmemis ilan HATA; fiyat_490 BITTI kaydi envanter sha'si icerdigi icin ad degisiminden sonra
fiyat kosusu o ilanda HATA verirdi).
PUT govdesi (updateListingInventory) = canli envanterin birebir kopyasi (F.govde kurali); yeniden adlandirilan urunlerin Format
degerinde yalniz `values` yeni ad, `value_ids` GONDERILMEZ (emsal pod_boy_15.py:122-125: Size etiketi ayni yontemle yeniden adlandirildi,
21 Eyl pilot + 77 ilan, "id'yi Etsy uretir"). Yazim sonrasi: her Format adi TEK value_id, "Digital, No Names" kimligi ayni (inceleme 1.
tur Y1: ad basina birden cok kimlik menude yinelenen secenek demektir).
Yazim sonrasi dogrulama F ile ayni: kanonik(sonra, value_ids haric) == kanonik(once) + yalniz Format adlari yeni; renk baglari ada
gore (farkliysa ada gore tek variation-images POST onarimi), ilan ozeti, RU, kisisellestirme sorulari ayni. Aciklama degisecekse
PATCH {description} + geri okuma (aciklama = plandaki yeni metin, HTML varligi cozulmus karsilastirma), AI beyani kuruda aranir.
Size degerlerindeki parantez ("8x10″ (20x25cm)") PUT'ta aynen geri yazilir; OAS spec parantez yasagi yaziyor. Depo emsali parantezli
degerlerle PUT: ilan_yapi_v2 (data/pod/yapi_v2.csv, 27 Eyl), pod_boy_15 / pod_5x7 (value_ids'siz "5×7″ (13×18cm)"), dijital_fiyat_390
(24 Eki); fiyat_490 (#87) pilotu bu isten once ayni degerlerle PUT eder. RAPOR'da size_parantez (ilan basina parantezli Size degeri
sayisi); kabul PUT sonucundan okunur (4xx -> FAIL, Etsy hata metni RAPOR'da).

Modlar, kayitlar, pilot, kota, sure, kesinti: fiyat_490.py ile ayni (BITTI / YARIM Drive OFIS/FORMAT_ADLARI; onay FORMAT_ADLARI).
Kullanim: format_adlari.py --out O --kuru --hat-kok H [--ilanlar 1,2]
          format_adlari.py --out O --confirm FORMAT_ADLARI --plan P.json --plan-damga <kosu>_<sha12> --hat-kok H
          (--tek ID | --pilot-rapor R --pilot-onay K) [--durum-dir D] [--kayit-uzak gdrive:...] [--t0 EPOCH --azami-dk DK] [--kosu ID]
Cikis: 0 = kuru: tum ilanlar HAZIR / ZATEN; yazim: tum ilanlar PASS / ZATEN. 1 = diger."""
import argparse
import ast
import copy
import json
import os
import re
import signal
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "etsy"))
import fiyat_490 as F  # noqa: E402  (ortak parcalar: okuma, kanonik envanter, dogrulama, plan / pilot, Drive kaydi, kesinti)
from etsy_common import KOTA_SINIRI, beyan_var  # noqa: E402

ONAY = "FORMAT_ADLARI"
PLAN_AD = "PLAN_FORMAT_ADLARI.json"
SABIT = "Digital, No Names"
ESLEME = {"Personalized Digital": "Digital, Your Names", "Personalized Print": "Printed, Your Names"}   # KARARLAR_20261205_21
ESKI_KUME = frozenset({SABIT, *ESLEME})
YENI_KUME = frozenset({SABIT, *ESLEME.values()})
AD_AZAMI = 20
HAT_KESIT = "scripts/siparis_onizle/kesit_olcum.py"
HAT_YML = ".github/workflows/siparis-yardimci.yml"
HAT_ISTER = {"Printed, Your Names": "baski", "Digital, Your Names": "dijital",            # yeni adlar
             "Personalized Print": "baski", "Personalized Digital": "dijital", SABIT: "dijital"}   # eski / gecmis siparisler
ISTEK_KURU = F.ISTEK_KURU
ISTEK_YAZ = F.ISTEK_YAZ
ILAN_DK, ILAN_DK_KURU = F.ILAN_DK, F.ILAN_DK_KURU
log = F.log


def ad_kapisi():
    """yeni adlar Etsy duzenleyici sinirinda (1-20 karakter, parantez yok) ve birbirinden / sabitten farkli."""
    h = [f"'{a}': {len(a)} karakter" for a in ESLEME.values() if not 1 <= len(a) <= AD_AZAMI]
    h += [f"'{a}': parantez" for a in ESLEME.values() if "(" in a or ")" in a]
    if len(YENI_KUME) != 3 or YENI_KUME & set(ESLEME):
        h.append("yeni adlar birbirinden / eski adlardan farkli degil")
    return h


def ad_re(ad):
    return re.compile(r"(?<![A-Za-z0-9-])" + re.escape(ad) + r"(?![A-Za-z0-9-])")


GENIS = re.compile(r"personali[sz]ed(?:\s|&nbsp;|&#160;|\xa0)+(?:print|digital)", re.I)   # yazim cesitleri (sayim kapisi)


# ---------------------------------------------------------------- siparis hatti kapisi
def _tuple_degerleri(kaynak, ad):
    """modul duzeyinde TEK atama, str demeti / listesi -> degerler; aksi None (yeniden atama Python'da sonuncuyu kullanir)."""
    atamalar = [n for n in ast.parse(kaynak).body if isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign))
                and any(isinstance(t, ast.Name) and t.id == ad for t in (n.targets if isinstance(n, ast.Assign) else [n.target]))]
    if len(atamalar) != 1 or not isinstance(atamalar[0], ast.Assign):
        return None
    v = atamalar[0].value
    if isinstance(v, (ast.Tuple, ast.List)) and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in v.elts):
        return [e.value for e in v.elts]
    return None


def _case_dallari(yml):
    """`case "$FMT" in ...` satiri -> {desen: TT}. Satir yoksa None."""
    satir = [x for x in yml.splitlines() if 'case "$FMT" in' in x]
    if len(satir) != 1:
        return None
    govde = satir[0].split('case "$FMT" in', 1)[1]
    out = {}
    for desen, tt in re.findall(r"\s*([^;]+?)\)\s*TT=(baski|dijital);;", govde):
        for d in desen.split("|"):
            d = d.strip()
            ad = d.strip('"')
            if not (d.startswith('"') and d.endswith('"')) and re.search(r"[*?\[\]]", d):
                out["__glob__"] = "glob"       # glob desenli dal: bash ilk eslesen dali secer, ayristirma guvenilmez
            if ad in out and out[ad] != tt:
                out["__cift__"] = ad           # ayni ad iki dalda
            out.setdefault(ad, tt)             # bash: ilk eslesen dal
    return out


def hat_kapisi(kok):
    """-> eksikler listesi (bos = siparis hatti yeni adlari kabul ediyor)."""
    if not kok:
        return ["--hat-kok verilmedi"]
    e = []
    try:
        k = (Path(kok) / HAT_KESIT).read_text(encoding="utf-8")
        y = (Path(kok) / HAT_YML).read_text(encoding="utf-8")
    except OSError as x:
        return [f"siparis hatti dosyasi okunamadi: {x}"]
    T = {ad: _tuple_degerleri(k, ad) for ad in ("FORMATLAR", "BASKI_FORMATLAR", "DIJITAL_FORMATLAR")}
    for ad, deger in T.items():
        if deger is None:
            e.append(f"{HAT_KESIT}: {ad} bulunamadi (str demeti degil)")
    dal = _case_dallari(y)
    if dal is None:
        e.append(f"{HAT_YML}: tek 'case \"$FMT\" in' satiri yok")
    elif "__glob__" in dal or "__cift__" in dal:
        e.append(f"{HAT_YML}: case FMT glob desenli dal ya da iki dalda ayni ad ({dal.get('__cift__', 'glob')})")
    for yeni, tt in HAT_ISTER.items():
        if T["FORMATLAR"] is not None and yeni not in T["FORMATLAR"]:
            e.append(f"{HAT_KESIT}: FORMATLAR '{yeni}' icermiyor")
        grup = "BASKI_FORMATLAR" if tt == "baski" else "DIJITAL_FORMATLAR"
        if T[grup] is not None and yeni not in T[grup]:
            e.append(f"{HAT_KESIT}: {grup} '{yeni}' icermiyor")
        if dal is not None and dal.get(yeni) != tt:
            e.append(f"{HAT_YML}: case FMT '{yeni}' -> {dal.get(yeni)} ({tt} bekleniyordu)")
    return e


# ---------------------------------------------------------------- saf kurallar
def secim_ad(inv):
    """-> (yeniden ad {urun dizini: yeni ad}, format pid, kume turu 'eski' | 'yeni' | None, hatalar)."""
    h, urunler = [], inv.get("products") or []
    if not urunler:
        return {}, None, None, ["envanter bos"]
    pids, degerler, vids, ren = set(), {}, {}, {}
    for i, p in enumerate(urunler):
        fv = [pv for pv in p.get("property_values") or [] if pv.get("property_name") == F.FORMAT_AD]
        if len(fv) != 1 or len(fv[0].get("values") or []) != 1:
            h.append(f"urun {i}: tek Format degeri yok")
            continue
        pids.add(fv[0].get("property_id"))
        v = fv[0]["values"][0]
        degerler[v] = degerler.get(v, 0) + 1
        vids.setdefault(v, set()).add(tuple(fv[0].get("value_ids") or []))
        if v in ESLEME:
            ren[i] = ESLEME[v]
    if len(pids) != 1:
        h.append(f"Format property_id tek degil: {sorted(map(str, pids))}")
    kume = set(degerler)
    tur = "eski" if kume == ESKI_KUME else ("yeni" if kume == YENI_KUME else None)
    if tur is None:
        h.append(f"Format degerleri beklenen kume degil: {sorted(kume)} (eski {sorted(ESKI_KUME)} ya da yeni {sorted(YENI_KUME)})")
    for v, s in vids.items():
        if len(s) != 1:
            h.append(f"'{v}' value_ids tek degil: {sorted(s)}")
    return (ren if tur == "eski" else {}), (next(iter(pids)) if len(pids) == 1 else None), tur, h


def govde_ad(inv, ren):
    """F.govde (birebir kopya, fiyat ayni) + yeniden adlandirilan urunlerde Format values = yeni ad, value_ids yok."""
    body = F.govde(inv, [])
    for i, yeni in ren.items():
        for pv in body["products"][i]["property_values"]:
            if pv.get("property_name") == F.FORMAT_AD:
                pv["values"] = [yeni]
                pv.pop("value_ids", None)
    return body


def beklenen_ad(inv0, ren):
    e = copy.deepcopy(F.kanon(inv0, vid=False))
    for i, yeni in ren.items():
        for pv in e["products"][i]["property_values"]:
            if pv.get("property_name") == F.FORMAT_AD:
                pv["values"] = [yeni]
    return e


def metin_kapisi_ad(L, ru, pers=None):
    """-> (yeni aciklama ya da None, sayim {eski ad: n}, hatalar)."""
    d = str(L.get("description") or "")
    h, say, yeni = [], {}, d
    for eski, yad in ESLEME.items():
        say[eski] = len(ad_re(eski).findall(d))
        yeni = ad_re(eski).sub(yad, yeni)
    genis = len(GENIS.findall(d))
    if genis != sum(say.values()):
        h.append(f"aciklama: eski ad {genis - sum(say.values())} kez farkli harf / bosluk / sinir / yazimla geciyor (belirsiz; Merkez karari gerekir)")
    alanlar = {"baslik": L.get("title"), "etiket": " | ".join(L.get("tags") or []),
               "kisisel_talimat": L.get("personalization_instructions"),
               "ru_aciklama": (ru or {}).get("description"), "ru_baslik": (ru or {}).get("title"),
               "ru_etiket": " | ".join((ru or {}).get("tags") or []),
               "kisisel_soru": " | ".join(str(x) for q in F.sorular(pers) for x in (q["q"], q["t"], *q["s"]) if x)}
    for alan, m in alanlar.items():
        n = len(GENIS.findall(str(m or "")))
        if n:
            h.append(f"{alan}: eski Format adi {n} kez (yalniz EN aciklama yazilir; Merkez karari gerekir)")
    if yeni == d:
        return None, say, h
    if not beyan_var(yeni, "en"):
        h.append("aciklamada AI beyani yok: PATCH ortak istemcide reddedilir (etsy_common.ai_beyan_kapisi); Merkez karari gerekir")
    return yeni, say, h


def ilan_degerlendir(c):
    L, inv = c["listing"], c["inventory"]
    ren, pid, tur, h = secim_ad(inv)
    if L.get("state") != "active":
        h.append(f"state {L.get('state')} (active degil; updateListing taslagi yayina alir, yazilmaz)")
    yeni_ac, say, mh = metin_kapisi_ad(L, c["ru"], c.get("pers"))
    h += mh
    urun_n = len(inv.get("products") or [])
    if urun_n != F.URUN_N:
        h.append(f"urun sayisi {urun_n} ({F.URUN_N} bekleniyordu; kesik okuma ya da farkli yapi, PUT urun silebilir)")
    if tur == "yeni":
        h.append("Format adlari zaten yeni, bu kodun BITTI kaydi yok (elle bakilmali)")
    if pid is not None and any(int(x.get("property_id") or 0) == int(pid) for x in c["vimg"]):
        h.append(f"Format ({pid}) degerine bagli varyasyon gorseli var (value_id degisir, bag onarilamaz); Merkez karari gerekir")
    nn = [o for p in inv.get("products") or [] for pv in p.get("property_values") or []
          if pv.get("property_name") == F.FORMAT_AD and (pv.get("values") or [None])[0] == SABIT for o in p.get("offerings") or []]
    if not nn or any((o.get("price") or {}).get("amount") != round(F.YENI * F.BOLEN) for o in nn):
        h.append(f"sira kapisi: '{SABIT}' fiyati {F.YENI:.2f} degil (fiyat_490 once biter, KARARLAR_20261205_21)")
    size_p = sorted({v for p in inv.get("products") or [] for pv in p.get("property_values") or []
                     if pv.get("property_name") == "Size" for v in pv.get("values") or [] if "(" in v or ")" in v})
    k = dict(F.imza(c), ren={str(i): v for i, v in sorted(ren.items())}, ren_n=len(ren), urun_n=urun_n, format_pid=pid,
             aciklama_yeni_sha=F.sha(yeni_ac) if yeni_ac is not None else None, aciklama_say=say, state=L.get("state"),
             size_parantez=len(size_p))
    return k, h


def kimlik_sorun(inv0, inv1):
    """yazim sonrasi: her Format adi tek value_ids, "Digital, No Names" kimligi once ile ayni."""
    def harita(inv):
        m = {}
        for p in inv.get("products") or []:
            for pv in p.get("property_values") or []:
                if pv.get("property_name") == F.FORMAT_AD:
                    m.setdefault((pv.get("values") or [None])[0], set()).add(tuple(pv.get("value_ids") or []))
        return m
    m0, m1 = harita(inv0), harita(inv1)
    f = [f"Format '{v}' {len(s)} farkli value_ids (menude yinelenen secenek)" for v, s in m1.items() if len(s) != 1]
    if m1.get(SABIT) != m0.get(SABIT):
        f.append(f"'{SABIT}' value_ids degisti: {m0.get(SABIT)} -> {m1.get(SABIT)}")
    return f


def ren_of(k):
    return {int(i): v for i, v in (k.get("ren") or {}).items()}


# ---------------------------------------------------------------- yazim
def yaz_ilan(api, shop, lid, pk, a, ilan_dir, out):
    c0 = F.oku(api, shop, lid)
    k0, h0 = ilan_degerlendir(c0)
    if api.remaining is None or int(api.remaining) < ISTEK_YAZ + KOTA_SINIRI:
        return "KALAN", [f"kota: kalan {api.remaining} < {ISTEK_YAZ} + {KOTA_SINIRI} (okuma sonrasi); ilan baslamadi"]
    if h0:
        return "HATA", ["canli kapi: " + "; ".join(h0)]
    farklar = [x for x in ("inv_sha", "ozet_sha", "baglar", "ru_sha", "ru_ozet_sha", "pers_sha", "ren", "format_pid", "aciklama_yeni_sha")
               if k0.get(x) != pk.get(x)]
    if farklar:
        return "HATA", [f"canli okuma plandan farkli ({', '.join(farklar)}); yazim yok"]
    F.yaz_json(ilan_dir / "ONCE.json", dict(ilan=lid, ts_utc=F.simdi(), **c0))
    if not F.drive_kayit(a.kayit_uzak, ilan_dir, lid):
        return "HATA", ["ONCE yedegi Drive'a yazilamadi; yazim yok"]
    F.yaz_json(out / "YARIM" / f"{lid}.json", dict(ilan=lid, plan_damga=a.plan_damga, kosu=a.kosu, ts_utc=F.simdi(), adim="PUT oncesi"))
    ren = ren_of(k0)
    body = govde_ad(c0["inventory"], ren)
    F.yaz_json(ilan_dir / "PUT.json", body)
    inv_bek, ozet0 = beklenen_ad(c0["inventory"], ren), F.ilan_ozet(c0["listing"])
    try:
        api.put_json(F.INV_YOL.format(lid=lid), body)
    except SystemExit as e:
        try:
            c1 = F.oku(api, shop, lid)
            F.yaz_json(ilan_dir / "SONRA.json", dict(ilan=lid, ts_utc=F.simdi(), **c1))
            durum = "envanter degismedi" if F.kanon(c1["inventory"], False) == F.kanon(c0["inventory"], False) else "ENVANTER DEGISTI"
        except SystemExit as e2:
            durum = f"geri okuma hatasi {str(e2)[:160]}"
        F.drive_kayit(a.kayit_uzak, ilan_dir, lid)
        return "FAIL", [f"PUT hatasi: {str(e)[:400]}", f"PUT sonrasi: {durum}"]
    c1, f = F.geri_oku(api, shop, lid, inv_bek, k0, ozet0)
    F.yaz_json(ilan_dir / "SONRA.json", dict(ilan=lid, ts_utc=F.simdi(), **(c1 or {})))
    neden = [f"{len(ren)} urunde Format adi yeni"]
    if f and all(x.startswith("BAG:") for x in f):
        ad, cift = {}, set()
        for (pid_, vid_), v in F.deger_adlari(c1["inventory"]).items():
            if (pid_, v) in ad and ad[(pid_, v)] != vid_:
                cift.add((pid_, v))
            ad[(pid_, v)] = vid_
        hedef_bag = [{"property_id": pid_, "value_id": ad.get((pid_, v)), "image_id": img} for pid_, v, img in k0["baglar_ad"]]
        if any((x["property_id"], v) in cift for x, (_, v, _i) in zip(hedef_bag, k0["baglar_ad"])):
            F.drive_kayit(a.kayit_uzak, ilan_dir, lid)
            return "FAIL", neden + [f"renk bagi onarilamaz (ayni ad iki value_id): {sorted(cift)}"]
        if any(x["value_id"] is None for x in hedef_bag):
            F.drive_kayit(a.kayit_uzak, ilan_dir, lid)
            return "FAIL", neden + ["renk bagi onarilamaz (yeni envanterde ayni ad yok): " + " | ".join(f)]
        try:
            api.post_json(f"/shops/{shop}/listings/{lid}/variation-images", {"variation_images": hedef_bag})
        except SystemExit as e:
            F.drive_kayit(a.kayit_uzak, ilan_dir, lid)
            return "FAIL", neden + [f"renk bagi geri yazimi hatasi: {str(e)[:300]}"]
        c1, f = F.geri_oku(api, shop, lid, inv_bek, k0, ozet0)
        F.yaz_json(ilan_dir / "SONRA.json", dict(ilan=lid, ts_utc=F.simdi(), **(c1 or {})))
        neden.append("renk baglari PUT sonrasi degisti, ada gore geri yazildi")
    if not f:
        f = kimlik_sorun(c0["inventory"], c1["inventory"])
    if f:
        F.drive_kayit(a.kayit_uzak, ilan_dir, lid)
        return "FAIL", neden + ["envanter yazimi dogrulanmadi: " + " | ".join(f)]
    if pk.get("aciklama_yeni_sha"):
        yeni, _say, _h = metin_kapisi_ad(c0["listing"], c0["ru"], c0.get("pers"))
        if yeni is None or F.sha(yeni) != pk["aciklama_yeni_sha"]:
            F.drive_kayit(a.kayit_uzak, ilan_dir, lid)
            return "FAIL", neden + ["yeni aciklama plandakinden farkli; PATCH yok"]
        try:
            api.patch(f"/shops/{shop}/listings/{lid}", {"description": yeni})
        except SystemExit as e:
            F.drive_kayit(a.kayit_uzak, ilan_dir, lid)
            return "FAIL", neden + [f"aciklama PATCH hatasi: {str(e)[:300]} (adlar yazildi, aciklama eski)"]
        c1, f = F.geri_oku(api, shop, lid, inv_bek, k0, dict(ozet0, description_sha=F.sha(F.ac_norm(yeni))))
        F.yaz_json(ilan_dir / "SONRA.json", dict(ilan=lid, ts_utc=F.simdi(), **(c1 or {})))
        if f:
            F.drive_kayit(a.kayit_uzak, ilan_dir, lid)
            return "FAIL", neden + ["aciklama yazimi dogrulanmadi: " + " | ".join(f)]
        neden.append("aciklama " + ", ".join(f"{e} {n}" for e, n in pk["aciklama_say"].items() if n) + " yer yeni adla")
    i1 = F.imza(c1)
    F.yaz_json(out / "BITTI" / f"{lid}.json", dict(ilan=lid, plan_damga=a.plan_damga, kosu=a.kosu, ts_utc=F.simdi(),
                                                    sonra_inv_sha=i1["inv_sha"], sonra_ozet_sha=i1["ozet_sha"], baglar=i1["baglar"],
                                                    ru_ozet_sha=i1["ru_ozet_sha"], pers_sha=i1["pers_sha"]))
    (out / "YARIM" / f"{lid}.json").unlink()
    F.drive_kayit(a.kayit_uzak, ilan_dir, lid)
    return "PASS", neden


# ---------------------------------------------------------------- kosu
def calistir(api, shop, a):
    out = Path(a.out)
    (out / "ilanlar").mkdir(parents=True, exist_ok=True)
    yazim = not a.kuru
    adh = ad_kapisi()
    if adh:
        raise SystemExit(f"DUR: yeni ad kapisi: {adh}")
    hat = hat_kapisi(a.hat_kok)
    if yazim and hat:
        raise SystemExit(f"DUR: siparis hatti (main) yeni adlari kabul etmiyor; ad yazimi reddedildi: {hat}")
    L = F.ilan_listesi(a)
    plan = F.plan_yukle(a.plan, a.plan_damga) if yazim else None
    if yazim:
        g = plan["girdiler"]
        if g.get("esleme") != ESLEME or g.get("ilanlar") != L:
            raise SystemExit("DUR: kuru plan girdileri (esleme / ilan listesi) bu kosuyla ayni degil; yazim yok")
        if a.tek:
            if a.tek not in L:
                raise SystemExit("DUR: --tek ilani ilan listesinde degil")
            L = [a.tek]
        if len(L) > 1:
            F.pilot_kapisi(a.pilot_rapor, a.plan_damga, L, a.pilot_onay)
    t0 = a.t0 or time.time()
    satir, girdi_ilan, dur = [], {}, None
    durum_dir = Path(a.durum_dir) if a.durum_dir else None
    api.get(f"/shops/{shop}")   # kalan kota basligi ilk ilandan once bilinsin
    for n, lid in enumerate(L, 1):
        s = dict(ilan=lid, durum="", neden=[], ren_n=None, aciklama_say=None)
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
                c = F.oku(api, shop, lid)
                bs = F.bitti_sorun(c, json.loads(bp.read_text(encoding="utf-8")))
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
                c = F.oku(api, shop, lid)
                F.yaz_json(ilan_dir / "KURU_ONCE.json", dict(ilan=lid, ts_utc=F.simdi(), **c))
                k, h = ilan_degerlendir(c)
                s.update(ren_n=k["ren_n"], aciklama_say=k["aciklama_say"], size_parantez=k["size_parantez"], durum="HATA" if h else "HAZIR",
                         neden=h or [f"{k['ren_n']} / {k['urun_n']} urunde Format adi yeni" + (
                             "; aciklama " + ", ".join(f"{e} {x}" for e, x in k["aciklama_say"].items() if x) if k["aciklama_yeni_sha"] else "")])
                girdi_ilan[lid] = dict(k, durum=s["durum"])
                continue
            pk = (plan["girdiler"].get("ilan") or {}).get(lid) or {}
            if pk.get("durum") != "HAZIR":
                s.update(durum="ATLANDI", neden=[f"kuru planda HAZIR degil ({pk.get('durum') or 'degerlendirilmedi: KALAN'}); okunmadi, yazilmadi"])
                continue
            s["ren_n"], s["aciklama_say"] = pk.get("ren_n"), pk.get("aciklama_say")
            d, neden = yaz_ilan(api, shop, lid, pk, a, ilan_dir, out)
            s.update(durum=d, neden=neden)
            if d in ("FAIL", "HATA"):
                dur = f"onceki ilan {lid} {d}"
            elif d == "KALAN":
                dur = neden[0]
        except (SystemExit, Exception, F.Kesinti) as e:   # noqa: BLE001
            s.update(durum="FAIL" if yazim and (out / "YARIM" / f"{lid}.json").is_file() else "HATA",
                     neden=[f"istisna {type(e).__name__}: {str(e)[:400]}"])
            if yazim or isinstance(e, F.Kesinti):
                dur = f"onceki ilan {lid} {s['durum']}" + (" (kesinti)" if isinstance(e, F.Kesinti) else "")
        finally:
            s["istek"] = api.calls - c_n
            g = time.time() - t0
            log(f"[{n}/{len(L)}] {100 * n // len(L)}% gecen {g:.0f}s kalan ~{g / n * (len(L) - n):.0f}s | {lid} {s['durum']} "
                f"| {'; '.join(s['neden'])[:200]} | kota {api.remaining}")
    return satir, girdi_ilan, hat


def rapor(a, satir, girdi_ilan, hat, api):
    out = Path(a.out)
    say = {}
    for s in satir:
        say[s["durum"]] = say.get(s["durum"], 0) + 1
    tamam = all(s["durum"] in (("HAZIR", "ZATEN") if a.kuru else ("PASS", "ZATEN")) for s in satir) and bool(satir)
    toplam = {e: sum((s.get("aciklama_say") or {}).get(e) or 0 for s in satir) for e in ESLEME}
    R = dict(mod="kuru" if a.kuru else "yazim", kosu=a.kosu, esleme=ESLEME, sayim=say, durum="PASS" if tamam else "FAIL",
             istek=api.calls, kota_son=api.remaining, siparis_hatti_kapisi=hat or "PASS", aciklama_degisim_toplam=toplam,
             yazima_hazir=bool(tamam and not hat), size_parantez_ilan=sum(1 for s in satir if s.get("size_parantez")), ilanlar=satir)
    if a.kuru:
        girdiler = dict(esleme=ESLEME, ilanlar=[s["ilan"] for s in satir], ilan=girdi_ilan)
        R["plan_damga"] = f"{a.kosu}_{F.sha(girdiler)[:12]}"
        F.yaz_json(out / PLAN_AD, dict(plan_damga=R["plan_damga"], kosu=a.kosu, girdiler=girdiler))
    else:
        R["plan_damga"] = a.plan_damga
    F.yaz_json(out / "RAPOR.json", R)
    md = [f"# FORMAT_ADLARI {R['mod']} {a.kosu}", "",
          f"Esleme {ESLEME} | durum {R['durum']} | sayim {say} | istek {api.calls} | kalan kota {api.remaining} | plan_damga {R['plan_damga']}", "",
          f"Siparis hatti kapisi (main): {'PASS' if not hat else 'FAIL: ' + '; '.join(hat)} | YAZIMA HAZIR: {'EVET' if R['yazima_hazir'] else 'HAYIR'}", "",
          f"Parantezli Size degeri olan ilan: {R['size_parantez_ilan']} (PUT kabulu pilotta olculur)", "",
          f"Aciklama degisim toplami: {toplam}", "",
          "| ilan | durum | yeni adli urun | neden |", "|---|---|---|---|"]
    md += [f"| {s['ilan']} | {s['durum']} | {s.get('ren_n')} | {'; '.join(s['neden'])[:300].replace('|', '/')} |" for s in satir]
    (out / "RAPOR.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    log(f"OZET durum {R['durum']} sayim {say} hat {'PASS' if not hat else 'FAIL'} istek {api.calls} kota {api.remaining} plan_damga {R['plan_damga']}")
    return 0 if tamam else 1


def arglar(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--ilanlar", default="")
    ap.add_argument("--hat-kok", default="")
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
    return a


def main(argv=None):
    a = arglar(argv)
    if __name__ == "__main__":
        for x in (signal.SIGINT, signal.SIGTERM):
            signal.signal(x, F._sinyal)
    from etsy_common import Etsy, TokenStore, mask
    k_, s_ = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    mask(k_); mask(s_)
    store = TokenStore(os.environ["TOKEN_FILE"], k_, s_)
    store.refresh = F.korumali(store.refresh)
    if store.needs_refresh():
        store.refresh()
    api = Etsy(store)
    if a.kuru:
        from yd_envanter_oku import salt_okur
        salt_okur(api)
    satir, girdi_ilan, hat = calistir(api, os.environ["ETSY_SHOP_ID"], a)
    return rapor(a, satir, girdi_ilan, hat, api)


if __name__ == "__main__":
    sys.exit(main())
