#!/usr/bin/env python3
"""galeri_api.py --duzen 9 testi (galeri duzeltme, Merkez 11 Ara karar 5). AG KAPALI: test_galeri_api.py yuklenir (ag kapatma,
denetim kancasi, Sahte Etsy + CDN). Bugunku 9'lu galeri: 1 kapak, 2 W02, 3 W03, 4 W06, 5-9 renk kartlari (baglar rank 5-9).
Sentetik W06: ust icerik ayni, alt satir bandi (y 2000-2140) eski / yeni metin; sahte CDN JPEG q85 yeniden kodlar.
Bilinen PASS: yalniz W06; W06 + W09_PW; Etsy davranis varyantlari (esit, literal, sikistirmaz, bag_dus); alt metin hedefi kapak dahil
9 rank'ta; kapak kimligi degismez. Bilinen FAIL: --alt-hedef yok / eksik rank / > 250 / yasak ifade (AstroLove, digital, premium,
uzun tire) DUR; kart seti W06'siz HATA; canli W06 zaten yeni (bant) kuru HATA; yuklenen W06 bandi eski (CDN icerik) -> geri alma,
ONCE ile birebir; plan sonrasi alt hedefi degisti HATA (yazim yok); 11'li canli galeri duzen 9'da HATA; --alt-hedef duzen 11 ile DUR.
Mutasyon: duzen 9 kurallari kaynaktan bozulur, takim FAIL vermeli.
Kullanim: python3 scripts/galeri_yeni_altin/test_galeri_api9.py -> SONUC n/n PASS (cikis 1 = FAIL)."""
import contextlib
import copy
import csv
import email.utils
import hashlib
import importlib.util
import io
import json
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("test_galeri_api", HERE / "test_galeri_api.py")
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)   # ag kapatma + kanca burada kurulur

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

TUM9 = ("W01_KAPAK", "W02_TWO", "W03_KISISEL", "W06_GENEL", "W07_MB", "W08_DB", "W09_PW", "W10_WP", "W11_CI")
ILAN9 = [("9300000001", "ARIES_LEO"), ("9300000002", "CANCER_VIRGO")]
SONUC = []
_W06 = {}


def k(ad, ok, ayr=""):
    SONUC.append(bool(ok)); print(("PASS " if ok else "FAIL ") + ad + ("" if ok else f"  [{str(ayr)[:400]}]"), flush=True)


def w06(cift, surum):
    """W06 karti: ust icerik cifte ozgu (eski = yeni), alt satir bandinda eski / yeni metin"""
    key = (cift, surum)
    if key not in _W06:
        h = hashlib.sha256(f"{cift}|W06".encode()).digest()
        im = Image.new("RGB", (3000, 2250), (244, 239, 233)); d = ImageDraw.Draw(im)
        for i in range(3):
            x = 500 + i * 760
            d.rectangle([x, 500, x + 420, 1050], fill=(h[i], h[i + 3], h[i + 6]))
        f = ImageFont.load_default(58)
        t = "Every color as a print or a digital file" if surum == "eski" else "Every color printed to order and shipped unframed"
        w = d.textlength(t, font=f); d.text((1500 - w / 2, 2040), t, font=f, fill=(0x2B, 0x22, 0x20))
        b = io.BytesIO(); im.save(b, "JPEG", quality=92); _W06[key] = b.getvalue()
    return _W06[key]


def kart_b(cift, kart, surum):
    return w06(cift, surum) if kart == "W06_GENEL" else T.jpg(cift, kart, surum)


class Sahte9(T.Sahte):
    """cdn_h: (bayt, baslik). turev[url] = 'hep' | {cagri no}: o cagrilarda CDN turevi (basliksiz, farkli bayt); kanca[url] = f(n): her cagride"""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.turev, self.kanca, self.meta_ek, self._hn, self.pinler, self.etag_fn, self.lm_fn = {}, {}, {}, {}, {}, {}, {}

    def cdn_h(self, url, pin=None):
        self._hn[url] = n = self._hn.get(url, 0) + 1
        self.pinler.setdefault(url, []).append(pin)
        if url in self.kanca:
            self.kanca[url](n)
        b = self.cdn_al(url)
        t = self.turev.get(url)
        if t == "hep" or (t and n in t):
            return b"turev:" + b, {"content-type": "image/jpeg"}
        return b, {"etag": self.etag_fn[url](n) if url in self.etag_fn else '"e"', "last-modified": self.lm_fn[url](n) if url in self.lm_fn else "Sat, 28 Nov 2026 17:13:25 GMT"}

    def ilan_ekle(self, lid, cift, state="active"):
        im = []
        for r, kart in enumerate(TUM9, 1):
            iid = self._yeni_id(); self.cdn[f"cdn://{iid}"] = T.yeniden_kodla(kart_b(cift, kart, "eski"))
            im.append(dict(id=iid, rank=r, alt=f"alt {cift} {kart}" if r != 1 else "", seq=self._sira()))
        var = [dict(property_id=200, value_id=T.RENK[T.RENK_KART[kk]], value=T.RENK_KART[kk], image_id=im[TUM9.index(kk)]["id"])
               for kk in T.RENK_KART]
        self.L[lid] = dict(state=state, images=im, var=var, video=[857000000 + int(lid) % 1000])
        self._var0[lid] = copy.deepcopy(var)


def alt_hedef(lid, cift, r):
    a, b = cift.split("_")
    return f"Hedef r{r} {a.title()} and {b.title()} zodiac couple poster"


class Duzen9(T.Duzen):
    def __init__(self, M, ilanlar=ILAN9, kartlar=("W06_GENEL",), kalan=5000, alt=None):
        self.M, self.d = M, Path(T.tempfile.mkdtemp(prefix="gapi9_"))
        T._DIZIN.append(self.d)
        self.api = Sahte9(kalan); self.ilanlar = list(ilanlar)
        self.dosya, self.yedek, self.out, self.durum = self.d / "dosya", self.d / "yedek", self.d / "out", self.d / "durum"
        rows, ah = [], []
        for lid, c in self.ilanlar:
            self.api.ilan_ekle(lid, c)
            for kart in kartlar:
                yol = f"OFIS/GALERI_DUZELTME_20261211/kart/{c}_{kart}.jpg"
                p = self.dosya / yol; p.parent.mkdir(parents=True, exist_ok=True); b = kart_b(c, kart, "yeni"); p.write_bytes(b)
                rows.append(dict(cift=c, ilan_no=lid, kart=kart, rank=M.DUZEN9["KART_RANK"][kart], drive_yol=yol,
                                 sha256=hashlib.sha256(b).hexdigest(), drive_id="", boyut_bayt=str(len(b)), kaynak="test"))
            self.yedek_yaz(lid, c)
            for r in range(1, 10):
                ah.append(dict(ilan=lid, rank=r, alt_text=(alt or alt_hedef)(lid, c, r)))
        self.kaynak = self.d / "kaynak.csv"
        with open(self.kaynak, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        self.alt = self.d / "alt.csv"
        with open(self.alt, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["ilan", "rank", "alt_text"]); w.writeheader(); w.writerows(ah)
        M.CDN = self.api.cdn_al; M.CDNH = self.api.cdn_h
        M.ON_ZORUNLU = False   # eski testler on kayitsiz yazar; zorunluluk ayri testte True

    def arg(self, ek):
        return self.M.arg(["--kaynak", str(self.kaynak), "--yedek-dir", str(self.yedek), "--dosya-dir", str(self.dosya),
                           "--out", str(self.out), "--durum-dir", str(self.durum), "--duzen", "9", "--alt-hedef", str(self.alt)] + ek)


def hedef9(D, lid, c, kartlar=("W06_GENEL",)):
    """canli: rank 1..9, degisen rank'ta yeni kart (CDN; W06 bant olcusuyle), digerleri ONCE kimligi, alt metinler = hedef (kapak dahil),
    baglar rank 5-9, video ayni"""
    M = D.M; L = D.api.L[lid]; ims = L["images"]
    if [x["rank"] for x in ims] != list(range(1, 10)):
        return f"rank {[x['rank'] for x in ims]}"
    once = json.loads((D.out / "ilanlar" / f"{lid}_{c}" / "ONCE.json").read_text())
    oid = {r: i for r, i, _ in once["once"]}
    for x in ims:
        kart = TUM9[x["rank"] - 1]
        if kart in kartlar:
            if x["id"] == oid[x["rank"]]:
                return f"rank {x['rank']} degismedi"
            cb = D.api.cdn[f"cdn://{x['id']}"]
            if kart == "W06_GENEL":
                if M.mse(M.bant_olcu(cb), M.bant_olcu(w06(c, "yeni"))) > 50:
                    return "rank 4 bant yeni degil"
            elif M.mse(M.kucuk(cb), M.kucuk(T.jpg(c, kart, "yeni"))) > 20:
                return f"rank {x['rank']} yeni kart degil"
        elif x["id"] != oid[x["rank"]]:
            return f"rank {x['rank']} degismemeliydi"
        if M.Y.alt_norm(x["alt"]) != alt_hedef(lid, c, x["rank"]):
            return f"rank {x['rank']} alt metin hedef degil ({x['alt']})"
    rid = {x["rank"]: x["id"] for x in ims}
    for v in L["var"]:
        if v["image_id"] != rid[M.DUZEN9["RENK_RANK"][v["value"]]]:
            return f"bag {v['value']} yanlis"
    if len(L["var"]) != 5 or L["video"] != once["video"]:
        return "bag sayisi / video"
    return ""


def senaryolar(M, rapor=True):
    sonuc = []

    def kk(ad, ok, ayr=""):
        sonuc.append((ad, bool(ok)))
        if rapor:
            k(ad, ok, ayr)

    def dene(f):
        try:
            return f()
        except SystemExit as e:
            return ("DUR", str(e.code))

    lid, c = ILAN9[0]
    # --- bilinen PASS
    for kartlar in (("W06_GENEL",), ("W06_GENEL", "W09_PW")):
        D = Duzen9(M, [ILAN9[0]], kartlar=kartlar)
        kapak = D.api.L[lid]["images"][0]["id"]
        rc0, R0 = D.kuru(lid); rc, R = D.yaz(lid); h = hedef9(D, lid, c, kartlar)
        es = json.loads((D.out / "ilanlar" / f"{lid}_{c}" / "ESLESME.json").read_text()) if (D.out / "ilanlar" / f"{lid}_{c}" / "ESLESME.json").exists() else {}
        kk(f"PASS duzen 9 {'+'.join(kartlar)}: kuru PLAN, yazim PASS, canli hedef (alt metin kapak dahil), kapak kimligi ayni, W06 bant olcusu",
           rc0 == 0 and T.dur_of(R0, lid)["durum"] == "PLAN" and rc == 0 and T.dur_of(R, lid)["durum"] == "PASS" and not h
           and D.api.L[lid]["images"][0]["id"] == kapak and "W06_bant" in es and R.get("duzen") == 9,
           (T.dur_of(R0, lid), T.dur_of(R, lid), h, es.get("W06_bant")))
    for ad, ayar in (("yukleme esit", dict(yukleme="esit")), ("rank POST literal", dict(sira="literal")),
                     ("silme sikistirmaz", dict(sikistir=False)), ("yukleme baglari dusurur", dict(bag_dus=True))):
        D = Duzen9(M, [ILAN9[0]])
        for x, v in ayar.items():
            setattr(D.api, x, v)
        D.kuru(lid); rc, R = D.yaz(lid); h = hedef9(D, lid, c)
        kk(f"PASS duzen 9 Etsy varyanti: {ad}", rc == 0 and T.dur_of(R, lid)["durum"] == "PASS" and not h, (T.dur_of(R, lid), h))
    D = Duzen9(M); rc0, R0 = D.kuru(f"{ILAN9[0][0]},{ILAN9[1][0]}")
    P = json.loads((D.d / "PLAN.json").read_text())
    kk("kuru: alt metin hedefi plan girdisinde (9 rank)", rc0 == 0 and all(len(P["girdiler"][x]["halt"]) == 9 for x, _ in ILAN9), P.get("girdiler", {}).keys())
    # --- bilinen FAIL: girdi kapilari (DUR, Etsy istegi yok)
    D = Duzen9(M, [ILAN9[0]])
    a = D.M.arg(["--kaynak", str(D.kaynak), "--yedek-dir", str(D.yedek), "--dosya-dir", str(D.dosya), "--out", str(D.out),
                 "--duzen", "9", "--ilanlar", lid, "--kuru"])
    r = dene(lambda: D.M.sonlandir(D.api, T.SHOP, a))
    kk("FAIL --duzen 9 --alt-hedef yok: DUR, istek yok", r[0] == "DUR" and "alt-hedef" in r[1] and D.api.calls == 0, r)
    for ad, f in (("eksik rank (8)", lambda l_, c_, r: None),
                  ("> 250", lambda l_, c_, r: "x" * 251 if r == 3 else alt_hedef(l_, c_, r)),
                  ("AstroLove", lambda l_, c_, r: "AstroLoveArt poster" if r == 2 else alt_hedef(l_, c_, r)),
                  ("digital", lambda l_, c_, r: "digital file" if r == 4 else alt_hedef(l_, c_, r)),
                  ("premium (etsy_common)", lambda l_, c_, r: "premium poster" if r == 5 else alt_hedef(l_, c_, r)),
                  ("uzun tire", lambda l_, c_, r: "Aries — Leo" if r == 6 else alt_hedef(l_, c_, r))):
        D = Duzen9(M, [ILAN9[0]], alt=f)
        if ad.startswith("eksik"):
            rows = [x for x in csv.DictReader(open(D.alt, encoding="utf-8")) if x["rank"] != "8"]
            with open(D.alt, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=["ilan", "rank", "alt_text"]); w.writeheader(); w.writerows(rows)
        r = dene(lambda: D.kuru(lid))
        kk(f"FAIL alt hedef {ad}: DUR, istek yok", r[0] == "DUR" and D.api.calls == 0, r)
    D = Duzen9(M, [ILAN9[0]])
    a = D.M.arg(["--kaynak", str(D.kaynak), "--yedek-dir", str(D.yedek), "--dosya-dir", str(D.dosya), "--out", str(D.out),
                 "--alt-hedef", str(D.alt), "--ilanlar", lid, "--kuru"])
    r = dene(lambda: D.M.sonlandir(D.api, T.SHOP, a))
    kk("FAIL --alt-hedef duzen 11 ile: DUR", r[0] == "DUR" and "yalniz --duzen 9" in r[1], r)
    # --- bilinen FAIL: ilan kapilari
    D = Duzen9(M, [ILAN9[0]], kartlar=("W09_PW",))
    rc, R = D.kuru(lid)
    kk("FAIL kart seti W06'siz: HATA", rc == 1 and T.dur_of(R, lid)["durum"] == "HATA" and "W06_GENEL zorunlu" in str(T.dur_of(R, lid)["neden"]), T.dur_of(R, lid))
    D = Duzen9(M, [ILAN9[0]])
    x = D.api.L[lid]["images"][3]; D.api.cdn[f"cdn://{x['id']}"] = T.yeniden_kodla(w06(c, "yeni"))
    rc, R = D.kuru(lid)
    kk("FAIL canli W06 zaten yeni (bant): kuru HATA, plana girmez", rc == 1 and T.dur_of(R, lid)["durum"] == "HATA"
       and "eski W06 bant" in str(T.dur_of(R, lid)["neden"]), T.dur_of(R, lid))
    D = Duzen9(M, [ILAN9[0]]); D.kuru(lid)
    yol = f"{c}_W06_GENEL.jpg"; D.api.cdn_ayar[yol] = lambda b: T.yeniden_kodla(w06(c, "eski"))
    once = D.api.durum(lid)
    rc, R = D.yaz(lid)
    kk("FAIL yuklenen W06 bandi eski (CDN): HATA, geri alindi, ONCE ile birebir (alt metin dahil)",
       rc == 1 and T.dur_of(R, lid)["durum"] == "HATA" and "GERI ALINDI" in str(T.dur_of(R, lid)["neden"]) and D.api.durum(lid) == once,
       (T.dur_of(R, lid), D.api.durum(lid)[0][:4]))
    def kay3(b):   # bant 3 px asagi: tam kart eslesmesi (kucuk MSE) gecer, yalniz W06 bant kapisi yakalar (olcum: yeni MSE 822 > 50)
        im = Image.open(io.BytesIO(b)).convert("RGB"); bant = im.crop((0, 1990, 3000, 2150))
        im.paste(Image.new("RGB", (3000, 160), (244, 239, 233)), (0, 1990)); im.paste(bant, (0, 1993))
        o = io.BytesIO(); im.save(o, "JPEG", quality=85); return o.getvalue()
    D = Duzen9(M, [ILAN9[0]]); D.kuru(lid)
    D.api.cdn_ayar[yol] = lambda b: kay3(w06(c, "yeni"))
    once = D.api.durum(lid)
    rc, R = D.yaz(lid)
    nd = str(T.dur_of(R, lid)["neden"])
    kk("FAIL yuklenen W06 bandi 3 px kaymis (tam kart eslesmesi gecer): bant kapisi HATA, geri alindi, ONCE ile birebir",
       rc == 1 and T.dur_of(R, lid)["durum"] == "HATA" and "W06 bant" in nd and "W06_GENEL: MSE" not in nd and "GERI ALINDI" in nd
       and D.api.durum(lid) == once, (T.dur_of(R, lid), D.api.durum(lid)[0][:4]))
    D = Duzen9(M, [ILAN9[0]]); D.kuru(lid)
    rows = list(csv.DictReader(open(D.alt, encoding="utf-8"))); rows[0]["alt_text"] = "Baska kapak alt metni"
    with open(D.alt, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["ilan", "rank", "alt_text"]); w.writeheader(); w.writerows(rows)
    n0 = len(D.api.yazimlar); rc, R = D.yaz(lid)
    kk("FAIL plan sonrasi alt hedefi degisti: HATA, yazim yok", rc == 1 and "alt metin hedefi kuru plandan farkli" in str(T.dur_of(R, lid)["neden"])
       and len(D.api.yazimlar) == n0, T.dur_of(R, lid))
    D = Duzen9(M, [ILAN9[0]]); T.Sahte.ilan_ekle(D.api, lid, c); D.yedek_yaz(lid, c)   # 11'li canli galeri
    rc, R = D.kuru(lid)
    kk("FAIL 11'li canli galeri duzen 9'da: HATA (eski durum)", rc == 1 and T.dur_of(R, lid)["durum"] == "HATA"
       and "9 ve 1..9" in str(T.dur_of(R, lid)["neden"]), T.dur_of(R, lid))
    # --- Merkez 11 Ara inceleme (#132) ek testleri
    ilan_d = lambda D, l_=lid, c_=c: D.out / "ilanlar" / f"{l_}_{c_}"   # noqa: E731
    # ORTA-1: eski kartin CDN yedek dosyasi (yazimdan once) yaziliyor ve canli eski bayt; yazilamazsa yazim yok
    D = Duzen9(M, [ILAN9[0]]); oid4 = D.api.L[lid]["images"][3]["id"]; eb = D.api.cdn[f"cdn://{oid4}"]
    D.kuru(lid); rc, R = D.yaz(lid); yf = ilan_d(D) / "YEDEK_CDN" / f"r04_{oid4}.jpg"
    kk("ORTA-1 PASS: eski W06 CDN yedegi YEDEK_CDN/r04_<id>.jpg = canli eski bayt", rc == 0 and yf.is_file() and yf.read_bytes() == eb,
       (T.dur_of(R, lid), yf.is_file()))
    D = Duzen9(M, [ILAN9[0]]); D.kuru(lid)
    asil_wb = M.Path.write_bytes
    def wb_yok(self, b, _a=asil_wb):   # YEDEK_CDN dosyasi yazilamiyor (disk / izin)
        if self.parent.name == "YEDEK_CDN":
            raise OSError("sahte: yedek yazilamadi")
        return _a(self, b)
    M.Path.write_bytes = wb_yok
    try:
        rc, R = D.yaz(lid)
    finally:
        M.Path.write_bytes = asil_wb
    kk("ORTA-1 FAIL: eski kart CDN yedegi yazilamiyor -> HATA, yazim yok", rc == 1 and T.dur_of(R, lid)["durum"] == "HATA"
       and not D.api.yazimlar, (T.dur_of(R, lid), D.api.yazimlar[:2]))
    # ORTA-2: plan_damga ayni, plan icerigi degismis -> sha uyusmaz, DUR, istek yok
    D = Duzen9(M, [ILAN9[0]]); D.kuru(lid)
    P = json.loads((D.d / "PLAN.json").read_text()); P["girdiler"][lid]["halt"][1] = "Degistirilmis alt metin"
    (D.d / "PLAN.json").write_text(json.dumps(P)); n0 = D.api.calls
    r = dene(lambda: D.yaz(lid))
    kk("ORTA-2 FAIL: plan_damga ayni, plan icerigi degismis -> DUR (sha), istek yok", r[0] == "DUR" and "sha256" in r[1]
       and D.api.calls == n0 and not D.api.yazimlar, r)
    # ORTA-3 / ORTA-4: pilot raporu (tek ilan sarti, kapak kontrolu)
    D = Duzen9(M); ids2 = f"{ILAN9[0][0]},{ILAN9[1][0]}"; D.kuru(ids2)
    rc, R = D.yaz(ids2, ek=["--tek", lid]); PR = json.loads((D.out / "RAPOR.json").read_text())
    kp = (PR["ilanlar"][0] if PR.get("ilanlar") else {}).get("kapak") or {}
    kk("ORTA-4 PASS: pilot raporunda kapak once = sonra (kimlik, gorunum sha, kucuk resim sha)", rc == 0 and kp.get("once")
       and kp["once"] == kp.get("sonra") and all(kp["once"].get(x) for x in ("id", "sha", "kucuk_sha"))
       and kp["once"]["id"] == D.api.L[lid]["images"][0]["id"] and (ilan_d(D) / "KAPAK.json").is_file(), kp)
    (D.d / "PILOT.json").write_text(json.dumps(PR))
    def pilot_dene(pr, ad):
        (D.d / "P9.json").write_text(json.dumps(pr)); n0 = len(D.api.yazimlar)
        r = dene(lambda: D.yaz(ids2, ek=["--pilot-rapor", str(D.d / "P9.json"), "--pilot-onay", str(pr.get("kosu"))]))
        kk(f"FAIL pilot raporu {ad} -> DUR, yazim yok", isinstance(r, tuple) and r[0] == "DUR" and "pilot" in r[1]
           and len(D.api.yazimlar) == n0, r)
    il0 = PR["ilanlar"][0]
    pilot_dene(dict(PR, ilanlar=[il0, dict(il0, ilan=ILAN9[1][0])]), "iki ilan (ORTA-3 tek ilan sarti)")
    pilot_dene(dict(PR, ilanlar=[{k_: v_ for k_, v_ in il0.items() if k_ != "kapak"}]), "kapak kaydi yok (ORTA-4)")
    pilot_dene(dict(PR, ilanlar=[dict(il0, kapak=dict(il0["kapak"], sonra=dict(il0["kapak"]["sonra"], kucuk_sha="0" * 64)))]),
               "kapak kucuk resmi degismis (ORTA-4)")
    pilot_dene(dict(PR, ilanlar=[dict(il0, kapak=dict(il0["kapak"], sonra=dict(il0["kapak"]["sonra"], id=1)))]), "kapak kimligi degismis (ORTA-4)")
    pilot_dene(dict(PR, ilanlar=[dict(il0, kapak=dict(il0["kapak"], sonra=dict(il0["kapak"]["sonra"], sha="0" * 64)))]),
               "kapak tam boy gorunumu degismis (2. tur ORTA-1a)")
    rc, R = D.yaz(ids2, ek=["--pilot-rapor", str(D.d / "PILOT.json"), "--pilot-onay", str(PR.get("kosu"))])
    kk("pilot (kapak dogru) sonra toplu: ZATEN + PASS", [x["durum"] for x in R["ilanlar"]] == ["ZATEN", "PASS"], [x["durum"] for x in R["ilanlar"]])
    def iki_pilotlu():   # 2 ilan: pilot ILAN9[1] (--tek, PASS), sonra toplu yazimda ILAN9[0] once, ILAN9[1] ZATEN / DUR sonrasi KALAN
        D = Duzen9(M); D.kuru(ids2); D.yaz(ids2, ek=["--tek", ILAN9[1][0]])
        (D.d / "PILOT.json").write_text((D.out / "RAPOR.json").read_text())
        return D, (lambda: D.yaz(ids2, ek=["--pilot-rapor", str(D.d / "PILOT.json"), "--pilot-onay", "222"]))
    # ORTA-4: yazim sirasinda kapak kucuk resmi degisti -> HATA, BITTI yok, kosu DUR (sonraki ilan KALAN)
    D, toplu = iki_pilotlu(); kid = D.api.L[lid]["images"][0]["id"]
    say = [0]
    def kucuk_boz(b, say=say):
        say[0] += 1
        return b"570:" + hashlib.sha256(b).digest() if say[0] == 1 else b"570:degisti"
    D.api.kucuk_ayar[f"cdn://{kid}/570"] = kucuk_boz
    rc, R = toplu(); d1 = T.dur_of(R, ILAN9[1][0])
    kk("ORTA-4 FAIL: yazimda kapak kucuk resmi degisti -> HATA, BITTI yok, kosu DUR (sonraki ilan KALAN: kapak)", rc == 1
       and T.dur_of(R, lid)["durum"] == "HATA" and "kapak degisti" in str(T.dur_of(R, lid)["neden"])
       and d1["durum"] == "KALAN" and "kapak degisti" in str(d1["neden"]) and "kosu durdu" in str(d1["neden"])
       and not (D.out / "BITTI" / f"{lid}.json").exists(),
       (T.dur_of(R, lid), d1))
    # 2. tur ORTA-1b: yazim sirasinda tam boy kapak degisti (kucuk resim sabit) -> HATA, BITTI yok, kosu DUR
    D, toplu = iki_pilotlu(); kid = D.api.L[lid]["images"][0]["id"]
    D.api.kucuk_ayar[f"cdn://{kid}/570"] = lambda b: b"570:sabit"
    D.api.cdn_ayar[yol] = lambda b, D=D, kid=kid: (D.api.cdn.__setitem__(f"cdn://{kid}", b"tam boy degisti"), T.yeniden_kodla(b))[1]
    rc, R = toplu(); d1 = T.dur_of(R, ILAN9[1][0]); nd = str(T.dur_of(R, lid)["neden"])
    kk("2. tur ORTA-1b FAIL: yazimda tam boy kapak degisti -> HATA, BITTI yok, kosu DUR", rc == 1 and T.dur_of(R, lid)["durum"] == "HATA"
       and "kapak degisti" in nd and d1["durum"] == "KALAN" and "kosu durdu" in str(d1["neden"])
       and not (D.out / "BITTI" / f"{lid}.json").exists(), (T.dur_of(R, lid), d1))
    # 2. tur D1: yazim sonrasi kapak okunamiyor (CDN) -> ilan hedef durumda kalir, HATA "kapak okunamadi, ilan hedef durumda", DUR
    D, toplu = iki_pilotlu(); kid = D.api.L[lid]["images"][0]["id"]; n_ = [0]
    def kucuk_hata(b, n_=n_):
        n_[0] += 1
        if n_[0] > 1:
            raise OSError("sahte CDN 503 (kapak kucuk resim)")
        return b"570:" + hashlib.sha256(b).digest()
    D.api.kucuk_ayar[f"cdn://{kid}/570"] = kucuk_hata
    rc, R = toplu(); d1 = T.dur_of(R, ILAN9[1][0]); nd = str(T.dur_of(R, lid)["neden"]); h = hedef9(D, lid, c)
    kk("2. tur D1: yazim sonrasi kapak okunamadi -> HATA 'kapak okunamadi, ilan hedef durumda', ilan hedefte, BITTI yok, DUR",
       rc == 1 and T.dur_of(R, lid)["durum"] == "HATA" and "kapak okunamadi, ilan hedef durumda" in nd and not h
       and d1["durum"] == "KALAN" and "kosu durdu" in str(d1["neden"]) and not (D.out / "BITTI" / f"{lid}.json").exists()
       and "kapak okunamadi, ilan hedef durumda" in str(d1["neden"])   # 3. tur D2: DUR mesaji metni
       and "kapak okunamadi" in (D.out / "RAPOR.md").read_text(encoding="utf-8"), (T.dur_of(R, lid), d1, h))
    # 3. tur D1: kapak okunurken SystemExit (or. Etsy GET kota DUR) -> ayni rapor "kapak okunamadi", DUR; KAPAK.json + Drive kaydi (D3)
    D, toplu = iki_pilotlu(); kid = D.api.L[lid]["images"][0]["id"]; n_ = [0]
    def kucuk_dur(b, n_=n_):
        n_[0] += 1
        if n_[0] > 1:
            raise SystemExit("DUR: sahte kota tabani (kapak okumasi)")
        return b"570:" + hashlib.sha256(b).digest()
    D.api.kucuk_ayar[f"cdn://{kid}/570"] = kucuk_dur
    rclone = []
    asil_run = M.subprocess.run
    def sahte_run(argv, *a_, **k_):
        if argv and argv[0] == "rclone":
            kj = Path(argv[2]) / "KAPAK.json"
            rclone.append((argv[2], kj.exists() and "hata" in json.loads(kj.read_text(encoding="utf-8"))))
            class _R:
                returncode, stderr = 0, ""
            return _R()
        return asil_run(argv, *a_, **k_)
    M.subprocess.run = sahte_run
    try:
        rc, R = D.yaz(ids2, ek=["--pilot-rapor", str(D.d / "PILOT.json"), "--pilot-onay", "222", "--kayit-uzak", "gdrive:SAHTE/G9/1"])
    finally:
        M.subprocess.run = asil_run
    d1 = T.dur_of(R, ILAN9[1][0]); nd = str(T.dur_of(R, lid)["neden"]); h = hedef9(D, lid, c)
    kjl = sorted((D.out / "ilanlar").glob(f"{lid}_*/KAPAK.json"))   # yalniz bu ilanin kaydi (pilot ilaninin KAPAK.json'u da var; rglob sirasi isletim sistemine bagli)
    kj = json.loads(kjl[0].read_text(encoding="utf-8")) if len(kjl) == 1 else {}
    kk("3. tur D1: kapak okunurken SystemExit -> HATA 'kapak okunamadi, ilan hedef durumda' + SystemExit metni, BITTI yok, DUR metni",
       rc == 1 and T.dur_of(R, lid)["durum"] == "HATA" and "kapak okunamadi, ilan hedef durumda" in nd and "sahte kota tabani" in nd
       and not h and d1["durum"] == "KALAN" and "kapak okunamadi, ilan hedef durumda" in str(d1["neden"])
       and "kosu durdu" in str(d1["neden"]) and not (D.out / "BITTI" / f"{lid}.json").exists()
       and "sahte kota tabani" in str(kj.get("hata")), (T.dur_of(R, lid), d1, h, kj))
    kk("3. tur D3: kapak okunamadi dalinda KAPAK.json (hata) yazildiktan sonra Drive kaydi (rclone copy) cagrildi",
       any(v for _, v in rclone), rclone[-3:])
    # #138 DUSUK-1: yazim oncesi kota disi "DUR:" SystemExit -> HATA, yazim yok, kosu hemen durur (3 ardisik HATA beklenmez)
    D, toplu = iki_pilotlu(); kid = D.api.L[lid]["images"][0]["id"]; ny = len(D.api.yazimlar)
    def kucuk_kapi(b):
        raise SystemExit("DUR: sahte metin kapisi (yazim oncesi)")
    D.api.kucuk_ayar[f"cdn://{kid}/570"] = kucuk_kapi
    rc, R = toplu(); d1 = T.dur_of(R, ILAN9[1][0]); d0 = T.dur_of(R, lid)
    kk("#138 DUSUK-1 FAIL: yazim oncesi 'DUR:' SystemExit -> HATA, yazim yok, sonraki ilan KALAN (kosu durdu)",
       rc == 1 and d0["durum"] == "HATA" and "sahte metin kapisi" in str(d0["neden"]) and len(D.api.yazimlar) == ny
       and d1["durum"] == "KALAN" and "kosu durdu" in str(d1["neden"]), (d0, d1))
    D, toplu = iki_pilotlu(); kid = D.api.L[lid]["images"][0]["id"]; ny = len(D.api.yazimlar)
    def kucuk_http(b):
        raise SystemExit("HATA: GET sahte -> 404: yok")
    D.api.kucuk_ayar[f"cdn://{kid}/570"] = kucuk_http
    rc, R = toplu(); d1 = T.dur_of(R, ILAN9[1][0]); d0 = T.dur_of(R, lid)
    kk("#138 DUSUK-1 kapsam: 'HATA:' SystemExit (istek hatasi) -> HATA, yazim yok, kosu surer (sonraki ilan ZATEN; ardisik sayaci)",
       d0["durum"] == "HATA" and len(D.api.yazimlar) == ny and d1["durum"] == "ZATEN", (d0, d1))
    D, toplu = iki_pilotlu(); ny = len(D.api.yazimlar); asil_kk = D.api.kota_kapisi; n_ = [0]
    def kapi_dur(ne="is", n_=n_):
        n_[0] += 1
        if n_[0] == 1:
            raise SystemExit("DUR: sahte kapi (dongu, ilan basi)")
        return asil_kk(ne)
    D.api.kota_kapisi = kapi_dur
    rc, R = toplu(); d1 = T.dur_of(R, ILAN9[1][0]); d0 = T.dur_of(R, lid)
    kk("#138 DUSUK-1 FAIL: dongude (ilan basi) 'DUR:' SystemExit -> HATA, yazim yok, sonraki ilan KALAN (kosu durdu)",
       rc == 1 and d0["durum"] == "HATA" and "sahte kapi" in str(d0["neden"]) and len(D.api.yazimlar) == ny
       and d1["durum"] == "KALAN" and "kosu durdu" in str(d1["neden"]), (d0, d1))
    # #138 DUSUK-2: kapak okunamadi dalinda KAPAK.json yazilamiyor -> yine HATA 'kapak okunamadi', geri alma yok (ilan hedefte), DUR
    D, toplu = iki_pilotlu(); kid = D.api.L[lid]["images"][0]["id"]; n_ = [0]
    def kucuk_hata2(b, n_=n_):
        n_[0] += 1
        if n_[0] > 1:
            raise OSError("sahte CDN 503 (kapak kucuk resim)")
        return b"570:" + hashlib.sha256(b).digest()
    D.api.kucuk_ayar[f"cdn://{kid}/570"] = kucuk_hata2
    asil_yj = M.yaz_json
    def yj_boz(yol, v, *a_, **k_):
        if Path(yol).name == "KAPAK.json" and isinstance(v, dict) and "hata" in v:
            raise OSError("sahte disk dolu (KAPAK.json)")
        return asil_yj(yol, v, *a_, **k_)
    M.yaz_json = yj_boz
    try:
        rc, R = toplu()
    finally:
        M.yaz_json = asil_yj
    d1 = T.dur_of(R, ILAN9[1][0]); nd = str(T.dur_of(R, lid)["neden"]); h = hedef9(D, lid, c)
    kk("#138 DUSUK-2 FAIL: kapak okunamadi + KAPAK.json yazilamiyor -> HATA 'kapak okunamadi', geri alma yok (ilan hedefte), DUR",
       rc == 1 and T.dur_of(R, lid)["durum"] == "HATA" and "kapak okunamadi, ilan hedef durumda" in nd and "GERI ALINDI" not in nd
       and not h and d1["durum"] == "KALAN" and "kosu durdu" in str(d1["neden"]) and not (D.out / "BITTI" / f"{lid}.json").exists(),
       (T.dur_of(R, lid), d1, h))
    # 3. tur D3: istek tahmininde kapak terimi (kapak_imza once + sonra: 2 x 2 x (C - 1)) en kotu toplamda
    asil_c = M.CDN_TEKRAR
    try:
        t1 = M.istek_tahmini(7); M.CDN_TEKRAR = asil_c + 1; t2 = M.istek_tahmini(7)
    finally:
        M.CDN_TEKRAR = asil_c
    kk("3. tur D3: istek tahmini kapak = 4 x (1 + KAPAK_EK_OKUMA) x CDN_TEKRAR (once + sonra, tam boy + kucuk, koken ek okumalari) ve en kotu toplama girer (C+1 farki = 2k + 4 x (1 + KAPAK_EK_OKUMA))",
       t1["kapak"] == 4 * (1 + M.KAPAK_EK_OKUMA) * asil_c and t2["yaz_en_kotu"] - t1["yaz_en_kotu"] == 2 * 7 + 4 * (1 + M.KAPAK_EK_OKUMA), (t1, t2))
    # ---- 12 Ara (kapak kapisi karari): yalniz KOKEN (ETag + Last-Modified) yanitlar karsilastirilir; turev atlanir (en cok 3 ek okuma, >= 60 sn)
    class Uyku:
        def __init__(self):
            self.say, self.asil = [], M.time.sleep
        def __enter__(self):
            M.time.sleep = lambda x=0, *_: self.say.append(x); return self
        def __exit__(self, *_):
            M.time.sleep = self.asil
    def bk(u):   # kapak beklemeleri (>= KAPAK_BEKLE sn); CDN yeniden deneme uykulari (0) sayilmaz
        return [x for x in u.say if x >= M.KAPAK_BEKLE]
    def kapak_url(D, ln=None):
        kid = D.api.L[ln or lid]["images"][0]["id"]
        return f"cdn://{kid}", f"cdn://{kid}/570", kid
    # PASS: sonra okumasi CDN turevi (basliksiz, farkli bayt) -> atlanir, ek okumada koken yanit once ile ayni -> PASS, 1 bekleme
    D, toplu = iki_pilotlu(); tu, ku, kid = kapak_url(D)
    D.api.turev[tu] = {2}; D.api.turev[ku] = {2}
    with Uyku() as u:
        rc, R = toplu()
    kj = json.loads((D.out / "ilanlar" / f"{lid}_{c}" / "KAPAK.json").read_text()); h = hedef9(D, lid, c)
    kk("kapak PASS: sonra okumasi CDN turevi atlandi, ek okumada koken yanit once ile ayni -> PASS, BITTI var, 1 bekleme (KAPAK_BEKLE)",
       rc == 0 and T.dur_of(R, lid)["durum"] == "PASS" and (D.out / "BITTI" / f"{lid}.json").exists() and not h
       and M.kapak_esit(kj["once"], kj["sonra"]) and len(bk(u)) == 1
       and [x["koken"] for x in kj["sonra"]["iz"]] == [False, False, True, True] and all(x["koken"] for x in kj["once"]["iz"]),
       (T.dur_of(R, lid), kj, u.say, h))
    # FAIL: hic koken yanit yok (ilk okuma + 3 ek okuma hep turev) -> HATA, BITTI yok, kosu DUR; tam 3 bekleme
    D, toplu = iki_pilotlu(); tu, ku, kid = kapak_url(D)
    D.api.turev[tu] = set(range(2, 2 + 1 + M.KAPAK_EK_OKUMA))   # sonra okumasinin tum okumalari turev
    with Uyku() as u:
        rc, R = toplu()
    d1 = T.dur_of(R, ILAN9[1][0]); nd = str(T.dur_of(R, lid)["neden"])
    kk("kapak FAIL: hic koken yanit yok -> HATA 'koken (ETag + Last-Modified) yanit gelmedi', ilan hedefte, BITTI yok, kosu DUR, KAPAK_EK_OKUMA bekleme",
       rc == 1 and T.dur_of(R, lid)["durum"] == "HATA" and "koken (ETag + Last-Modified) yanit gelmedi" in nd and "kapak okunamadi, ilan hedef durumda" in nd
       and not hedef9(D, lid, c) and d1["durum"] == "KALAN" and not (D.out / "BITTI" / f"{lid}.json").exists() and len(bk(u)) == M.KAPAK_EK_OKUMA, (T.dur_of(R, lid), d1, u.say))
    # her okuma sirayla farkli baglanti adiyla (PIN_SIRA): once + sonra(None, zone1, zone2, None) -> koken yanitta durur
    D, toplu = iki_pilotlu(); tu, ku, kid = kapak_url(D); D.api.turev[tu] = {2, 3, 4}
    rc, R = toplu()
    kk("kapak: ek okumalar PIN_SIRA'daki baglanti adlariyla sirayla (None, zone1, zone2, None), 4. sonra okumada koken -> PASS",
       rc == 0 and D.api.pinler[tu] == [None, None, "zone1.i.etsystatic.com", "zone2.i.etsystatic.com", None], D.api.pinler[tu])
    # FAIL: koken yanit once'tan farkli (tam boy) -> HATA (degisti), ek okuma yok (turev degil, gercek fark)
    D, toplu = iki_pilotlu(); tu, ku, kid = kapak_url(D)
    D.api.kanca[tu] = lambda n, D=D, kid=kid: D.api.cdn.__setitem__(f"cdn://{kid}", b"tam boy degisti") if n == 2 else None
    with Uyku() as u:
        rc, R = toplu()
    kk("kapak FAIL: koken yanit once'tan farkli (tam boy) -> HATA 'kapak degisti', BITTI yok, ek okuma / bekleme yok",
       rc == 1 and "kapak degisti" in str(T.dur_of(R, lid)["neden"]) and not (D.out / "BITTI" / f"{lid}.json").exists() and not bk(u), T.dur_of(R, lid))
    # (a) Merkez 12 Ara: yalniz zaman damgasi farki (Etsy yazim yan etkisi) HATA degil; damga iz'e 'bilgi' olarak yazilir
    D, toplu = iki_pilotlu(); tu, ku, kid = kapak_url(D)
    D.api.kanca[tu] = lambda n, D=D, kid=kid: D.api.meta_ek.__setitem__(kid, dict(created_timestamp=1, creation_tsz=1)) if n == 1 else None
    rc, R = toplu(); kj = json.loads((D.out / "ilanlar" / f"{lid}_{c}" / "KAPAK.json").read_text())
    kk("kapak PASS: yalniz zaman damgasi (created_timestamp / creation_tsz) farkli, kimlik + sha'lar + ETag/LM + kalan ust veri ayni -> PASS, damga farki kayitta",
       rc == 0 and T.dur_of(R, lid)["durum"] == "PASS" and (D.out / "BITTI" / f"{lid}.json").exists()
       and kj["once"]["damga"] != kj["sonra"]["damga"] and kj["once"]["meta"] == kj["sonra"]["meta"] and "created_timestamp" not in kj["sonra"]["meta"], kj)
    # FAIL: kalan API ust verisi (full_width) farkli -> HATA (sha ayni), BITTI yok
    D, toplu = iki_pilotlu(); tu, ku, kid = kapak_url(D)
    D.api.kanca[tu] = lambda n, D=D, kid=kid: D.api.meta_ek.__setitem__(kid, dict(full_width=2000)) if n == 1 else None
    rc, R = toplu(); nd = str(T.dur_of(R, lid)["neden"]); kj = json.loads((D.out / "ilanlar" / f"{lid}_{c}" / "KAPAK.json").read_text())
    kk("kapak FAIL: API gorsel ust verisi (full_width) farkli (sha'lar ayni) -> HATA 'kapak degisti', BITTI yok", rc == 1 and "kapak degisti" in nd
       and kj["once"]["sha"] == kj["sonra"]["sha"] and kj["once"]["meta"] != kj["sonra"]["meta"] and not (D.out / "BITTI" / f"{lid}.json").exists(), (nd, kj))
    # FAIL: koken ETag farkli (bayt ayni) -> HATA
    D, toplu = iki_pilotlu(); tu, ku, kid = kapak_url(D)
    D.api.etag_fn[tu] = lambda n: '"e"' if n == 1 else '"f"'
    rc, R = toplu(); nd = str(T.dur_of(R, lid)["neden"])
    kk("kapak FAIL: koken ETag once'tan farkli (kimlik, sha, ust veri ayni) -> HATA 'kapak degisti', BITTI yok", rc == 1 and "kapak degisti" in nd
       and not (D.out / "BITTI" / f"{lid}.json").exists(), nd)
    # kapak_esit birim: her alan tek basina farkliysa FAIL; iz karsilastirmaya girmez
    k0_ = dict(id=5, meta=dict(created_timestamp=7, full_width=3000), sha="a", kucuk_sha="b", iz=[1])
    kk("kapak_esit: ETag / Last-Modified (basliklar) farki -> False; damga farki -> True",
       not M.kapak_esit(dict(k0_, basliklar={"url_fullxfull": ["a", "b"]}), dict(k0_, basliklar={"url_fullxfull": ["a", "c"]}))
       and M.kapak_esit(dict(k0_, damga=dict(created_timestamp=1)), dict(k0_, damga=dict(created_timestamp=2))))
    kk("kapak_esit: id / ust veri / tam boy sha / kucuk sha farki -> False; yalniz iz farki -> True",
       M.kapak_esit(k0_, dict(k0_, iz=[2, 3])) and not M.kapak_esit(k0_, dict(k0_, id=6)) and not M.kapak_esit(k0_, dict(k0_, meta=dict(created_timestamp=8, full_width=3000)))
       and not M.kapak_esit(k0_, dict(k0_, sha="x")) and not M.kapak_esit(k0_, dict(k0_, kucuk_sha="x")), k0_)
    # koken olcutu: yalniz ETag / yalniz Last-Modified / ikisi / yok -> turev sayilir; gercek CDN yanit basliklari buyuk-kucuk harf fark etmez
    import urllib.request as _ur
    class _Y:
        headers = {"ETag": '"a"', "Last-Modified": "Sat, 28 Nov 2026 17:13:25 GMT"}
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self): return b"x"
    _asil = _ur.urlopen
    _ur.urlopen = lambda *a, **k_: _Y()
    try:
        _b, _h = M._il_al("http://sahte/x.jpg", None)
    finally:
        _ur.urlopen = _asil
    _cagri = []; _asil_il = M._il_al
    def _il_sahte(url, pin=None):
        _cagri.append((url, pin))
        if pin == "bozuk.i.etsystatic.com":
            raise OSError("baglanti yok")
        return b"x", {}
    M._il_al = _il_sahte
    try:
        M.cdn_h("https://i.etsystatic.com/a.jpg", "zone1.i.etsystatic.com"); M.cdn_h("https://baska.example/a.jpg", "zone1.i.etsystatic.com")
        M.cdn_h("https://i.etsystatic.com/a.jpg", None); M.cdn_h("https://i.etsystatic.com/a.jpg", "bozuk.i.etsystatic.com")
    finally:
        M._il_al = _asil_il
    kk("cdn_h: pin yalniz Etsy gorsel adinda kullanilir; pin yoksa normal; pin baglantisi basarisizsa normal yola duser",
       _cagri == [("https://i.etsystatic.com/a.jpg", "zone1.i.etsystatic.com"), ("https://baska.example/a.jpg", None), ("https://i.etsystatic.com/a.jpg", None),
                  ("https://i.etsystatic.com/a.jpg", "bozuk.i.etsystatic.com"), ("https://i.etsystatic.com/a.jpg", None)], _cagri)
    kk("koken: yalniz ETag / yalniz Last-Modified / yok / None -> turev; ikisi birlikte -> koken; gercek yanit basliklari (ETag, Last-Modified) kucuk harfe cevrilir",
       not M.kokenmi({"etag": "a"}) and not M.kokenmi({"last-modified": "x"}) and not M.kokenmi({}) and not M.kokenmi(None)
       and M.kokenmi({"etag": "a", "last-modified": "x"}) and M.kokenmi(_h) and set(_h) == {"etag", "last-modified"}, _h)
    # kapak_imza: ETag / Last-Modified degerleri iz'e yazilir; API ust verisi bos -> HATA (kapi sessizce zayiflamaz)
    D = Duzen9(M, [ILAN9[0]]); x0 = D.api.L[lid]["images"][0]; g0 = M.G.galeri(D.api, lid)[0]
    ki = M.kapak_imza(D.api, lid, g0)
    kk("kapak_imza: iz'de etag + son_degisim (Last-Modified) degerleri", all(z.get("etag") == '"e"' and z.get("son_degisim", "").startswith("Sat") for z in ki["iz"]), ki["iz"])
    try:
        M.kapak_imza(D.api, lid, dict(listing_image_id=x0["id"], url_fullxfull=g0["url_fullxfull"], url_570xN=g0["url_570xN"]))
        bos = "HATA verilmedi"
    except M.Geri as e_:
        bos = str(e_)
    kk("kapak_imza FAIL: API gorsel ust verisi bos -> HATA", "ust verisi bos" in bos, bos)
    D, toplu = iki_pilotlu(); tu, ku, kid = kapak_url(D); D.api.meta_ek[kid] = dict(created_timestamp=None, full_width=None, full_height=None); ny = len(D.api.yazimlar)
    rc, R = toplu()
    kk("kapak FAIL: yazim oncesi okumada ust veri bos -> HATA, yazim yok", rc == 1 and "ust verisi bos" in str(T.dur_of(R, lid)["neden"]) and len(D.api.yazimlar) == ny, T.dur_of(R, lid))
    # ---- YALNIZ DOGRULAMA (--dogrula-kapak): kapak kapisinda HATA verip hedef durumda kalmis ilan; kod BITTI yazar
    def dogrula_hazirla():
        D, toplu = iki_pilotlu(); tu, ku, kid = kapak_url(D)
        D.api.kucuk_ayar[ku] = sayacli({2})   # sonra okumasi koken ama farkli: kapak kapisinda HATA, ilan hedef durumda
        rc, R = toplu(); assert T.dur_of(R, lid)["durum"] == "HATA" and "kapak degisti" in str(T.dur_of(R, lid)["neden"]), T.dur_of(R, lid)
        onceki = D.d / "onceki"; shutil.copytree(D.out / "ilanlar", onceki)
        D.out = D.d / "out2"; D.api.kucuk_ayar.pop(ku, None)
        return D, onceki, kid
    def sayacli(hangi_bozuk):
        n_ = [0]
        def f(b, n_=n_):
            n_[0] += 1
            return b"570:degisti" if n_[0] in hangi_bozuk else b"570:" + hashlib.sha256(b).digest()
        return f
    def dogrula(D, onceki, ek=()):
        a = D.arg(["--ilanlar", lid, "--plan", str(D.d / "PLAN.json"), "--plan-damga", D.damga, "--kosu", "333",
                   "--dogrula-kapak", str(onceki)] + list(ek))
        rc = D.M.sonlandir(D.api, T.SHOP, a); D.esitle()
        return rc, json.loads((D.out / "RAPOR.json").read_text())
    D, onceki, kid = dogrula_hazirla(); ny = len(D.api.yazimlar)
    rc, R = dogrula(D, onceki); bp = D.out / "BITTI" / f"{lid}.json"
    kk("dogrula PASS: hedef durum + kapak koken okumada once ile ayni (kimlik, ust veri, sha'lar) -> PASS, BITTI kaydini KOD yazdi, Etsy'ye yazim yok, mod dogrula",
       rc == 0 and T.dur_of(R, lid)["durum"] == "PASS" and bp.exists() and len(D.api.yazimlar) == ny and R["mod"] == "dogrula"
       and json.loads(bp.read_text()).get("dogrulama", {}).get("mod") == "kapak_koken", (T.dur_of(R, lid), len(D.api.yazimlar), ny))
    (D.durum / "BITTI").mkdir(parents=True, exist_ok=True); shutil.copy(bp, D.durum / "BITTI" / f"{lid}.json")
    D.out = D.d / "out3"; rc, R = D.yaz(lid)
    kk("dogrula PASS: kodun yazdigi BITTI kaydi sonraki yazim kosusunda ZATEN (birebir) verir", rc == 0 and T.dur_of(R, lid)["durum"] == "ZATEN",
       T.dur_of(R, lid))
    D, onceki, kid = dogrula_hazirla()   # eski kayit bicimi (once'ta ust veri yok): yedekten rank 1 ile karsilastirilir, PASS
    kj_ = onceki / f"{lid}_{c}" / "KAPAK.json"; kd_ = json.loads(kj_.read_text()); kd_["once"].pop("meta"); kd_["once"].pop("iz"); kj_.write_text(json.dumps(kd_))
    rc, R = dogrula(D, onceki)
    kk("dogrula PASS: eski kayit bicimi (ust veri yok) -> yedekten rank 1 ile karsilastirma, PASS", rc == 0 and T.dur_of(R, lid)["durum"] == "PASS", T.dur_of(R, lid))
    D, onceki, kid = dogrula_hazirla(); D.api.kucuk_ayar[f"cdn://{kid}/570"] = lambda b: b"570:hep-farkli"
    rc, R = dogrula(D, onceki)
    kk("dogrula FAIL: koken yanit once'tan farkli (kucuk) -> HATA, BITTI yok", rc == 1 and T.dur_of(R, lid)["durum"] == "HATA"
       and not (D.out / "BITTI" / f"{lid}.json").exists() and "kapak dogrulanamadi" in str(T.dur_of(R, lid)["neden"]), T.dur_of(R, lid))
    D, onceki, kid = dogrula_hazirla(); D.api.kucuk_ayar[f"cdn://{kid}/570"] = lambda b, o=D.api.cdn[f"cdn://{kid}"]: b"570:" + hashlib.sha256(o).digest()
    D.api.cdn[f"cdn://{kid}"] = b"tam boy yalniz bu degisti"
    rc, R = dogrula(D, onceki)
    kk("dogrula FAIL: yalniz tam boy sha farkli (kucuk, kimlik, ust veri ayni) -> HATA, BITTI yok", rc == 1 and "kapak dogrulanamadi" in str(T.dur_of(R, lid)["neden"])
       and not (D.out / "BITTI" / f"{lid}.json").exists(), T.dur_of(R, lid))
    D, onceki, kid = dogrula_hazirla()   # eski kayit + yedekte gorseller rank sirasinda degil: rank 1 secilir (dosya sirasina guvenilmez)
    kj_ = onceki / f"{lid}_{c}" / "KAPAK.json"; kd_ = json.loads(kj_.read_text()); kd_["once"].pop("meta"); kd_["once"].pop("iz"); kj_.write_text(json.dumps(kd_))
    yj = D.yedek / f"{lid}_{c}" / "GALERI.json"; yd_ = json.loads(yj.read_text())
    yd_["gorseller"] = [dict(rank=2, listing_image_id=1, full_width=1, full_height=1), dict(rank=1, listing_image_id=kid, full_width=3000, full_height=2250)]
    yj.write_text(json.dumps(yd_))
    rc, R = dogrula(D, onceki)
    kk("dogrula PASS: eski kayit, yedekte gorseller rank sirasinda degil -> rank 1 boyutlariyla karsilastirma", rc == 0 and T.dur_of(R, lid)["durum"] == "PASS", T.dur_of(R, lid))
    D, onceki, kid = dogrula_hazirla(); D.api.turev[f"cdn://{kid}"] = "hep"
    with Uyku() as u:
        rc, R = dogrula(D, onceki)
    kk("dogrula FAIL: hic koken yanit yok (hep turev) -> HATA, BITTI yok, KAPAK_EK_OKUMA ek okuma", rc == 1 and "koken (ETag + Last-Modified) yanit gelmedi" in str(T.dur_of(R, lid)["neden"])
       and not (D.out / "BITTI" / f"{lid}.json").exists() and len(bk(u)) == M.KAPAK_EK_OKUMA, (T.dur_of(R, lid), u.say))
    D, onceki, kid = dogrula_hazirla(); D.api.meta_ek[kid] = dict(created_timestamp=1, creation_tsz=1)
    rc, R = dogrula(D, onceki); bj = json.loads((D.out / "BITTI" / f"{lid}.json").read_text()) if (D.out / "BITTI" / f"{lid}.json").exists() else {}
    kk("dogrula PASS: yalniz zaman damgasi farkli (12 Ara 4570113675) -> PASS, BITTI kaydini KOD yazdi, damga farki kayitta", rc == 0 and T.dur_of(R, lid)["durum"] == "PASS"
       and bj.get("dogrulama", {}).get("damga_fark"), (T.dur_of(R, lid), bj))
    D, onceki, kid = dogrula_hazirla(); D.api.etag_fn[f"cdn://{kid}"] = lambda n: '"baska"'
    rc, R = dogrula(D, onceki)
    kk("dogrula FAIL: koken ETag once'tan farkli (kimlik, sha, ust veri ayni) -> HATA, BITTI yok", rc == 1 and "ETag/LM esit False" in str(T.dur_of(R, lid)["neden"])
       and not (D.out / "BITTI" / f"{lid}.json").exists(), T.dur_of(R, lid))
    D, onceki, kid = dogrula_hazirla(); D.api.meta_ek[kid] = dict(full_width=2000)
    rc, R = dogrula(D, onceki)
    kk("dogrula FAIL: API gorsel ust verisi (full_width) once'tan farkli -> HATA, BITTI yok", rc == 1 and "ust veri esit False" in str(T.dur_of(R, lid)["neden"])
       and not (D.out / "BITTI" / f"{lid}.json").exists(), T.dur_of(R, lid))
    D, onceki, kid = dogrula_hazirla()
    kj_ = onceki / f"{lid}_{c}" / "KAPAK.json"; kd_ = json.loads(kj_.read_text()); kd_["once"]["id"] = kid + 1; kj_.write_text(json.dumps(kd_))
    rc, R = dogrula(D, onceki)
    kk("dogrula FAIL: kapak kimligi KAPAK.json once'tan farkli -> HATA, BITTI yok", rc == 1 and "kapak kimligi" in str(T.dur_of(R, lid)["neden"])
       and not (D.out / "BITTI" / f"{lid}.json").exists(), T.dur_of(R, lid))
    D, onceki, kid = dogrula_hazirla(); D.api.L[lid]["images"][4]["alt"] = "baska alt"
    rc, R = dogrula(D, onceki)
    kk("dogrula FAIL: canli alt metin hedeften farkli -> HATA, BITTI yok", rc == 1 and "canli alt metinler hedeften farkli" in str(T.dur_of(R, lid)["neden"])
       and not (D.out / "BITTI" / f"{lid}.json").exists(), T.dur_of(R, lid))
    # ---- (b) Merkez 12 Ara: salt okuma ON KOSUSU (KAPAK_ON/<ilan>.json) + yazim kosusunda kayit kullanimi
    def on_calis(D, ids_, aralik="1234", ek=()):
        a = D.arg(["--ilanlar", ids_, "--plan", str(D.d / "PLAN.json"), "--plan-damga", D.damga, "--kosu", "444", "--kapak-on-al", "--on-aralik", aralik] + list(ek))
        rc = D.M.sonlandir(D.api, T.SHOP, a); D.esitle()
        return rc, json.loads((D.out / "RAPOR.json").read_text())
    def kayitli():
        D = Duzen9(M); ids2 = f"{ILAN9[0][0]},{ILAN9[1][0]}"; D.kuru(ids2); ny_ = len(D.api.yazimlar)
        rc_, R_ = on_calis(D, ids2); on = D.d / "on"; shutil.copytree(D.out / "KAPAK_ON", on)
        assert rc_ == 0 and len(D.api.yazimlar) == ny_, (rc_, R_)
        return D, ids2, on, f"cdn://{D.api.L[lid]['images'][0]['id']}", f"cdn://{D.api.L[lid]['images'][0]['id']}/570"
    def yaz_on(D, ids2, on):
        return D.yaz(ids2, ek=["--tek", lid, "--kapak-on-kayit", str(on)])
    D = Duzen9(M); ids2 = f"{ILAN9[0][0]},{ILAN9[1][0]}"; D.kuru(ids2); ny = len(D.api.yazimlar)
    rc, R = on_calis(D, ids2); rj = json.loads((D.out / "KAPAK_ON" / f"{lid}.json").read_text())
    kk("on kosu PASS: salt okuma (Etsy'ye yazim yok), KAPAK_ON/<ilan>.json damgali koken imza (ETag + Last-Modified) + ts + deneme 1",
       rc == 0 and len(D.api.yazimlar) == ny and abs(rj["ts"] - time.time()) < 600 and rj["deneme"] == 1 and rj["once"]["basliklar"]["url_fullxfull"][0] == '"e"'
       and (D.out / "KAPAK_ON" / f"{ILAN9[1][0]}.json").exists(), (rc, rj))
    D = Duzen9(M); D.kuru(lid); tu, ku, kid = kapak_url(D); D.api.turev[tu] = set(range(1, 2 + M.KAPAK_EK_OKUMA))   # 1. deneme tamami turev
    with Uyku() as u:
        rc, R = on_calis(D, lid)
    rj = json.loads((D.out / "KAPAK_ON" / f"{lid}.json").read_text())
    kk("on kosu: 1. deneme koken yanit yok -> aralik (on_aralik) beklenir, 2. denemede koken -> kayit deneme 2", rc == 0 and rj["deneme"] == 2 and u.say.count(1234.0) == 1, (rj.get("deneme"), u.say))
    D = Duzen9(M); D.kuru(lid); tu, ku, kid = kapak_url(D); D.api.turev[tu] = "hep"
    with Uyku() as u:
        rc, R = on_calis(D, lid)
    kk("on kosu FAIL: hic koken yanit yok -> en cok ON_DENEME deneme (5 aralik beklemesi), kayit YOK, HATA", rc == 1 and not (D.out / "KAPAK_ON" / f"{lid}.json").exists()
       and u.say.count(1234.0) == M.ON_DENEME - 1 and "yanit gelmedi" in str(T.dur_of(R, lid)["neden"]), (u.say.count(1234.0), T.dur_of(R, lid)))
    D = Duzen9(M); D.kuru(lid); D.api.L[lid]["state"] = "draft"
    rc, R = on_calis(D, lid)
    kk("on kosu FAIL: canli durum kuru plandan farkli (state) -> HATA, kayit yok", rc == 1 and not (D.out / "KAPAK_ON" / f"{lid}.json").exists()
       and "kuru plandan farkli" in str(T.dur_of(R, lid)["neden"]), T.dur_of(R, lid))
    D = Duzen9(M); D.kuru(lid)
    kapilar = [dene(lambda ek=ek: D.arg(["--ilanlar", lid, "--kapak-on-al", "--plan", "p", "--plan-damga", "1_a"] + ek)) for ek in
               (["--kuru"], ["--confirm", "GALERI_API"], ["--dogrula-kapak", "x"], ["--kapak-on-kayit", "x"], ["--on-deneme", "7"])] \
        + [dene(lambda: D.arg(["--ilanlar", lid, "--kapak-on-al"])), dene(lambda: D.arg(["--ilanlar", lid, "--kuru", "--kapak-on-kayit", "x"]))]
    kk("on kosu kapilari: --kuru / --confirm / --dogrula-kapak / --kapak-on-kayit / on-deneme 7 / planksiz ve --kuru + --kapak-on-kayit -> DUR",
       all(isinstance(x, tuple) and x[0] == "DUR" for x in kapilar), kapilar)
    # yazim kosusu on kaydi kullanir
    D, ids2, on, tu, ku = kayitli(); rec = json.loads((on / f"{lid}.json").read_text())["once"]
    rc, R = yaz_on(D, ids2, on); kj = json.loads((D.out / "ilanlar" / f"{lid}_{c}" / "KAPAK.json").read_text())
    kk("yazim + on kayit PASS: once = on kayit imzasi (ETag/LM, sha'lar, damgali), hizli dogrulama, sonra okumasi ayni -> PASS, BITTI var",
       rc == 0 and T.dur_of(R, lid)["durum"] == "PASS" and (D.out / "BITTI" / f"{lid}.json").exists() and kj["once"]["basliklar"] == rec["basliklar"]
       and kj["once"]["on_kayit_ts"] and kj["once"]["hizli"] and kj["sonra"]["basliklar"] == rec["basliklar"], (T.dur_of(R, lid), kj))
    D, ids2, on, tu, ku = kayitli(); (on / f"{lid}.json").unlink(); ny = len(D.api.yazimlar)
    rc, R = yaz_on(D, ids2, on)
    kk("yazim + on kayit FAIL: kayit yok -> HATA 'on kaydi yok', Etsy'ye yazim yok", rc == 1 and "on kaydi yok" in str(T.dur_of(R, lid)["neden"]) and len(D.api.yazimlar) == ny, T.dur_of(R, lid))
    D, ids2, on, tu, ku = kayitli(); yj_ = on / f"{lid}.json"; rj_ = json.loads(yj_.read_text()); rj_["ts"] = int(time.time()) - M.ON_OMUR - 60; yj_.write_text(json.dumps(rj_)); ny = len(D.api.yazimlar)
    rc, R = yaz_on(D, ids2, on)
    kk("yazim + on kayit FAIL: kayit 24 saatten eski -> HATA, Etsy'ye yazim yok", rc == 1 and "eski" in str(T.dur_of(R, lid)["neden"]) and len(D.api.yazimlar) == ny, T.dur_of(R, lid))
    D, ids2, on, tu, ku = kayitli(); yj_ = on / f"{lid}.json"; rj_ = json.loads(yj_.read_text()); rj_["once"]["meta"]["full_width"] = 1; yj_.write_text(json.dumps(rj_)); ny = len(D.api.yazimlar)
    rc, R = yaz_on(D, ids2, on)
    kk("yazim + on kayit FAIL: canli API ust verisi kayittan farkli -> HATA 'on kaydindan farkli', yazim yok", rc == 1 and "on kaydindan farkli" in str(T.dur_of(R, lid)["neden"]) and len(D.api.yazimlar) == ny, T.dur_of(R, lid))
    D, ids2, on, tu, ku = kayitli(); yj_ = on / f"{lid}.json"; rj_ = json.loads(yj_.read_text()); rj_["once"]["id"] += 1; yj_.write_text(json.dumps(rj_)); ny = len(D.api.yazimlar)
    rc, R = yaz_on(D, ids2, on)
    kk("yazim + on kayit FAIL: kapak kimligi kayittan farkli -> HATA, yazim yok", rc == 1 and "on kaydindan farkli" in str(T.dur_of(R, lid)["neden"]) and len(D.api.yazimlar) == ny, T.dur_of(R, lid))
    D, ids2, on, tu, ku = kayitli(); D.api.etag_fn[tu] = lambda n: '"baska"'; ny = len(D.api.yazimlar)
    rc, R = yaz_on(D, ids2, on)
    kk("yazim + on kayit FAIL: yazimdan hemen onceki koken okumada ETag kayittan farkli -> HATA, yazim yok", rc == 1 and "on kaydindan farkli" in str(T.dur_of(R, lid)["neden"]) and len(D.api.yazimlar) == ny, T.dur_of(R, lid))
    D, ids2, on, tu, ku = kayitli(); D.api.cdn[f"cdn://{rec['id']}"] = b"tam boy baska"; ny = len(D.api.yazimlar)
    rc, R = yaz_on(D, ids2, on)
    kk("yazim + on kayit FAIL: yazimdan hemen onceki koken okumada sha kayittan farkli (ETag ayni) -> HATA, yazim yok", rc == 1 and "on kaydindan farkli" in str(T.dur_of(R, lid)["neden"]) and len(D.api.yazimlar) == ny, T.dur_of(R, lid))
    D, ids2, on, tu, ku = kayitli(); D.api.turev[tu] = {D.api._hn.get(tu, 0) + 1}; D.api.turev[ku] = {D.api._hn.get(ku, 0) + 1}
    rc, R = yaz_on(D, ids2, on)
    kk("yazim + on kayit PASS: yazimdan hemen onceki okuma CDN turevi (ETag'siz) -> yalniz kimlik + API ust verisi karsilastirilir, PASS (yazim sonrasi koken okuma kapisi sürer)",
       rc == 0 and T.dur_of(R, lid)["durum"] == "PASS", T.dur_of(R, lid))
    # takip (Merkez 12 Ara): on kayit ts gelecekte / baska plan_damga / baska cift -> yazim yok; on kosu sure butcesi; betikte on kayit zorunlulugu
    def kayit_boz(ad, f, beklenen, aciklama):
        D, ids2, on, tu, ku = kayitli(); yj_ = on / f"{lid}.json"; rj_ = json.loads(yj_.read_text()); f(rj_); yj_.write_text(json.dumps(rj_)); ny = len(D.api.yazimlar)
        rc, R = yaz_on(D, ids2, on)
        kk(ad, rc == 1 and beklenen in str(T.dur_of(R, lid)["neden"]) and len(D.api.yazimlar) == ny, T.dur_of(R, lid))
    kayit_boz("yazim + on kayit FAIL: kayit ts'si gelecekte -> HATA, yazim yok", lambda r_: r_.update(ts=int(time.time()) + 3600), "eski ya da damgasiz", "")
    kayit_boz("yazim + on kayit FAIL: kayit baska plan_damga icin -> HATA, yazim yok", lambda r_: r_.update(plan_damga="1_aaaaaaaaaaaa"), "baska plan / cift", "")
    kayit_boz("yazim + on kayit FAIL: kayit baska cift icin -> HATA, yazim yok", lambda r_: r_.update(cift="ARIES_ARIES"), "baska plan / cift", "")
    D = Duzen9(M); D.kuru(lid)
    with Uyku() as u:
        rc, R = on_calis(D, lid, ek=["--t0", str(time.time() - 7200)])
    kk("on kosu: sure butcesi asildi (kilitten 120 dk, azami 60) -> ilan baslamaz, KALAN, kayit yok", rc == 1 and T.dur_of(R, lid)["durum"] == "KALAN" and not (D.out / "KAPAK_ON" / f"{lid}.json").exists(), T.dur_of(R, lid))
    D = Duzen9(M); D.kuru(lid); tu, ku, kid = kapak_url(D); D.api.turev[tu] = "hep"
    with Uyku() as u:
        rc, R = on_calis(D, lid, ek=["--azami-dk", "5"])
    kk("on kosu: bekleme sure butcesine sigmiyorsa (azami_dk 5 dk, aralik 20 dk) tekrar denenmez, KALAN, aralik beklemesi yok",
       rc == 1 and T.dur_of(R, lid)["durum"] == "KALAN" and u.say.count(1234.0) == 0, (T.dur_of(R, lid), u.say.count(1234.0)))
    D = Duzen9(M); D.kuru(lid); M.ON_ZORUNLU = True
    try:
        z = [dene(lambda ek=ek: D.arg(["--ilanlar", lid, "--confirm", "GALERI_API", "--plan", "p", "--plan-damga", "1_a"] + ek)) for ek in ([], ["--kapak-on-kayit", "x"])]
        z2 = dene(lambda: D.arg(["--ilanlar", lid, "--kuru"]))
    finally:
        M.ON_ZORUNLU = False
    kk("betik: duzen 9 yazim --kapak-on-kayit olmadan DUR; kayitla ve --kuru ile kapi gecer", isinstance(z[0], tuple) and z[0][0] == "DUR" and "kapak-on-kayit zorunlu" in z[0][1]
       and not isinstance(z[1], tuple) and not isinstance(z2, tuple), (z, z2))
    # ---- Merkez 12 Ara: kucuk resim turev yenilemesi istisnasi (dar kural; 4570152820)
    T0 = 1797100000
    lm_at = lambda t: email.utils.formatdate(t, usegmt=True)   # noqa: E731
    class Sabit:
        def __init__(self, t): self.t = t
        def __enter__(self): self.asil = M.time.time; M.time.time = lambda: self.t; return self
        def __exit__(self, *_): M.time.time = self.asil
    def yenilen(lm_dt, etag_ayni=True, tam_boz=False):
        D, toplu = iki_pilotlu(); tu, ku, kid = kapak_url(D)
        D.api.kucuk_ayar[ku] = sayacli({2})
        D.api.lm_fn[ku] = lambda n: lm_at(T0 - 3600) if n == 1 else lm_at(T0 + lm_dt)
        if not etag_ayni:
            D.api.etag_fn[ku] = lambda n: '"e"' if n == 1 else '"f"'
        if tam_boz:
            D.api.kanca[tu] = lambda n, D=D, kid=kid: D.api.cdn.__setitem__(f"cdn://{kid}", b"tam boy degisti") if n == 2 else None
        with Sabit(T0):
            rc, R = toplu()
        return D, rc, R
    D, rc, R = yenilen(-1); kj = json.loads((D.out / "ilanlar" / f"{lid}_{c}" / "KAPAK.json").read_text())
    kk("kucuk turev yenilendi PASS: kucuk sha farkli, kimlik + ust veri + tam boy sha/ETag/LM ayni, kucuk ETag ayni, yeni LM yazim basindan 1 sn ONCE -> PASS, bilgi kucuk_turev_yenilendi, BITTI var",
       rc == 0 and T.dur_of(R, lid)["durum"] == "PASS" and (D.out / "BITTI" / f"{lid}.json").exists() and kj["once"]["kucuk_sha"] != kj["sonra"]["kucuk_sha"]
       and "kucuk_turev_yenilendi" in kj.get("bilgi", {}) and kj["basla"] == T0, (T.dur_of(R, lid), kj.get("bilgi")))
    D, rc, R = yenilen(0)
    kk("kucuk turev: yeni LM = yazim basi (pay yok) -> HATA 'kapak degisti', BITTI yok", rc == 1 and "kapak degisti" in str(T.dur_of(R, lid)["neden"])
       and not (D.out / "BITTI" / f"{lid}.json").exists(), T.dur_of(R, lid))
    D, rc, R = yenilen(5)
    kk("kucuk turev: yeni LM yazim basindan SONRA -> HATA", rc == 1 and "kapak degisti" in str(T.dur_of(R, lid)["neden"]), T.dur_of(R, lid))
    D, rc, R = yenilen(-1, etag_ayni=False)
    kk("kucuk turev: kucuk ETag farkli -> HATA", rc == 1 and "kapak degisti" in str(T.dur_of(R, lid)["neden"]), T.dur_of(R, lid))
    D, rc, R = yenilen(-1, tam_boz=True)
    kk("kucuk turev yenilendi AMA tam boy farkli -> HATA (tam boy icin gevseme yok)", rc == 1 and "kapak degisti" in str(T.dur_of(R, lid)["neden"]), T.dur_of(R, lid))
    kk("kapak_karar birim: kucuk sha ayni + LM farkli (sha farki yok) -> False; basla yok -> False; sha farkli + LM ayni -> False",
       not M.kapak_karar(dict(id=1, meta={}, sha="a", kucuk_sha="b", basliklar={"url_fullxfull": ["e", "x"], "url_570xN": ["e", lm_at(T0 - 5)]}),
                         dict(id=1, meta={}, sha="a", kucuk_sha="b", basliklar={"url_fullxfull": ["e", "x"], "url_570xN": ["e", lm_at(T0 - 9)]}), T0)[0]
       and not M.kapak_karar(dict(id=1, meta={}, sha="a", kucuk_sha="c", basliklar={"url_fullxfull": ["e", "x"], "url_570xN": ["e", lm_at(T0 - 5)]}),
                             dict(id=1, meta={}, sha="a", kucuk_sha="b", basliklar={"url_fullxfull": ["e", "x"], "url_570xN": ["e", lm_at(T0 - 9)]}), None)[0]
       and not M.kapak_karar(dict(id=1, meta={}, sha="a", kucuk_sha="c", basliklar={"url_fullxfull": ["e", "x"], "url_570xN": ["e", lm_at(T0 - 5)]}),
                             dict(id=1, meta={}, sha="a", kucuk_sha="b", basliklar={"url_fullxfull": ["e", "x"], "url_570xN": ["e", lm_at(T0 - 5)]}), T0)[0])
    # dogrula: ayni kural (basla: KAPAK.json 'basla'; eski kayitta ONCE.json ts_utc)
    def dogrula_turev(ayar):
        D, toplu = iki_pilotlu(); tu, ku, kid = kapak_url(D)
        D.api.kucuk_ayar[ku] = sayacli({2}); D.api.lm_fn[ku] = lambda n: lm_at(T0 - 3600) if n == 1 else lm_at(T0)   # yazimda LM = basla -> HATA
        with Sabit(T0):
            rc, R = toplu()
        assert T.dur_of(R, lid)["durum"] == "HATA", T.dur_of(R, lid)
        onceki = D.d / "onceki"; shutil.copytree(D.out / "ilanlar", onceki)
        D.out = D.d / "out2"; D.api.kucuk_ayar[ku] = lambda b: b"570:yeni"   # canli kucuk resim kalici olarak yeni baytlar
        kp_ = onceki / f"{lid}_{c}" / "KAPAK.json"; kd_ = json.loads(kp_.read_text()); op_ = onceki / f"{lid}_{c}" / "ONCE.json"; od_ = json.loads(op_.read_text())
        ayar(kd_, od_); kp_.write_text(json.dumps(kd_)); op_.write_text(json.dumps(od_))
        return D, onceki
    def zaman(t): return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(t))
    D, onceki = dogrula_turev(lambda kd_, od_: kd_.update(basla=T0 + 10)); rc, R = dogrula(D, onceki)
    bj = json.loads((D.out / "BITTI" / f"{lid}.json").read_text()) if (D.out / "BITTI" / f"{lid}.json").exists() else {}
    kk("dogrula PASS: kucuk turev yenilendi (yeni LM yazim basindan once), tam boy ayni -> PASS, bilgi kayitta", rc == 0 and T.dur_of(R, lid)["durum"] == "PASS"
       and "kucuk_turev_yenilendi" in (bj.get("dogrulama", {}).get("bilgi") or {}), (T.dur_of(R, lid), bj))
    D, onceki = dogrula_turev(lambda kd_, od_: kd_.update(basla=T0)); rc, R = dogrula(D, onceki)
    kk("dogrula FAIL: yeni LM = yazim basi -> HATA, BITTI yok", rc == 1 and not (D.out / "BITTI" / f"{lid}.json").exists(), T.dur_of(R, lid))
    D, onceki = dogrula_turev(lambda kd_, od_: (kd_.pop("basla", None), od_.update(ts_utc=zaman(T0 + 10)))); rc, R = dogrula(D, onceki)
    kk("dogrula PASS: eski kayit (basla yok) -> ONCE.json ts_utc yazim basi sayilir, yeni LM ondan once -> PASS", rc == 0 and T.dur_of(R, lid)["durum"] == "PASS", T.dur_of(R, lid))
    D, onceki = dogrula_turev(lambda kd_, od_: (kd_.pop("basla", None), od_.update(ts_utc=zaman(T0 - 10)))); rc, R = dogrula(D, onceki)
    kk("dogrula FAIL: eski kayit, yeni LM ts_utc'den sonra -> HATA", rc == 1 and not (D.out / "BITTI" / f"{lid}.json").exists(), T.dur_of(R, lid))
    D, onceki, kid = dogrula_hazirla()
    aj = onceki / f"{lid}_{c}" / "ARA.json"; aa = json.loads(aj.read_text()); aa["adim"] = "bag"; aj.write_text(json.dumps(aa))
    rc, R = dogrula(D, onceki)
    kk("dogrula FAIL: ARA.json yazimin bittigini gostermiyor (adim 'bag') -> HATA, BITTI yok", rc == 1 and "ARA.json yazimin bittigini" in str(T.dur_of(R, lid)["neden"])
       and not (D.out / "BITTI" / f"{lid}.json").exists(), T.dur_of(R, lid))
    D, onceki, kid = dogrula_hazirla(); (onceki / f"{lid}_{c}" / "KAPAK.json").unlink()
    rc, R = dogrula(D, onceki)
    kk("dogrula FAIL: onceki kosu KAPAK.json yok -> HATA, BITTI yok", rc == 1 and "onceki kosu kaydi yok" in str(T.dur_of(R, lid)["neden"])
       and not (D.out / "BITTI" / f"{lid}.json").exists(), T.dur_of(R, lid))
    D, onceki, kid = dogrula_hazirla()
    (D.durum / "BITTI").mkdir(parents=True, exist_ok=True); (D.durum / "BITTI" / f"{lid}.json").write_text("{}")
    rc, R = dogrula(D, onceki)
    kk("dogrula FAIL: BITTI kaydi zaten var -> HATA (uzerine yazilmaz)", rc == 1 and "zaten var" in str(T.dur_of(R, lid)["neden"])
       and not (D.out / "BITTI" / f"{lid}.json").exists(), T.dur_of(R, lid))
    D, onceki, kid = dogrula_hazirla()
    for ek in (["--confirm", "GALERI_API"], ["--kuru"]):
        g = dene(lambda ek=ek: dogrula(D, onceki, ek))
        kk(f"dogrula FAIL: --dogrula-kapak ile {ek[0]} verilemez (yazim / kuru degil)", isinstance(g, tuple) and g[0] == "DUR", g)
    # DUSUK-1: W06 bant kapisinin iki alt sarti ayri ayri
    yb, eb_ = w06(c, "yeni"), w06(c, "eski")
    def kaydir(b, d):
        im = Image.open(io.BytesIO(b)).convert("RGB"); bant = im.crop((0, 2000, 3000, 2140))
        bant = Image.eval(bant, lambda v: max(0, min(255, v + d))); im.paste(bant, (0, 2000))
        o = io.BytesIO(); im.save(o, "PNG"); return o.getvalue()
    s1, o1 = M.bant_kapisi(kaydir(yb, 12), yb, eb_)
    kk("DUSUK-1 FAIL yalniz 'yeni <= 50' (bant +12 ton; eski sarti saglaniyor)", len(s1) == 1 and "yuklenen ~ yeni" in s1[0]
       and o1["eski_mse"] >= M.BANT_ESKI_ALT and o1["oran"] >= 5, (s1, o1))
    s2, o2 = M.bant_kapisi(yb, yb, kaydir(yb, 8))
    kk("DUSUK-1 FAIL yalniz eski sarti (eski canli kart yeniye yakin, MSE < 500; yeni sarti saglaniyor)", len(s2) == 1
       and "yuklenen ~ eski" in s2[0] and o2["yeni_mse"] <= M.BANT_YENI_UST, (s2, o2))
    s3, o3 = M.bant_kapisi(yb, yb, eb_)
    kk("DUSUK-1 PASS: yeni = yuklenen, eski uzak", not s3, (s3, o3))
    # DUSUK-2: yazim aninda canli W06 zaten yeni (kuru sonrasi degisti) -> eski bant kapisi HATA, yazim yok, kosu DUR
    D, toplu = iki_pilotlu()
    D.api.cdn[f"cdn://{D.api.L[lid]['images'][3]['id']}"] = T.yeniden_kodla(w06(c, "yeni")); n0 = len(D.api.yazimlar)
    rc, R = toplu(); d1 = T.dur_of(R, ILAN9[1][0])
    kk("DUSUK-2 FAIL: yazim aninda eski W06 bandi yeni -> HATA, yazim yok, kosu DUR (sonraki ilan KALAN)", rc == 1
       and T.dur_of(R, lid)["durum"] == "HATA" and "eski W06 bant" in str(T.dur_of(R, lid)["neden"]) and len(D.api.yazimlar) == n0
       and d1["durum"] == "KALAN" and "kosu durdu" in str(d1["neden"]), (T.dur_of(R, lid), d1))
    # DUSUK-3: geri alma sonrasi alt metin kontrolu (geri almanin son bag yazimi alt metinleri siliyor)
    D = Duzen9(M, [ILAN9[0]]); D.kuru(lid)
    D.api.cdn_ayar[yol] = lambda b: T.yeniden_kodla(w06(c, "eski")); D.api.rank_kayik = True; D.api.bag_alt_sil = 1
    rc, R = D.yaz(lid)
    kk("DUSUK-3 FAIL: geri alma sonrasi alt metinler ONCE degil -> DUR, sorun yazili", rc == 1 and T.dur_of(R, lid)["durum"] == "DUR"
       and "geri alma sonrasi alt metinler ONCE degil" in str(T.dur_of(R, lid)["neden"]), T.dur_of(R, lid))
    # DUSUK-4: ilan basi kota kapisi (duzen 9)
    D = Duzen9(M, [ILAN9[0]], kalan=200); D.kuru(lid); D.api.remaining = 200
    rc, R = D.yaz(lid)
    kk("DUSUK-4 FAIL: kota kalan < en kotu tahmin + 10 -> KALAN, yazim yok", T.dur_of(R, lid)["durum"] == "KALAN" and not D.api.yazimlar,
       T.dur_of(R, lid))
    return sonuc


MUTASYONLAR9 = [
    ("ORTA-4 kapak DUR kosu durur", [("dur = f\"ilan {lid} {R['sorun'][0][:60]}; kosu durdu (elle bakilmali)\"", "pass")]),
    ("ORTA-1 (2. tur) kapak tam boy sha", [("meta=meta, sha=sha[\"url_fullxfull\"], ", "meta=meta, sha=\"x\", ")]),
    ("D1 kapak okunamadi DUR", [("        except (Geri, SystemExit) as e:   # inceleme D1", "        except ZeroDivisionError as e:   # inceleme D1")]),
    ("3. tur D1 SystemExit kapak", [("        except (Geri, SystemExit) as e:   # inceleme D1", "        except Geri as e:   # inceleme D1")]),
    ("3. tur D3 kapak drive_kayit", [("drive_kayit(uzak, ilan_dir, ad)   # 3. tur D3: kapak okunamadi kaydi", "pass   # 3. tur D3")]),
    ("12 Ara kapak koken kosulu", [("            if koken:\n                sha[alan] = sha256_b(b)\n", "            sha[alan] = sha256_b(b)\n")]),
    ("12 Ara kapak ek okuma siniri", [("    for t in range(1 + KAPAK_EK_OKUMA):", "    for t in range(1 + KAPAK_EK_OKUMA + 5):")]),
    ("12 Ara kapak bekleme", [("            time.sleep(KAPAK_BEKLE)\n", "            pass\n")]),
    ("12 Ara kapak esit ust veri", [("for k in (\"id\", \"meta\", \"sha\", \"kucuk_sha\", \"basliklar\")", "for k in (\"id\", \"sha\", \"kucuk_sha\")")]),
    ("12 Ara kapak esit kimlik", [("for k in (\"id\", \"meta\", \"sha\", \"kucuk_sha\", \"basliklar\")", "for k in (\"meta\", \"sha\", \"kucuk_sha\")")]),
    ("12 Ara kapak esit kucuk", [("for k in (\"id\", \"meta\", \"sha\", \"kucuk_sha\", \"basliklar\")", "for k in (\"id\", \"meta\", \"sha\")")]),
    ("12 Ara kapak esit tam boy", [("for k in (\"id\", \"meta\", \"sha\", \"kucuk_sha\", \"basliklar\")", "for k in (\"id\", \"meta\", \"kucuk_sha\")")]),
    ("12 Ara kapak eksik koken HATA", [("    if eksik:\n        raise Geri(", "    if False:\n        raise Geri(")]),
    ("12 Ara dogrula kapak karsilastirma", [("    tamam = k[\"id\"] == k0[\"id\"] and k[\"sha\"] == k0[\"sha\"] and k[\"kucuk_sha\"] == k0[\"kucuk_sha\"] and meta_ok", "    tamam = True")]),
    ("takip koken: ikisi birlikte", [("    return bool((h or {}).get(\"etag\") and (h or {}).get(\"last-modified\"))", "    return bool((h or {}).get(\"etag\") or (h or {}).get(\"last-modified\"))")]),
    ("takip baslik kucuk harf", [("{k.lower(): v for k, v in r.headers.items()}", "{k: v for k, v in r.headers.items()}")]),
    ("takip pin sirasi", [("pin=PIN_SIRA[t % len(PIN_SIRA)])", "pin=None)")]),
    ("takip pin yalniz Etsy adi", [("    if pin and up.urlsplit(url).hostname == \"i.etsystatic.com\":", "    if pin:")]),
    ("takip pin yedek yol", [("        except Exception:   # noqa: BLE001\n            pass\n    return _il_al(url, None)", "        except Exception:   # noqa: BLE001\n            raise\n    return _il_al(url, None)")]),
    ("takip iz etag", [("sha12=sha256_b(b)[:12], etag=h.get(\"etag\"), ", "sha12=sha256_b(b)[:12], ")]),
    ("takip ust veri bos", [("    if not meta.get(\"full_width\"):", "    if False and not meta.get(\"full_width\"):")]),
    ("12 Ara damga karsilastirilir", [("KAPAK_META = (\"full_width\",", "KAPAK_META = (\"created_timestamp\", \"full_width\",")]),
    ("12 Ara ETag/LM karsilastirilir", [("(\"id\", \"meta\", \"sha\", \"kucuk_sha\", \"basliklar\"))", "(\"id\", \"meta\", \"sha\", \"kucuk_sha\"))")]),
    ("12 Ara dogrula ETag/LM", [("    bas_ok = bas0 is None or k[\"basliklar\"] == bas0", "    bas_ok = True")]),
    ("takip on kayit plan_damga + cift", [("    if r.get(\"plan_damga\") != ON_KAYIT[\"plan_damga\"] or r.get(\"cift\") != cift:", "    if False:")]),
    ("takip on kayit ts gelecek", [("not 0 <= time.time() - ts <= ON_OMUR", "not time.time() - ts <= ON_OMUR")]),
    ("takip on kosu sure ilan", [("            if gecen() > a.azami_dk:", "            if False:")]),
    ("takip on kosu sure bekleme", [("            if gecen() + a.on_aralik / 60 > a.azami_dk:", "            if False:")]),
    ("takip betikte on kayit zorunlu", [("not a.kapak_on_kayit and ON_ZORUNLU:", "not a.kapak_on_kayit and False:")]),
    ("kucuk turev LM < basla", [("or lm is None or not lm < basla:", "or lm is None or not lm <= basla:")]),
    ("kucuk turev ETag ayni", [("    if kc1[0] != kc0[0] or kc1[1] == kc0[1] or lm is None", "    if kc1[1] == kc0[1] or lm is None")]),
    ("kucuk turev LM degismeli", [("    if kc1[0] != kc0[0] or kc1[1] == kc0[1] or lm is None", "    if kc1[0] != kc0[0] or lm is None")]),
    ("kucuk turev tam boy esit", [("    if not kapak_esit(dict(k1, kucuk_sha=k0.get(\"kucuk_sha\"), basliklar=dict(b1, url_570xN=kc0)), k0):", "    if False:")]),
    ("kucuk turev basla", [("    BASLA[\"ts\"] = time.time()", "    BASLA[\"ts\"] = None")]),
    ("kucuk turev basla kaydi", [("        iz[\"kapak\"][\"basla\"] = BASLA[\"ts\"]", "        pass")]),
    ("kucuk turev dogrula", [("        tamam, kbilgi = kapak_karar(k, dict(k0, meta=ref, basliklar=bas0), basla)", "        tamam, kbilgi = False, None")]),
    ("kucuk turev dogrula basla ONCE", [("or ts_utc_epoch((json.loads((Path(kd) / \"ONCE.json\").read_text(encoding=\"utf-8\"))).get(\"ts_utc\"))", "or None")]),
    ("12 Ara on kayit omru", [("not 0 <= time.time() - ts <= ON_OMUR", "not 0 <= time.time() - ts")]),
    ("12 Ara on kayit zorunlu", [("        raise Geri(f\"kapak on kaydi yok", "        return kapak_imza(api, lid, x)\n        raise Geri(f\"kapak on kaydi yok")]),
    ("12 Ara on kayit kimlik / ust veri", [("    if iid != k[\"id\"] or kapak_meta(x) != k.get(\"meta\"):", "    if False:")]),
    ("12 Ara on kayit hizli okuma", [("        if koken and ([h.get(\"etag\"), h.get(\"last-modified\")] != k[\"basliklar\"].get(alan) or sha256_b(b) != k[anahtar]):", "        if False:")]),
    ("12 Ara on kosu deneme sayisi", [("for deneme in range(1, a.on_deneme + 1):", "for deneme in range(1, 2):")]),
    ("12 Ara on kosu aralik", [("            time.sleep(a.on_aralik)", "            pass")]),
    ("12 Ara on kosu yalniz koken yoksa tekrar", [("                if \"koken (ETag + Last-Modified) yanit gelmedi\" in m:", "                if False:")]),
    ("12 Ara on kosu canli = plan", [("                if c[\"state\"] != \"active\" or ids(c[\"galeri\"]) != [i for _, i, _ in g[\"once\"]]:", "                if False:")]),
    ("12 Ara on kosu kapilari", [("a.kuru or a.confirm or a.dogrula_kapak or a.kapak_on_kayit or not a.plan", "a.confirm or not a.plan")]),
    ("takip yedek rank sirasi", [("key=lambda g: g.get(\"rank\") or 0)", "key=lambda g: 0)")]),
    ("takip dogrula tam boy sha", [("k[\"id\"] == k0[\"id\"] and k[\"sha\"] == k0[\"sha\"] and ", "k[\"id\"] == k0[\"id\"] and ")]),
    ("12 Ara dogrula ust veri", [("        meta_ok = k[\"meta\"] == ref\n", "        meta_ok = True\n")]),
    ("12 Ara dogrula alt metin", [("s.append(\"canli alt metinler hedeften farkli\")", "pass")]),
    ("12 Ara dogrula ARA adimi", [(" or not str(ara.get(\"adim\", \"\")).startswith(\"sil \"):", ":")]),
    ("12 Ara dogrula BITTI var", [("            if a.durum_dir and ((Path(a.durum_dir) / \"BITTI\"", "            if False and ((Path(a.durum_dir) / \"BITTI\"")]),
    ("12 Ara dogrula arg kapisi", [("        if a.kuru or a.confirm or not a.plan or not a.plan_damga or a.duzen != \"9\" or not a.alt_hedef:", "        if False:")]),
    ("3. tur D3 tahmin kapak terimi", [("son_bag + son + kapak", "son_bag + son")]),
    ("#138 DUSUK-1 yaz_ilan kapi DUR", [('dur=d == "HATA" and m.startswith("DUR:"))', 'dur=False)')]),
    ("#138 DUSUK-1 dongu kapi DUR", [('if yazim and m.startswith("DUR:"):   # #138', 'if False:   # #138')]),
    ("#138 DUSUK-2 kapak kaydi try", [("            except Exception as e3:   # noqa: BLE001", "            except ZeroDivisionError as e3:   # noqa: BLE001")]),
    ("ORTA-1 eski kart CDN yedek dosyasi", [("            (yd / f\"r{x['rank']:02d}_{x['listing_image_id']}.jpg\").write_bytes(b)\n", "            pass\n")]),
    ("ORTA-4 kapak once = sonra (yazim)", [("        if not kok:   # geri alma", "        if False:   # geri alma")]),
    ("ORTA-4 pilot raporu kapak", [("    if not (ko.get(\"id\") and ko.get(\"sha\") and ko.get(\"kucuk_sha\")) or not kapak_esit(ko, ks):   # ORTA-4", "    if False:")]),
    ("ORTA-3 pilot tek ilan", [("or len(il) != 1 or", "or")]),
    ("ORTA-2 plan sha", [("or plan_sha(p.get(\"girdiler\") or {})[:12] != damga.split(\"_\", 1)[1]", "or False")]),
    ("DUSUK-3 geri alma alt metin", [("        if [Y.alt_norm(x.get(\"alt_text\")) for x in c[\"galeri\"]] != oalt:", "        if False:")]),
    ("DUSUK-1 bant yeni sarti", [("my > BANT_YENI_UST", "False")]),
    ("kapak alt metni hedefe", [("        if g and (g[0].get(\"rank\") != 1 or Y.alt_norm(g[0].get(\"alt_text\")) != halt[0]):",
                                 "        if g and g[0].get(\"rank\") != 1:")]),
    ("hedef alt metin plandan", [("    if gd.get(\"halt\") is not None:   # duzen 9", "    if False:   # duzen 9")]),
    ("W06 bant kapisi (yazim)", [("            s += bs\n", "            pass\n")]),
    ("eski W06 bant kapisi (kuru)", [("                    es_s += eski_bant_sorun(", "                    _ = eski_bant_sorun(")]),
    ("alt hedef plan esitligi", [("            if gd.get(\"halt\") != (AH[lid] if AH is not None else None):", "            if False:")]),
    ("W06 zorunlu", [("        return \"W06_GENEL\" in kartlar and all(", "        return all(")]),
    ("alt hedef uzunluk", [("if not t or len(t) > ALT_UST or ALT_YASAK.search(t)", "if not t or ALT_YASAK.search(t)")]),
    ("alt hedef etsy_common", [("        if metin_yasak_kapisi(\"POST\", f\"/listings/{il}/images\", {\"alt_text\": t}, mod=\"ENGEL\"):",
                                "        if False:")]),
    ("duzen 9 rank tablosu", [("\"W06_GENEL\": 4, \"W07_MB\": 5", "\"W06_GENEL\": 6, \"W07_MB\": 5")]),
]


def main():
    M = T.modul_yukle(ad="galeri_api9")
    senaryolar(M)
    src = T.KAYNAK_PY.read_text(encoding="utf-8")
    sessiz = io.StringIO()
    if "--mutasyonsuz" not in sys.argv:
        for kural, degis in MUTASYONLAR9:
            m = src
            for eski, yeni in degis:
                if m.count(eski) != 1:
                    k(f"MUTASYON {kural}: kaynak metni bulunamadi ({m.count(eski)} kez)", False, eski[:80]); break
                m = m.replace(eski, yeni)
            else:
                try:
                    with contextlib.redirect_stdout(sessiz):
                        M2 = T.modul_yukle(m, ad=f"gapi9_mut_{abs(hash(kural))}")
                        r = senaryolar(M2, rapor=False)
                    fail = [a for a, ok in r if not ok]
                except (Exception, SystemExit) as e:   # noqa: BLE001
                    fail = [f"istisna {str(getattr(e, 'code', None) or e)[:80]}"]
                k(f"MUTASYON {kural}: takim FAIL veriyor ({len(fail)} test)", bool(fail), "mutasyon yakalanmadi")
    k("ag: hicbir gercek ag cagrisi denenmedi", not T.AG_DENEME, T.AG_DENEME[:3])
    n, p = len(SONUC), sum(SONUC)
    print(f"SONUC: {p}/{n} PASS", flush=True)
    return 0 if p == n else 1


if __name__ == "__main__":
    sys.exit(main())
