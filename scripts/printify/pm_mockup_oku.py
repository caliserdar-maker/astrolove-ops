#!/usr/bin/env python3
"""PM: Printify urun gorseli (mockup) SALT OKUMA (Genel Merkez gorev PM, 19 Ara 2026; KARARLAR_20261219_21, Asama 1).
YALNIZ GET. Urun olusturma / guncelleme / yayin / siparis / yukleme YOK. Etsy'ye dokunmaz.
Istek altyapisi kolye_katalog.py'den (YALNIZ GET, tam eslesme izin listesi, 30x takip yok, 401/403 DUR, 429 en cok 4 deneme).
Izin listesi burada DARALTILIR/GENISLETILIR: magaza listesi, magaza urunleri (liste), siparis listesi, katalog 282 ve ilgili blueprint'ler.

Siparis verisi: YALNIZ su alanlar saklanir (musteri adi, adres, e-posta, telefon SAKLANMAZ; ham yanit diske yazilmaz):
  id, created_at, status, line_items[].{product_id, blueprint_id, print_provider_id, variant_id, quantity, metadata.variant_label,
  metadata.country, metadata.title}
Gorsel indirme: yalniz images.printify.com / images-api.printify.com (https), Authorization BASLIGI YOK, en cok AZAMI_GORSEL dosya,
dosya basi en cok 15 MB. Kaynak: (a) magazadaki poster/print urunlerinin Printify mockup'lari, (b) katalog 282 urun fotolari.

Kullanim: pm_mockup_oku.py <cikti>   env PRINTIFY_API_KEY (zorunlu). Cikti: ozet.json, URUNLER.csv, SIPARIS_SATIR.csv, BOY_SAGLAYICI.csv,
           GORSEL.csv, gorsel/*.jpg|png, RAPOR.md, _istekler.json."""
import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kolye_katalog as K  # noqa: E402

K.UA = "AstroLoveArt-mockup-okuma"
K.PY_IZIN = [
    r"/v1/shops\.json",
    r"/v1/shops/\d+/products\.json",
    r"/v1/shops/\d+/orders\.json",
    r"/v1/catalog/blueprints/\d+\.json",
    r"/v1/catalog/blueprints/\d+/print_providers\.json",
    r"/v1/catalog/blueprints/\d+/print_providers/\d+/variants\.json",
]
K.AZAMI_TAHMIN = 400
AZAMI_GORSEL = 70
GORSEL_HOST = {"images.printify.com", "images-api.printify.com"}
AZAMI_BAYT = 15 * 1024 * 1024
POSTER_RX = re.compile(r"poster|print|wall art|canvas", re.I)
ZORUNLU_BP = [282]
SIPARIS_SAYFA = 40          # en cok 40 sayfa x 10


def L(x):
    return K.liste(x)


def D(x):
    return K.sozluk(x)


def sayfali(yol, anahtar, limit, azami_sayfa):
    out, sayfa = [], 1
    while sayfa <= azami_sayfa:
        k, j = K.get(yol, anahtar, {"limit": limit, "page": sayfa})
        if k != 200:
            K.log(f"UYARI {yol} sayfa {sayfa} HTTP {k} {K.kisa(D(j).get('_metin', ''), 160)}")
            return out, False
        veri = L(D(j).get("data"))
        out.extend(veri)
        son = D(j).get("last_page")
        if not veri or (isinstance(son, int) and sayfa >= son):
            return out, True
        sayfa += 1
    return out, False


class YonlendirmeYok(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_GACICI = urllib.request.build_opener(YonlendirmeYok)


def gorsel_indir(url, hedef):
    u = urllib.parse.urlparse(str(url))
    if u.scheme != "https" or u.hostname not in GORSEL_HOST:
        return "izinsiz host"
    req = urllib.request.Request(url, headers={"User-Agent": K.UA}, method="GET")   # Authorization YOK
    try:
        with _GACICI.open(req, timeout=60) as r:
            tip = r.headers.get("Content-Type", "")
            b = r.read(AZAMI_BAYT + 1)
    except Exception as e:  # noqa: BLE001
        return f"hata {type(e).__name__}"
    if len(b) > AZAMI_BAYT:
        return "cok buyuk"
    uz = ".png" if "png" in tip else ".jpg"
    hedef = hedef.with_suffix(uz)
    hedef.write_bytes(b)
    return f"ok {len(b)} {hedef.name}"


def boy_coz(t):
    m = re.search(r"(\d+(?:\.\d+)?)\s*[\"″”']*\s*[x×]\s*(\d+(?:\.\d+)?)\s*[\"″”']*", str(t))
    return f"{m.group(1)}x{m.group(2)}" if m else str(t)


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    cikti = Path(sys.argv[1])
    (cikti / "gorsel").mkdir(parents=True, exist_ok=True)
    anahtar = K.anahtar_al()
    t0 = time.time()
    ozet = {"tarih": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "magazalar": [], "urunler": [], "siparis_satir": [],
            "katalog": {}, "gorsel": []}
    try:
        _oku(cikti, anahtar, ozet)
    finally:
        K.yaz(cikti / "ozet.json", ozet)
        K.yaz(cikti / "_istekler.json", {"istekler": K.ISTEKLER, "http_gonderim": K.GONDERIM[0]})
        _tablolar(cikti, ozet)
        K.log(f"ISTEK {len(K.ISTEKLER)} (yalniz GET) | HTTP {K.GONDERIM[0]} | gorsel {len(ozet['gorsel'])} | {int(time.time() - t0)}s")


def _oku(cikti, anahtar, ozet):  # noqa: C901
    k, shops = K.get("/v1/shops.json", anahtar)
    if k != 200:
        raise SystemExit(f"DUR: magaza listesi HTTP {k}")
    for s in L(shops):
        ozet["magazalar"].append({"id": s.get("id"), "title": s.get("title"), "sales_channel": s.get("sales_channel")})
    K.log(f"MAGAZA {json.dumps(ozet['magazalar'], ensure_ascii=False)}")
    bp_set = set(ZORUNLU_BP)
    for s in ozet["magazalar"]:
        sid = s["id"]
        urunler, tam = sayfali(f"/v1/shops/{sid}/products.json", anahtar, 50, 20)
        K.log(f"MAGAZA {sid}: urun {len(urunler)} (tam={tam})")
        for p in urunler:
            ext = D(p.get("external"))
            acik = [v for v in L(p.get("variants")) if v.get("is_enabled")]
            g = [{"src": i.get("src"), "position": i.get("position"), "is_default": i.get("is_default"),
                  "secili": i.get("is_selected_for_publishing"), "varyant_sayisi": len(i.get("variant_ids") or [])}
                 for i in L(p.get("images"))]
            ozet["urunler"].append({
                "shop": sid, "id": p.get("id"), "title": p.get("title"), "blueprint_id": p.get("blueprint_id"),
                "print_provider_id": p.get("print_provider_id"), "visible": p.get("visible"), "is_locked": p.get("is_locked"),
                "created_at": p.get("created_at"), "updated_at": p.get("updated_at"),
                "external_id": ext.get("id"), "external_handle": ext.get("handle"),
                "acik_varyant": [v.get("title") for v in acik][:60], "acik_varyant_sayisi": len(acik), "gorseller": g})
            if isinstance(p.get("blueprint_id"), int):
                bp_set.add(p["blueprint_id"])
        siparis, stam = sayfali(f"/v1/shops/{sid}/orders.json", anahtar, 10, SIPARIS_SAYFA)
        K.log(f"MAGAZA {sid}: siparis {len(siparis)} (tam={stam})")
        for o in siparis:
            for li in L(o.get("line_items")):
                md = D(li.get("metadata"))
                ozet["siparis_satir"].append({
                    "shop": sid, "order_id": o.get("id"), "created_at": o.get("created_at"), "status": o.get("status"),
                    "product_id": li.get("product_id"), "blueprint_id": li.get("blueprint_id"),
                    "print_provider_id": li.get("print_provider_id"), "variant_id": li.get("variant_id"),
                    "quantity": li.get("quantity"), "variant_label": md.get("variant_label"), "country": md.get("country"),
                    "title": md.get("title")})
                if isinstance(li.get("blueprint_id"), int):
                    bp_set.add(li["blueprint_id"])
    # katalog: 282 + magaza/siparisteki blueprint'ler (en cok 8)
    for bid in sorted(bp_set)[:8]:
        k1, bp = K.get(f"/v1/catalog/blueprints/{bid}.json", anahtar)
        k2, pps = K.get(f"/v1/catalog/blueprints/{bid}/print_providers.json", anahtar)
        kat = {"title": D(bp).get("title"), "brand": D(bp).get("brand"), "model": D(bp).get("model"),
               "images": [str(x) for x in (D(bp).get("images") or [])][:12], "saglayicilar": []}
        for pp in L(pps)[:8]:
            k3, vj = K.get(f"/v1/catalog/blueprints/{bid}/print_providers/{pp.get('id')}/variants.json", anahtar)
            vs = L(D(vj).get("variants")) if isinstance(vj, dict) else L(vj)
            kat["saglayicilar"].append({"id": pp.get("id"), "title": pp.get("title"),
                                        "location": D(pp.get("location")).get("country"),
                                        "varyant": [{"id": v.get("id"), "title": v.get("title"), "boy": boy_coz(v.get("title"))}
                                                    for v in vs]})
        ozet["katalog"][str(bid)] = kat
        K.log(f"KATALOG {bid} {kat['title']!r}: saglayici {[(s['id'], s['title'], len(s['varyant'])) for s in kat['saglayicilar']]}")
    # gorseller: once poster/print urunlerinin mockup'lari, sonra katalog 282 fotograflari
    sira = 0
    for u in ozet["urunler"]:
        if not (u["blueprint_id"] in ZORUNLU_BP or POSTER_RX.search(str(u["title"] or ""))):
            continue
        for gi, g in enumerate(u["gorseller"]):
            if sira >= AZAMI_GORSEL - 12:
                break
            if gi >= 8:
                break
            sira += 1
            ad = f"u_{u['id']}_{gi:02d}_{g.get('position') or 'x'}"
            ozet["gorsel"].append({"kaynak": "urun", "urun": u["id"], "sira": gi, "src": g["src"], "position": g.get("position"),
                                   "is_default": g.get("is_default"), "secili": g.get("secili"),
                                   "sonuc": gorsel_indir(g["src"], cikti / "gorsel" / ad)})
    for bid in ZORUNLU_BP:
        for gi, src in enumerate(ozet["katalog"].get(str(bid), {}).get("images", [])[:10]):
            ad = f"k_{bid}_{gi:02d}"
            ozet["gorsel"].append({"kaynak": "katalog", "blueprint": bid, "sira": gi, "src": src,
                                   "sonuc": gorsel_indir(src, cikti / "gorsel" / ad)})


def _tablolar(cikti, ozet):
    def yazcsv(ad, satirlar, alanlar):
        with open(cikti / ad, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=alanlar, extrasaction="ignore")
            w.writeheader()
            for s in satirlar:
                w.writerow({a: (json.dumps(s.get(a), ensure_ascii=False) if isinstance(s.get(a), (list, dict)) else s.get(a))
                            for a in alanlar})
    urun = [dict(u, gorsel_sayisi=len(u["gorseller"]),
                 gorsel_pozisyon=sorted({str(g.get("position")) for g in u["gorseller"]})) for u in ozet["urunler"]]
    yazcsv("URUNLER.csv", urun, ["shop", "id", "title", "blueprint_id", "print_provider_id", "visible", "is_locked", "created_at",
                                 "external_id", "external_handle", "acik_varyant_sayisi", "acik_varyant", "gorsel_sayisi",
                                 "gorsel_pozisyon"])
    yazcsv("SIPARIS_SATIR.csv", ozet["siparis_satir"], ["shop", "order_id", "created_at", "status", "product_id", "blueprint_id",
                                                        "print_provider_id", "variant_id", "quantity", "variant_label", "country",
                                                        "title"])
    bs = []
    for bid, kat in ozet["katalog"].items():
        for s in kat["saglayicilar"]:
            for v in s["varyant"]:
                bs.append({"blueprint": bid, "bp_title": kat["title"], "saglayici_id": s["id"], "saglayici": s["title"],
                           "konum": s["location"], "varyant_id": v["id"], "varyant": v["title"], "boy": v["boy"]})
    yazcsv("BOY_SAGLAYICI.csv", bs, ["blueprint", "bp_title", "saglayici_id", "saglayici", "konum", "varyant_id", "varyant", "boy"])
    yazcsv("GORSEL.csv", ozet["gorsel"], ["kaynak", "urun", "blueprint", "sira", "position", "is_default", "secili", "src", "sonuc"])
    poster = [u for u in ozet["urunler"] if u["blueprint_id"] in ZORUNLU_BP or POSTER_RX.search(str(u["title"] or ""))]
    bagli = [u for u in ozet["urunler"] if u.get("external_id")]
    md = [f"# PM Printify mockup salt okuma ({ozet['tarih']})", "",
          f"- Magaza: {json.dumps(ozet['magazalar'], ensure_ascii=False)}",
          f"- Urun toplam: {len(ozet['urunler'])}; Etsy'ye bagli (external.id dolu): {len(bagli)}; poster/print baslikli ya da bp 282: {len(poster)}",
          f"- Siparis satiri: {len(ozet['siparis_satir'])}",
          "- Katalog: " + ", ".join(f"{b} {k.get('title')}" for b, k in ozet["katalog"].items()),
          f"- Indirilen gorsel: {sum(1 for g in ozet['gorsel'] if str(g.get('sonuc', '')).startswith('ok'))}/{len(ozet['gorsel'])}",
          "", "## Urunler", "", "| id | baslik | bp | saglayici | etsy | acik varyant | gorsel |", "|---|---|---|---|---|---|---|"]
    for u in ozet["urunler"]:
        md.append(f"| {u['id']} | {str(u['title'])[:60]} | {u['blueprint_id']} | {u['print_provider_id']} | {u.get('external_id') or '-'} | "
                  f"{u['acik_varyant_sayisi']} | {len(u['gorseller'])} |")
    (cikti / "RAPOR.md").write_text(K.maskele("\n".join(md) + "\n"), encoding="utf-8")


if __name__ == "__main__":
    main()
