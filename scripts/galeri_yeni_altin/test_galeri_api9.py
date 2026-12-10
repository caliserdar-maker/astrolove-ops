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
import hashlib
import importlib.util
import io
import json
import sys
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
        M.CDN = self.api.cdn_al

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
    return sonuc


MUTASYONLAR9 = [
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
