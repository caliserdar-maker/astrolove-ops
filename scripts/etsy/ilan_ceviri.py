#!/usr/bin/env python3
"""ILAN CEVIRILERI (Serdar 7 Ara 2026, KARARLAR_20261206_137: "magazadaki tum ilanlarin farkli dillerde cevirileri de olacak").

Modlar:
  --denetim   SALT OKUMA (Etsy'ye yazim YOK). Tum aktif ilanlar (GET /shops/{shop}/listings?state=active, 100'luk sayfa) + her ilan
              x 9 dil GET /shops/{shop}/listings/{id}/translations/{dil} (404 = ceviri yok). Cikti: <out>/DENETIM.json (EN + ceviri
              metinleri; yalniz herkese acik ilan meta verisi), <out>/DENETIM.csv (ilan x dil bulgulari), <out>/OZET.json.
  --yaz pilot|hepsi  ETSY'YE YAZAR (yalniz PUT /shops/{shop}/listings/{id}/translations/{dil}); ortam ILAN_CEVIRI_ONAY=ILAN_CEVIRI_<MOD>.
              Veri data/ilan_ceviri/CEVIRI_<dil>.json (MANIFEST kanonik sha; RU ayrica Merkez onayli sha, KARARLAR_20261216_14). Ilan basina: canli EN manifestle birebir
              (degilse DUR), PUT'tan ONCE tum diller ceviri_kapi (16 Ara inceleme O2/O3), dil basina yedek GET + PUT (artwork_kabul icinde; ortak istemci kapilari) + birebir geri okuma, sonda state active.
              Ilk FAIL'de DUR; durum.json ile kaldigi yerden.
Kota: kalan < KOTA_TABAN (10) ya da tahmini kalan istek + 10'dan azsa DUR. Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE.
Kullanim: ilan_ceviri.py --denetim --out OUT [--en-fazla N] | --yaz pilot|hepsi --out OUT [--diller de,fr] [--durum durum.json] [--en-fazla N]"""
import argparse
import csv
import html
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

DILLER = ["de", "fr", "es", "it", "nl", "sv", "pl", "ja", "ru"]
KOTA_TABAN = 10

# Fiziksel ilan cevirisinde kaldirilmis dijital / Format seceneginden soz eden ifadeler (KARARLAR_20261206_104)
DIJITAL_IZ = {
    "de": [r"digital", r"download", r"\bformat\b"], "fr": [r"num[ée]rique", r"t[ée]l[ée]charg", r"\bformat\b"],
    "es": [r"digital", r"descarg", r"\bformato\b"], "it": [r"digital", r"scaric", r"\bformato\b"],
    "nl": [r"digita", r"download", r"\bformaat\b"], "sv": [r"digital", r"nedladd", r"ladda ner", r"\bformat\b"],
    "pl": [r"cyfrow", r"pobra", r"pobier", r"\bformat\b"], "ja": [r"デジタル", r"ダウンロード", r"形式"],
    "ru": [r"цифров", r"скача", r"загруз", r"\bформат\b"],
}
# Dijital ilan cevirisinde fiziksel urunden (poster, kargo, kagit) soz eden ifadeler (KARARLAR_20261206_118)
FIZIKSEL_IZ = {
    "de": [r"poster", r"versand", r"verschick", r"papier"], "fr": [r"affiche", r"poster", r"exp[ée]di", r"livr", r"papier"],
    "es": [r"p[óo]ster", r"env[íi]o", r"enviamos el p", r"papel"], "it": [r"poster", r"spedi", r"carta"],
    "nl": [r"poster", r"verzend", r"verzonden", r"papier"], "sv": [r"poster", r"affisch", r"frakt", r"skickas", r"papper"],
    "pl": [r"plakat", r"wysy[łl]k", r"papier"], "ja": [r"ポスター", r"発送", r"配送", r"用紙"],
    "ru": [r"постер", r"плакат", r"доставк", r"отправ", r"бумаг"],
}
# Onayli (7 Ara + 16 Ara) degismeyen govdede, urunle CELISMEYEN ama iz desenine takilan TAM cumleler (16 Ara inceleme D3): yalniz bu
# cumleler birebir gecerse iz aramasindan cikarilir (olumsuz cumle "nothing is shipped", ARTWORK NOTE "digital mockups", nl formaat = boyut).
ONAYLI_IZ_CUMLE = {
    ("de", "dijital"): ["⭐ Es wird nichts verschickt."],
    ("de", "fiziksel"): ["Die Raum- und Rahmenfotos sind digitale Mockups zur Präsentation."],
    ("fr", "dijital"): ["APERÇU ET LIVRAISON", "Les fichiers numériques ne peuvent pas être retournés une fois livrés.", "⭐ Rien n'est expédié."],
    ("fr", "fiziksel"): ["Les photos d'intérieur et de cadre sont des maquettes numériques pour la présentation."],
    ("es", "fiziksel"): ["Las fotos de la habitación y del marco son maquetas digitales para mostrar el diseño."],
    ("it", "dijital"): ["⭐ Non viene spedito nulla."],
    ("it", "fiziksel"): ["Le foto dell'ambiente e della cornice sono mockup digitali a scopo illustrativo."],
    ("nl", "fiziksel"): ["De foto's van de kamer en de lijst zijn digitale mockups ter presentatie.", "⭐ Kies een kleur en een formaat."],
    ("sv", "dijital"): ["⭐ Inget skickas med post."],
    ("sv", "fiziksel"): ["Bilderna på rum och ramar är digitala mockups för visning."],
    ("pl", "fiziksel"): ["Zdjęcia wnętrz i ram to cyfrowe wizualizacje (mockupy) służące do prezentacji."],
    ("ja", "dijital"): ["⭐ 配送はありません。"],
    ("ja", "fiziksel"): ["お部屋や額縁の写真は、展示用のデジタルモックアップです。"],
    ("ru", "dijital"): ["Мы отправим вам предпросмотр в Etsy Messages в течение 12 часов.", "⭐ Ничего не отправляется по почте."],
    ("ru", "fiziksel"): ["Фото интерьера и рам это цифровые макеты для демонстрации."],
}
SAYI = re.compile(r"(?<![\d.,])\d{1,3}(?![\d])")


def norm(t):
    return html.unescape(t or "").replace("\r\n", "\n")


def ilan_turu(x):
    t = (x.get("listing_type") or "").lower()
    if t in ("download", "digital"):
        return "dijital"
    if t == "physical":
        return "fiziksel"
    return "dijital" if x.get("type") == "download" else "fiziksel"


def sayilar(t):
    return sorted(set(SAYI.findall(t or "")), key=int)


def bul(desenler, metin):
    m = []
    for d in desenler:
        for g in re.finditer(d, metin or "", re.I):
            s = max(0, g.start() - 30)
            m.append((metin[s:g.end() + 30]).replace("\n", " "))
            break
    return m


def degerlendir(ilan, dil, tr):
    """-> dict bulgu (ceviri yoksa durum=YOK). Saf fonksiyon (ag yok)."""
    if not tr:
        return {"durum": "YOK", "bulgu": "ceviri yok"}
    b = []
    t_desc, t_title, t_tags = norm(tr.get("description")), norm(tr.get("title")), tr.get("tags") or []
    if not t_title.strip():
        b.append("baslik bos")
    if not t_desc.strip():
        b.append("aciklama bos")
    if not t_tags:
        b.append("etiket yok")
    if len(t_tags) > 13 or any(len(x) > 20 for x in t_tags):
        b.append("etiket sinir disi")
    t_iz = t_desc
    for c in ONAYLI_IZ_CUMLE.get((dil, ilan["tur"]), []):
        t_iz = t_iz.replace(c, "")
    if ilan["tur"] == "fiziksel":
        iz = bul(DIJITAL_IZ.get(dil, []), t_iz + "\n" + t_title + "\n" + " | ".join(t_tags))
        if iz:
            b.append("fizikselde dijital/format izi: " + " | ".join(iz))
    else:
        iz = bul(FIZIKSEL_IZ.get(dil, []), t_iz + "\n" + t_title + "\n" + " | ".join(t_tags))
        if iz:
            b.append("dijitalde poster/kargo izi: " + " | ".join(iz))
    en_s, tr_s = sayilar(ilan["description"]), sayilar(t_desc)
    eksik, fazla = [s for s in en_s if s not in tr_s], [s for s in tr_s if s not in en_s]
    if eksik or fazla:
        b.append(f"sayi farki EN-de-yok:{','.join(eksik)} ceviride-fazla:{','.join(fazla)}")
    en_p = len([p for p in ilan["description"].split("\n\n") if p.strip()])
    tr_p = len([p for p in t_desc.split("\n\n") if p.strip()])
    if abs(en_p - tr_p) > 1:
        b.append(f"paragraf sayisi EN {en_p} / ceviri {tr_p}")
    if t_desc.strip() == ilan["description"].strip():
        b.append("aciklama EN ile ayni (cevrilmemis)")
    return {"durum": "UYUMSUZ" if b else "UYUMLU_GORUNUYOR", "bulgu": " ; ".join(b)}


def kota(api, gerek=0):
    if api.remaining is not None and int(api.remaining) < max(KOTA_TABAN, gerek + 10):
        raise SystemExit(f"DUR: kota {api.remaining} < {max(KOTA_TABAN, gerek + 10)}")


def denetim(api, shop, out, en_fazla=None):
    ilanlar, ofs, toplam = [], 0, None
    while True:
        d = api.get(f"/shops/{shop}/listings", params={"state": "active", "limit": 100, "offset": ofs}) or {}
        kota(api)
        toplam = d.get("count", toplam)
        r = d.get("results") or []
        for x in r:
            ilanlar.append({"listing_id": str(x.get("listing_id")), "tur": ilan_turu(x), "listing_type": x.get("listing_type"),
                            "title": norm(x.get("title")), "tags": x.get("tags") or [], "description": norm(x.get("description")),
                            "language": x.get("language"), "shop_section_id": x.get("shop_section_id")})
        ofs += len(r)
        if not r or ofs >= (toplam or 0):
            break
    if len(ilanlar) != toplam or len({x["listing_id"] for x in ilanlar}) != len(ilanlar):
        raise SystemExit(f"DUR: okunan {len(ilanlar)} != Etsy count {toplam} ya da tekrar var")
    hedef = ilanlar[:en_fazla] if en_fazla else ilanlar
    kota(api, len(hedef) * len(DILLER))
    satirlar = []
    for i, il in enumerate(hedef, 1):
        il["ceviri"] = {}
        for dil in DILLER:
            tr = api.get(f"/shops/{shop}/listings/{il['listing_id']}/translations/{dil}", ok404=True)
            kota(api, (len(hedef) - i) * len(DILLER))
            tr = tr if isinstance(tr, dict) and (tr.get("title") or tr.get("description")) else None
            il["ceviri"][dil] = ({"title": norm(tr.get("title")), "description": norm(tr.get("description")), "tags": tr.get("tags") or []}
                                 if tr else None)
            dg = degerlendir(il, dil, il["ceviri"][dil])
            satirlar.append({"listing_id": il["listing_id"], "tur": il["tur"], "baslik_en": il["title"][:80], "dil": dil,
                             "durum": dg["durum"], "etiket_sayisi": len((tr or {}).get("tags") or []), "bulgu": dg["bulgu"]})
        if i % 20 == 0:
            print(f"ilerleme {i}/{len(hedef)} istek {api.calls} kalan {api.remaining}", flush=True)
    (out / "DENETIM.json").write_text(json.dumps(hedef, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(out / "DENETIM.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(satirlar[0].keys()) if satirlar else ["listing_id"])
        w.writeheader()
        w.writerows(satirlar)
    say = {}
    for s in satirlar:
        k = f"{s['tur']}/{s['dil']}/{s['durum']}"
        say[k] = say.get(k, 0) + 1
    oz = {"etsy_count": toplam, "denetlenen": len(hedef),
          "tur": {t: sum(1 for x in hedef if x["tur"] == t) for t in ("fiziksel", "dijital")},
          "listing_type": sorted({str(x["listing_type"]) for x in hedef}), "sayim": dict(sorted(say.items())),
          "istek": api.calls, "kota_kalan": api.remaining}
    (out / "OZET.json").write_text(json.dumps(oz, ensure_ascii=False, indent=1), encoding="utf-8")
    print("OZET", json.dumps(oz, ensure_ascii=False))
    return oz


# ------------------------------------------------------------------ YAZIM (E asamasi; Serdar onayi oturumda, KARARLAR_20261206_137/141/143)
VERI = pathlib.Path(__file__).resolve().parents[2] / "data" / "ilan_ceviri"
# 16 Ara 2026 ceviri yenileme (Serdar 12 Ara kurali: once TEK ilan pilot): 1 fiziksel poster (Pisces/Scorpio, pod78; RU poster kapisini da sinar)
PILOT = ("4570205473",)
# KARARLAR_20261216_14 (Serdar 16 Ara): RU dahil hicbir dilde Lena onayi beklenmez. 16 Ara inceleme O1: RU icerigi yine sabitlenir;
# sabit = PR #162'de bagimsiz incelemeden (PASS) gecen CEVIRI_ru.json kanonik sha'si (Merkez onayli). RU dosyasi degisirse bu sabit
# ancak yeni bagimsiz inceleme + Merkez onayiyla degisir. RU_YASAK + ru_yazim_kapisi (ortak istemci) aynen surer.
RU_ONAY_KANONIK = "0fe5312f6179ecd65a5b0b99e7a5a524c319d39e429295a69257ce384c22b42d"   # CEVIRI_ru.json (PR #162, Merkez 16 Ara)
# 16 Ara inceleme O2: yazim aninda tum dillerde kalite kapilari (uretecteki kapilarin depodaki karsiligi; METIN_KESIN UYARI modundan bagimsiz DUR)
YASAK_CEVIRI = re.compile(r"premium|long[- ]?lasting|hahnem|gicl[ée]e|museum|copyright|trademark|exclusive|one of a kind|\bKI\b|\bIA\b|"
                          r"\bAI\b|\bИИ\b|intelligen|人工知能|sztuczn|artificia|künstlich|[\u2014\u2013]|преми|стойк|долговеч|"
                          r"\bawards?\b|\bstandees?\b|\bplaques?\b|\btroph|\btrofe|\bAufsteller|\bAuszeichnung|\butm[äa]rkelse|\bnagrod|наград|アワード", re.I)
ETIKET_KAR = re.compile(r"^[\w\s\-'™©®]+$")


def ceviri_kapi(dil, tur, h, en_L):
    """Tek ceviri satiri (h: title/description/tags) + canli EN ilan (en_L) -> hata listesi (bos = PASS). Ag yok.
    Baslik 1..140; etiket sayisi = canli EN etiket sayisi, her biri <=20, izinli karakter, tekrar yok; yer tutucu yok; YASAK_CEVIRI;
    etsy_common.METIN_KESIN (KESIN sinif); RU'da RU_YASAK; ARTWORK NOTE beyani (artwork_kabul baglami); degerlendir: sayi, paragraf,
    cevrilmemis, fiziksel/dijital izi (onayli tam cumleler haric)."""
    import etsy_common as E
    e = []
    t, d, tg = h.get("title") or "", h.get("description") or "", list(h.get("tags") or [])
    en_tags = list(en_L.get("tags") or [])
    if not t.strip() or len(t) > 140:
        e.append(f"baslik uzunlugu {len(t)}")
    if len(tg) != len(en_tags) or len(set(tg)) != len(tg) or any(len(x) > 20 or not ETIKET_KAR.match(x) for x in tg):
        e.append(f"etiket {len(tg)}/{len(en_tags)} (tekrar / >20 / karakter)")
    hepsi = "\n".join([t, d, " | ".join(tg)])
    if re.search(r"\{[A-Za-z]+\}", hepsi):
        e.append("yer tutucu")
    m = YASAK_CEVIRI.search(hepsi)
    if m:
        e.append(f"yasak ifade {m.group(0)!r}")
    for ad, sinif, rx in E._METIN_RX:
        m = rx.search(hepsi)
        if sinif == "KESIN" and m:
            e.append(f"METIN_KESIN {ad}: {m.group(0)!r}")
    if dil == "ru" and E.RU_YASAK.search(hepsi):
        e.append(f"RU_YASAK {E.RU_YASAK.search(hepsi).group(0)!r}")
    with E.artwork_kabul():
        if not E.beyan_var(d, dil):
            e.append("ARTWORK NOTE beyani yok")
    dg = degerlendir({"tur": tur, "description": norm(en_L.get("description"))}, dil, {"title": t, "description": d, "tags": tg})
    if dg["durum"] != "UYUMLU_GORUNUYOR":
        e.append(dg["bulgu"])
    return e


def ilan_istek(n_dil):
    """Ilan basina EN KOTU istek: ilan GET + son state GET + dil basina (yedek GET + PUT en cok 3 gonderim (5xx) + 3 geri okuma GET).
    Ilan baslamadan kalan >= bu + 10 olmali (kota bitince ilan yarida kalmaz; inceleme O2)."""
    return 2 + n_dil * 7


def kilitli_istemci(store, yazim):
    """Ortak istemci (etsy_common.Etsy; tum kapilar aynen) + yazma izin listesi: yazim=False -> hic yazma yok (denetim);
    yazim=True -> yalniz PUT /shops/{shop}/listings/{id}/translations/<9 dil>. Baska her yazma istegi gonderilmeden DUR."""
    from etsy_common import Etsy

    class CeviriKilit(Etsy):
        def _call(self, method, path, *a, **k):
            m = str(method).upper()
            if m not in ("GET", "HEAD", "OPTIONS"):
                ok = yazim and m == "PUT" and re.fullmatch(r"/shops/\d+/listings/\d+/translations/(%s)" % "|".join(DILLER), str(path))
                if not ok:
                    raise SystemExit(f"DUR: izin listesi disi yazma {m} {path}")
            return super()._call(method, path, *a, **k)

        def post_file(self, path, *a, **k):
            raise SystemExit(f"DUR: izin listesi disi yazma POST(file) {path}")
    return CeviriKilit(store)


def kanonik_sha(obj):
    return __import__("hashlib").sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def ozet(t):
    return __import__("hashlib").sha256((t or "").encode("utf-8")).hexdigest()


def veri_yukle(diller, kok=None):
    """MANIFEST + CEVIRI_<dil>.json; her dosyanin kanonik sha'si manifestle ayni olmali, degilse DUR (RU dahil; KARARLAR_20261216_14)."""
    kok = pathlib.Path(kok or VERI)
    man = json.loads((kok / "MANIFEST.json").read_text(encoding="utf-8"))
    out = {}
    for dil in diller:
        if dil not in DILLER:
            raise SystemExit(f"DUR: tanimsiz dil {dil}")
        js = json.loads((kok / f"CEVIRI_{dil}.json").read_text(encoding="utf-8"))
        s = kanonik_sha(js)
        if s != man["dosya"].get(f"CEVIRI_{dil}.json"):
            raise SystemExit(f"DUR: CEVIRI_{dil}.json sha manifestle ayni degil")
        if dil == "ru" and s != RU_ONAY_KANONIK:
            raise SystemExit("DUR: CEVIRI_ru.json Merkez onayli (incelenmis) surum degil (RU_ONAY_KANONIK)")
        out[dil] = {x["listing_id"]: x for x in js}
    return man, out


def ayni(tr, hedef):
    return (isinstance(tr, dict) and norm(tr.get("title")) == hedef["title"] and norm(tr.get("description")) == hedef["description"]
            and sorted(tr.get("tags") or []) == sorted(hedef["tags"]))     # etiket sirasiz, harf birebir (inceleme D2)


def ilan_yaz(api, shop, lid, diller, veri, man, bekle=10, yedekler=None, satirlar=None, yedek_yol=None):
    """Tek ilan, tum diller. EN canli metni manifestteki (taslagin dayandigi) EN ile birebir degilse yazmadan DUR (son okuma farki).
    yedekler / satirlar disaridan verilir ve yerinde doldurulur: yarida kalan ilanin yedegi de kalir; yedek her PUT'TAN ONCE
    yedek_yol'a (YEDEK.json) yazilir (inceleme O1). -> (satirlar, yedek). Ilk FAIL'de SystemExit (cagiran durum dosyasini yazar)."""
    import etsy_common as E
    api.kota_kapisi(f"ilan {lid}")
    L = api.get(f"/listings/{lid}") or {}
    kota(api, ilan_istek(len(diller)))          # ilk GET'ten SONRA: kalan dolu, ilk PUT'tan once (inceleme v2: remaining None ise kapi bos gecerdi)
    en = man["en"].get(lid)
    if not en:
        raise SystemExit(f"DUR: ilan {lid} manifestte yok")
    if L.get("state") != "active":
        raise SystemExit(f"DUR: ilan {lid} state {L.get('state')} (yalniz active yazilir)")
    if (ozet(norm(L.get("title"))) != en["title"] or ozet(norm(L.get("description"))) != en["description"]
            or ozet(",".join(L.get("tags") or [])) != en["tags"]):
        raise SystemExit(f"DUR: ilan {lid} canli EN metni taslagin dayandigi EN'den farkli (son okuma farki); yazim yok")
    # 16 Ara inceleme O2/O3: HIC PUT gondermeden once tum dillerin kapisi; biri FAIL ise ilan yarim kalmaz, yazim yok
    hata = []
    for dil in diller:
        h = veri[dil].get(lid)
        if not h:
            raise SystemExit(f"DUR: ilan {lid} {dil} ceviri yok")
        hata += [f"{dil}: {x}" for x in ceviri_kapi(dil, ilan_turu(L), h, L)]
    if hata:
        raise SystemExit(f"DUR: ilan {lid} ceviri kapisi (PUT oncesi, hic yazim yok): " + " | ".join(hata[:6]))
    satir = satirlar if satirlar is not None else []
    yedekler = yedekler if yedekler is not None else {}
    yedek = yedekler.setdefault(lid, {})
    for dil in diller:
        h = veri[dil].get(lid)
        if not h:
            raise SystemExit(f"DUR: ilan {lid} {dil} ceviri yok")
        yol = f"/shops/{shop}/listings/{lid}/translations/{dil}"
        once = api.get(yol, ok404=True) or {}
        yedek[dil] = {"title": once.get("title"), "description": once.get("description"), "tags": once.get("tags")}
        if yedek_yol:                                             # PUT'tan ONCE diske
            pathlib.Path(yedek_yol).write_text(json.dumps(yedekler, ensure_ascii=False, indent=1), encoding="utf-8")
        if ayni(once, h):
            satir.append({"listing_id": lid, "dil": dil, "durum": "ATLA (zaten ayni)"})
            continue
        if dil == "ru" and lid in {str(int(x)) for x in E.poster_idler()}:
            E.RU_POSTER_IZIN[lid] = E.ozet(h["description"])     # manifest sha'li RU dosyasi (veri_yukle kapisi) -> RU kapisi izni
        with E.artwork_kabul():
            api.put(yol, {"title": h["title"], "description": h["description"], "tags": ",".join(h["tags"])})
        ok, son = False, None
        for d in range(3):                      # tek okuma bayat olabilir (kupa_ru B68): 3 deneme
            if d:
                __import__("time").sleep(bekle)
            son = api.get(yol, ok404=True)
            if ayni(son, h):
                ok = True
                break
        satir.append({"listing_id": lid, "dil": dil, "durum": "PASS" if ok else "FAIL"})
        if not ok:
            s = son if isinstance(son, dict) else {}
            print(f"geri okuma farki {lid} {dil}: baslik {norm(s.get('title')) == h['title']} aciklama {norm(s.get('description')) == h['description']} "
                  f"etiket okunan {s.get('tags')} beklenen {h['tags']}", flush=True)
            raise SystemExit(f"DUR: ilan {lid} {dil} geri okuma birebir degil")
    st = (api.get(f"/listings/{lid}") or {}).get("state")
    if st != "active":
        satir.append({"listing_id": lid, "dil": "-", "durum": f"FAIL state {st}"})
        raise SystemExit(f"DUR: ilan {lid} yazim sonrasi state {st}")
    return satir, yedek


def yaz(api, shop, out, ids, diller, veri_kok=None, durum_yol=None, bekle=10, en_fazla=None, pilot_sart=False):
    man, veri = veri_yukle(diller, veri_kok)
    if durum_yol:
        if not pathlib.Path(durum_yol).exists():
            raise SystemExit(f"DUR: durum dosyasi yok {durum_yol}")
        durum = json.loads(pathlib.Path(durum_yol).read_text(encoding="utf-8"))
        if durum.get("diller") != list(diller):                  # inceleme O4: farkli dil listesiyle devam sessiz bosluk birakir
            raise SystemExit(f"DUR: durum.json dilleri {durum.get('diller')} != bu kosu {list(diller)}")
    else:
        durum = {"diller": list(diller), "tamam": []}
    if pilot_sart and not all(p in durum["tamam"] for p in PILOT):   # inceleme D3: hepsi yalniz pilot PASS'ten sonra
        raise SystemExit("DUR: hepsi modu icin pilot kosusunun durum.json'unda pilot ilan PASS olmali (--durum)")
    sonuc, yedekler, t0 = [], {}, __import__("time").time()
    hedef = [i for i in ids if i not in durum["tamam"]]
    hedef = hedef[:en_fazla] if en_fazla else hedef          # parti: tamamlananlar cikarildiktan SONRA (sonraki parti ilerler)
    out.mkdir(parents=True, exist_ok=True)
    try:
        for n, lid in enumerate(hedef, 1):
            ilan_yaz(api, shop, lid, diller, veri, man, bekle, yedekler=yedekler, satirlar=sonuc, yedek_yol=out / "YEDEK.json")
            durum["tamam"].append(lid)
            gecen = __import__("time").time() - t0
            print(f"ilan {n}/{len(hedef)} {lid} PASS | gecen {gecen:.0f} sn | kalan ~{gecen / n * (len(hedef) - n):.0f} sn | kota {api.remaining}", flush=True)
    finally:
        out.mkdir(parents=True, exist_ok=True)
        (out / "YEDEK.json").write_text(json.dumps(yedekler, ensure_ascii=False, indent=1), encoding="utf-8")
        (out / "durum.json").write_text(json.dumps(durum, ensure_ascii=False, indent=1), encoding="utf-8")
        with open(out / "SONUC.csv", "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["listing_id", "dil", "durum"])
            w.writeheader()
            w.writerows(sonuc)
        print("OZET", json.dumps({"ilan_tamam": len(hedef) and sum(1 for i in hedef if i in durum["tamam"]), "satir": len(sonuc), "istek": api.calls, "kota_kalan": api.remaining}))
    return sonuc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--denetim", action="store_true")
    ap.add_argument("--yaz", choices=["pilot", "hepsi"])
    ap.add_argument("--diller", default=",".join(DILLER))
    ap.add_argument("--durum", default=None, help="onceki kosunun durum.json'u (tamam ilanlar atlanir)")
    ap.add_argument("--out", default="_out")
    ap.add_argument("--en-fazla", type=int, default=None)
    a = ap.parse_args()
    if bool(a.denetim) == bool(a.yaz):
        raise SystemExit("tam olarak biri: --denetim | --yaz pilot|hepsi")
    if a.yaz and os.environ.get("ILAN_CEVIRI_ONAY") != f"ILAN_CEVIRI_{a.yaz.upper()}":
        raise SystemExit("DUR: yazim onayi yok (ILAN_CEVIRI_ONAY)")
    from etsy_common import TokenStore, mask
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    mask(k)
    mask(s)
    store = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    api, shop = kilitli_istemci(store, bool(a.yaz)), os.environ["ETSY_SHOP_ID"]
    if a.denetim:
        denetim(api, shop, out, a.en_fazla)
        return
    diller = [x.strip() for x in a.diller.split(",") if x.strip()]
    if a.yaz == "pilot":
        ids = list(PILOT)
    else:
        man = json.loads((VERI / "MANIFEST.json").read_text(encoding="utf-8"))
        ids = list(PILOT) + [i for i in sorted(man["en"]) if i not in PILOT]   # pilotlar ATLA (zaten ayni) ile gecer
    yaz(api, shop, out, ids, diller, durum_yol=a.durum, en_fazla=a.en_fazla, pilot_sart=(a.yaz == "hepsi"))


if __name__ == "__main__":
    main()
