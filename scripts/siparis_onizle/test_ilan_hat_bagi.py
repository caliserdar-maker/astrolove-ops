#!/usr/bin/env python3
"""Ilan-hat bagi testi (4 Ara 2026, Siparis-Hatti-Tamamlama E; KARARLAR_20261204_171). AG YOK (socket kapali; dosya okuma).
Kaynak: data/pod/etsy_varyasyon_adlari.json (envanter-oku mod=hat salt okuma kosusu 47238527815; varyasyon_adlari_kur.py) + kart metni
(scripts/kart_standart/kartlar.py C1_SATIR). Musteri verisi yok.
YONTEM (inceleme E YUKSEK 1-2 sonrasi, ISLEVSEL): Etsy'deki her (Format, Color, Size) uclusu ve her ciftin alan adlari icin sahte siparis
okumasi (KISISEL.json bicimi) kurulur ve GERCEK hat kodundan gecirilir:
  siparis_v2 (KARAR, Serdar 4 Ara Secenek A: MIDNIGHT_BLUE her format, PURE_WHITE yalniz baski): siparis-yardimci.yml siparis_v2 isinin
  "Girdi (KISISEL.json) + maske" adimi BASH ile kosulur (O4 D1-D2, RAPOR_HAT_TAMAMLAMA §4 YUKSEK 1-2): run betigi PyYAML ile okunur,
  bastan `mkdir -p /tmp/g` satirina kadar (format case + renk case dahil, satirlar degistirilmeden) GitHub'in varsayilan kabugu `bash -e`
  ile her (Format, renk, olcu) icin kosar; kabul = cikis 0, baski / dijital = betigin GITHUB_ENV'e yazdigi TESLIM_TUR. Karar tablosu
  (V2_KARAR + BASKI, Serdar 4 Ara) yalniz beklenen deger; bash sonucuyla karsilastirilir (metin ayristirma karar icin kullanilmaz).
  Kabul edilen uclu ayrica siparis_v2_girdi.main (gercek fonksiyon) -> cikis 0 olmali; olcu kesit_olcum.PX'te.
  Bash kosusunda ag YOK: curl / wget / rclone / gh / git / ssh / nc sahte (cagri = FAIL), alt surec python'unda socket kapali (sitecustomize).
  SINIR: adimin `mkdir -p /tmp/g` sonrasi (Drive okuma, receipt denetimi) kosulmaz; o kisim siparis_v2_girdi.main ile denetlenir.
  Eski yol (diger renkler ve PW dijital): siparis-giris.yml renk ve olcu secenekleri (yalniz secenek denetimi; eski yolun kapi seti farkli).
Siparis okumasindaki ozellik adlari: envanter "Primary color" -> siparis "Color" (VARSAYIM, SIPARIS_AD; kanit: siparis_v2 renk kapisi "Color"
okur ve gercek siparisler bu kapidan geciyor; okuma kodu scripts/etsy/siparis_kisisel.py formatted_name'i aynen yazar).
Kart (C1_SATIR) format basliklari Etsy formatlariyla iki yonlu ayni olmali. kupa / yd: veride aile yoksa BILGI satiri basilir (denetlenmedi).
SINIR: Etsy panelinden SONRADAN yapilan degisikligi YAKALAMAZ (veri kosu aninin fotografidir; yeni envanter kosusu + yeni veri gerekir)."""
import ast
import contextlib
import copy
import csv
import io
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "siparis_onizle"))
import kesit_olcum as KO  # noqa: E402
import siparis_v2_girdi as G  # noqa: E402
import yaml  # noqa: E402

VERI = KOK / "data" / "pod" / "etsy_varyasyon_adlari.json"
BURCLAR = {"ARIES", "TAURUS", "GEMINI", "CANCER", "LEO", "VIRGO", "LIBRA", "SCORPIO", "SAGITTARIUS", "CAPRICORN", "AQUARIUS", "PISCES"}


def sabitler(yol, *adlar):
    """Modulu calistirmadan (AST) basit sabitleri okur: ad = "x" | ad1, ad2 = "x", "y" | ad = re.compile(r"...", ...)."""
    d = {}
    for n in ast.parse(Path(yol).read_text(encoding="utf-8")).body:
        if not isinstance(n, ast.Assign):
            continue
        for h in n.targets:
            if isinstance(h, ast.Name) and h.id in adlar:
                v = n.value
                if isinstance(v, ast.Call) and getattr(v.func, "attr", "") == "compile":
                    v = v.args[0]
                d[h.id] = ast.literal_eval(v)
            elif isinstance(h, ast.Tuple) and isinstance(n.value, ast.Tuple):
                for e, v in zip(h.elts, n.value.elts):
                    if isinstance(e, ast.Name) and e.id in adlar:
                        d[e.id] = ast.literal_eval(v)
    eksik = set(adlar) - set(d)
    assert not eksik, f"{yol}: sabit okunamadi {eksik}"
    return d


def yml_renk_secenek(yol, girdi="renk"):
    m = re.search(girdi + r":\s*\n(?:\s+\w+:.*\n)*?\s+options:\s*\[([^\]]+)\]", Path(yol).read_text(encoding="utf-8"))
    assert m, f"siparis-giris {girdi} secenekleri okunamadi"
    return {x.strip().strip('"') for x in m.group(1).split(",")}


YML = KOK / ".github" / "workflows" / "siparis-yardimci.yml"
ADIM = "Girdi (KISISEL.json) + maske"                                  # siparis_v2 isinin girdi adimi (format + renk kapisi)
KESIM = "mkdir -p /tmp/g"                                              # bu satirdan sonrasi Drive okumasi (kosulmaz)
SAHTE_RECEIPT = "9000000001"                                           # CLAUDE.md test receipt bicimi (900000000N)
SAHTE_ARAC = ("curl", "wget", "rclone", "gh", "git", "ssh", "nc")
_TD = Path(tempfile.mkdtemp())
_BETIK = {}
_KAPI = {}


def yml_kapi_betigi(metin):
    """siparis-yardimci.yml metni -> ADIM run betiginin KESIM satirina kadarki GERCEK satirlari (degistirilmeden). Bicim bozuksa AssertionError."""
    y = yaml.safe_load(metin)
    is_ = y["jobs"]["siparis_v2"]
    adim = [x for x in is_["steps"] if x.get("name") == ADIM]
    assert len(adim) == 1, f"adim {ADIM!r} sayisi {len(adim)} (tam 1 olmali)"
    adim = adim[0]
    assert "shell" not in adim and not is_.get("defaults") and not y.get("defaults"), "kabuk ayari degisti (test GitHub varsayilani bash -e ile kosar)"
    env = adim.get("env") or {}
    for k, v in (("FMT", "${{ inputs.format }}"), ("RK", "${{ inputs.renk }}"), ("MOD", "${{ inputs.mod }}"), ("CO", "${{ inputs.tani }}"),
                 ("ID_", "${{ inputs.isim_duzen }}"), ("GH", "${{ inputs.hedef }}")):
        assert env.get(k) == v, f"adim env {k} = {env.get(k)!r} (beklenen {v!r})"
    satir = adim["run"].splitlines()
    k = [i for i, x in enumerate(satir) if KESIM in x]
    assert len(k) == 1, f"{KESIM!r} satiri {len(k)} (tam 1 olmali)"
    on = satir[:k[0]]
    for d in ('case "$FMT" in', 'case "${RK:-}" in', "TESLIM_TUR="):
        assert sum(d in x for x in satir) == 1 and sum(d in x for x in on) == 1, f"{d!r} kosulan bolumde tam 1 kez olmali"
    return "\n".join(on) + "\n"


def _sahte_ortam():
    """Sahte ag araclari + sitecustomize + olay.json; is parcaciklari baslamadan TEK kez kurulur (kapi_hazirla)."""
    d = _TD / "sahte"
    if not (_TD / "olay.json").exists():
        d.mkdir(exist_ok=True)
        for a in SAHTE_ARAC:
            (d / a).write_text(f'#!/bin/sh\necho "{a}" >> "{_TD}/ag_cagri"\nexit 97\n', encoding="utf-8")
            (d / a).chmod(0o755)
        (d / "sitecustomize.py").write_text(
            "import socket\n"
            "def _y(*a, **k):\n"
            f"    open({str(_TD / 'ag_cagri')!r}, 'a').write('python socket\\n')\n"
            "    raise OSError('ag yok (test)')\n"
            "socket.socket.connect = _y\nsocket.create_connection = _y\n", encoding="utf-8")
        (_TD / "olay.json").write_text(json.dumps({"inputs": {"receipt": SAHTE_RECEIPT}}), encoding="utf-8")
    return d


def ag_cagrisi():
    f = _TD / "ag_cagri"
    return f.read_text(encoding="utf-8").split() if f.exists() else []


def _bash(betik_yolu, F, RK, olcu):
    d = _TD / "sahte"
    fd, genv = tempfile.mkstemp(dir=_TD, prefix="env")                 # her kosuya ayri GITHUB_ENV (is parcacigi guvenli)
    os.close(fd)
    genv = Path(genv)
    env = dict(PATH=f"{d}:{os.environ.get('PATH', '/usr/bin:/bin')}", PYTHONPATH=str(d), HOME=str(_TD), LANG="C.UTF-8",
               GH="", CO=f"CANCER_LEO:{olcu}", FMT=F, ID_="", RK=RK, MOD="siparis_v2", SIPARIS_IZ_ANAHTARI="",
               GITHUB_EVENT_PATH=str(_TD / "olay.json"), GITHUB_ENV=str(genv))
    r = subprocess.run(["bash", "--noprofile", "--norc", "-e", str(betik_yolu)], env=env, cwd=str(_TD), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=60)
    ge = dict(x.split("=", 1) for x in genv.read_text(encoding="utf-8").splitlines() if "=" in x)
    genv.unlink()
    return (r.returncode == 0, ge.get("TESLIM_TUR") if r.returncode == 0 else None)


def kapi_hazirla(metin, istek):
    """istek: {(F, RK, olcu)} -> _KAPI[(metin, F, RK, olcu)] = (kabul, TESLIM_TUR) (bash; paralel, onbellekli)."""
    if metin not in _BETIK:
        _BETIK[metin] = _TD / f"betik{len(_BETIK)}.sh"
        _BETIK[metin].write_text(yml_kapi_betigi(metin), encoding="utf-8")
    _sahte_ortam()
    yeni = sorted({x for x in istek if (metin, *x) not in _KAPI})
    with ThreadPoolExecutor(max_workers=8) as ex:
        for x, r in zip(yeni, ex.map(lambda x: _bash(_BETIK[metin], *x), yeni)):
            _KAPI[(metin, *x)] = r


def kapi(metin, F, RK, olcu):
    if (metin, F, RK, olcu) not in _KAPI:
        kapi_hazirla(metin, {(F, RK, olcu)})
    return _KAPI[(metin, F, RK, olcu)]


def kart_formatlari():
    """C1_SATIR'in format basliklari ("14 Sizes" haric; satir WA.BOYLAR icerdigi icin literal_eval degil, yalniz ilk ogeler)."""
    for n in ast.parse((KOK / "scripts" / "kart_standart" / "kartlar.py").read_text(encoding="utf-8")).body:
        if isinstance(n, ast.Assign) and any(isinstance(h, ast.Name) and h.id == "C1_SATIR" for h in n.targets):
            return [e.elts[0].value for e in n.value.elts if isinstance(e.elts[0], ast.Constant) and "Sizes" not in e.elts[0].value]
    raise AssertionError("kartlar.C1_SATIR yok")


def kabul_listeleri():
    yd = sabitler(KOK / "scripts" / "etsy" / "yd_yapi_kuru.py", "DIJITAL", "BASKI")
    giris = KOK / ".github" / "workflows" / "siparis-giris.yml"
    return dict(
        yml=YML.read_text(encoding="utf-8"),                            # karar bash kosusundan (kapi); metin yalniz betik kaynagi
        renk=set(G.RENKLER) | yml_renk_secenek(giris),                 # matris.py uyumu
        renk_eski=yml_renk_secenek(giris), olcu_eski=yml_renk_secenek(giris, "olcu"),
        ciftler={r["cift"].strip().upper(): r["listing_id"].strip() for r in csv.DictReader(open(KOK / "data" / "pod" / "pod78_ids.csv", encoding="utf-8"))},
        olcu=set(KO.PX),
        kupa_soru=re.compile(sabitler(KOK / "scripts" / "prodigi" / "kisisel_siparis.py", "SORU_RE")["SORU_RE"], re.I),
        yd_format={yd["DIJITAL"], yd["BASKI"]},
        kart=kart_formatlari())


YML_MUTASYON = (                                                       # (ad, yml'de tam 1 kez gecen metin, yerine, beklenen fark)
    ("MB satiri reddeder", 'MIDNIGHT_BLUE) ;;', 'MIDNIGHT_BLUE) echo "::error::m"; exit 1;;', "yml kapisi reddeder"),
    ("PW || -> &&", '[ "$TT" = "baski" ] || {', '[ "$TT" = "baski" ] && {', "karar disi kabul eder"),
    ("Personalized Print dijitale", 'Print|"Personalized Print") TT=baski;; "Digital File"|', 'Print) TT=baski;; "Personalized Print"|"Digital File"|',
     "TESLIM_TUR 'dijital' != karar 'baski'"),
    ("Personalized Digital format case'te yok", '|"Personalized Digital") TT=dijital', ') TT=dijital', "yml kapisi reddeder"),
    ("renk case'te bilinmeyen renk kabul", '*) echo "::error::renk MIDNIGHT_BLUE | PURE_WHITE"; exit 1;;', '*) ;;', "karar disi kabul eder"),
    ("adim env FMT eslemesi", 'FMT: "${{ inputs.format }}"', 'FMT: "${{ inputs.renk }}"', "yml kapi betigi okunamadi"),
)
V2_KARAR = {"MIDNIGHT_BLUE": "hepsi", "PURE_WHITE": "baski"}         # Serdar 4 Ara Secenek A (SIPARIS_DERSLER test kapisi "Yol ve renk")
SIPARIS_AD = {"Format": "Format", "Primary color": "Color", "Color": "Color", "Size": "Size"}   # envanter adi -> siparis okumasi adi (VARSAYIM)
BASKI = {"Print", "Personalized Print"}
NONAME = "Digital, No Names"


def poster_alan_okunur(ad):
    """(matris.py uyumu) "Name under <Burc>", "Left name" / "Right name" ya da "Your message"."""
    if ad == "Your message" or ad in KO.LR_ALANLAR:
        return True
    return ad.startswith("Name under ") and ad[len("Name under "):].strip().upper() in BURCLAR


def renk_kodu(C):
    return C.strip().upper().replace(" ", "_")


def girdi_kos(td, cift, lid, alanlar, F, C, S, n=[0]):
    """Sahte siparis okumasi -> GERCEK siparis_v2_girdi.main; cikis kodu (ciktisi yutulur)."""
    n[0] += 1
    dolu = F != NONAME
    deg = {}
    for a in alanlar:
        deg[a] = ("Test message one" if a == "Your message" else ("TESTA" if a in (KO.isim_alanlari(*sorted(cift.split("_")))[0],) else "TESTB")) if dolu else ""
    var = [dict(ad=a, deger=d) for a, d in deg.items()] + [dict(ad="Color", deger=C), dict(ad="Size", deger=S), dict(ad="Format", deger=F)]
    k = td / f"K{n[0]}.json"
    k.write_text(json.dumps({"receipt_id": None, "kalemler": [{"listing_id": int(lid), "sku": "SAHTE", "varyasyon": var}]}), encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        try:
            return G.main([str(k), cift, KO.olcu_oku(S), renk_kodu(C), F, str(td / "istek.json")])
        except Exception:                                              # cokme = FAIL
            return 99


def v2_olmali(F, C):
    """KARAR (Serdar 4 Ara Secenek A): beklenen deger; yml'nin ne yaptigi bash kosusundan (kapi) okunur."""
    r = V2_KARAR.get(renk_kodu(C))
    return r == "hepsi" or (r == "baski" and F in BASKI)


def tt_karar(F):
    return "baski" if F in BASKI else "dijital"


def tt_kod(F):
    """kesit_olcum (uretim / kesit kodu) siniflamasi; bash TESLIM_TUR ile ayni olmali."""
    return "baski" if F in KO.BASKI_FORMATLAR else ("dijital" if F in KO.DIJITAL_FORMATLAR else None)


def kapi_farki(metin, F, C, olcu, bilinen=True):
    """bash kapisi (kabul, TESLIM_TUR) karar tablosuyla ayni mi; fark metni ya da None. bilinen=False: hatta olmayan format (ret beklenir)."""
    ok, tt = kapi(metin, F, renk_kodu(C), olcu)
    ol = bilinen and v2_olmali(F, C)
    if ol and not ok:
        return f"siparis_v2 yml kapisi reddeder: {(F, C, olcu)!r}"
    if ok and not ol:
        return f"siparis_v2 yml kapisi karar disi kabul eder: {(F, C, olcu)!r}"
    if ok and tt != tt_karar(F):
        return f"yml TESLIM_TUR {tt!r} != karar {tt_karar(F)!r}: {(F, C, olcu)!r}"
    if ok and tt != tt_kod(F):
        return f"yml TESLIM_TUR {tt!r} != kesit_olcum {tt_kod(F)!r}: {(F, C, olcu)!r}"
    return None


def farklar(veri, K, td=None):
    f = []
    A = veri["aileler"]
    p = A.get("poster")
    if not p:
        return ["poster ailesi veride yok"]
    for k in ("Format", "Color", "Size", "ozellik_adlari", "kisisel_alanlar", "uclu", "cift_alanlar"):
        if not p.get(k):
            f.append(f"poster {k} bos ya da yok")
    for x in p.get("ozellik_adlari") or []:
        if x not in SIPARIS_AD:
            f.append(f"poster ozellik adi hatta yok: {x!r}")
    kf = set(K["kart"]); ef = set(p.get("Format") or [])
    for x in sorted(kf - ef):
        f.append(f"kart Format Etsy'de yok: {x!r}")
    for x in sorted(ef - kf):
        f.append(f"Etsy Format kartta yok: {x!r}")
    try:
        yml_kapi_betigi(K["yml"])
    except AssertionError as e:
        return f + [f"yml kapi betigi okunamadi: {e}"]
    tablo = [(F, C, "8x10") for F in sorted(ef | set(KO.FORMATLAR) | {"Personalized Gold"})
             for C in sorted(set(V2_KARAR) | K["renk_eski"] | {"NEON_PINK"})]            # karar tablosu: her format x renk (veriden bagimsiz)
    uc = [(F, C, KO.olcu_oku(S)) for F, C, S in p.get("uclu") or []]
    kapi_hazirla(K["yml"], {(F, renk_kodu(C), o) for F, C, o in tablo + uc})
    for F, C, o in tablo:
        x = kapi_farki(K["yml"], F, C, o, bilinen=F in ef | set(KO.FORMATLAR))
        if x:
            f.append("karar tablosu: " + x)
    td = td or Path(tempfile.mkdtemp())
    ca = p.get("cift_alanlar") or {}
    for c in sorted(set(K["ciftler"]) - set(ca)):
        f.append(f"cift veride yok: {c}")
    ref = "CANCER_LEO"
    for F, C, S in p.get("uclu") or []:
        x = kapi_farki(K["yml"], F, C, KO.olcu_oku(S))
        if x:
            f.append(x)
        elif v2_olmali(F, C):
            if KO.olcu_oku(S) not in K["olcu"]:
                f.append(f"siparis_v2 olcu tablosunda yok: {(F, C, S)!r}")
            elif ref in ca and girdi_kos(td, ref, K["ciftler"][ref], ca[ref], F, C, S) != 0:
                f.append(f"siparis_v2_girdi reddeder: {(F, C, S)!r}")
        elif renk_kodu(C) not in K["renk_eski"] or KO.olcu_oku(S) not in K["olcu_eski"]:
            f.append(f"eski yol secenegi yok: {(F, C, S)!r}")
    ornek = {}
    for F, C, S in p.get("uclu") or []:
        if renk_kodu(C) == "MIDNIGHT_BLUE":
            ornek.setdefault(F, (F, C, S))
    for c, al in sorted(ca.items()):
        if c not in K["ciftler"]:
            f.append(f"cift ilan listesinde yok: {c}")
            continue
        for F, C, S in ornek.values():
            if girdi_kos(td, c, K["ciftler"][c], al, F, C, S) != 0:
                f.append(f"{c} {F}: siparis_v2_girdi alan adlarini reddeder {sorted(al)}")
    for x in (A.get("kupa") or {}).get("kisisel_alanlar") or []:
        if not K["kupa_soru"].match(x):
            f.append(f"kupa kisisellestirme alani okunmuyor: {x!r}")
    for x in (A.get("yd") or {}).get("Format") or []:
        if x not in K["yd_format"]:
            f.append(f"yd Format SKU cozucusunde yok: {x!r}")
    return f


SONUC = []


def kur_kapilari(K):
    """varyasyon_adlari_kur.py kapilari (inceleme E ORTA 5): sahte 78 ilanlik ENVANTER (musteri verisi yok) ile bilinen PASS + FAIL."""
    import varyasyon_adlari_kur as VK
    td = Path(tempfile.mkdtemp())
    SUT = list(VK.SUTUN)
    def yaz(satir, ad="ENVANTER.csv", ozet=None):
        d = td / str(len(list(td.iterdir()))); d.mkdir()
        with open(d / ad, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=SUT); w.writeheader(); w.writerows(satir)
        oz = ozet if ozet is not None else dict(tam=True, satir=len(satir), ilan=len({r["listing_id"] for r in satir}))
        (d / "OZET.json").write_text(json.dumps(oz), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return VK.main([str(d / ad), str(d / "OZET.json"), "test", str(d / "v.json")]), d / "v.json"
    tam = []
    for c, lid in K["ciftler"].items():
        b1, b2 = sorted(c.split("_"))
        tam.append(dict(aile="poster", listing_id=lid, Format="Personalized Print", Color="Midnight Blue", Size="8×10″ (20×25cm)",
                        ozellik_ham="Format[514]=Personalized Print ; Primary color[200]=Midnight Blue ; Size[513]=8×10″ (20×25cm)",
                        kisisel_alanlar=" | ".join((*KO.isim_alanlari(b1, b2), "Your message")), urun_acik="True"))
    rc, v = yaz(tam)
    t("K kur bilinen PASS: 78 ilan, OZET tutarli -> veri yazilir", rc == 0 and v.exists())
    for ad, kw in (("yarim dosya adi", dict(ad="ENVANTER_YARIM.csv")), ("OZET tam degil", dict(ozet=dict(tam=False, satir=78, ilan=78))),
                   ("OZET satir CSV'den fazla (kesik dosya)", dict(ozet=dict(tam=True, satir=16380, ilan=78))), ("bos", dict())):
        rc, v = yaz([] if ad == "bos" else tam, **kw)
        t(f"K kur bilinen FAIL: {ad} -> cikis 1, veri yazilmaz", rc == 1 and not v.exists())
    rc, v = yaz(tam[1:])
    t("K kur bilinen FAIL: bir ilan eksik (77) -> cikis 1", rc == 1 and not v.exists())


def t(ad, kosul, ek=""):
    SONUC.append((ad, "PASS" if kosul else "FAIL", "" if kosul else ek))


def main():
    K = kabul_listeleri()
    veri = json.loads(VERI.read_text(encoding="utf-8"))
    f = farklar(veri, K)
    t("A gercek veri: Etsy'deki her secenek hattin gercek kodundan geciyor", not f, "; ".join(f)[:900])
    t("B kabul listeleri bos degil", all(K[k] for k in ("yml", "renk_eski", "olcu_eski", "olcu", "yd_format", "kart", "ciftler")))
    p = veri["aileler"]["poster"]
    uc = p["uclu"]
    print("BILGI poster uclu: siparis_v2 %d, eski yol %d, toplam %d; cift %d" % (sum(v2_olmali(F, C) for F, C, _ in uc), sum(not v2_olmali(F, C) for F, C, _ in uc),
                                                                              len(uc), len(p["cift_alanlar"])))
    for a in ("kupa", "yd"):
        if a not in veri["aileler"]:
            print(f"BILGI {a}: veride aktif ilan yok, DENETLENMEDI")
    def bozuk(ad, fn, beklenen, Kfn=None):
        v = copy.deepcopy(veri); fn(v["aileler"]["poster"]); K2 = copy.deepcopy(K) if Kfn else K
        if Kfn:
            Kfn(K2)
        ff = farklar(v, K2)
        t(f"C bilinen FAIL: {ad}", len(ff) > len(f) and any(beklenen in x for x in ff), "; ".join(ff)[:300])
    hic = lambda p: None
    bozuk("uclu Personalized Gold MB", lambda p: p["uclu"].append(["Personalized Gold", "Midnight Blue", "8×10″ (20×25cm)"]), "yml kapisi reddeder")
    bozuk("uclu personalized digital (kucuk harf)", lambda p: p["uclu"].append(["personalized digital", "Midnight Blue", "8×10″ (20×25cm)"]), "yml kapisi")
    bozuk("uclu Neon Pink", lambda p: p["uclu"].append(["Personalized Print", "Neon Pink", "8×10″ (20×25cm)"]), "eski yol secenegi yok")
    bozuk("uclu MB 30x40", lambda p: p["uclu"].append(["Personalized Print", "Midnight Blue", "30×40″ (76×102cm)"]), "olcu tablosunda yok")
    bozuk("ozellik adi Material", lambda p: p["ozellik_adlari"].append("Material"), "ozellik adi")
    bozuk("bos Format listesi", lambda p: p.__setitem__("Format", []), "Format bos")
    bozuk("bos cift_alanlar", lambda p: p.__setitem__("cift_alanlar", {}), "cift veride yok")
    bozuk("LEO_LEO Name under Leo", lambda p: p["cift_alanlar"].__setitem__("LEO_LEO", ["Name under Leo", "Your message"]), "LEO_LEO")
    bozuk("CANCER_LEO Left / Right", lambda p: p["cift_alanlar"].__setitem__("CANCER_LEO", ["Left name", "Right name", "Your message"]), "CANCER_LEO")
    bozuk("ARIES_LEO Name on the left", lambda p: p["cift_alanlar"].__setitem__("ARIES_LEO", ["Name on the left", "Name under Leo", "Your message"]), "ARIES_LEO")
    for ad, eski, yeni, beklenen in YML_MUTASYON:                     # yml METNI bozulur, bash yeniden kosar (O4 D3)
        n = K["yml"].count(eski)
        if n != 1:
            t(f"C bilinen FAIL: yml {ad}", False, f"mutasyon metni yml'de {n} kez (tam 1 olmali)")
            continue
        bozuk(f"yml {ad}", hic, beklenen, lambda K2, e=eski, y=yeni: K2.__setitem__("yml", K2["yml"].replace(e, y)))
    bozuk("hat: siparis-giris olcu 5x7 yok", hic, "eski yol secenegi yok", lambda K2: K2["olcu_eski"].discard("5x7"))
    bozuk("kart: Etsy formati kartta yok", hic, "kartta yok", lambda K2: K2.__setitem__("kart", K2["kart"][1:]))
    v = copy.deepcopy(veri); v["aileler"].setdefault("kupa", {}).setdefault("kisisel_alanlar", []).append("Gift note")
    t("D bilinen FAIL kupa alani", any("kupa" in x for x in farklar(v, K)))
    ok_mb, tt_mb = kapi(K["yml"], "Personalized Print", "MIDNIGHT_BLUE", "8x10")
    ok_x, _ = kapi(K["yml"], "Personalized Print", "NEON_PINK", "8x10")
    t("E bash kapisi bilinen PASS (Personalized Print MB -> kabul, baski) + bilinen FAIL (NEON_PINK -> ret)",
      ok_mb and tt_mb == "baski" and not ok_x, f"{ok_mb} {tt_mb} {ok_x}")
    t("G bash kosularinda ag cagrisi yok (sahte arac / socket)", not ag_cagrisi(), " ".join(ag_cagrisi())[:200])
    kur_kapilari(K)
    for ad, s, e in SONUC:
        print(s, ad, e)
    gec = sum(1 for _, s, _ in SONUC if s == "PASS")
    print(f"SONUC: {gec}/{len(SONUC)} PASS")
    return 0 if gec == len(SONUC) else 1


if __name__ == "__main__":
    sys.exit(main())
