#!/usr/bin/env python3
"""Ilan-hat bagi testi (4 Ara 2026, Siparis-Hatti-Tamamlama E; KARARLAR_20261204_171). AG YOK (socket kapali; dosya okuma).
Kaynak: data/pod/etsy_varyasyon_adlari.json (envanter-oku mod=hat salt okuma kosusu 47238527815; varyasyon_adlari_kur.py) + kart metni
(scripts/kart_standart/kartlar.py C1_SATIR). Musteri verisi yok.
YONTEM (inceleme E YUKSEK 1-2 sonrasi, ISLEVSEL): Etsy'deki her (Format, Color, Size) uclusu ve her ciftin alan adlari icin sahte siparis
okumasi (KISISEL.json bicimi) kurulur ve GERCEK hat kodundan gecirilir:
  siparis_v2 (KARAR, Serdar 4 Ara Secenek A: MIDNIGHT_BLUE her format, PURE_WHITE yalniz baski): siparis-yardimci.yml siparis_v2 isinin
  "Girdi (KISISEL.json) + maske" adimi BASH ile TAMAMEN kosulur (O4 D1-D2, RAPOR_HAT_TAMAMLAMA §4 YUKSEK 1-2; O4 inceleme 1. tur):
  run betigi PyYAML ile okunur; GitHub'in varsayilan kabugu `bash -e` ile, adimin env eslemesiyle (FMT, RK, MOD, CO, ID_, GH) kosar.
  Betikte tek degisiklik yol tasimasi: /tmp/g -> kosuya ozel klasor, /tmp/vo/bin/python -> testi kosan python (YOL_TASI).
  Drive okumasi sahte rclone ile: yalniz beklenen yolda (gdrive:ASTROLOVE/SIPARIS/<sahte receipt>[/OKUMA_1/]) sahte KISISEL.json verir.
  Kabul = cikis 0 (siparis_v2_girdi.py dahil, gercek betik); ciktilar betigin GITHUB_ENV'e yazdiklari (TESLIM_TUR, FMT, RENK, CIFT, OLCU,
  ISIM_DUZEN). Karar tablosu (V2_KARAR + BASKI, Serdar 4 Ara) yalniz beklenen deger; bash sonucuyla ve kesit_olcum siniflamasiyla
  karsilastirilir (metin ayristirma karar icin kullanilmaz). Her cift (78) hattin CO kapisindan ve kendi alan adlariyla kosar.
  Bash kosusunda ag YOK: curl / wget / gh / git / ssh / nc sahte (cagri = FAIL), alt surec python'unda socket kapali (sitecustomize).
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
import shutil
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
ADIM = "Girdi (KISISEL.json) + maske"                                  # siparis_v2 isinin girdi adimi (format + renk + girdi kapisi)
YOL_TASI = (("/tmp/vo/bin/python", '"$O4_PY"'), ("/tmp/g", '"$O4_TG"'))   # betikte TEK degisiklik: sabit yollar kosuya ozel yola
SAHTE_RECEIPT = "9000000001"                                           # CLAUDE.md test receipt bicimi (900000000N)
SAHTE_ARAC = ("curl", "wget", "gh", "git", "ssh", "nc")                # cagri = ag denemesi (FAIL)
CIKTI = ("TESLIM_TUR", "FMT", "RENK", "CIFT", "OLCU", "ISIM_DUZEN")    # betigin GITHUB_ENV'e yazdigi, testin denetledigi ciktilar
_TD = Path(tempfile.mkdtemp())
_BETIK = {}
_KAPI = {}


def yml_kapi_betigi(metin):
    """siparis-yardimci.yml metni -> ADIM run betigi (yalniz YOL_TASI uygulanmis). Bicim bozuksa AssertionError."""
    y = yaml.safe_load(metin)
    is_ = y["jobs"]["siparis_v2"]
    assert "inputs.mod == 'siparis_v2'" in str(is_.get("if", "")), f"is kosulu siparis_v2'yi kapsamiyor: {is_.get('if')!r}"
    adim = [x for x in is_["steps"] if x.get("name") == ADIM]
    assert len(adim) == 1, f"adim {ADIM!r} sayisi {len(adim)} (tam 1 olmali)"
    adim = adim[0]
    for k in ("shell", "if", "continue-on-error"):                    # is kosulu (if) yukarida denetlendi
        assert k not in adim and (k == "if" or k not in is_), f"adim / is {k!r} ayari var (test GitHub varsayilani bash -e, kosulsuz, hata = dur ile kosar)"
    assert not is_.get("defaults") and not y.get("defaults"), "defaults (kabuk) ayari var"
    env = adim.get("env") or {}
    for k, v in (("FMT", "${{ inputs.format }}"), ("RK", "${{ inputs.renk }}"), ("MOD", "${{ inputs.mod }}"), ("CO", "${{ inputs.tani }}"),
                 ("ID_", "${{ inputs.isim_duzen }}"), ("GH", "${{ inputs.hedef }}"), ("SIPARIS_IZ_ANAHTARI", "${{ secrets.SIPARIS_IZ_ANAHTARI }}")):
        assert env.get(k) == v, f"adim env {k} = {env.get(k)!r} (beklenen {v!r})"
    assert set(env) == {"FMT", "RK", "MOD", "CO", "ID_", "GH", "SIPARIS_IZ_ANAHTARI"}, f"adim env anahtarlari {sorted(env)}"
    r = adim["run"]
    for d in ('case "$FMT" in', 'case "${RK:-}" in', "TESLIM_TUR=", "RENK=", "CIFT=", "OLCU=", "scripts/siparis_onizle/siparis_v2_girdi.py /tmp/g/KISISEL.json"):
        assert r.count(d) == 1, f"{d!r} betikte {r.count(d)} kez (tam 1 olmali)"
    for e, y_ in YOL_TASI:
        r = r.replace(e, y_)
    assert "/tmp/" not in r, "betikte tasinmamis /tmp yolu var (YOL_TASI guncellenmeli)"
    return r if r.endswith("\n") else r + "\n"


def _sahte_ortam():
    """Sahte ag araclari + sahte rclone + sitecustomize; is parcaciklari baslamadan TEK kez kurulur (kapi_hazirla)."""
    d = _TD / "sahte"
    if not (d / "rclone").exists():
        d.mkdir(exist_ok=True)
        for a in SAHTE_ARAC:
            (d / a).write_text(f'#!/bin/sh\necho "{a}" >> "{_TD}/ag_cagri"\nexit 97\n', encoding="utf-8")
            (d / a).chmod(0o755)
        (d / "sitecustomize.py").write_text(
            "import socket\n"
            "def _y(*a, **k):\n"
            f"    open({str(_TD / 'ag_cagri')!r}, 'a').write('python_socket\\n')\n"
            "    raise OSError('ag yok (test)')\n"
            "socket.socket.connect = _y\nsocket.create_connection = _y\n", encoding="utf-8")
        # rclone lsf --dirs-only: her klasor "AD/" satiri (rclone belgesi); copy SRC DST --include KISISEL.json: DST/KISISEL.json.
        # Yalniz beklenen yolda calisir; baska her cagri cikis 3 (betik "OKUMA klasoru yok" / "KISISEL.json yok" ile durur).
        (d / "rclone").write_text(
            '#!/bin/sh\n'
            'case "$1" in\n'
            '  lsf) [ "$2" = "gdrive:ASTROLOVE/SIPARIS/$O4_RECEIPT" ] && [ "$3" = "--dirs-only" ] || exit 3; echo "OKUMA_1/";;\n'
            '  copy) [ "$2" = "gdrive:ASTROLOVE/SIPARIS/$O4_RECEIPT/OKUMA_1/" ] && [ "$3" = "$O4_TG" ] && [ "$5" = "KISISEL.json" ] || exit 3\n'
            '        cp "$O4_KISISEL" "$3/KISISEL.json";;\n'
            f'  *) echo rclone_baska >> "{_TD}/ag_cagri"; exit 97;;\n'
            'esac\n', encoding="utf-8")
        (d / "rclone").chmod(0o755)
    return d


def ag_cagrisi():
    f = _TD / "ag_cagri"
    return f.read_text(encoding="utf-8").split() if f.exists() else []


def _kisisel(ist, lid):
    """Sahte siparis okumasi (KISISEL.json bicimi; siparis_kisisel.py formatted_name): isimler TESTA / TESTB, No Names'te bos."""
    F, C, S, cift, alanlar = ist[:5]
    dolu = F != NONAME
    sol = KO.isim_alanlari(*sorted(cift.split("_")))[0]
    var = [dict(ad=a, deger=(("Test message one" if a == "Your message" else ("TESTA" if a == sol else "TESTB")) if dolu else "")) for a in alanlar]
    var += [dict(ad="Color", deger=C), dict(ad="Size", deger=S), dict(ad="Format", deger=F)]
    return {"receipt_id": int(SAHTE_RECEIPT), "kalemler": [{"listing_id": int(lid), "sku": "SAHTE", "varyasyon": var}]}


def _bash(betik_yolu, ist, lid):
    """ist = (Format, Color, Size, cift, alanlar, mod, receipt_verili, isim_duzen) -> (kabul, GITHUB_ENV ciktilari)."""
    F, C, S, cift, alanlar, mod, rcp, id_ = ist
    rd = Path(tempfile.mkdtemp(dir=_TD))
    (rd / "K.json").write_text(json.dumps(_kisisel(ist, lid)), encoding="utf-8")
    (rd / "olay.json").write_text(json.dumps({"inputs": {"receipt": SAHTE_RECEIPT if rcp else ""}}), encoding="utf-8")
    (rd / "env").write_text("", encoding="utf-8")
    d = _TD / "sahte"
    env = dict(PATH=f"{d}:{os.environ.get('PATH', '/usr/bin:/bin')}", PYTHONPATH=str(d), HOME=str(rd), LANG="C.UTF-8",
               GH="", CO=f"{cift}:{KO.olcu_oku(S)}", FMT=F, ID_=id_, RK=renk_kodu(C), MOD=mod, SIPARIS_IZ_ANAHTARI="",
               GITHUB_EVENT_PATH=str(rd / "olay.json"), GITHUB_ENV=str(rd / "env"),
               O4_TG=str(rd / "g"), O4_PY=sys.executable, O4_RECEIPT=SAHTE_RECEIPT, O4_KISISEL=str(rd / "K.json"))
    r = subprocess.run(["bash", "--noprofile", "--norc", "-e", str(betik_yolu)], env=env, cwd=str(KOK), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=120)
    ge = dict(x.split("=", 1) for x in (rd / "env").read_text(encoding="utf-8").splitlines() if "=" in x)
    shutil.rmtree(rd, ignore_errors=True)
    return (r.returncode == 0, ge if r.returncode == 0 else {})


def kapi_hazirla(metin, istekler, ciftler):
    """istekler: {ist} -> _KAPI[(metin, ist)] = (kabul, ciktilar) (bash; paralel, onbellekli)."""
    if metin not in _BETIK:
        _BETIK[metin] = _TD / f"betik{len(_BETIK)}.sh"
        _BETIK[metin].write_text(yml_kapi_betigi(metin), encoding="utf-8")
    _sahte_ortam()
    yeni = sorted({x for x in istekler if (metin, x) not in _KAPI})
    with ThreadPoolExecutor(max_workers=8) as ex:
        for x, r in zip(yeni, ex.map(lambda x: _bash(_BETIK[metin], x, ciftler.get(x[3], "1")), yeni)):
            _KAPI[(metin, x)] = r


def kapi(metin, ist, ciftler):
    if (metin, ist) not in _KAPI:
        kapi_hazirla(metin, {ist}, ciftler)
    return _KAPI[(metin, ist)]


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
    ("adim env FMT eslemesi", 'FMT: "${{ inputs.format }}"', 'FMT: "${{ inputs.renk }}"', "yml kapi betigi okunamadi"),
    # O4 inceleme 1. tur (N1b, N4, N11, N3, N2b, N6, N5, N8, N9): kesimden sonraki satirlar ve ciktilar
    ("case sonrasi dijitalde RK=PURE_WHITE", '          echo "ISIM_DUZEN=${ID_:-}"',
     '          if [ "$TT" = dijital ]; then RK=PURE_WHITE; fi\n          echo "ISIM_DUZEN=${ID_:-}"', "yml kapisi reddeder"),
    ("RENK ciktisi sabit", 'echo "RENK=$RK"', 'echo "RENK=PURE_WHITE"', "yml cikti RENK"),
    ("CO deseni kisa burc adi", '[[ "$CO" =~ ^[A-Z]+_[A-Z]+:[0-9A]+x?[0-9]*$ ]] || { echo "::error::tani',
     '[[ "$CO" =~ ^[A-Z]{1,8}_[A-Z]{1,8}:[0-9A]+x?[0-9]*$ ]] || { echo "::error::tani', "SAGITTARIUS"),
    ("girdi sonrasi MB dijital ret", '          echo "ISIM_DUZEN=${ID_:-}"',
     '          if [ "$RK" = MIDNIGHT_BLUE ] && [ "$TT" = dijital ]; then exit 1; fi\n          echo "ISIM_DUZEN=${ID_:-}"', "yml kapisi reddeder"),
    ("FMT ezme Personalized Print -> Print", '          echo "ISIM_DUZEN=${ID_:-}"',
     '          if [ "$FMT" = "Personalized Print" ]; then FMT=Print; fi\n          echo "ISIM_DUZEN=${ID_:-}"', "yml cikti FMT"),
    ("siparis_v2_girdi arguman sirasi RK <-> FMT", '"$RK" "$FMT" /tmp/g/istek.json', '"$FMT" "$RK" /tmp/g/istek.json', "yml kapisi reddeder"),
    ("adima continue-on-error", '      - name: Girdi (KISISEL.json) + maske\n', '      - name: Girdi (KISISEL.json) + maske\n        continue-on-error: true\n',
     "yml kapi betigi okunamadi"),
    ("isim_duzen A / B kisiti yok", '[ "$FMT" = "Digital, No Names" ] || { echo "::error::isim_duzen A / B yalniz Digital, No Names"; exit 1; }', 'true',
     "isim_duzen A, Personalized Print"),
    ("pw_ornek PURE_WHITE sarti yok", '[ "${RK:-}" = "PURE_WHITE" ] || { echo "::error::pw_ornek yalniz PURE_WHITE"; exit 1; }', 'true', "pw_ornek MB"),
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


def v2_olmali(F, C):
    """KARAR (Serdar 4 Ara Secenek A): beklenen deger; yml'nin ne yaptigi bash kosusundan (kapi) okunur."""
    r = V2_KARAR.get(renk_kodu(C))
    return r == "hepsi" or (r == "baski" and F in BASKI)


def tt_karar(F):
    return "baski" if F in BASKI else "dijital"


def tt_kod(F):
    """kesit_olcum (uretim / kesit kodu) siniflamasi; bash TESLIM_TUR ile ayni olmali."""
    return "baski" if F in KO.BASKI_FORMATLAR else ("dijital" if F in KO.DIJITAL_FORMATLAR else None)


def hat_alanlari(cift):
    """Hattin okudugu alan adlari (kesit_olcum.isim_alanlari + "Your message")."""
    return tuple(sorted((*KO.isim_alanlari(*sorted(cift.split("_"))), "Your message")))


def ist_kur(F, C, S, cift, alanlar, mod="siparis_v2", rcp=True, id_=""):
    return (F, C, S, cift, tuple(sorted(alanlar)), mod, rcp, id_)


def kapi_farki(metin, ist, ciftler, beklenen_kabul):
    """bash kapisi (kabul, GITHUB_ENV ciktilari) karar tablosuyla ayni mi; fark metni ya da None."""
    F, C, S, cift = ist[:4]
    ok, ge = kapi(metin, ist, ciftler)
    o = KO.olcu_oku(S)
    if beklenen_kabul and not ok:
        return f"siparis_v2 yml kapisi reddeder: {(F, C, o, cift)!r}"
    if ok and not beklenen_kabul:
        return f"siparis_v2 yml kapisi karar disi kabul eder: {(F, C, o, cift, ist[5], ist[7])!r}"
    if ok:
        tt = ge.get("TESLIM_TUR")
        if tt != tt_karar(F):
            return f"yml TESLIM_TUR {tt!r} != karar {tt_karar(F)!r}: {(F, C, o)!r}"
        if tt != tt_kod(F):
            return f"yml TESLIM_TUR {tt!r} != kesit_olcum {tt_kod(F)!r}: {(F, C, o)!r}"
        bek = dict(FMT=F, RENK=renk_kodu(C), CIFT=cift, OLCU=o, ISIM_DUZEN=ist[7])
        for k in CIKTI[1:]:
            if ge.get(k) != bek[k]:
                return f"yml cikti {k} {ge.get(k)!r} != {bek[k]!r}: {(F, C, o, cift)!r}"
    return None


HIZLI_CIFT = ("CANCER_LEO", "LEO_LEO", "SAGITTARIUS")                 # hizli mod cift alt kumesi (ref, ayni burclu, en uzun burc adi)


def farklar(veri, K, hizli=False):
    """hizli=True (yalniz yml mutasyonlari): uclu her (Format, Color) icin bir olcu + ref formatin tum olculeri, cift alt kumesi HIZLI_CIFT."""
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
    Y, CF = K["yml"], K["ciftler"]
    ca = p.get("cift_alanlar") or {}
    ref = "CANCER_LEO"
    ref_al = ca.get(ref) or hat_alanlari(ref)
    S8 = next((S for _, _, S in p.get("uclu") or [] if KO.olcu_oku(S) == "8x10"), "8×10″ (20×25cm)")
    bilinen = ef | set(KO.FORMATLAR)
    tablo = [(ist_kur(F, C, S8, ref, hat_alanlari(ref)), F in bilinen and v2_olmali(F, C))          # karar tablosu (veriden bagimsiz)
             for F in sorted(bilinen | {"Personalized Gold"})
             for C in sorted({c.replace("_", " ").title() for c in set(V2_KARAR) | K["renk_eski"] | {"NEON_PINK"}})]
    PP, MB, PW = "Personalized Print", "Midnight Blue", "Pure White"
    ek = [("isim_duzen A, Personalized Print", ist_kur(PP, MB, S8, ref, ref_al, id_="A"), False),
          ("isim_duzen X, No Names", ist_kur(NONAME, MB, S8, ref, ref_al, id_="X"), False),
          ("isim_duzen A, No Names", ist_kur(NONAME, MB, S8, ref, ref_al, id_="A"), True),
          ("isim_duzen B, No Names", ist_kur(NONAME, MB, S8, ref, ref_al, id_="B"), True),
          ("pw_ornek MB", ist_kur(PP, MB, S8, ref, ref_al, mod="pw_ornek", rcp=False), False),
          ("pw_ornek PW Personalized Print", ist_kur(PP, PW, S8, ref, ref_al, mod="pw_ornek", rcp=False), True),
          ("pw_ornek receipt verili", ist_kur(PP, PW, S8, ref, ref_al, mod="pw_ornek"), False),
          ("siparis_v2 receipt yok", ist_kur(PP, MB, S8, ref, ref_al, rcp=False), False),
          ("bilinmeyen mod", ist_kur(PP, MB, S8, ref, ref_al, mod="halka_ornek"), False)]
    uclu = p.get("uclu") or []
    if hizli:
        g = {}
        for F, C, S in uclu:
            if (F, C) not in g or (F, renk_kodu(C)) == ("Personalized Print", "MIDNIGHT_BLUE"):
                g.setdefault((F, C), []).append((F, C, S))
        uclu = [x for v in g.values() for x in v]
    uc = [(ist_kur(F, C, S, ref, ref_al), v2_olmali(F, C)) for F, C, S in uclu]
    ornek = {}
    for F, C, S in p.get("uclu") or []:
        if renk_kodu(C) == "MIDNIGHT_BLUE":
            ornek.setdefault(F, (F, C, S))
    cf = [(c, ist_kur(F, C, S, c, al)) for c, al in sorted(ca.items()) if c in CF and (not hizli or any(h in c for h in HIZLI_CIFT))
          for F, C, S in ornek.values()]
    kapi_hazirla(Y, {x for x, _ in tablo + uc} | {x for _, x, _ in ek} | {x for _, x in cf}, CF)
    for x, bk in tablo:
        d = kapi_farki(Y, x, CF, bk)
        if d:
            f.append("karar tablosu: " + d)
    for ad, x, bk in ek:
        d = kapi_farki(Y, x, CF, bk)
        if d:
            f.append(f"mod / isim_duzen kapisi ({ad}): " + d)
    for c in sorted(set(CF) - set(ca)):
        f.append(f"cift veride yok: {c}")
    for (x, bk), (F, C, S) in zip(uc, uclu):
        d = kapi_farki(Y, x, CF, bk)
        if d:
            f.append(d)
        if bk and KO.olcu_oku(S) not in K["olcu"]:
            f.append(f"siparis_v2 olcu tablosunda yok: {(F, C, S)!r}")
        if not bk and (renk_kodu(C) not in K["renk_eski"] or KO.olcu_oku(S) not in K["olcu_eski"]):
            f.append(f"eski yol secenegi yok: {(F, C, S)!r}")
    for c in sorted(set(ca) - set(CF)):
        f.append(f"cift ilan listesinde yok: {c}")
    for c, x in cf:                                                    # her cift: hattin CO kapisi + kendi alan adlari (gercek betik)
        d = kapi_farki(Y, x, CF, True)
        if d:
            f.append(f"{c} {x[0]}: alan adlari {list(x[4])}: {d}")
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
    def bozuk(ad, fn, beklenen, Kfn=None, hizli=False):
        v = copy.deepcopy(veri); fn(v["aileler"]["poster"]); K2 = copy.deepcopy(K) if Kfn else K
        if Kfn:
            Kfn(K2)
        ff = farklar(v, K2, hizli=hizli)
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
        bozuk(f"yml {ad}", hic, beklenen, lambda K2, e=eski, y=yeni: K2.__setitem__("yml", K2["yml"].replace(e, y)), hizli=True)
    bozuk("hat: siparis-giris olcu 5x7 yok", hic, "eski yol secenegi yok", lambda K2: K2["olcu_eski"].discard("5x7"))
    bozuk("kart: Etsy formati kartta yok", hic, "kartta yok", lambda K2: K2.__setitem__("kart", K2["kart"][1:]))
    v = copy.deepcopy(veri); v["aileler"].setdefault("kupa", {}).setdefault("kisisel_alanlar", []).append("Gift note")
    t("D bilinen FAIL kupa alani", any("kupa" in x for x in farklar(v, K)))
    S8 = "8×10″ (20×25cm)"
    ok_mb, ge = kapi(K["yml"], ist_kur("Personalized Print", "Midnight Blue", S8, "CANCER_LEO", hat_alanlari("CANCER_LEO")), K["ciftler"])
    ok_x, _ = kapi(K["yml"], ist_kur("Personalized Print", "Neon Pink", S8, "CANCER_LEO", hat_alanlari("CANCER_LEO")), K["ciftler"])
    t("E bash kapisi bilinen PASS (Personalized Print MB -> kabul, baski, RENK MIDNIGHT_BLUE) + bilinen FAIL (Neon Pink -> ret)",
      ok_mb and ge.get("TESLIM_TUR") == "baski" and ge.get("RENK") == "MIDNIGHT_BLUE" and not ok_x, f"{ok_mb} {ge} {ok_x}")
    t("G bash kosularinda ag cagrisi yok (sahte arac / socket)", not ag_cagrisi(), " ".join(ag_cagrisi())[:200])
    d = _sahte_ortam()                                                 # G bilinen FAIL: sahte arac ve socket cagrisi yakalanir
    env = dict(PATH=f"{d}:{os.environ.get('PATH', '/usr/bin:/bin')}", PYTHONPATH=str(d))
    subprocess.run(["bash", "-c", "curl -s http://ornek.invalid || true; python3 -c 'import socket; socket.create_connection((\"ornek.invalid\", 80))' || true"],
                   env=env, capture_output=True, timeout=60)
    t("G bilinen FAIL: sahte curl + alt surec socket cagrisi kaydedilir", ag_cagrisi() == ["curl", "python_socket"], " ".join(ag_cagrisi()))
    kur_kapilari(K)
    for ad, s, e in SONUC:
        print(s, ad, e)
    gec = sum(1 for _, s, _ in SONUC if s == "PASS")
    print(f"SONUC: {gec}/{len(SONUC)} PASS")
    return 0 if gec == len(SONUC) else 1


if __name__ == "__main__":
    sys.exit(main())
