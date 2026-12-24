#!/usr/bin/env python3
"""Calisma ani yazim kilidi testi (Merkez 23 Ara 2026; docs/YAYIN_KILIDI.md "Calisma ani kilidi"). Ag KAPALI, Etsy yok, sir yok.
etsy_common.yazim_onay_kapisi: Etsy'ye giden her yazim, Serdar'in serdar-yayin onayiyla baslamis job'da degilse GONDERILMEZ.
  A  onaysiz (yerel, Actions, baska is akisi, eski deneme, baska dal): PATCH / PUT / POST / DELETE / post_file istegi GERCEK requests'e ulasmaz.
  B  onayli kosu: istek requests'e ulasir (ag kapali oldugu icin AG KAPALI ile durur). Okuma (GET) onaysiz serbest.
  C  taslak akislari: createDraft ve CANLI durumu draft olan ilana medya / envanter / soru serbest; state, updateListing, silme, ceviri,
     yayindaki ilan ve magaza ayari YASAK; baska dal YASAK.
  D  dogrudan requests yazan her Etsy betigi ayni fonksiyonda, istekten ONCE kapiyi cagirir (AST); bilinen FAIL mutasyonu.
Kullanim: python3 scripts/etsy/test_yazim_kilidi.py"""
import ast
import os
import socket
import sys
from pathlib import Path


class AgKapali(Exception):
    pass


def _ag_yok(*a, **k):
    raise AgKapali("ag kapali")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "etsy"))
import requests  # noqa: E402
import etsy_common as E  # noqa: E402

E.log = lambda m: None

for a in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
    os.environ.pop(a, None)
GERCEK = requests.sessions.Session.request
ULASAN = []


def _oturum(self, method, url, **k):          # requests.request / requests.post GERCEK kalir; bir alt katman sayilir, ag yok
    ULASAN.append((str(method).upper(), url))
    raise AgKapali("ag kapali")


requests.sessions.Session.request = _oturum
E.time.sleep = lambda s: None
HATA = []


def k(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" | {ek}" if not kosul else ""))
    if not kosul:
        HATA.append(ad)


def ortam(**e):
    for a in ("GITHUB_ACTIONS", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_REF", "GITHUB_WORKFLOW_REF", "SERDAR_YAYIN_ONAY"):
        os.environ.pop(a, None)
    os.environ.update(e)


def aks(dosya, dal="refs/heads/main"):
    return {"GITHUB_ACTIONS": "true", "GITHUB_RUN_ID": "77", "GITHUB_RUN_ATTEMPT": "2", "GITHUB_REF": dal,
            "GITHUB_WORKFLOW_REF": f"a/b/.github/workflows/{dosya}@{dal}"}


class Depo:
    access_token, api_key_header = "t", "k:s"

    def needs_refresh(self, margin=0):
        return False

    def refresh(self):
        raise AssertionError("yenileme beklenmez")


def dene(is_, durum=None):
    """-> 'ULASTI' (istek requests'e gitti) | 'KILIT' | baska hata metni. durum: canli state (GET yanitinin yerine)."""
    api = E.Etsy(Depo())
    api.sert_taban = None
    if durum is not None:
        api._canli_durum = lambda ilan: durum
    ULASAN.clear()
    try:
        is_(api)
    except AgKapali:
        return "ULASTI" if ULASAN else "ag?"
    except SystemExit as x:
        return "KILIT" if "YAZIM KILIDI" in str(x) and not ULASAN else f"SystemExit {x} {ULASAN}"
    return "hata yok"


S, L = "/shops/11", 4570000001
YAZ = {
    "updateListing": lambda a: a.patch(f"{S}/listings/{L}", {"tags": "a"}),
    "yayin": lambda a: a.patch(f"{S}/listings/{L}", {"state": "active"}),
    "silme (gorsel)": lambda a: a.delete(f"{S}/listings/{L}/images/5"),
    "silme (ilan)": lambda a: a.delete(f"/listings/{L}"),
    "envanter": lambda a: a.put_json(f"/listings/{L}/inventory", {"products": []}),
    "gorsel": lambda a: a.post_file(f"{S}/listings/{L}/images", files={}, data={"rank": "1"}),
    "soru": lambda a: a.post_json(f"{S}/listings/{L}/personalization?supports_multiple_personalization_questions=true", {"personalization_questions": []}),
    "ozellik": lambda a: a.put(f"{S}/listings/{L}/properties/200", {"value_ids": "1"}),
    "ceviri": lambda a: a.put(f"{S}/listings/{L}/translations/de", {"tags": "a"}),
    "takip (musteri)": lambda a: a.post(f"{S}/receipts/5/tracking", {"tracking_code": "x"}),
    "kargo profili": lambda a: a.put(f"{S}/shipping-profiles/5", {"title": "x"}),
    "kucuk harf yontem": lambda a: a._call("patch", f"{S}/listings/{L}", data={"tags": "a"}),
}
TASLAK_AC = {"createDraft": lambda a: a._call("POST", f"{S}/listings", data={"title": "t", "quantity": 1}, tek=True)}
ONAY = {**aks("pod-xsell.yml"), "SERDAR_YAYIN_ONAY": "77.2"}

# ---- A
for ad, e in {"yerel": {}, "yerel + isaret": {"SERDAR_YAYIN_ONAY": "77.2", "GITHUB_RUN_ID": "77", "GITHUB_RUN_ATTEMPT": "2", "GITHUB_REF": "refs/heads/main"},
              "Actions onaysiz": aks("pod-xsell.yml"), "eski deneme": {**ONAY, "SERDAR_YAYIN_ONAY": "77.1"},
              "baska kosu": {**ONAY, "SERDAR_YAYIN_ONAY": "76.2"}, "bos isaret": {**ONAY, "SERDAR_YAYIN_ONAY": ""},
              "bos kosu no": {**ONAY, "GITHUB_RUN_ID": "", "GITHUB_RUN_ATTEMPT": "", "SERDAR_YAYIN_ONAY": "."},
              "baska dal": {**ONAY, "GITHUB_REF": "refs/heads/x"}}.items():
    ortam(**e)
    s = {n: dene(f, "draft") for n, f in {**YAZ, **TASLAK_AC}.items()}
    k(f"A {ad}: {len(s)} yazimin hepsi kilitli", set(s.values()) == {"KILIT"}, s)
# ---- B
ortam(**ONAY)
s = {n: dene(f) for n, f in {**YAZ, **TASLAK_AC}.items()}
s_kilit = {n: v for n, v in s.items() if v == "KILIT"}
k("B onayli kosu: hicbiri kilitte durmaz, istek gonderilir", not s_kilit and sum(v == "ULASTI" for v in s.values()) >= len(s) - 1, s)
ortam()
k("B okuma onaysiz serbest", dene(lambda a: a.get(f"/listings/{L}")) == "ULASTI")
ortam(**aks("envanter-oku.yml"))
k("B okuma Actions'ta onaysiz serbest", dene(lambda a: a.get(f"{S}/listings", params={"state": "active"})) == "ULASTI")
# ---- C
SERBEST = ("envanter", "gorsel", "soru", "ozellik")
for wf in E.TASLAK_AKIS:
    k(f"C {wf}: is akisi dosyasi var", (KOK / ".github" / "workflows" / wf).is_file())
    ortam(**aks(wf))
    k(f"C {wf}: createDraft serbest", dene(TASLAK_AC["createDraft"]) == "ULASTI")
    s = {n: dene(f, "draft") for n, f in YAZ.items()}
    k(f"C {wf}: taslakta yalniz medya / envanter / soru / ozellik serbest", all((v == "ULASTI") == (n in SERBEST) and v in ("ULASTI", "KILIT") for n, v in s.items()), s)
    for durum in ("active", "inactive", "", "removed"):
        s = {n: dene(f, durum) for n, f in YAZ.items()}
        k(f"C {wf}: durum '{durum}' olan ilana hicbir yazim yok", set(s.values()) == {"KILIT"}, s)
ortam(**aks("set-ilan.yml"))
k("C state tasiyan createDraft yasak", dene(lambda a: a._call("POST", f"{S}/listings", data={"title": "t", "state": "active"}, tek=True)) == "KILIT")
k("C benzer yol yasak", {dene(lambda a, y=y: a._call("POST", y, data={"x": "1"}), "draft") for y in
  (f"{S}/listings/", f"{S}/listings/{L}", f"{S}/listings/{L}/images/5", f"{S}/listings/0/images", f"{S}/listings/{L}/images/../../5", f"{S}/sections")} == {"KILIT"})
a_ = E.Etsy(Depo()); a_.sert_taban = None
k("C canli durum GET ile okunur (once okuma, sonra yazim)", dene(YAZ["gorsel"]) == "ULASTI" and ULASAN == [("GET", E.API + f"/listings/{L}")], ULASAN)
ortam(**aks("set-ilan.yml", "refs/heads/dal"))
k("C baska daldan taslak akisi da yasak", dene(TASLAK_AC["createDraft"]) == "KILIT")
ortam(**aks("x-set-ilan.yml"))
k("C benzer adli is akisi yasak", dene(TASLAK_AC["createDraft"]) == "KILIT")
ortam(**aks("set-ilan.yml"))
k("C dict disi govde yasak, ' state' gizlenemez", {dene(lambda a, g=g: a._call("POST", f"{S}/listings", data=g, tek=True)) for g in
  ("title=x&state=active", [("state", "active")], "title=x", {"title": "x", " State": "active"})} == {"KILIT"})
k("C taslakta silme yok (properties, soru, envanter)", {dene(lambda a, y=y: a.delete(y), "draft") for y in
  (f"{S}/listings/{L}/properties/200", f"{S}/listings/{L}/personalization", f"/listings/{L}/inventory", f"{S}/listings/{L}/variation-images")} == {"KILIT"})
KAPAT = lambda g, y=f"{S}/listings/{L}", m="PATCH": dene(lambda a: a._call(m, y, data=g, tek=True), "active")   # noqa: E731
for wf in E.TASLAK_AKIS:
    ortam(**aks(wf))
    k(f"C {wf}: acil kapatma yalniz u2'de", KAPAT({"state": "inactive"}) == ("ULASTI" if wf == "u2-ilan-yazici.yml" else "KILIT"))
ortam(**aks("u2-ilan-yazici.yml"))
k("C acil kapatma disinda state yok", {KAPAT({"state": "active"}), KAPAT({"state": "draft"}), KAPAT({"state": "inactive", "title": "x"}), KAPAT({"state": "inactive"}, m="PUT"),
  KAPAT({"state": "inactive"}, f"{S}/listings/{L}/images"), dene(lambda a: a._call("PATCH", f"{S}/listings/{L}", data={"state": "inactive"}, json_body={"state": "active"}, tek=True))} == {"KILIT"})
# kendiliginden yayina cikan taslak (Serdar 24 Ara): oteki taslak akislarinda yalniz taslak_kapat'in actigi ilan
def kapali(g, no, y=f"{S}/listings/{L}", m="PATCH"):
    def f(a):
        a._kapatilan = no
        return a._call(m, y, data=g, tek=True)
    return dene(f, "active")


for wf in ("ana-ilan.yml", "set-ilan.yml", "dijital-ilan.yml"):
    ortam(**aks(wf))
    k(f"C {wf}: taslak_kapat icindeki kapatma gecer", kapali({"state": "inactive"}, str(L)) == "ULASTI")
    k(f"C {wf}: baska ilan, baska govde, baska yontem gecmez", {kapali({"state": "inactive"}, "99"), kapali({"state": "active"}, str(L)), kapali({"state": "inactive", "title": "x"}, str(L)),
      kapali({"state": "inactive"}, str(L), m="PUT"), kapali({"state": "inactive"}, str(L), y=f"{S}/listings/{L}/images")} == {"KILIT"})
for kim in (aks("set-ilan.yml", "refs/heads/dal"), aks("envanter-yaz.yml"), {}):
    ortam(**kim)
    k(f"C taslak akisi disinda kapatma yok {kim.get('GITHUB_WORKFLOW_REF', 'yerel')[-40:]}", kapali({"state": "inactive"}, str(L)) == "KILIT")
ortam(**aks("u2-ilan-yazici.yml", "refs/heads/dal"))
k("C acil kapatma baska daldan yok", KAPAT({"state": "inactive"}) == "KILIT")
# ---- C2 varsayilan RED: requests'i saran uretim kodu ve partial da kilitli; yalniz test dosyasindaki sahte magaza serbest
ortam(**aks("pod-xsell.yml"))
ham, alan = requests.request, {}
exec(compile("def sar(f):\n    def istek(*a, **k):\n        return f(*a, **k)\n    return istek\nclass Sar:\n    def __init__(s, f): s.f = f\n    def __call__(s, *a, **k): return s.f(*a, **k)\n", "/x/scripts/pod/yayilim_78.py", "exec"), alan)
for ad, f in (("uretim kodundaki sarmal", alan["sar"](ham)), ("partial", __import__("functools").partial(ham)), ("uretim kodundaki cagrilabilir nesne", alan["Sar"](ham))):
    requests.request = f
    s = {n: dene(g_, "draft") for n, g_ in YAZ.items() if n != "gorsel"}
    k(f"C2 {ad} kilitli", set(s.values()) == {"KILIT"}, s)
requests.request = lambda *a, **k_: ham(*a, **k_)
k("C2 test dosyasindaki sahte denetlenmez (bilinen gecen)", dene(YAZ["updateListing"]) == "ULASTI")
requests.request = ham
# ---- D
YAZAN = {"post", "put", "patch", "delete", "request"}


def dogrudan(metin):
    """Etsy adresine (API) dogrudan requests yazimi yapan cagrilarin (satir, kapili mi) listesi."""
    out = []
    agac = ast.parse(metin)
    fonk = [f for f in ast.walk(agac) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))]
    for c in ast.walk(agac):
        if not (isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr in YAZAN and ast.unparse(c.func.value) in ("requests", "E.requests")):
            continue
        url = ast.unparse(c.args[1 if c.func.attr == "request" else 0]) if len(c.args) > (c.func.attr == "request") else ast.unparse(c)
        if "TOKEN" in url or "prodigi" in url or "graph" in url:
            continue
        ic = [f for f in fonk if f.lineno <= c.lineno <= f.end_lineno]
        en_ic = max(ic, key=lambda f: f.lineno) if ic else agac
        kapi = [x.lineno for x in ast.walk(en_ic) if isinstance(x, ast.Call) and ast.unparse(x.func).split(".")[-1] == "yazim_onay_kapisi"]
        out.append((c.lineno, any(n <= c.lineno for n in kapi)))
    return out


bulunan = {}
for p in sorted((KOK / "scripts").rglob("*.py")):
    if p.name.startswith("test_") or "instagram" in p.parts:
        continue
    t = p.read_text(encoding="utf-8", errors="replace")
    if "etsy" not in t.lower() or "requests" not in t:
        continue
    d = dogrudan(t)
    if d:
        bulunan[p.name] = d
k("D dogrudan yazan Etsy betikleri beklenen kume", set(bulunan) == {"etsy_common.py", "ornament_kargo.py", "ornament_taslak.py", "by78_taslak.py", "kupa_taslak.py"}, bulunan)
k("D hepsi istekten once kapiyi cagirir", all(x for d in bulunan.values() for _, x in d), bulunan)
ec = (KOK / "scripts/etsy/etsy_common.py").read_text(encoding="utf-8")
k("D MUTASYON kapi satiri silinince yakalanir", not all(x for _, x in dogrudan(ec.replace("yazim_onay_kapisi(requests.request,", "bos(requests.request,"))))
k("D oturum (Session) ile yazan Etsy betigi yok", not [p.name for p in (KOK / "scripts").rglob("*.py") if not p.name.startswith("test_") and "etsy" in p.read_text(encoding="utf-8", errors="replace").lower()
  and __import__("re").search(r"\b(?:ses|sess|session|oturum)\w*\.(?:post|put|patch|delete)\(", p.read_text(encoding="utf-8", errors="replace"))])
requests.sessions.Session.request = GERCEK
print(f"test_yazim_kilidi: {'PASS' if not HATA else f'{len(HATA)} FAIL'}")
sys.exit(1 if HATA else 0)
