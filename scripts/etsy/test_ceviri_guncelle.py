#!/usr/bin/env python3
"""ceviri_guncelle testi: ag KAPALI, gercek etsy_common istemcisi, gercek ilan kapisi, sahte Etsy (metinler HTML kodlu doner). Ornek metinler data/ceviri_guncelle/ornek.json: gercek ilanlarin eski metni.
Kullanim: python3 scripts/etsy/test_ceviri_guncelle.py [tum_ilanlar.json]   (verilirse plandaki 114 ilan da denenir)"""
import contextlib
import copy
import html
import io
import json
import os
import re
import socket
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ceviri_guncelle as M  # noqa: E402
import cift_poster_toplu as T  # noqa: E402
import dijital_cift_ilan as DI  # noqa: E402
import dijital_cift_toplu as DT  # noqa: E402
import u2_env_koruma as EK  # noqa: E402

E, HATA = M.E, []
KOK = Path(__file__).resolve().parents[2]
ORNEK = json.loads((KOK / "data/ceviri_guncelle/ornek.json").read_text(encoding="utf-8"))
E.mask = lambda v: None
E.time.sleep = M.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
ASIL_PLAN, KAPI_ORNEK = copy.deepcopy(M.PLAN), json.loads((KOK / "data/ilan_kapisi/ornek.json").read_text(encoding="utf-8"))
BB = {"poster": json.loads((KOK / "scripts/etsy/boga_basak_ilan_3.json").read_text(encoding="utf-8")), "dijital": json.loads((KOK / "scripts/etsy/dijital_cift_ilan.json").read_text(encoding="utf-8"))["ilanlar"]["4633975933"]}


def bak(ad, tamam, ek=""):
    print(("PASS " if tamam else "FAIL ") + ad, "" if tamam else str(ek)[:600])
    if not tamam:
        HATA.append(ad)


class Yanit:
    def __init__(self, j, kota, kod=200):
        self._j, self.status_code, self.text, self.headers = copy.deepcopy(j), kod, "" if kod < 400 else "hata", {"x-remaining-today": str(kota)}

    def json(self):
        return self._j


class Token:
    access_token, api_key_header = "t", "k:s"

    def __init__(self, *a):
        pass

    def needs_refresh(self, *a):
        return False


E.TokenStore = Token


def ilan(lid, m, n):
    """Plandaki gorseller + gercek metinlerle tam ilan kaydi."""
    p = M.PLAN["ilanlar"][lid]
    a, b = M.burclar(p["cift"])
    poster, o = p["aile"] == "poster", KAPI_ORNEK["poster" if p["aile"] == "poster" else "dijital"]
    plan = BB[p["aile"]] if p["cift"] == "TAURUS_VIRGO" else (T if poster else DT).plan_kur(p["cift"])
    kutu = [f"Name Under {a} (Left)", f"Name Under {a} (Right)"] if a == b else [f"Name Under {a}", f"Name Under {b}"]
    soru = [dict(question_text=t, question_type="text_input", required=True, max_allowed_characters=11, instructions=M.PLAN["kutu"]["isim"]["eski"]) for t in kutu] + [
        dict(question_text="Your message", question_type="text_input", required=True, max_allowed_characters=35, instructions=M.PLAN["kutu"]["mesaj"]["eski"])] if poster else plan["sorular"]
    kod = lambda t: html.escape(t, quote=True)     # noqa: E731
    F, taban = M.K.KURAL["fiyat"]["poster"], n * 1000
    s = [(x, r, F[M.K.G.olcu_coz(x)]) for x in T.TOPLU["boylar"] for r in T.TOPLU["donusum"]["yeni_renk"]]
    oz = lambda pid, ad, v: dict(property_id=pid, property_name=ad, scale_id=None, values=[kod(v)], value_ids=[abs(hash(v)) % 10**6])     # noqa: E731
    teklif = lambda f: [dict(price=dict(amount=round(f * 100), divisor=100), quantity=999, is_enabled=True, is_deleted=False, readiness_state_id=4)]     # noqa: E731
    urun = [dict(sku="", is_deleted=False, property_values=[oz(513, "Size", x), oz(200, "Primary color", r)], offerings=teklif(f)) for x, r, f in s] if poster else [
        dict(sku="", is_deleted=False, property_values=[], offerings=teklif(12.49))]
    G = plan["gorseller"]
    return dict(L=dict(listing_id=int(lid), state="active", title=kod(m["en"][0]), description=kod(m["en"][1]), tags=[kod(g) for g in m["en"][2]] if len(m["en"]) > 2 else [f"{a.lower()} gift", f"{b.lower()} gifts"], materials=["matte art paper"] if poster else [],
                       listing_type="physical" if poster else "download", processing_min=5 if poster else None, processing_max=10 if poster else None, price=dict(amount=3749 if poster else 1249, divisor=100),
                       user=dict(gizli=1)),
                R=[dict(listing_image_id=taban + i, rank=i, alt_text=kod(g["alt"]), url_fullxfull="x") for i, g in enumerate(G, 1)], bizim={str(taban + i): g["sha256"] for i, g in enumerate(G, 1)},
                inv=dict(products=urun, price_on_property=[513] if poster else []), soru=soru, cev={d: dict(language=d, title=kod(t), description=kod(x), tags=[kod(g) for g in e]) for d, (t, x, e) in m["ceviri"].items()})


class Magaza:
    yan = {}
    kapat = None
    kapali = "inactive"
    degistir = en_degistir = etiket_boz = False

    def __init__(self, idler=None, kota=4000, metin=ORNEK):
        self.I = {i: ilan(i, metin[i], n) for n, i in enumerate(idler or metin, 1)}
        self.kota, self.yazim, self.istek, self.kes, self.kayip, self.toplu_boz, self.araya, self.dus, self.bayat = kota, [], 0, None, None, None, None, 0, 0

    def _ek(self, x, toplu=False):
        return copy.deepcopy(dict(x["L"], images=x["R"], videos=[], translations=x["cev"], personalization=dict(personalization_questions=[dict(dict(question_id=n + 7, options=None), **q) for n, q in enumerate(x["soru"])])))

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        self.istek += 1
        if self.istek == self.kapat:
            for x in self.I.values():
                x["L"]["state"] = self.kapali
        self.kota -= self.dus
        y = url.replace(E.API, "")
        if y.startswith("/listings/batch"):
            R = [dict(listing_id=int(i), inventory=self.I[i]["inv"]) if y.endswith("inventory") else self._ek(self.I[i]) for i in params["listing_ids"].split(",")]
            if self.toplu_boz and not y.endswith("inventory"):
                self.toplu_boz(R)
            return Yanit(dict(results=R), self.kota)
        m = re.fullmatch(r"(?:/shops/1)?/listings/(\d+)(.*)", y)
        x, son = self.I[m[1]], m[2]
        if method == "GET":
            if son.startswith("/translations/"):
                if self.araya:
                    self.araya(self, m[1], son[-2:])
                return Yanit(x["cev"][son[-2:]], self.kota)
            if son == "" and "Translations" in str((params or {}).get("includes")):
                j = self._ek(x)
                if self.bayat:
                    self.bayat -= 1
                    j["translations"]["ja"]["description"] = "eski"
                return Yanit(j, self.kota)
            return Yanit({"": dict(x["L"], images=x["R"]), "/inventory": x["inv"], "/personalization": dict(personalization_questions=[dict(dict(question_id=n + 7, options=None), **q) for n, q in enumerate(x["soru"])])}[son], self.kota)
        if method == "PATCH":
            assert son == "" and set(data) == ({"title", "description", "tags"} if "ust" in M.PLAN["ilanlar"][m[1]] else {"description"}) and x["L"]["state"] == "active", (method, url, data)
            self.yazim.append((m[1], "en"))
            if self.kes == len(self.yazim):
                return Yanit({}, self.kota, 400)
            x["L"].update(self.yan)
            x["L"]["description"] = html.escape(data["description"]).replace("\n⭐ ", "\n⭐") if self.degistir or self.en_degistir else html.escape(data["description"])
            x["L"].update({k: html.escape(v) if k == "title" else [html.escape(g) for g in v.split(",")] for k, v in data.items() if k != "description"})
            if self.etiket_boz:
                x["L"]["tags"] = x["L"]["tags"][:-1]
            return Yanit(x["L"], self.kota, 502 if self.kayip == len(self.yazim) else 200)
        if method == "POST":
            q = json["personalization_questions"]
            assert son == "/personalization?supports_multiple_personalization_questions=true" and data is None and M.PLAN["ilanlar"][m[1]]["aile"] == "poster", (method, url)
            assert [{k: v for k, v in a.items() if k != "instructions"} for a in q] == [{k: v for k, v in a.items() if k != "instructions"} for a in x["soru"]], "yalniz yonerge degisebilir"
            self.yazim.append((m[1], "kutu"))
            if self.kes == len(self.yazim):
                return Yanit({}, self.kota, 400)
            x["soru"] = copy.deepcopy(q)
            return Yanit({}, self.kota, 502 if self.kayip == len(self.yazim) else 200)
        assert method == "PUT" and son.startswith("/translations/") and set(data) == {"title", "description", "tags"}, (method, url)
        self.yazim.append((m[1], son[-2:]))
        if self.kes == len(self.yazim):
            return Yanit({}, self.kota, 400)
        x["cev"][son[-2:]] = dict(language=son[-2:], title=html.escape(data["title"]), description=html.escape(data["description"]).replace("✦ ", "✦") if self.degistir else html.escape(data["description"]), tags=[html.escape(t) for t in data["tags"].split(",")])
        return Yanit(x["cev"][son[-2:]], self.kota, 502 if self.kayip == len(self.yazim) else 200)

    def metin(self):
        return {i: {"kutu": [q.get("instructions") for q in x["soru"]], "en": html.unescape(x["L"]["description"])} | {d: html.unescape(t["description"]) for d, t in x["cev"].items()} for i, x in self.I.items()}

    def ust(self):
        """Baslik + etiketler, 10 dil."""
        return {i: {"en": (html.unescape(x["L"]["title"]), [html.unescape(g) for g in x["L"]["tags"]])} | {d: (html.unescape(t["title"]), [html.unescape(g) for g in t["tags"]]) for d, t in x["cev"].items()} for i, x in self.I.items()}

    def baska(self):
        """Aciklamalar ve (21 posterde) baslik + etiketler disindaki her sey."""
        U = {i for i in self.I if "ust" in M.PLAN["ilanlar"][i]}
        return copy.deepcopy({i: ({k: v for k, v in x["L"].items() if k != "description" and not (i in U and k in ("title", "tags"))}, x["R"], x["inv"], [{k: v for k, v in q.items() if k != "instructions"} for q in x["soru"]], {} if i in U else {d: (html.unescape(t["title"]), [html.unescape(g) for g in t["tags"]]) for d, t in x["cev"].items()}) for i, x in self.I.items()})


def imzali(S, hedef):
    """Canli halin her dilde plandaki ozetle ayni olmasi (21 posterde baslik + etiket + aciklama birlikte)."""
    m, u = S.metin(), S.ust()
    return all(M.imza(M.PLAN["ilanlar"][i], dict(title=u[i][x][0], tags=u[i][x][1], description=m[i][x])) == M.PLAN["ilanlar"][i][hedef][x] for i in S.I for x in ("en", *M.DILLER))


DRIVE = dict(kapali=False, n=0)


def _rclone(k, **_):
    assert k[:2] == ["rclone", "copyto"] and k[3].startswith("gdrive:sahte/") and k[3].endswith(Path(k[2]).name)
    DRIVE["n"] += 1
    return type("R", (), dict(returncode=int(DRIVE["kapali"])))


M.subprocess.run = _rclone


def kos(S, mod, d, grup="t", durum=True, **ek):
    """-> (cikis kodu | DUR metni, rapor klasoru)"""
    M.requests = None
    E.requests.request = S.request
    for i, x in S.I.items():
        M.kaydet(Path(d, "DURUM", M.PLAN["ilanlar"][i]["aile"], i + ".json"), dict(bizim=x["bizim"]) if durum else {})
    out = tempfile.mkdtemp()
    a = ["--mod", mod, "--grup", grup, "--yedek", str(Path(d, "YEDEK")), "--yedek-uzak", "gdrive:sahte/YEDEK", "--durum", str(Path(d, "DURUM")), "--out", out]
    if mod in M.ONAY:
        a += ["--confirm", ek.pop("confirm", M.ONAY[mod])]
    for k, v in ek.items():
        a += ["--" + k, v]
    with contextlib.redirect_stdout(io.StringIO()) as f:
        try:
            r = M.main(a)
        except SystemExit as e:
            r = str(e.code)
    kos.log = f.getvalue()
    return r, Path(out)


def yeni():
    return tempfile.mkdtemp()


def dur_mu(r, soz=""):
    return isinstance(r, str) and soz in r


def main():
    idler = list(ORNEK)
    M.PLAN["gruplar"]["t"] = idler
    LL, DJ = "4570155945", next(i for i in idler if M.PLAN["ilanlar"][i]["aile"] == "dijital")
    # --- plan
    g = ASIL_PLAN["gruplar"]
    hepsi = [i for k, v in g.items() if k != "poster_hepsi" for i in v]
    ailem = [ASIL_PLAN["ilanlar"][i]["aile"] for i in hepsi]
    bak("plan: 78 poster + 36 dijital, tekrar yok", sorted(hepsi) == sorted(ASIL_PLAN["ilanlar"]) and len(set(hepsi)) == 114 and ailem.count("poster") == 78)
    UST = {i for i, v in ASIL_PLAN["ilanlar"].items() if "ust" in v}
    cift_ = lambda i: ASIL_PLAN["ilanlar"][i]["cift"]     # noqa: E731
    bak("plan: baslik + etiket yalniz 21 posterde; deneme ilani onlardan biri", UST == {*g["poster_deneme"], *g["poster_yeni"]} and len(UST) == 21 and len(g["poster_kalan"]) == 57 and all(ASIL_PLAN["ilanlar"][i]["aile"] == "poster" for i in UST))
    korunan = {i for i, v in ASIL_PLAN["ilanlar"].items() if v["aile"] == "poster" and (len(set(v["cift"].split("_"))) == 1 or v["cift"] in ("PISCES_SCORPIO", "AQUARIUS_PISCES", "ARIES_PISCES"))}
    bak("plan: Balik-Akrep, Kova-Balik, Koc-Balik ve ayni burclu 12 ilan 57'de", len(korunan) == 15 and korunan <= set(g["poster_kalan"]))
    sinir = [(i, d) for i in UST for d, u in ASIL_PLAN["ilanlar"][i]["ust"].items() if len(u["title"]) > 140 or len(u["tags"]) != 13 or len(set(u["tags"])) != 13 or any(len(x) > 20 for x in u["tags"])]
    bak("21 ilan x 10 dil: baslik 140, 13 ayri etiket, 20 karakter", not sinir and all(set(ASIL_PLAN["ilanlar"][i]["ust"]) == {"en", *M.DILLER} for i in UST), sinir[:5])
    baska_burc = [(i, d, b) for i in UST for d, u in ASIL_PLAN["ilanlar"][i]["ust"].items() if d not in ("pl", "ru") for b, ad in ({x: x for x in M.PLAN["burc"]["de"]} if d == "en" else M.PLAN["burc"][d]).items()
                  if (b.upper() in cift_(i).split("_")) != (re.search(r"(?<!\w)" + ad + r"(?!\w)" if d != "ja" else ad, u["title"]) is not None) or b.upper() not in cift_(i).split("_") and re.search(r"(?<!\w)" + ad + r"(?!\w)" if d != "ja" else ad, u["paragraf"])]
    bak("21 ilan: baslikta tam iki burc, ilk paragrafta baska burc yok", not baska_burc, baska_burc[:5])
    d3 = {"TAURUS_VIRGO", *(c for x in "123" for c in DT.TOPLU["gruplar"][x]["ciftler"])}
    bak("plan: dijital = yalniz yazilmis 36 cift", {v["cift"] for v in ASIL_PLAN["ilanlar"].values() if v["aile"] == "dijital"} == d3 and len(d3) == 36)
    bak("plan: poster_hepsi = deneme + yeni + kalan, ayni sirada, 78 ilan", g["poster_hepsi"] == [*g["poster_deneme"], *g["poster_yeni"], *g["poster_kalan"]] and len(set(g["poster_hepsi"])) == 78)
    bak("plan: butun gruplar numara tablosuyla ayni", all(M.grup(x) for x in g))
    # --- prova
    S, d = Magaza(), yeni()
    once, baska, ust0 = S.metin(), S.baska(), S.ust()
    r, o = kos(S, "prova", d)
    p = json.loads((o / "PROVA.json").read_text())
    bak("prova PASS, yazim yok, kayit var", r == 0 and not S.yazim and p["yazilacak_ceviri"] == 53 and len(list((o / "ONCE").iterdir())) == 5 and "gizli" not in (o / "ONCE" / (LL + ".json")).read_text(), (r, kos.log))
    bak("prova 5 ilanda 2 istek", S.istek == 2, S.istek)
    # --- yaz
    r, o = kos(S, "yaz", d)
    m = S.metin()
    bak("yaz PASS", r == 0 and len(S.yazim) == 53, (r, kos.log))
    bak("yaz: metinler incelenen metinler", imzali(S, "yeni"))
    def tek_tek(i, x):
        """Metin = (21 posterde yeni ilk paragraf) + plandaki her duzeltme 1 kez + (ceviride) link blogu; tersine cevrilince harfi harfine eski metin."""
        p, y = M.PLAN["ilanlar"][i], m[i][x]
        y = y if x == "en" else y[:y.rindex("\n\n" + M.PLAN["etiket"][x]["baslik"].split("{")[0])] if x != "ja" else y.rsplit("\n\n", 1)[0]
        if "ust" in p:                                     # ilk paragraf plandan; gerisi ayni kurala uyar
            if not y.startswith(p["ust"][x]["paragraf"] + "\n"):
                return False
            y = once[i][x].split("\n")[0] + y[len(p["ust"][x]["paragraf"]):]
        a, b = M.burclar(p["cift"])
        for q in reversed(M.PLAN["duzeltme"][p["aile"] + "_ust" * ("ust" in p)][x]):
            ad = M.PLAN["burc"].get(x, {a: a, b: b})
            e, n = (q[k + ("_ayni" if a == b and k + "_ayni" in q else "")].format(A=ad[a], B=ad[b], a=a, b=b) for k in ("eski", "yeni"))
            if y.count(n) != 1:
                return False
            y = y.replace(n, e)
        return y == once[i][x].rstrip() if x != "en" else y == once[i][x]
    bak("yaz: 5 ilan x 10 dilde plandaki duzeltmelerden baska harf degismedi", [(i, x) for i in idler for x in ("en", *M.DILLER) if not tek_tek(i, x)] == [], [(i, x) for i in idler for x in ("en", *M.DILLER) if not tek_tek(i, x)])
    bak("yaz: kutu yonergesi yalniz posterde degisti, ad ve sinir ayni", all(m[i]["kutu"] == ([M.PLAN["kutu"]["isim"]["yeni"].format(X=b) for b in M.burclar(M.PLAN["ilanlar"][i]["cift"])] + [M.PLAN["kutu"]["mesaj"]["yeni"]]
        if M.PLAN["ilanlar"][i]["aile"] == "poster" else once[i]["kutu"]) for i in idler))
    bak("yaz: poster yonergesi yayindaki dijital kardesin yonergesiyle harfi harfine ayni", m["4570205473"]["kutu"] == [q["instructions"] for q in DT.plan_kur("PISCES_SCORPIO")["sorular"][2:]])
    SG = M.K.G
    def kutu_cumlesi(i, x):
        """26: uc kutu da zorunlu; kutuya yazilacak burc adi butun dillerde Ingilizce ve kutu yonergesindeki adla ayni; cumle yayindaki dijital kardesinkiyle ayni kalipta."""
        a, b = M.burclar(M.PLAN["ilanlar"][i]["cift"])
        s = [t for t in m[i][x].split("\n") if t.endswith(SG.KLASIK_MESAJ)]
        return len(s) == 1 and s[0].startswith("⭐ ") and s[0].count(a) == 1 and s[0].count(b) == 1 and s[0].index(a) <= s[0].index(b) and "{" not in m[i][x]
    PO = [i for i in idler if M.PLAN["ilanlar"][i]["aile"] == "poster"]
    kotu = [(i, x) for i in PO for x in ("en", *M.DILLER) if not kutu_cumlesi(i, x)]
    bak("26: poster metni uc kutuyu da ister, burc adi Ingilizce, hazir mesaj var (10 dil)", not kotu, kotu)
    kotu = [(i, x) for i in idler for x in ("en", *M.DILLER) for t in m[i][x].split("\n") if "4644" in t and "2027-calendar" in t and ("PDF" in m[i][x].split("\n")[m[i][x].split("\n").index(t) - 1]) != (i in PO)]
    bak("27: takvim linkinde PDF yazar (posterde 10 dil); dijital etiketi degismedi", not kotu and all(sum("PDF" in t for t in m[i][x].split("\n") if t.startswith("✦ ")) == 1 for i in PO for x in ("en", *M.DILLER)), kotu)
    en1 = m[PO[0]]["en"]
    bak("takvim etiketi: PDF'li ve PDF'siz Ingilizceden ayni ceviri; dijitalde PDF'li satir DUR", M.link_blogu("de", en1, *M.burclar(M.PLAN["ilanlar"][PO[0]]["cift"]), True) == M.link_blogu("de", once[PO[0]]["en"], *M.burclar(M.PLAN["ilanlar"][PO[0]]["cift"]), True))
    for ad_, en_, pdf_ in (("dijitalde PDF'li takvim satiri", en1, False), ("posterde baska satirda PDF", en1.replace("Printable Version:", "Printable Version (printable PDF):"), True), ("takvim satirinda baska ek", en1.replace("(printable PDF)", "(printed)"), True)):
        try:
            M.link_blogu("de", en_, *M.burclar(M.PLAN["ilanlar"][PO[0]]["cift"]), pdf_)
            bak(ad_ + " DUR", False)
        except SystemExit as h:
            bak(ad_ + " DUR", "taninmadi" in str(h), h)
    bak("yonergedeki sozler siparis sisteminde gecer: 11 karakter bosluk dahil, burc adi, hazir mesaj", SG.ISIM_AZAMI == 11 and SG.MESAJ_AZAMI == 35 and not SG.talimat(SG.KLASIK_MESAJ) and M.PLAN["kutu"]["mesaj"]["yeni"].endswith("Type: " + SG.KLASIK_MESAJ)
        and all(len(b) <= 11 and not SG.yer_tutucu(b) for b in M.PLAN["burc"]["de"]) and not SG.metin_uygun("ANNA MARIA1", "ISIM1", SG.ISIM_AZAMI))
    bak("yaz: once Ingilizce, sonra kutu, sonra ceviriler", all([x for j, x in S.yazim if j == i] == ["en"] + ["kutu"] * (M.PLAN["ilanlar"][i]["aile"] == "poster") + [*M.DILLER] for i in idler))
    bak("yaz: 21 posterin ornegi disinda baslik ve etiket, hicbir ilanda baska alan degismedi", S.baska() == baska)
    YO = "4570160260"
    bak("yaz: 21 posterin orneginde baslik ve etiketler 10 dilde plandaki", S.ust()[YO] == {d: (u["title"], u["tags"]) for d, u in M.PLAN["ilanlar"][YO]["ust"].items()} != ust0[YO] and [i for i in idler if "ust" in M.PLAN["ilanlar"][i]] == [YO])
    bak("yaz: linkler Ingilizcedekilerle ayni sirada ayni", all(re.findall(r"https\S+", m[i][x]) == re.findall(r"https\S+", ORNEK[i]["en"][1]) != [] for i in idler for x in M.DILLER))
    bak("yaz: Drive yedegi eski metin, SONRA kaydi yeni metin", all(json.loads(Path(d, "YEDEK", i + ".json").read_text())[x]["description"] == once[i][x] for i in idler for x in M.diller(M.PLAN["ilanlar"][i]))
        and all(json.loads((o / "SONRA" / (i + ".json")).read_text())["ceviri"]["ru"]["description"] == m[i]["ru"] for i in idler) and DRIVE["n"] == 5)
    n = S.istek
    r, _ = kos(S, "yaz", d)
    bak("ikinci yaz hicbir sey yazmaz", r == 0 and len(S.yazim) == 53, (r, S.istek - n))
    bak("kontrol yeni PASS, eski FAIL", kos(S, "kontrol", d)[0] == 0 and kos(S, "kontrol", d, hedef="eski")[0] == 1)
    # --- oteki araclarla sira: ceviri yazilinca posterin geri modu hic yazmadan durur, ceviri geri'den sonra surer
    P = T.plan_kur("LEO_LEO")
    T.sec(P)
    Y = dict(ceviri={x: dict(title=t[0], description=M.duz(t[1]), tags=t[2]) for x, t in ORNEK[LL]["ceviri"].items()})
    tanir = lambda metin: all(M.duz(metin[x]) == Y["ceviri"][x]["description"] for x in M.DILLER)     # noqa: E731  uygula()'nin ilk kapisi ayni karsilastirmayi yapar
    bak("poster aracinin on kapisi (ayni karsilastirma, zayif test) yeni metni tanimaz: once ceviri geri", not tanir(S.metin()[LL]))
    # --- geri
    r, _ = kos(S, "geri", d, ilan=LL)
    bak("geri tek ilan", r == 0 and S.metin()[LL] == once[LL] and tanir(S.metin()[LL]) and S.metin()[DJ] == m[DJ] and len(S.yazim) == 64, (r, kos.log))
    r, _ = kos(S, "geri", d)
    bak("geri hepsi: harfi harfine eski metin, baska degisiklik yok", r == 0 and S.metin() == once and S.baska() == baska and S.ust() == ust0, r)
    bak("geri sonrasi kontrol eski PASS", kos(S, "kontrol", d, hedef="eski")[0] == 0)
    bak("geri sonrasi yeniden yaz", kos(S, "yaz", d)[0] == 0 and S.metin() == m and imzali(S, "yeni"))
    S2 = Magaza([LL])
    S2.I[LL]["cev"] = copy.deepcopy(S.I[LL]["cev"])
    bak("yedek yoksa geri yazmaz", kos(S2, "geri", yeni(), ilan=LL)[0] == 1 and "yedegi yok" in kos.log and not S2.yazim)
    # --- durmasi gerekenler: hicbir yazim olmaz
    def bozuk(ad, boz, soz="hicbir ilana yazilmadi", mod="yaz", **ek):
        X = Magaza()
        boz(X)
        r, _ = kos(X, mod, yeni(), **ek)
        bak("DUR: " + ad, dur_mu(r, soz) and not X.yazim, (r, kos.log))

    def metin_boz(i, dil, f):
        def g(X):
            t = X.I[i]["cev"][dil]
            t["description"] = f(t["description"])
        return g
    son = idler[-1]
    bozuk("son ilanda tek harf elle degismis -> grubun hicbirine", metin_boz(son, "ja", lambda t: t + "。"))
    bozuk("ilan taslak", lambda X: X.I[LL]["L"].update(state="draft"))
    bozuk("Ingilizce metinde link degismis", lambda X: X.I[LL]["L"].update(description=X.I[LL]["L"]["description"].replace("4633", "4634")))
    bozuk("Ingilizce metinde link bolumu yok", lambda X: X.I[LL]["L"].update(description=X.I[LL]["L"]["description"].split("MORE FOR")[0]))
    bozuk("ceviri bos", metin_boz(LL, "sv", lambda t: ""))
    bozuk("etiketsiz ceviri", lambda X: X.I[LL]["cev"]["de"].update(tags=[]))
    bozuk("gorsel kaydi yok (ilan kapisi)", lambda X: None, durum=False)
    bozuk("confirm yanlis", lambda X: None, "gerekli", confirm="EVET")
    bozuk("yeni ceviri baska: plan ozeti tutmaz", lambda X: M.PLAN["ilanlar"][LL]["yeni"].update(de="0" * 64))
    M.PLAN["ilanlar"][LL] = copy.deepcopy(ASIL_PLAN["ilanlar"][LL])
    ek = M.PLAN["etiket"]["de"]["Printable"]
    M.PLAN["etiket"]["de"]["Printable"] = "{X} 14 Größen:"
    asil_ozet, M.ozet = M.ozet, lambda t: asil_ozet(t) if "14 Größen" not in t else "x"
    for i in idler:
        M.PLAN["ilanlar"][i]["yeni"]["de"] = "x"
    r, _ = kos(X := Magaza(), "yaz", yeni())
    bak("DUR: ilan kapisi yeni metindeki boy hatasini yakalar", dur_mu(r) and "CEVIRI_BOY" in kos.log and not X.yazim, (r, kos.log))
    M.ozet, M.PLAN["etiket"]["de"]["Printable"] = asil_ozet, ek
    M.PLAN["ilanlar"] = copy.deepcopy(ASIL_PLAN["ilanlar"])
    for t in ("premium", "Prodigi", "a \u2014 b"):
        try:
            M.metin_kapisi(LL, dict(aile="poster"), {"de": dict(title="x", tags=["x"], description=E.ARTWORK_NOTE["de"] + t)})
            bak(f"yasak: {t}", False)
        except (SystemExit, Exception):
            bak(f"yasak: {t}", True)
    DRIVE["kapali"] = True
    bozuk("Drive yedegi yazilamadi", lambda X: None, "yedegi Drive'a kaydedilemedi")
    DRIVE["kapali"] = False
    # --- toplu okuma bayat / araya giren degisiklik / yarim kalma / kota
    S = Magaza()
    S.toplu_boz = lambda R: R[0]["translations"]["de"].update(description="bayat")
    bak("toplu okuma bayat: tekil okuma karar verir", kos(S, "yaz", yeni())[0] == 0 and S.metin() == m)
    S = Magaza()
    S.araya = lambda X, i, dil: X.I[i]["cev"]["pl"].update(description="elle") if i == LL else None
    r, _ = kos(S, "yaz", yeni())
    bak("provadan sonra elle degisen ilana hic yazilmaz", dur_mu(r, "elle degismis") and not [y for y in S.yazim if y[0] == LL] and S.metin()[LL]["pl"] == "elle", r)
    S = Magaza()
    S.kapat = 3                                            # prova (2 istek) bittikten sonra ilk ilan yayindan kalkar
    r, _ = kos(S, "yaz", yeni())
    bak("provadan sonra yayindan kalkan ilana yazilmaz", dur_mu(r, "yayinda degil") and not S.yazim, r)
    for durum_ in ("inactive", "draft"):
        S, d = Magaza([LL]), yeni()
        M.PLAN["gruplar"]["t"], Magaza.kapat, Magaza.kapali = [LL], 14, durum_                # 2 prova + 1 ilan + 9 dil + kutu okuma; 14 = PATCH'ten hemen onceki durum okumasi
        r, _ = kos(S, "yaz", d)
        Magaza.kapat, Magaza.kapali = None, "inactive"
        bak(f"PATCH'ten hemen once {durum_}: hicbir sey yazilmaz (taslak yayina alinmaz)", dur_mu(r, "hicbir metin yazilmadi") and not S.yazim, r)
    M.PLAN["gruplar"]["t"] = idler
    S = Magaza()
    S.araya = lambda X, i, dil: X.I[i]["L"].update(description="elle") if (i, dil) == (LL, "ru") else None
    r, _ = kos(S, "yaz", yeni())
    bak("diller okunurken Ingilizce metin elle degisirse ezilmez", dur_mu(r, "az once degisti") and S.metin()[LL]["en"] == "elle" and not [y for y in S.yazim if y[0] == LL], r)
    S, d = Magaza([LL]), yeni()
    M.PLAN["gruplar"]["t"], S.en_degistir = [LL], True
    r, _ = kos(S, "yaz", d)
    bak("Etsy yalniz Ingilizceyi degistirirse geri okuma yakalar", dur_mu(r, "aciklama_en"), r)
    S.en_degistir = False
    bak("... ve geri modu eski metne dondurur", kos(S, "geri", d)[0] == 0 and S.metin()[LL] == once[LL])
    S, d = Magaza([LL]), yeni()
    S.yan = dict(processing_max=99)
    r, _ = kos(S, "yaz", d)
    bak("PATCH baska alani degistirirse geri okuma yakalar", dur_mu(r, "alan_processing_max") and "GERI ALMAZ" in r, r)
    S.yan = {}
    bak("... yeniden yaz ve kontrol da ayni farki gorur", dur_mu(kos(S, "yaz", d)[0], "alan_processing_max") and kos(S, "kontrol", d)[0] == 1)
    bak("... geri metni dondurur", kos(S, "geri", d)[0] == 0 and S.metin()[LL] == once[LL])
    for alan_, ad in (("description", "aciklama_en"), ("title", "title_en")):
        S, d = Magaza([LL]), yeni()
        kos(S, "yaz", d)
        S.I[LL]["L"][alan_] = "elle"
        r, o = kos(S, "kontrol", d)
        bak(f"kontrol Ingilizceye de bakar: {ad}", r == 1 and json.loads((o / "KONTROL.json").read_text())["kotu"] == {f"LEO_LEO {LL}": [ad]}, r)
    S, d = Magaza([LL]), yeni()
    kos(S, "yaz", d)
    n, Magaza.kapat, Magaza.kapali = len(S.yazim), S.istek + 13, "draft"      # geri: 1 kota + 1 ilan + 9 dil + kutu okuma; 13 = PATCH oncesi okuma
    r, _ = kos(S, "geri", d)
    Magaza.kapat, Magaza.kapali = None, "inactive"
    bak("geri modunda da taslaga PATCH yok", len(S.yazim) == n and S.I[LL]["L"]["state"] == "draft" and "hicbir metin yazilmadi" in kos.log, (r, kos.log))
    S, M.PLAN["gruplar"]["t"] = Magaza([DJ]), [DJ]
    S.kapat = 3
    r, _ = kos(S, "yaz", yeni())
    bak("dijital: provadan sonra yayindan kalkan ilana yazilmaz", dur_mu(r, "yayinda degil") and not S.yazim, r)
    M.PLAN["gruplar"]["t"] = idler
    for kotu in ("premium", "a \u2014 b"):
        try:
            M.metin_kapisi(LL, dict(aile="poster"), {"en": dict(title="x", tags=["x"], description=m[LL]["en"] + " " + kotu)})
            bak(f"yasak (Ingilizce): {kotu}", False)
        except SystemExit:
            bak(f"yasak (Ingilizce): {kotu}", True)
    PY, u = M.PLAN["ilanlar"][YO], M.PLAN["ilanlar"][YO]["ust"]
    iyi = lambda d, **k: {d: dict(title=u[d]["title"], tags=u[d]["tags"], description=m[YO][d]) | k}     # noqa: E731
    M.metin_kapisi(YO, PY, iyi("en") | iyi("fr"))
    for ad, d, k in (("baslikta yasak soz", "en", dict(title="Museum Print")), ("baslikta uzun tire", "fr", dict(title="a \u2013 b")), ("baslik 141", "en", dict(title="a" * 141)), ("bos baslik", "de", dict(title="")), ("12 etiket", "en", dict(tags=u["en"]["tags"][:12])),
                     ("tekrarli etiket", "de", dict(tags=u["de"]["tags"][:12] + [u["de"]["tags"][0].upper()])), ("14 etiket, biri tekrar", "de", dict(tags=u["de"]["tags"] + u["de"]["tags"][:1])), ("21 karakter", "es", dict(tags=u["es"]["tags"][:12] + ["a" * 21])), ("noktali etiket", "de", dict(tags=u["de"]["tags"][:12] + ["1. jahrestag"])), ("etikette yasak soz", "en", dict(tags=u["en"]["tags"][:12] + ["museum print"]))):
        try:
            M.metin_kapisi(YO, PY, iyi(d, **k))
            bak(f"21 posterin kapisi: {ad}", False)
        except SystemExit:
            bak(f"21 posterin kapisi: {ad}", True)
    M.PLAN["gruplar"]["t"] = [YO]
    for ad, boz in (("Ingilizce baslik", lambda X: X.I[YO]["L"].update(title="elle")), ("Ingilizce etiket", lambda X: X.I[YO]["L"]["tags"].pop()), ("Fransizca baslik", lambda X: X.I[YO]["cev"]["fr"].update(title="elle")), ("Japonca etiket", lambda X: X.I[YO]["cev"]["ja"]["tags"].pop())):
        X = Magaza([YO])
        boz(X)
        r, _ = kos(X, "yaz", yeni())
        bak(f"21 poster: {ad} elle degismisse yazilmaz", dur_mu(r, "hicbir ilana yazilmadi") and not X.yazim, (r, kos.log))
        S, d = Magaza([YO]), yeni()
        kos(S, "yaz", d)
        boz(S)
        n = len(S.yazim)
        r, _ = kos(S, "kontrol", d)
        bak(f"21 poster: kontrol {ad} farkini gorur, geri o ilana dokunmaz", r == 1 and re.search(r"(title|tags)_(en|fr|ja)", kos.log) and "aciklama" not in kos.log and kos(S, "geri", d)[0] == 1 and len(S.yazim) == n, (r, kos.log))
    S, d = Magaza([YO]), yeni()
    kos(S, "yaz", d)
    bak("21 poster: kontrol eski, yazilmis ilanda FAIL; geri baslik ve etiketi 10 dilde dondurur; kontrol eski PASS", kos(S, "kontrol", d, hedef="eski")[0] == 1 and kos(S, "geri", d)[0] == 0 and S.ust()[YO] == ust0[YO] and S.metin()[YO] == once[YO] and imzali(S, "eski") and kos(S, "kontrol", d, hedef="eski")[0] == 0)
    S, d = Magaza([YO]), yeni()
    S.etiket_boz = True
    r, _ = kos(S, "yaz", d)
    S.etiket_boz = False
    bak("21 poster: Etsy bir etiketi atarsa geri okuma yakalar, geri modu dondurur", dur_mu(r, "tags_en") and kos(S, "geri", d)[0] == 0 and S.ust()[YO] == ust0[YO] and S.metin()[YO] == once[YO], r)
    for kes in range(1, 12):
        S, d = Magaza([YO]), yeni()
        S.kes = kes
        r, _ = kos(S, "yaz", d)
        S.kes = None
        ara = (S.metin(), S.ust())
        k1 = kos(S, "geri", d)[0] == 0 and S.metin()[YO] == once[YO] and S.ust()[YO] == ust0[YO] or kes == 1 and ara == ({YO: once[YO]}, {YO: ust0[YO]})
        k2 = kos(S, "yaz", d)[0] == 0 and imzali(S, "yeni")
        if not (r != 0 and k1 and k2):
            bak(f"21 poster: {kes}. yazimda kopan ilan", False, (r, k1, k2, kos.log))
    bak("21 poster: 11 yazimin her birinde kopma denendi, geri ve yeniden yazma tam", True)
    gor2, kapi_ = [], M.K.kapi
    M.K.kapi = lambda yeni_, eski_: gor2.append((yeni_["baslik"], yeni_["etiket"], yeni_["ceviri"]["de"]["baslik"], eski_["baslik"]))
    kos(Magaza([YO]), "prova", yeni())
    M.K.kapi, M.PLAN["gruplar"]["t"] = kapi_, idler
    bak("ilan kapisi YENI baslik ve etiketleri gorur", gor2 == [(u["en"]["title"], u["en"]["tags"], u["de"]["title"], ust0[YO]["en"][0])], gor2)
    bekle_, X = M.PLAN["bekle"], Magaza()
    bak("plan: dijital gruplar kapali", ASIL_PLAN["bekle"] == {"dijital_deneme": "9999-12-31", "dijital": "9999-12-31"})
    for gun, tamam in (("2999-01-01", False), ("2020-01-01", True)):
        M.PLAN["bekle"] = {"t": gun}
        r, _ = kos(X, "yaz", yeni())
        bak(f"bekle {gun}: " + ("yazar" if tamam else "yazmaz, prova calisir"), r == 0 and X.yazim if tamam else dur_mu(r, "once yazilmaz") and not X.istek and kos(X, "prova", yeni())[0] == 0 and not X.yazim, r)
    M.PLAN["bekle"] = bekle_
    for ad, boz in (("adi", dict(question_text="Your Message")), ("siniri", dict(max_allowed_characters=36)), ("turu", dict(question_type="dropdown", options=[]))):
        X = Magaza()
        X.I[LL]["soru"][2].update(boz)
        r, _ = kos(X, "yaz", yeni())
        bak(f"DUR: mesaj kutusunun {ad} beklenen degil", dur_mu(r, "hicbir ilana yazilmadi") and "kutu" in kos.log and not X.yazim, (r, kos.log))
    kapi_, gor = M.K.kapi, []
    M.K.kapi = lambda yeni_, eski_: gor.append((yeni_["soru"][0]["yonerge"], eski_["soru"][0]["yonerge"]))
    M.PLAN["gruplar"]["t"] = [LL]
    kos(Magaza([LL]), "prova", yeni())
    M.K.kapi, M.PLAN["gruplar"]["t"] = kapi_, idler
    bak("ilan kapisi YENI kutu yonergesini gorur", gor == [(M.PLAN["kutu"]["isim"]["yeni"].format(X="Leo"), M.PLAN["kutu"]["isim"]["eski"])], gor)
    for ad, boz in (("adi", dict(question_text="Name Below Leo")), ("siniri", dict(max_allowed_characters=12)), ("yonergesi", dict(instructions="elle")), ("zorunlulugu", dict(required=False))):
        X = Magaza()
        X.I[LL]["soru"][0].update(boz)
        r, _ = kos(X, "yaz", yeni())
        bak(f"DUR: siparis kutusunun {ad} beklenen degil", dur_mu(r, "hicbir ilana yazilmadi") and "kutu" in kos.log and not X.yazim, (r, kos.log))
    S, d = Magaza([LL]), yeni()
    M.PLAN["gruplar"]["t"] = [LL]
    S.araya = lambda X, i, dil: X.I[i]["soru"][0].update(instructions="elle") if dil == "ru" else None
    r, _ = kos(S, "yaz", d)
    bak("provadan sonra elle degisen kutu ezilmez", dur_mu(r, "yonergesi elle degismis") and not S.yazim, r)
    S, d = Magaza([LL]), yeni()
    kos(S, "yaz", d)
    S.I[LL]["soru"][2]["instructions"] = "elle"
    r, _ = kos(S, "geri", d)
    bak("geri: taninmayan kutu bildirilir, metinler yine geri alinir, kutuya dokunulmaz", r == 1 and "siparis_kutulari" in kos.log and {k: v for k, v in S.metin()[LL].items() if k != "kutu"} == {k: v for k, v in once[LL].items() if k != "kutu"} and S.metin()[LL]["kutu"][2] == "elle", (r, kos.log))
    S, d = Magaza([LL]), yeni()
    kos(S, "yaz", d)
    S.I[LL]["soru"][2]["instructions"] = "elle"
    bak("kontrol kutulara da bakar", kos(S, "kontrol", d)[0] == 1 and "siparis_kutulari" in kos.log)
    M.PLAN["gruplar"]["t"] = idler
    kod = Path(M.__file__).read_text(encoding="utf-8")
    kor = kod.replace('    if L.get("state") != "active":\n        raise SystemExit("DUR: ilan yayinda degil; hicbir metin yazilmadi")\n', "")
    bak("yayin kilidi tarayicisi PATCH'i gorur: durum korumasi silinirse 'taslak' der", kor != kod and EK.betik_analizi(kor)[0] == "taslak", (EK.betik_analizi(kod)[:2], EK.betik_analizi(kor)[:2]))
    C = dict(ilan=dict(Magaza([LL]).I[LL]["L"], images=[]), envanter=Magaza([LL]).I[LL]["inv"], soru={}, ceviri={x: M.ceviri_al(None) for x in M.DILLER})
    asil_hal, M.K.hal = M.K.hal, lambda L, y: L["description"]
    bak("ilan kapisi YENI Ingilizce metni gorur", M.hal(C, {}, {}, C["ceviri"] | {"en": dict(title="x", tags=[], description="YENI")}) == "YENI")
    M.K.hal = asil_hal
    for kip, t in (("Ingilizce metin elle degismis", dict(description="elle")), ("Ingilizce metin zaten elle eklenmis", dict(description=m[LL]["en"].replace("Need it", "Want it")))):
        X = Magaza()
        X.I[LL]["L"].update({k: html.escape(v) for k, v in t.items()})
        r, _ = kos(X, "yaz", yeni())
        bak("DUR: " + kip, dur_mu(r, "hicbir ilana yazilmadi") and "en: canli metin" in kos.log and not X.yazim, (r, kos.log))
    S, d = Magaza(), yeni()
    S.kes = 2                                              # Ingilizce yazildi, kutu yazimi kopti
    r, _ = kos(S, "yaz", d)
    S.kes, i0 = None, idler[0]
    bak("Ingilizceden sonra kopan ilan geri alinir", dur_mu(r) or r != 0, r)
    bak("Ingilizceden sonra kopan ilan: geri tam eski hal", S.metin()[i0]["en"] != once[i0]["en"] and kos(S, "geri", d)[0] == 0 and S.metin() == once)
    S, d = Magaza(), yeni()
    S.kes = 2
    kos(S, "yaz", d)
    S.kes = None
    bak("kutu yazimi kopan ilan yeniden kosuda tamamlanir", S.metin()[i0]["kutu"] == once[i0]["kutu"] and kos(S, "yaz", d)[0] == 0 and S.metin() == m)
    S, d = Magaza(), yeni()
    S.kayip = 1                                            # PATCH islendi ama yanit 502
    r, _ = kos(S, "yaz", d)
    bak("PATCH yaniti kaybolursa sonuc yine tam", S.metin() == m or kos(S, "yaz", d)[0] == 0 and S.metin() == m, r)
    e = ORNEK[LL]["ceviri"]["nl"][1]
    try:
        M.yeni_metin("poster", "nl", e + "\n" + M.PLAN["duzeltme"]["poster"]["nl"][0]["eski"], ORNEK[LL]["en"][1], "LEO_LEO")
        bak("cumle iki kez gecerse DUR", False)
    except SystemExit as x:
        bak("cumle iki kez gecerse DUR", "2 kez" in str(x), x)
    S, d = Magaza(), yeni()
    S.kes = 14
    r, _ = kos(S, "yaz", d)
    ara = S.metin()
    S.kes = None
    r2, _ = kos(S, "yaz", d)
    bak("yarida kalan kosu kaldigi yerden surer", r != 0 and ara != m and r2 == 0 and S.metin() == m and len(S.yazim) == 54, (r, r2, len(S.yazim)))
    r, _ = kos(S, "geri", d)
    bak("yarim + devam sonrasi geri: tam eski hal", r == 0 and S.metin() == once, r)
    S, d = Magaza(), yeni()
    S.kes = 14
    kos(S, "yaz", d)
    S.kes = None
    bak("yarim ilan geri alinir", kos(S, "geri", d)[0] == 0 and S.metin() == once)
    S = Magaza()
    S.bayat = 3
    bak("geri okuma bayatsa beklenir", kos(S, "yaz", yeni())[0] == 0 and S.metin() == m)
    S = Magaza(kota=M.ISTEK + 9)
    r, o = kos(S, "yaz", yeni())
    bak("kota yetmezse yeni ilana baslanmaz", r == 1 and not S.yazim and "KOTA" in (o / "RAPOR.json").read_text(), r)
    S = Magaza(kota=150)
    S.dus = 1
    r, _ = kos(S, "yaz", yeni())
    tam = [i for i in idler if S.metin()[i] == m[i]]
    bak("kota ortada biterse yarim ilan kalmaz", r == 1 and 0 < len(tam) < 5 and all(S.metin()[i] in (m[i], once[i]) for i in idler), (r, len(tam)))
    S, d = Magaza(), yeni()
    S.kayip = 7
    r, _ = kos(S, "yaz", d)
    bak("yazilan ama cevabi kaybolan istek: metin dogru, bir kez daha gonderilir", r == 0 and S.metin() == m and len(S.yazim) == 54, (r, len(S.yazim)))
    S, d = Magaza(), yeni()
    S.kes = 14
    kos(S, "yaz", d)
    S.kes, ilk = None, S.yazim[-1][0]
    for f in Path(d, "YEDEK").iterdir():
        f.unlink()
    n = len(S.yazim)
    r, _ = kos(S, "yaz", d)
    bak("yarim ilanin yedegi yoksa eksik yedek yazilmaz, ilana da yazilmaz", dur_mu(r, "yedegi yok") and len(S.yazim) == n and not list(Path(d, "YEDEK").iterdir()), (r, ilk))
    S, d = Magaza(), yeni()
    S.degistir = True
    r, _ = kos(S, "yaz", d)
    r2, _ = kos(S, "yaz", d)
    ilk = S.yazim[0][0]
    S.degistir = False
    n = len(S.yazim)
    r3, _ = kos(S, "geri", d, ilan=ilk)
    bak("Etsy metni degistirirse: ilk ilanda durur, yeniden yazmaz, geri modu eski metne dondurur", dur_mu(r, "geri okuma tutmadi") and dur_mu(r2, "tutmadi") and n == 11 and r3 == 0 and S.metin() == once, (r, r2, r3, n))
    S, d = Magaza(), yeni()
    kos(S, "yaz", d)
    S.I[idler[0]]["cev"]["de"]["description"] = "elle"
    r, o = kos(S, "geri", d)
    bak("geri: elle degisen ilan atlanir, otekiler doner, cikis 1", r == 1 and all(S.metin()[i] == once[i] for i in idler[1:]) and S.metin()[idler[0]]["de"] == "elle" and "DURDU" in (o / "RAPOR.json").read_text(), r)
    try:
        M.main(["--mod", "yaz", "--grup", "t", "--confirm", "CEVIRI_CANLI"])
        bak("yedek-uzak olmadan yaz DUR", False)
    except SystemExit as x:
        bak("yedek-uzak olmadan yaz DUR", "yedek-uzak" in str(x), x)
    # --- istemci izin listesi
    A = M.Istemci(Token())
    for f in (lambda: A.patch("/shops/1/listings/1", {"description": "x"}), lambda: A.put("/shops/1/listings/1/translations/de", {"title": "a", "description": "b", "tags": "c"}),
              lambda: A.delete("/shops/1/listings/1/images/1"), lambda: A.post_file("/shops/1/listings/1/images", {}), lambda: A.put_json("/listings/1/inventory", {})):
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                f()
                r = "yazdi"
            except SystemExit as e:
                r = str(e)
        bak("izinsiz yazma YASAK", "YASAK yazma" in r, r)
    P42, DEN, ucu = M.PLAN["gruplar"]["poster_kalan"][0], M.PLAN["gruplar"]["poster_deneme"][0], {"title": "x", "description": "x", "tags": "x"}
    for i, v, tamam in ((DEN, ucu, True), (P42, {"description": "x"}, True), (P42, ucu, False), (DJ, ucu, False), (DEN, {"description": "x"}, False)):
        A.beklenen = (f"/shops/1/listings/{i}", v)
        try:
            A._izin("PATCH", f"/shops/1/listings/{i}", v)
            r = True
        except SystemExit:
            r = False
        bak(f"izin listesi PATCH {i} {sorted(v)}: " + ("izinli" if tamam else "yasak"), r == tamam)
    M.PLAN["ilanlar"][P42]["ust"] = M.PLAN["ilanlar"][DEN]["ust"]
    try:
        M.grup("poster_kalan")
        bak("57'den bir ilan yanlislikla baslik listesine girerse DUR", False)
    except SystemExit as x:
        bak("57'den bir ilan yanlislikla baslik listesine girerse DUR", "grupla tutmuyor" in str(x), x)
    del M.PLAN["ilanlar"][P42]["ust"]
    for yontem, yol, v in (("PATCH", "/shops/1/listings/1", {"description": "x", "state": "active"}), ("PATCH", "/shops/1/listings/1", {"title": "x"}), ("PATCH", "/shops/1/listings/1", {"title": "x", "description": "x", "tags": "x", "price": 1}), ("PATCH", "/shops/1/listings/1", {"title": "x", "description": "x"}), ("PATCH", "/shops/1/listings/1/inventory", {"description": "x"}),
                           ("POST", "/shops/1/listings/1", {"description": "x"}), ("POST", "/shops/1/listings/1/personalization", {"personalization_questions": []}),
                           ("POST", "/shops/1/listings/1/images", {"personalization_questions": []})):
        A.beklenen = (yol, v)                              # beklenen olsa bile bicim izin listesinde degil
        try:
            A._izin(yontem, yol, v)
            bak(f"izin listesi {yontem} {yol} {sorted(v)}", False)
        except SystemExit:
            bak(f"izin listesi {yontem} {yol} {sorted(v)}", True)
    yol = "/shops/1/listings/1/personalization" + M.SORU_EK
    for ad, bek, v in (("beklenmeyen govde", (yol, {"personalization_questions": []}), {"personalization_questions": [1]}), ("beklenen yok", None, {"personalization_questions": []}), ("fazla anahtar", (yol, {"personalization_questions": [], "x": 1}), {"personalization_questions": [], "x": 1})):
        A.beklenen = bek
        try:
            A._izin("POST", yol, v)
            bak(f"izin listesi kutu POST: {ad}", False)
        except SystemExit:
            bak(f"izin listesi kutu POST: {ad}", True)
    # --- istek sayisi (kota tahmini)
    S = Magaza([LL])
    M.PLAN["gruplar"]["t"] = [LL]
    d = yeni()
    kos(S, "yaz", d)
    print("ilan basina istek (1 ilanlik kosuda, prova dahil):", S.istek)
    bak("istek sayisi sinirda", S.istek == 2 + 24, S.istek)
    n0, y0 = S.istek, len(S.yazim)
    r, o = kos(S, "yaz", d)
    bak("bitmis ilan yeniden yazilmaz, yalniz provada okunur (2 istek)", r == 0 and S.istek - n0 == 2 and len(S.yazim) == y0 and "ZATEN TAMAM" in (o / "RAPOR.json").read_text(), S.istek - n0)
    f = Path(d, "YEDEK", LL + ".json")
    asil_ = json.loads(f.read_text(encoding="utf-8"))
    for ad, boz in (("bozuk", dict(asil_, de=dict(asil_["de"], description="x"))), ("eksik", {k: v for k, v in asil_.items() if k != "de"})):
        f.write_text(json.dumps(boz), encoding="utf-8")
        r, _ = kos(S, "yaz", d)
        bak(f"bitmis ilanin yedegi {ad}: atlanmaz, DUR", dur_mu(r, "yedegi yok ya da bozuk") and len(S.yazim) == y0, r)
    # --- is akisi
    Y = (KOK / ".github/workflows/ceviri-guncelle.yml").read_text(encoding="utf-8")
    w = "(inputs.mod == 'yaz' && inputs.confirm == 'CEVIRI_CANLI') || (inputs.mod == 'geri' && inputs.confirm == 'CEVIRI_GERI')"
    bak("is akisi: kapi sablonu birebir", EK.kapili_if(w) in Y and EK.onay_sonucu_metni(w) in Y and "environment: serdar-yayin" in Y)
    satir = [x.strip() for x in Y.splitlines() if '[[ "$GRUP" =~' in x]
    secenek = re.search(r"grup: .*options: \[([^\]]+)\]", Y)[1].split(", ")
    gecen = [x for x in g if __import__("subprocess").call(["bash", "-euo", "pipefail", "-c", satir[0]], env={**os.environ, "GRUP": x}, stdout=-3) == 0] if len(satir) == 1 else []
    bak("is akisi: plandaki her grup secenekte var ve girdi kapisindan gecer", secenek == list(g) == gecen, (secenek, gecen))
    bak("is akisi: once kilit, sonra token", 0 < Y.index("kilit_bekle.py") < Y.index("ETSY_TOKEN.json _work") if "ETSY_TOKEN.json _work" in Y else Y.index("kilit_bekle.py") < Y.index("ETSY_TOKEN.json\""))
    # --- butun plan (yerel, istege bagli)
    if len(sys.argv) > 1:
        TAM = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        for ad, ids in g.items():
            M.PLAN["gruplar"][ad] = ids
            S, d = Magaza(ids, metin=TAM), yeni()
            e, b, u0 = S.metin(), S.baska(), S.ust()
            M.PLAN["bekle"] = {}
            r, _ = kos(S, "yaz", d, grup=ad)
            ok = r == 0 and imzali(S, "yeni") and S.baska() == b
            n = S.istek
            r2, _ = kos(S, "geri", d, grup=ad)
            bak(f"tam grup {ad}: {len(ids)} ilan, {len(S.yazim) // 2} yazim, {n} istek; geri", ok and r2 == 0 and S.metin() == e and S.ust() == u0, (r, r2, kos.log[-900:]))
    print(f"SONUC: {len(HATA)} FAIL")
    return 1 if HATA else 0


if __name__ == "__main__":
    sys.exit(main())
