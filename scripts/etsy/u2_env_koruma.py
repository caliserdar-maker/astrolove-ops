#!/usr/bin/env python3
"""U2 yayin job'u Serdar onay korumasi (inceleme #192 tur 2 Y2). stdin: GitHub REST GET /repos/{owner}/{repo}/environments/serdar-yayin
yaniti (JSON). PASS yalniz: name == serdar-yayin VE protection_rules icinde type == required_reviewers kuralinda reviewer.type == User ve
reviewer.login == --sahip (depo sahibi = Serdar). Okunamayan / bos / bozuk yanit, kural yok, baska onaylayici -> FAIL (cikis 1), guvenli taraf.
Ag yok, token yok (yaniti is akisi adimi okur: GITHUB_TOKEN `actions: read` ile, olmazsa public depo icin kimliksiz).
Belge (18 Ara 2026 okundu): "Get an environment" -> "Anyone with read access to the repository can use this endpoint"; ince ayarli izin
tablosunda bu uc "Repository permissions for Actions" (read) altinda. Kullanim: ... | python3 u2_env_koruma.py --sahip <login>

YAYIN KILIDI IS AKISI DENETIMI (Merkez KARARLAR_20261218_75 + inceleme I3; Serdar onayi KARARLAR_20261218_72): `--is-akisi-kok <kok>`
statik denetim; isletim kurallari docs/YAYIN_KILIDI.md. Korunacak betikler depodan AST ile bulunur (korunacak_betikler):
  'aktif'  : yazim cagrisi (patch/put/post/_call/request/call, cok satirli dahil) yukunde state active olabilir: sabit "active",
             dict(state=...), degisken / parametre, x["state"] = ..., x.update(state=...), {**x}, kosullu ifade, yerel yardimcidan donen
             govde. Sabit inactive / draft degil.
  'taslak' : updateListing (PATCH / PUT /shops/{}/listings/{}; yol sabit, f-string, +, .format() ya da degiskende) yazar ve ya taslak
             hedefler (state=draft listesi) ya da yazim korumasiz (_konum_korumali: koruma yazimin atasi olan blokta, yazimdan once,
             sonlandiran govdeyle; ayrinti ve bilinen sinirlar docs/YAYIN_KILIDI.md): taslaga updateListing taslagi yayina alir
             (CLAUDE.md 7 Eyl). Sezgiseldir.
  Kapanis: riskli fonksiyonu (ya da modul.riskli_fonksiyon) ithal eden betik ayni sinifa girer; okuyucu yardimci / BUYUK HARF sabit
  ithali girmez (pod_audit).
Bu betikleri kosan HER job korumali olmali, yoksa FAIL. Korumali sayilan uc bicim (baska bicim yok):
  (a) job'un kendisi `environment: serdar-yayin` + "Serdar onay korumasi" adimi (u2_env_koruma.py) ilk Etsy sirrindan ONCE;
  (b) kapi job'u `serdar-onay` sablonla birebir (kapi_job_metni(W): environment serdar-yayin, `if: ${{ W }}`, korumasi adimi, onay
      denemesi ciktisi, sir yok) + yazan job `needs: serdar-onay`, `if:` tam olarak kapili_if(W), ilk adimi onay_sonucu_metni(W):
      yazim modunda kapi success ve kapinin deneme no'su = kosunun deneme no'su (Re-run failed jobs eski onayi kullanamaz);
  (c) ISTISNA sozlugu: job yayin modunu girdi kapisinda reddeder (u2-ilan-yazici ilan job'u), `if:` birebir sabit.
Ag yok; pyyaml yalniz bu modda yuklenir (kapi job'u pyyaml kurmaz)."""
import argparse
import ast
import json
import os
import re
import sys

ENV_AD = "serdar-yayin"


DAL_POLITIKASI = {"protected_branches": False, "custom_branch_policies": True}


def dogrula(metin, sahip, politika_metni=None):
    """-> (ok, neden). metin: GET environments/serdar-yayin; politika_metni: GET .../deployment-branch-policies (zorunlu; None = FAIL).
    PASS yalniz: ad serdar-yayin, required_reviewers'da YALNIZ depo sahibi (User), can_admins_bypass false (alan yoksa FAIL),
    deployment_branch_policy = ozel dal politikasi (korumali dal secenegi kapali) ve dal politikasi listesi tam olarak tek "main" (branch).
    (inceleme I4 madde 2: admin atlatmasi ya da dal politikasi gevserse yayin yok.)"""
    if not str(sahip or "").strip():
        return False, "sahip (depo sahibi login) bos"
    try:
        d = json.loads(metin)
    except (TypeError, ValueError):
        return False, "environment yaniti JSON degil / bos"
    if not isinstance(d, dict) or d.get("name") != ENV_AD:
        return False, f"environment adi {ENV_AD} degil ({(d or {}).get('name') if isinstance(d, dict) else type(d).__name__})"
    kurallar = d.get("protection_rules")
    if not isinstance(kurallar, list):
        return False, "protection_rules yok"
    rr = [k for k in kurallar if isinstance(k, dict) and k.get("type") == "required_reviewers"]
    if not rr:
        return False, "required_reviewers koruma kurali yok"
    onaylayicilar = [x for k in rr for x in (k.get("reviewers") or [])]
    sahip_l = str(sahip).strip().lower()
    serdar = [x for x in onaylayicilar if isinstance(x, dict) and x.get("type") == "User"
              and str(((x.get("reviewer") or {}).get("login")) or "").lower() == sahip_l]
    if not serdar:
        return False, f"required_reviewers kuralinda {sahip} (kullanici) yok"
    if len(serdar) != len(onaylayicilar):
        return False, f"required_reviewers'da {sahip} disinda onaylayici var (yalniz Serdar onaylar)"
    if d.get("can_admins_bypass") is not False:
        return False, f"can_admins_bypass false degil ({d.get('can_admins_bypass')!r}); yonetici atlatmasi kapali olmali"
    if d.get("deployment_branch_policy") != DAL_POLITIKASI:
        return False, f"deployment_branch_policy ozel dal politikasi degil ({d.get('deployment_branch_policy')!r})"
    if politika_metni is None:
        return False, "dal politikasi listesi verilmedi"
    try:
        pol = json.loads(politika_metni)
    except (TypeError, ValueError):
        return False, "dal politikasi yaniti JSON degil / bos"
    bp = pol.get("branch_policies") if isinstance(pol, dict) else None
    if not isinstance(bp, list) or [(x.get("name"), x.get("type")) if isinstance(x, dict) else x for x in bp] != [("main", "branch")]:
        return False, f"dal politikasi tam olarak tek 'main' (branch) degil ({bp!r})"
    return True, f"required_reviewers: yalniz {sahip}; admin atlatmasi kapali; dal politikasi main"


# ------------------------------------------------------------------ yayin kilidi: is akisi statik denetimi
KAPI_JOB = "serdar-onay"
ENV_ADIM_ANAHTAR = "Serdar onay korumasi"
ONAY_SONUC_AD = "Serdar onay sonucu (yazim modunda zorunlu)"
# (c) bilinen istisna: (dosya, job) -> job `if` birebir. u2 ilan job'u yalniz kuru / taslak; girdi kapisi "ilan:yayin"i reddeder
# (test_u2_ilan_yazici.test_workflow_sozlesmesi); yayin yalniz environment'li yayin job'unda.
ISTISNA = {("u2-ilan-yazici.yml", "ilan"): "${{ inputs.mod != 'yayin' }}"}
def kapili_if(w):
    return "${{ !cancelled() && (needs." + KAPI_JOB + ".result == 'success' || (!(" + w + ") && needs." + KAPI_JOB +         ".result == 'skipped')) }}"


def _betik_mi(yol):
    ad = os.path.basename(yol)
    return ad.endswith(".py") and not ad.startswith("test_") and "selftest" not in ad


_YAZ_ATTR = {"patch", "put", "post", "put_json", "post_json", "patch_json"}
_CAGRI_ATTR = {"_call", "request", "call", "istek"}
_YUK_KW = ("data", "json", "json_body", "body", "govde", "params")
_GUVENLI_STATE = {"inactive", "draft"}
# metin on suzgeci: _YAZ_ATTR / _CAGRI_ATTR cagri bicimi (cok satirli cagri dahil: ad ile parantez arasi bosluk / satir sonu serbest)
_YAZIM_METNI = re.compile(r"""\b(?:patch|put|post|put_json|post_json|patch_json)\s*\(|\b(?:_call|request|call|istek)\s*\(\s*["'](?i:patch|put|post)["']""")
_UPDATE_LISTING = re.compile(r"/shops/\{[^}]*\}/listings/\{[^}]*\}/?$")
_TASLAK_HEDEF = re.compile(r"""["']state["']\s*:\s*["']draft["']|state=draft""")


def _ad(f):
    return f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else None)


def _yol_metni(n):
    """Yol ifadesi -> metin (bicimlenen parca '{}'); bilinmeyen -> None."""
    if isinstance(n, ast.Constant) and isinstance(n.value, str):
        return n.value
    if isinstance(n, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in n.values)
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
        a, b = _yol_metni(n.left), _yol_metni(n.right)
        return None if a is None or b is None else a + b
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "format":   # "/shops/{s}/listings/{l}".format(..)
        return _yol_metni(n.func.value)
    return None


def _yol_dugumu(c):
    """Yazim cagrisinin yol dugumu (yoksa None)."""
    kw = {k.arg: k.value for k in c.keywords if k.arg}
    if _ad(c.func) in _YAZ_ATTR:
        return c.args[0] if c.args else kw.get("path") or kw.get("url")
    return c.args[1] if len(c.args) > 1 else kw.get("path") or kw.get("url")


def _yol_coz(n, deger, derin=0):
    """Degiskendeki yol (I5): ad -> atanan degerler; bicimlenen (.format) ad da cozulur. updateListing'e benzeyen ilk metin, yoksa ilk
    cozulen metin, yoksa None."""
    if n is None or derin > 4:
        return None
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "format":
        return _yol_metni(n) if _yol_metni(n) is not None else _yol_coz(n.func.value, deger, derin + 1)
    if not isinstance(n, ast.Name):
        return _yol_metni(n)
    bulunan = [m for v in deger.get(n.id, []) for m in [_yol_metni(v) or _yol_coz(v, deger, derin + 1)] if m]
    for m in bulunan:
        if _UPDATE_LISTING.search(m.split("?")[0]):
            return m
    return bulunan[0] if bulunan else None


def _yazim_cagrisi(c):
    """ast.Call -> (method, yol_metni, [yuk dugumleri]) ya da None (yazim degil)."""
    ad = _ad(c.func)
    kw = {k.arg: k.value for k in c.keywords if k.arg}
    if ad in _YAZ_ATTR:
        yol = c.args[0] if c.args else kw.get("path") or kw.get("url")
        return ad.split("_")[0].upper(), _yol_metni(yol) if yol is not None else None, \
            list(c.args[1:]) + [v for k, v in kw.items() if k in _YUK_KW]
    if ad in _CAGRI_ATTR and c.args and isinstance(c.args[0], ast.Constant) and isinstance(c.args[0].value, str) \
            and c.args[0].value.upper() in ("PATCH", "PUT", "POST"):
        yol = c.args[1] if len(c.args) > 1 else kw.get("path") or kw.get("url")
        return c.args[0].value.upper(), _yol_metni(yol) if yol is not None else None, \
            list(c.args[2:]) + [v for k, v in kw.items() if k in _YUK_KW]
    return None


def _atamalar(agac):
    """ad -> [deger dugumu] (x = ..., x: T = ...) ve ad -> [state degeri] (x["state"] = ...)."""
    deger, state = {}, {}
    for n in ast.walk(agac):
        hedefler, v = ([], None)
        if isinstance(n, ast.Assign):
            hedefler, v = n.targets, n.value
        elif isinstance(n, (ast.AnnAssign, ast.AugAssign)) and n.value is not None:
            hedefler, v = [n.target], n.value
        for h in hedefler:
            if isinstance(h, ast.Name):
                deger.setdefault(h.id, []).append(v)
            elif isinstance(h, ast.Subscript) and isinstance(h.value, ast.Name) and isinstance(h.slice, ast.Constant) \
                    and h.slice.value == "state":
                state.setdefault(h.value.id, []).append(v)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("update", "setdefault") \
                and isinstance(n.func.value, ast.Name):   # x.update(state=...) / x.update({"state": ...}) / x.setdefault("state", ...)
            for k in n.keywords:
                if k.arg == "state":
                    state.setdefault(n.func.value.id, []).append(k.value)
            if n.func.attr == "setdefault" and len(n.args) == 2 and isinstance(n.args[0], ast.Constant) and n.args[0].value == "state":
                state.setdefault(n.func.value.id, []).append(n.args[1])
            for a in n.args:
                if isinstance(a, ast.Dict):
                    for k, v2 in zip(a.keys, a.values):
                        if isinstance(k, ast.Constant) and k.value == "state":
                            state.setdefault(n.func.value.id, []).append(v2)
    return deger, state


def _state_degerleri(n, deger, state, derin=0, fonk=None):
    """Yuk dugumundeki 'state' degerleri (dugum listesi). Dict, dict(state=...), {**x}, degisken (atama + x["state"] = ...),
    yerel yardimcidan donen govde (I5: `api.patch(yol, govde_kur())`, govde_kur `return {"state": "active"}`)."""
    if derin > 6 or n is None:
        return []
    out = []
    if isinstance(n, ast.Call) and fonk and _ad(n.func) in fonk and _ad(n.func) != "dict":
        for r in ast.walk(fonk[_ad(n.func)]):
            if isinstance(r, ast.Return) and r.value is not None:
                out += _state_degerleri(r.value, deger, state, derin + 1, fonk)
        return out
    if isinstance(n, ast.Dict):
        for k, v in zip(n.keys, n.values):
            if k is None:
                out += _state_degerleri(v, deger, state, derin + 1, fonk)          # {**x}
            elif isinstance(k, ast.Constant) and k.value == "state":
                out.append(v)
    elif isinstance(n, ast.Call) and _ad(n.func) == "dict":
        out += [k.value for k in n.keywords if k.arg == "state"]
        out += sum((_state_degerleri(a, deger, state, derin + 1, fonk) for a in n.args), [])
        out += sum((_state_degerleri(k.value, deger, state, derin + 1, fonk) for k in n.keywords if k.arg is None), [])
    elif isinstance(n, ast.Name):
        out += state.get(n.id, [])
        for v in deger.get(n.id, []):
            out += _state_degerleri(v, deger, state, derin + 1, fonk)
    elif isinstance(n, ast.IfExp):
        out += _state_degerleri(n.body, deger, state, derin + 1, fonk) + _state_degerleri(n.orelse, deger, state, derin + 1, fonk)
    return out


def _aktif_olabilir(v, deger, derin=0):
    """state degeri 'active' olabilir mi? Sabit inactive / draft -> hayir; sabit active, bilinmeyen ifade, degisken -> evet
    (degisken: tum atamalari inactive / draft sabitiyse hayir)."""
    if derin > 6:
        return True
    if isinstance(v, ast.Constant):
        return str(v.value).lower() not in _GUVENLI_STATE
    if isinstance(v, ast.Name) and deger.get(v.id):
        return any(_aktif_olabilir(x, deger, derin + 1) for x in deger[v.id])
    if isinstance(v, ast.IfExp):
        return _aktif_olabilir(v.body, deger, derin + 1) or _aktif_olabilir(v.orelse, deger, derin + 1)
    return True


def _fonk_haritasi(agac):
    """ust duzey def adi -> dugum (sinif metotlari dahil, ad ile)."""
    return {n.name: n for n in ast.walk(agac) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


def _kullanilan_adlar(n):
    return {x.id for x in ast.walk(n) if isinstance(x, ast.Name)} | {x.attr for x in ast.walk(n) if isinstance(x, ast.Attribute)}


def _riskli_kapanis(fonk, cekirdek):
    """Riskli adlar (cekirdek) -> onlari (dolayli) kullanan fonksiyon adlari + cekirdek."""
    riskli = set(cekirdek)
    while True:
        yeni = {ad for ad, n in fonk.items() if ad not in riskli and _kullanilan_adlar(n) & riskli}
        if not yeni:
            return riskli
        riskli |= yeni


def _sabitler(n):
    """Karsilastirma tarafindaki sabit metinler (tek sabit ya da tuple / list / set icindekiler)."""
    if isinstance(n, ast.Constant) and isinstance(n.value, str):
        return {n.value.lower()}
    if isinstance(n, (ast.Tuple, ast.List, ast.Set)):
        return {e.value.lower() for e in n.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)}
    return set()


def _koruma_testi(test):
    """if testi canli state korumasi mi (taslak / active olmayan ilanda dalina girer)? `!= "active"`, `!= "inactive"` (yalniz inactive
    ilana yazan), `not in ("active", ...)`, `in {"draft", ...}`, `== "draft"`; `or` ile birlesim gecerli. `and` ile birlesim (or. `and not
    args.allow_draft`) korumayi bir bayrakla atlatabilir: GECERSIZ."""
    if isinstance(test, ast.BoolOp):
        return isinstance(test.op, ast.Or) and any(_koruma_testi(v) for v in test.values)
    if not isinstance(test, ast.Compare) or len(test.ops) != 1:
        return False
    op, s = test.ops[0], _sabitler(test.left) | _sabitler(test.comparators[0])
    return (isinstance(op, ast.NotEq) and bool(s & {"active", "inactive"})) or (isinstance(op, ast.NotIn) and "active" in s) \
        or (isinstance(op, (ast.In, ast.Eq)) and "draft" in s)


def _active_testi(test):
    """`== "active"` / `in ("active",)`: yazim bu dalin ICINDE ise korumali."""
    if isinstance(test, ast.BoolOp):
        return isinstance(test.op, ast.And) and any(_active_testi(v) for v in test.values)
    return isinstance(test, ast.Compare) and len(test.ops) == 1 and isinstance(test.ops[0], (ast.Eq, ast.In)) \
        and (_sabitler(test.left) | _sabitler(test.comparators[0])) == {"active"}


def _sonlandirici_cagri(c, b=None):
    """Yerlesik sonlandirici cagri: `exit()` / `quit()` (modulde ayni adli tanim yoksa), `sys.exit()`, `os._exit()`, `os.abort()`.
    Oznitelik (or. `log.abort()`) ve yerel tanimli `exit` SAYILMAZ (I6 X5 / X6)."""
    if not isinstance(c, ast.Call):
        return False
    f = c.func
    if isinstance(f, ast.Name):
        return f.id in ("exit", "quit") and (b is None or f.id not in b.fonk)
    return isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and \
        ((f.value.id == "sys" and f.attr == "exit") or (f.value.id == "os" and f.attr in ("_exit", "abort")))


def _sonlandiran_deyim(s, b=None):
    return isinstance(s, ast.Expr) and _sonlandirici_cagri(s.value, b)


def _donus_var(dugumler):
    return any(isinstance(x, ast.Return) for d in dugumler for x in ast.walk(d))


class _Baglam:
    """Bir betigin AST baglami: ebeveyn haritasi, fonksiyonlar, cagri yerleri."""

    def __init__(self, agac):
        self.agac = agac
        self.ebeveyn = {}
        for n in ast.walk(agac):
            for ch in ast.iter_child_nodes(n):
                self.ebeveyn[id(ch)] = n
        self.fonk = {}
        for n in ast.walk(agac):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.fonk.setdefault(n.name, []).append(n)
        self.cagri = {}
        self.ad_kullanim = {}
        for n in ast.walk(agac):
            if isinstance(n, ast.Call) and _ad(n.func):
                self.cagri.setdefault(_ad(n.func), []).append(n)
            if isinstance(n, ast.Name):
                self.ad_kullanim.setdefault(n.id, []).append(n)
            elif isinstance(n, ast.Attribute):
                self.ad_kullanim.setdefault(n.attr, []).append(n)

    def kap(self, n):
        """n'yi iceren en icteki fonksiyon (yoksa modul)."""
        x = self.ebeveyn.get(id(n))
        while x is not None and not isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)):
            x = self.ebeveyn.get(id(x))
        return x if x is not None else self.agac

    def tek_fonk(self, ad):
        f = self.fonk.get(ad) or []
        return f[0] if len(f) == 1 else None


def _sonlanir(govde, b=None):
    """Govde akisi sonlandirir mi (son deyim return / raise / continue / break / exit() ya da her zaman yukselten yerel yardimci)?"""
    if not govde:
        return False
    s = govde[-1]
    if isinstance(s, (ast.Return, ast.Raise, ast.Continue, ast.Break)):
        return True
    if _sonlandiran_deyim(s, b):
        return True
    if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call):
        ad = _ad(s.value.func) if isinstance(s.value.func, ast.Name) else None
        h = b.tek_fonk(ad) if b is not None and ad else None
        # her zaman yukselten yerel yardimci: son deyim raise ve govdede hic return yok (I6 X4: bayrakla erken donus)
        if h is not None and h.body and isinstance(h.body[-1], ast.Raise) and not _donus_var(h.body):
            return True
    if isinstance(s, ast.If) and s.orelse:
        return _sonlanir(s.body, b) and _sonlanir(s.orelse, b)
    return False


def _yukselten_koruma(h, b):
    """Yerel yardimci h, ust duzey govdesinde `if <koruma>: raise / exit` tasiyor mu (cagirani durdurur)? Korumadan ONCEKI ust duzey
    deyimlerde return varsa (or. `if a.allow_draft: return`) sayilmaz (I6 X3)."""
    for i, g in enumerate(h.body):
        if isinstance(g, ast.If) and _koruma_testi(g.test) and g.body \
                and (isinstance(g.body[-1], ast.Raise) or _sonlandiran_deyim(g.body[-1], b)) and not _donus_var(h.body[:i]):
            return True
    return False


def _hata_listesi_eki(g):
    """`if <koruma>: X.append(...) / X.extend(...) / X += ...` -> X (yoksa None). Govde yalniz bu tek deyim olmali."""
    if not (isinstance(g, ast.If) and _koruma_testi(g.test) and len(g.body) == 1 and not g.orelse):
        return None
    s = g.body[0]
    if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call) and isinstance(s.value.func, ast.Attribute) \
            and s.value.func.attr in ("append", "extend") and isinstance(s.value.func.value, ast.Name):
        return s.value.func.value.id
    if isinstance(s, ast.AugAssign) and isinstance(s.op, ast.Add) and isinstance(s.target, ast.Name):
        return s.target.id
    return None


def _hata_listesi_yardimcisi(h):
    """Yerel yardimci h: ust duzeyde `if <koruma>: X.append(...)` ve X'i donduruyor -> donus bicimi: ('ad', None) ya da ('demet', k)."""
    xler = {x for g in h.body for x in [_hata_listesi_eki(g)] if x}
    for r in ast.walk(h):
        if isinstance(r, ast.Return) and r.value is not None:
            if isinstance(r.value, ast.Name) and r.value.id in xler:
                return ("ad", None)
            if isinstance(r.value, ast.Tuple):
                for k, e in enumerate(r.value.elts):
                    if isinstance(e, ast.Name) and e.id in xler:
                        return ("demet", k)
    return None


def _testte_ad(test, adlar):
    """if testi hata listesi adini (adlar) dogrudan tasiyor mu: `X`, `len(X)`, `X or ...`, `len(X) > 0`?"""
    if isinstance(test, ast.Name):
        return test.id in adlar
    if isinstance(test, ast.Call) and _ad(test.func) == "len" and test.args:
        return isinstance(test.args[0], ast.Name) and test.args[0].id in adlar
    if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.Or):
        return any(_testte_ad(v, adlar) for v in test.values)
    if isinstance(test, ast.Compare) and len(test.ops) == 1 and isinstance(test.ops[0], (ast.Gt, ast.NotEq)):
        sag = test.comparators[0]
        sifir = isinstance(sag, ast.Constant) and sag.value == 0 and not isinstance(sag.value, bool)
        bos = isinstance(sag, (ast.List, ast.Tuple)) and not sag.elts and isinstance(test.ops[0], ast.NotEq)
        return (sifir or bos) and _testte_ad(test.left, adlar)      # I6 X8: `len(h) > 99` sayilmaz
    return False


def _sifirlanan_adlar(s):
    """Deyim s icinde (ic dallar dahil) yeniden atanan / bosaltilan adlar: `h = ...`, `h -= ...`, `del h`, `h.clear()`, `h.pop()`,
    `h.remove()` (I6 X7: bayrakla sifirlanan hata listesi). `h.append` / `h += ...` sifirlama degil."""
    out = set()
    for n in ast.walk(s):
        if isinstance(n, (ast.Assign, ast.AnnAssign)):
            for hd in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                out |= {x.id for x in ast.walk(hd) if isinstance(x, ast.Name)}
        elif isinstance(n, ast.AugAssign) and not isinstance(n.op, ast.Add) and isinstance(n.target, ast.Name):
            out.add(n.target.id)
        elif isinstance(n, ast.Delete):
            out |= {x.id for hd in n.targets for x in ast.walk(hd) if isinstance(x, ast.Name)}
        elif isinstance(n, (ast.For, ast.AsyncFor, ast.With, ast.AsyncWith, ast.NamedExpr)):
            hd = n.target if isinstance(n, (ast.For, ast.AsyncFor, ast.NamedExpr)) else None
            if hd is not None:
                out |= {x.id for x in ast.walk(hd) if isinstance(x, ast.Name)}
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("clear", "pop", "remove") \
                and isinstance(n.func.value, ast.Name):
            out.add(n.func.value.id)
    return out


def _deyim_cagrisi(s):
    """Dogrudan deyim cagrisi: `f(...)`, `x = f(...)`, `a, b = f(...)` -> Call (yoksa None)."""
    v = s.value if isinstance(s, (ast.Expr, ast.Assign, ast.AnnAssign)) else None
    return v if isinstance(v, ast.Call) else None


def _onceki_koruma(s, b, hatalar):
    """Yazimdan ONCE gelen ayni-blok deyimi s koruma mi? hatalar: o ana kadar bilinen hata listesi adlari (s'ye gore guncellenir)."""
    x = _hata_listesi_eki(s)
    if x:
        hatalar.add(x)
        return False
    hatalar -= _sifirlanan_adlar(s)            # I6 X7: ek ile `if h:` arasinda h yeniden atanir / bosaltilirsa koruma sayilmaz
    if isinstance(s, ast.If):
        if _koruma_testi(s.test) and _sonlanir(s.body, b):
            return True
        return _testte_ad(s.test, hatalar) and _sonlanir(s.body, b)
    c = _deyim_cagrisi(s)
    if c is not None:
        h = b.tek_fonk(_ad(c.func) or "")
        if h is not None and _yukselten_koruma(h, b):
            return True
        bicim = _hata_listesi_yardimcisi(h) if h is not None else None
        if bicim and isinstance(s, ast.Assign) and len(s.targets) == 1:
            hd = s.targets[0]
            if bicim[0] == "ad" and isinstance(hd, ast.Name):
                hatalar.add(hd.id)
            elif bicim[0] == "demet" and isinstance(hd, ast.Tuple) and bicim[1] < len(hd.elts) \
                    and isinstance(hd.elts[bicim[1]], ast.Name):
                hatalar.add(hd.elts[bicim[1]].id)
        return False
    if isinstance(s, (ast.For, ast.AsyncFor)) and not s.orelse:
        # on kontrol dongusu: dongu govdesinin ust duzeyinde `if <koruma>: raise / exit / return` (tum ilanlar yazimdan ONCE denetlenir;
        # continue / break sonraki yazimi durdurmaz, sayilmaz). Korumadan once break / continue / return iceren deyim varsa sayilmaz
        # (I6 X10); while dongusu (hic girilmeyebilir) sayilmaz (I6 X22). Bilinen sinir: gezilen kume ile yazilan kume esitligi.
        for i, g in enumerate(s.body):
            if isinstance(g, ast.If) and _koruma_testi(g.test) and g.body \
                    and (isinstance(g.body[-1], (ast.Raise, ast.Return)) or _sonlandiran_deyim(g.body[-1], b)):
                return not any(isinstance(x, (ast.Break, ast.Continue, ast.Return)) for d in s.body[:i] for x in ast.walk(d))
        return False
    if isinstance(s, ast.Try) and s.handlers and all(_sonlanir(hd.body, b) for hd in s.handlers) and not s.finalbody:
        for x in s.body:                                   # yukselten koruma try icinde, her except dali sonlandiriyor
            c = _deyim_cagrisi(x)
            h = b.tek_fonk(_ad(c.func) or "") if c is not None else None
            if h is not None and _yukselten_koruma(h, b):
                return True
    return False


def _konum_korumali(b, n, derin=0):
    """n (yazim cagrisi ya da cagri yeri) korumali mi? Kural (I4/I5): koruma n'nin ATASI olan bir blokta, n'den ONCE, ust duzey deyim:
    `if <koruma_testi>: <return/raise/continue/break/exit>`; ya da yukselten yerel yardimci cagrisi (try icindeyse her except
    sonlandirmali); ya da hata listesi (`if <koruma>: h.append(..)` / yardimcidan donen h) + `if h: <sonlandir>` ya da n `if h:`'in
    else dalinda; ya da n `if <active_testi>:` dalinda / `if <koruma_testi>:`'in else dalinda. Bayrakla birlesim (and), elif, ic ice
    if, yalniz uyari, yutulan try ve ilgisiz fonksiyondaki koruma SAYILMAZ. Ayni fonksiyonda yoksa: fonksiyonun BUTUN cagri yerleri
    (derinlik 4) korumali olmali; fonksiyon cagri disi kullaniliyorsa (geri cagirim) korumasiz."""
    kap = b.kap(n)
    zincir, x = [], n
    while x is not kap:
        e = b.ebeveyn.get(id(x))
        if e is None:
            break
        for alan in ("body", "orelse", "finalbody", "handlers"):
            lst = getattr(e, alan, None)
            if isinstance(lst, list) and any(y is x for y in lst):
                zincir.append((e, alan, lst, next(i for i, y in enumerate(lst) if y is x)))
        x = e
    hatalar = set()
    for e, alan, lst, i in reversed(zincir):            # distan ice: once ayni bloktaki onceki deyimler, sonra ata dal kosulu
        for s in lst[:i]:
            if _onceki_koruma(s, b, hatalar):
                return True
        if isinstance(e, ast.If):
            if alan == "body" and _active_testi(e.test):
                return True
            if alan == "orelse" and (_koruma_testi(e.test) or _testte_ad(e.test, hatalar)):
                return True
    if kap is b.agac or derin >= 4:
        return False
    cagrilar = [c for c in b.cagri.get(kap.name, []) if b.kap(c) is not kap]
    kullanim = [u for u in b.ad_kullanim.get(kap.name, []) if b.kap(u) is not kap]
    cagri_fonk = {id(c.func) for c in cagrilar}
    if not cagrilar or any(id(u) not in cagri_fonk for u in kullanim):
        return False
    return all(_konum_korumali(b, c, derin + 1) for c in cagrilar)


def _fonksiyon_korumali(agac, c, b=None):
    """Geriye uyumlu ad: yazim cagrisi c korumali mi (_konum_korumali)."""
    return _konum_korumali(b if b is not None else _Baglam(agac), c)


def betik_analizi(metin):
    """Betik metni -> (sinif, neden, riskli_fonksiyonlar): sinif 'aktif' (state=active yazabilir), 'taslak' (updateListing yazar; state
    korumasi yok ya da taslak hedefler: taslagi yayina alir, CLAUDE.md 7 Eyl) ya da None. Ayristirilamayan betik: duz metin aramasi."""
    if not _YAZIM_METNI.search(metin):               # hizli cikis (metin): yazim cagrisi bicimi hic yok
        return None, "", set()
    try:
        agac = ast.parse(metin)
    except SyntaxError:
        if re.search(r"""["']state["']\s*:\s*["']active["']|state\s*=\s*["']active["']""", metin):
            return "aktif", "ayristirilamadi + state active metni", {"*"}
        return None, "", set()
    adaylar = [(c, y) for c in ast.walk(agac) if isinstance(c, ast.Call) for y in [_yazim_cagrisi(c)] if y]
    if not adaylar:                                   # hizli cikis: yazim cagrisi yok
        return None, "", set()
    deger, state = _atamalar(agac)
    fonk = _fonk_haritasi(agac)
    b = _Baglam(agac)
    aktif, taslak = [], []
    for c, y in adaylar:
        method, yol, yukler = y
        if yol is None:                               # I5: yol degiskende (x = f"/shops/{s}/listings/{l}"; api.patch(x, ...))
            yol = _yol_coz(_yol_dugumu(c), deger)
        stler = sum((_state_degerleri(u, deger, state, fonk=fonk) for u in yukler), [])
        if any(_aktif_olabilir(s, deger) for s in stler):
            aktif.append((c, method))
        elif method in ("PATCH", "PUT") and yol is not None and _UPDATE_LISTING.search(yol.split("?")[0]) and not stler:
            taslak.append((c, method))

    def _sahipler(liste):
        hedef = {id(c) for c, _ in liste}
        return {ad for ad, n in fonk.items() if any(id(x) in hedef for x in ast.walk(n))} or {"*"}

    if aktif:
        c, m = aktif[0]
        return "aktif", f"satir {c.lineno}: {m} state active olabilir", _riskli_kapanis(fonk, _sahipler(aktif))
    korumasiz = [(c, m) for c, m in taslak if not _konum_korumali(b, c)]
    if taslak and (_TASLAK_HEDEF.search(metin) or korumasiz):
        c, m = (korumasiz or taslak)[0]
        return "taslak", f"satir {c.lineno}: updateListing yazimi, " + \
            ("taslak hedefliyor" if _TASLAK_HEDEF.search(metin) else "canli state korumasi yok ya da bayrakla atlatilabilir"), \
            _riskli_kapanis(fonk, _sahipler(taslak))
    return None, "", set()


def betik_sinifi(metin):
    s, neden, _ = betik_analizi(metin)
    return s, neden


def _ithaller(agac):
    """-> [(modul, [isimler] ya da None=tum modul)]"""
    out = []
    for n in ast.walk(agac):
        if isinstance(n, ast.Import):
            out += [(a.name.split(".")[0], None) for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            out.append((n.module.split(".")[-1], [a.name for a in n.names]))
    return out


class _Siniflar(dict):
    """{modul: (sinif, neden)} + .riskli {modul: riskli fonksiyon adlari} (is akisi ithal denetimi icin)."""
    riskli = None


def korunacak_betikler(kok):
    """Depodaki betikler -> {modul: (sinif, neden)}: dogrudan siniflananlar + riskli fonksiyonu ithal eden / modulu ithal edip riskli
    fonksiyonunu kullananlar (kapanis). Riskli olmayan yardimci (okuyucu, sabit) ithali sayilmaz."""
    agaclar, sinif, riskli = {}, {}, {}
    for d, _, fs in os.walk(os.path.join(kok, "scripts")):
        for f in fs:
            if _betik_mi(f):
                try:
                    t = open(os.path.join(d, f), encoding="utf-8", errors="replace").read()
                except OSError:
                    continue
                s, neden, r = betik_analizi(t)
                agaclar[f[:-3]] = t
                if s:
                    sinif[f[:-3]], riskli[f[:-3]] = (s, neden), r
    while True:
        yeni = {}
        for m, metin in agaclar.items():
            if m in sinif or not any(re.search(r"\b" + re.escape(x) + r"\b", metin) for x in sinif):
                continue                                    # siniflanan modul adi metinde yok: ithal edemez (ayristirma yok)
            try:
                agac = ast.parse(metin)
            except SyntaxError:
                continue
            for mod, isimler in _ithaller(agac):
                if mod not in sinif:
                    continue
                r = riskli[mod]
                if isimler is None:                                 # import mod -> mod.f kullanimi
                    kul = {x.attr for x in ast.walk(agac) if isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name)
                           and x.value.id == mod}
                    hit = "*" in r or bool(kul & r)
                    adlar = r if hit else set()
                else:
                    hit = "*" in isimler or "*" in r or bool(set(isimler) & r)
                    adlar = set(isimler) & r if "*" not in r else set(isimler)
                if hit:
                    yeni[m] = ((sinif[mod][0], f"{mod} riskli fonksiyonunu ithal eder ({', '.join(sorted(adlar)) or '*'})"),
                               _riskli_kapanis(_fonk_haritasi(agac), adlar | ({mod} if isimler is None else set())) | {"*"})
                    break
        if not yeni:
            out = _Siniflar(sinif)
            out.riskli = dict(riskli)
            return out
        for m, (s, r) in yeni.items():
            sinif[m], riskli[m] = s, r


def yayina_alan_betikler(kok):
    """Yalniz 'aktif' sinifi (state=active yazabilen) betikler."""
    return {m for m, (s, _) in korunacak_betikler(kok).items() if s == "aktif"}


# ------------------------------------------------------------------ kapi sablonu (tek kaynak; is akislari birebir bu metni tasir)
# Korumasi adimi u2-ilan-yazici yayin job'undaki adimla birebir (test_yayin_kilidi E). "Onay denemesi" ciktisi: yazan job, kapinin
# BU denemede (github.run_attempt) onaylandigini dogrular. "Re-run failed jobs" / tek job yeniden kosusu onceki denemenin kapi sonucunu
# kullanir (kapi yeniden kosmaz, Serdar'a yeni onay sorulmaz); deneme no tutmaz -> DUR. "Re-run all jobs" kapiyi yeniden kosar: yeni onay.
KAPI_SABLONU = """  serdar-onay:
    # YAYIN KILIDI (Serdar KARARLAR_20261218_72, Merkez KARARLAR_20261218_75): {aciklama}
    # GitHub environment serdar-yayin (gerekli onaylayici yalniz Serdar, dal politikasi main, admin atlatmasi kapali): Serdar GitHub
    # uygulamasindan onaylamadan bu job baslamaz, yazan job da (needs) baslamaz. Hicbir oturum pending_deployments onayi vermez.
    # Isletim: docs/YAYIN_KILIDI.md (yazim modu yalniz Serdar onaya hazirken tetiklenir; onay gecikirse kosu Reject edilir).
    # Korumasi adimi environment'i okur, required_reviewers'da depo sahibi yoksa FAIL (u2-ilan-yazici ile ayni adim). Sir yok, Etsy yok.
    # Denetim: scripts/etsy/u2_env_koruma.py --is-akisi-kok (test_yayin_kilidi.py, CI ai-beyan-test v2-test).
    if: ${{{{ {w} }}}}
    environment: serdar-yayin
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    outputs:
      deneme: ${{{{ steps.onay.outputs.deneme }}}}
    steps:
      - uses: actions/checkout@v4
      - name: Serdar onay korumasi (environment serdar-yayin required reviewers; token / Etsy oncesi)
        env:
          GH_TOKEN: ${{{{ github.token }}}}
          REPO: ${{{{ github.repository }}}}
          SAHIP: ${{{{ github.repository_owner }}}}
        run: |
          set -euo pipefail
          [[ -n "$REPO" && "$REPO" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] || {{ echo "::error::depo adi gecersiz"; exit 1; }}
          [[ -n "$SAHIP" && "$SAHIP" =~ ^[A-Za-z0-9-]+$ ]] || {{ echo "::error::depo sahibi gecersiz"; exit 1; }}
          U="repos/$REPO/environments/serdar-yayin"
          J=$(gh api "$U" 2>/dev/null) || J=""   # GITHUB_TOKEN (actions: read); olmazsa public depo icin kimliksiz okuma
          if [ -z "$J" ]; then J=$(curl -fsS --max-time 30 -H "Accept: application/vnd.github+json" "https://api.github.com/$U" 2>/dev/null) || J=""; fi
          [ -n "$J" ] || {{ echo "::error::serdar-yayin environment okunamadi / yok; yayin yok"; exit 1; }}
          P=$(gh api "$U/deployment-branch-policies" 2>/dev/null) || P=""
          if [ -z "$P" ]; then P=$(curl -fsS --max-time 30 -H "Accept: application/vnd.github+json" "https://api.github.com/$U/deployment-branch-policies" 2>/dev/null) || P=""; fi
          [ -n "$P" ] || {{ echo "::error::serdar-yayin dal politikasi okunamadi; yayin yok"; exit 1; }}
          PF=$(mktemp); printf '%s' "$P" > "$PF"
          printf '%s' "$J" | python3 scripts/etsy/u2_env_koruma.py --sahip "$SAHIP" --politika "$PF"
      - name: Onay denemesi (yeniden kosu korumasi)
        id: onay
        env:
          DENEME: ${{{{ github.run_attempt }}}}
        run: |
          set -euo pipefail
          [[ -n "$DENEME" && "$DENEME" =~ ^[1-9][0-9]*$ ]] || {{ echo "::error::run_attempt okunamadi"; exit 1; }}
          echo "deneme=$DENEME" >> "$GITHUB_OUTPUT"
"""
KAPI_BAGLANTI = """    needs: serdar-onay
    if: {kif}
"""
ONAY_SONUC_SABLONU = """      - name: Serdar onay sonucu (yazim modunda zorunlu)
        env:
          YAZIM: ${{{{ {w} }}}}
          ONAY: ${{{{ needs.serdar-onay.result }}}}
          ONAY_DENEME: ${{{{ needs.serdar-onay.outputs.deneme }}}}
          KOSU_DENEME: ${{{{ github.run_attempt }}}}
          REF: ${{{{ github.ref }}}}
        run: |
          set -euo pipefail
          [ -n "$YAZIM" ] && [[ "$YAZIM" =~ ^(true|false)$ ]] || {{ echo "::error::yazim modu okunamadi ('$YAZIM'). DUR."; exit 1; }}
          if [ "$YAZIM" = "true" ]; then
            [ -n "$ONAY" ] && [ "$ONAY" = "success" ] || {{ echo "::error::yazim modu Serdar onayi (serdar-yayin) olmadan calismaz (kapi: '$ONAY'). DUR."; exit 1; }}
            # Re-run failed jobs / tek job yeniden kosusu onceki denemenin onayini kullanir: onay bu denemede verilmis olmali
            [ -n "$ONAY_DENEME" ] && [ -n "$KOSU_DENEME" ] && [ "$ONAY_DENEME" = "$KOSU_DENEME" ] || {{ echo "::error::Serdar onayi bu denemeye ait degil (onay denemesi '$ONAY_DENEME', kosu denemesi '$KOSU_DENEME'); eski onay kullanilmaz, 'Re-run all jobs' yeni onay ister. DUR."; exit 1; }}
            # Etsy yazim modu yalniz main'den (docs/YAYIN_KILIDI.md): baska daldaki is akisi kopyasi kapiyi tasimayabilir
            [ -n "$REF" ] && [ "$REF" = "refs/heads/main" ] || {{ echo "::error::yazim modu yalniz main'den calisir (ref '$REF'). DUR."; exit 1; }}
            echo "Serdar onayi PASS (serdar-yayin, deneme $KOSU_DENEME, $REF)"
            echo "SERDAR_YAYIN_ONAY=$GITHUB_RUN_ID.$KOSU_DENEME" >> "$GITHUB_ENV"   # calisma ani kilidi (etsy_common.yazim_onay_kapisi)
          else
            echo "Yazim modu degil: Serdar onayi gerekmez"
          fi
"""


ISARET = "SERDAR_YAYIN_ONAY"          # etsy_common.YAZIM_ONAY: calisma ani kilidinin isareti
# (a) biciminde (job'un kendisi environment: serdar-yayin) isareti bu adim yazar; korumasi adimindan hemen sonra, yalniz bu metinle.
ISARET_ADIMI = """      - name: Serdar onay isareti (calisma ani yazim kilidi; etsy_common.yazim_onay_kapisi)
        run: |
          set -euo pipefail
          [ "$GITHUB_REF" = "refs/heads/main" ] || { echo "::error::yazim yalniz main'den"; exit 1; }
          echo "SERDAR_YAYIN_ONAY=$GITHUB_RUN_ID.$GITHUB_RUN_ATTEMPT" >> "$GITHUB_ENV"
"""


def isaret_denetle(ad, d, yml_metni):
    """SERDAR_YAYIN_ONAY yalniz iki yerde yazilabilir: onay_sonucu_metni sablonu (kapi job'una bagli job'un ilk adimi) ya da serdar-yayin
    job'unda korumasi adimindan hemen sonraki ISARET_ADIMI. Baska her gecis (env, run, yorum disi) FAIL: kilit elle acilamaz."""
    import yaml
    toplam = sum(s.count(ISARET) for s in yml_metni.splitlines() if not s.lstrip().startswith("#"))
    izinli, jobs = 0, d.get("jobs") if isinstance(d.get("jobs"), dict) else {}
    isaret_adimi = yaml.safe_load(ISARET_ADIMI)[0]
    kapi = jobs.get(KAPI_JOB)
    m = re.fullmatch(r"\$\{\{ (.+) \}\}", str(kapi.get("if") or "")) if isinstance(kapi, dict) else None
    for job in jobs.values():
        A = _adimlar(job)
        if m and kapi == _sablon_job(m.group(1)) and isinstance(job, dict) and job.get("needs") in (KAPI_JOB, [KAPI_JOB]) \
                and job.get("if") == kapili_if(m.group(1)) and A and A[0] == _sablon_ilk_adim(m.group(1)):
            izinli += str(A[0]["run"]).count(ISARET)
        if isinstance(job, dict) and _env_adi(job) == ENV_AD and _koruma_adimi_sirada(job):
            k = next(i for i, a in enumerate(A) if ENV_ADIM_ANAHTAR in str(a.get("name") or ""))
            if A[k + 1:k + 2] == [isaret_adimi]:
                izinli += isaret_adimi["run"].count(ISARET)
    return [] if toplam == izinli else [f"{ad}: {ISARET} sablon disinda geciyor ({toplam} gecis, izinli {izinli}): yazim kilidi elle acilamaz"]


def kapi_job_metni(w, aciklama):
    return KAPI_SABLONU.format(w=w, aciklama=aciklama)


def onay_sonucu_metni(w):
    return ONAY_SONUC_SABLONU.format(w=w)


def _sablon_job(w):
    import yaml
    return yaml.safe_load(kapi_job_metni(w, "x"))[KAPI_JOB]


def _sablon_ilk_adim(w):
    import yaml
    return yaml.safe_load(onay_sonucu_metni(w))[0]


def _adimlar(job):
    s = job.get("steps") if isinstance(job, dict) else None
    return [a for a in s if isinstance(a, dict)] if isinstance(s, list) else []


def _metin(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True)


def _env_adi(job):
    e = job.get("environment")
    return e.get("name") if isinstance(e, dict) else e


def _koruma_adimi_sirada(job):
    """korumasi adimi var ve ilk sir (secrets.) kullanan adimdan once; adim u2_env_koruma.py'yi --sahip ile kosar."""
    A = _adimlar(job)
    k = [i for i, a in enumerate(A) if ENV_ADIM_ANAHTAR in str(a.get("name") or "")
         and "u2_env_koruma.py --sahip" in str(a.get("run") or "")]
    s = [i for i, a in enumerate(A) if "secrets." in _metin(a)]
    return bool(k) and (not s or k[0] < s[0])


_ITHAL = re.compile(r"\bfrom\s+(?:[\w.]*\.)?(\w+)\s+import\s+(\([^)]*\)|[^\n;#]+)")


def _adla_calisan(adimlar, moduller, riskli):
    """I5 ORTA-3: `.py` olmadan gecen modul adlari: `python -m x.<mod>`, `python -c 'import <mod>'`, heredoc ithali, degiskendeki ad
    (`B=<mod>; python3 scripts/etsy/$B.py`). Adim metninde modul adi tam kelime gecerse kosuyor sayilir. Tek istisna: yalniz
    `from <mod> import <adlar>` ve adlarin hicbiri riskli fonksiyon degil (sabit / okuyucu ithali; riskli bilgisi yoksa istisna yok).
    Bilinen sinir (docs/YAYIN_KILIDI.md): adi hic gecmeyen cagri (ad tamamen girdi / degiskenden gelir, or. `python3 "$t"`,
    `${{ inputs.betik }}.py`; kabuk betigi .sh; baska is akisi / composite action) yakalanmaz."""
    if not moduller:
        return set()
    metin = re.sub(r"\\[ \t]*\n", " ", "\n".join(str(a.get("run") or "") for a in adimlar))   # I6 W1: `\` ile satir devami birlesir
    out = set()
    for m in moduller:
        konumlar = [x.span() for x in re.finditer(r"(?<![\w-])" + re.escape(m) + r"(?![\w-])", metin)]
        if not konumlar:
            continue
        guvenli = []
        for x in _ITHAL.finditer(metin):
            if x.group(1) != m:
                continue
            adlar = set(re.findall(r"[A-Za-z_]\w*|\*", x.group(2)))   # tirnak / parantez / `as` takma adi dahil tum adlar (genis = temkinli)
            r = (riskli or {}).get(m)
            if r is not None and "*" not in r and "*" not in adlar and not (adlar & set(r)):
                guvenli.append(x.span(1))
        if any(not any(g[0] <= k[0] and k[1] <= g[1] for g in guvenli) for k in konumlar):
            out.add(m)
    return out


def is_akisi_denetle(ad, yml_metni, aktifler):
    """-> hata listesi (bos = PASS). ad: dosya adi (orn. pod-night.yml). aktifler: {modul: (sinif, neden)} (korunacak_betikler)
    ya da modul adlari kumesi (hepsi 'aktif' sayilir)."""
    siniflar = dict(aktifler) if isinstance(aktifler, dict) else {m: ("aktif", "") for m in aktifler}
    riskli = getattr(aktifler, "riskli", None)
    import yaml
    try:
        d = yaml.safe_load(yml_metni)
    except yaml.YAMLError as e:
        return [f"{ad}: YAML okunamadi ({e})"]
    if not isinstance(d, dict):
        return [f"{ad}: YAML sozluk degil"]
    jobs = d.get("jobs") or {}
    if not isinstance(jobs, dict):
        return [f"{ad}: jobs sozluk degil"]
    desen = re.compile(r"(?<![\w.-])(?:[\w./-]*/)?(" + "|".join(sorted(map(re.escape, aktifler)) or ["(?!)"]) + r")\.py\b")
    aktif_satir = re.compile(r"""["']state["']\s*:\s*["']active["']|state=active""")
    hatalar = isaret_denetle(ad, d, yml_metni)
    for jad, job in jobs.items():
        if not isinstance(job, dict):
            continue
        calisan = sorted({m.group(1) for a in _adimlar(job) for m in desen.finditer(str(a.get("run") or ""))}
                         | _adla_calisan(_adimlar(job), aktifler, riskli))
        satir = [a.get("name") for a in _adimlar(job) if aktif_satir.search(str(a.get("run") or ""))
                 and re.search(r"PATCH|patch|PUT|put", str(a.get("run") or ""))]
        if not calisan and not satir:
            continue
        neden = ", ".join([f"{m} [{'yayina alir' if siniflar.get(m, ('aktif',))[0] == 'aktif' else 'taslaga updateListing yazar'}]"
                           for m in calisan] + [f"satir ici state=active ({x})" for x in satir])
        if (ad, jad) in ISTISNA:
            if job.get("if") == ISTISNA[(ad, jad)] and _env_adi(job) is None:
                continue
            hatalar.append(f"{ad}:{jad}: istisna kosulu bozuk (if {job.get('if')!r}); {neden}")
            continue
        if _env_adi(job) == ENV_AD:
            if _koruma_adimi_sirada(job):
                continue
            hatalar.append(f"{ad}:{jad}: environment {ENV_AD} var ama '{ENV_ADIM_ANAHTAR}' adimi yok ya da ilk sirdan sonra; {neden}")
            continue
        kapi = jobs.get(KAPI_JOB) if isinstance(jobs.get(KAPI_JOB), dict) else None
        needs = job.get("needs")
        needs = [needs] if isinstance(needs, str) else list(needs or [])
        if kapi is None or KAPI_JOB not in needs:
            hatalar.append(f"{ad}:{jad}: ilani yayina alabilen betik ({neden}) {ENV_AD} korumasi OLMADAN kosuyor "
                           f"(environment yok, '{KAPI_JOB}' kapi job'una bagli degil)")
            continue
        kif = str(kapi.get("if") or "")
        m = re.fullmatch(r"\$\{\{ (.+) \}\}", kif)
        if not m:
            hatalar.append(f"{ad}:{KAPI_JOB}: if '${{{{ W }}}}' biciminde degil ({kif!r})")
            continue
        w = m.group(1)
        if kapi != _sablon_job(w):
            hatalar.append(f"{ad}:{KAPI_JOB}: kapi job'u sablondan farkli (u2_env_koruma.kapi_job_metni: environment {ENV_AD}, "
                           "korumasi adimi, onay denemesi ciktisi; sir yok)")
        if job.get("if") != kapili_if(w):
            hatalar.append(f"{ad}:{jad}: if kapi sonucuna bagli degil (beklenen {kapili_if(w)!r}, gelen {job.get('if')!r})")
        A = _adimlar(job)
        if not A or A[0] != _sablon_ilk_adim(w):
            hatalar.append(f"{ad}:{jad}: ilk adim '{ONAY_SONUC_AD}' sablonla birebir degil (YAZIM = W, kapi sonucu success, "
                           "onay denemesi = kosu denemesi)")
    return hatalar


def depo_denetle(kok):
    aktifler = korunacak_betikler(kok)
    hatalar, bakilan = [], 0
    wd = os.path.join(kok, ".github", "workflows")
    for f in sorted(os.listdir(wd)):
        if f.endswith((".yml", ".yaml")):
            bakilan += 1
            hatalar += is_akisi_denetle(f, open(os.path.join(wd, f), encoding="utf-8", errors="replace").read(), aktifler)
    return aktifler, bakilan, hatalar


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--sahip")
    g.add_argument("--is-akisi-kok", help="statik yayin kilidi denetimi: depo koku")
    ap.add_argument("--politika", help="--sahip ile zorunlu: GET .../deployment-branch-policies yaniti dosyasi")
    a = ap.parse_args(argv)
    if a.is_akisi_kok:
        aktifler, n, hatalar = depo_denetle(a.is_akisi_kok)
        if not aktifler:
            print("::error::yayina alan betik bulunamadi (desen bozuk?); denetim FAIL", flush=True)
            return 1
        for h in hatalar:
            print(f"::error::YAYIN KILIDI: {h}", flush=True)
        print(f"yayin kilidi denetimi: {n} is akisi, korunacak betikler "
              f"{', '.join(f'{m} ({s})' for m, (s, _) in sorted(aktifler.items()))}, hata {len(hatalar)} -> "
              f"{'FAIL' if hatalar else 'PASS'}", flush=True)
        return 1 if hatalar else 0
    pol = None
    if a.politika:
        try:
            pol = open(a.politika, encoding="utf-8").read()
        except OSError:
            pol = None
    ok, neden = dogrula(sys.stdin.read(), a.sahip, pol)
    if not ok:
        print(f"::error::{ENV_AD} environment korumasi yok ({neden}); yayin yok, token / Etsy istegi yok", flush=True)
        return 1
    print(f"environment korumasi PASS ({neden})", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
