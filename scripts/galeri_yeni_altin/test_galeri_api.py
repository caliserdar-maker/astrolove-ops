#!/usr/bin/env python3
"""galeri_api.py yerel testi. AG KAPALI (bastan: socket / urllib / denetim kancasi; denenen her ag cagrisi kaydedilir ve test FAIL
olur). Etsy, CDN, Drive (rclone) taklit: Sahte Etsy (bellekte galeri, renk baglari, video, silinen gorsel deposu), sahte CDN (yuklenen
dosya JPEG q85 yeniden kodlanir), sentetik 3000x2250 JPEG kartlar (sentetik ilanlar 9200000001..).
Sahte Etsy davranis ayarlari (depo olcumleri): yukleme rank'i ekleme (kaydirir) | esit (6 Kas: kaydirmaz); rank POST'u tasi |
literal; silme sikistirir | sikistirmaz (28 / 30 Eyl); rank yazimi renk baglarini siler (19 Eyl, VARSAYILAN acik); yukleme baglari
dusurur (bag_dus); bagli gorsel silme: VARSAYILAN serbest, bag duser (API kaniti cl_galeri_degistir.py:171, GOREV 0024; inceleme Y1),
varyant ret (Chrome paneli KARARLAR_20261204_206); kalan kota ilk istekten once bilinmez (etsy_common); url_fullxfull gecikmeli;
silme 5xx sonra 404 (islenmis); silme sonrasi rank kaymasi (8 Kas). DUR senaryolarinda ilanin son hali de denetlenir (tutarli).
Bilinen PASS: 7 kartli, 3 kartli (W03 + W10 + W11), 2 kartli (W10 + W11) ilan; onceki asama BITTI kaydi; Etsy davranis varyantlari (esit / literal / sikistirmaz / bag_dus).
Bilinen FAIL (yazim yok ya da geri alindi): canli 29 Kas yedeginden farkli, state draft, kart seti kurala uymuyor, yedek yok,
dosya sha256 plandan farkli, canli != plan, yukleme hatasi, icerik yanlis kart / bozuk (MSE) / ayirt etmiyor, renk bagi POST'u
uygulanmiyor, silme reddi, sira oturmuyor, video degisti, kota (KALAN), ust uste 3 HATA -> DUR, geri alma tutmuyor -> DUR,
ESKI ICERIK kapisi (kuru + yazim oncesi; eski gorsel kendi kartina en yakin degil / kendi MSE > 60 / oran ya da pay yetersiz -> HATA,
yazimda kosu DUR), ZATEN yalniz BITTI kaydiyla birebir (Chrome ile biten ilan HATA), YARIM (kesinti) kaydi ve kapisi, sha256 / boyut
kapisi, ileri tamamlama bag dogrulanmadan eski silmez, sira_kur kapak korumasi, yerel kartlar ayni HATA; arg: onaysiz yazim DUR, plan_damga bozuk DUR, --tek listede degil DUR;
main --kuru salt_okur (yazma cagrisi DUR). Mutasyon: her kural kaynaktan bozulur, test takimi FAIL vermeli (MUTASYONLAR).
Kullanim: python3 scripts/galeri_yeni_altin/test_galeri_api.py -> SONUC n/n PASS (cikis 1 = FAIL)."""
import contextlib
import copy
import csv
import hashlib
import importlib.util
import io
import json
import os
import shutil
import atexit
import socket
import sys
import tempfile
import urllib.request
from pathlib import Path

AG_DENEME = []


def _ag_yok(*a, **k):
    AG_DENEME.append(repr(a)[:80])
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok
urllib.request.urlopen = _ag_yok


def _kanca(olay, arg):
    if olay in ("socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.sendto"):
        if olay == "socket.connect" and getattr(arg[0], "family", None) == getattr(socket, "AF_UNIX", -1):
            return
        AG_DENEME.append(olay)
        raise AssertionError("gercek ag acilmaya calisildi: " + olay)


sys.addaudithook(_kanca)

from PIL import Image, ImageDraw  # noqa: E402

KOK = Path(__file__).resolve().parents[2]
KAYNAK_PY = KOK / "scripts" / "galeri_yeni_altin" / "galeri_api.py"
SONUC = []
SHOP = "1"
RENK = {"Midnight Blue": 56285446057, "Deep Black": 107492567559, "Pure White": 99752513244, "Warm Parchment": 779855760003,
        "Champagne Ivory": 109288501689}
RENK_KART = {"W07_MB": "Midnight Blue", "W08_DB": "Deep Black", "W09_PW": "Pure White", "W10_WP": "Warm Parchment", "W11_CI": "Champagne Ivory"}
TUM = ("W01_KAPAK", "W02_TWO", "W03_KISISEL", "W04_FORMAT", "W05_STEP", "W06_GENEL", "W07_MB", "W08_DB", "W09_PW", "W10_WP", "W11_CI")
ILAN = [("9200000001", "ARIES_LEO"), ("9200000002", "CANCER_VIRGO"), ("9200000003", "AQUARIUS_SAGITTARIUS"),
        ("9200000004", "SAGITTARIUS_SAGITTARIUS"), ("9200000005", "LEO_LIBRA"), ("9200000006", "GEMINI_PISCES")]


def k(ad, ok, ayr=""):
    SONUC.append(bool(ok)); print(("PASS " if ok else "FAIL ") + ad + ("" if ok else f"  [{str(ayr)[:400]}]"), flush=True)


# ---------------------------------------------------------------- sentetik gorseller
_JPG = {}


def jpg(cift, kart, surum):
    """surum 'eski' | 'yeni': ayni kart, altin tonu farkli (eski ~ yeni MSE ~15-20; gercek olcum 5 Ara VIRGO_VIRGO + LEO_LEO: 4-27);
    kartlar arasi belirgin fark."""
    key = (cift, kart, surum)
    if key not in _JPG:
        h = hashlib.sha256(f"{cift}|{kart}".encode()).digest()
        im = Image.new("RGB", (3000, 2250), (h[0], h[1], h[2]))
        d = ImageDraw.Draw(im)
        for i in range(6):
            x = (h[3 + i] * 11) % 2600
            d.rectangle([x, 150 + i * 330, x + 380, 400 + i * 330], fill=(h[9 + i], h[15 + i], h[21 % 32]))
        d.rectangle([300, 900, 2700, 1350], fill=(190, 146, 66) if surum == "yeni" else (180, 136, 56))   # altin bant
        b = io.BytesIO(); im.save(b, "JPEG", quality=92); _JPG[key] = b.getvalue()
    return _JPG[key]


_KOD = {}


def yeniden_kodla(b, q=85):
    key = (hashlib.sha256(b).digest(), q)
    if key not in _KOD:
        o = io.BytesIO(); Image.open(io.BytesIO(b)).convert("RGB").save(o, "JPEG", quality=q); _KOD[key] = o.getvalue()
    return _KOD[key]


def karisim(a, b, w):
    A = Image.open(io.BytesIO(a)).convert("RGB"); B = Image.open(io.BytesIO(b)).convert("RGB")
    o = io.BytesIO(); Image.blend(A, B, w).save(o, "JPEG", quality=90); return o.getvalue()


def bozuk(b):
    """ayni kart, parlaklik kaymasi: hedef kart en iyi kalir ama MSE ~ 100-400 (> 20)"""
    im = Image.open(io.BytesIO(b)).convert("RGB").point(lambda v: min(255, v + 14))
    o = io.BytesIO(); im.save(o, "JPEG", quality=90); return o.getvalue()


# ---------------------------------------------------------------- sahte Etsy
class Sahte:
    """Etsy v3 alt kumesi (getListing, getListingImages, getListingVariationImages, getListingVideos, uploadListingImage (image |
    listing_image_id + rank + alt_text), updateVariationImages, deleteListingImage) + sahte CDN."""
    def __init__(self, kalan=5000):
        self.L, self.cdn, self.silinen, self.calls, self.remaining, self.yazimlar = {}, {}, {}, 0, kalan, []
        self._gizli = None            # remaining None iken gercek kalan (etsy_common: ilk yanittan once kalan bilinmez)
        self.sil_500 = set()          # silme sunucuda islenir ama 5xx; etsy_common tekrari 404 (ok404 -> None)
        self.url_gec = 0              # yeni gorselin url_fullxfull'u ilk N galeri okumasinda bos (asenkron isleme)
        self.cdn_hata = 0             # her url icin ilk N CDN indirmesi hata
        self.rank_kayik = False       # silmeden sonra rank'lar +1 kayik okunur (8 Kas: rank 2'den baslar), rank POST'u duzeltir
        self.state_degis = False      # silmede ilan state draft olur (beklenmeyen)
        self.dis_sil = 0              # N. variation-images POST'undan sonra eski W06 disaridan silinir (esezamanli degisiklik)
        self.dis_ekle = 0             # N. variation-images POST'undan sonra galeriye disaridan bir gorsel eklenir
        self.kota_dus_sil = None      # ilk silmede kalan bu degere duser
        self.kota_dus_yukle = None    # (n, kalan): n. yuklemede kalan bu degere duser
        self.video_degis_yukle = False   # ilk yuklemede video degisir (geri alma dogrulamasi yakalamali)
        self.sil_red_bir = set()      # bu kimliklerin ILK silmesi reddedilir (gecici ret), sonraki denemeler gecer
        self.kota_dus_sira = None     # (n, kalan): n. rank POST'unda kalan bu degere duser
        self._sira_n = 0
        self._yukle_n = 0
        self.sira_postlari = []; self._url_bek = {}; self._cdn_say = {}; self._kayik = False
        self._id, self._seq = 9_000_000_000, 0
        self.yukleme = "ekleme"; self.sira = "tasi"; self.sikistir = True; self.bag_sil_sira = True; self.bag_dus = False
        self.bagli_sil_red = False   # depo kaniti: API bagli gorseli siler, bag duser (cl_galeri_degistir.py:171, GOREV 0024)
        self.yukle_hata = set(); self.cdn_ayar = {}; self.bag_post_yok = False; self.sil_red = set(); self.sira_yok = False
        self.video_degis = False; self.geri_bozuk = False; self.sira_yok_geri = False
        self.yukleme_bas = False      # yukleme rank'i yok sayilir, gorsel rank 1'e girer (beklenmeyen Etsy davranisi)
        self.bag_sira_boz = 0         # N. variation-images POST'u rank 4 ve 5'i yer degistirir (beklenmeyen)
        self.geri_sessiz = False      # silinen gorseli yeniden baglama 200 doner ama gorsel geri gelmez
        self.bag_alt_sil = 0          # N. variation-images POST'u tum alt metinleri siler (beklenmeyen)
        self.bag_post_yok_sonra = 0   # N'inci POST'tan sonraki variation-images POST'lari 200 doner ama uygulanmaz
        self._bag_post = 0
        self.bag_eskiye_sil = None    # (n, renk): n. basarili silmeden sonra o rengin bagi ilk (eski) gorseline doner (beklenmeyen)
        self.kesinti_sil = 0          # n. DELETE cagrisinda KeyboardInterrupt (is akisi iptali / SIGINT)
        self.kesinti_get = 0          # n. GET cagrisinda KeyboardInterrupt
        self.kesinti_yukle = 0        # n. gorsel yuklemesi Etsy'de olusur, yanit gelmeden KeyboardInterrupt
        self._sil_n = self._sil_ok = self._get_n = 0
        self._var0 = {}

    def _call(self, *a, **k):   # salt_okur sarar
        raise AssertionError("sahte _call kullanilmaz")

    def kota_kapisi(self, ne="is"):
        if self.remaining is not None and self.remaining < 10:
            raise SystemExit(f"DUR: kota esigi: kalan {self.remaining} < 10 ({ne} baslamadi)")

    def _say(self):
        self.calls += 1
        if self.remaining is None:
            if self._gizli is not None:   # istek kalan bilinmeden gider; yanitla ogrenilir
                self.remaining, self._gizli = self._gizli - 1, None
            return
        if self.remaining is not None:
            if self.remaining < 10:
                raise SystemExit(f"DUR: kota sert tabani: kalan {self.remaining} < 10")
            self.remaining -= 1

    def ilan_ekle(self, lid, cift, state="active"):
        im = []
        for r, kart in enumerate(TUM, 1):
            iid = self._yeni_id(); self.cdn[f"cdn://{iid}"] = yeniden_kodla(jpg(cift, kart, "eski"))
            im.append(dict(id=iid, rank=r, alt=f"alt {cift} {kart}" if r != 1 else "", seq=self._sira()))
        var = [dict(property_id=200, value_id=RENK[RENK_KART[kk]], value=RENK_KART[kk], image_id=im[TUM.index(kk)]["id"]) for kk in RENK_KART]
        self.L[lid] = dict(state=state, images=im, var=var, video=[857000000 + int(lid) % 1000])
        self._var0[lid] = copy.deepcopy(var)

    def _yeni_id(self):
        self._id += 1; return self._id

    def _sira(self):
        self._seq += 1; return self._seq

    def _sirala(self, lid):
        self.L[lid]["images"].sort(key=lambda x: (x["rank"], x["seq"]))

    def _numarala(self, lid):
        self._sirala(lid)
        for i, x in enumerate(self.L[lid]["images"], 1):
            x["rank"] = i

    def _yerlestir(self, lid, x, r):
        """rank r'ye: ekleme/tasi = araya girer, digerleri kayar; esit/literal = rank aynen (cift rank olabilir)"""
        ims = self.L[lid]["images"]
        if (self.yukleme if x.get("_yeni") else self.sira) in ("ekleme", "tasi"):
            self._sirala(lid)
            ims.remove(x) if x in ims else None
            ims.insert(max(0, min(r - 1, len(ims))), x)
            for i, y in enumerate(ims, 1):
                y["rank"] = i
        else:
            x["rank"] = r; x["seq"] = self._sira()
            if x not in ims:
                ims.append(x)
            self._sirala(lid)
        x.pop("_yeni", None)

    @staticmethod
    def _lid(path):
        p = path.strip("/").split("/")
        return p[p.index("listings") + 1]

    def get(self, path, ok404=False, **_):
        self._get_n += 1
        if self.kesinti_get and self._get_n == self.kesinti_get:
            raise KeyboardInterrupt
        self._say()
        lid = self._lid(path); L = self.L.get(lid)
        if L is None:
            if ok404:
                return None
            raise SystemExit(f"DUR: Etsy GET {path} -> 404")
        if path.endswith("/images"):
            r = []
            for x in L["images"]:
                u = f"cdn://{x['id']}"
                if self._url_bek.get(x["id"]):
                    self._url_bek[x["id"]] -= 1; u = None
                r.append(dict(listing_image_id=x["id"], rank=x["rank"] + (1 if self._kayik else 0), alt_text=x["alt"], url_fullxfull=u))
            return {"results": r}
        if path.endswith("/variation-images"):
            return {"results": copy.deepcopy(L["var"])}
        if path.endswith("/videos"):
            return {"results": [dict(video_id=v) for v in L["video"]]}
        return dict(listing_id=int(lid), state=L["state"])

    def post_file(self, path, files, data=None, tekrar=3):
        self._say(); lid = self._lid(path); L = self.L[lid]; data = data or {}
        self.yazimlar.append(("POST_FILE", path, sorted(files)))
        if "image" in files:
            ad, fh, _ = files["image"]; b = fh.read()
            if ad in self.yukle_hata:
                raise SystemExit(f"DUR: Etsy POST {path} -> 500")
            iid = self._yeni_id()
            self._yukle_n += 1
            if self.kota_dus_yukle and self._yukle_n == self.kota_dus_yukle[0]:
                self.remaining = self.kota_dus_yukle[1]; self.yazimlar.append(("KOTA_DUSTU",))
            if self.video_degis_yukle:
                L["video"] = [7]
            self.cdn[f"cdn://{iid}"] = self.cdn_ayar.get(ad, lambda b: yeniden_kodla(b))(b)
            x = dict(id=iid, rank=0, alt=data.get("alt_text") or "", seq=self._sira(), _yeni=True)
            if self.url_gec:
                self._url_bek[iid] = self.url_gec
            self._yerlestir(lid, x, 1 if self.yukleme_bas else int(data.get("rank") or len(L["images"]) + 1))
            if self.bag_dus:
                L["var"] = []
            if self.kesinti_yukle and self._yukle_n == self.kesinti_yukle:
                raise KeyboardInterrupt
            return dict(listing_image_id=iid)
        iid = int(files["listing_image_id"][1]); r = int(files["rank"][1]); alt = files.get("alt_text", (None, None))[1]
        self.sira_postlari.append((lid, iid, r)); self._kayik = False
        self._sira_n += 1
        if self.kota_dus_sira and self._sira_n == self.kota_dus_sira[0]:
            self.remaining = self.kota_dus_sira[1]; self.yazimlar.append(("KOTA_DUSTU",))
        x = next((y for y in L["images"] if y["id"] == iid), None)
        if x is None and (lid, iid) in self.silinen:
            if self.geri_bozuk:
                raise SystemExit(f"DUR: Etsy POST {path} -> 400")
            if self.geri_sessiz:
                return dict(listing_image_id=iid)
            x = self.silinen.pop((lid, iid)); x["_yeni"] = True; self._yerlestir(lid, x, r)
        elif x is None:
            raise SystemExit(f"DUR: Etsy POST {path} -> 404")
        elif not (self.sira_yok or (self.sira_yok_geri and getattr(self, "_geri", False))):
            self._yerlestir(lid, x, r)
        if alt is not None:
            x["alt"] = alt
        if self.bag_sil_sira:
            L["var"] = []
        return dict(listing_image_id=iid)

    def post_json(self, path, body):
        self._say(); lid = self._lid(path); L = self.L[lid]
        self.yazimlar.append(("POST_JSON", path))
        ids = {x["id"] for x in L["images"]}
        for v in body["variation_images"]:
            if v["image_id"] not in ids:
                raise SystemExit(f"DUR: Etsy POST {path} -> 400")
        if not self.bag_post_yok and not (self.bag_post_yok_sonra and self._bag_post >= self.bag_post_yok_sonra):
            ad = {v: n for n, v in RENK.items()}
            L["var"] = [dict(v, value=ad[v["value_id"]]) for v in body["variation_images"]]
        self._bag_post += 1
        if self.dis_ekle and self._bag_post == self.dis_ekle:
            iid = self._yeni_id(); self.cdn[f"cdn://{iid}"] = jpg("X_Y", "W02_TWO", "eski")
            L["images"].append(dict(id=iid, rank=len(L["images"]) + 1, alt="disaridan", seq=self._sira()))
        if self.dis_sil and self._bag_post == self.dis_sil:
            x = next(y for y in L["images"] if y["rank"] == 6); L["images"].remove(x); self.silinen[(lid, x["id"])] = x; self._numarala(lid)
        if self.bag_alt_sil and self._bag_post == self.bag_alt_sil:
            for x in L["images"]:
                x["alt"] = ""
        if self.bag_sira_boz and self._bag_post == self.bag_sira_boz:
            self._sirala(lid); a_, b_ = L["images"][3], L["images"][4]; a_["rank"], b_["rank"] = b_["rank"], a_["rank"]; self._sirala(lid)
        return {"results": L["var"]}

    def delete(self, path, ok404=False):
        self._sil_n += 1
        if self.kesinti_sil and self._sil_n == self.kesinti_sil:
            raise KeyboardInterrupt
        self._say(); lid = self._lid(path); L = self.L[lid]
        self.yazimlar.append(("DELETE", path))
        iid = int(path.rstrip("/").split("/")[-1])
        x = next((y for y in L["images"] if y["id"] == iid), None)
        if x is None:
            if ok404:
                return None
            raise SystemExit(f"DUR: Etsy DELETE {path} -> 404")
        if self.kota_dus_sil is not None:
            self.remaining, self.kota_dus_sil = self.kota_dus_sil, None
            self.yazimlar.append(("KOTA_DUSTU",))
        if iid in self.sil_red_bir:
            self.sil_red_bir.discard(iid); raise SystemExit(f"DUR: Etsy DELETE {path} -> 409")
        if iid in self.sil_red or (self.bagli_sil_red and any(v["image_id"] == iid for v in L["var"])):
            raise SystemExit(f"DUR: Etsy DELETE {path} -> 409")
        L["images"].remove(x); self.silinen[(lid, iid)] = x
        self._sil_ok += 1
        if self.bag_eskiye_sil and self._sil_ok == self.bag_eskiye_sil[0]:
            v0 = next(v for v in self._var0[lid] if v["value"] == self.bag_eskiye_sil[1])
            for v in L["var"]:
                if v["value"] == self.bag_eskiye_sil[1]:
                    v["image_id"] = v0["image_id"]
        self._kayik = self.rank_kayik
        if self.state_degis:
            L["state"] = "draft"
        L["var"] = [v for v in L["var"] if v["image_id"] != iid]
        if self.sikistir:
            self._numarala(lid)
        if self.video_degis:
            L["video"] = [1]
        if iid in self.sil_500 and not ok404:
            raise SystemExit(f"DUR: Etsy DELETE {path} -> 404")   # 1. deneme 500 (islendi), etsy_common tekrari 404
        return None

    def cdn_al(self, url):
        self._cdn_say[url] = self._cdn_say.get(url, 0) + 1
        if self._cdn_say[url] <= self.cdn_hata:
            raise OSError("sahte CDN 503")
        return self.cdn[url]

    def durum(self, lid):
        L = self.L[lid]
        return ([(x["rank"], x["id"], x["alt"]) for x in L["images"]],
                sorted((v["value"], v["image_id"]) for v in L["var"]), list(L["video"]), L["state"])


# ---------------------------------------------------------------- duzenek
def modul_yukle(kaynak=None, ad="galeri_api"):
    """galeri_api modulu (kaynak verilirse mutasyonlu metinden). Bekleme sureleri 0."""
    sys.path.insert(0, str(KOK / "scripts" / "etsy"))
    if kaynak is None:
        spec = importlib.util.spec_from_file_location(ad, KAYNAK_PY)
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    else:
        m = importlib.util.module_from_spec(importlib.util.spec_from_loader(ad, loader=None))
        m.__file__ = str(KAYNAK_PY)
        exec(compile(kaynak, str(KAYNAK_PY), "exec"), m.__dict__)
    m.G.OKUMA_BEKLE = 0; m.Y.BEKLE_429 = 0; m.CDN_BEKLE = 0
    m.G.time.sleep = lambda *_: None   # G.kararli varsayilan bekle=4 tanimda sabitlenir; test beklemez (time modulu ortak)
    asil = m.kucuk

    def kucuk_bellek(b):   # hiz: ayni bayt -> ayni dizi (kucuk kural degil, olcekleme; mutasyon disi)
        h = hashlib.sha256(b).digest()
        if h not in _KUCUK:
            _KUCUK[h] = asil(b)
        return _KUCUK[h]
    m.kucuk = kucuk_bellek
    return m


_KUCUK = {}
_DIZIN = []
atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True) for d in _DIZIN])


class Duzen:
    """gecici dizin: kaynak CSV, Drive dosyalari, 29 Kas yedegi; sahte Etsy + CDN."""
    def __init__(self, M, ilanlar=ILAN, kalan=5000):
        self.M, self.d = M, Path(tempfile.mkdtemp(prefix="gapi_"))
        _DIZIN.append(self.d)   # disk: her senaryo ~10-30 MB; yalniz son 3 duzenek tutulur, gerisi hemen silinir (mutasyon kosusu binlerce)
        while len(_DIZIN) > 3:
            shutil.rmtree(_DIZIN.pop(0), ignore_errors=True)
        self.api = Sahte(kalan)
        self.ilanlar = list(ilanlar)
        self.dosya, self.yedek, self.out, self.durum = self.d / "dosya", self.d / "yedek", self.d / "out", self.d / "durum"
        rows = []
        for lid, c in self.ilanlar:
            self.api.ilan_ekle(lid, c)
            for kart in M.ISTISNA.get(c, M.SET7):
                yol = f"OFIS/GALERI_YENI_ALTIN/{c}/46243503818_1/yeni/{c}_{kart}_YENI_TUM_ALTIN.jpg"
                p = self.dosya / yol; p.parent.mkdir(parents=True, exist_ok=True); b = jpg(c, kart, "yeni"); p.write_bytes(b)
                rows.append(dict(cift=c, ilan_no=lid, kart=kart, rank=M.KART_RANK[kart], drive_yol=yol,
                                 sha256=hashlib.sha256(b).hexdigest(), drive_id=("1" + hashlib.sha256(yol.encode()).hexdigest())[:33],
                                 boyut_bayt=str(len(b)), kaynak="test"))
            self.yedek_yaz(lid, c)
        self.kaynak = self.d / "kaynak.csv"
        with open(self.kaynak, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        self.api.cdn_indir = None
        M.CDN = self.api.cdn_al

    def yedek_yaz(self, lid, c):
        L = self.api.L[lid]; p = self.yedek / f"{lid}_{c}"; p.mkdir(parents=True, exist_ok=True)
        (p / "GALERI.json").write_text(json.dumps(dict(gorseller=[dict(rank=x["rank"], listing_image_id=x["id"], alt_text=x["alt"])
                                                                  for x in L["images"]], baglar=copy.deepcopy(L["var"]),
                                                       videolar=[dict(video_id=v) for v in L["video"]])))

    def arg(self, ek):
        return self.M.arg(["--kaynak", str(self.kaynak), "--yedek-dir", str(self.yedek), "--dosya-dir", str(self.dosya),
                           "--out", str(self.out), "--durum-dir", str(self.durum)] + ek)

    def esitle(self):
        """is akisi: always adimi <out>/BITTI ve YARIM'i Drive API/'ye yazar, sonraki kosu kilitten sonra indirir"""
        for d in ("BITTI", "YARIM"):
            if (self.out / d).is_dir():
                (self.durum / d).mkdir(parents=True, exist_ok=True)
                for f in (self.out / d).glob("*.json"):
                    shutil.copy2(f, self.durum / d / f.name)

    def kuru(self, ilanlar, ek=()):
        a = self.arg(["--ilanlar", ilanlar, "--kuru", "--kosu", "111"] + list(ek))
        rc = self.M.sonlandir(self.api, SHOP, a); self.esitle()
        R = json.loads((self.out / "RAPOR.json").read_text())
        if R.get("plan_damga") and not getattr(self, "damga", None):   # ilk kuru plani (yazim bunu kullanir)
            self.damga = R["plan_damga"]; (self.d / "PLAN.json").write_text((self.out / self.M.PLAN_AD).read_text())
        return rc, R

    def yaz(self, ilanlar, ek=(), damga=None):
        p = self.d / "PLAN.json"
        a = self.arg(["--ilanlar", ilanlar, "--confirm", "GALERI_API", "--plan", str(p), "--plan-damga", damga or self.damga,
                      "--kosu", "222"] + list(ek))
        rc = self.M.sonlandir(self.api, SHOP, a); self.esitle()
        return rc, json.loads((self.out / "RAPOR.json").read_text())


def tutarli(D, lid):
    """DUR sonrasi ilan tutarli mi: 5 renk bagi var ve her bagli gorsel galeride (hicbir renk gorselsiz kalmaz), en az 11 gorsel."""
    L = D.api.L[lid]; im = {x["id"] for x in L["images"]}
    s = []
    if sorted(v["value"] for v in L["var"]) != sorted(RENK):
        s.append(f"bag eksik: {sorted(v['value'] for v in L['var'])}")
    if any(v["image_id"] not in im for v in L["var"]):
        s.append("bagli gorsel galeride yok")
    if len(L["images"]) < 11:
        s.append(f"galeri {len(L['images'])} gorsel")
    return s


def sahte_pilot(D, lid):
    p = D.d / "PILOT_RAPOR.json"
    p.write_text(json.dumps(dict(mod="yazim", kosu="333", plan_damga=D.damga, ilanlar=[dict(ilan=lid, durum="PASS")])))
    return ["--pilot-rapor", str(p), "--pilot-onay", "333"]


def dur_of(R, lid):
    return next(s for s in R["ilanlar"] if s["ilan"] == lid)


def hedef_dogru(D, lid, c):
    """canli: rank 1..11, degisen rank'larda yeni kart icerigi (CDN), digerleri ONCE kimligi, baglar dogru rank'a, video ayni"""
    M = D.M; L = D.api.L[lid]; ims = L["images"]
    kartlar = M.ISTISNA.get(c, M.SET7)
    if [x["rank"] for x in ims] != list(range(1, 12)):
        return f"rank {[x['rank'] for x in ims]}"
    once = json.loads((D.out / "ilanlar" / f"{lid}_{c}" / "ONCE.json").read_text())
    oid = {r: i for r, i, _ in once["once"]}
    for x in ims:
        kart = TUM[x["rank"] - 1]
        if kart in kartlar:
            if x["id"] == oid[x["rank"]] or M.mse(M.kucuk(D.api.cdn[f"cdn://{x['id']}"]), M.kucuk(jpg(c, kart, "yeni"))) > 20:
                return f"rank {x['rank']} yeni kart degil"
        elif x["id"] != oid[x["rank"]]:
            return f"rank {x['rank']} degismemeliydi"
        if M.Y.alt_norm(x["alt"]) != M.Y.alt_norm(next(a for r, _, a in once["once"] if r == x["rank"])):
            return f"rank {x['rank']} alt metin degisti"
    rid = {x["rank"]: x["id"] for x in ims}
    for v in L["var"]:
        if v["image_id"] != rid[M.RENK_RANK[v["value"]]]:
            return f"bag {v['value']} yanlis"
    if len(L["var"]) != 5:
        return f"bag sayisi {len(L['var'])}"
    if L["video"] != once["video"]:
        return "video degisti"
    return ""


# ---------------------------------------------------------------- senaryolar
def senaryolar(M, rapor=True):
    """test takimi; mutasyon kosusunda da ayni fonksiyon (rapor=False: yalniz sonuc listesi)."""
    sonuc = []

    def kk(ad, ok, ayr=""):
        sonuc.append((ad, bool(ok)))
        if rapor:
            k(ad, ok, ayr)

    def tek_basari(lid, c, **ayar):
        D = Duzen(M, [(lid, c)])
        for x, v in ayar.items():
            setattr(D.api, x, v)
        rc0, R0 = D.kuru(lid)
        rc, R = D.yaz(lid)
        return D, rc0, R0, rc, R

    # --- bilinen PASS
    for lid, c in ILAN[:4]:
        D, rc0, R0, rc, R = tek_basari(lid, c)
        h = hedef_dogru(D, lid, c)
        kapak = D.api.L[lid]["images"][0]["id"]
        kk(f"PASS {c} ({len(M.ISTISNA.get(c, M.SET7))} kart): kuru PLAN, yazim PASS, canli hedef, kapaga rank yazimi yok",
           rc0 == 0 and dur_of(R0, lid)["durum"] == "PLAN" and rc == 0 and dur_of(R, lid)["durum"] == "PASS" and not h
           and not any(i == kapak for _, i, _ in D.api.sira_postlari), (dur_of(R0, lid), dur_of(R, lid), h))
    o = D.out / "ilanlar" / f"{ILAN[3][0]}_{ILAN[3][1]}"
    s = json.loads((o / "SONRA.json").read_text()) if (o / "SONRA.json").exists() else {}
    kk("kayit: ONCE + SONRA (11 kimlik rank sirasiyla) + ESLESME", (o / "ONCE.json").exists() and len(s.get("galeri", [])) == 11
       and [g[0] for g in s.get("galeri", [])] == list(range(1, 12)) and (o / "ESLESME.json").exists(), s)
    for ad, ayar in (("yukleme esit rank (6 Kas)", dict(yukleme="esit")), ("rank POST literal", dict(sira="literal")),
                     ("silme sikistirmaz", dict(sikistir=False)), ("yukleme baglari dusurur (19 Eyl)", dict(bag_dus=True)),
                     ("rank yazimi baglari silmez", dict(bag_sil_sira=False)), ("bagli silme reddi (Chrome paneli)", dict(bagli_sil_red=True)),
                     ("yeni gorsel url'si ilk 4 okumada bos", dict(url_gec=4)), ("CDN ilk 2 indirme hata", dict(cdn_hata=2)),
                     ("silme sonrasi rank'lar kayik (rank 2'den)", dict(rank_kayik=True)),
                     ("esit + literal + sikistirmaz", dict(yukleme="esit", sira="literal", sikistir=False))):
        D, rc0, R0, rc, R = tek_basari(*ILAN[0], **ayar)
        h = hedef_dogru(D, *ILAN[0])
        kk(f"PASS Etsy varyanti: {ad}", rc == 0 and dur_of(R, ILAN[0][0])["durum"] == "PASS" and not h, (dur_of(R, ILAN[0][0]), h))
    D = Duzen(M, [ILAN[0]]); D.kuru(ILAN[0][0]); D.api.sil_500.add(D.api.L[ILAN[0][0]]["images"][5]["id"])
    rc, R = D.yaz(ILAN[0][0]); h = hedef_dogru(D, *ILAN[0])
    kk("PASS silme 5xx sonra 404 (islenmis silme): silinmis sayilir", rc == 0 and dur_of(R, ILAN[0][0])["durum"] == "PASS" and not h,
       (dur_of(R, ILAN[0][0]), h))
    D = Duzen(M, ILAN[:2])
    D.kuru(f"{ILAN[0][0]},{ILAN[1][0]}"); rc, R = D.yaz(f"{ILAN[0][0]},{ILAN[1][0]}", ek=["--tek", ILAN[1][0]])
    kk("tek ilan kipi: yalniz o ilan, digeri dokunulmaz", [s["ilan"] for s in R["ilanlar"]] == [ILAN[1][0]]
       and dur_of(R, ILAN[1][0])["durum"] == "PASS" and not any(ILAN[0][0] in str(y) for y in D.api.yazimlar), R["ilanlar"])

    # --- ZATEN (dokunulmaz, HATA sayilmaz)
    D, rc0, R0, rc, R = tek_basari(*ILAN[0])
    n0 = len(D.api.yazimlar)
    rc2, R2 = D.yaz(ILAN[0][0])
    rc3, R3 = D.kuru(ILAN[0][0])
    kk("ZATEN: bitmis ilan ayni planla yeniden: yazim yok, kuru da ZATEN", rc2 == 0 and dur_of(R2, ILAN[0][0])["durum"] == "ZATEN"
       and rc3 == 0 and dur_of(R3, ILAN[0][0])["durum"] == "ZATEN" and len(D.api.yazimlar) == n0, (dur_of(R2, ILAN[0][0]), dur_of(R3, ILAN[0][0])))

    def chrome_bitirdi(D, lid, c, yanlis=None, eksik=None):
        """Chrome yontemi sonucu: degisen rank'larda yeni kimlik + yeni icerik, alt metin bos, baglar yeni kimliklere"""
        L = D.api.L[lid]
        for x in L["images"]:
            kart = TUM[x["rank"] - 1]
            if kart in D.M.ISTISNA.get(c, D.M.SET7) and kart != eksik:
                eski = x["id"]; x["id"] = D.api._yeni_id(); x["alt"] = ""
                D.api.cdn[f"cdn://{x['id']}"] = yeniden_kodla(jpg(c, yanlis if kart == "W07_MB" and yanlis else kart, "yeni"))
                for v in L["var"]:
                    if v["image_id"] == eski:
                        v["image_id"] = x["id"]
    D = Duzen(M, [ILAN[2]]); chrome_bitirdi(D, *ILAN[2]); rc0, R0 = D.kuru(ILAN[2][0])
    kk("FAIL Chrome ile bitmis ilan (BITTI kaydi yok, icerik yeni): HATA, otomatik zaten yeni yok (KARARLAR_213 b), yazim yok",
       rc0 == 1 and dur_of(R0, ILAN[2][0])["durum"] == "HATA" and not D.api.yazimlar, dur_of(R0, ILAN[2][0]))
    D = Duzen(M, [ILAN[0]]); chrome_bitirdi(D, *ILAN[0], yanlis="W08_DB"); rc0, R0 = D.kuru(ILAN[0][0])
    kk("FAIL zaten gibi ama W07 icerigi yanlis kart: HATA (ZATEN degil)", dur_of(R0, ILAN[0][0])["durum"] == "HATA", dur_of(R0, ILAN[0][0]))
    D = Duzen(M, [ILAN[0]]); chrome_bitirdi(D, *ILAN[0]); D.api.L[ILAN[0][0]]["images"][3]["id"] += 3; rc0, R0 = D.kuru(ILAN[0][0])
    kk("FAIL zaten gibi ama degismemesi gereken rank 4 kimligi farkli: HATA (ZATEN degil)", dur_of(R0, ILAN[0][0])["durum"] == "HATA",
       dur_of(R0, ILAN[0][0]))
    D = Duzen(M, [ILAN[0]]); chrome_bitirdi(D, *ILAN[0], eksik="W10_WP"); rc0, R0 = D.kuru(ILAN[0][0])
    kk("FAIL yarim (W10 eski kalmis): HATA (ZATEN degil, yazim yok)", dur_of(R0, ILAN[0][0])["durum"] == "HATA" and not D.api.yazimlar,
       dur_of(R0, ILAN[0][0]))

    # --- bilinen FAIL: yazimdan once
    def fail_once(ad, hazirla, beklenen="HATA", kuru_da=False, lid=ILAN[0][0], c=ILAN[0][1]):
        D = Duzen(M, [(lid, c)])
        if kuru_da:
            hazirla(D); rc0, R0 = D.kuru(lid)
            kk(ad, rc0 == 1 and dur_of(R0, lid)["durum"] == beklenen and not D.api.yazimlar, dur_of(R0, lid))
            return
        D.kuru(lid); hazirla(D); d0 = D.api.durum(lid)
        rc, R = D.yaz(lid)
        kk(ad, rc == 1 and dur_of(R, lid)["durum"] == beklenen and not D.api.yazimlar and D.api.durum(lid) == d0,
           (dur_of(R, lid), len(D.api.yazimlar)))

    def boz_yedek(D):
        L = D.api.L[ILAN[0][0]]; L["images"][2]["id"] += 7
    fail_once("FAIL canli 29 Kas yedeginden farkli (rank 3 kimligi): HATA, yazim yok", boz_yedek, kuru_da=True)
    fail_once("FAIL zaten degismis (Chrome): canli != yedek -> HATA", lambda D: D.yedek_yaz(ILAN[0][0], ILAN[0][1]) or
              D.api.L[ILAN[0][0]]["var"].reverse() or [x.update(id=x["id"] + 1) for x in D.api.L[ILAN[0][0]]["images"][5:7]], kuru_da=True)
    fail_once("FAIL state draft: HATA, yazim yok", lambda D: D.api.L[ILAN[0][0]].update(state="draft"), kuru_da=True)
    fail_once("FAIL bag yedekten farkli: HATA", lambda D: D.api.L[ILAN[0][0]]["var"][0].update(image_id=D.api.L[ILAN[0][0]]["images"][1]["id"]),
              kuru_da=True)

    def yedek_sil(D):
        p = D.yedek / f"{ILAN[0][0]}_{ILAN[0][1]}" / "GALERI.json"; p.unlink()
    fail_once("FAIL 29 Kas yedegi yok: HATA", yedek_sil, kuru_da=True)

    def eski_yanlis_kart(D):   # rank 7 (W07) eski gorselinin icerigi W08: kendi karti en yakin degil
        L = D.api.L[ILAN[0][0]]; D.api.cdn[f"cdn://{L['images'][6]['id']}"] = yeniden_kodla(jpg(ILAN[0][1], "W08_DB", "eski"))
    fail_once("FAIL kuru ESKI ICERIK: eski W07 en yakin W08 (kendi karti degil): HATA, plana girmez", eski_yanlis_kart, kuru_da=True)

    def eski_bozuk(D):   # rank 6 eski gorseli parlak kaymis: kendi karti en yakin ama MSE > 60
        L = D.api.L[ILAN[0][0]]; u = f"cdn://{L['images'][5]['id']}"; D.api.cdn[u] = bozuk(D.api.cdn[u])
    fail_once("FAIL kuru ESKI ICERIK: eski W06 kendi MSE > 60: HATA, plana girmez", eski_bozuk, kuru_da=True)


    def sha_boz(D):
        p = D.dosya / f"OFIS/GALERI_YENI_ALTIN/{ILAN[0][1]}/46243503818_1/yeni/{ILAN[0][1]}_W07_MB_YENI_TUM_ALTIN.jpg"
        p.write_bytes(yeniden_kodla(p.read_bytes(), 80))
    fail_once("FAIL kaynak sha256 (W06-W09) farkli: HATA", sha_boz, kuru_da=True)

    def sha_boz_w03(D):   # W03 (Merkez onayli 61 satir): kaynak sha256 farkli -> HATA
        p = D.dosya / f"OFIS/GALERI_YENI_ALTIN/{ILAN[0][1]}/46243503818_1/yeni/{ILAN[0][1]}_W03_KISISEL_YENI_TUM_ALTIN.jpg"
        p.write_bytes(yeniden_kodla(p.read_bytes(), 80))
    fail_once("FAIL W03 dosyasi kaynak sha256'dan farkli (kuru): HATA", sha_boz_w03, kuru_da=True)
    fail_once("FAIL W03 dosyasi kuru plandan sonra degisti: HATA, yazim yok", sha_boz_w03)

    def csv_degis(D, f):
        with open(D.kaynak) as fh:
            rows = list(csv.DictReader(fh))
        for r in rows:
            f(r)
        with open(D.kaynak, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    fail_once("FAIL W10 kaynakta onayli sha256 yok: HATA (DUSUK-2)",
              lambda D: csv_degis(D, lambda r: r.update(sha256="") if r["kart"] == "W10_WP" else None), kuru_da=True)
    fail_once("FAIL W11 boyutu kaynaktan farkli (sha dogru): HATA (DUSUK-2)",
              lambda D: csv_degis(D, lambda r: r.update(boyut_bayt=str(int(r["boyut_bayt"]) + 1)) if r["kart"] == "W11_CI" else None),
              kuru_da=True)
    def ayni_kart(D):   # W10 dosyasi W11 ile ayni (kaynak sha / boyut da ona gore: yalniz yerel fark kapisi yakalamali)
        p = D.dosya / f"OFIS/GALERI_YENI_ALTIN/{ILAN[0][1]}/46243503818_1/yeni/{ILAN[0][1]}_W10_WP_YENI_TUM_ALTIN.jpg"
        b = jpg(ILAN[0][1], "W11_CI", "yeni"); p.write_bytes(b)
        csv_degis(D, lambda r: r.update(sha256=hashlib.sha256(b).hexdigest(), boyut_bayt=str(len(b))) if r["kart"] == "W10_WP" else None)
    fail_once("FAIL yerel kartlar birbirinden farkli degil: HATA", ayni_kart, kuru_da=True)
    D = Duzen(M, [ILAN[0]]); ayni_kart(D)
    ds_, _, _ = M.dosya_kapisi(M.kaynak_oku(D.kaynak)[ILAN[0][1]], str(D.dosya))
    kk("dosya_kapisi birim: W10 = W11 -> 'birbirine cok yakin' (eski icerik kapisindan ayri katman)",
       any("birbirine cok yakin" in x for x in ds_), ds_)
    D = Duzen(M, [ILAN[0]]); csv_degis(D, lambda r: r.update(boyut_bayt="12a"))
    try:
        D.kuru(ILAN[0][0]); r = "gecti"
    except SystemExit as e:
        r = str(e.code)
    kk("FAIL kaynak boyut_bayt bicimi bozuk -> DUR (kosu baslamaz)", r.startswith("DUR: kaynak satiri") and D.api.calls == 0, r)
    D = Duzen(M, [ILAN[0]]); csv_degis(D, lambda r: r.update(drive_id="kotu/id"))
    try:
        D.kuru(ILAN[0][0]); r = "gecti"
    except SystemExit as e:
        r = str(e.code)
    kk("FAIL kaynak drive_id bicimi bozuk -> DUR (kosu baslamaz)", r.startswith("DUR: kaynak satiri") and D.api.calls == 0, r)
    fail_once("FAIL canli != plan (kuru sonrasi alt metin degisti): HATA, yazim yok",
              lambda D: D.api.L[ILAN[0][0]]["images"][3].update(alt="baska"))
    fail_once("FAIL canli != plan (video degisti): HATA, yazim yok", lambda D: D.api.L[ILAN[0][0]].update(video=[5]))

    D = Duzen(M, [ILAN[0]])
    with open(D.kaynak) as f:
        rows = [r for r in csv.DictReader(f) if r["kart"] != "W10_WP"]
    with open(D.kaynak, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    rc0, R0 = D.kuru(ILAN[0][0])
    kk("FAIL kart seti kurala uymuyor (7 kartli ciftte W10 yok): HATA", dur_of(R0, ILAN[0][0])["durum"] == "HATA"
       and "kart seti" in dur_of(R0, ILAN[0][0])["neden"][0] and not D.api.yazimlar, dur_of(R0, ILAN[0][0]))

    D = Duzen(M, [ILAN[0]], kalan=200)
    rc0, R0 = D.kuru(ILAN[0][0])
    D.api.remaining = 200; rc, R = D.yaz(ILAN[0][0])
    kk("FAIL kota: kalan < en kotu tahmin + 10 -> KALAN, yazim yok", rc0 == 0 and dur_of(R, ILAN[0][0])["durum"] == "KALAN"
       and not D.api.yazimlar, (dur_of(R0, ILAN[0][0]), dur_of(R, ILAN[0][0])))

    # --- bilinen FAIL: yazim sirasinda -> geri alma (ONCE ile birebir)
    def fail_geri(ad, ayar, lid=ILAN[0][0], c=ILAN[0][1], beklenen="HATA", geri_tam=True, kuru_once=False, yeni_korunur=False):
        D = Duzen(M, [(lid, c)])
        if kuru_once:   # ayar canli durumu degistirir (yedek dahil), sonra kuru plan
            ayar(D); D.kuru(lid); d0 = D.api.durum(lid)
        else:
            D.kuru(lid); d0 = D.api.durum(lid)
            ayar(D)
        rc, R = D.yaz(lid)
        s = dur_of(R, lid)
        ok = rc == 1 and s["durum"] == beklenen and bool(D.api.yazimlar)
        if yeni_korunur:   # bag yazilamiyor: hicbir sey baglanamaz; yeni kartlar silinmemis olmali (inceleme Y1)
            yk = [int(x.split("=")[1]) for x in s["yeni"].split()]
            t = [] if yk and all(i in {x["id"] for x in D.api.L[lid]["images"]} for i in yk) else ["yeni kartlar silinmis"]
            ok = ok and not t; s = dict(s, yeni_korundu=not t)
        elif beklenen == "DUR":   # DUR'da ilan tutarli kalmali: 5 renk bagi, bagli gorseller galeride (inceleme Y1)
            t = tutarli(D, lid); ok = ok and not t
            s = dict(s, tutarli=t)
        if geri_tam:
            ok = ok and D.api.durum(lid) == d0 and "GERI ALINDI" in " ".join(s["neden"])
        kk(ad, ok, (s, D.api.durum(lid)[0][:3] if D.api.durum(lid) != d0 else "ayni"))
        return D, R

    yol = lambda c, kart: f"{c}_{kart}_YENI_TUM_ALTIN.jpg"   # noqa: E731
    c0 = ILAN[0][1]
    fail_geri("FAIL yukleme hatasi (W09 500, gorsel olusmadi): geri alindi", lambda D: D.api.yukle_hata.add(yol(c0, "W09_PW")))
    fail_geri("FAIL icerik: yuklenen gorsel baska kart (W07 yerine W08): geri alindi",
              lambda D: D.api.cdn_ayar.update({yol(c0, "W07_MB"): lambda b: yeniden_kodla(jpg(c0, "W08_DB", "yeni"))}))
    fail_geri("FAIL icerik: W07 ve W08 yer degistirmis (birebir ama yanlis kart): geri alindi",
              lambda D: D.api.cdn_ayar.update({yol(c0, "W07_MB"): lambda b: yeniden_kodla(jpg(c0, "W08_DB", "yeni")),
                                              yol(c0, "W08_DB"): lambda b: yeniden_kodla(jpg(c0, "W07_MB", "yeni"))}))
    fail_geri("FAIL yukleme beklenmeyen yere (rank 1, ilk 11 kaydi): geri alindi", lambda D: setattr(D.api, "yukleme_bas", True))
    def sira_boz(D):   # rank 4 ve 5 ayni alt metinli (yalniz kimlik sirasi ayirt eder): sira, alt metin kontrolune dayanmadan yakalanmali
        L = D.api.L[ILAN[0][0]]; L["images"][4]["alt"] = L["images"][3]["alt"]; D.yedek_yaz(*ILAN[0]); D.api.bag_sira_boz = 2
    D, R = fail_geri("FAIL son bag yazimi sirayi bozdu (ayni alt metinli 4-5; son dogrulama): silme sonrasi -> ileri tamamlama, DUR",
                     sira_boz, kuru_once=True, beklenen="DUR", geri_tam=False)
    kk("ileri tamamlama: ilan hedef durumda (sira + baglar)", not hedef_dogru(D, *ILAN[0]), hedef_dogru(D, *ILAN[0]))
    D, R = fail_geri("FAIL son bag yazimi alt metinleri sildi (son dogrulama alt metin): ileri tamamlama, DUR",
                     lambda D: setattr(D.api, "bag_alt_sil", 2), beklenen="DUR", geri_tam=False)
    kk("ileri tamamlama: alt metinler ve sira hedef", not hedef_dogru(D, *ILAN[0]), hedef_dogru(D, *ILAN[0]))
    fail_geri("FAIL silme reddi (W09) + yeniden baglama sessiz: silme sonrasi -> ileri, DUR, ilan tutarli",
              lambda D: (D.api.sil_red.add(D.api.L[ILAN[0][0]]["images"][8]["id"]), setattr(D.api, "geri_sessiz", True)),
              beklenen="DUR", geri_tam=False)
    def bag_sessiz(D):   # silme reddi -> geri alma; geri almadaki bag POST'lari sessizce uygulanmaz: yeni kartlar SILINMEMELI (Y1)
        D.api.sil_red.add(D.api.L[ILAN[0][0]]["images"][7]["id"]); D.api.bag_post_yok_sonra = 1
    fail_geri("FAIL silme reddi + bag POST'u uygulanmiyor -> ileri, yeni kartlar silinmez, DUR", bag_sessiz, beklenen="DUR",
              geri_tam=False, yeni_korunur=True)
    fail_geri("FAIL icerik yanlis + silme sonrasi rank kayik: geri alindi (rank'lar ONCE'ye yazilir)",
              lambda D: (D.api.cdn_ayar.update({yol(c0, "W07_MB"): lambda b: yeniden_kodla(jpg(c0, "W08_DB", "yeni"))}),
                         setattr(D.api, "rank_kayik", True)))
    fail_geri("FAIL silmede state draft oldu: son dogrulama -> geri alma, state farki DUR, ilan tutarli",
              lambda D: setattr(D.api, "state_degis", True), beklenen="DUR", geri_tam=False)
    fail_geri("FAIL icerik: bozuk yukleme (MSE > 20, ayni kart): geri alindi",
              lambda D: D.api.cdn_ayar.update({yol(c0, "W06_GENEL"): bozuk}))
    fail_geri("FAIL icerik: ayirt etmiyor (W07/W08 karisimi, 2. en iyi < 5x): geri alindi",
              lambda D: D.api.cdn_ayar.update({yol(c0, "W07_MB"): lambda b: karisim(b, jpg(c0, "W08_DB", "yeni"), 0.42)}))
    fail_geri("FAIL icerik: CDN indirilemiyor: geri alindi",
              lambda D: D.api.cdn_ayar.update({yol(c0, "W11_CI"): lambda b: b"bozuk"}))
    fail_geri("FAIL renk tasima: variation-images POST uygulanmiyor: geri alindi", lambda D: setattr(D.api, "bag_post_yok", True))
    fail_geri("FAIL silme reddi (eski W08 409): silme sonrasi -> geri donulmez, ileri (baglar yeni kartlarda), DUR, ilan tutarli",
              lambda D: D.api.sil_red.add(D.api.L[ILAN[0][0]]["images"][7]["id"]), beklenen="DUR", geri_tam=False)
    fail_geri("FAIL sira oturmuyor (rank POST uygulanmiyor, 2 gecis): ileri tamamlama da oturmaz, DUR, ilan tutarli",
              lambda D: setattr(D.api, "sira_yok", True), beklenen="DUR", geri_tam=False)
    D, R = fail_geri("FAIL silme oncesi eski W06 disaridan silindi: geri donulmez (yeniden baglama yok), ileri tamamlama, DUR",
                     lambda D: setattr(D.api, "dis_sil", 1), beklenen="DUR", geri_tam=False)
    kk("disaridan silme: ileri tamamlama hedef, yeniden baglama POST'u yok", not hedef_dogru(D, *ILAN[0])
       and not any(i in {x[1] for x in D.api.silinen} and r in (3, 6, 7, 8, 9, 10, 11) and i < 9000000012 for _, i, r in D.api.sira_postlari),
       hedef_dogru(D, *ILAN[0]))
    fail_geri("FAIL silme oncesi galeriye disaridan gorsel eklendi: geri alma, ONCE (+ disaridaki gorsel) degil -> DUR, yeni kartlar silindi",
              lambda D: setattr(D.api, "dis_ekle", 1), beklenen="DUR", geri_tam=False)

    def ekle_bag_yok(D):   # geri almada bag POST'u uygulanmiyor: baglar ONCE'ye donmeden yeni kartlar SILINMEMELI (Y1 / b)
        D.api.dis_ekle = 1; D.api.bag_post_yok_sonra = 1
    fail_geri("FAIL geri almada baglar ONCE'ye donmuyor: yeni kartlar silinmez, DUR", ekle_bag_yok, beklenen="DUR", geri_tam=False,
              yeni_korunur=True)

    fail_geri("FAIL icerik yanlis + yuklemede video degisti: geri alma dogrulamasi video farkini yakalar, DUR, tutarli",
              lambda D: (D.api.cdn_ayar.update({yol(c0, "W07_MB"): lambda b: yeniden_kodla(jpg(c0, "W08_DB", "yeni"))}),
                         setattr(D.api, "video_degis_yukle", True)), beklenen="DUR", geri_tam=False)

    def kota_yukle(D):
        D.api.cdn_ayar.update({yol(c0, "W07_MB"): lambda b: yeniden_kodla(jpg(c0, "W08_DB", "yeni"))}); D.api.kota_dus_yukle = (7, 60)
    D, R = fail_geri("FAIL icerik yanlis + yuklemede kota dustu: geri alma icin yetersiz -> dokunulmaz, DUR", kota_yukle, beklenen="DUR",
                     geri_tam=False, yeni_korunur=True)
    j = D.api.yazimlar.index(("KOTA_DUSTU",))
    kk("kota dustu (7. yukleme): sonra hicbir yazim yok (yeni kartlar silinmedi)", D.api.yazimlar[j + 1:] == [], D.api.yazimlar[j:j + 4])

    fail_geri("FAIL ilk silme (W03) reddedildi, hicbir eski silinmedi: karar galeriden -> geri alma, ONCE (HATA)",
              lambda D: D.api.sil_red.add(D.api.L[ILAN[0][0]]["images"][2]["id"]))
    D, R = fail_geri("FAIL W08 silmesi bir kez reddedildi (W03-W07 silinmis): ileri tamamlama kalan eskileri siler, hedef, DUR",
                     lambda D: D.api.sil_red_bir.add(D.api.L[ILAN[0][0]]["images"][7]["id"]), beklenen="DUR", geri_tam=False)
    kk("ileri tamamlama: kalan eski kartlar silindi, ilan hedef durumda (11 gorsel)", not hedef_dogru(D, *ILAN[0])
       and len(D.api.L[ILAN[0][0]]["images"]) == 11, hedef_dogru(D, *ILAN[0]))
    D, R = fail_geri("FAIL sira oturmuyor + kota dustu: yalniz bag onarimi (yetiyorsa), DUR, ilan tutarli",
                     lambda D: (setattr(D.api, "sira_yok", True), setattr(D.api, "kota_dus_sira", (20, 60))), beklenen="DUR", geri_tam=False)
    kk("kota dustu (sira): baglar yeni kartlara onarildi", "dogrulandi" in " ".join(dur_of(R, ILAN[0][0])["neden"]), dur_of(R, ILAN[0][0])["neden"])

    def kota_dus(D):
        D.api.sil_red.add(D.api.L[ILAN[0][0]]["images"][7]["id"]); D.api.kota_dus_sil = 60
    D, R = fail_geri("FAIL silme sirasinda kota dustu: geri alma / ileri icin yetersiz -> dokunulmaz, DUR", kota_dus, beklenen="DUR",
                     geri_tam=False)
    w08 = json.loads((D.out / "ilanlar" / f"{ILAN[0][0]}_{ILAN[0][1]}" / "ONCE.json").read_text())["once"][7][1]
    j = max(i for i, y in enumerate(D.api.yazimlar) if y[0] == "DELETE" and y[1].endswith(f"/{w08}"))
    kk("kota dustu: reddedilen silmeden sonra hicbir yazim yok", ("KOTA_DUSTU",) in D.api.yazimlar and D.api.yazimlar[j + 1:] == [],
       D.api.yazimlar[j:j + 4])
    fail_geri("FAIL video silme sirasinda degisti: son dogrulama -> geri alma, video farki DUR",
              lambda D: setattr(D.api, "video_degis", True), beklenen="DUR", geri_tam=False)

    def geri_bozuk(D):
        D.api.sil_red.add(D.api.L[ILAN[0][0]]["images"][8]["id"]); D.api.geri_bozuk = True
    D2, R2 = fail_geri("FAIL geri alma tutmuyor (silinen yeniden baglanamiyor) -> DUR, kosu durur", geri_bozuk, beklenen="DUR",
                       geri_tam=False)

    # bag POST uygulanmiyor: eski kartlar silinmemis, yeni kartlar silinmis olmali (ONCE kimlikleri yerinde)
    D = Duzen(M, [ILAN[0]]); D.kuru(ILAN[0][0]); d0 = D.api.durum(ILAN[0][0]); D.api.bag_post_yok = True
    rc, R = D.yaz(ILAN[0][0])
    kk("FAIL renk tasima: eski kartlar silinmedi, yeni kartlar silindi, galeri ONCE", D.api.durum(ILAN[0][0])[0] == d0[0]
       and not any(y[0] == "DELETE" and str(d0[0][5][1]) in y[1] for y in D.api.yazimlar), (dur_of(R, ILAN[0][0]), D.api.durum(ILAN[0][0])[0][:4]))

    # kosu durdurma: yazimsiz HATA ust uste 3 -> DUR; yazimli HATA / DUR -> hemen DUR (CLAUDE.md toplu yazim madde 3)
    L4 = [ILAN[0], ILAN[1], ILAN[4], ILAN[5]]
    ids4 = ",".join(x for x, _ in L4)

    def L4_kur():
        D = Duzen(M, L4); D.kuru(ids4); return D
    D = L4_kur()
    for lid, c in L4[:3]:
        D.api.L[lid]["images"][3]["alt"] = "baska"   # canli != plan: yazimsiz HATA
    rc, R = D.yaz(ids4, ek=sahte_pilot(D, L4[3][0]))
    kk("FAIL ust uste 3 yazimsiz HATA -> DUR, 4. ilan KALAN (dokunulmaz)", [s["durum"] for s in R["ilanlar"]] == ["HATA", "HATA", "HATA", "KALAN"]
       and not D.api.yazimlar, [s["durum"] for s in R["ilanlar"]])
    D = L4_kur()
    for lid, c in L4[:2]:
        D.api.L[lid]["images"][3]["alt"] = "baska"
    rc, R = D.yaz(ids4, ek=sahte_pilot(D, L4[3][0]))
    kk("HATA, HATA (yazimsiz), PASS: sayac sifirlanir, 4. ilan islenir", [s["durum"] for s in R["ilanlar"]] == ["HATA", "HATA", "PASS", "PASS"],
       [s["durum"] for s in R["ilanlar"]])
    D = L4_kur(); D.api.yukle_hata.add(yol(L4[0][1], "W06_GENEL"))
    rc, R = D.yaz(ids4, ek=sahte_pilot(D, L4[3][0]))
    kk("FAIL yazimli HATA (geri alindi) -> kosu hemen DUR, sonrakiler KALAN", [s["durum"] for s in R["ilanlar"]] == ["HATA", "KALAN", "KALAN", "KALAN"]
       and not any(L4[1][0] in str(y) for y in D.api.yazimlar), [s["durum"] for s in R["ilanlar"]])
    D = L4_kur(); D.api.sil_red.add(D.api.L[L4[0][0]]["images"][8]["id"]); D.api.geri_bozuk = True
    rc, R = D.yaz(ids4, ek=sahte_pilot(D, L4[3][0]))
    kk("geri alma tutmazsa kosu durur: sonrakiler KALAN", [s["durum"] for s in R["ilanlar"]] == ["DUR", "KALAN", "KALAN", "KALAN"],
       [s["durum"] for s in R["ilanlar"]])
    D = L4_kur(); D.api.remaining = M.istek_tahmini(7)["yaz_en_kotu"] + 10 + 40   # 1 ilana yeter (~70 istek), 2.'ye degil
    rc, R = D.yaz(ids4, ek=sahte_pilot(D, L4[3][0]))
    kk("kota ilan arasinda biter: PASS + KALAN (ilan yarim kalmaz)", R["ilanlar"][0]["durum"] == "PASS"
       and all(s["durum"] == "KALAN" for s in R["ilanlar"][1:]), [s["durum"] for s in R["ilanlar"]])
    D = Duzen(M, [ILAN[0]]); D.kuru(ILAN[0][0]); D.api.remaining, D.api._gizli = None, 120
    rc, R = D.yaz(ILAN[0][0])
    kk("FAIL kota bastan bilinmiyor (gercek 120 < en kotu + 10): okuma sonrasi KALAN, yazim yok (inceleme Y2)",
       dur_of(R, ILAN[0][0])["durum"] == "KALAN" and not D.api.yazimlar, (dur_of(R, ILAN[0][0]), len(D.api.yazimlar)))
    D = Duzen(M, [ILAN[0]]); D.kuru(ILAN[0][0]); rc, R = D.yaz(ILAN[0][0], ek=["--t0", str(__import__("time").time() - 200 * 60)])
    kk("FAIL sure butcesi asildi (kilitten 200 dk): ilan baslamaz KALAN", dur_of(R, ILAN[0][0])["durum"] == "KALAN" and not D.api.yazimlar,
       dur_of(R, ILAN[0][0]))
    D = Duzen(M, [ILAN[0]]); D.kuru(ILAN[0][0]); del D.api.cdn[f"cdn://{D.api.L[ILAN[0][0]]['images'][6]['id']}"]
    rc, R = D.yaz(ILAN[0][0])
    kk("FAIL eski kart CDN yedegi inmiyor: HATA, yazim yok", dur_of(R, ILAN[0][0])["durum"] == "HATA" and not D.api.yazimlar,
       dur_of(R, ILAN[0][0]))
    D = Duzen(M, [ILAN[0]]); del D.api.cdn[f"cdn://{D.api.L[ILAN[0][0]]['images'][6]['id']}"]; rc0, R0 = D.kuru(ILAN[0][0])
    kk("FAIL kuru: eski gorsel CDN'den inmiyor: HATA (PLAN'a girmez)", dur_of(R0, ILAN[0][0])["durum"] == "HATA", dur_of(R0, ILAN[0][0]))
    class _Rc:
        returncode, stderr = 1, "sahte rclone hata"
    asil_run = M.subprocess.run
    D = Duzen(M, [ILAN[0]]); D.kuru(ILAN[0][0])
    M.subprocess.run = lambda *a, **k: _Rc()
    try:
        rc, R = D.yaz(ILAN[0][0], ek=["--kayit-uzak", "gdrive:SAHTE/API/1"])
    finally:
        M.subprocess.run = asil_run
    kk("FAIL ONCE + CDN yedegi Drive'a yazilamiyor: HATA, yazim yok", dur_of(R, ILAN[0][0])["durum"] == "HATA" and not D.api.yazimlar,
       dur_of(R, ILAN[0][0]))
    D = Duzen(M, [ILAN[0]]); rc0, R0 = D.kuru(ILAN[0][0], ek=["--t0", str(__import__("time").time() - 58 * 60)])
    kk("FAIL kuru sure butcesi (kilitten 58 dk + 4 > 60): KALAN", dur_of(R0, ILAN[0][0])["durum"] == "KALAN" and D.api.calls == 0,
       dur_of(R0, ILAN[0][0]))
    # pilot kapisi
    D = Duzen(M, ILAN[:2]); ids2 = f"{ILAN[0][0]},{ILAN[1][0]}"; D.kuru(ids2)
    try:
        D.yaz(ids2); r = "gecti"
    except SystemExit as e:
        r = str(e.code)
    kk("FAIL pilot yok: toplu yazim DUR, yazim yok", "pilot" in r and not D.api.yazimlar, r)
    rc, R = D.yaz(ids2, ek=["--tek", ILAN[0][0]])
    (D.d / "PILOT.json").write_text((D.out / "RAPOR.json").read_text())
    try:
        D.yaz(ids2, ek=["--pilot-rapor", str(D.d / "PILOT.json")]); r = "gecti"
    except SystemExit as e:
        r = str(e.code)
    kk("FAIL pilot onayi yok -> DUR", "pilot-onay" in r, r)
    try:
        D.yaz(ids2, ek=["--pilot-rapor", str(D.d / "PILOT.json"), "--pilot-onay", "999"]); r = "gecti"
    except SystemExit as e:
        r = str(e.code)
    kk("FAIL pilot onayi baska kosu -> DUR", "pilot-onay" in r, r)
    rc, R = D.yaz(ids2, ek=["--pilot-rapor", str(D.d / "PILOT.json"), "--pilot-onay", "222"])
    kk("pilot PASS sonra toplu: pilot ilani ZATEN, digeri PASS", [s["durum"] for s in R["ilanlar"]] == ["ZATEN", "PASS"],
       [s["durum"] for s in R["ilanlar"]])
    for ad, pr in (("baska plan_damga", dict(mod="yazim", plan_damga="1_000000000000", ilanlar=[dict(ilan=ILAN[0][0], durum="PASS")])),
                   ("pilot HATA", dict(mod="yazim", plan_damga=D.damga, ilanlar=[dict(ilan=ILAN[0][0], durum="HATA")])),
                   ("pilot ilani listede degil", dict(mod="yazim", plan_damga=D.damga, ilanlar=[dict(ilan="9299999999", durum="PASS")]))):
        (D.d / "P2.json").write_text(json.dumps(dict(pr, kosu="333"))); n0 = len(D.api.yazimlar)
        try:
            D.yaz(ids2, ek=["--pilot-rapor", str(D.d / "P2.json"), "--pilot-onay", "333"]); r = "gecti"
        except SystemExit as e:
            r = str(e.code)
        kk(f"FAIL pilot raporu gecersiz ({ad}) -> DUR", r.startswith("DUR") and "pilot" in r and len(D.api.yazimlar) == n0, r)
    # ZATEN: bag ve video
    D = Duzen(M, [ILAN[0]]); chrome_bitirdi(D, *ILAN[0]); D.api.L[ILAN[0][0]]["var"][0]["image_id"] = D.api.L[ILAN[0][0]]["images"][1]["id"]
    rc0, R0 = D.kuru(ILAN[0][0])
    kk("FAIL zaten gibi ama MB bagi rank 2'de: HATA (ZATEN degil)", dur_of(R0, ILAN[0][0])["durum"] == "HATA", dur_of(R0, ILAN[0][0]))
    D = Duzen(M, [ILAN[0]]); chrome_bitirdi(D, *ILAN[0]); D.api.L[ILAN[0][0]]["video"] = [42]
    rc0, R0 = D.kuru(ILAN[0][0])
    kk("FAIL zaten gibi ama video yedekten farkli: HATA (ZATEN degil)", dur_of(R0, ILAN[0][0])["durum"] == "HATA", dur_of(R0, ILAN[0][0]))

    # --- arg / plan kapilari
    D = Duzen(M, [ILAN[0]]); D.kuru(ILAN[0][0])
    for ad, ek, msg in (("onaysiz yazim", ["--ilanlar", ILAN[0][0]], "--confirm"),
                        ("--kuru + --confirm", ["--ilanlar", ILAN[0][0], "--kuru", "--confirm", "GALERI_API"], "birlikte"),
                        ("--tek listede degil", ["--ilanlar", ILAN[0][0], "--kuru", "--tek", "9"], "--tek")):
        try:
            a = D.arg(ek); D.M.calistir(D.api, SHOP, a); r = "gecti"
        except SystemExit as e:
            r = str(e.code)
        kk(f"FAIL arg: {ad} -> DUR", msg in r and r.startswith("DUR"), r)
    try:
        D.yaz(ILAN[0][0], damga="111_000000000000"); r = "gecti"
    except SystemExit as e:
        r = str(e.code)
    kk("FAIL plan_damga sha'ya uymuyor -> DUR, yazim yok", "plan_damga" in r and not D.api.yazimlar, r)
    D2 = Duzen(M, [ILAN[0]]); D2.kuru(ILAN[0][0])
    with open(D2.kaynak, "a") as f:
        f.write("\n")
    try:
        D2.yaz(ILAN[0][0]); r = "gecti"
    except SystemExit as e:
        r = str(e.code)
    kk("FAIL kaynak CSV kuru plandan sonra degisti -> DUR", "kaynak CSV" in r and not D2.api.yazimlar, r)

    # --- ESKI ICERIK kapisi (ORTA-1): birim (kosullar ayri ayri) + kuru olcum + yazim oncesi
    import numpy as np
    z = lambda v: np.full((300, 400, 3), float(v), dtype="float32")   # noqa: E731  sabit dizi: MSE = fark^2
    yer = {"W06_GENEL": z(200), "W07_MB": z(100), "W08_DB": z(100 + 2 + 40 ** 0.5)}   # W08: eski 102'ye MSE 40
    for ad, eski, beklenen in (
            ("PASS kendi MSE 4, ikinci en yakin uzak (oran ve pay buyuk)", {"W06_GENEL": z(198)}, None),
            ("FAIL pay yetersiz (kendi 4, ikinci 40: oran 10, pay 36 < 40)", {"W07_MB": z(102)}, "ayirt etmiyor"),
            ("FAIL oran yetersiz (kendi 50, ikinci 200: pay 150, oran 4 < 5)", {"W07_MB": z(100 + 50 ** 0.5)}, None),
            ("FAIL kendi MSE 70 > 60 (en yakin kendi karti)", {"W06_GENEL": z(200 - 70 ** 0.5)}, "> 60"),
            ("FAIL en yakin baska kart", {"W07_MB": z(100 + 2 + 40 ** 0.5)}, "kendi karti degil")):
        if "oran yetersiz" in ad:
            y2 = {"W07_MB": z(100), "W08_DB": z(100 + 50 ** 0.5 + 200 ** 0.5)}
            es, ea = M.eski_eslesme(eski, y2); beklenen = "ayirt etmiyor"
            ok = len(es) == 1 and beklenen in es[0] and ea["W07_MB"]["oran"] < 5 and ea["W07_MB"]["pay"] >= 40
        else:
            es, ea = M.eski_eslesme(eski, yer)
            ok = (not es) if beklenen is None else (len(es) == 1 and beklenen in es[0])
        kk(f"eski_eslesme birim: {ad}", ok, (es, ea))
    D, rc0, R0, rc, R = tek_basari(*ILAN[0])
    o = dur_of(R0, ILAN[0][0]).get("eski_olcum") or {}
    md = (D.out / "RAPOR.md").read_text() if (D.out / "RAPOR.md").exists() else ""
    kk("kuru RAPOR: her kart icin kendi MSE, ikinci en yakin MSE, oran, pay (gercekci sentetik: kendi 5-40)",
       sorted(o) == sorted(M.SET7) and all(v["en_yakin"] == k and 5 <= v["kendi_mse"] <= 40 and v["oran"] and v["pay"] for k, v in o.items()),
       o)
    p0 = json.loads((D.d / "PLAN.json").read_text())["girdiler"][ILAN[0][0]].get("eski_olcum") if (D.d / "PLAN.json").exists() else None
    kk("plan: eski olcum plana girdi", p0 == o and bool(o), p0)
    L4b = [ILAN[0], ILAN[1]]
    D = Duzen(M, L4b); ids2 = ",".join(x for x, _ in L4b); D.kuru(ids2)
    L = D.api.L[ILAN[0][0]]; D.api.cdn[f"cdn://{L['images'][6]['id']}"] = yeniden_kodla(jpg(ILAN[0][1], "W08_DB", "eski"))
    d0 = D.api.durum(ILAN[0][0])
    rc, R = D.yaz(ids2, ek=sahte_pilot(D, ILAN[1][0]))
    kk("FAIL yazim oncesi ESKI ICERIK (kuru sonrasi eski W07 icerigi W08): yazim yok, HATA, kosu DUR (2. ilan KALAN)",
       rc == 1 and [s["durum"] for s in R["ilanlar"]] == ["HATA", "KALAN"] and not D.api.yazimlar and D.api.durum(ILAN[0][0]) == d0
       and "eski icerik" in dur_of(R, ILAN[0][0])["neden"][0], ([s["durum"] for s in R["ilanlar"]], dur_of(R, ILAN[0][0])["neden"]))

    # --- ZATEN yalniz BITTI kaydiyla birebir (KARARLAR_213 b)
    D, rc0, R0, rc, R = tek_basari(*ILAN[0])
    b = D.durum / "BITTI" / f"{ILAN[0][0]}.json"
    kk("BITTI: PASS kaydi yazildi (11 kimlik, 5 bag, video)", b.is_file() and len(json.loads(b.read_text())["galeri"]) == 11, b)
    D.api.L[ILAN[0][0]]["images"][3]["alt"] = "baska"; n0 = len(D.api.yazimlar)
    rc2, R2 = D.kuru(ILAN[0][0])
    kk("FAIL BITTI var ama canli farkli (rank 4 alt metni): HATA, ZATEN degil", dur_of(R2, ILAN[0][0])["durum"] == "HATA"
       and "BITTI" in dur_of(R2, ILAN[0][0])["neden"][0] and len(D.api.yazimlar) == n0, dur_of(R2, ILAN[0][0]))
    D, rc0, R0, rc, R = tek_basari(*ILAN[0])
    b = D.durum / "BITTI" / f"{ILAN[0][0]}.json"; j = json.loads(b.read_text()); j["cift"] = "X_Y"; b.write_text(json.dumps(j))
    rc2, R2 = D.kuru(ILAN[0][0])
    kk("FAIL BITTI kaydi baska cift: HATA", dur_of(R2, ILAN[0][0])["durum"] == "HATA", dur_of(R2, ILAN[0][0]))
    D, rc0, R0, rc, R = tek_basari(*ILAN[0])
    b = D.durum / "BITTI" / f"{ILAN[0][0]}.json"; j = json.loads(b.read_text()); j["video"] = [1]; b.write_text(json.dumps(j))
    rc2, R2 = D.kuru(ILAN[0][0])
    kk("FAIL BITTI video farkli: HATA", dur_of(R2, ILAN[0][0])["durum"] == "HATA", dur_of(R2, ILAN[0][0]))
    D, rc0, R0, rc, R = tek_basari(*ILAN[0])
    b = D.durum / "BITTI" / f"{ILAN[0][0]}.json"; j = json.loads(b.read_text()); j["baglar"] = j["baglar"][1:] + j["baglar"][:1]
    j["baglar"][0][2] += 1; b.write_text(json.dumps(j))
    rc2, R2 = D.kuru(ILAN[0][0])
    kk("FAIL BITTI bag farkli: HATA", dur_of(R2, ILAN[0][0])["durum"] == "HATA", dur_of(R2, ILAN[0][0]))
    D = Duzen(M, [ILAN[0]]); (D.durum / "BITTI").mkdir(parents=True)
    (D.durum / "BITTI" / f"{ILAN[0][0]}.json").write_text(json.dumps(dict(cift=ILAN[0][1], galeri=[], baglar=[], video=[], state="active")))
    rc0, R0 = D.kuru(ILAN[0][0])
    kk("FAIL BITTI kaydi var ama canli 29 Kas yedegi: HATA (celiski)", dur_of(R0, ILAN[0][0])["durum"] == "HATA", dur_of(R0, ILAN[0][0]))

    # --- 2. asama (5 Ara): onceki asamanin BITTI kaydi (dolu, bugunku kart setiyle ortak kartsiz) yok sayilir; karar kimlik kapisinda
    def bitti_yaz(D, lid, dosyalar):
        (D.durum / "BITTI").mkdir(parents=True, exist_ok=True)
        (D.durum / "BITTI" / f"{lid}.json").write_text(json.dumps(dict(cift=dict(ILAN)[lid], dosyalar=dosyalar, galeri=[], baglar=[], video=[],
                                                                        state="active")))
    onceki = {k: dict(drive_yol=f"OFIS/X/{k}.jpg", sha256="b" * 64) for k in ("W03_KISISEL", "W06_GENEL", "W07_MB", "W08_DB", "W09_PW")}
    D = Duzen(M, [ILAN[3]]); bitti_yaz(D, ILAN[3][0], onceki)
    rc0, R0 = D.kuru(ILAN[3][0]); rc, R = D.yaz(ILAN[3][0]); h = hedef_dogru(D, *ILAN[3])
    kk("2. asama: onceki asama BITTI (W03 + W06-W09, ortak kartsiz) yok sayilir: kuru PLAN, yazim PASS (W10 + W11), canli hedef",
       dur_of(R0, ILAN[3][0])["durum"] == "PLAN" and dur_of(R0, ILAN[3][0]).get("onceki_asama") == sorted(onceki)
       and dur_of(R, ILAN[3][0])["durum"] == "PASS" and not h, (dur_of(R0, ILAN[3][0]), dur_of(R, ILAN[3][0]), h))
    D = Duzen(M, [ILAN[3]]); bitti_yaz(D, ILAN[3][0], dict(onceki, W10_WP=dict(drive_yol="OFIS/X/W10.jpg", sha256="c" * 64)))
    rc0, R0 = D.kuru(ILAN[3][0])
    kk("FAIL 2. asama: BITTI kaydi bugunku kartla ortak kartli (W10) ve farkli: yok sayilmaz, HATA", dur_of(R0, ILAN[3][0])["durum"] == "HATA"
       and "BITTI" in dur_of(R0, ILAN[3][0])["neden"][0], dur_of(R0, ILAN[3][0]))
    D = Duzen(M, [ILAN[3]]); bitti_yaz(D, ILAN[3][0], onceki); D.api.L[ILAN[3][0]]["images"][3]["id"] += 5
    rc0, R0 = D.kuru(ILAN[3][0])
    kk("FAIL 2. asama: onceki asama BITTI yok sayildi ama canli yedekten farkli (rank 4): HATA (kimlik kapisi)",
       dur_of(R0, ILAN[3][0])["durum"] == "HATA" and not D.api.yazimlar, dur_of(R0, ILAN[3][0]))

    D = Duzen(M, [ILAN[3]]); bitti_yaz(D, ILAN[3][0], onceki)
    j = json.loads((D.durum / "BITTI" / f"{ILAN[3][0]}.json").read_text()); j["cift"] = "X_Y"
    (D.durum / "BITTI" / f"{ILAN[3][0]}.json").write_text(json.dumps(j)); rc0, R0 = D.kuru(ILAN[3][0])
    kk("FAIL 2. asama: ortak kartsiz BITTI ama baska cift: yok sayilmaz, HATA", dur_of(R0, ILAN[3][0])["durum"] == "HATA", dur_of(R0, ILAN[3][0]))
    kk("ISTISNA tablosu = KARARLAR_20261205_22 (2. asama) + KARARLAR_20261205_78 (3. asama, PR #93): 3 x W03+W10+W11, SAG_SAG W10+W11, AQUARIUS_CAPRICORN yalniz W06",
       M.ISTISNA == {"AQUARIUS_SAGITTARIUS": ("W03_KISISEL", "W10_WP", "W11_CI"), "CAPRICORN_CAPRICORN": ("W03_KISISEL", "W10_WP", "W11_CI"),
                     "SAGITTARIUS_SCORPIO": ("W03_KISISEL", "W10_WP", "W11_CI"), "SAGITTARIUS_SAGITTARIUS": ("W10_WP", "W11_CI"),
                     "AQUARIUS_CAPRICORN": ("W06_GENEL",)}, M.ISTISNA)
    # 3. asama (PR #93) GERCEK DURUM: 2. asamada 6 kart (W03, W07-W11) yazildi (BITTI 6 kart), W06 eski; sonra kaynak yalniz W06 + guncel yedek
    AC = ("9200000007", "AQUARIUS_CAPRICORN"); lid_, c_ = AC
    s6 = ("W03_KISISEL", "W07_MB", "W08_DB", "W09_PW", "W10_WP", "W11_CI"); i0 = M.ISTISNA[c_]
    M.ISTISNA[c_] = s6
    try:
        D = Duzen(M, [AC]); rc0, R0 = D.kuru(lid_); rc, R = D.yaz(lid_)
    finally:
        M.ISTISNA[c_] = i0
    b6 = json.loads((D.durum / "BITTI" / f"{lid_}.json").read_text()).get("dosyalar") or {}
    kk("3. asama on kosul: 2. asama 6 kart PASS, BITTI 6 kart (W06 yok)", dur_of(R, lid_)["durum"] == "PASS" and sorted(b6) == sorted(s6), (dur_of(R, lid_), sorted(b6)))
    id2 = {x["rank"]: x["id"] for x in D.api.L[lid_]["images"]}
    yol_ = f"OFIS/GALERI_YENI_ALTIN/{c_}/47532783276_1/yeni/{c_}_W06_GENEL_YENI_TUM_ALTIN.jpg"
    b_ = jpg(c_, "W06_GENEL", "yeni"); p_ = D.dosya / yol_; p_.parent.mkdir(parents=True, exist_ok=True); p_.write_bytes(b_)
    with open(D.kaynak, newline="") as f_:
        r0_ = next(csv.DictReader(f_))
    def kaynak_yaz(kartlar_):
        sat_ = [dict(r0_, kart="W06_GENEL", rank="6", drive_yol=yol_, sha256=hashlib.sha256(b_).hexdigest(), boyut_bayt=str(len(b_)))]
        with open(D.kaynak, newline="") as f_:
            eski_ = list(csv.DictReader(f_))
        sat_ += [r_ for r_ in eski_ if r_["kart"] in kartlar_ and r_["kart"] != "W06_GENEL"]
        with open(D.kaynak, "w", newline="") as f_:
            w_ = csv.DictWriter(f_, fieldnames=list(r0_)); w_.writeheader(); w_.writerows(sat_)
    kaynak_yaz(())
    D.yedek_yaz(lid_, c_); D.damga = None; shutil.rmtree(D.out); n0_ = len(D.api.yazimlar)
    rc0, R0 = D.kuru(lid_)
    kk("3. asama: AQUARIUS_CAPRICORN BITTI(6) + guncel yedek + kaynak yalniz W06: kuru PLAN, onceki asama = 6 kart, plan yalniz W06",
       dur_of(R0, lid_)["durum"] == "PLAN" and dur_of(R0, lid_).get("onceki_asama") == sorted(s6) and len(D.api.yazimlar) == n0_
       and json.loads((D.out / M.PLAN_AD).read_text())["girdiler"][lid_]["kartlar"] == ["W06_GENEL"], dur_of(R0, lid_))
    rc, R = D.yaz(lid_); h = hedef_dogru(D, *AC); yz = D.api.yazimlar[n0_:]
    id3 = {x["rank"]: x["id"] for x in D.api.L[lid_]["images"]}
    sil = [y_ for y_ in yz if y_[0] == "DELETE"]
    kk("3. asama yazim: PASS; yalniz rank 6 kimligi degisti, oteki 10 kimlik 2. asama sonrasiyla ayni; tek silme (eski W06), canli hedef",
       dur_of(R, lid_)["durum"] == "PASS" and not h and id3[6] != id2[6] and all(id3[r_] == id2[r_] for r_ in id2 if r_ != 6)
       and len(sil) == 1 and sil[0][1].endswith(f"/{id2[6]}"), (dur_of(R, lid_), h, len(yz), sil))
    print(f"BILGI 3. asama yazim istek sayisi {len(yz)} (silme {len(sil)})")
    M.ISTISNA[c_] = s6
    try:
        D = Duzen(M, [AC])          # 6 kart satiri + dosyalari (2. asama kaynagi)
    finally:
        M.ISTISNA[c_] = i0
    p_ = D.dosya / yol_; p_.parent.mkdir(parents=True, exist_ok=True); p_.write_bytes(b_); kaynak_yaz(s6)
    rc0, R0 = D.kuru(lid_)
    kk("FAIL 3. asama: kaynakta CAPRICORN W06 + 6 kart (7 satir): kart seti kurala uymuyor -> HATA (zaten yeni kartlar yeniden yuklenmez)",
       dur_of(R0, lid_)["durum"] == "HATA" and any("kart seti" in n_ for n_ in dur_of(R0, lid_)["neden"]), dur_of(R0, lid_))
    KG = M.kaynak_oku(str(Path(__file__).resolve().parents[2] / "data" / "galeri_yeni_altin" / "galeri_api_kaynak.csv"))
    kd_ = {c2: M.kartlar_sirali(d2) for c2, d2 in KG.items() if tuple(M.kartlar_sirali(d2)) != M.beklenen_set(c2)}
    kk("gercek kaynak CSV: 78 ilanin kart seti = kural (AQUARIUS_CAPRICORN yalniz W06, sha256 47532783276_1)", len(KG) == 78 and not kd_
       and M.kartlar_sirali(KG["AQUARIUS_CAPRICORN"]) == ["W06_GENEL"]
       and KG["AQUARIUS_CAPRICORN"]["kart"]["W06_GENEL"]["sha256"] == "0883d2a416e647d661fffd694cf11c63134733690e751741cccbde82452edd84", (len(KG), kd_))

    # --- ORTA-2: ileri tamamlama baglar hedefe dogrulanmadan eski kart silmez
    def bag_eskiye(D):   # W06 silinince PW bagi eski W09'a doner, W08 silmesi reddedilir, sonraki bag POST'lari uygulanmaz
        D.api.bag_eskiye_sil = (2, "Pure White"); D.api.sil_red.add(D.api.L[ILAN[0][0]]["images"][7]["id"]); D.api.bag_post_yok_sonra = 1
    D, R = fail_geri("FAIL ileri tamamlamada baglar hedefe yazilamiyor: kalan eski kartlar SILINMEZ (bagli eski W09 korunur), DUR",
                     bag_eskiye, beklenen="DUR", geri_tam=False)
    w09 = D.api._var0[ILAN[0][0]][[v["value"] for v in D.api._var0[ILAN[0][0]]].index("Pure White")]["image_id"]
    kk("ORTA-2: bagli eski W09 galeride, PW bagi gorselli", w09 in {x["id"] for x in D.api.L[ILAN[0][0]]["images"]}
       and not tutarli(D, ILAN[0][0]), (tutarli(D, ILAN[0][0]), D.api.durum(ILAN[0][0])[1]))

    # --- DUSUK-1: sira_kur kapak korumasi (rank 1 kimligi hedef degilse hicbir rank yazilmaz)
    D = Duzen(M, [ILAN[0]]); lid = ILAN[0][0]
    hid = [x["id"] for x in D.api.L[lid]["images"]]; halt = [M.Y.alt_norm(x["alt"]) for x in D.api.L[lid]["images"]]
    hid2 = [hid[1], hid[0]] + hid[2:]; halt2 = [halt[1], halt[0]] + halt[2:]
    s1 = M.sira_kur(D.api, SHOP, lid, hid2, halt2)
    kk("DUSUK-1: kapak hedef degil -> sira yazimi yok, sorun 'kapak'", any("kapak" in x for x in s1) and not D.api.sira_postlari, (s1, D.api.sira_postlari[:3]))

    # --- DUSUK-4: kesinti (SIGINT / SIGTERM / KeyboardInterrupt)
    D = Duzen(M, [ILAN[0]]); D.kuru(ILAN[0][0]); D.api.kesinti_sil = 3
    rc, R = D.yaz(ILAN[0][0])
    y = D.durum / "YARIM" / f"{ILAN[0][0]}.json"
    kk("DUSUK-4: silme sirasinda kesinti -> ilan YARIM, kayit (ilan + YARIM/), kosu durur, cikis 1",
       rc == 1 and dur_of(R, ILAN[0][0])["durum"] == "YARIM" and y.is_file()
       and (D.out / "ilanlar" / f"{ILAN[0][0]}_{ILAN[0][1]}" / "YARIM.json").is_file()
       and "son adim: sil" in json.loads(y.read_text()).get("neden", ""), (dur_of(R, ILAN[0][0]), y.is_file()))
    D.api.kesinti_sil = 0; n0 = len(D.api.yazimlar)
    rc2, R2 = D.kuru(ILAN[0][0]); rc3, R3 = D.yaz(ILAN[0][0])
    kk("DUSUK-4: sonraki kuru ve yazim YARIM kaydini gorur: HATA, dokunulmaz", dur_of(R2, ILAN[0][0])["durum"] == "HATA"
       and "YARIM" in dur_of(R2, ILAN[0][0])["neden"][0] and dur_of(R3, ILAN[0][0])["durum"] == "HATA" and len(D.api.yazimlar) == n0,
       (dur_of(R2, ILAN[0][0]), dur_of(R3, ILAN[0][0])))
    D = Duzen(M, L4b); D.kuru(ids2)
    D.api.cdn_ayar.update({yol(c0, "W07_MB"): lambda b: yeniden_kodla(jpg(c0, "W08_DB", "yeni"))}); D.api.kesinti_sil = 1
    rc, R = D.yaz(ids2, ek=sahte_pilot(D, ILAN[1][0]))
    kk("DUSUK-4: geri alma sirasinda kesinti -> YARIM, sonraki ilan KALAN", [s["durum"] for s in R["ilanlar"]] == ["YARIM", "KALAN"]
       and (D.durum / "YARIM" / f"{ILAN[0][0]}.json").is_file() and not any(ILAN[1][0] in str(y_) for y_ in D.api.yazimlar),
       [s["durum"] for s in R["ilanlar"]])
    D = Duzen(M, [ILAN[0]]); D.kuru(ILAN[0][0]); D.api.kesinti_get = D.api._get_n + 3
    rc, R = D.yaz(ILAN[0][0])
    kk("DUSUK-4: yazimdan once (okumada) kesinti -> KALAN, YARIM kaydi yok, yazim yok", dur_of(R, ILAN[0][0])["durum"] == "KALAN"
       and not (D.durum / "YARIM").exists() and not D.api.yazimlar, dur_of(R, ILAN[0][0]))
    D = Duzen(M, [ILAN[0]]); D.kuru(ILAN[0][0]); D.api.kesinti_yukle = 1
    rc, R = D.yaz(ILAN[0][0])
    kk("DUSUK-4: ilk yukleme Etsy'de olustu, yanitsiz kesinti -> YARIM (KALAN degil)", dur_of(R, ILAN[0][0])["durum"] == "YARIM"
       and (D.durum / "YARIM" / f"{ILAN[0][0]}.json").is_file(), dur_of(R, ILAN[0][0]))
    # eslesme (yukleme sonrasi icerik) birim: ayirt etme kosullari ayri ayri
    for ad, yeni, w08, ok_bek in (("PASS kendi 4, ikinci 2304", z(102), z(150), True),
                                  ("FAIL pay yetersiz (kendi 4, ikinci 40: oran 10, pay 36)", z(102), z(102 + 40 ** 0.5), False),
                                  ("FAIL oran yetersiz (kendi 16, ikinci 70: pay 54, oran 4,4)", z(104), z(104 + 70 ** 0.5), False)):
        es, ea = M.eslesme({1: yeni}, {"W07_MB": z(100), "W08_DB": w08}, {1: "W07_MB"})
        kk(f"eslesme birim: {ad}", (not es) == ok_bek, (es, ea))
    # dosya = plan: iki katman ayri ayri (kaynak sha zorunlu oldugundan katmanlar yalniz dogrudan sinanir)
    D = Duzen(M, [ILAN[0]]); D.kuru(ILAN[0][0]); asil_dk = M.dosya_kapisi

    def dk_kacak(d, dd):   # 1. katman kacagi: dosya kapisi baska sha dondurur (plandan farkli)
        s_, dos_, y_ = asil_dk(d, dd); dos_ = copy.deepcopy(dos_); dos_["W07_MB"]["sha256"] = "0" * 64; return s_, dos_, y_
    M.dosya_kapisi = dk_kacak
    try:
        rc, R = D.yaz(ILAN[0][0])
    finally:
        M.dosya_kapisi = asil_dk
    kk("FAIL dosya kapisi plandan farkli sha (katman 1): HATA, yazim yok", dur_of(R, ILAN[0][0])["durum"] == "HATA" and not D.api.yazimlar,
       dur_of(R, ILAN[0][0]))
    D = Duzen(M, [ILAN[0]]); D.kuru(ILAN[0][0])
    gd = copy.deepcopy(json.loads((D.d / "PLAN.json").read_text())["girdiler"][ILAN[0][0]]); gd["dosyalar"]["W08_DB"]["sha256"] = "1" * 64
    idir = D.out / "ilanlar" / f"{ILAN[0][0]}_{ILAN[0][1]}"
    R1 = M.yaz_ilan(D.api, SHOP, ILAN[0][0], gd, str(D.dosya), idir, "")
    kk("FAIL yazim aninda yerel dosya sha plandan farkli (katman 2): yukleme yok, HATA", R1["sonuc"] == "HATA" and not R1["yazildi"]
       and not D.api.yazimlar, R1)
    # BITTI: state ve dosyalar (O-1: kart duzeltilip kaynak degisince ZATEN degil)
    D, rc0, R0, rc, R = tek_basari(*ILAN[0]); D.api.L[ILAN[0][0]]["state"] = "draft"
    rc2, R2 = D.kuru(ILAN[0][0])
    kk("FAIL BITTI birebir ama state draft: HATA, ZATEN degil", dur_of(R2, ILAN[0][0])["durum"] == "HATA", dur_of(R2, ILAN[0][0]))
    D, rc0, R0, rc, R = tek_basari(*ILAN[0])
    p10 = D.dosya / f"OFIS/GALERI_YENI_ALTIN/{ILAN[0][1]}/46243503818_1/yeni/{ILAN[0][1]}_W10_WP_YENI_TUM_ALTIN.jpg"
    b10 = yeniden_kodla(p10.read_bytes(), 80); p10.write_bytes(b10)
    csv_degis(D, lambda r: r.update(sha256=hashlib.sha256(b10).hexdigest(), boyut_bayt=str(len(b10))) if r["kart"] == "W10_WP" else None)
    rc2, R2 = D.kuru(ILAN[0][0])
    kk("FAIL O-1: PASS sonrasi W10 duzeltildi (kaynak sha degisti): ZATEN degil, HATA", dur_of(R2, ILAN[0][0])["durum"] == "HATA"
       and "dosyalar" in " ".join(dur_of(R2, ILAN[0][0])["neden"]), dur_of(R2, ILAN[0][0]))
    D, rc0, R0, rc, R = tek_basari(*ILAN[0])
    p10 = D.dosya / f"OFIS/GALERI_YENI_ALTIN/{ILAN[0][1]}/46243503818_1/yeni/{ILAN[0][1]}_W10_WP_YENI_TUM_ALTIN.jpg"
    p10.write_bytes(yeniden_kodla(p10.read_bytes(), 80))
    rc2, R2 = D.kuru(ILAN[0][0])
    kk("FAIL BITTI var ama yerel dosya kaynak sha'dan farkli: HATA", dur_of(R2, ILAN[0][0])["durum"] == "HATA"
       and "sha256" in dur_of(R2, ILAN[0][0])["neden"][0], dur_of(R2, ILAN[0][0]))
    D, rc0, R0, rc, R = tek_basari(*ILAN[0])   # kaynak duzeltildi (sha), dosya eski kaldi (= BITTI sha): sira onemli (2. tur D-3)
    csv_degis(D, lambda r: r.update(sha256="a" * 64) if r["kart"] == "W10_WP" else None)
    rc2, R2 = D.kuru(ILAN[0][0])
    kk("FAIL BITTI birebir ama kaynak sha degisti (dosya eski): HATA, ZATEN degil (dosya kapisi ZATEN'den once)",
       dur_of(R2, ILAN[0][0])["durum"] == "HATA" and "sha256" in dur_of(R2, ILAN[0][0])["neden"][0], dur_of(R2, ILAN[0][0]))
    # yazim aninda dosya degisti (dosya kapisi ile yukleme arasi): yukleme oncesi tum-dosya kontrolu HATA + kosu DUR
    D = Duzen(M, L4b); D.kuru(ids2); asil_dk = M.dosya_kapisi

    def dk_sonra_degis(d, dd):
        r_ = asil_dk(d, dd)
        if d["ilan"] == ILAN[0][0]:
            q = Path(dd) / d["kart"]["W09_PW"]["drive_yol"]; q.write_bytes(yeniden_kodla(q.read_bytes(), 80))
        return r_
    M.dosya_kapisi = dk_sonra_degis
    try:
        rc, R = D.yaz(ids2, ek=sahte_pilot(D, ILAN[1][0]))
    finally:
        M.dosya_kapisi = asil_dk
    kk("FAIL yazim aninda dosya degisti: yukleme yok, HATA, kosu DUR (2. ilan KALAN)", [s_["durum"] for s_ in R["ilanlar"]] == ["HATA", "KALAN"]
       and not D.api.yazimlar, [s_["durum"] for s_ in R["ilanlar"]])
    # YARIM kaydi yazilamasa da (YARIM yolu dosya) ilan YARIM raporlanir (Kesinti.yazildi)
    D = Duzen(M, [ILAN[0]]); D.kuru(ILAN[0][0]); D.api.kesinti_sil = 2; (D.out / "YARIM").write_text("dosya, klasor degil")
    rc, R = D.yaz(ILAN[0][0])
    kk("DUSUK-4: YARIM kaydi yazilamadi: ilan yine YARIM (KALAN degil)", dur_of(R, ILAN[0][0])["durum"] == "YARIM", dur_of(R, ILAN[0][0]))
    # kesinti yaz_ilan dondukten sonra, sonuc rapora yazilmadan once: yazim yapilmis ilan YARIM (KALAN degil), kayit calistir'da
    class _GecKesinti(dict):
        def __getitem__(self, k_):
            if k_ == "sonuc":
                raise KeyboardInterrupt
            return dict.__getitem__(self, k_)
    D = Duzen(M, [ILAN[0]]); D.kuru(ILAN[0][0]); asil_yi = M.yaz_ilan
    M.yaz_ilan = lambda *a_, **k_: _GecKesinti(asil_yi(*a_, **k_))
    try:
        rc, R = D.yaz(ILAN[0][0])
    finally:
        M.yaz_ilan = asil_yi
    kk("DUSUK-4: yaz_ilan dondukten sonra kesinti: YARIM + YARIM kaydi (calistir)", dur_of(R, ILAN[0][0])["durum"] == "YARIM"
       and (D.durum / "YARIM" / f"{ILAN[0][0]}.json").is_file(), dur_of(R, ILAN[0][0]))
    # korumali bolum (token yenileme): sinyal bolum bitince islenir
    import signal
    eski_h = {x: signal.getsignal(x) for x in (signal.SIGINT, signal.SIGTERM)}
    iz_ = []
    try:
        M.kesinti_kur()

        def yenile():
            os.kill(os.getpid(), signal.SIGTERM); import time as _t; _t.sleep(0.05); iz_.append("token dosyaya yazildi"); return "ok"
        try:
            r = M.korumali(yenile)(); r = f"kesilmedi {r}"
        except M.Kesinti as e:
            r = f"Kesinti {e}"
        kk("token yenileme korumali: sinyal yenileme bitince Kesinti, yazim tamam", r.startswith("Kesinti") and iz_ == ["token dosyaya yazildi"],
           (r, iz_))
        M.kesinti_kur()

        def yenile_hata():
            os.kill(os.getpid(), signal.SIGTERM); import time as _t; _t.sleep(0.05); raise SystemExit("HATA: token yenileme 400")
        try:
            M.korumali(yenile_hata)(); r = "kesilmedi"
        except M.Kesinti as e:
            r = f"Kesinti {e}"
        kk("korumali: bolum hatasi (token yenileme 400) Kesinti iletisinde kalir", r.startswith("Kesinti") and "token yenileme 400" in r, r)
    finally:
        for x, h in eski_h.items():
            signal.signal(x, h)
    # main sinyal isleyicisini kurar
    import etsy_common as E
    import signal
    D = Duzen(M, [ILAN[0]])

    class TS:
        son = None
        def __init__(self, *a): TS.son = self
        def needs_refresh(self): return False
        def refresh(self): pass
    eski_e = (E.Etsy, E.TokenStore); eski_h = {x: signal.getsignal(x) for x in (signal.SIGINT, signal.SIGTERM)}
    E.Etsy, E.TokenStore = (lambda st: D.api), TS
    os.environ.update(TOKEN_FILE="x", ETSY_SHOP_ID=SHOP)
    try:
        M.main(["--kaynak", str(D.kaynak), "--yedek-dir", str(D.yedek), "--dosya-dir", str(D.dosya), "--out", str(D.out),
                "--ilanlar", ILAN[0][0], "--kuru"])
        kur_ = (signal.getsignal(signal.SIGTERM) == M._sinyal and signal.getsignal(signal.SIGINT) == M._sinyal
                and getattr(TS.son.refresh, "_korumali", False))
    finally:
        E.Etsy, E.TokenStore = eski_e
        for x, h in eski_h.items():
            signal.signal(x, h)
    kk("DUSUK-4: main SIGINT / SIGTERM isleyicisini kurar, token yenilemesi korumali", kur_)
    eski_h = {x: signal.getsignal(x) for x in (signal.SIGINT, signal.SIGTERM)}
    try:
        M.kesinti_kur()
        try:
            os.kill(os.getpid(), signal.SIGTERM)
            import time as _t; _t.sleep(0.05); r = "kesilmedi"
        except M.Kesinti as e:
            r = f"Kesinti {e}"
        kk("DUSUK-4: SIGTERM -> Kesinti (kesinti_kur), sonra ikinci sinyal yok sayilir",
           r.startswith("Kesinti") and signal.getsignal(signal.SIGINT) == signal.SIG_IGN, r)
    finally:
        for x, h in eski_h.items():
            signal.signal(x, h)
    return sonuc


# ---------------------------------------------------------------- main --kuru salt_okur
def test_main_kuru(M):
    import etsy_common as E
    D = Duzen(M, [ILAN[0]])

    class TS:
        def __init__(self, *a): pass
        def needs_refresh(self): return False
        def refresh(self): pass
    eski = (E.Etsy, E.TokenStore)
    yaz = []
    D.api.post_file = lambda *a, **k: yaz.append(a)
    E.Etsy, E.TokenStore = (lambda st: D.api), TS
    os.environ.update(TOKEN_FILE="x", ETSY_SHOP_ID=SHOP)
    try:
        rc = M.main(["--kaynak", str(D.kaynak), "--yedek-dir", str(D.yedek), "--dosya-dir", str(D.dosya), "--out", str(D.out),
                     "--ilanlar", ILAN[0][0], "--kuru"])
        try:
            D.api.post_file("/shops/1/listings/1/images", files={}); yazdi = "gecti"
        except SystemExit as e:
            yazdi = str(e.code)
    finally:
        E.Etsy, E.TokenStore = eski
        import signal
        for x in (signal.SIGINT, signal.SIGTERM):   # main kesinti_kur kurdu: test sureci varsayilana doner
            signal.signal(x, signal.default_int_handler if x == signal.SIGINT else signal.SIG_DFL)
    k("main --kuru: salt_okur (yazma cagrisi DUR), PLAN", rc == 0 and yazdi.startswith("DUR: salt okuma") and not yaz, (rc, yazdi))


# ---------------------------------------------------------------- mutasyonlar
MUTASYONLAR = [   # (kural, [(eski, yeni), ...]) eski metin kaynakta TAM BIR kez gecmeli
    # Merkez 5 Ara duzeltmeleri (ORTA-1 / ORTA-2 / DUSUK-1 / DUSUK-2 / DUSUK-4 / KARARLAR_213 b)
    ("eski icerik: kendi karti en yakin", [("        if k1 != k:\n            sorun.append(f\"eski", "        if False:\n            sorun.append(f\"eski")]),
    ("eski icerik: kendi MSE <= 60", [("ESKI_MSE_UST, ESKI_KAT, ESKI_FARK = 60.0, 5.0, 40.0", "ESKI_MSE_UST, ESKI_KAT, ESKI_FARK = 6000.0, 5.0, 40.0")]),
    ("eski icerik: oran 5", [("ESKI_MSE_UST, ESKI_KAT, ESKI_FARK = 60.0, 5.0, 40.0", "ESKI_MSE_UST, ESKI_KAT, ESKI_FARK = 60.0, 0.0, 40.0")]),
    ("eski icerik: pay 40", [("ESKI_MSE_UST, ESKI_KAT, ESKI_FARK = 60.0, 5.0, 40.0", "ESKI_MSE_UST, ESKI_KAT, ESKI_FARK = 60.0, 5.0, 0.0")]),
    ("eski icerik: kuru kapisi", [("                elif es_s:\n", "                elif False:\n")]),
    ("eski icerik: yazim oncesi kapisi", [("        if es_s:\n            drive_kayit", "        if False:\n            drive_kayit")]),
    ("eski icerik: kosu DUR", [("            if R.get(\"dur\"):\n", "            if False:\n")]),
    ("eski icerik: plana olcum", [("                    girdiler[lid][\"eski_olcum\"] = es_a\n", "")]),
    ("ileri: baglar hedefe dogrulanmadan eski silinmez (ORTA-2)", [("    elif bag_hedef():", "    elif True:")]),
    ("sira_kur kapak korumasi (DUSUK-1)", [("    if not g or g[0].get(\"listing_image_id\") != hid[0]:", "    if False:")]),
    ("onayli sha256 zorunlu (DUSUK-2)", [("        if not r.get(\"sha256\"):   # Merkez 5 Ara DUSUK-2: her kartin onayli sha256'si kaynakta olmali\n"
                                         "            s.append(f\"{k}: kaynakta onayli sha256 yok\")\n        elif r[\"sha256\"] != h:",
                                         "        if r.get(\"sha256\") and r[\"sha256\"] != h:")]),
    ("boyut kapisi (DUSUK-2)", [("        if r.get(\"boyut_bayt\") and int(r[\"boyut_bayt\"]) != len(b):", "        if False:")]),
    ("kaynak drive_id bicimi (DUSUK-2)", [("                or not re.fullmatch(r\"([A-Za-z0-9_-]{20,64})?\", r.get(\"drive_id\") or \"\")\n", "")]),
    ("YARIM kaydi yazilir (DUSUK-4, yaz_ilan)", [("                yaz_json(yd / f\"{lid}.json\", k)\n                yaz_json(ilan_dir / \"YARIM.json\", k)",
                                                 "                pass")]),
    ("YARIM kaydi yazilir (DUSUK-4, yaz_ilan dondukten sonra)", [("            if yarim and not (out / \"YARIM\" / f\"{lid}.json\").is_file():", "            if False:")]),
    ("yazim bayragi kesintiden once (DUSUK-4)", [("            yazildi = True; iz.update(yazildi=True, adim=f\"yukle {k}\")", "            yazildi = True")]),
    ("main kesinti_kur (DUSUK-4)", [("    a = arg(argv)\n    kesinti_kur()", "    a = arg(argv)")]),
    ("token yenileme korumali (main)", [("    st.refresh = korumali(st.refresh)", "    pass")]),
    ("korumali bolumde sinyal ertelenir", [("    if _KORUMA[\"n\"]:", "    if False:")]),
    ("Kesinti.yazildi -> YARIM", [("getattr(e, \"yazildi\", False) or ", "")]),
    ("yukleme oncesi sha farki kosu DUR", [("(yazim yok, ilan degismedi; kosu DUR)\"], yeni={},\n                            yazildi=False, dur=True)",
                                           "(yazim yok, ilan degismedi; kosu DUR)\"], yeni={},\n                            yazildi=False, dur=False)")]),
    ("BITTI state", [("    if c[\"state\"] != \"active\" or b.get(\"state\") != \"active\":", "    if False:")]),
    ("BITTI dosyalar = onayli kaynak (O-1)", [("    if b.get(\"dosyalar\") != dosyalar:", "    if False:")]),
    ("dosya kapisi ZATEN'den once (O-1)", [("            if ds:   # dosya kapisi", "            if False:   # dosya kapisi")]),
    ("kaynak boyut_bayt bicimi", [("                or not re.fullmatch(r\"([1-9][0-9]{0,8})?\", r.get(\"boyut_bayt\") or \"\")):",
                                   "                ):")]),
    ("YARIM kapisi (DUSUK-4)", [("            if yk and yk.is_file():", "            if False:")]),
    ("kesinti kosuyu durdurur (DUSUK-4)", [("            dur = \"kesinti (SIGINT / SIGTERM); kosu durdu\"", "            pass")]),
    ("kesinti yakalanir (DUSUK-4)", [("    except (KeyboardInterrupt, Kesinti) as e:\n        if iz", "    except ZeroDivisionError as e:\n        if iz")]),
    ("sinyal -> Kesinti (DUSUK-4)", [("    raise Kesinti(f\"sinyal {no}\")", "    return None")]),
    ("BITTI kaydi yazilir", [("        yaz_json(bd / f\"{lid}.json\", bitti_kaydi(lid, gd[\"cift\"], c, plan_damga, kosu, gd[\"dosyalar\"]))", "        pass")]),
    ("ZATEN yalniz BITTI birebir", [("                if not bs:\n", "                if True:\n")]),
    ("BITTI galeri esitligi", [("    if len(c[\"galeri\"]) != N or not rank_tamam(c[\"galeri\"]) or kayit_galeri(c[\"galeri\"]) != b.get(\"galeri\"):", "    if False:")]),
    ("BITTI bag esitligi", [("    if [list(x) for x in b_imza(c[\"baglar\"])] != b.get(\"baglar\") or len(c[\"baglar\"]) != len(RENK_RANK):", "    if False:")]),
    ("BITTI video", [("    if c[\"video\"] != b.get(\"video\"):\n        s.append(\"video BITTI", "    if False:\n        s.append(\"video BITTI")]),
    ("BITTI cift", [("    if b.get(\"cift\") != cift:", "    if False:")]),
    ("onceki asama BITTI yok sayilir (5 Ara)", [("            if bk is not None and bk.get(\"cift\") == cift and bk.get(\"dosyalar\") and not set(bk[\"dosyalar\"]) & set(kartlar):",
                                                "            if False:")]),
    ("onceki asama yalniz ortak kartsiz (5 Ara)", [("bk.get(\"cift\") == cift and bk.get(\"dosyalar\") and not set(bk[\"dosyalar\"]) & set(kartlar):",
                                                  "bk.get(\"cift\") == cift and bk.get(\"dosyalar\"):")]),
    ("onceki asama yalniz ayni cift (5 Ara)", [("bk.get(\"cift\") == cift and bk.get(\"dosyalar\") and not", "bk.get(\"dosyalar\") and not")]),
    ("ISTISNA AQUARIUS_CAPRICORN yalniz W06 (PR #93) -> 7 kart", [("           \"AQUARIUS_CAPRICORN\": SET_W06}", "           }")]),
    ("ISTISNA AQUARIUS_CAPRICORN yalniz W06 (PR #93) -> W06 + W07", [("SET_W06 = (\"W06_GENEL\",)", "SET_W06 = (\"W06_GENEL\", \"W07_MB\")")]),
    ("yedekten fark HATA (otomatik zaten yeni yok)", [("            if es:   # beklenen eski durumdan", "            if False:   # beklenen eski durumdan")]),
    ("icerik esigi ESIK_MSE 20", [("ESIK_MSE, KAT, FARK = 20.0, 5.0, 40.0", "ESIK_MSE, KAT, FARK = 2000.0, 5.0, 40.0")]),
    ("icerik ayirt etme KAT/FARK", [("ESIK_MSE, KAT, FARK = 20.0, 5.0, 40.0", "ESIK_MSE, KAT, FARK = 20.0, 0.0, 0.0")]),
    ("icerik hedef kart", [("if k1 != hedef[iid]:", "if False:")]),
    ("icerik dogrulamasi atlanir", [("        if s:\n            raise Geri(\"icerik: \"", "        if False:\n            raise Geri(\"icerik: \"")]),
    ("yerel kartlar farkli kapisi", [("if m < FARK:", "if False:")]),
    ("beklenen eski durum (yedek) kapisi", [("es = eski_durum_sorun(c, yedek)", "es = []")]),
    ("state active (eski durum)", [("if c[\"state\"] != \"active\":\n        s.append", "if False:\n        s.append")]),
    ("kart seti kurali", [("if tuple(kartlar) != beklenen_set(cift):", "if False:")]),
    ("canli = plan kapisi", [("or c[\"video\"] != gd[\"video\"] or c[\"state\"] != \"active\":", "and False:")]),
    ("dosya = plan (katman 1, calistir)", [("if gd[\"dosyalar\"] != dos or gd[\"kartlar\"] != kartlar:", "if False:")]),
    ("dosya = plan (katman 2, yuklemeden once tum dosyalar)", [("            if sha256_b((Path(dosya_dir) / gd[\"dosyalar\"][k][\"drive_yol\"]).read_bytes()) != gd[\"dosyalar\"][k][\"sha256\"]:",
                                                               "            if False:")]),
    ("bag once, silme sonra (sira)", [("        v = bag_yaz(api, shop, lid, hb)\n        if b_imza(v) != b_imza(hb):\n            raise Geri(f\"renk bagi",
                                       "        v = hb\n        if b_imza(v) != b_imza(hb):\n            raise Geri(f\"renk bagi")]),
    ("silme sonrasi baglar yeniden", [("            v = bag_yaz(api, shop, lid, hb)\n            if b_imza(v) != b_imza(hb):\n                raise Geri(\"son renk",
                                       "            v = hb\n            if b_imza(v) != b_imza(hb):\n                raise Geri(\"son renk")]),
    ("sira yazimi", [("        for r in range(2, N + 1):\n            sira_post", "        for r in range(0):\n            sira_post")]),
    ("son dogrulama video", [("if c[\"video\"] != gd[\"video\"]:\n            s.append", "if False:\n            s.append")]),
    ("son dogrulama sira", [("        s = []\n        if ids(c[\"galeri\"]) != hid or", "        s = []\n        if False and")]),
    ("son dogrulama alt metin", [("            s.append(\"son okuma alt metinler hedeften farkli\")", "            pass")]),
    ("geri alma", [("gs = geri_al(api, shop, lid, gd, yuklenen, hedef, ilan_dir)", "gs = []")]),
    ("geri alma: yeni kartlar silinir", [("    for i in yeni:\n        dene(f\"yeni", "    for i in []:\n        dene(f\"yeni")]),
    ("geri alma dogrulamasi", [("    if dene(\"dogrulama okumasi\", lambda: c.update(oku(api, shop, lid))):", "    if False:")]),
    ("ust uste 3 HATA DUR", [("ARDISIK_HATA_DUR = 3", "ARDISIK_HATA_DUR = 99")]),
    ("kota kapisi (en kotu + 10; ilan basi + okuma sonrasi)", [("            if api.remaining is not None and int(api.remaining) < gerek:", "            if False:"),
                                                               ("if yazim and (api.remaining is None or int(api.remaining) < gerek):", "if False:")]),
    ("DUR sonrasi kosu durur", [("dur = f\"ilan {lid} geri alma tutmadi; kosu durdu (elle bakilmali)\"", "pass")]),
    ("plan_damga kapisi", [("if p.get(\"plan_damga\") != damga or", "if False and")]),
    ("kaynak CSV = plan", [("if yazim and plan.get(\"kaynak_sha256\") != kaynak_sha:", "if False:")]),
    ("onay kapisi", [("if not a.kuru and (a.confirm != ONAY or not a.plan or not a.plan_damga):", "if False:")]),
    ("--tek listede", [("if a.tek not in L:", "if False:")]),
    ("ilk 11 ONCE sirasi (yukleme sonrasi + silme oncesi)", [("if ids(g)[:N] != once_ids:", "if False:"),
                                                             ("if set(ids(g)) != bilinen or ids(g)[:N] != once_ids:", "if False:")]),
    ("geri alma korumasi: baglar ONCE dogrulanmadan yeni silinmez (Y1 / b)", [
        ("        if b_imza(v) != b_imza(ob):\n            sorun.append(\"baglar ONCE'ye donmedi", "        if False:\n            sorun.append(\"baglar ONCE'ye donmedi")]),
    ("kota okuma sonrasi kapisi (Y2)", [("if yazim and (api.remaining is None or int(api.remaining) < gerek):", "if False:")]),
    ("pilot kapisi", [("        pilot_kapisi(a.pilot_rapor, a.plan_damga, L, a.pilot_onay)", "        pass")]),
    ("sure butcesi", [("            if (time.time() - t0) / 60 + ilan_dk > a.azami_dk:", "            if False:")]),
    ("ileri tamamlama (eski kart silinmisse geri donulmez)", [("        if not eski_tam and hedef:", "        if False:")]),
    ("geri/ileri karari galeriden (O-1)", [("        if not eski_tam and hedef:", "        if hedef:")]),
    ("ileri: kalan eski kartlar silinir (O-2)", [("        for i in [i for i in degisen if i in ids(g)]:   # bagsiz", "        for i in []:   # bagsiz")]),
    ("kota: yalniz bag onarimi (D-1)", [("            if hedef and int(api.remaining) >= onarim:", "            if False:")]),
    ("pilot onayi = pilot kosusu (D-3)", [("    if not onay or str(onay) != str(R.get(\"kosu\")):", "    if False:")]),
    ("kota geri alma kapisi", [("        if api.remaining is not None and int(api.remaining) < gt:", "        if False:")]),
    ("yedek Drive kapisi", [("        if not drive_kayit(uzak, ilan_dir, ad):   # inceleme", "        if False:   # inceleme")]),
    ("ileri: sira hedefe", [("            dene(\"sira hedefe\", lambda: sorun.extend(sira_kur(api, shop, lid, hid, halt)))", "            pass")]),
    ("ileri: baglar hedefe", [("        return dene(\"baglar hedefe\", lambda: v.extend(bag_yaz(api, shop, lid, hb))) and b_imza(v) == b_imza(hb)",
                               "        return False")]),
    ("yazimli HATA DUR", [("                dur = f\"ilan {lid} yazimda HATA (geri alindi); kosu durdu (CLAUDE.md toplu yazim madde 3)\"", "                pass")]),
    ("CDN yedegi", [("        eski = {}\n        for k in kartlar:", "        eski = {}\n        for k in []:")]),
    ("silme belirsizligi (ok404 + galeri okuma)", [("images/{oid}\", ok404=True)", "images/{oid}\")"),
                                                   ("if oid in ids(G.galeri(api, lid)):   # silme olmadi: ret", "if True:")]),
    ("CDN_TEKRAR", [("CDN_TEKRAR, CDN_BEKLE = 6, 5", "CDN_TEKRAR, CDN_BEKLE = 1, 5")]),
    ("url yenileme", [("        return next((x.get(\"url_fullxfull\") for x in G.galeri(api, lid) if x.get(\"listing_image_id\") == iid), None)",
                       "        return ilk")]),
    ("sira rank 1..11 sarti", [("        if not rank_tamam(g) or ids(g) != hid:\n            s.append(f\"sira", "        if ids(g) != hid:\n            s.append(f\"sira")]),
    ("kapaga rank yazimi yalniz gerekirse", [("        if g and g[0].get(\"rank\") != 1:", "        if True:")]),
    ("eski durum baglari (yedek + rank)", [("if b_imza(c[\"baglar\"]) != b_imza(yedek.get(\"baglar\")):\n        s.append", "if False:\n        s.append"),
                                          ("        if n not in RENK_RANK or x.get(\"image_id\") != rid.get(RENK_RANK[n]):", "        if False:")]),
    ("son dogrulama state", [("        if c[\"state\"] != \"active\":\n            s.append(f\"son okuma state", "        if False:\n            s.append(f\"son okuma state")]),
    ("kuru CDN hatasi HATA", [("                if hata:\n", "                if False:\n")]),
]


def mutasyon_kos():
    src = KAYNAK_PY.read_text(encoding="utf-8")
    sessiz = io.StringIO()
    for kural, degis in MUTASYONLAR:
        m = src
        for eski, yeni in degis:
            if m.count(eski) != 1:
                k(f"MUTASYON {kural}: kaynak metni bulunamadi ({m.count(eski)} kez)", False, eski[:80]); break
            m = m.replace(eski, yeni)
        else:
            try:
                with contextlib.redirect_stdout(sessiz):
                    M2 = modul_yukle(m, ad=f"gapi_mut_{abs(hash(kural))}")
                    r = senaryolar(M2, rapor=False)
                fail = [a for a, ok in r if not ok]
            except (Exception, SystemExit) as e:   # noqa: BLE001 mutasyon takimi patlatti / DUR ile cikti = yakalandi
                fail = [f"istisna {str(getattr(e, 'code', None) or e)[:80]}"]
            k(f"MUTASYON {kural}: takim FAIL veriyor ({len(fail)} test)", bool(fail), "mutasyon yakalanmadi")


def main():
    M = modul_yukle()
    senaryolar(M)
    test_main_kuru(M)
    if "--mutasyonsuz" not in sys.argv:
        mutasyon_kos()
    k("ag: hicbir gercek ag cagrisi denenmedi", not AG_DENEME, AG_DENEME[:3])
    n = len(SONUC); p = sum(SONUC)
    print(f"SONUC: {p}/{n} PASS", flush=True)
    return 0 if p == n else 1


if __name__ == "__main__":
    sys.exit(main())
