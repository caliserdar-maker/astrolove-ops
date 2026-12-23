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
import hashlib  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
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
            "Print at home on matte art paper and fill in the blank lines.\n\n" + EC.ARTWORK_NOTE_DIJITAL["en"])   # Merkez 18 Ara: dijital not
ACIKLAMA_FIZ = ("Pisces and Scorpio zodiac print for couples, printed on matte art paper.\n\n" + EC.ARTWORK_NOTE["en"])
SON_OUT = []


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sha_ekle(S, kok):
    """SPEC'teki her gorsel / video / dosyaya olculen sha256 (K3: pilotta zorunlu)."""
    for g in S.get("gorseller") or []:
        g["sha256"] = _sha(kok / g["dosya"])
    if S.get("video"):
        S["video"]["sha256"] = _sha(kok / S["video"]["dosya"])
    for d in S.get("dosyalar") or []:
        d["sha256"] = _sha(kok / d["dosya"])
    return S


def spec_kur(tur="digital"):
    """-> (spec yolu, spec sozlugu, kok). Gecerli SPEC (bilinen PASS)."""
    kok = Path(tempfile.mkdtemp(prefix="u2spec_"))
    png(kok / "img" / "01_kapak.png", 2400, 2400)
    png(kok / "img" / "02.png", 2000, 2500)
    png(kok / "img" / "03.png", 3000, 2000)
    S = dict(sema=U.SEMA, sku="U2-G1-PS", tur=tur, baslik="Pisces and Scorpio Open When Letters, Printable Couple Gift",
             aciklama=ACIKLAMA, artwork_notu="dijital" if tur == "digital" else "poster", etiketler=list(ETIKET), fiyat=7.9, taxonomy_id=TX, who_made="i_did",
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
        S.update(baslik="Pisces and Scorpio Zodiac Print, Matching Couple Gift", aciklama=ACIKLAMA_FIZ, when_made="made_to_order",
                 kargo_profili_id=PROFIL,
                 iade_politikasi_id=IADE, islem_suresi=dict(min=3, max=5), bolum_id=BOLUM, malzemeler=["Paper"],
                 varyasyonlar=[dict(ad="Size", fiyatli=True, degerler=[dict(ad="8x10 in", fiyat=39.9), dict(ad="11x14 in", fiyat=49.9)]),
                               dict(ad="Primary color", degerler=[dict(ad="Gold"), dict(ad="Black")])])
    sha_ekle(S, kok)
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
    SON_OUT.append(out)
    eski = {k: os.environ.get(k) for k in (U.ONAY, U.SERDAR_KAYIT, U.KARAR_DOSYA, U.KARAR_YOL)}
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

    def disari_gorsel(kok, S):
        w = kok.parent / "_work"
        w.mkdir(exist_ok=True)
        png(w / "ETSY_TOKEN.json", 2400, 2400)          # var olan dosya: FAIL nedeni yokluk degil, hapis
        S["gorseller"][1]["dosya"] = "../_work/ETSY_TOKEN.json"

    def mutlak_dosya(kok, S):
        d = Path(tempfile.mkdtemp()) / "dis.pdf"
        d.write_bytes(b"%PDF dis")
        S["dosyalar"][0]["dosya"] = str(d.resolve())

    def mutlak_video(kok, S):
        S["video"]["dosya"] = str((kok / "video.mp4").resolve())   # klasor icini gosterse de mutlak yol FAIL

    def exe_dosya(kok, S):
        (kok / "f" / "a.exe").write_bytes(b"MZ")
        S["dosyalar"][0].update(dosya="f/a.exe", ad="AstroLoveArt_a.exe")

    def fiz_dijital(kok, S):
        komb([2])(kok, S)
        S["artwork_notu"] = "dijital"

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
        # O2 yol hapsi + uzanti beyaz listesi
        ("gorsel ../_work/ETSY_TOKEN.json", disari_gorsel, "SPEC klasoru disinda"),
        ("dosya mutlak yol", mutlak_dosya, "SPEC klasoru disinda"),
        ("video mutlak yol", mutlak_video, "video: yol gecersiz"),
        ("dosya ic ice .. (klasor icine donse de)", m(lambda kok, S: S["dosyalar"][0].update(dosya="f/../f/a.pdf")), "SPEC klasoru disinda"),
        ("dosya bos yol", m(lambda kok, S: S["dosyalar"][0].update(dosya="")), "SPEC klasoru disinda"),
        ("dosya .exe", exe_dosya, "uzanti"),
        ("dosya adi uzantisi farkli", m(lambda kok, S: S["dosyalar"][0].update(ad="AstroLoveArt_Open_When_Letters.zip")), "uzanti"),
        ("dosya adinda /", m(lambda kok, S: S["dosyalar"][0].update(ad="x/AstroLoveArt.pdf")), "gecersiz karakter"),
        # K4
        ("kisisellestirme sorusu > 45", m(lambda kok, S: S["kisisellestirme"].update(soru="x" * 46)), "sorusu 46 > 45"),
        ("varyasyon 71 secenek", komb([71]), "71 secenek > 70"),
        # O6 (Merkez 18 Ara): digital -> dijital, physical -> poster; baska not FAIL
        ("dijitalde poster notu", m(lambda kok, S: S.update(artwork_notu="poster", aciklama=S["aciklama"].replace(
            EC.ARTWORK_NOTE_DIJITAL["en"], EC.ARTWORK_NOTE["en"]))), "uyusmuyor"),
        ("cam notu", m(lambda kok, S: S.update(artwork_notu="cam")), "artwork_notu 'cam'"),
        ("fizikselde dijital notu", fiz_dijital, "uyusmuyor"),
        ("dijital notu aciklamada poster cumlesi", m(lambda kok, S: S.update(aciklama=S["aciklama"].replace(
            EC.ARTWORK_NOTE_DIJITAL["en"], EC.ARTWORK_NOTE["en"]))), "ARTWORK NOTE"),
        # K3 bicim
        ("sha256 bicimi", m(lambda kok, S: S["gorseller"][0].update(sha256="abc")), "bicimi gecersiz"),
        ("sha256 farkli", m(lambda kok, S: S["dosyalar"][0].update(sha256="0" * 64)), "uyusmuyor"),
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


def test_taslak_active_olursa_acil_tek_patch_inactive_ve_dur():
    """Inceleme O5: her yazim asamasindan sonra active -> TEK PATCH {"state": "inactive"} + geri okuma + DUR (cikis 2), sonrasi yazim yok."""
    for desen, asama in ((r"/inventory$", "2 envanter"), (r"/images$", "3 gorseller"), (r"/personalization$", "6 kisisellestirme"),
                         (r"/properties/\d+$", "7 nitelikler")):
        yol, S, kok = spec_kur("digital")
        E, api = kur()
        E.aktif_sonra = desen
        rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
        assert kod == 2, (desen, kod, D and D["hata"])
        lid = D["listing_id"]
        yz = E.yaz()
        p = [x for x in yz if x[0] == "PATCH"]
        assert [(x[1], x[3]) for x in p] == [(f"/shops/{SHOP}/listings/{lid}", {"state": "inactive"})], (desen, p)
        assert yz[-1][0] == "PATCH", (desen, "acil PATCH'ten sonra yazim surdu", yz[-3:])
        assert E.L[lid]["state"] == "inactive" and D["acil_inactive"] == {"adim": asama, "sonra": "inactive"}, (desen, D.get("acil_inactive"))
        assert any("active" in x for x in D["hata"]) and D["sonuc"] == "DUR"


def test_kilit_acikken_dongu_ortasinda_active_olursa_acil_kapatir():
    """Yazim kilidi (23 Ara) gercekten acikken: taslak gorsel / dosya / nitelik dongusunun ORTASINDA active olur -> sonraki yazimin on okumasi
    acil kapatmayi calistirir; ilan yayinda kalmaz, TEK PATCH, cikis 2. Kancasiz (mutasyon) ilan active kalirdi."""
    import etsy_common as EC
    ort = {U.ONAY: "taslak", "GITHUB_ACTIONS": "true", "GITHUB_RUN_ID": "7", "GITHUB_RUN_ATTEMPT": "1", "GITHUB_REF": "refs/heads/main",
           "GITHUB_WORKFLOW_REF": "a/b/.github/workflows/u2-ilan-yazici.yml@refs/heads/main"}
    eski, eski_ort = EC._sahte_magaza, dict(os.environ)
    try:
        EC._sahte_magaza = lambda g: False
        for desen in (None, r"/inventory$", r"/images$", r"/files$", r"/properties/\d+$"):
            yol, S, kok = spec_kur("digital")
            E, api = kur()
            if desen:
                E.aktif_sonra = desen
            rc, kod, D = calis("taslak", yol, api, env=dict(ort))
            lid, yz = D["listing_id"], E.yaz()
            if not desen:
                assert not kod and E.L[lid]["state"] == "draft" and D["sonuc"] == "PASS (TASLAK)", (kod, D["sonuc"], E.L[lid]["state"], D["hata"])      # bilinen gecen
                continue
            assert kod == 2 and E.L[lid]["state"] == "inactive", (desen, kod, E.L[lid]["state"], D["hata"])
            assert len([x for x in yz if x[0] == "PATCH"]) == 1 and yz[-1][0] == "PATCH", (desen, yz[-3:])
            assert D["acil_inactive"]["sonra"] == "inactive" and D["sonuc"] == "DUR", desen
    finally:
        EC._sahte_magaza = eski
        os.environ.clear()
        os.environ.update(eski_ort)


def test_istek_tahmini_kilit_okumasini_sayar():
    K = dict(gorseller=[0] * 10, video=None, dosyalar=[0] * 5)
    assert U.istek_tahmini({}, K, {"nitelik": [0] * 3}) == 2 * (1 + 2 + 1 + 10 + 1 + 6 + 2 + 3) - 1 + 26


def test_taslak_acil_patch_hata_verirse_yine_dur_kod2():
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    E.aktif_sonra = r"/inventory$"
    E.hata = {r"/listings/\d+$": 500}            # yalniz acil PATCH (create yolu /listings'te biter, eslesmez)
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    assert kod == 2, (kod, D and D["hata"])
    assert len([x for x in E.yaz() if x[0] == "PATCH"]) == 1, "5xx'te acil PATCH yeniden gonderildi"
    assert D["acil_inactive"]["sonra"].startswith("hata"), D["acil_inactive"]


def test_taslak_acil_izni_dar():
    """Acil izin: yalniz taslak modunda, islenen taslakta, kosu basina bir kez, yalniz {"state": "inactive"}; baska PATCH yok."""
    E, api = kur()
    api.mod, api.lid = "taslak", 7100000001
    E.L[7100000001] = dict(listing_id=7100000001, state="active")
    for f in (lambda: api.patch(f"/shops/{SHOP}/listings/7100000001", {"state": "inactive"}),       # acil_inaktif disinda PATCH yok
              lambda: api.patch(f"/shops/{SHOP}/listings/7100000001", {"state": "draft"})):
        try:
            f(); assert False, "acil disi PATCH gecti"
        except SystemExit as e:
            assert "YASAK" in str(e.code)
    api._acil = True
    for m, p, kw in (("PATCH", f"/shops/{SHOP}/listings/7100000001", {"data": {"state": "inactive", "title": "x"}}),
                     ("PATCH", f"/shops/{SHOP}/listings/7100000002", {"data": {"state": "inactive"}}),
                     ("PUT", "/listings/7100000001/inventory", {"json_body": {}}),
                     ("PATCH", f"/shops/{SHOP}/listings/7100000001", {"data": {"state": "active"}})):
        try:
            api._izin(m, p, kw); assert False, f"acil izni genis: {m} {p} {kw}"
        except SystemExit as e:
            assert "YASAK" in str(e.code)
    api._acil = False
    assert E.istekler == []
    api.acil_inaktif(SHOP)
    assert [(x[0], x[3]) for x in E.yaz()] == [("PATCH", {"state": "inactive"})]
    try:
        api.acil_inaktif(SHOP); assert False, "ikinci acil PATCH gecti"
    except SystemExit as e:
        assert "bir kez" in str(e.code)
    E2, api2 = kur()
    api2.mod, api2.lid = "kuru", 7100000001
    try:
        api2.acil_inaktif(SHOP); assert False
    except SystemExit:
        pass
    api2.mod = "yayin"
    try:
        api2.acil_inaktif(SHOP); assert False
    except SystemExit:
        pass
    assert E2.istekler == []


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


def _tarih(gun=0):
    """Europe/Istanbul bugun + gun -> YYYYMMDD (yayin kaydi bugun ya da dun olmali)."""
    import datetime as dt
    return (U.bugun_istanbul() + dt.timedelta(days=gun)).strftime("%Y%m%d")


def yayin_env(kok, lid, metin=None, kayit=None, yol=None, iz=True):
    """Yayin icin: KARARLAR dosyasi (yerel kopya; dogru onay satiri) + ILAN_IZI (is akisi SPEC klasorune yazar) + ortam."""
    T = _tarih()
    kayit = kayit if kayit is not None else f"KARARLAR_{T}_7"
    yol = yol if yol is not None else f"AstroLove_Kayit/AstroLove_KARARLAR_{T}_2.md"
    k = Path(tempfile.mkdtemp(prefix="u2karar_")) / "KARARLAR.txt"
    k.write_text(metin if metin is not None else f"Onceki satir.\n{kayit} Serdar: pilot ilan yayinlansin. SERDAR_ONAY yayin:{lid}\n",
                 encoding="utf-8")
    if iz:
        (kok / U.IZ_AD).write_text(json.dumps({"listing_id": int(lid)}), encoding="utf-8")
    return {U.ONAY: f"yayin:{lid}", U.SERDAR_KAYIT: kayit, U.KARAR_DOSYA: str(k), U.KARAR_YOL: yol}


def test_yayin_basarili_tek_patch():
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    lid = D["listing_id"]
    iz = json.loads((SON_OUT[-1] / U.IZ_AD).read_text(encoding="utf-8"))
    assert iz["listing_id"] == lid and iz["mod"] == "taslak", iz          # K2: taslak kosusu ILAN_IZI yazar
    n0 = len(E.yaz())
    rc, kod, D = calis("yayin", yol, U.U2Istemci(Depo()), lid=lid, env=yayin_env(kok, lid))
    assert rc == 0, (kod, D and D["hata"])
    yz = E.yaz()[n0:]
    assert [(x[0], x[3]) for x in yz] == [("PATCH", {"state": "active"})], yz
    assert E.L[lid]["state"] == "active" and D["serdar_onay_kaydi"] == f"KARARLAR_{_tarih()}_7"
    assert not EC.BEYAN_HATA


def test_yayin_taslak_specten_farkliysa_dur():
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    lid = D["listing_id"]
    E.L[lid]["_per"] = []
    n0 = len(E.yaz())
    rc, kod, D = calis("yayin", yol, U.U2Istemci(Depo()), lid=lid, env=yayin_env(kok, lid))
    assert "yayina alinmadi" in str(kod) and E.yaz()[n0:] == [] and E.L[lid]["state"] == "draft", kod


def test_yayin_kilidi_kararlar_kaydi():
    """Inceleme O1 + #192 tur 2 Y1: bicim KARARLAR_YYYYMMDD_N (gecerli, bugun / dun Istanbul), yol YALNIZ AstroLove_Kayit/AstroLove_KARARLAR_
    <ayni tarih>_*, AYNI satirda kayit + 'SERDAR_ONAY yayin:<lid>' (yayın da), olumsuzluk sozcugu yok; okunamazsa DUR. Incelemenin tum saldiri
    vakalari FAIL, dogru satir PASS. Her FAIL'de hicbir Etsy istegi (token dahil) yok."""
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    lid = D["listing_id"]
    n0 = len(E.istekler)
    bos = Path(tempfile.mkdtemp()) / "yok.txt"
    T, DUN = _tarih(), _tarih(-1)
    K = f"KARARLAR_{T}_7"
    ON = f"SERDAR_ONAY yayin:{lid}"
    Y = f"AstroLove_Kayit/AstroLove_KARARLAR_{T}_2.md"
    RET = "Serdar onayi yok"
    vakalar = [
        ("bicim serbest metin", dict(kayit="Serdar onayladi"), "bicimi"),
        ("bicim satir sonu", dict(kayit=f"{K}\nX"), "bicimi"),
        ("bicim 5 hane no", dict(kayit=f"KARARLAR_{T}_12345"), "bicimi"),
        ("bicim yil 19xx", dict(kayit="KARARLAR_19991218_1"), "bicimi"),
        ("tarih 20999999 (gecersiz)", dict(kayit="KARARLAR_20999999_7", yol="AstroLove_Kayit/AstroLove_KARARLAR_20999999_2.md"), "takvim"),
        ("tarih 20261332 (gecersiz)", dict(kayit="KARARLAR_20261332_7", yol="AstroLove_Kayit/AstroLove_KARARLAR_20261332_2.md"), "takvim"),
        ("tarih 2 gun once", dict(kayit=f"KARARLAR_{_tarih(-2)}_7", yol=f"AstroLove_Kayit/AstroLove_KARARLAR_{_tarih(-2)}_2.md"), "bugun ya da dun"),
        ("tarih yarin", dict(kayit=f"KARARLAR_{_tarih(1)}_7", yol=f"AstroLove_Kayit/AstroLove_KARARLAR_{_tarih(1)}_2.md"), "bugun ya da dun"),
        ("tarih eski yil", dict(kayit="KARARLAR_20250101_7", yol="AstroLove_Kayit/AstroLove_KARARLAR_20250101_2.md"), "bugun ya da dun"),
        ("yol yok", dict(yol=""), "AstroLove_Kayit/"),
        ("yol baska dosya", dict(yol="OFIS/NOTLAR.md"), "AstroLove_Kayit/"),
        ("yol SPEC klasorunde sahte KARARLAR", dict(yol=f"OFIS/U2_PILOT/g1/AstroLove_KARARLAR_{T}_x.md"), "AstroLove_Kayit/"),
        ("yol kok disi KARARLAR", dict(yol=f"AstroLove_KARARLAR_{T}_x.md"), "AstroLove_Kayit/"),
        ("yol alt klasor", dict(yol=f"AstroLove_Kayit/x/AstroLove_KARARLAR_{T}_x.md"), "AstroLove_Kayit/"),
        ("yol ..", dict(yol=f"AstroLove_Kayit/../AstroLove_KARARLAR_{T}_2.md"), "AstroLove_Kayit/"),
        ("tarih uyusmuyor", dict(yol=f"AstroLove_Kayit/AstroLove_KARARLAR_{DUN}_2.md"), "uyusmuyor"),
        ("eski bicim: yalniz yayin:<lid>", dict(metin=f"7. Serdar: pilot ilan yayinlansin. yayin:{lid}\n"), RET),
        ("reddetti", dict(metin=f"{K} Serdar reddetti: {ON} YAPILMAYACAK\n"), RET),
        ("YAPILMAYACAK", dict(metin=f"{K} {ON} YAPILMAYACAK\n"), RET),
        ("-yayin", dict(metin=f"{K} SERDAR_ONAY -yayin:{lid}\n"), RET),
        ("-SERDAR_ONAY", dict(metin=f"{K} -{ON}\n"), RET),
        ("yayin:<lid>a", dict(metin=f"{K} {ON}a\n"), RET),
        ("yayin:<lid>5", dict(metin=f"{K} {ON}5\n"), RET),
        ("on yayin (SERDAR_ONAY yok)", dict(metin=f"{K} \u00f6n yayin:{lid}\n"), RET),
        ("kayit no farkli (_9999)", dict(metin=f"KARARLAR_{T}_9999 {ON}\n"), RET),
        ("kayit no farkli (_77)", dict(metin=f"KARARLAR_{T}_77 {ON}\n"), RET),
        ("kayit ve onay ayri satirda", dict(metin=f"{K} Serdar: pilot\n{ON}\n"), RET),
        ("baska ilan", dict(metin=f"{K} SERDAR_ONAY yayin:1{lid}\n"), RET),
        ("degil", dict(metin=f"{K} {ON} degil\n"), RET),
        ("DEGIL (Turkce)", dict(metin=f"{K} {ON} DE\u011e\u0130L\n"), RET),
        ("iptal", dict(metin=f"{K} {ON} \u0130PTAL\n"), RET),
        ("sorulacak", dict(metin=f"{K} {ON} Serdar'a sorulacak\n"), RET),
        ("bekle", dict(metin=f"{K} {ON} bekleniyor\n"), RET),
        ("not", dict(metin=f"{K} {ON} not approved\n"), RET),
        ("no", dict(metin=f"{K} {ON} no\n"), RET),
        ("cancel", dict(metin=f"{K} {ON} cancelled\n"), RET),
        ("reject", dict(metin=f"{K} {ON} REJECTED\n"), RET),
        ("red", dict(metin=f"{K} {ON} red\n"), RET),
        ("dosya bos", dict(metin="  \n"), "okunamadi"),
    ]
    kotu = []
    for ad, kw, bek in vakalar:
        env = yayin_env(kok, lid, **{k: v for k, v in kw.items() if k in ("metin", "kayit", "yol")})
        rc, kod, _ = calis("yayin", yol, U.U2Istemci(Depo()), lid=lid, env=env)
        if not (rc is None and bek in str(kod)) or len(E.istekler) != n0:
            kotu.append((ad, rc, str(kod)[:160], len(E.istekler) - n0))
    assert not kotu, kotu
    # KARARLAR dosyasi SPEC klasoru icindeyse (sahte kopya) DUR
    env = yayin_env(kok, lid)
    ic = kok / "AstroLove_KARARLAR_kopya.txt"
    ic.write_text(Path(env[U.KARAR_DOSYA]).read_text(encoding="utf-8"), encoding="utf-8")
    env[U.KARAR_DOSYA] = str(ic)
    rc, kod, _ = calis("yayin", yol, U.U2Istemci(Depo()), lid=lid, env=env)
    assert "SPEC klasoru icinde" in str(kod) and len(E.istekler) == n0, kod
    ic.unlink()
    env = yayin_env(kok, lid)
    env[U.KARAR_DOSYA] = str(bos)                       # okuma yolu yok -> guvenli taraf DUR
    rc, kod, _ = calis("yayin", yol, U.U2Istemci(Depo()), lid=lid, env=env)
    assert "okunamadi" in str(kod) and len(E.istekler) == n0, kod
    env.pop(U.KARAR_DOSYA)
    rc, kod, _ = calis("yayin", yol, U.U2Istemci(Depo()), lid=lid, env=env)
    assert "okunamadi" in str(kod) and len(E.istekler) == n0, kod
    assert E.L[lid]["state"] == "draft"
    # bilinen PASS (dogru satir): bugun, dun, Turkce "yayın:", satir sonunda bosluk; --onay-kontrol token / istek / cikti olmadan 0
    pas = [dict(), dict(kayit=f"KARARLAR_{DUN}_12", yol=f"AstroLove_Kayit/AstroLove_KARARLAR_{DUN}_1.txt"),
           dict(metin=f"{K} Serdar: pilot yayinlansin. SERDAR_ONAY yay\u0131n:{lid}  \n"),
           dict(metin=f"x\r\n{K}\tSERDAR_ONAY yayin:{lid}\r\n")]
    eski = dict(os.environ)
    try:
        for kw in pas:
            os.environ.update(yayin_env(kok, lid, **kw))
            assert U.main(["--mod", "yayin", "--spec", str(yol), "--listing-id", str(lid), "--onay-kontrol"]) == 0, kw
        os.environ[U.KARAR_DOSYA] = str(bos)
        try:
            U.main(["--mod", "yayin", "--spec", str(yol), "--listing-id", str(lid), "--onay-kontrol"]); assert False
        except SystemExit as e:
            assert "okunamadi" in str(e.code)
    finally:
        os.environ.clear(); os.environ.update(eski)
    assert len(E.istekler) == n0


def test_ilan_izi_k2():
    """K2: SPEC klasorundeki ILAN_IZI.json listing_id'si: yeni taslak acilmaz / farkli ilana devam ve yayin yok; yayinda iz zorunlu."""
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    for iz, bek in ((7100000555, "onceki kosu"), ("BELIRSIZ", "onceki kosu")):
        (kok / U.IZ_AD).write_text(json.dumps({"listing_id": iz}), encoding="utf-8")
        rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
        assert bek in str(kod) and E.istekler == [], (iz, kod)
    (kok / U.IZ_AD).write_text("{bozuk", encoding="utf-8")
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    assert "bozuk" in str(kod) and E.istekler == [], kod
    (kok / U.IZ_AD).write_text(json.dumps({"listing_id": 7100000555}), encoding="utf-8")
    rc, kod, D = calis("taslak", yol, api, lid="7100000001", env={U.ONAY: "taslak"})
    assert "farkli" in str(kod) and E.istekler == [], kod
    rc, kod, D = calis("kuru", yol, api)
    assert rc == 1 and any("onceki kosu" in x for x in D["hata"]), (rc, D and D["hata"])
    n0 = len(E.istekler)
    (kok / U.IZ_AD).write_text(json.dumps({"listing_id": "ACILMADI (Etsy reddetti)"}), encoding="utf-8")
    rc, kod, D = calis("taslak", yol, U.U2Istemci(Depo()), env={U.ONAY: "taslak"})
    assert rc == 0, (kod, D and D["hata"])                    # reddedilen olusturma: yeni taslak acilabilir
    lid = D["listing_id"]
    n1 = len(E.yaz())
    for iz in (None, 7100000999):
        env = yayin_env(kok, lid, iz=False)
        if iz is None:
            (kok / U.IZ_AD).unlink()
        else:
            (kok / U.IZ_AD).write_text(json.dumps({"listing_id": iz}), encoding="utf-8")
        rc, kod, D = calis("yayin", yol, U.U2Istemci(Depo()), lid=lid, env=env)
        assert U.IZ_AD in str(kod) and E.yaz()[n1:] == [], (iz, kod)
    assert n0 >= 0 and E.L[lid]["state"] == "draft"


def test_ayni_baslik_normalize_k2():
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    E.L[7000000001] = dict(listing_id=7000000001, state="inactive", title="  pisces AND scorpio open when letters,   PRINTABLE couple gift ")
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    assert "ayni baslikli" in str(kod) and E.yaz() == [], kod
    assert U._bnorm("A &amp; B  c") == U._bnorm("a & b c") and U._bnorm("Gift") != U._bnorm("Gifts")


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
def _yml():
    return (KOK / ".github" / "workflows" / "u2-ilan-yazici.yml").read_text(encoding="utf-8")


def _job_adimlari(yml, job):
    """job -> {adim adi: run metni} (girinti 6 / 8 / 10; test_fiyat_490_akis.py deseni)."""
    blok = yml.split(f"\n  {job}:\n", 1)[1]
    blok = re.split(r"\n  [a-z_]+:\n", blok, 1)[0]
    out = {}
    for b in blok.split("\n      - name: ")[1:]:
        ad = b.split("\n", 1)[0].strip()
        m = re.search(r"\n        run: \|\n((?:          .*\n|\n)+)", b + "\n")
        out[ad] = "\n".join(x[10:] for x in m.group(1).splitlines()) if m else None
    return out, blok


ENV_ADIM = "Serdar onay korumasi (environment serdar-yayin required reviewers; token / Etsy oncesi)"


def test_workflow_sozlesmesi():
    t = _yml()
    assert "workflow_dispatch" in t and "actions: read" in t and "concurrency:" not in t and "schedule" not in t
    for job in ("ilan", "yayin"):
        A, blok = _job_adimlari(t, job)
        kilit = blok.index("python3 scripts/etsy/kilit_bekle.py")
        tok = blok.index('rclone copyto "gdrive:ASTROLOVE/TEMP/ETSY_TOKEN.json" _work/ETSY_TOKEN.json')
        kos = blok.index('python3 scripts/etsy/u2_ilan_yazici.py --mod "$M" --spec "$PWD/_girdi/$SPEC_AD" --out _out "${EK[@]}"\n')
        on = blok.index("--onay-kontrol")
        assert blok.index('rclone copy "gdrive:$SPEC_KLASOR" _girdi') < on < kilit < tok < kos, (job, "sira: girdi < onay kontrolu < kilit < token < kosu")
        m = re.search(r"timeout-minutes: (\d+)", blok)
        assert m and int(m.group(1)) >= 200, (job, "O4: job suresi kilit bekleme (120) + kosu icin >= 200")
        assert "sir_koru.py tara" in blok and "token_geri_yaz.sh" in blok and "ASTROLOVE/TEMP/U2_ILAN_${GITHUB_RUN_ID" in blok
        assert 'rclone copyto _out/ILAN_IZI.json "gdrive:$SPEC_KLASOR/ILAN_IZI.json"' in blok
    Ai, bi = _job_adimlari(t, "ilan")
    Ay, by = _job_adimlari(t, "yayin")
    # yayin ayri job + environment serdar-yayin (O1 c); ilan job'unda environment yok, yayin calismaz
    assert "if: ${{ inputs.mod == 'yayin' }}\n    environment: serdar-yayin\n" in by and "environment:" not in bi
    assert "if: ${{ inputs.mod != 'yayin' }}" in bi
    # ortak adimlar birebir ayni (kayma yok); fark yalniz yayin'in KARARLAR indirmesi ve kapidaki IS
    assert set(Ay) - set(Ai) == {"KARARLAR kaydi indir (Serdar onayi, Etsy disi, KILITTEN ONCE)", ENV_ADIM,
                                    "Serdar onay isareti (calisma ani yazim kilidi; etsy_common.yazim_onay_kapisi)"} and set(Ai) <= set(Ay), \
        (set(Ai) ^ set(Ay))
    # Y2: environment korumasi adimi checkout'tan hemen sonra, token / kilit / Etsy'den once; yalniz yayin job'unda
    assert by.index("uses: actions/checkout@v4") < by.index(ENV_ADIM) < by.index("uses: actions/setup-python@v5") \
        < by.index("python3 scripts/etsy/kilit_bekle.py") < by.index('rclone copyto "gdrive:ASTROLOVE/TEMP/ETSY_TOKEN.json"')
    assert "u2_env_koruma.py" not in bi
    for ad in Ai:
        assert Ai[ad] == Ay[ad], f"iki job'da adim farkli: {ad}"
    k = Ay["KARARLAR kaydi indir (Serdar onayi, Etsy disi, KILITTEN ONCE)"]
    assert by.index("KARARLAR kaydi indir") < by.index("python3 scripts/etsy/kilit_bekle.py")
    assert 'rclone copyto "gdrive:$KARAR_YOL" _karar/KARARLAR.txt' in k and "[ -s _karar/KARARLAR.txt ]" in k
    for ad in ("U2 ilan yazici", "Onay ve SPEC kontrolu (token / Etsy yok, KILITTEN ONCE)"):
        assert 'U2_KARARLAR_YOL="$KARAR_YOL" U2_KARARLAR_DOSYA="$PWD/_karar/KARARLAR.txt"' in Ay[ad]
    assert "serdar_onay_kaydi" in t and "U2_SERDAR_ONAY_KAYDI" in t and "kararlar_dosyasi" in t
    assert "grep -Eq" not in t and "grep -q '\\.\\.'" not in t, "O3: girdi kapisi grep (satir bazli) kullanmaz"
    sys.path.insert(0, str(KOK / "scripts" / "etsy"))
    import kilit_bekle
    assert ".github/workflows/u2-ilan-yazici.yml" in kilit_bekle.kilit_kumesi(str(KOK)), "Etsy kilit kumesinde degil"



# ------------------------------------------------------------------ testler: inceleme 18 Ara duzeltmeleri
def test_sha256_pilotta_zorunlu_k3():
    yol, S, kok = spec_kur("digital")
    for sil in (lambda: S["gorseller"][2].pop("sha256"), lambda: S["video"].pop("sha256"), lambda: S["dosyalar"][1].pop("sha256")):
        yol, S, kok = spec_kur("digital")
        sil()
        yol.write_text(json.dumps(S), encoding="utf-8")
        for mod in ("taslak", "yayin"):
            assert any("sha256 SPEC'te yok" in x for x in U.kapilar(S, kok, mod)["hata"]), mod
        K = U.kapilar(S, kok, "kuru")
        assert K["hata"] == [] and any("sha256 SPEC'te yok" in x for x in K["uyari"]), K
        E, api = kur()
        rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
        assert "DUR-ON" in str(kod) and E.istekler == [], kod


def test_dijital_beyan_notu_etsy_common_o6():
    """Merkez 18 Ara: artwork_kabul_dijital baglaminda YALNIZ ARTWORK_NOTE_DIJITAL; poster / cam notu ve AI cumlesi sayilmaz, AI sozcugu yasak."""
    DIJ, POS, CAM, AI = EC.ARTWORK_NOTE_DIJITAL["en"], EC.ARTWORK_NOTE["en"], EC.ARTWORK_NOTE_CAM["en"], EC.AI_BEYAN["en"]
    assert DIJ == "Every couple symbol is an original AstroLoveArt design, drawn by hand. The preview images show the printable pages."

    def gecer(metin, yol="/shops/1/listings", dil=None):
        try:
            EC.ai_beyan_kapisi("POST" if dil is None else "PUT", yol if dil is None else f"/listings/5/translations/{dil}",
                               data={"description": "Text.\n\n" + metin}); return True
        except SystemExit:
            return False
    with EC.artwork_kabul_dijital():
        assert gecer(DIJ), "dijital not gecmedi"
        assert gecer("Intro\n" + DIJ.replace(" ", "  ") + "\nEnd"), "bosluk normalize"
        assert not gecer(POS) and not gecer(CAM), "poster / cam notu dijital baglamda gecti"
        assert not gecer(AI), "AI cumlesi dijital baglamda gecti"
        assert not gecer(DIJ + " Mockups made with AI."), "AI sozcugu dijital baglamda gecti"
        assert not gecer(DIJ + " artificial intelligence"), "artificial intelligence gecti"
        assert not gecer(DIJ.split(". ")[0] + "."), "yarim cumle gecti"
        assert not gecer(DIJ, dil="ru") and not gecer(DIJ, dil="de"), "dijital not yalniz en"
    assert not gecer(DIJ), "baglam disinda dijital not gecti"
    with EC.artwork_kabul():
        assert gecer(POS) and not gecer(DIJ), "poster akisi degisti"
    with EC.artwork_kabul_cam():
        assert gecer(CAM) and gecer(AI) and not gecer(DIJ), "cam akisi degisti"
    with EC.artwork_kabul(), EC.artwork_kabul_dijital():
        assert gecer(DIJ) and not gecer(POS), "ic ice: dijital baglam onde"
    try:
        with EC.artwork_kabul_dijital():
            raise KeyError("x")
    except KeyError:
        pass
    assert EC._ARTWORK_DIJITAL[0] == 0 and EC._ARTWORK_KABUL[0] == 0 and EC._ARTWORK_CAM[0] == 0
    EC.BEYAN_HATA.clear()
    # u2 istemcisi dijital SPEC'te dijital baglamda yazar (createDraftListing AI beyan kapisindan gecti, poster notuyla gecmez)
    yol, S, kok = spec_kur("digital")
    E, api = kur()
    rc, kod, D = calis("taslak", yol, api, env={U.ONAY: "taslak"})
    assert rc == 0 and not EC.BEYAN_HATA and DIJ in E.yaz()[0][3]["description"], (kod, EC.BEYAN_HATA)
    api2 = U.U2Istemci(Depo())
    api2.mod, api2.notu = "taslak", "dijital"
    E.istekler.clear()
    try:
        api2.taslak_olustur(SHOP, dict(title="x", description="Text.\n\n" + POS, quantity=1)); assert False, "poster notlu govde dijital baglamda gitti"
    except SystemExit as e:
        assert "AI beyan" in str(e.code), e.code
    assert E.istekler == []
    EC.BEYAN_HATA.clear()


def _govde_kapi_istemci_vakalari(modul):
    """K5: taslak istemcisinde govdesinde state / renew olan izinli-yol yazimlari -> gecen (istek gonderilebilen) vakalar."""
    E, api = kur()
    api = modul.U2Istemci(Depo())
    api.mod, api.lid = "taslak", 7100000001
    gecen = []
    vakalar = [("POST", f"/shops/{SHOP}/listings", {"data": {"title": "x", "state": "active"}}, True),
               ("POST", f"/shops/{SHOP}/listings", {"data": {"title": "x", "should_auto_renew": "true"}}, True),
               ("PUT", "/listings/7100000001/inventory", {"json_body": {"products": [{"offerings": [{"state": "active"}]}]}}, False),
               ("POST", f"/shops/{SHOP}/listings/7100000001/personalization", {"json_body": {"personalization_questions": [], "state": "active"}}, False),
               ("PUT", f"/shops/{SHOP}/listings/7100000001/properties/500", {"data": {"value_ids": "1", "renew": "1"}}, False)]
    for m, p, kw, olustur in vakalar:
        api._olustur = olustur
        try:
            api._izin(m, p, kw)
            gecen.append((m, p))
        except SystemExit as e:
            assert "YASAK" in str(e.code)
        finally:
            api._olustur = False
    return gecen, E


def test_taslak_govde_kapi_istemci_ve_mutasyon_k5():
    gecen, E = _govde_kapi_istemci_vakalari(U)
    assert gecen == [], f"izinli yolda state / renew govdesi gecti: {gecen}"
    # gercek istemci yolu: taslak_olustur govdesinde state -> istek yok
    E, api = kur()
    api.mod = "taslak"
    try:
        api.taslak_olustur(SHOP, {"title": "x", "description": "Text.\n\n" + EC.ARTWORK_NOTE["en"], "state": "active"}); assert False
    except SystemExit as e:
        assert "YASAK" in str(e.code)
    assert E.istekler == []
    # MUTASYON: _izin'deki taslak_govde_kapi cagrisi silinirse yukaridaki vakalar gecer (test FAIL verir)
    kaynak = (KOK / "scripts" / "etsy" / "u2_ilan_yazici.py").read_text(encoding="utf-8")
    hedef = '            taslak_govde_kapi(m, path, kw.get("data"), kw.get("json_body"), kw.get("params"))\n'
    assert kaynak.count(hedef) == 1
    mut = type(sys)("u2_mut")
    mut.__file__ = str(KOK / "scripts" / "etsy" / "u2_ilan_yazici.py")
    exec(compile(kaynak.replace(hedef, ""), "u2_mut", "exec"), mut.__dict__)
    gecen_mut, _ = _govde_kapi_istemci_vakalari(mut)
    assert len(gecen_mut) == 5, f"mutasyon yakalanmadi: {gecen_mut}"


# ------------------------------------------------------------------ testler: is akisi kabuk adimlari (gercek bash; O3)
def _bash():
    for b in (shutil.which("bash"), r"C:\Program Files\Git\bin\bash.exe"):
        if b and "system32" not in b.lower() and Path(b).exists():
            return b
    raise AssertionError("bash yok (is akisi kabuk testi bash ister)")


def _msys(p):
    """bash PATH icin yol: Windows (Git Bash) C:/x -> /c/x; Linux aynen."""
    s = Path(p).resolve().as_posix()
    return f"/{s[0].lower()}{s[2:]}" if os.name == "nt" and len(s) > 1 and s[1] == ":" else s


def _kapi_kos(script, **env):
    tmp = Path(tempfile.mkdtemp(prefix="u2kapi_"))
    ge = tmp / "github_env"
    ge.write_text("")
    e = {"PATH": os.environ.get("PATH", ""), "GITHUB_ENV": str(ge), "IS": "ilan", "M": "", "SPEC": "", "LID": "", "ONAY": "", "SK": "", "KD": "", "REF": "refs/heads/main"}
    if os.name == "nt":
        e.update({k: os.environ[k] for k in ("SYSTEMROOT", "TEMP", "TMP") if k in os.environ})
    e.update(env)
    r = subprocess.run([_bash(), "-e", "-c", script], env=e, capture_output=True, text=True, timeout=60)
    return r.returncode, ge.read_text(), r.stdout + r.stderr


def test_workflow_girdi_kapisi_gercek_bash_o3():
    A, _ = _job_adimlari(_yml(), "ilan")
    k = A["Onay ve girdi kapisi (checkout oncesi)"]
    ok = "OFIS/U2_PILOT_20261218/g1/SPEC.json"
    rc, ge, out = _kapi_kos(k, M="kuru", SPEC=ok)
    assert rc == 0 and ge == "SPEC_KLASOR=OFIS/U2_PILOT_20261218/g1\nSPEC_AD=SPEC.json\n", (rc, ge, out)
    rc, ge, out = _kapi_kos(k, M="taslak", ONAY="taslak", SPEC="ASTROLOVE/U2/a/b/SPEC.json", LID="7100000001")
    assert rc == 0 and "SPEC_KLASOR=ASTROLOVE/U2/a/b\n" in ge, (rc, ge, out)
    yay = dict(IS="yayin", M="yayin", SPEC=ok, LID="7100000001", ONAY="yayin:7100000001", SK="KARARLAR_20261218_7",
               KD="AstroLove_Kayit/AstroLove_KARARLAR_20261218_2.md")
    rc, ge, out = _kapi_kos(k, **yay)
    assert rc == 0 and "KARAR_YOL=AstroLove_Kayit/AstroLove_KARARLAR_20261218_2.md\n" in ge, (rc, ge, out)
    enj = "\nBASH_ENV=/tmp/kotu.sh"
    fail = [
        ("SPEC satir sonu (BASH_ENV enjeksiyonu)", dict(M="kuru", SPEC=ok + enj)),
        ("SPEC CR", dict(M="kuru", SPEC=ok + "\rX")),
        ("ONAY satir sonu", dict(M="taslak", SPEC=ok, ONAY="taslak" + enj)),
        ("LID satir sonu", dict(M="kuru", SPEC=ok, LID="7100000001" + enj)),
        ("KD satir sonu", dict(yay, KD=yay["KD"] + enj)),
        ("SK satir sonu", dict(yay, SK=yay["SK"] + enj)),
        ("ASTROLOVE/TEMP/x.json", dict(M="kuru", SPEC="ASTROLOVE/TEMP/x.json")),
        ("TEMP alt klasor", dict(M="kuru", SPEC="ASTROLOVE/TEMP/a/b/SPEC.json")),
        ("Temp kucuk harf", dict(M="kuru", SPEC="OFIS/u2/temp/SPEC.json")),
        ("OFIS/SPEC.json", dict(M="kuru", SPEC="OFIS/SPEC.json")),
        ("tek alt klasor", dict(M="kuru", SPEC="OFIS/U2/SPEC.json")),
        ("..", dict(M="kuru", SPEC="OFIS/U2/../ASTROLOVE/SPEC.json")),
        (".", dict(M="kuru", SPEC="OFIS/./U2/SPEC.json")),
        ("baska kok", dict(M="kuru", SPEC="Kisisel/a/b/SPEC.json")),
        ("json degil", dict(M="kuru", SPEC="OFIS/a/b/SPEC.txt")),
        ("bosluk", dict(M="kuru", SPEC="OFIS/a b/c/SPEC.json")),
        ("ilan job'unda yayin", dict(yay, IS="ilan")),
        ("yayin job'unda taslak", dict(IS="yayin", M="taslak", ONAY="taslak", SPEC=ok)),
        ("kuru onayli", dict(M="kuru", SPEC=ok, ONAY="taslak")),
        ("taslakta kararlar", dict(M="taslak", SPEC=ok, ONAY="taslak", KD=yay["KD"])),
        ("yayin kayit serbest", dict(yay, SK="Serdar ok")),
        ("yayin kayit bos", dict(yay, SK="")),
        ("yayin kayit 5 hane", dict(yay, SK="KARARLAR_20261218_12345")),
        ("yayin onay farkli ilan", dict(yay, ONAY="yayin:7100000002")),
        ("yayin kararlar yok", dict(yay, KD="")),
        ("yayin kararlar tarih farkli", dict(yay, KD="AstroLove_Kayit/AstroLove_KARARLAR_20261217_2.md")),
        ("yayin kararlar baska dosya", dict(yay, KD="AstroLove_Kayit/NOTLAR_20261218.md")),
        ("yayin kararlar ..", dict(yay, KD="../AstroLove_KARARLAR_20261218_2.md")),
        ("yayin kararlar SPEC klasorunde", dict(yay, KD="OFIS/U2_PILOT_20261218/g1/AstroLove_KARARLAR_20261218_x.md")),
        ("yayin kararlar kokte", dict(yay, KD="AstroLove_KARARLAR_20261218_2.md")),
        ("yayin kararlar alt klasor", dict(yay, KD="AstroLove_Kayit/x/AstroLove_KARARLAR_20261218_2.md")),
        ("yayin kararlar benzer klasor", dict(yay, KD="X_AstroLove_Kayit/AstroLove_KARARLAR_20261218_2.md")),
        ("mod bos", dict(M="", SPEC=ok)),
        ("yayin main disi ref (I4)", dict(yay, REF="refs/heads/eski-dal")),
        ("yayin ref bos (I4)", dict(yay, REF="")),
        ("yayin etiket ref (I4)", dict(yay, REF="refs/tags/main")),
    ]
    kotu = []
    for ad, env in fail:
        rc, ge, out = _kapi_kos(k, **env)
        if rc == 0 or ge != "" or "BASH_ENV" in ge:
            kotu.append((ad, rc, ge))
    assert not kotu, kotu
    # bilinen FAIL ornegi: eski grep kapisi (satir bazli) ayni enjeksiyonu GECIRIYORDU (bu test eski kapida FAIL verirdi)
    eski = ("set -euo pipefail\nprintf '%s' \"$SPEC\" | grep -Eq '^(ASTROLOVE|OFIS)/[A-Za-z0-9_./-]+\\.json$' && "
            "! printf '%s' \"$SPEC\" | grep -q '\\.\\.' || exit 1\necho \"SPEC_KLASOR=${SPEC%/*}\" >> \"$GITHUB_ENV\"\n")
    rc, ge, out = _kapi_kos(eski, SPEC=ok + enj)
    assert rc == 0 and "\nBASH_ENV=/tmp" in ge, (rc, ge, out)     # eski kapi: GITHUB_ENV'e ayri BASH_ENV satiri yazildi


def test_workflow_kararlar_ve_onay_kontrol_adimi_sahte_rclone():
    """yayin job'u: KARARLAR indirme (sahte rclone) + kilit oncesi onay kontrolu (gercek betik, ag yok, token yok)."""
    yol, S, kok = spec_kur("digital")
    lid = "7100000001"
    T = _tarih()
    (kok / U.IZ_AD).write_text(json.dumps({"listing_id": int(lid)}), encoding="utf-8")
    A, _ = _job_adimlari(_yml(), "yayin")
    tmp = Path(tempfile.mkdtemp(prefix="u2wf_"))
    (tmp / "bin").mkdir()
    drive = tmp / "drive"
    (drive / "AstroLove_Kayit").mkdir(parents=True)
    rcl = tmp / "bin" / "rclone"
    rcl.write_text("#!/bin/bash\n[ \"$1\" = copyto ] || exit 9\ns=\"$SAHTE_DRIVE/${2#gdrive:}\"\n[ -f \"$s\" ] || exit 3\n"
                   "mkdir -p \"$(dirname \"$3\")\"; cp \"$s\" \"$3\"\n", newline="\n")
    rcl.chmod(0o755)
    c = tmp / "c"
    shutil.copytree(kok, c / "_girdi")
    py = Path(sys.executable).as_posix()
    betik = (KOK / "scripts" / "etsy" / "u2_ilan_yazici.py").as_posix()

    def kos(ad, kd_icerik, **env):
        if (c / "_karar").exists():
            shutil.rmtree(c / "_karar")
        kf = drive / "AstroLove_Kayit" / f"AstroLove_KARARLAR_{T}_2.md"
        if kd_icerik is None:
            kf.unlink(missing_ok=True)
        else:
            kf.write_text(kd_icerik, encoding="utf-8")
        e = dict(os.environ)
        e.update({"SAHTE_DRIVE": drive.as_posix(), "KARAR_YOL": f"AstroLove_Kayit/AstroLove_KARARLAR_{T}_2.md", "SPEC_AD": "SPEC.json",
                  "U2_ILAN_ONAY": f"yayin:{lid}", "U2_SERDAR_ONAY_KAYDI": f"KARARLAR_{T}_7", "M": "yayin", "LID": lid})
        e.update(env)
        for k_ in (U.KARAR_DOSYA, U.KARAR_YOL):
            e.pop(k_, None)
        s = f'export PATH="{_msys(tmp / "bin")}:$PATH"\n' + A["KARARLAR kaydi indir (Serdar onayi, Etsy disi, KILITTEN ONCE)"] + "\n" + \
            A[ad].replace("python3 scripts/etsy/u2_ilan_yazici.py", f'"{py}" "{betik}"')
        return subprocess.run([_bash(), "-e", "-c", s], cwd=c, env=e, capture_output=True, text=True, timeout=120)
    ad = "Onay ve SPEC kontrolu (token / Etsy yok, KILITTEN ONCE)"
    r = kos(ad, f"KARARLAR_{T}_7 Serdar: yayinla. SERDAR_ONAY yayin:{lid}\n")
    assert r.returncode == 0 and "onay kontrolu PASS (yayin)" in r.stdout, r.stdout[-500:] + r.stderr[-800:]
    r = kos(ad, f"KARARLAR_{T}_7 Serdar: taslak kalsin. SERDAR_ONAY yayin:{lid} YAPILMAYACAK\n")
    assert r.returncode != 0 and "Serdar onayi yok" in r.stdout + r.stderr, r.stdout[-300:] + r.stderr[-300:]
    r = kos(ad, None)
    assert r.returncode != 0 and not (c / "_karar" / "KARARLAR.txt").exists(), r.stdout[-300:]
    r = kos(ad, "")
    assert r.returncode != 0 and "bos" in r.stdout + r.stderr, r.stdout[-300:]
    r = kos(ad, f"KARARLAR_{T}_7 SERDAR_ONAY yayin:{lid}\n", KARAR_YOL="")
    assert r.returncode != 0 and "kararlar_dosyasi yok" in r.stdout + r.stderr, r.stdout[-300:]



# ------------------------------------------------------------------ testler: environment korumasi (#192 tur 2 Y2)
def _env_js(kurallar, ad="serdar-yayin", bypass=False, dal=None):
    return json.dumps({"id": 1, "name": ad, "protection_rules": kurallar, "can_admins_bypass": bypass,
                       "deployment_branch_policy": dal if dal is not None else {"protected_branches": False,
                                                                                 "custom_branch_policies": True}})


def _pol_js(*adlar, tip="branch"):
    return json.dumps({"total_count": len(adlar),
                       "branch_policies": [{"id": i, "name": a, "type": tip} for i, a in enumerate(adlar)]})


RR_SERDAR = [{"id": 2, "type": "required_reviewers", "prevent_self_review": False,
              "reviewers": [{"type": "User", "reviewer": {"login": "caliserdar-maker", "id": 9}}]}]
POL_MAIN = _pol_js("main")


def test_env_koruma_birim():
    """I4: Serdar tek onaylayici + can_admins_bypass False + dal politikasi yalniz main (bilinen PASS + bilinen FAIL)."""
    import u2_env_koruma as EK
    assert EK.dogrula(_env_js(RR_SERDAR), "caliserdar-maker", POL_MAIN)[0]
    assert EK.dogrula(_env_js([{"type": "wait_timer", "wait_timer": 5}] + RR_SERDAR), "Caliserdar-Maker", POL_MAIN)[0]
    rr_iki = [{"type": "required_reviewers", "reviewers": RR_SERDAR[0]["reviewers"] + [
        {"type": "User", "reviewer": {"login": "baskasi"}}]}]
    yok_bypass = json.loads(_env_js(RR_SERDAR))
    del yok_bypass["can_admins_bypass"]
    yok_dal = json.loads(_env_js(RR_SERDAR))
    del yok_dal["deployment_branch_policy"]
    fail = [("kural yok", _env_js([])), ("yalniz bekleme", _env_js([{"type": "wait_timer", "wait_timer": 5}])),
            ("baska kullanici", _env_js([{"type": "required_reviewers",
                                          "reviewers": [{"type": "User", "reviewer": {"login": "baskasi"}}]}])),
            ("takim", _env_js([{"type": "required_reviewers",
                                "reviewers": [{"type": "Team", "reviewer": {"login": "caliserdar-maker", "slug": "x"}}]}])),
            ("onaylayici bos", _env_js([{"type": "required_reviewers", "reviewers": []}])),
            ("Serdar + baskasi", _env_js(rr_iki)),
            ("admin atlatmasi acik", _env_js(RR_SERDAR, bypass=True)),
            ("admin atlatmasi null", _env_js(RR_SERDAR, bypass=None)),
            ("admin atlatmasi alani yok", json.dumps(yok_bypass)),
            ("dal politikasi alani yok", json.dumps(yok_dal)),
            ("dal politikasi null", json.dumps({**json.loads(_env_js(RR_SERDAR)), "deployment_branch_policy": None})),
            ("korumali dallar", _env_js(RR_SERDAR, dal={"protected_branches": True, "custom_branch_policies": False})),
            ("ikisi de acik", _env_js(RR_SERDAR, dal={"protected_branches": True, "custom_branch_policies": True})),
            ("baska environment", _env_js(RR_SERDAR, ad="sosyal-onay")), ("bozuk", "{x"), ("bos", ""), ("liste", "[]"),
            ("404 govdesi", json.dumps({"message": "Not Found"})),
            ("protection_rules yok", json.dumps({"name": "serdar-yayin"}))]
    kotu = [ad for ad, js in fail if EK.dogrula(js, "caliserdar-maker", POL_MAIN)[0]]
    assert not kotu, kotu
    pol_fail = [("politika verilmedi", None), ("bos", ""), ("bozuk", "{x"), ("baska dal", _pol_js("dev")),
                ("main + baska", _pol_js("main", "dev")), ("joker", _pol_js("*")), ("etiket main", _pol_js("main", tip="tag")),
                ("politika listesi bos", _pol_js()), ("404 govdesi", json.dumps({"message": "Not Found"})),
                ("liste", "[]")]
    kotu = [ad for ad, pj in pol_fail if EK.dogrula(_env_js(RR_SERDAR), "caliserdar-maker", pj)[0]]
    assert not kotu, kotu
    assert not EK.dogrula(_env_js(RR_SERDAR), "", POL_MAIN)[0]


def test_env_koruma_cli():
    """CLI: --politika dosyasi verilmezse ya da politika main disiysa cikis 1; dogru girdide 0."""
    exe = KOK / "scripts" / "etsy" / "u2_env_koruma.py"
    tmp = Path(tempfile.mkdtemp(prefix="u2envcli_"))
    iyi, kotu_pol = tmp / "iyi.json", tmp / "kotu.json"
    iyi.write_text(POL_MAIN, encoding="utf-8")
    kotu_pol.write_text(_pol_js("dev"), encoding="utf-8")
    for ad, arg, bek in (("dogru", ["--politika", str(iyi)], 0), ("politika yok", [], 1),
                         ("politika baska dal", ["--politika", str(kotu_pol)], 1),
                         ("politika dosyasi yok", ["--politika", str(tmp / "yok.json")], 1)):
        r = subprocess.run([sys.executable, str(exe), "--sahip", "caliserdar-maker"] + arg, input=_env_js(RR_SERDAR),
                           capture_output=True, text=True, timeout=60)
        assert (r.returncode == 0) == (bek == 0), (ad, r.returncode, r.stdout[-300:], r.stderr[-300:])


def test_env_koruma_adimi_sahte_gh_curl():
    """Y2 kabuk adimi gercek bash + sahte gh / curl (ag yok): gh okur -> karar; gh okuyamazsa kimliksiz curl; ikisi de okuyamazsa FAIL.
    I4: environment ve dal politikasi listesi ayri okunur (once gh, olmazsa curl); politika okunamazsa ya da main disiysa FAIL."""
    A, _ = _job_adimlari(_yml(), "yayin")
    adim = A[ENV_ADIM].replace("python3 scripts/etsy/u2_env_koruma.py",
                               f'"{Path(sys.executable).as_posix()}" "{(KOK / "scripts" / "etsy" / "u2_env_koruma.py").as_posix()}"')
    E, P = _env_js(RR_SERDAR), POL_MAIN
    kotu = []
    for ad, gh, curl, bek in (
            ("gh okur, korumali", (E, P), (None, None), 0),
            ("gh okuyamaz, curl korumali", (None, None), (E, P), 0),
            ("ikisi de okuyamaz", (None, None), (None, None), 1),
            ("gh korumasiz", (_env_js([]), P), (E, P), 1),          # gh okuduysa onun yaniti karar verir (curl'e gecmez)
            ("curl korumasiz", (None, None), (_env_js([]), P), 1),
            ("baska onaylayici", (_env_js([{"type": "required_reviewers",
                                            "reviewers": [{"type": "User", "reviewer": {"login": "x"}}]}]), P), (None, None), 1),
            ("gh bos cikti", ("", ""), (None, None), 1),
            ("gh bozuk JSON", ("{bozuk", P), (None, None), 1),
            ("admin atlatmasi acik", (_env_js(RR_SERDAR, bypass=True), P), (None, None), 1),
            ("dal politikasi baska dal", (E, _pol_js("dev")), (None, None), 1),
            ("dal politikasi main + baska", (E, _pol_js("main", "dev")), (None, None), 1),
            ("dal politikasi okunamaz", (E, None), (None, None), 1),
            ("politika gh'de okunamaz, curl okur", (E, None), (None, P), 0),
            ("politika gh'de okunamaz, curl baska dal", (E, None), (None, _pol_js("dev")), 1)):
        tmp = Path(tempfile.mkdtemp(prefix="u2env_"))
        (tmp / "bin").mkdir()
        for arac, (ej, pj) in (("gh", gh), ("curl", curl)):
            for tur, js in (("pol", pj), ("env", ej)):
                if js is not None:
                    (tmp / f"{arac}_{tur}.json").write_text(js, encoding="utf-8")

            def _ver(tur, js, arac=arac):
                if js is None:
                    return f'echo "sahte {arac}: 404" >&2; exit 1'
                return f'cat "{_msys(tmp)}/{arac}_{tur}.json"; exit 0'
            govde = (f'echo "$@" >> "{_msys(tmp)}/{arac}.iz"\n'
                     f'case "$*" in *deployment-branch-policies*) {_ver("pol", pj)};; esac\n{_ver("env", ej)}\n')
            p = tmp / "bin" / arac
            p.write_text("#!/bin/bash\n" + govde, encoding="utf-8", newline="\n")
            p.chmod(0o755)
        s = f'export PATH="{_msys(tmp / "bin")}:$PATH"\n' + adim
        e = dict(os.environ)
        e.update({"GH_TOKEN": "sahte", "REPO": "caliserdar-maker/astrolove-ops", "SAHIP": "caliserdar-maker"})
        r = subprocess.run([_bash(), "-e", "-c", s], env=e, capture_output=True, text=True, timeout=60)
        gh_iz = (tmp / "gh.iz").read_text() if (tmp / "gh.iz").exists() else ""
        if (r.returncode == 0) != (bek == 0) or "repos/caliserdar-maker/astrolove-ops/environments/serdar-yayin" not in gh_iz:
            kotu.append((ad, r.returncode, gh_iz, r.stdout[-200:], r.stderr[-200:]))
        if gh[0] is None and "https://api.github.com/repos/caliserdar-maker/astrolove-ops/environments/serdar-yayin" not in \
                ((tmp / "curl.iz").read_text() if (tmp / "curl.iz").exists() else ""):
            kotu.append((ad, "curl cagrilmadi"))
    assert not kotu, kotu
    for ad, env in (("repo bos", {"REPO": ""}), ("repo enjeksiyon", {"REPO": "a/b\nX=1"}), ("sahip bos", {"SAHIP": ""})):
        e = dict(os.environ)
        e.update({"GH_TOKEN": "sahte", "REPO": "caliserdar-maker/astrolove-ops", "SAHIP": "caliserdar-maker"})
        e.update(env)
        r = subprocess.run([_bash(), "-e", "-c", 'gh() { echo GH; exit 0; }\ncurl() { exit 0; }\n' + adim], env=e, capture_output=True,
                           text=True, timeout=60)
        assert r.returncode != 0, ad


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
