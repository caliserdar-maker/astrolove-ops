#!/usr/bin/env python3
"""u2_ilan_yazici.py testi. AG KAPALI (TEST AGI kurali): gercek Etsy yok; ortak istemcinin (etsy_common.Etsy) requests.request /
requests.post cagrilari bellekteki sahte Etsy'ye gider, yani gercek kapilar (html_coz, AI beyan, metin yasak ENGEL, kota tabani) kosar.
Her SPEC kapisi bilinen FAIL ornegiyle, akislar bilinen PASS ile denenir. Sahte Etsy yanit bicimleri camstd_taslak testinin olculmus
sahtesinden (test_camstd_taslak.py SahteEtsy) alindi; dosya ucu (files) digital_file_add.py OAS notundan.
Calistir: python -m pytest scripts/etsy/test_u2_ilan_yazici.py  ya da  python3 scripts/etsy/test_u2_ilan_yazici.py"""
import socket
import urllib.request


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok
urllib.request.urlopen = _ag_yok

import copy  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import struct  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
import zlib  # noqa: E402
from pathlib import Path  # noqa: E402

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import requests  # noqa: E402
import etsy_common as EC  # noqa: E402
import u2_ilan_yazici as U  # noqa: E402

time.sleep = lambda *_: None          # Etsy tempo ve geri okuma beklemeleri testte beklenmez
SHOP = "39729443"
os.environ["ETSY_SHOP_ID"] = SHOP
TX, PROFIL, HAZIRLIK, IADE, BOLUM = 2078, 777000111, 900, 1513990287785, 61000001


# ------------------------------------------------------------------ dosya uretimi
def png(p, w, h):
    ihdr = struct.pack(">II5B", w, h, 8, 6, 0, 0, 0)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + ihdr + struct.pack(">I", zlib.crc32(b"IHDR" + ihdr))
                  + p.name.encode() * 50)
    return p


def mp4(p, sn, surum=0):
    if surum == 1:
        mvhd = struct.pack(">I4sB3xQQIQ", 0, b"mvhd", 1, 0, 0, 1000, int(sn * 1000))
    else:
        mvhd = struct.pack(">I4sB3xIIII", 0, b"mvhd", 0, 0, 0, 1000, int(sn * 1000))
    mvhd = struct.pack(">I", len(mvhd) + 80) + mvhd[4:] + b"\0" * 80
    moov = struct.pack(">I4s", 8 + len(mvhd), b"moov") + mvhd
    ftyp = struct.pack(">I4s", 16, b"ftyp") + b"isom\0\0\0\0"
    mdat = struct.pack(">I4s", 8 + 64, b"mdat") + b"\1" * 64
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(ftyp + mdat + moov)
    return p


ETIKET = ["open when letters", "couple gift", "zodiac couple", "pisces scorpio", "valentines gift", "printable letters",
          "anniversary gift", "love letters", "boyfriend gift", "girlfriend gift", "astrology gift", "matching couple", "gift for partner"]
ACIKLAMA = ("Printable Open When letters for couples, themed with the Pisces and Scorpio fusion symbol.\n\n"
            "Print at home on matte art paper and fill in the blank lines.\n\n" + EC.ARTWORK_NOTE["en"])


def spec_kur(tur="digital"):
    """-> (spec yolu, spec sozlugu, kok). Gecerli SPEC (bilinen PASS)."""
    kok = Path(tempfile.mkdtemp(prefix="u2spec_"))
    png(kok / "img" / "01_kapak.png", 2400, 2400)
    png(kok / "img" / "02.png", 2000, 2500)
    png(kok / "img" / "03.png", 3000, 2000)
    S = dict(sema=U.SEMA, sku="U2-G1-PS", tur=tur, baslik="Pisces and Scorpio Open When Letters, Printable Couple Gift",
             aciklama=ACIKLAMA, artwork_notu="poster", etiketler=list(ETIKET), fiyat=7.9, taxonomy_id=TX, who_made="i_did",
             when_made="2020_2026", is_supply=False,
             nitelikler=[dict(ad="Occasion", degerler=["Anniversary"]), dict(ad="Holiday", degerler=["Valentine's Day"])],
             gorseller=[dict(dosya="img/01_kapak.png", alt="Open When letters with the Pisces and Scorpio symbol"),
                        dict(dosya="img/02.png", alt="Letter pages"), dict(dosya="img/03.png", alt="")])
    if tur == "digital":
        mp4(kok / "video.mp4", 10)
        (kok / "f").mkdir()
        (kok / "f" / "a.pdf").write_bytes(b"%PDF-1.4 a" * 100)
        (kok / "f" / "b.pdf").write_bytes(b"%PDF-1.4 b" * 100)
        S.update(made_to_order=False, video=dict(dosya="video.mp4", ad="AstroLoveArt_Open_When.mp4"),
                 dosyalar=[dict(dosya="f/a.pdf", ad="AstroLoveArt_Open_When_Letters.pdf"), dict(dosya="f/b.pdf", ad="AstroLoveArt_Guide.pdf")],
                 kisisellestirme=dict(soru="Personalization", talimat="Optional: two first names for the cover page.", zorunlu=False,
                                      en_cok_karakter=40))
    else:
        S.update(baslik="Pisces and Scorpio Zodiac Print, Matching Couple Gift", when_made="made_to_order", kargo_profili_id=PROFIL,
                 iade_politikasi_id=IADE, islem_suresi=dict(min=3, max=5), bolum_id=BOLUM, malzemeler=["Paper"],
                 varyasyonlar=[dict(ad="Size", fiyatli=True, degerler=[dict(ad="8x10 in", fiyat=39.9), dict(ad="11x14 in", fiyat=49.9)]),
                               dict(ad="Primary color", degerler=[dict(ad="Gold"), dict(ad="Black")])])
    yol = kok / "SPEC.json"
    yol.write_text(json.dumps(S, indent=1), encoding="utf-8")
    return yol, S, kok


# ------------------------------------------------------------------ sahte Etsy
class Yanit:
    def __init__(self, kod, js, kalan):
        self.status_code, self._js = kod, js
        self.headers = {"x-remaining-today": str(kalan)}
        self.text = json.dumps(js)[:300]

    def json(self):
        return self._js


def _para(x):
    return dict(amount=int(round(float(x) * 100)), divisor=100, currency_code="USD")


class SahteEtsy:
    def __init__(self, kalan=5000):
        self.kalan, self.istekler, self.L, self.n = kalan, [], {}, 7100000000
        self.aktif_sonra = None          # yol deseni: eslesen yazimdan sonra ilan active olur (updateListing riski taklidi)
        self.get_bozuk = None            # fn(listing dict) -> GET /listings yanitini bozar (geri okuma FAIL taklidi)
        self.hata = {}                   # {yol_rx: kod}: eslesen yazim hata kodu doner (islenmez)
        self.props = {TX: [dict(property_id=500, name="Occasion", display_name="Occasion", is_required=False, supports_variations=False,
                                possible_values=[dict(value_id=1, name="Anniversary"), dict(value_id=2, name="Birthday")]),
                           dict(property_id=501, name="Holiday", display_name="Holiday", is_required=False, supports_variations=False,
                                possible_values=[dict(value_id=11, name="Valentine's Day"), dict(value_id=12, name="Christmas")]),
                           dict(property_id=200, name="Primary color", display_name="Primary color", is_required=False,
                                supports_variations=True, possible_values=[dict(value_id=5, name="Gold"), dict(value_id=6, name="Black")])]}
        self.profil = {PROFIL: dict(shipping_profile_id=PROFIL, title="Print US", origin_country_iso="US", shipping_profile_destinations=[])}
        self.hazirlik = [dict(readiness_state_id=HAZIRLIK, readiness_state="made_to_order", min_processing_days=3, max_processing_days=5)]
        self.iade = [dict(return_policy_id=IADE, accepts_returns=False, accepts_exchanges=False)]
        self.bolum = [dict(shop_section_id=BOLUM, title="Zodiac Prints")]

    def yaz(self):
        return [x for x in self.istekler if x[0] != "GET"]

    def _y(self, kod, js):
        self.kalan -= 1
        return Yanit(kod, js, self.kalan)

    def _sayfa(self, liste, params):
        o, n = int((params or {}).get("offset", 0)), int((params or {}).get("limit", 100))
        return dict(count=len(liste), results=liste[o:o + n])

    def _acik(self, L):
        return {k: v for k, v in L.items() if not k.startswith("_")}

    def _sonra(self, p, lid):
        if self.aktif_sonra and re.search(self.aktif_sonra, p) and lid in self.L:
            self.L[lid]["state"] = "active"

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        assert url.startswith(EC.API), url
        p = url[len(EC.API):]
        self.istekler.append((method, p, params, copy.deepcopy(data), copy.deepcopy(json)))
        for rx, kod in self.hata.items():
            if method != "GET" and re.search(rx, p):
                return self._y(kod, {"error": "sahte hata"})
        S = SHOP
        if method == "GET":
            if p == f"/shops/{S}":
                return self._y(200, dict(shop_id=int(S)))
            m = re.fullmatch(r"/seller-taxonomy/nodes/(\d+)/properties", p)
            if m:
                r = self.props.get(int(m.group(1)), [])
                return self._y(200, dict(count=len(r), results=r))
            m = re.fullmatch(rf"/shops/{S}/shipping-profiles/(\d+)", p)
            if m:
                x = self.profil.get(int(m.group(1)))
                return self._y(200, x) if x else self._y(404, {"error": "yok"})
            if p == f"/shops/{S}/readiness-state-definitions":
                return self._y(200, self._sayfa(self.hazirlik, params))
            if p == f"/shops/{S}/policies/return":
                return self._y(200, dict(count=len(self.iade), results=self.iade))
            if p == f"/shops/{S}/sections":
                return self._y(200, self._sayfa(self.bolum, params))
            if p == f"/shops/{S}/listings":
                st = (params or {}).get("state")
                return self._y(200, self._sayfa([self._acik(L) for L in self.L.values() if L["state"] == st], params))
            m = re.fullmatch(r"/listings/(\d+)(/inventory|/images|/videos|/personalization)?", p)
            if m:
                L = self.L.get(int(m.group(1)))
                if not L:
                    return self._y(404, {"error": "yok"})
                alt = m.group(2)
                if not alt:
                    x = self._acik(L)
                    if self.get_bozuk:
                        x = self.get_bozuk(copy.deepcopy(x))
                    return self._y(200, x)
                return self._y(200, {"/inventory": lambda: L["_inv"], "/images": lambda: dict(count=len(L["_ims"]), results=L["_ims"]),
                                     "/videos": lambda: dict(count=len(L["_vids"]), results=L["_vids"]),
                                     "/personalization": lambda: dict(personalization_questions=L["_per"])}[alt]())
            m = re.fullmatch(rf"/shops/{S}/listings/(\d+)/(files|properties)", p)
            if m:
                L = self.L[int(m.group(1))]
                r = L["_files"] if m.group(2) == "files" else list(L["_props"].values())
                return self._y(200, dict(count=len(r), results=r))
            raise AssertionError(f"sahte Etsy: bilinmeyen GET {p}")
        if method == "POST" and p == f"/shops/{S}/listings":
            self.n += 1
            d = data
            self.L[self.n] = dict(listing_id=self.n, state="draft", title=d["title"], description=d["description"],
                                  tags=d["tags"].split(","), materials=(d.get("materials") or "").split(",") if d.get("materials") else [],
                                  who_made=d["who_made"], when_made=d["when_made"], is_supply=d["is_supply"] == "true",
                                  taxonomy_id=d["taxonomy_id"], listing_type=d["type"], shop_section_id=d.get("shop_section_id"),
                                  shipping_profile_id=d.get("shipping_profile_id"), return_policy_id=d.get("return_policy_id"),
                                  price=_para(d["price"]), is_personalizable=False, url=f"https://www.etsy.com/listing/{self.n}",
                                  _inv=dict(products=[], price_on_property=[]), _ims=[], _vids=[], _files=[], _per=[], _props={})
            self._sonra(p, self.n)
            return self._y(201, self._acik(self.L[self.n]))
        m = re.fullmatch(r"/listings/(\d+)/inventory", p)
        if method == "PUT" and m:
            L = self.L[int(m.group(1))]
            inv = copy.deepcopy(json)
            for pr in inv["products"]:
                for o in pr["offerings"]:
                    o["price"] = _para(o["price"])
            L["_inv"] = inv
            self._sonra(p, L["listing_id"])
            return self._y(200, inv)
        m = re.fullmatch(rf"/shops/{S}/listings/(\d+)/personalization", p)
        if method == "POST" and m:
            L = self.L[int(m.group(1))]
            L["_per"], L["is_personalizable"] = copy.deepcopy(json["personalization_questions"]), True
            self._sonra(p, L["listing_id"])
            return self._y(200, dict(personalization_questions=L["_per"]))
        m = re.fullmatch(rf"/shops/{S}/listings/(\d+)/properties/(\d+)", p)
        if method == "PUT" and m:
            L = self.L[int(m.group(1))]
            L["_props"][int(m.group(2))] = dict(property_id=int(m.group(2)), value_ids=[int(x) for x in data["value_ids"].split(",")],
                                                values=data["values"].split(","))
            self._sonra(p, L["listing_id"])
            return self._y(200, L["_props"][int(m.group(2))])
        m = re.fullmatch(rf"/shops/{S}/listings/(\d+)", p)
        if method == "PATCH" and m:
            L = self.L[int(m.group(1))]
            L.update({k: v for k, v in (data or {}).items()})
            return self._y(200, self._acik(L))
        raise AssertionError(f"sahte Etsy: bilinmeyen {method} {p}")

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        p = url[len(EC.API):]
        self.istekler.append(("POST", p, None, copy.deepcopy(data), None))
        for rx, kod in self.hata.items():
            if re.search(rx, p):
                return self._y(kod, {"error": "sahte hata"})
        m = re.fullmatch(rf"/shops/{SHOP}/listings/(\d+)/(images|videos|files)", p)
        assert m, p
        L = self.L[int(m.group(1))]
        ad, fh, _ = next(iter(files.values()))
        b = fh.read()
        if m.group(2) == "images":
            w, h = struct.unpack(">II", b[16:24])
            x = dict(listing_image_id=800000 + len(L["_ims"]), rank=int(data["rank"]), full_width=w, full_height=h,
                     alt_text=data.get("alt_text", ""))
            L["_ims"].append(x); L["_ims"].sort(key=lambda i: i["rank"])
        elif m.group(2) == "videos":
            x = dict(video_id=1 + len(L["_vids"]), video_state="active")
            L["_vids"].append(x)
        else:
            x = dict(listing_file_id=500 + len(L["_files"]), filename=data["name"], rank=int(data["rank"]), filesize=f"{len(b)} bytes")
            L["_files"].append(x)
        self._sonra(p, L["listing_id"])
        return self._y(201, x)


class Depo:
    api_key_header = "sahte_anahtar:sahte_sir"
    access_token = "sahte_token"

    def needs_refresh(self, margin=300):
        return False

    def refresh(self):
        raise AssertionError("testte token yenilenmez")


def kur(kalan=5000):
    E = SahteEtsy(kalan)
    requests.request = E.request
    requests.post = E.post
    api = U.U2Istemci(Depo())
    return E, api


def calis(mod, spec, api, lid="", env=None):
    out = Path(tempfile.mkdtemp(prefix="u2out_"))
    eski = {k: os.environ.get(k) for k in (U.ONAY, U.SERDAR_KAYIT)}
    for k in eski:
        os.environ.pop(k, None)
    os.environ.update(env or {})
    try:
        rc = U.main(["--mod", mod, "--spec", str(spec), "--out", str(out)] + (["--listing-id", str(lid)] if lid else []), api=api)
        return rc, None, json.loads((out / "DURUM.json").read_text(encoding="utf-8")) if (out / "DURUM.json").exists() else None
    except SystemExit as e:
        D = json.loads((out / "DURUM.json").read_text(encoding="utf-8")) if (out / "DURUM.json").exists() else None
        return None, e.code, D
    finally:
        for k, v in eski.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v


def kapi_hata(S, kok):
    return U.kapilar(S, kok)["hata"]


# ------------------------------------------------------------------ testler: basarili akislar
def test_taslak_digital_basarili():
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    assert rc == 0 and kod is None, (kod, D and D["hata"])
    assert D["sonuc"] == "PASS (TASLAK)" and all(D["kontrol"].values()), D["kontrol"]
    lid = D["listing_id"]
    assert E.L[lid]["state"] == "draft"
    yz = E.yaz()
    assert not [x for x in yz if x[0] == "PATCH"], "taslak modunda PATCH (updateListing) gitti"
    adlar = [(x[0], re.sub(r"\d{6,}", "N", x[1])) for x in yz]
    assert adlar == [("POST", f"/shops/N/listings"), ("PUT", "/listings/N/inventory")] + [("POST", "/shops/N/listings/N/images")] * 3 \
        + [("POST", "/shops/N/listings/N/videos")] + [("POST", "/shops/N/listings/N/files")] * 2 \
        + [("POST", "/shops/N/listings/N/personalization")] + [("PUT", "/shops/N/listings/N/properties/500"),
                                                              ("PUT", "/shops/N/listings/N/properties/501")], adlar
    olustur = yz[0][3]
    assert olustur["type"] == "download" and "state" not in olustur and not [k for k in olustur if "renew" in k], olustur
    assert [i["rank"] for i in E.L[lid]["_ims"]] == [1, 2, 3] and E.L[lid]["_ims"][0]["full_width"] == E.L[lid]["_ims"][0]["full_height"]
    assert E.L[lid]["_props"][501]["value_ids"] == [11]          # Holiday = Valentine's Day id taksonomiden cozuldu
    assert not EC.BEYAN_HATA


def test_taslak_physical_varyasyon_basarili():
    yol, S, kok = spec_kur("physical")
    E, api = kur()
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    assert rc == 0, (kod, D and D["hata"])
    L = E.L[D["listing_id"]]
    assert L["listing_type"] == "physical" and L["shipping_profile_id"] == PROFIL and L["return_policy_id"] == IADE
    inv = L["_inv"]
    assert len(inv["products"]) == 4 and inv["price_on_property"] == [513], inv["price_on_property"]   # Size ozel 513, fiyat yalniz boya gore
    assert {o["readiness_state_id"] for pr in inv["products"] for o in pr["offerings"]} == {HAZIRLIK}
    fiy = {pr["property_values"][0]["values"][0]: pr["offerings"][0]["price"]["amount"] for pr in inv["products"]}
    assert fiy == {"8x10 in": 3990, "11x14 in": 4990}, fiy
    assert not [x for x in E.yaz() if x[0] == "PATCH"]


def test_kuru_yalniz_okur_ve_plan_yazar():
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    rc, kod, D = calis("kuru", yol, api)
    assert rc == 0, (kod, D and D["hata"])
    assert E.yaz() == [], E.yaz()
    ad = [p["ad"] for p in D["plan"]]
    assert ad[:2] == ["createDraftListing", "updateListingInventory"] and ad.count("uploadListingImage") == 3 \
        and ad.count("uploadListingFile") == 2 and "uploadListingVideo" in ad and ad.count("updateListingProperty") == 2, ad
    assert D["istek_tahmini"] > 0 and D["sonuc"] == "PASS"


def test_kuru_istemci_yazmayi_durdurur():
    E, api = kur()
    api.mod = "kuru"
    for f in (lambda: api.post(f"/shops/{SHOP}/listings", {"title": "x"}), lambda: api.patch(f"/shops/{SHOP}/listings/1", {"state": "inactive"}),
              lambda: api.post_file(f"/shops/{SHOP}/listings/1/images", {"image": ("a.png", None, "image/png")})):
        try:
            f(); assert False, "kuru yazma gecti"
        except SystemExit as e:
            assert "YASAK" in str(e.code)
    assert E.istekler == []


# ------------------------------------------------------------------ testler: SPEC kapilari (her biri bilinen FAIL)
def _vaka_listesi():
    def m(f):
        return f

    def buyuk(kok, S):
        p = kok / "f" / "buyuk.zip"
        with open(p, "wb") as fh:
            fh.truncate(U.DOSYA_BAYT + 1)
        S["dosyalar"][0]["dosya"] = "f/buyuk.zip"

    def alti_dosya(kok, S):
        for i in range(6):
            (kok / "f" / f"x{i}.pdf").write_bytes(b"x%d" % i)
        S["dosyalar"] = [dict(dosya=f"f/x{i}.pdf", ad=f"AstroLoveArt_{i}.pdf") for i in range(6)]

    def kucuk_gorsel(kok, S):
        png(kok / "img" / "02.png", 1999, 2500)

    def kare_degil(kok, S):
        png(kok / "img" / "01_kapak.png", 2400, 2401)

    def video(sn):
        def f(kok, S):
            mp4(kok / "video.mp4", sn)
        return f

    def yasak(alan, metin):
        def f(kok, S):
            if alan == "etiket":
                S["etiketler"][0] = metin
            elif alan == "alt":
                S["gorseller"][1]["alt"] = metin
            else:
                S[alan] = S[alan] + " " + metin if alan == "aciklama" else metin
        return f

    def komb(sayilar, fiyatli=False):
        def f(kok, S):
            S["tur"] = "physical"
            for a in ("made_to_order", "dosyalar", "video"):
                S.pop(a, None)
            S.update(when_made="made_to_order", kargo_profili_id=PROFIL, iade_politikasi_id=IADE, islem_suresi=dict(min=3, max=5))
            ad = ["Size", "Primary color", "Style"]
            S["varyasyonlar"] = [dict(ad=ad[i], fiyatli=(fiyatli and i == 0),
                                      degerler=[dict(ad=f"v{j}", **({"fiyat": 10.0} if fiyatli and i == 0 else {})) for j in range(n)])
                                 for i, n in enumerate(sayilar)]
        return f

    def dij_var(kok, S):
        S["varyasyonlar"] = [dict(ad="Size", fiyatli=True, degerler=[dict(ad="A4", fiyat=5.0)])]

    def renk_fiyatli(kok, S):
        komb([2, 2])(kok, S)
        S["varyasyonlar"][1]["fiyatli"] = True
        for d in S["varyasyonlar"][1]["degerler"]:
            d["fiyat"] = 12.0

    return [
        ("baslik > 140", m(lambda kok, S: S.update(baslik="Pisces " + "x" * 140)), "baslik"),
        ("etiket 12", m(lambda kok, S: S["etiketler"].pop()), "etiket sayisi"),
        ("etiket > 20", m(lambda kok, S: S["etiketler"].__setitem__(0, "a very long zodiac tag")), "> 20"),
        ("premium", yasak("aciklama", "A premium gift."), "premium"),
        ("long-lasting", yasak("aciklama", "Long-lasting ink."), "long-lasting"),
        ("Hahnemuhle", yasak("aciklama", "Hahnemuhle paper."), "Hahnemuhle"),
        ("giclee", yasak("aciklama", "Giclee print."), "giclee"),
        ("museum", yasak("aciklama", "Museum quality."), "museum"),
        ("uzun tire", yasak("aciklama", "Love \u2014 forever."), "tire"),
        ("AI", yasak("aciklama", "Made with AI."), "'AI'"),
        ("iPhone", yasak("baslik", "Pisces Scorpio iPhone Wallpaper"), "tescilli marka"),
        ("Canva", yasak("aciklama", "Edit in Canva."), "tescilli marka"),
        ("Cricut", yasak("etiket", "cricut file"), "tescilli marka"),
        ("Goodnotes", yasak("alt", "Goodnotes planner page"), "tescilli marka"),
        ("compatibility baslik", yasak("baslik", "Pisces Scorpio Compatibility Gift"), "compatibility"),
        ("his & hers", yasak("baslik", "His & Hers Pisces Scorpio Gift"), "his & hers"),
        ("ARTWORK NOTE yok", m(lambda kok, S: S.update(aciklama="Printable letters for couples.")), "ARTWORK NOTE"),
        ("gorsel < 2000", kucuk_gorsel, "kisa kenar"),
        ("kapak kare degil", kare_degil, "tam kare"),
        ("dosya > 20 MB", buyuk, "20 MB"),
        ("dosya > 5", alti_dosya, "dosya sayisi"),
        ("video 4 sn", video(4), "sure"),
        ("video 16 sn", video(16), "sure"),
        ("dijitalde varyasyon", dij_var, "varyasyon olmaz"),
        ("2 tur > 4900", komb([70, 71]), "kombinasyon 4970"),
        ("3 tur > 2500", komb([14, 14, 13]), "kombinasyon 2548"),
        ("ayri fiyatli > 400", komb([21, 20], fiyatli=True), "ayri fiyatli"),
        ("fiyat yalniz boya gore", renk_fiyatli, "BOY"),
        ("talimat > 120", m(lambda kok, S: S["kisisellestirme"].update(talimat="x" * 121)), "talimati"),
        ("kisisellestirme zorunlu", m(lambda kok, S: S["kisisellestirme"].update(zorunlu=True)), "zorunlu false"),
        ("who_made", m(lambda kok, S: S.update(who_made="someone")), "who_made"),
        ("made_to_order / when_made", m(lambda kok, S: S.update(made_to_order=True)), "made_to_order"),
        ("Drive linki", yasak("aciklama", "Download: https://drive.google.com/x"), "Drive"),
        ("yalniz AstroLove", yasak("aciklama", "From AstroLove shop."), "AstroLoveArt"),
        ("tedarikci adi (etsy_common ENGEL)", yasak("aciklama", "Printed by Printify."), "metin yasak kapisi"),
    ]


def test_kapilar_bilinen_pass():
    for tur in ("digital", "physical"):
        yol, S, kok = spec_kur(tur)
        K = U.kapilar(S, kok)
        assert K["hata"] == [], (tur, K["hata"])


def test_kapilar_bilinen_fail():
    kotu = []
    for ad, f, bek in _vaka_listesi():
        yol, S, kok = spec_kur("digital")
        f(kok, S)
        h = kapi_hata(S, kok)
        ok = any(bek in x for x in h)
        print(("PASS " if ok else "FAIL ") + ad + ("" if ok else f" | {h}"), flush=True)
        if not ok:
            kotu.append((ad, h))
    assert not kotu, kotu


def test_baslik_15_kelime_uyari_hata_degil():
    yol, S, kok = spec_kur("digital")
    S["baslik"] = "Pisces and Scorpio Open When Letters Printable Couple Gift for Him for Her Love Notes Set"
    K = U.kapilar(S, kok)
    assert K["hata"] == [] and any("kelime" in x for x in K["uyari"]), K


def test_video_mvhd_surum1():
    d = Path(tempfile.mkdtemp())
    assert abs(U.mp4_sure(mp4(d / "a.mp4", 12.5, surum=1)) - 12.5) < 1e-6
    assert abs(U.mp4_sure(mp4(d / "b.mp4", 7)) - 7) < 1e-6
    (d / "c.mp4").write_bytes(b"bozuk")
    assert U.mp4_sure(d / "c.mp4") is None


def test_kapi_fail_ise_istek_yok():
    yol, S, kok = spec_kur("digital")
    S["aciklama"] += " premium"
    yol.write_text(json.dumps(S), encoding="utf-8")
    E, api = kur()
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    assert "DUR-ON" in str(kod) and E.istekler == [], (kod, E.istekler)


# ------------------------------------------------------------------ testler: yazim yolu kapilari
def test_taslak_govde_kapi():
    yasak = [("PATCH", f"/shops/{SHOP}/listings/5", {"state": "inactive"}),
             ("PUT", f"/shops/{SHOP}/listings/5", {"title": "x"}),
             ("POST", f"/shops/{SHOP}/listings", {"title": "x", "state": "active"}),
             ("POST", f"/shops/{SHOP}/listings", {"title": "x", "should_auto_renew": "true"}),
             ("POST", f"/shops/{SHOP}/listings/5/renew", {}),
             ("PUT", "/listings/5/inventory", {"products": [{"offerings": [{"state": "active"}]}]})]
    for m, p, g in yasak:
        try:
            U.taslak_govde_kapi(m, p, g); assert False, f"gecti: {m} {p} {g}"
        except SystemExit as e:
            assert "YASAK" in str(e.code)
    U.taslak_govde_kapi("PUT", "/listings/5/inventory", {"products": [{"offerings": [{"readiness_state_id": 1}]}],
                                                       "readiness_state_on_property": []})
    U.taslak_govde_kapi("POST", f"/shops/{SHOP}/listings", {"title": "x", "readiness_state_id": 9})
    # istemci de ayni kapidan gecer: taslak modunda PATCH istek gondermeden durur
    E, api = kur()
    api.mod, api.lid = "taslak", 5
    try:
        api.patch(f"/shops/{SHOP}/listings/5", {"state": "inactive"}); assert False
    except SystemExit as e:
        assert "YASAK" in str(e.code)
    assert E.istekler == []


def test_taslak_active_olursa_dur_ve_patch_yok():
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    E.aktif_sonra = r"/images$"
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    assert kod == 2, (kod, D and D["hata"])
    assert not [x for x in E.yaz() if x[0] == "PATCH"], "active gorulunce PATCH gonderildi"
    assert not [x for x in E.yaz() if x[1].endswith("/videos")], "active sonrasi yazim surdu"
    assert any("active" in x for x in D["hata"])


def test_taslak_geri_okuma_fail_dur():
    yol, S, kok = spec_kur("digital")
    E, api = kur()

    def boz(x):
        if x.get("tags"):
            x["tags"] = x["tags"][:-1]
        return x
    E.get_bozuk = boz
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    assert "FAIL geri okuma" in str(kod) and D["kontrol"]["13 etiket"] is False, (kod, D and D.get("kontrol"))


def test_taslak_onaysiz_istek_yok():
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    rc, kod, D = calis("taslak", yol, api, env={})
    assert "U2_ILAN_ONAY" in str(kod) and E.istekler == []


def test_nitelik_taksonomide_yoksa_dur():
    yol, S, kok = spec_kur("digital")
    S["nitelikler"][1] = dict(ad="Holiday", degerler=["Halloween"])
    yol.write_text(json.dumps(S), encoding="utf-8")
    E, api = kur()
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    assert "magaza dogrulamasi" in str(kod) and E.yaz() == [], kod


def test_kota_yetersizse_dur():
    yol, S, kok = spec_kur("digital")
    E, api = kur(kalan=40)
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    assert "kota" in str(kod) and E.yaz() == [], kod


def test_kota_sert_tabani_her_istek():
    E, api = kur(kalan=12)
    api.mod = "kuru"
    try:
        for _ in range(10):
            api.get(f"/shops/{SHOP}")
        assert False, "taban gecildi"
    except SystemExit as e:
        assert "kota" in str(e.code)
    assert E.kalan >= U.KOTA_SINIRI - 1


def test_ayni_baslik_varsa_yeni_taslak_acilmaz():
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    calis("taslak", yol, api, env={U.ONAY: "taslak"})
    n = len(E.L)
    E2_api = U.U2Istemci(Depo())
    rc, kod, D = calis("taslak", yol, E2_api, env={U.ONAY: "taslak"})
    assert "ayni baslikli" in str(kod) and len(E.L) == n, kod


def test_taslak_devam_yarim_ilan():
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    E.hata = {r"/files$": 500}
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    assert kod is not None and "500" in str(kod), kod
    lid = max(E.L)
    n_gorsel = len([x for x in E.yaz() if x[1].endswith("/images")])
    E.hata = {}
    rc, kod, D = calis("taslak", yol, U.U2Istemci(Depo()), lid=lid, env={U.ONAY: "taslak"})
    assert rc == 0, (kod, D and D["hata"])
    assert len([x for x in E.yaz() if x[1].endswith("/images")]) == n_gorsel, "devamda gorsel yeniden yuklendi"
    assert len(E.L) == 1 and len(E.L[lid]["_files"]) == 2


# ------------------------------------------------------------------ testler: yayin
def test_yayin_serdar_kaydi_yoksa_calismaz():
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    rc, kod, D = calis("yayin", yol, api, lid="7100000001", env={U.ONAY: "yayin:7100000001"})
    assert "Serdar" in str(kod) and E.istekler == [], kod
    rc, kod, D = calis("yayin", yol, api, lid="7100000001", env={U.ONAY: "yayin:7100000001", U.SERDAR_KAYIT: "   "})
    assert "Serdar" in str(kod) and E.istekler == [], kod


def test_yayin_onay_listing_uyusmazsa_calismaz():
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    rc, kod, D = calis("yayin", yol, api, lid="7100000001", env={U.ONAY: "yayin:7100000002", U.SERDAR_KAYIT: "KARARLAR_20261218_1"})
    assert "yayin:<listing_id>" in str(kod) and E.istekler == [], kod


def test_yayin_basarili_tek_patch():
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    lid = D["listing_id"]
    n0 = len(E.yaz())
    rc, kod, D = calis("yayin", yol, U.U2Istemci(Depo()), lid=lid, env={U.ONAY: f"yayin:{lid}", U.SERDAR_KAYIT: "KARARLAR_20261218_1"})
    assert rc == 0, (kod, D and D["hata"])
    yz = E.yaz()[n0:]
    assert [(x[0], x[3]) for x in yz] == [("PATCH", {"state": "active"})], yz
    assert E.L[lid]["state"] == "active" and D["serdar_onay_kaydi"] == "KARARLAR_20261218_1"


def test_yayin_taslak_specten_farkliysa_dur():
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    lid = D["listing_id"]
    E.L[lid]["_per"] = []
    n0 = len(E.yaz())
    rc, kod, D = calis("yayin", yol, U.U2Istemci(Depo()), lid=lid, env={U.ONAY: f"yayin:{lid}", U.SERDAR_KAYIT: "KARARLAR_20261218_1"})
    assert "yayina alinmadi" in str(kod) and E.yaz()[n0:] == [] and E.L[lid]["state"] == "draft", kod


def test_yayin_istemcisi_yalniz_state_active():
    E, api = kur()
    api.mod, api.lid = "yayin", 5
    for f in (lambda: api.patch(f"/shops/{SHOP}/listings/5", {"state": "active"}),          # yayinla() disinda PATCH yok
              lambda: api.put_json("/listings/5/inventory", {"products": []})):
        try:
            f(); assert False
        except SystemExit as e:
            assert "YASAK" in str(e.code)
    api._yayin = True
    try:
        api._izin("PATCH", f"/shops/{SHOP}/listings/5", {"data": {"state": "active", "title": "x"}}); assert False
    except SystemExit as e:
        assert "YASAK" in str(e.code)
    assert E.istekler == []


# ------------------------------------------------------------------ testler: is akisi
def test_workflow_sozlesmesi():
    t = (KOK / ".github" / "workflows" / "u2-ilan-yazici.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch" in t and "actions: read" in t and "concurrency:" not in t and "schedule" not in t
    kilit = t.index("python3 scripts/etsy/kilit_bekle.py")
    tok = t.index('rclone copyto "gdrive:ASTROLOVE/TEMP/ETSY_TOKEN.json" _work/ETSY_TOKEN.json')
    kos = t.index("python3 scripts/etsy/u2_ilan_yazici.py")
    assert t.index('rclone copy "gdrive:$SPEC_KLASOR" _girdi') < kilit < tok < kos, "sira: girdi < kilit < token < kosu"
    assert "serdar_onay_kaydi" in t and "U2_SERDAR_ONAY_KAYDI" in t and "ASTROLOVE/TEMP/U2_ILAN_${GITHUB_RUN_ID" in t
    assert "sir_koru.py tara" in t and "token_geri_yaz.sh" in t
    sys.path.insert(0, str(KOK / "scripts" / "etsy"))
    import kilit_bekle
    assert ".github/workflows/u2-ilan-yazici.yml" in kilit_bekle.kilit_kumesi(str(KOK)), "Etsy kilit kumesinde degil"


def _sonra():
    EC.BEYAN_HATA.clear()


def teardown_function(f):   # pytest: AI beyan atexit cikisi baska testi etkilemesin
    _sonra()


if __name__ == "__main__":
    testler = [(ad, f) for ad, f in list(globals().items()) if ad.startswith("test_") and callable(f)]
    kotu = []
    for ad, f in testler:
        try:
            f()
            print(f"PASS {ad}", flush=True)
        except BaseException as e:  # noqa: BLE001
            kotu.append(ad)
            print(f"FAIL {ad} | {type(e).__name__}: {str(e)[:400]}", flush=True)
        finally:
            _sonra()
    print(f"OZET {len(testler) - len(kotu)}/{len(testler)} PASS", flush=True)
    sys.exit(1 if kotu else 0)
