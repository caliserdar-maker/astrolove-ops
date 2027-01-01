#!/usr/bin/env python3
"""ilan_link_34 testi: ag KAPALI, gercek istemci (etsy_common), sahte requests. Kullanim: python3 scripts/etsy/test_ilan_link_34.py"""
import copy
import html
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
import ilan_link_34 as D  # noqa: E402

A, E, K, MD = D.A, D.E, D.K, D.MD
ANLASILIR = copy.deepcopy(A.PLAN)                        # anlasilir-metin isinin kendi plani (temel + acik ekler): kur() onu degistirmeden once
D.kur()
E.mask = lambda v: None
E.time.sleep = K.time.sleep = D.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
KOPUK = E.requests.exceptions.ConnectionError("koptu")
HATA = []
ADRES = "https://www.etsy.com/listing/"


def kontrol(ad, ok):
    print(("PASS " if ok else "FAIL ") + ad)
    if not ok:
        HATA.append(ad)


# ---------------------------------------------------------------- plan
ONAYLI = dict(hayalpanosu="4652605210", anibileti="4652615091", eklipskasasi="4652615757", kaset="4652619466", yildizavi="4652626815", ikiyildiz="4652627383", serviskagidi="4652621440", yildonumu="4652639443",
              yildiztakip="4652633418", dogumayi="4652634172", misafiryildiz="4652641845", gizemyemegi="4652644433", sorudestesi="4652645083", kayipay="4652639234", odulgecesi="4652640176", gunesay="4652653277",
              iskambil="4652653869", falkartlari="4652647832", semboldeste="4652655369", kutlama="4652650256", yildizgozlem="4652657643", gokpasaportu="4652658475", birliktoreni="4652659177", ayabirlikte="4652660197",
              eklipscerceve="4652660941", gokdurumu="4652655090", dogumgunu="4652655808", yukselen="4652672960", dogumtutulma="4652673842", saturndefteri="4652683312", aydongu="4652690425", burcyildiz="4652684884",
              kararcarki="4652725409", onikigece="4652720170")
LID = {u: P["ilan"] for u, P in D.PLAN.items()}
URUN = {n: u for u, n in LID.items()}
kontrol("plan: 31 Ara'nin 34 ilani, numaralar tek", LID == ONAYLI and len(set(LID.values())) == 34)
kontrol("plan: anlasilir_metin bu planla kurulu, ek paket yok, ilk ilan Gok Pasaportu", A.PLAN == D.PLAN and A.ILK == "gokpasaportu" and len(A.GRUP["kalan"]) == 33 and A.ILK not in A.GRUP["kalan"] and A.CONFIRM == D.CONFIRM
        and not set(D.CONFIRM.values()) & {"ANLASILIR_METIN_YAZ", "ANLASILIR_METIN_GERI"})
kontrol("plan: dosya, kapak yok; baslik yalniz Gok Pasaportu'nda", not [u for u, P in D.PLAN.items() if set(P) - {"ilan", "kaynak", "metin", "ozet", "baslik"}] and D.BASLIKLI == ["gokpasaportu"])
ILAN, ESKI, YENI, BASLIK, GELEN = {}, {}, {}, {}, {u: 0 for u in LID}
for u in LID:
    ILAN[u] = json.loads(Path(__file__).with_name(f"dijital_{u}.json").read_text(encoding="utf-8"))
    BASLIK[u] = ILAN[u]["baslik"]
BASLIK["gokpasaportu"] = D.PLAN["gokpasaportu"]["baslik"]["eski"]
# burc tarihi isi (anlasilir-metin "burc" grubu, Serdar 1 Oca 2027 08:21 TR "Evet") bu isten ONCE yazilir: eski cumle, yeni cumle, o isin planindaki yeni ozet (dal kaydi 0dacbde)
BURC = dict(kaset=("• The sign dates can shift by a day from year to year. For a birthday on the first or last day of a sign, look up the exact birth date.",
                   "• The sign dates shift slightly from year to year. For a birthday on or next to the first or last day of a sign, look up the sign for that exact birth date.",
                   "7d4310e95cd55b2e72c01ce2bb19ab8184efdeb27e1ce909470fcfc896864adb"),
            kutlama=("If the birthday is on one of those days, choose the sign they call their own.", "If the birthday is on or near one of those days, choose the sign they call their own.",
                     "c1c8d19fdc56d9af1e61fe3e907b09edb6c4edc7b9b21480d7d1f8fa7c36424b"))


def onceki(u):
    """Bu isten ONCEKI canli metin, plandan BAGIMSIZ kurulur: ilan plani + anlasilir-metin isinin o ilana yazdigi degisiklikler. Ana plan esitlendiyse (yeni hal) bu isin linkleri geri cikarilir."""
    t, a = K.duz(ILAN[u]["aciklama"]), ANLASILIR.get(u)
    if MD.ozet(t) == D.PLAN[u]["ozet"]["yeni"]:
        for c in D.PLAN[u]["metin"][::-1]:
            t = t.replace(c["yeni"], c["eski"])
    if a and a["metin"] and MD.ozet(t) == a["ozet"]["eski"]:
        for c in a["metin"]:
            t = t.replace(c["eski"], c["yeni"])
    if u in BURC and t.count(BURC[u][0]) == 1:
        t = t.replace(BURC[u][0], BURC[u][1])
    return t


for u, P in D.PLAN.items():
    ESKI[u] = onceki(u)
    a = ANLASILIR.get(u)
    ok = MD.ozet(ESKI[u]) == P["ozet"]["eski"] and (u not in BURC or MD.ozet(ESKI[u]) == BURC[u][2] and BURC[u][1] in ESKI[u] and BURC[u][0] not in ESKI[u]) and (u in BURC or not a or not a["metin"] or MD.ozet(ESKI[u]) == a["ozet"]["yeni"]) and (not a or a["ilan"] == P["ilan"])
    YENI[u] = A.metin_isi(P, ESKI[u], "yeni") or ""
    ek = YENI[u].replace(ESKI[u][:ESKI[u].index("\n\nHOW IT WAS MADE\n")], "", 1).split("\n\nHOW IT WAS MADE\n")[0] if ok and YENI[u] else ""
    m = re.fullmatch(rf"\n✦ ([^\n:]+), digital download:\n{re.escape(ADRES)}(\d+)\n✦ ([^\n:]+), digital download:\n{re.escape(ADRES)}(\d+)", ek)
    ok &= bool(m) and len(P["metin"]) == 1 and YENI[u].replace(ek, "", 1) == ESKI[u] and A.metin_isi(P, YENI[u], "yeni") is None and K.duz(A.metin_isi(P, YENI[u], "eski")) == ESKI[u]
    if ok:
        ok &= m[2] != m[4] and all(n in URUN and URUN[n] != u and ADRES + n not in ESKI[u] for n in (m[2], m[4])) and all(K.AD.fullmatch(x + ", digital download") and "  " not in x for x in (m[1], m[3]))
        ok &= re.search(r"\n\nMORE FROM OUR SHOP\n[^\n]+(\n[^\n]+)*\n\nHOW IT WAS MADE\n", YENI[u]) is not None and YENI[u].count("MORE FROM OUR SHOP") == 1 and not re.search("[–—]", ek)
        ok &= sorted(re.findall(rf"{re.escape(ADRES)}\d+", YENI[u])) == sorted(re.findall(rf"{re.escape(ADRES)}\d+", ESKI[u]) + [ADRES + m[2], ADRES + m[4]]) and len(set(re.findall(rf"{re.escape(ADRES)}\d+", YENI[u]))) == len(re.findall(rf"{re.escape(ADRES)}\d+", YENI[u]))
        for ad, n in ((m[1], m[2]), (m[3], m[4])):       # link adi gercekten o ilani anlatiyor mu: adin 4+ harfli her sozu hedef ilanin basliginda ya da aciklamasinda gecer
            hedef = (ILAN[URUN[n]]["baslik"] + " " + ILAN[URUN[n]]["aciklama"]).lower()
            ok &= all(s in hedef for s in re.findall(r"[a-z]{4,}", ad.lower()))
            GELEN[URUN[n]] += 1
    kontrol(f"{u}: eski metin bagimsiz kurulan halle ayni, yalniz iki link satiri eklenir, iki yonde birebir, link adi hedef ilani anlatir", ok)
kontrol("her ilan en az 1 link alir, toplam 68", min(GELEN.values()) >= 1 and sum(GELEN.values()) == 68)
kontrol("anlasilir-metin isinin degistirdigi 20 ilanda eski metin o isin yeni hali", len([u for u in LID if ANLASILIR.get(u, {}).get("metin")]) == 20)
y = Path(__file__).with_name("anlasilir_metin_burc.json")
if y.is_file():                                          # o isin plani depoya girince: buradaki cumleler ve ozetler onunla ayni olmali
    J = json.loads(y.read_text(encoding="utf-8"))
    kontrol("burc isi plani buradaki Kaset ve Kutlama cumleleriyle ayni", all(J[u]["ilan"] == LID[u] and [(c["eski"], c["yeni"]) for c in J[u]["metin"]] == [BURC[u][:2]] and J[u]["ozet"]["yeni"] == BURC[u][2] for u in BURC)
            and not (set(J) & set(LID)) - set(BURC))
B = D.PLAN["gokpasaportu"]["baslik"]
kontrol("baslik: eski yayindaki plan, yeni 15 sozden az, dijital oldugu yazar", ILAN["gokpasaportu"]["baslik"] in (B["eski"], B["yeni"]) and B["yeni"] == "Stargazing Passport for Couples, Printable PDF, 24 Date Nights 2027 to 2030, Digital Download"
        and len(B["yeni"].split()) < 15 and B["yeni"].startswith("Stargazing Passport for Couples,") and D.baslik_kapisi(B) is None)


def durur(f, soz):
    try:
        f()
    except SystemExit as e:
        return soz in str(e.code)
    return False


kontrol("baslik kapisi: 140 ustu, uzun tire, yasak soz DUR", durur(lambda: D.baslik_kapisi(dict(B, yeni="x" * 141)), "gecersiz") and durur(lambda: D.baslik_kapisi(dict(B, yeni="Passport – PDF")), "gecersiz")
        and durur(lambda: D.baslik_kapisi(dict(B, yeni="Premium Stargazing Passport")), "yasak") and durur(lambda: D.baslik_kapisi(dict(B, yeni=" ".join(["a"] * 16))), "gecersiz"))
kontrol("yeni metinlerde yasak ifade yok", not [u for u in LID if E.metin_yasak_kapisi("PATCH", "/shops/1/listings/1", data={"description": YENI[u].replace(ESKI[u][:ESKI[u].index("\n\nMORE FROM OUR SHOP\n")], "")}, mod="UYARI")])


# ---------------------------------------------------------------- sahte magaza
class Yanit:
    def __init__(self, j, kota, kod=200):
        self.j, self.status_code, self.text, self.headers = j, kod, json.dumps(j)[:300], {"x-remaining-today": str(kota)}

    def json(self):
        return copy.deepcopy(self.j)


class Token:
    api_key_header, access_token = "k", "t"

    def __init__(self, *a):
        pass

    def needs_refresh(self):
        return False


def adres(lid, baslik):
    return f"{ADRES}{lid}/{re.sub('[^a-z0-9]+', '-', baslik.lower()).strip('-')}"


class Sahte:
    """kod: {"ACIKLAMA"|"BASLIK": [(http kodu, islendi), ...]}, 0 = kopma. yan(S, ne, lid): yazimdan sonra yan etki."""
    def __init__(self, kota=5000, kod=None, yan=None, ceviri=(), ara=None):
        self.ara, self.tam_okuma = ara, 0
        self.kota, self.bas, self.kod, self.yan, self.ceviri, self.yazim, self.ek = kota, kota, kod or {}, yan, ceviri, [], {}
        self.ilan = {lid: dict(listing_id=int(lid), shop_id=1, state="active", title=html.escape(BASLIK[u]), description=html.escape(ESKI[u]), tags=["a", "b"], quantity=999, views=1, updated_timestamp=1, language="en-US",
                               url=adres(lid, BASLIK[u]), images=[dict(listing_image_id=int(lid) % 1000 * 100 + r, rank=r, alt_text=f"alt {r}") for r in range(1, 4)], price=dict(amount=499, divisor=100, currency_code="USD"))
                     for u, lid in LID.items()}

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        if yol == "/listings/batch":
            assert method == "GET" and len(params["listing_ids"].split(",")) <= 25
            return Yanit(dict(results=[dict(self.ilan[i], personalization=None, videos=[], translations={"en-US": dict(title="t", description=self.ilan[i]["description"]), "de": dict(title="x", description="y") if i in self.ceviri else None})
                                       for i in params["listing_ids"].split(",") if i in self.ilan]), self.kota)
        lid, son = re.search(r"/listings/(\d+)", yol)[1], yol.split("/")[-1]
        if method == "GET":
            if yol == f"/listings/{lid}":
                if self.ara and ("ACIKLAMA", lid) in self.yazim and ("BASLIK", lid) not in self.yazim:      # aciklama yazildi, baslik henuz yazilmadi
                    self.tam_okuma += bool(params)       # 1: aciklamanin geri okumasi, 2: baslik yedegi (ONCE); parametresiz ilk okuma: yazimdan hemen onceki durum okumasi
                    self.ara(self, lid, "yedek" if params and self.tam_okuma == 2 else "son" if not params and self.tam_okuma == 2 else "")
                return Yanit(self.ilan[lid], self.kota)
            assert son in ("personalization", "properties", "inventory", "files", "videos", "variation-images"), yol
            return Yanit(self.ek.setdefault((lid, son), dict(results=[])), self.kota)
        assert method == "PATCH" and yol == f"/shops/1/listings/{lid}" and json is None and not params and len(data) == 1 and next(iter(data)) in ("description", "title") and self.ilan[lid]["state"] == "active", (method, yol, data)
        ne = "ACIKLAMA" if "description" in data else "BASLIK"
        kod, isle = self.kod[ne].pop(0) if self.kod.get(ne) else (200, True)
        self.yazim.append((ne, lid))
        if isle:
            self.ilan[lid].update({a: html.escape(v) for a, v in data.items()})
            self.ilan[lid]["url"] = adres(lid, html.unescape(self.ilan[lid]["title"]))
        if self.yan:
            self.yan(self, ne, lid)
        if kod == 0:
            raise KOPUK
        return Yanit({} if kod < 300 else dict(error="x"), self.kota, kod)

    def post(self, *a, **k):
        raise AssertionError("POST")


def kos(S, mod="yaz", urun="kalan", confirm=None):
    E.requests.request, E.requests.post, E.TokenStore = S.request, S.post, Token
    S.out = Path(tempfile.mkdtemp())
    try:
        return D.main(["--mod", mod, "--urun", urun, "--confirm", D.CONFIRM.get(mod, "") if confirm is None else confirm, "--out", str(S.out)])
    except SystemExit as e:
        return str(e.code)


def durdu(r, soz):
    return isinstance(r, str) and soz in r


TEMIZ = Sahte()
GP = LID["gokpasaportu"]


def hal(S, u, t, baslik=None):
    """Ilanin aciklamasi t halinde, basligi beklenen halde, baska hicbir alan degismemis."""
    L, T = S.ilan[LID[u]], TEMIZ.ilan[LID[u]]
    bas = D.PLAN[u]["baslik"][baslik or t] if u == "gokpasaportu" else BASLIK[u]
    return (K.duz(L["description"]) == {"eski": ESKI, "yeni": YENI}[t][u] and html.unescape(L["title"]) == bas and L["url"] == adres(LID[u], bas)
            and all(L[a] == T[a] for a in L if a not in ("title", "description", "url")))


def plan(S, ad="PLAN.json"):
    return json.loads((S.out / ad).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- akis
S = Sahte()
r = kos(S, "kuru", "hepsi")
kontrol(f"kuru hepsi: yazim yok, 34 ilanda is var, baslik yazilacak, {S.bas - S.kota} istek", r == 0 and not S.yazim and all(plan(S)[u]["kalan_is"] == ["metin"] for u in LID) and plan(S, "BASLIK.json")["yazilacak"] is True and S.bas - S.kota == 4)
kontrol("ilk ilan yazilmadan kalan yazilmaz", durdu(kos(S), "once yalniz gokpasaportu") and not S.yazim)
kontrol("yaz hepsi calismaz", durdu(kos(S, urun="hepsi"), "once yalniz gokpasaportu") and not S.yazim)
kontrol("onay sozu yanlissa yazim yok (bos, baska aracin sozu, geri sozu)", all(durdu(kos(S, urun="gokpasaportu", confirm=c), "--confirm ILAN_LINK_34_YAZ") for c in ("", "ANLASILIR_METIN_YAZ", "ILAN_LINK_34_GERI")) and not S.yazim)
once = S.kota
r = kos(S, urun="gokpasaportu")
tek = once - S.kota
kontrol(f"yaz Gok Pasaportu: {tek} istek, aciklama sonra baslik, otekiler eski", r == 0 and S.yazim == [("ACIKLAMA", GP), ("BASLIK", GP)] and hal(S, "gokpasaportu", "yeni") and all(hal(S, u, "eski") for u in LID if u != "gokpasaportu"))
kontrol("yedekler: aciklama ve baslik icin once / sonra", all((S.out / x).is_file() for x in ("TOPLU.json", "PLAN.json", "BASLIK.json", "gokpasaportu/ONCE.json", "gokpasaportu/SONRA.json", "baslik/ONCE.json", "baslik/SONRA.json")))
once = S.kota
r = kos(S)
cok = once - S.kota
kontrol(f"yaz kalan: {cok} istek, 33 aciklama, baslik yazimi yok, hepsi yeni", r == 0 and len(S.yazim) == 35 and {x for x in S.yazim[2:]} == {("ACIKLAMA", LID[u]) for u in LID if u != "gokpasaportu"} and all(hal(S, u, "yeni") for u in LID))
kontrol(f"kota hesabi: olagan harcama tahmini gercek harcamadan az degil (ilan {A.OLAGAN['metin']} + baslik {D.BASLIK_OLAGAN})", tek <= 3 + A.OLAGAN["metin"] + D.BASLIK_OLAGAN and cok <= 3 + 33 * A.OLAGAN["metin"] and tek - 3 - 16 == D.BASLIK_OLAGAN)
n = len(S.yazim)
kontrol("ikinci yaz hicbir sey yazmaz; kuru 'kalan is' bos, baslik yeni", kos(S) == 0 and kos(S, urun="gokpasaportu") == 0 and len(S.yazim) == n and kos(S, "kuru", "hepsi") == 0 and not any(plan(S)[u]["kalan_is"] for u in LID) and plan(S, "BASLIK.json")["canli"] == "yeni")
kontrol("geri: onay sozu ister", durdu(kos(S, "geri", "hepsi", confirm="ILAN_LINK_34_YAZ"), "--confirm ILAN_LINK_34_GERI") and len(S.yazim) == n)
r = kos(S, "geri", "hepsi")
kontrol("geri hepsi: 34 aciklama ve baslik eski, baska alan ayni", r == 0 and len(S.yazim) == n + 35 and S.yazim[-1] == ("BASLIK", GP) and all(hal(S, u, "eski") for u in LID) and S.ilan == TEMIZ.ilan)

# ---------------------------------------------------------------- bilinen FAIL'ler
S = Sahte()
S.ilan[LID["kaset"]]["description"] += " x"
kontrol("canli metin plandan farkli (elle degismis): hicbir sey yazilmaz", durdu(kos(S, urun="gokpasaportu"), "on kontrol FAIL") is False and kos(S, urun="gokpasaportu") == 0 and S.yazim == [("ACIKLAMA", GP), ("BASLIK", GP)]
        and durdu(kos(S), "on kontrol FAIL") and len(S.yazim) == 2 and durdu(kos(S, "kuru", "hepsi"), "on kontrol FAIL") and "canli aciklama plandaki eski ve yeni metinden farkli" in plan(S)["kaset"]["sorun"])
S = Sahte()
a = ANLASILIR["hayalpanosu"]["metin"][0]
S.ilan[LID["hayalpanosu"]]["description"] = html.escape(ESKI["hayalpanosu"].replace(a["yeni"], a["eski"]))
S.ilan[GP]["description"] = html.escape(ESKI["gokpasaportu"].replace(ANLASILIR["gokpasaportu"]["metin"][0]["yeni"], ANLASILIR["gokpasaportu"]["metin"][0]["eski"]))
kontrol("anlasilir-metin isi henuz yazilmamis ilan: hicbir sey yazilmaz (ilk ilan da, kalan da)", durdu(kos(S, urun="gokpasaportu"), "on kontrol FAIL") and not S.yazim)
S.ilan[GP]["description"] = html.escape(ESKI["gokpasaportu"])
kontrol("anlasilir-metin isi kalan ilanlardan birinde eksik: ilk ilan yazilir, kalan hic baslamaz", kos(S, urun="gokpasaportu") == 0 and durdu(kos(S), "on kontrol FAIL") and len(S.yazim) == 2)
S = Sahte()
S.ilan[LID["ayabirlikte"]]["state"] = "draft"
kontrol("link verilen ilan yayinda degil: ilk ilan da yazilmaz", durdu(kos(S, urun="gokpasaportu"), "yayinda olmayan ilan var") and durdu(kos(S, "kuru", "hepsi"), "yayinda olmayan") and not S.yazim)
S = Sahte(ceviri=(GP,))
kontrol("ilanda ceviri var: yazilmaz", durdu(kos(S, urun="gokpasaportu"), "ceviri var") and not S.yazim)
S = Sahte()
S.ilan[GP]["title"] = "Stargazing Passport, elle degismis"
kontrol("canli baslik plandaki iki halden biri degil: hicbir sey yazilmaz", durdu(kos(S, urun="gokpasaportu"), "canli baslik plandaki iki basliktan biri degil") and durdu(kos(S, "kuru", "hepsi"), "canli baslik") and not S.yazim)
S = Sahte(kota=100)
kontrol("kota aciklama + baslik icin yetmiyorsa hicbir sey yazilmaz", durdu(kos(S, urun="gokpasaportu"), "yetmez") and not S.yazim)
S = Sahte(kota=D.BASLIK_ISTEK + A.istek(D.PLAN["gokpasaportu"], dict(metin=True, dosya=False, kapak=False)) + E.KOTA_SINIRI + 2)
kontrol("kota tam sinirda: ilk ilan yazilir, kota 10'un altina inmez", kos(S, urun="gokpasaportu") == 0 and len(S.yazim) == 2 and S.kota >= E.KOTA_SINIRI)
S = Sahte()
kos(S, urun="gokpasaportu")
S.kota = 300
kontrol("kalan icin kota yetmiyorsa hicbir sey yazilmaz", durdu(kos(S), "kalan kota") and len(S.yazim) == 2)
S = Sahte(kod=dict(BASLIK=[(0, True)]))
kontrol("baslik yazim cevabi kayboldu ama islendi: geri okuma PASS", kos(S, urun="gokpasaportu") == 0 and hal(S, "gokpasaportu", "yeni"))
S = Sahte(kod=dict(BASLIK=[(500, False)] * 9))
r = kos(S, urun="gokpasaportu")
kontrol("baslik yazilamadi: DUR, aciklama yeni baslik eski; kalan baslamaz", durdu(r, "baslik geri okuma FAIL: baslik YAZILMADI") and hal(S, "gokpasaportu", "yeni", "eski") and durdu(kos(S), "basligi henuz yeni halde degil") and ("BASLIK", GP) in S.yazim
        and not [x for x in S.yazim if x[1] != GP])
S.kod = {}
n = len(S.yazim)
kontrol("yarida kalan ilk ilan: ayni komut yalniz basligi yazar", kos(S, urun="gokpasaportu") == 0 and S.yazim[n:] == [("BASLIK", GP)] and hal(S, "gokpasaportu", "yeni"))


def yan_etiket(S, ne, lid):
    if ne == "BASLIK":
        S.ilan[lid]["tags"] = ["a"]


S = Sahte(yan=yan_etiket)
kontrol("baslik yazilirken baska alan degisti: DUR", durdu(kos(S, urun="gokpasaportu"), "degisen baska alan ['ilan.tags']"))


def yan_aciklama(S, ne, lid):
    if ne == "BASLIK":
        S.ilan[lid]["description"] += " x"


S = Sahte(yan=yan_aciklama)
kontrol("baslik yazilirken aciklama degisti: DUR", durdu(kos(S, urun="gokpasaportu"), "ilan.description"))


def yan_taslak(S, ne, lid):
    if ne == "ACIKLAMA":
        S.ilan[lid]["state"] = "draft"


S = Sahte(yan=yan_taslak)
r = kos(S, urun="gokpasaportu")
kontrol("aciklamadan sonra ilan yayindan dusmus: baslik yazilmaz", isinstance(r, str) and S.yazim == [("ACIKLAMA", GP)])
S = Sahte()
kos(S, urun="gokpasaportu")
kos(S)
S.ilan[GP].update(title=html.escape(B["eski"]), url=adres(GP, B["eski"]))
kontrol("geri kalan: basliga dokunmaz", kos(S, "geri", "kalan") == 0 and not [x for x in S.yazim[35:] if x[1] == GP] and all(hal(S, u, "eski") for u in LID if u != "gokpasaportu") and hal(S, "gokpasaportu", "yeni", "eski"))



def ara_kur(an, **degisim):
    def ara(S, lid, ne):
        if ne == an:
            S.kota = degisim.get("kota", S.kota)
            S.ilan[lid].update({a: v for a, v in degisim.items() if a != "kota"})
    return ara


for ad, an, degisim, soz in (("baslik yedeginden once ilan yayindan dusmus", "yedek", dict(state="draft"), "yayindaki ilani degil"),
                             ("baslik yedegi ile yazim arasinda ilan taslaga dusmus (taslaga giden guncelleme onu yayina alirdi)", "son", dict(state="draft"), "ilan yayinda degil; baslik yazilmadi"),
                             ("baslik yedegi ile yazim arasinda baslik elle degismis", "son", dict(title="Elle Yazilmis Baslik"), "yedekten sonra degisti"),
                             ("baslik yedegi ile yazim arasinda aciklama degismis", "son", dict(description="x"), "yedekten sonra degisti"),
                             ("baslik oncesi kota en kotu hale yetmiyor", "yedek", dict(kota=D.BASLIK_ISTEK - 7 + E.KOTA_SINIRI + 5), "baslik yazilmadi, ayni komut")):
    S = Sahte(ara=ara_kur(an, **degisim))
    r = kos(S, urun="gokpasaportu")
    kontrol(f"{ad}: baslik yazilmaz", durdu(r, soz) and S.yazim == [("ACIKLAMA", GP)])
S = Sahte(ara=ara_kur("yedek", kota=D.BASLIK_ISTEK - 7 + E.KOTA_SINIRI + 6))      # yedegin kalan 6 okumasindan sonra tam esik
kontrol("baslik oncesi kota tam sinirda: yazilir", kos(S, urun="gokpasaportu") == 0 and S.yazim == [("ACIKLAMA", GP), ("BASLIK", GP)] and S.kota >= E.KOTA_SINIRI)
S = Sahte()
kos(S, urun="gokpasaportu")
kos(S)
S.ilan[LID["kaset"]]["state"] = "inactive"
kontrol("geri: 34'ten biri yayinda degilse geri alma da durur (once o ilan yayina donmeli)", durdu(kos(S, "geri", "hepsi"), "yayinda olmayan ilan var") and len(S.yazim) == 35)

# ---------------------------------------------------------------- istemci izni
S = Sahte()
E.requests.request, E.requests.post, E.TokenStore = S.request, S.post, Token
api, _ = D.baglan()
yol = f"/shops/1/listings/{GP}"


def yasak(f):
    return durur(f, "YASAK yazma")


api.izin = (yol, {"title": "Baska Baslik"})
ok = yasak(lambda: api.patch(yol, {"title": "Baska Baslik"}))
api.izin = None
ok &= yasak(lambda: api.patch(yol, {"title": B["yeni"]}))                                    # izin hazirlanmadan
for y, v in ((f"/shops/1/listings/{LID['kaset']}", {"title": B["yeni"]}), (yol, {"title": B["yeni"], "description": "x"}), (yol, {"title": B["yeni"], "state": "active"}), (yol, {"tags": "a"}), (yol, {"state": "inactive"}),
             (yol + "/images", {"title": B["yeni"]}), ("/shops/1/listings/999", {"title": B["yeni"]})):
    api.izin = (y, v)
    ok &= yasak(lambda: api.patch(y, v)) and yasak(lambda: api.put(y, v)) and yasak(lambda: api.post(y, v)) and yasak(lambda: api.delete(y))
api.izin = (yol, {"title": B["yeni"]})
ok &= yasak(lambda: api.put(yol, {"title": B["yeni"]})) and yasak(lambda: api.post(yol, {"title": B["yeni"]})) and yasak(lambda: api.delete(yol)) and yasak(lambda: api.post_file(yol + "/images", {}))
kontrol("baslik istemcisi: yalniz Gok Pasaportu, yalniz plandaki baslik, yalniz tek alan; baska her yazim YASAK", ok and not S.yazim)
Y = A.Istemci(Token())
ok = True
for y, v in ((yol, {"title": B["yeni"]}), (yol, {"description": "x", "title": B["yeni"]}), ("/shops/1/listings/4647046047", {"description": "x"}), (yol, {"tags": "a"})):
    Y.izin = (y, v)
    ok &= yasak(lambda: Y.patch(y, v))
kontrol("aciklama istemcisi: baslik yazamaz, plan disi ilana (iki burc posteri 4647046047) yazamaz", ok and not S.yazim)

print(f"\n{'FAIL' if HATA else 'PASS'}: {len(HATA)} hata")
sys.exit(1 if HATA else 0)
