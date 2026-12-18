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
             dict(state=...), degisken / parametre, x["state"] = ..., x.update(state=...), {**x}, kosullu ifade. Sabit inactive / draft degil.
  'taslak' : updateListing (PATCH / PUT /shops/{}/listings/{}) yazar ve ya taslak hedefler (state=draft listesi) ya da metinde canli state
             korumasi (!= "active", in {"draft"...}) yok: taslaga updateListing taslagi yayina alir (CLAUDE.md 7 Eyl). Sezgiseldir.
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
# taslaga dokunmama korumasi (metin): canli state active degilse atla / dur. Yoksa updateListing yazan betik taslagi yayina alabilir.
_STATE_KORUMA = re.compile(r"""!=\s*["'](?:in)?active["']|["']active["']\s*!=|not\s+in\s*[(\[{]\s*["']active["']"""
                           r"""|\bin\s*[(\[{]\s*["']draft["']""")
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
    return None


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


def _state_degerleri(n, deger, state, derin=0):
    """Yuk dugumundeki 'state' degerleri (dugum listesi). Dict, dict(state=...), {**x}, degisken (atama + x["state"] = ...)."""
    if derin > 6 or n is None:
        return []
    out = []
    if isinstance(n, ast.Dict):
        for k, v in zip(n.keys, n.values):
            if k is None:
                out += _state_degerleri(v, deger, state, derin + 1)          # {**x}
            elif isinstance(k, ast.Constant) and k.value == "state":
                out.append(v)
    elif isinstance(n, ast.Call) and _ad(n.func) == "dict":
        out += [k.value for k in n.keywords if k.arg == "state"]
        out += sum((_state_degerleri(a, deger, state, derin + 1) for a in n.args), [])
        out += sum((_state_degerleri(k.value, deger, state, derin + 1) for k in n.keywords if k.arg is None), [])
    elif isinstance(n, ast.Name):
        out += state.get(n.id, [])
        for v in deger.get(n.id, []):
            out += _state_degerleri(v, deger, state, derin + 1)
    elif isinstance(n, ast.IfExp):
        out += _state_degerleri(n.body, deger, state, derin + 1) + _state_degerleri(n.orelse, deger, state, derin + 1)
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


def _fonksiyon_korumali(agac, c):
    """Yazim cagrisi c, AYNI fonksiyonda (en icteki def; yoksa modul) kendisinden ONCE gelen bir state korumasi ile mi korunuyor?
    Koruma: c'den once biten `if <koruma_testi>:` (c o dalin icinde degil) ya da c'yi iceren `if <active_testi>:`."""
    kap = agac
    for n in ast.walk(agac):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.lineno <= c.lineno <= (n.end_lineno or n.lineno):
            if kap is agac or n.lineno >= kap.lineno:
                kap = n
    for g in ast.walk(kap):
        if not isinstance(g, ast.If) or g is kap:
            continue
        icinde = any(x is c for x in ast.walk(g))
        govde_icinde = any(x is c for b in g.body for x in ast.walk(b))
        if not icinde and g.lineno < c.lineno and _koruma_testi(g.test):
            return True
        if govde_icinde and _active_testi(g.test):
            return True
    # Yedek: koruma cagiran / yardimci fonksiyonda (or. fiyat_490 kapilar(), pod_5x7_yaz kayma()): modulde herhangi bir koruma testi.
    # Ayni fonksiyon sarti tek basina 6 korumali betigi (beyan_marka_yaz, fiyat_490, format_adlari, pod_5x7_yaz, poster_metin_yaz,
    # seo51_yaz) yanlis FAIL ediyordu; cagri grafigi analizi yok. Bayrakla atlatilabilen (`and`) koruma burada da GECERSIZ.
    # Yedek yalniz c'yi iceren fonksiyonun DISINDAKI korumayi sayar: ayni fonksiyonda PATCH'ten SONRA gelen koruma koruma degildir (I4 4).
    ic = set() if kap is agac else {id(x) for x in ast.walk(kap)}
    for g in ast.walk(agac):
        if isinstance(g, ast.If) and id(g) not in ic and not any(x is c for x in ast.walk(g)) and _koruma_testi(g.test):
            return True
    return False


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
    aktif, taslak = [], []
    for c, y in adaylar:
        method, yol, yukler = y
        stler = sum((_state_degerleri(u, deger, state) for u in yukler), [])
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
    korumasiz = [(c, m) for c, m in taslak if not _fonksiyon_korumali(agac, c)]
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
            return sinif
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
          else
            echo "Yazim modu degil: Serdar onayi gerekmez"
          fi
"""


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


def is_akisi_denetle(ad, yml_metni, aktifler):
    """-> hata listesi (bos = PASS). ad: dosya adi (orn. pod-night.yml). aktifler: {modul: (sinif, neden)} (korunacak_betikler)
    ya da modul adlari kumesi (hepsi 'aktif' sayilir)."""
    siniflar = dict(aktifler) if isinstance(aktifler, dict) else {m: ("aktif", "") for m in aktifler}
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
    hatalar = []
    for jad, job in jobs.items():
        if not isinstance(job, dict):
            continue
        calisan = sorted({m.group(1) for a in _adimlar(job) for m in desen.finditer(str(a.get("run") or ""))})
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
