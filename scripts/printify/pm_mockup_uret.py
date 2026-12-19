#!/usr/bin/env python3
"""PM: Printify TASLAK urunle mockup uretimi (Genel Merkez gorev PM, 19 Ara 2026; Merkez karari "A ONAY", KARARLAR_20261219_21 Asama 1).
Amac: 3 ornek ilan tasariminin (ornek isim OLIVIA & LIAM, sahte siparis hattindan) Printify standart urun gorsellerini almak.

YAZIM SINIRI (Merkez sartlari 1 ve 4): yalniz su uclar, yalniz magaza 27254421 (tam eslesme izin listesi; disinda istek ATILMAZ, DUR):
  POST   /v1/uploads/images.json                       (tasarim gorseli yukleme)
  POST   /v1/shops/27254421/products.json              (TASLAK urun, visible=false; yayin YOK)
  GET    /v1/shops/27254421/products/<id>.json         (mockup adresleri; silme sonrasi 404 dogrulamasi)
  GET    /v1/shops/27254421/products.json              (bu kosunun etiketiyle artik urun aramasi)
  DELETE /v1/shops/27254421/products/<id>.json         (yalniz bu kosunun urunleri)
Publish / publishing_succeeded / publishing_failed / unpublish / Etsy baglama / siparis / baska magaza: IZIN LISTESINDE YOK -> DUR.

Bu kosunun urunu: POST yanitindaki id YA DA basligi tam olarak bu kosunun etiketiyle (PM_ETIKET = "<BASLIK_ONEK> <run>-<deneme>-<nonce>")
baslayan urun. Baska urun silinmez (DUR). POST hic yeniden denenmez (zaman asimi / 5xx'te urun acilmis olabilir; etiketle bulunup silinir).
Temizlik (DELETE + dogrulama GET'leri) ayri istek butcesiyle calisir; ana butce dolsa da temizlik yapilir.
BASARI yalniz: liste okumasi tam (HTTP 200, data liste, last_page sayi) ve etiketli artik urun 0, her silme 200/204 (yeniden denemede 404),
her tekil GET 404, ve baslangic listesinde olmayan hicbir urun kalmamis (baslik degisse bile). Temizlik once bilinen id'leri siler,
SystemExit (403, butce) dahil hicbir istisna silmeyi ya da URETIM.json / TEMIZLE.json yazimini kesmez.

Kullanim:
  pm_mockup_uret.py uret <girdi_json> <cikti>    girdi: [{"kod": "CANCER_SCORPIO_MB_16x24", "dosya": "<jpg>", "variant_id": 101113,
                                                  "variant_ids": [opsiyonel, maliyet okumasi icin acilacak varyantlar (variant_id dahil, en cok 40)],
                                                  "blueprint_id": 282, "print_provider_id": 234}] (en cok AZAMI_URUN; bp/pp yoksa 282/234)
                                                  Ayni dosya bir kez yuklenir. Bir urunun POST'u basarisizsa kayda yazilir, sonrakine gecilir
                                                  (kosu sonunda yine kirmizi: "kismi").
  pm_mockup_uret.py temizle <cikti>             yalniz etiketli artik urunleri bulur, siler, dogrular (if: always() adimi)
  env PRINTIFY_API_KEY, PM_ETIKET. Cikti: URETIM.json / TEMIZLE.json, gorsel/<kod>_<kamera>.jpg"""
import base64
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http.client import HTTPException
from pathlib import Path

API = "https://api.printify.com"
UA = "AstroLoveArt-pm-mockup"
MAGAZA = 27254421
BP, PP = 282, 234                     # Matte Vertical Posters, Today's Graphics (siparislerde en cok kullanilan basici)
IZIN = [
    ("POST", r"/v1/uploads/images\.json"),
    ("POST", rf"/v1/shops/{MAGAZA}/products\.json"),
    ("GET", rf"/v1/shops/{MAGAZA}/products/[0-9a-f]{{24}}\.json"),
    ("GET", rf"/v1/shops/{MAGAZA}/products\.json"),
    ("DELETE", rf"/v1/shops/{MAGAZA}/products/[0-9a-f]{{24}}\.json"),
]
AZAMI_URUN = 18                       # Merkez 19 Ara (KARARLAR_20261219_33): cesit taramasi, poster blueprint/basici basina 1 taslak
AZAMI_ISTEK = 200
AZAMI_TEMIZLIK = 140
ZAMAN = 30
BEKLE = 0.7
GORSEL_HOST = {"images.printify.com", "images-api.printify.com"}
BASLIK_ONEK = "PM TASLAK mockup ornegi (silinecek)"
ETIKET_RX = re.compile(re.escape(BASLIK_ONEK) + r" \d{1,20}-\d{1,3}-[0-9a-f]{8}")
SIRLAR, ISTEKLER, OLUSAN = [], [], []
SAYAC = {"ana": 0, "temizlik": 0}
KIP = ["ana"]


def maskele(m):
    for s in SIRLAR:
        if s:
            m = m.replace(s, "***")
    return m


def log(m):
    try:
        print(maskele(str(m)), flush=True)
    except Exception:  # noqa: BLE001  (kirik boru vb. temizligi kesmesin)
        pass


class YonlendirmeYok(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_AC = urllib.request.build_opener(YonlendirmeYok)


def izinli(yontem, yol):
    if not (isinstance(yol, str) and yol.startswith("/") and "//" not in yol and ".." not in yol and "?" not in yol):
        return False
    return any(yontem == y and re.fullmatch(p, yol) for y, p in IZIN)


def istek(yontem, yol, anahtar, govde=None, params=None):
    """-> (http, json|None). POST tek deneme (yeniden deneme YOK). GET/DELETE: 429, 409 (DELETE), 5xx, baglanti -> en cok 4 deneme."""
    yontem = str(yontem).upper()
    if not izinli(yontem, yol):
        raise SystemExit(f"DUR: izinsiz uc (istek atilmadi): {yontem} {yol}")
    if yontem == "DELETE":
        pid = yol.rsplit("/", 1)[-1].split(".")[0]
        if pid not in OLUSAN:
            raise SystemExit(f"DUR: bu kosunun olmayan urun silinmez: {pid}")
    q = ("?" + urllib.parse.urlencode(params)) if params else ""
    veri = json.dumps(govde).encode() if govde is not None else None
    deneme_sayisi = 1 if yontem == "POST" else 4
    kod, b = 0, b""
    for deneme in range(deneme_sayisi):
        sinir = AZAMI_ISTEK if KIP[0] == "ana" else AZAMI_TEMIZLIK
        if SAYAC[KIP[0]] >= sinir:
            raise SystemExit(f"DUR: istek siniri ({KIP[0]}) {sinir}")
        SAYAC[KIP[0]] += 1
        time.sleep(BEKLE)
        h = {"Authorization": f"Bearer {anahtar}", "User-Agent": UA, "Accept": "application/json"}
        if veri is not None:
            h["Content-Type"] = "application/json"
        req = urllib.request.Request(API + yol + q, data=veri, headers=h, method=yontem)
        try:
            with _AC.open(req, timeout=ZAMAN) as r:
                kod, b = r.status, r.read()
        except urllib.error.HTTPError as e:
            kod = e.code
            try:
                b = e.read()
            except (OSError, HTTPException):
                b = b""
            if kod in (401, 403):
                ISTEKLER.append({"y": yontem, "yol": yol, "http": kod})
                raise SystemExit(f"DUR: Printify {kod} (anahtar ya da kapsam): {yontem} {yol}")
            tekrar = kod == 429 or kod >= 500 or (kod == 409 and yontem == "DELETE")
            if tekrar and deneme < deneme_sayisi - 1:
                time.sleep(5 * 2 ** deneme)
                continue
        except (OSError, HTTPException) as e:
            if deneme < deneme_sayisi - 1:
                time.sleep(5)
                continue
            kod, b = 0, type(e).__name__.encode()
        break
    ISTEKLER.append({"y": yontem, "yol": yol, "http": kod})
    try:
        j = json.loads(b.decode(errors="replace")) if b else None
    except ValueError:
        j = {"_metin": maskele(b.decode(errors="replace"))[:300]}
    return kod, j


def gorsel_indir(url, hedef):
    u = urllib.parse.urlparse(str(url))
    if u.scheme != "https" or u.hostname not in GORSEL_HOST:
        return "izinsiz host"
    try:
        with _AC.open(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=ZAMAN) as r:
            b = r.read(20 * 1024 * 1024)
    except Exception as e:  # noqa: BLE001
        return f"hata {type(e).__name__}"
    hedef.write_bytes(b)
    return f"ok {len(b)}"


def kucult(dosya, uzun=3600):
    """Taslak mockup icin tasarim kucultulur (mockup 1200 px; baski yok). Oran ve icerik ayni."""
    from PIL import Image
    im = Image.open(dosya).convert("RGB")
    o = uzun / max(im.size)
    if o < 1:
        im = im.resize((round(im.size[0] * o), round(im.size[1] * o)), Image.LANCZOS)
    bio = io.BytesIO()
    im.save(bio, "JPEG", quality=92)
    return bio.getvalue(), im.size


def kamera(src):
    m = re.search(r"camera_label=([a-z0-9-]+)", str(src))
    return m.group(1) if m else "x"


def ortam():
    anahtar = os.environ.get("PRINTIFY_API_KEY", "").replace("\ufeff", "").strip()
    if not anahtar or re.search(r"\s", anahtar):
        raise SystemExit("DUR: Printify anahtari yok ya da bicimsiz")
    etiket = os.environ.get("PM_ETIKET", "")
    if not ETIKET_RX.fullmatch(etiket):
        raise SystemExit("DUR: PM_ETIKET yok ya da bicimsiz")
    SIRLAR[:] = [anahtar]
    return anahtar, etiket


def liste_oku(anahtar, etiket):
    """-> (etiketli_veya_bilinen_idler, tum_idler) ya da None (okuma eksik/hatali; SystemExit dahil)."""
    bulunan, tum, sayfa = [], set(), 1
    try:
        while sayfa <= 10:
            k, j = istek("GET", f"/v1/shops/{MAGAZA}/products.json", anahtar, params={"limit": 50, "page": sayfa})
            if k != 200 or not isinstance(j, dict) or not isinstance(j.get("data"), list) or not isinstance(j.get("last_page"), int):
                return None
            for x in j["data"]:
                if not isinstance(x, dict):
                    return None
                pid = str(x.get("id"))
                tum.add(pid)
                if pid in OLUSAN or str(x.get("title", "")).startswith(etiket + " "):
                    bulunan.append(pid)
            if sayfa >= j["last_page"]:
                return bulunan, tum
            sayfa += 1
    except SystemExit as e:
        log(f"LISTE okunamadi: {e}")
    return None


def temizle(anahtar, etiket, sonuc):
    """Once bilinen (OLUSAN) urunleri siler; sonra listeden etiketli olanlari bulur, siler; tekil GET 404 + liste dogrulamasi.
    Ayri butce. Hicbir istisna (SystemExit dahil) silmeyi ya da kaydi kesmez. Basari -> True."""
    KIP[0] = "temizlik"
    tamam = True

    def sil(pid):
        nonlocal tamam
        if pid in sonuc["silme"]:
            return
        try:
            k, _ = istek("DELETE", f"/v1/shops/{MAGAZA}/products/{pid}.json", anahtar)
        except SystemExit as e:
            k = f"HATA {e}"
        sonuc["silme"][pid] = k
        log(f"SIL {pid}: {k}")
        if k not in (200, 204, 404):      # 404: onceki deneme silmis olabilir; tekil GET 404 ayrica sart
            tamam = False

    try:
        for pid in list(OLUSAN):
            sil(pid)
        once = liste_oku(anahtar, etiket)
        if once is None:
            tamam = False
            sonuc["liste_once"] = "OKUNAMADI"
        else:
            sonuc["liste_once"] = once[0]
            for pid in once[0]:
                if re.fullmatch(r"[0-9a-f]{24}", pid) and pid not in OLUSAN:
                    OLUSAN.append(pid)
                    sil(pid)
        for pid in list(OLUSAN):
            try:
                k, _ = istek("GET", f"/v1/shops/{MAGAZA}/products/{pid}.json", anahtar)
            except SystemExit as e:
                k = f"HATA {e}"
            sonuc["silme"][f"{pid}_get"] = k
            if k != 404:
                tamam = False
        sonra = liste_oku(anahtar, etiket)
        sonuc["artik_urun"] = "DOGRULANAMADI" if sonra is None else sonra[0]
        if sonra is None or sonra[0] != []:
            tamam = False
        elif "baslangic_idler" in sonuc:     # baslik degismis olsa bile: baslangicta olmayan hicbir urun kalmamali
            yeni = sorted(sonra[1] - set(sonuc["baslangic_idler"]))
            sonuc["baslangicta_olmayan"] = yeni
            if yeni:
                tamam = False
    except BaseException as e:  # noqa: BLE001
        sonuc["temizlik_hata"] = f"{type(e).__name__}: {maskele(str(e))[:200]}"
        tamam = False
    sonuc["silinen_ve_dogrulanan"] = tamam
    log(f"TEMIZLIK basari={tamam} artik={sonuc.get('artik_urun')}")
    return tamam


def uret(girdi_yol, cikti):
    girdi = json.loads(Path(girdi_yol).read_text(encoding="utf-8"))
    (cikti / "gorsel").mkdir(parents=True, exist_ok=True)
    if not isinstance(girdi, list) or not 1 <= len(girdi) <= AZAMI_URUN:
        raise SystemExit(f"DUR: girdi 1..{AZAMI_URUN} kayit olmali")
    for g in girdi:   # on denetim: hicbir urun acilmadan once tum girdilerin variant_ids'i
        vl = g.get("variant_ids", [g.get("variant_id")]) if isinstance(g, dict) else None
        if (not isinstance(vl, list) or not 1 <= len(vl) <= 40 or len(set(vl)) != len(vl)
                or g.get("variant_id") not in vl or not all(isinstance(x, int) and not isinstance(x, bool) for x in vl)):
            raise SystemExit(f"DUR: variant_ids gecersiz ({g.get('kod') if isinstance(g, dict) else g})")
    anahtar, etiket = ortam()
    sonuc = {"magaza": MAGAZA, "blueprint": BP, "saglayici": PP, "urunler": [], "silme": {}, "artik_urun": None}
    hata, yukleme, kismi = None, {}, []
    try:
        bas = liste_oku(anahtar, etiket)       # urun acmadan once magazadaki tum idler (son kontrol icin)
        if bas is None:
            raise SystemExit("DUR: baslangic urun listesi okunamadi (urun acilmadi)")
        sonuc["baslangic_idler"] = sorted(bas[1])
        (cikti / "BASLANGIC.json").write_text(json.dumps(sonuc["baslangic_idler"]), encoding="utf-8")   # ayri temizle adimi icin
        for g in girdi:
            kod_, dosya, vid = str(g["kod"]), Path(g["dosya"]), int(g["variant_id"])
            vids = [int(x) for x in g.get("variant_ids", [vid])]     # maliyet okumasi: ilan boylarinin varyantlari (on denetim yukarida)
            bp, pp = int(g.get("blueprint_id", BP)), int(g.get("print_provider_id", PP))
            if not re.fullmatch(r"[A-Z_]+_(MB|PW)_\d+x\d+(_B\d+_P\d+)?", kod_):
                raise SystemExit(f"DUR: kod bicimi {kod_}")
            if str(dosya) not in yukleme:
                b, boy = kucult(dosya)
                k, up = istek("POST", "/v1/uploads/images.json", anahtar,
                              {"file_name": f"pm_{kod_.lower()}.jpg", "contents": base64.b64encode(b).decode()})
                if k not in (200, 201) or not isinstance(up, dict) or not up.get("id"):
                    raise SystemExit(f"DUR: yukleme HTTP {k} {str(up)[:200]}")
                yukleme[str(dosya)] = up
                log(f"YUKLEME {kod_}: {up.get('id')} {boy}")
            up = yukleme[str(dosya)]
            govde = {"title": f"{etiket} {kod_}", "description": "Temporary draft for mockup preview. Not for sale.",
                     "blueprint_id": bp, "print_provider_id": pp, "visible": False,
                     "variants": [{"id": v, "price": 9999, "is_enabled": True} for v in vids],
                     "print_areas": [{"variant_ids": vids, "placeholders": [
                         {"position": "front", "images": [{"id": up["id"], "x": 0.5, "y": 0.5, "scale": 1, "angle": 0}]}]}]}
            k, p = istek("POST", f"/v1/shops/{MAGAZA}/products.json", anahtar, govde)
            pid = str(p.get("id") or "") if isinstance(p, dict) else ""
            if re.fullmatch(r"[0-9a-f]{24}", pid):
                OLUSAN.append(pid)
            if k not in (200, 201) or pid not in OLUSAN:
                kismi.append({"kod": kod_, "blueprint": bp, "saglayici": pp, "http": k, "yanit": maskele(str(p))[:300]})
                log(f"URUN {kod_} (bp {bp} pp {pp}): HTTP {k}, atlandi (acildiysa etiketle silinir)")
                continue
            log(f"URUN {kod_}: {pid} (taslak, visible=false, yayin yok)")
            imgs, d = [], {}
            for _ in range(6):                    # mockup listesi dolana kadar kisa bekleme
                k, d = istek("GET", f"/v1/shops/{MAGAZA}/products/{pid}.json", anahtar)
                d = d if isinstance(d, dict) else {}
                imgs = [i for i in (d.get("images") or []) if isinstance(i, dict)]
                if imgs:
                    break
                time.sleep(5)
            if k != 200:                          # gecici GET hatasi: urun OLUSAN'da, temizlikte silinir; tarama surer
                kismi.append({"kod": kod_, "blueprint": bp, "saglayici": pp, "http": k, "yanit": "GET urun basarisiz"})
                log(f"URUN {kod_} ({pid}): GET HTTP {k}, mockup alinamadi (temizlikte silinir)")
                continue
            if d.get("title") != govde["title"]:
                raise SystemExit(f"DUR: urun basligi beklenenden farkli ({pid})")
            kayit = {"kod": kod_, "blueprint": bp, "saglayici": pp, "urun_id": pid, "upload_id": up.get("id"), "variant_id": vid, "visible": d.get("visible"),
                     "external": d.get("external"), "mockup": [],
                     "varyantlar": [{"id": v.get("id"), "title": v.get("title"), "cost": v.get("cost"), "price": v.get("price"),
                                     "is_enabled": v.get("is_enabled"), "is_available": v.get("is_available")}
                                    for v in (d.get("variants") or []) if isinstance(v, dict) and v.get("id") in vids]}
            if len(kayit["varyantlar"]) != len(vids) or any(not isinstance(v["cost"], int) for v in kayit["varyantlar"]):
                kismi.append({"kod": kod_, "blueprint": bp, "saglayici": pp, "http": k, "yanit": "varyant maliyeti eksik"})
            for i in imgs:
                cam = kamera(i.get("src"))
                hedef = cikti / "gorsel" / f"{kod_}_{cam}.jpg"
                kayit["mockup"].append({"kamera": cam, "src": i.get("src"), "is_default": i.get("is_default"),
                                        "sonuc": gorsel_indir(i.get("src"), hedef)})
            log(f"MOCKUP {kod_}: {[(m['kamera'], m['sonuc'][:12]) for m in kayit['mockup']]}")
            if not any(str(m["sonuc"]).startswith("ok") for m in kayit["mockup"]):
                kismi.append({"kod": kod_, "blueprint": bp, "saglayici": pp, "http": k, "yanit": "indirilen mockup yok"})
            sonuc["urunler"].append(kayit)
    except BaseException as e:  # noqa: BLE001  (SystemExit, KeyboardInterrupt dahil; temizlik yine yapilir)
        hata = e
        sonuc["uretim_hata"] = f"{type(e).__name__}: {maskele(str(e))[:200]}"
    finally:
        ok = False
        try:
            ok = temizle(anahtar, etiket, sonuc)
        finally:
            sonuc["acilamayan"] = kismi
            sonuc["istekler"] = ISTEKLER
            sonuc["sayac"] = SAYAC
            try:
                (cikti / "URETIM.json").write_text(maskele(json.dumps(sonuc, indent=1, ensure_ascii=False)), encoding="utf-8")
            except BaseException as e:  # noqa: BLE001
                log(f"URETIM.json yazilamadi: {type(e).__name__}")
    if hata is not None:
        raise SystemExit(f"DUR: uretim hatasi ({sonuc.get('uretim_hata')}); temizlik basari={ok}")
    if not ok:
        raise SystemExit("DUR: silme dogrulanamadi ya da artik urun kaldi")
    if kismi:
        raise SystemExit(f"DUR: kismi uretim, acilamayan {len(kismi)} urun (temizlik basarili)")


def temizle_kip(cikti):
    cikti.mkdir(parents=True, exist_ok=True)
    anahtar, etiket = ortam()
    sonuc = {"magaza": MAGAZA, "silme": {}, "artik_urun": None}
    b = cikti.parent / "BASLANGIC.json"          # uret adimi yazdiysa: baslangicta olmayan urun kalmamali (baslik degisse bile)
    if b.exists():
        try:
            sonuc["baslangic_idler"] = [str(x) for x in json.loads(b.read_text(encoding="utf-8"))]
        except ValueError:
            sonuc["baslangic_okunamadi"] = True
    ok = False
    try:
        ok = temizle(anahtar, etiket, sonuc) and not sonuc.get("baslangic_okunamadi")
    finally:
        sonuc["istekler"] = ISTEKLER
        (cikti / "TEMIZLE.json").write_text(maskele(json.dumps(sonuc, indent=1, ensure_ascii=False)), encoding="utf-8")
    if not ok:
        raise SystemExit("DUR: temizlik dogrulanamadi")


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "uret":
        uret(sys.argv[2], Path(sys.argv[3]))
    elif len(sys.argv) == 3 and sys.argv[1] == "temizle":
        temizle_kip(Path(sys.argv[2]))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
