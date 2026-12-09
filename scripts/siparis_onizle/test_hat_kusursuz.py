#!/usr/bin/env python3
"""Siparis hatti kusursuz testi (5 Ara 2026, Siparis-Hatti-Kusursuz; Serdar KARARLAR_20261205_9). AG YOK: socket kapali, bash kosularinda
curl / wget / gh / git / ssh / nc sahte (cagri = FAIL), alt surec python'unda socket kapali (test_ilan_hat_bagi._sahte_ortam sitecustomize).
Sahte veri: receipt 9000000001 (CLAUDE.md 900000000N), isimler TESTA / TESTB. Etsy / Drive / musteri verisi YOK. Is akisi metni
.github/workflows/siparis-yardimci.yml'den (PyYAML) okunur; adimlarin run betikleri GitHub varsayilan kabuguyla (bash -e) kosar.
  I  (R-84-1) siparis_v2_on_denetim isinin ilk adimi SIPARIS_IZI: receipt'li girdide iz = HMAC-SHA256(anahtar, receipt)[:16] (Girdi adimindaki
     eski hesapla AYNI deger), maske izden once, receipt acik basilmaz; olay dosyasi bozuk / jq yok / anahtar yok -> adim yine cikis 0 ve
     iz satiri (yok) basilir.
  D  (R-84-2) on denetim betigi (yml adimi): kotu dispatch girdisi -> cikis 1; is grafigi benzetimi (GitHub kurali: needs + if, if'te durum
     islevi yoksa success()): kotu girdide Drive sirli is (siparis_v2) BASLAMAZ, sir adimi kosmaz, rclone cagrisi 0.
  T  on denetim == siparis_v2 isinin O2 adimi + Girdi adiminin dispatch kurallari (karar tablosu; Girdi'de Drive / girdi betigine ulasmak = gecti).
  O  (R-O4-2) Girdi adiminda yalniz kendisinin yakalayabildigi ret kurallari: receipt rakam deseni, renk varsayilan (*) reddi, OKUMA bos,
     KISISEL bos (-s). Kanit = kendi hata satiri + Drive cagrisi olmamasi / copy cagrisi olmamasi. Mutasyon (kural silinir) -> kanit FAIL.
  W  (R-84-3) "Gizli V2 klasorune yaz" adimi: KUSUR dolu (sahte kusur kosusu) -> Drive'a yalniz JSON (TUM_RC 0 ya da 1); KUSUR bos -> goruntuler
     yazilir (bilinen PASS).
  S  (R-84-4) Drive okumasi FAIL (Girdi adimi, gercek betik) -> sonraki adimlar (Kaynak, Uret, Kapilar, yazim) KOSMAZ; yalniz if: always()
     temizlik adimi kosar ve Drive'a dokunmaz. Senaryo / kusur ile gercek siparis -> on denetim isi FAIL, siparis_v2 isi hic baslamaz.
  M  mutasyonlar (yml / betik metni bozulur, ilgili test FAIL vermeli).
Kullanim: python3 scripts/siparis_onizle/test_hat_kusursuz.py -> SONUC n/n PASS (cikis 1 = FAIL)"""
import hashlib
import hmac
import json
import os
import random
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok
KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "siparis_onizle"))
import yaml  # noqa: E402
import test_ilan_hat_bagi as T  # noqa: E402

YML = KOK / ".github" / "workflows" / "siparis-yardimci.yml"
METIN = YML.read_text(encoding="utf-8")
ON_IS = T.ON_IS
SAHTE_R = T.SAHTE_RECEIPT
SKV = "eyJpc2ltMSI6ICJSYW5kb20iLCAiaXNpbTIiOiAiUGVyc29uIiwgIm1lc2FqIjogIk9uZSBza3kgdG8gaG9sZCB1cyJ9"   # 5 Ara C: b64 {"isim1": "Random", "isim2": "Person", "mesaj": "One sky to hold us"}
ANAHTAR = "sahte-iz-anahtari-0123"
TD = Path(tempfile.mkdtemp(prefix="hatk_"))
SONUC = []


def t(ad, kosul, ek=""):
    SONUC.append((ad, bool(kosul), "" if kosul else str(ek)[:400]))


def wf(metin=METIN):
    return yaml.safe_load(metin)


def kabuk_e(st):
    """Adimin kabugu: shell yok -> bash -e (GitHub varsayilani); 'bash {0}' -> -e yok; baska -> hata (bilinmeyen kabuk)."""
    sh = st.get("shell")
    assert sh in (None, "bash {0}", "bash -e {0}"), f"bilinmeyen kabuk {sh!r}"
    return sh != "bash {0}"


def adim(metin, is_ad, bas):
    st = [x for x in wf(metin)["jobs"][is_ad]["steps"] if str(x.get("name", "")).startswith(bas)]
    assert len(st) == 1, f"{is_ad}: '{bas}' adimi {len(st)}"
    return st[0]


SAHTE = T._sahte_ortam()                                               # sahte ag araclari + sitecustomize (ag kapali)


def bin_dizini(ad, py=True, jq=True, rclone_betik=None):
    """Yalniz istenen araclar: python3 (testi kosan python), jq (gercek), sahte rclone (cagri kaydi), sahte ag araclari."""
    d = TD / ("bin_" + ad)
    if d.exists():
        shutil.rmtree(d)
    d.mkdir()
    for a in T.SAHTE_ARAC:
        os.symlink(SAHTE / a, d / a)
    if py:
        os.symlink(sys.executable, d / "python3")
    if jq and shutil.which("jq"):
        os.symlink(shutil.which("jq"), d / "jq")
    for a in ("sed", "grep", "sort", "tail", "head", "mkdir", "cp", "ls", "find", "date", "cat", "rm", "mv", "basename", "wc", "tr", "paste", "base64"):   # base64: 5 Ara H1 maske (runner coreutils)
        w = shutil.which(a)
        if w:
            os.symlink(w, d / a)
    if rclone_betik is not None:
        (d / "rclone").write_text(rclone_betik, encoding="utf-8"); (d / "rclone").chmod(0o755)
    return d


def bash(betik, env_, cwd=KOK, path=None, e=True):
    """e=False: adimin `shell: bash {0}` ayari (GitHub: -e yok); varsayilan GitHub kabugu bash -e."""
    f = TD / "adim.sh"
    f.write_text(betik, encoding="utf-8")
    env = dict(LANG="C.UTF-8", HOME=str(TD), PYTHONPATH=str(SAHTE), PATH=str(path) if path else f"{SAHTE}:/usr/bin:/bin")
    env.update(env_)
    r = subprocess.run(["/bin/bash", "--noprofile", "--norc"] + (["-e"] if e else []) + [str(f)], cwd=str(cwd), env=env, capture_output=True, text=True, timeout=120,
                       stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout + r.stderr


def olay(receipt, bozuk=False, sk=""):
    f = TD / "olay.json"
    i = {"receipt": receipt, **({"sahte_kisisel": sk} if sk else {})}   # 5 Ara H1: sahte_kisisel olay dosyasindan okunur (env'de yok)
    f.write_text("{bozuk" if bozuk else json.dumps({"inputs": i}), encoding="utf-8")
    return str(f)


def iz_bek(r, k=ANAHTAR):
    return hmac.new(k.encode(), r.encode(), hashlib.sha256).hexdigest()[:16] if k and r.isdigit() else "yok"


# ======================= I (R-84-1) =======================
def iz_testleri(metin=METIN, etiket=""):
    """Doner hata listesi (bos = PASS)."""
    h = []
    j = wf(metin)["jobs"]
    try:
        ilk = j[ON_IS]["steps"][0]
    except Exception as e:
        return [f"on denetim isi / ilk adim yok: {e}"]
    if "SIPARIS_IZI" not in str(ilk.get("name")) or "uses" in ilk:
        h.append("ilk adim SIPARIS_IZI degil")
    if j["siparis_v2"].get("needs") != ON_IS:
        h.append("siparis_v2 on denetime bagli degil (needs)")
    run = str(ilk.get("run", ""))
    env0 = {k: T.ifade_uygula(v, {}, {}, ANAHTAR) if "secrets." in v else v for k, v in (ilk.get("env") or {}).items()}
    py_only = bin_dizini("iz_py", jq=False)
    try:
        e_ = kabuk_e(ilk)
    except AssertionError as x:
        return [str(x)]
    for ad, r, boz, path, anahtar, bek in (("receipt + anahtar", SAHTE_R, False, None, ANAHTAR, iz_bek(SAHTE_R)),
                                          ("jq YOK (iz 'yok', adim dusmez)", SAHTE_R, False, py_only, ANAHTAR, "yok"),
                                          ("olay dosyasi bozuk (jq hata verir)", SAHTE_R, True, None, ANAHTAR, "yok"),
                                          ("anahtar bos", SAHTE_R, False, None, "", "yok"),
                                          ("receipt bos (sahte mod)", "", False, None, ANAHTAR, "yok"),
                                          ("receipt harfli", "90000a0001", False, None, ANAHTAR, "yok")):
        e = dict(env0, SIPARIS_IZ_ANAHTARI=anahtar, GITHUB_EVENT_PATH=olay(r, boz))
        c, out = bash(run, e, path=path, e=e_)
        iz = re.findall(r"::notice title=SIPARIS_IZI::(\S+)", out)
        if c != 0 or iz != [bek]:
            h.append(f"{ad}: cikis {c} iz {iz} (beklenen {bek}) {out[-160:]}")
        if r and not boz and path is None:                             # jq var: receipt okunur ve maskelenir
            sat = out.splitlines()
            mi = [i for i, s in enumerate(sat) if s == "::add-mask::" + r]
            ni = [i for i, s in enumerate(sat) if s.startswith("::notice title=SIPARIS_IZI::")]
            if not mi or not ni or mi[0] > ni[0] or out.replace("::add-mask::" + r, "").count(r):
                h.append(f"{ad}: maske izden once degil ya da receipt acik")
    gir = adim(metin, "siparis_v2", "Girdi (KISISEL.json)")                # Girdi adimindaki eski iz satiri ile ayni deger (kosu_sil sort -u: tek iz)
    sat = [x for x in gir["run"].splitlines() if "SIPARIS_IZI" in x]
    if len(sat) == 1:
        c, out = bash(f'RC_={SAHTE_R}\n' + sat[0] + "\n", dict(SIPARIS_IZ_ANAHTARI=ANAHTAR))
        if re.findall(r"::notice title=SIPARIS_IZI::(\S+)", out) != [iz_bek(SAHTE_R)]:
            h.append(f"Girdi adimi izi farkli: {out[-120:]}")
    else:
        h.append(f"Girdi adiminda iz satiri {len(sat)}")
    return h


def girdi_varsayilan(metin):
    y = wf(metin)
    return {k: str((v or {}).get("default", "")) for k, v in ((y.get(True) or y.get("on") or {}).get("workflow_dispatch") or {}).get("inputs", {}).items()}


def girdi_sablon(metin):
    """Girdi adimi run'i (yalniz yol tasimasi, test_ilan_hat_bagi.YOL_TASI) + adim env; yapi denetimi YOK (mutasyonlu metinde de kosar)."""
    st = adim(metin, "siparis_v2", T.ADIM)
    r = st["run"]
    for e, y_ in T.YOL_TASI:
        r = r.replace(e, y_)
    return r, st.get("env") or {}


# ======================= on denetim betigi (yml adimi) =======================
def on_env(g):
    return {"MOD": g.get("mod", ""), "RK": g.get("renk", ""), "FMT": g.get("format", ""), "CO": g.get("tani", ""), "ID_": g.get("isim_duzen", ""),
            "GH": g.get("hedef", ""), "SEN": g.get("senaryo", ""), "KUS": g.get("kusur", ""), "SK": g.get("sahte_kisisel", "")}   # betigin dogrudan kosusu (yml'de SK="$SK_" satir ici)


def on_kos(metin, g, betik_metni=None):
    """on denetim adimini yml'deki env eslemesi + run ile kosar. betik_metni: siparis_v2_on_denetim.py yerine (mutasyon) kopya."""
    st = adim(metin, ON_IS, "Girdi on denetimi")
    girdi = {**girdi_varsayilan(metin), **g}
    env = {k: T.ifade_uygula(v, girdi, {}) for k, v in (st.get("env") or {}).items()}
    run = st["run"]
    kok = KOK
    if betik_metni is not None:
        kok = TD / "kopya"
        (kok / "scripts" / "siparis_onizle").mkdir(parents=True, exist_ok=True)
        (kok / "data" / "pod").mkdir(parents=True, exist_ok=True)
        for f in ("sahte_senaryo.json", "sahte_kusur.json"):
            shutil.copy(KOK / "data" / "pod" / f, kok / "data" / "pod" / f)
        (kok / "scripts" / "siparis_onizle" / "siparis_v2_on_denetim.py").write_text(betik_metni, encoding="utf-8")
    env["GITHUB_EVENT_PATH"] = olay(g.get("receipt", ""), sk=g.get("sahte_kisisel", ""))
    return bash(run, env, cwd=kok, e=kabuk_e(st))


# ======================= Girdi adimi (O2 adimi + Girdi) dispatch karari =======================
def girdi_kos(metin, g, lsf="OKUMA_2/\nOKUMA_10/", kisisel="gecerli", py_dur=True):
    """siparis_v2 isinin O2 adimi + Girdi adimi (gercek bash). Sahte rclone her cagriyi kaydeder; lsf verilen klasorleri dondurur; copy
    kisisel='gecerli' (dispatch'e uyan sahte KISISEL.json) | 'bos' (bos dosya) | 'yok'. py_dur: girdi betiklerine ($O4_PY) ulasinca kaydedip
    cikis 1 (dispatch kurallari GECILDI kaniti). Doner (o2_cikis, girdi_cikis, cikti, rclone_cagrilari, py_cagrilari)."""
    rd = Path(tempfile.mkdtemp(dir=TD))
    (rd / "g").mkdir()
    log = rd / "rclone.log"; plog = rd / "py.log"
    rcl = ('#!/bin/sh\necho "$*" >> "' + str(log) + '"\ncase "$1" in\n  lsf) [ -n "$O4_LSF" ] && printf "%s\\n" "$O4_LSF"; exit 0;;\n'
           '  copy) case "$O4_KIS" in gecerli) cp "$O4_K" "$3/KISISEL.json";; bos) : > "$3/KISISEL.json";; esac; exit 0;;\nesac\nexit 0\n')
    b = bin_dizini("g" + rd.name, rclone_betik=rcl)
    pyw = rd / "pyw"
    pyw.write_text(f'#!/bin/sh\necho "$1" >> "{plog}"\n' + ('exit 1\n' if py_dur else f'exec "{sys.executable}" "$@"\n'), encoding="utf-8"); pyw.chmod(0o755)
    girdi = {**girdi_varsayilan(metin), **g}
    o2 = adim(metin, "siparis_v2", "O2 senaryo / kusur mod kapisi")
    e_o2 = {k: T.ifade_uygula(v, girdi, {}) for k, v in (o2.get("env") or {}).items()}
    ev = olay(g.get("receipt", ""), sk=g.get("sahte_kisisel", ""))
    c_o2, out_o2 = bash(o2["run"], dict(e_o2, GITHUB_EVENT_PATH=ev, GITHUB_ENV=str(rd / "env0")), path=f"{b}")
    sab, aenv = girdi_sablon(metin)
    adim_env = {k: T.ifade_uygula(v, girdi, {}, "") for k, v in aenv.items()}
    cift = (g.get("tani", "") or ":").split(":")[0]
    import csv
    CF = {r["cift"].strip().upper(): r["listing_id"].strip() for r in csv.DictReader(open(KOK / "data" / "pod" / "pod78_ids.csv", encoding="utf-8"))}
    renk_ad = " ".join(w.capitalize() for w in str(g.get("renk", "")).split("_"))
    olcu = (g.get("tani", "") or ":").split(":")[-1]
    al = T.hat_alanlari(cift) if cift in CF else ("Your message",)
    k = T._kisisel((g.get("format", ""), renk_ad, f"{olcu} in", cift, al), CF.get(cift, "1"))
    (rd / "K.json").write_text(json.dumps(k), encoding="utf-8")
    env = dict(adim_env, HALKA_DUZELT="1", GITHUB_EVENT_PATH=ev, GITHUB_ENV=str(rd / "env"), O4_TG=str(rd / "g"), O4_PY=str(pyw),
               O4_LSF=lsf, O4_KIS=kisisel, O4_K=str(rd / "K.json"))
    (rd / "env").write_text("")
    c_g, out_g = bash(T.ifade_uygula(sab, girdi, {"HALKA_DUZELT": "1", **adim_env}, ""), env, path=f"{b}")
    rc_ = log.read_text().splitlines() if log.exists() else []
    pc_ = plog.read_text().splitlines() if plog.exists() else []
    return c_o2, c_g, out_o2 + out_g, rc_, pc_


def girdi_gecti(metin, g):
    """Is akisinin dispatch karari: O2 adimi cikis 0 VE Girdi adimi Drive'a (rclone lsf) ya da girdi betigine ulasti."""
    c_o2, c_g, out, rc_, pc_ = girdi_kos(metin, g)
    return c_o2 == 0 and (any(x.startswith("lsf ") for x in rc_) or bool(pc_)), out


# ======================= is grafigi benzetimi (R-84-2 / R-84-4) =======================
def if_degerlendir(kosul, g):
    """Bu dosyadaki is / adim if bicimleri: inputs.mod == 'x' (||), O2 eki, o2_girdi_kapisi kalibi, env.KUSUR kalibi, always(). Bilinmeyen = hata."""
    k = str(kosul).strip()
    if k in ("always()", "${{ always() }}"):
        return "always"
    if k == T.O2_KAPI_IF:
        return bool(g.get("senaryo") or g.get("kusur")) and g.get("mod") not in ("siparis_v2", "pw_ornek", "sahte_ornek")
    if k == T.O2_KUSUR_IF:
        return bool(g.get("kusur")) and g.get("mod") == "sahte_ornek"
    modlar, ek = T.is_kosulu(k)
    return g.get("mod") in modlar and (not ek or (not g.get("senaryo") and not g.get("kusur")))


def is_benzet(metin, g, adim_sonucu):
    """GitHub kurali: is kosulu = if (durum islevi yoksa success() ile) + needs isleri basarili. Adim: hata sonrasi yalniz always() adimlari.
    adim_sonucu(is_ad, adim) -> True / False (kosulan adimin sonucu). Doner {is: dict(basladi, sonuc, kosan=[adim adlari])}."""
    y = wf(metin)
    out = {}
    kalan = dict(y["jobs"])
    while kalan:
        ilerle = False
        for ad, j in list(kalan.items()):
            ihtiyac = j.get("needs") or []
            ihtiyac = [ihtiyac] if isinstance(ihtiyac, str) else ihtiyac
            if any(n not in out for n in ihtiyac):
                continue
            ilerle = True
            del kalan[ad]
            kv = if_degerlendir(j["if"], g) if "if" in j else True
            if not kv or any(out[n]["sonuc"] is not True for n in ihtiyac):
                out[ad] = dict(basladi=False, sonuc=None, kosan=[]); continue
            ok, kosan = True, []
            for x in j["steps"]:
                ad_ = x.get("name") or x.get("uses") or "?"
                ko = if_degerlendir(x["if"], g) if "if" in x else True
                if ko is False or (not ok and ko != "always"):
                    continue
                kosan.append(ad_)
                if not adim_sonucu(ad, x):
                    ok = False
            out[ad] = dict(basladi=True, sonuc=ok, kosan=kosan)
        assert ilerle, "needs dongusu"
    return out


def sirli(x):
    return "secrets." in json.dumps(x)


def benzet_gercek(metin, g, drive_hata=False):
    """Benzetim: on denetim (iz + betik) ve siparis_v2 O2 + Girdi adimlari GERCEK kosar (sahte rclone); diger adimlar kosulmaz, sonucu
    True sayilir (yalniz sira / kosul kurali denetlenir). Doner (benzetim, rclone cagrilari, sir_acilan_isler)."""
    kayit = dict(rclone=[], sir=set())

    def sonuc(is_ad, x):
        if sirli(x):
            kayit["sir"].add(is_ad)
        n = str(x.get("name", ""))
        if is_ad == ON_IS and n.startswith("Girdi on denetimi"):
            return on_kos(metin, g)[0] == 0
        if is_ad == ON_IS and n.startswith("SIPARIS_IZI"):
            return True
        if is_ad == "siparis_v2" and n.startswith("Girdi (KISISEL.json)"):
            c_o2, c_g, out, rc_, pc_ = girdi_kos(metin, g, lsf="" if drive_hata else "OKUMA_10/", py_dur=False)
            kayit["rclone"] += rc_
            return c_g == 0
        if is_ad == "siparis_v2" and n.startswith("O2 senaryo / kusur mod kapisi"):
            c_o2, _, _, rc_, _ = girdi_kos(metin, g)
            return c_o2 == 0
        if "rclone" in str(x.get("run", "")):
            kayit["rclone"].append(f"[{is_ad}] {n}")
        return True
    return is_benzet(metin, g, sonuc), kayit


# ======================= W (R-84-3) =======================
def yazim_kos(metin, kusur, tum_rc, fmt="Personalized Print"):
    """'Gizli V2 klasorune yaz + dogrula' adimi; /tmp -> test klasoru. Doner (cikis, Drive'a yuklenen dosya adlari)."""
    st = adim(metin, "siparis_v2", "Gizli V2 klasorune yaz")
    kok = Path(tempfile.mkdtemp(dir=TD))
    run = st["run"].replace("/tmp/", str(kok) + "/tmp/")
    for d in ("is", "out", "g"):
        (kok / "tmp" / d).mkdir(parents=True)
    ad = "AstroLoveArt_Cancer_Leo_Midnight_Blue_11x14"
    for f in (f"is/{ad}.jpg", f"is/{ad}_Preview.jpg", "out/KESIT_1x1_x.jpg", "out/KONTROL_x.jpg"):
        (kok / "tmp" / f).write_bytes(b"\xff\xd8sahte")
    for f in ("is/KAPI.json", "is/SURE.json", "is/siparis.json", "out/KESIT_OZET.json", "out/HALKA_KAPI_baski.json"):
        (kok / "tmp" / f).write_text("{}")
    log = kok / "yukle.log"
    rcl = ('#!/bin/sh\nif [ "$1" = copy ]; then ls -1 "$2" >> "' + str(log) + '"; fi\nexit 0\n')
    b = bin_dizini("w" + kok.name, rclone_betik=rcl)
    env = dict(MOD="sahte_ornek", GITHUB_EVENT_PATH=olay(""), GITHUB_RUN_ID="1", RENK="MIDNIGHT_BLUE", OLCU="11x14", FMT=fmt, TUM_RC=str(tum_rc),
               KUSUR=kusur, HALKA_RC="00")
    c, out = bash(run, env, path=f"{b}")
    return c, (log.read_text().split() if log.exists() else []), out


def main():
    # ---- I ----
    h = iz_testleri()
    t("I (R-84-1) on denetim ilk adimi SIPARIS_IZI: receipt'li iz dogru, maske once; jq yok / olay bozuk / anahtar yok -> cikis 0 ve iz satiri",
      not h, h)
    # ---- D / T: on denetim karar tablosu ----
    temel = dict(mod="siparis_v2", receipt=SAHTE_R, renk="MIDNIGHT_BLUE", format="Personalized Print", tani="CANCER_LEO:8x10", isim_duzen="",
                 hedef="", senaryo="", kusur="", sahte_kisisel="")
    kotu = [("hedef dolu", dict(hedef="x")), ("receipt bos", dict(receipt="")), ("receipt harfli", dict(receipt="90000a0001")),
            ("receipt bosluklu", dict(receipt="9000000001 ")), ("tani kucuk", dict(tani="cancer_leo:8x10")), ("tani olcusuz", dict(tani="CANCER_LEO")),
            ("mod bilinmeyen", dict(mod="halka_ornek")), ("format bilinmeyen", dict(format="Personalized Gold")), ("renk NEON", dict(renk="NEON_PINK")),
            ("renk bos", dict(renk="")), ("PW dijital", dict(renk="PURE_WHITE", format="Personalized Digital")), ("isim_duzen X", dict(isim_duzen="X")),
            ("isim_duzen A Personalized", dict(isim_duzen="A")), ("siparis_v2 + kusur", dict(kusur="A2")), ("siparis_v2 + senaryo", dict(senaryo="C03")),
            ("pw_ornek receipt", dict(mod="pw_ornek", renk="PURE_WHITE")), ("pw_ornek MB", dict(mod="pw_ornek", receipt="")),
            ("sahte receipt", dict(mod="sahte_ornek")), ("sahte kusur PW", dict(mod="sahte_ornek", receipt="", kusur="A2", renk="PURE_WHITE")),
            ("sahte kusur katalog disi", dict(mod="sahte_ornek", receipt="", kusur="Z9")), ("sahte senaryo bicim", dict(mod="sahte_ornek", receipt="", senaryo="c04")),
            ("sahte F2 senaryosuz", dict(mod="sahte_ornek", receipt="", kusur="F2")),
            ("siparis_v2 + sahte_kisisel", dict(sahte_kisisel=SKV)), ("pw_ornek + sahte_kisisel", dict(mod="pw_ornek", receipt="", renk="PURE_WHITE", sahte_kisisel=SKV)),
            ("sahte + sahte_kisisel + receipt", dict(mod="sahte_ornek", sahte_kisisel=SKV)),
            ("sahte + sahte_kisisel + senaryo", dict(mod="sahte_ornek", receipt="", senaryo="C03", sahte_kisisel=SKV)),
            ("sahte + sahte_kisisel + kusur", dict(mod="sahte_ornek", receipt="", kusur="A2", sahte_kisisel=SKV)),
            ]
    iyi = [("siparis_v2 MB Personalized Print", {}), ("siparis_v2 MB No Names B", dict(format="Digital, No Names", isim_duzen="B")),
           ("siparis_v2 PW Print", dict(renk="PURE_WHITE", format="Print")), ("siparis_v2 MB Personalized Digital", dict(format="Personalized Digital")),
           ("pw_ornek PW", dict(mod="pw_ornek", receipt="", renk="PURE_WHITE")), ("sahte MB", dict(mod="sahte_ornek", receipt="")),
           ("sahte kusur A2", dict(mod="sahte_ornek", receipt="", kusur="A2")), ("sahte C06 + F2", dict(mod="sahte_ornek", receipt="", senaryo="C06", kusur="F2")),
           ("siparis_v2 LEO_LEO 11x14", dict(tani="LEO_LEO:11x14")), ("siparis_v2 A3", dict(tani="CANCER_LEO:A3")),
           ("sahte + sahte_kisisel MB", dict(mod="sahte_ornek", receipt="", sahte_kisisel=SKV)),
           ("sahte + sahte_kisisel PW Print", dict(mod="sahte_ornek", receipt="", renk="PURE_WHITE", format="Personalized Print", sahte_kisisel=SKV)),
           ("sahte + sahte_kisisel No Names (L2: yok sayilir)", dict(mod="sahte_ornek", receipt="", format="Digital, No Names", sahte_kisisel=SKV))]
    for ad, d in kotu:
        c, out = on_kos(METIN, {**temel, **d})
        t(f"D on denetim bilinen KOTU: {ad} -> cikis 1, ::error, receipt acik yok", c == 1 and "::error::" in out
          and out.replace("::add-mask::" + SAHTE_R, "").count(SAHTE_R) == 0, out[-200:])
    for ad, d in iyi:
        c, out = on_kos(METIN, {**temel, **d})
        t(f"D on denetim bilinen PASS: {ad} -> cikis 0", c == 0, out[-200:])
    r_ = subprocess.run([sys.executable, str(KOK / "scripts" / "siparis_onizle" / "siparis_v2_on_denetim.py")], cwd=str(KOK), capture_output=True, text=True,
                        env=dict(PATH="/usr/bin:/bin", PYTHONPATH=str(SAHTE), **on_env(temel)), timeout=60)
    t("D on denetim betigi: RC_ tanimsiz (yml adimi atlanmis) -> cikis 1 (fail-closed)", r_.returncode == 1 and "RC_ tanimsiz" in r_.stdout, r_.stdout[-200:])
    import siparis_v2_on_denetim as OD
    t("D on denetim format listeleri kesit_olcum ile ayni (BASKI / DIJITAL) ve siparis_v2_girdi ayni renk_format_izinli'yi kullanir (inceleme DUSUK 5)",
      OD.BASKI == T.KO.BASKI_FORMATLAR and OD.DIJITAL == T.KO.DIJITAL_FORMATLAR and T.G.renk_format_izinli is OD.renk_format_izinli,
      f"{OD.BASKI} {T.KO.BASKI_FORMATLAR} {OD.DIJITAL} {T.KO.DIJITAL_FORMATLAR}")
    # T: tutarlilik (on denetim karari == O2 + Girdi adimlarinin dispatch karari); tek boyut + sabit tohumlu ornek
    uzay = dict(mod=["siparis_v2", "pw_ornek", "sahte_ornek", "kosu_sil"], receipt=["", SAHTE_R, "90000a0001"],
                renk=["MIDNIGHT_BLUE", "PURE_WHITE", "NEON_PINK"], format=list(T.KO.FORMATLAR) + ["Personalized Gold"],
                tani=["CANCER_LEO:8x10", "LEO_LEO:11x14", "cancer_leo:8x10", "CANCER_LEO"], isim_duzen=["", "A", "X"], hedef=["", "x"],
                senaryo=["", "C03", "ZZ9", "C06"], kusur=["", "A2", "Z9", "F2"], sahte_kisisel=["", SKV])
    durumlar = [dict(temel)] + [{**temel, k: v} for k, vs in uzay.items() for v in vs]
    rng = random.Random(20261205)
    durumlar += [{k: rng.choice(vs) for k, vs in uzay.items()} for _ in range(160)]
    for x in list(durumlar):                                          # sahte modlarda gecerli tabanlar (kabul tarafi da ornekli olsun)
        if x["mod"] in ("pw_ornek", "sahte_ornek"):
            durumlar.append({**x, "receipt": "", "hedef": "", "tani": "CANCER_LEO:8x10", "isim_duzen": ""})
    tut, ayr = 0, []
    for x in durumlar:
        a = on_kos(METIN, x)[0] == 0
        b_, _ = girdi_gecti(METIN, x)
        if a == b_:
            tut += 1
        else:
            ayr.append((a, b_, {k: v for k, v in x.items() if v != temel.get(k)}))
    kabul_say = sum(1 for x in durumlar if on_kos(METIN, x)[0] == 0)
    t(f"T on denetim karari == is akisi O2 + Girdi dispatch karari ({tut}/{len(durumlar)} durum; kabul {kabul_say})", not ayr and kabul_say >= 10, ayr[:4])
    # ---- O (R-O4-2) ----
    def o_kanit(metin):
        r = {}
        c1, c2, out, rc_, _ = girdi_kos(metin, {**temel, "receipt": "90000a0001"})
        r["receipt rakam deseni"] = c2 != 0 and "::error::receipt (yalniz rakam)" in out and not rc_
        c1, c2, out, rc_, _ = girdi_kos(metin, {**temel, "renk": "NEON_PINK"})
        r["renk varsayilan (*) reddi"] = c2 != 0 and "::error::renk MIDNIGHT_BLUE | PURE_WHITE" in out and not rc_
        c1, c2, out, rc_, _ = girdi_kos(metin, temel, lsf="")
        r["OKUMA bos"] = c2 != 0 and "::error::siparisin OKUMA klasoru yok" in out and [x.split()[0] for x in rc_] == ["lsf"]
        c1, c2, out, rc_, pc_ = girdi_kos(metin, temel, kisisel="bos")
        r["KISISEL bos (-s)"] = c2 != 0 and "::error::KISISEL.json yok" in out and not pc_
        c1, c2, out, rc_, pc_ = girdi_kos(metin, temel, kisisel="yok")
        r["KISISEL kopyalanmadi (-s)"] = c2 != 0 and "::error::KISISEL.json yok" in out and not pc_
        c1, c2, out, rc_, pc_ = girdi_kos(metin, temel, py_dur=False)
        r["bilinen PASS: gecerli girdi -> Girdi cikis 0, lsf + copy, girdi betigi"] = c2 == 0 and [x.split()[0] for x in rc_] == ["lsf", "copy"] and bool(pc_)
        return r
    ok_ = o_kanit(METIN)
    for ad, v in ok_.items():
        t(f"O (R-O4-2) Girdi adimi kendi kurali: {ad}", v)
    O_MUT = (("receipt rakam deseni", 'siparis_v2) [[ "$RC_" =~ ^[0-9]+$ ]] || { echo "::error::receipt (yalniz rakam)"; exit 1; };;', "siparis_v2) ;;"),
             ("renk varsayilan (*) reddi", '            *) echo "::error::renk MIDNIGHT_BLUE | PURE_WHITE"; exit 1;;\n', ""),
             ("OKUMA bos", '            [ -n "$OK_" ] || { echo "::error::siparisin OKUMA klasoru yok"; exit 1; }\n', ""),
             ("KISISEL bos (-s)", '          [ -s /tmp/g/KISISEL.json ] || { echo "::error::KISISEL.json yok"; exit 1; }\n', ""))
    for ad, e, y_ in O_MUT:
        n = METIN.count(e)
        km = o_kanit(METIN.replace(e, y_)) if n == 1 else {}
        t(f"M (R-O4-2) mutasyon: Girdi adiminda '{ad}' kurali silinince kanit FAIL", n == 1 and km.get(ad) is False, f"desen {n} kez, {km}")
    # ---- W (R-84-3) ----
    for kus, trc, bek_c, jpg_bek, ad in (("A2", 0, 0, False, "KUSUR A2, kapilar PASS (yakalanmamis kusur)"), ("A2", 1, 1, False, "KUSUR A2, kapi FAIL"),
                                         ("", 0, 0, True, "KUSUR yok, PASS (bilinen PASS: goruntuler yazilir)"),
                                         ("", 1, 1, True, "KUSUR yok, FAIL (mavi kontrol goruntusu yazilir)")):
        c, dosya, out = yazim_kos(METIN, kus, trc)
        jpg = [x for x in dosya if not x.endswith(".json")]
        t(f"W (R-84-3) yazim adimi: {ad} -> cikis {bek_c}, Drive'a goruntu {'VAR' if jpg_bek else 'YOK'}" + ("" if jpg_bek else ", adlar KUSUR_YAZILMAYAN.json"),
          c == bek_c and bool(dosya) and bool(jpg) == jpg_bek and "KESIT_OZET.json" in dosya and ("KUSUR_YAZILMAYAN.json" in dosya) == (not jpg_bek),
          f"cikis {c} {dosya} {out[-200:]}")
    e = """            find /tmp/yuk -type f ! -name '*.json' -delete; echo "KUSUR kosusu: yalniz olcum JSON'lari yazilir (goruntu adlari KUSUR_YAZILMAYAN.json)"; fi\n"""
    n = METIN.count(e)
    c, dosya, _ = yazim_kos(METIN.replace(e, "            fi\n"), "A2", 0) if n == 1 else (None, [], "")
    t("M (R-84-3) mutasyon: KUSUR temizlik satiri silinince kusurlu goruntu Drive'a gider (test FAIL verir)", n == 1 and any(not x.endswith(".json") for x in dosya),
      f"desen {n} kez {dosya}")
    # ---- S (R-84-2 / R-84-4) ----
    sb, kay = benzet_gercek(METIN, temel, drive_hata=True)
    v2 = sb["siparis_v2"]
    sonra = v2["kosan"][v2["kosan"].index("Girdi (KISISEL.json) + maske") + 1:] if "Girdi (KISISEL.json) + maske" in v2["kosan"] else ["?"]
    temiz = [x for x in wf()["jobs"]["siparis_v2"]["steps"] if str(x.get("if", "")) in ("always()", "${{ always() }}")]
    t("S (R-84-4) Drive okumasi FAIL (OKUMA yok) -> Girdi adimi FAIL, sonraki adimlardan yalniz if: always() temizlik kosar, temizlik Drive'a dokunmaz",
      v2["basladi"] and v2["sonuc"] is False and len(temiz) == 1 and sonra == [temiz[0].get("name") or temiz[0].get("uses") or "?"]
      and "rclone " not in str(temiz[0].get("run")) and "gdrive" not in str(temiz[0].get("run")), f"{v2} {sonra}")
    t("S (R-84-4) siparis_v2 adimlarinda continue-on-error yok; always() yalniz temizlikte", all("continue-on-error" not in x for x in wf()["jobs"]["siparis_v2"]["steps"])
      and "continue-on-error" not in wf()["jobs"]["siparis_v2"] and len(temiz) == 1)
    for ad, d in (("gercek siparis + kusur", dict(kusur="A2")), ("gercek siparis + senaryo", dict(senaryo="C03")), ("receipt harfli", dict(receipt="90000a0001")),
                  ("PW dijital", dict(renk="PURE_WHITE", format="Personalized Digital")), ("hedef dolu", dict(hedef="x")),
                  ("gercek siparis + sahte_kisisel", dict(sahte_kisisel=SKV))):
        sb, kay = benzet_gercek(METIN, {**temel, **d})
        drive_sir = sorted(a for a in kay["sir"] if a != ON_IS)
        t(f"S (R-84-2) kotu girdi ({ad}) -> on denetim isi FAIL, siparis_v2 BASLAMAZ, Drive sirli adim kosmaz, rclone cagrisi 0",
          sb[ON_IS]["basladi"] and sb[ON_IS]["sonuc"] is False and not sb["siparis_v2"]["basladi"] and not drive_sir and not kay["rclone"]
          and sb[ON_IS]["kosan"][0].startswith("SIPARIS_IZI"), f"{sb[ON_IS]} {sb['siparis_v2']} {drive_sir} {kay['rclone']}")
    sb, kay = benzet_gercek(METIN, temel)
    t("S bilinen PASS: gecerli girdi -> on denetim PASS, siparis_v2 baslar, Girdi Drive'i okur", sb[ON_IS]["sonuc"] is True and sb["siparis_v2"]["basladi"]
      and any(x.startswith("lsf ") for x in kay["rclone"]), f"{sb[ON_IS]} {kay['rclone'][:3]}")
    # ---- M: yml / betik mutasyonlari (R-84-1 / R-84-2) ----
    m_needs = METIN.replace("    needs: siparis_v2_on_denetim ", "    # needs yok ", 1)
    sb, kay = benzet_gercek(m_needs, {**temel, "kusur": "A2"})
    t("M (R-84-2) needs silinince kotu girdide siparis_v2 baslar (S testi FAIL verir)", m_needs != METIN and sb["siparis_v2"]["basladi"])
    sh_e = "        shell: bash {0}                                                 # -e YOK (R-84-1): olay okuma hatasinda da iz satiri basilir (\"yok\")\n"
    t("M (R-84-1) iz adiminin shell: bash {0} satiri silinince (bash -e, olay bozuk) I testi FAIL verir", METIN.count(sh_e) == 1
      and iz_testleri(METIN.replace(sh_e, "", 1)) != [])
    iz_e = "        env: {SIPARIS_IZ_ANAHTARI: \"${{ secrets.SIPARIS_IZ_ANAHTARI }}\"}\n        run: |\n"
    m_iz = METIN.replace(iz_e, iz_e + "          set -euo pipefail\n", 1)
    t("M (R-84-1) iz adiminin basina set -e eklenince I testi FAIL verir", METIN.count(iz_e) == 1 and iz_testleri(m_iz) != [], f"desen {METIN.count(iz_e)} kez")
    od = (KOK / "scripts" / "siparis_onizle" / "siparis_v2_on_denetim.py").read_text(encoding="utf-8")
    for ad, e, y_, g in (("receipt deseni gevsetildi", 'RECEIPT_RE = re.compile(r"[0-9]+")', 'RECEIPT_RE = re.compile(r"[0-9a-z]+")', dict(receipt="90000a0001")),
                         ("PW dijital kurali yok", '    return renk == "MIDNIGHT_BLUE" or (renk == "PURE_WHITE" and fmt in BASKI)', '    return renk in RENKLER',
                          dict(renk="PURE_WHITE", format="Personalized Digital")),
                         ("hedef kurali yok", "    if gh:\n", "    if False:\n", dict(hedef="x")),
                         ("O2 gercek siparis kurali yok", '        if mod != "sahte_ornek" or rc:', '        if False:', dict(kusur="A2")),
                         ("sahte_kisisel kurali yok", '        if mod != "sahte_ornek" or rc or sen or kus:', '        if False:',
                          dict(sahte_kisisel=SKV))):
        n = od.count(e)
        c, _ = on_kos(METIN, {**temel, **g}, betik_metni=od.replace(e, y_)) if n == 1 else (1, "")
        t(f"M on denetim betigi mutasyonu: {ad} -> kotu girdi kabul edilir (D testi FAIL verir)", n == 1 and c == 0, f"desen {n} kez cikis {c}")
    c, _ = on_kos(METIN, {**temel, "format": "Personalized Digital"}, betik_metni=od.replace('DIJITAL = ("Digital File", "Digital, No Names", "Personalized Digital", "Digital, Your Names")',
                                                                                         'DIJITAL = ("Digital File", "Digital, No Names", "Digital, Your Names")'))
    t("M on denetim betigi mutasyonu: Personalized Digital reddedilir (yanlis ret; T / D bilinen PASS FAIL verir)", c == 1
      and od.count('DIJITAL = ("Digital File", "Digital, No Names", "Personalized Digital", "Digital, Your Names")') == 1)   # desen yoksa FAIL (es deger mutasyon olmaz)
    sk_e = ('            [ "${MOD:-}" = "sahte_ornek" ] && [ -z "$RC_" ] && [ -z "${SEN:-}${KUS:-}" ] || '
            '{ echo "::error::sahte_kisisel yalniz mod=sahte_ornek; receipt / senaryo / kusur bos"; exit 1; }\n')
    gec_n, out_n = girdi_gecti(METIN, {**temel, "sahte_kisisel": SKV})
    gec_m, _ = girdi_gecti(METIN.replace(sk_e, ""), {**temel, "sahte_kisisel": SKV}) if METIN.count(sk_e) == 1 else (False, "")
    t("C (Siparis-Test-Kosusu) Girdi adimi: gercek siparis + sahte_kisisel -> Drive / girdi betigine ULASMADAN ret; kural silinince ulasir (mutasyon)",
      METIN.count(sk_e) == 1 and not gec_n and "::error::sahte_kisisel" in out_n and gec_m, f"desen {METIN.count(sk_e)} kez, normal {gec_n}, mutasyon {gec_m}")
    # H1 (Merkez 5 Ara): sahte_kisisel adim env'inde YOK (env log basliginda acik basilir); olay dosyasindan okunur ve deger / alanlar maskelenir
    y_ = wf()
    env_sk = [f"{j_}/{x.get('name')}" for j_, jb in y_["jobs"].items() for x in jb.get("steps", []) if "sahte_kisisel" in json.dumps(x.get("env") or {})]
    env_sk += [j_ for j_, jb in y_["jobs"].items() if "sahte_kisisel" in json.dumps(jb.get("env") or {})]
    t("H1 sahte_kisisel hicbir is / adim env'inde degil", not env_sk, str(env_sk))
    c_, out_m = on_kos(METIN, {**temel, "mod": "sahte_ornek", "receipt": "", "sahte_kisisel": SKV})
    satir = out_m.splitlines()
    ilk = next((n for n, x in enumerate(satir) if not x.startswith("::add-mask::")), len(satir))
    mk = {x[len("::add-mask::"):] for x in satir[:ilk]}
    t("H1 on denetim: SK ham deger + isimler + mesaj (ve BUYUK) maske satirlari ILK sirada, deger acik basilmaz",
      c_ == 0 and {SKV, "Random", "RANDOM", "Person", "PERSON", "One sky to hold us"} <= mk
      and not any(v in x for x in satir[ilk:] for v in ("Random", "Person", "One sky", SKV)), out_m[-300:])
    c1, c2, out_g, _, _ = girdi_kos(METIN, {**temel, "mod": "sahte_ornek", "receipt": "", "sahte_kisisel": SKV})
    gm = {x[len("::add-mask::"):] for x in out_g.splitlines() if x.startswith("::add-mask::")}
    t("H1 Girdi adimi: SK ham deger + isimler + mesaj maskeli", {SKV, "Random", "PERSON", "One sky to hold us"} <= gm, str(sorted(gm))[:300])
    m_h1 = METIN.replace('[ -z "$SK_" ] || echo "::add-mask::$SK_"', ':', 1)
    c_, out_x = on_kos(m_h1, {**temel, "mod": "sahte_ornek", "receipt": "", "sahte_kisisel": SKV})
    t("H1 mutasyon: on denetimde ham deger maskesi silinince test FAIL verir", SKV not in {x[len("::add-mask::"):] for x in out_x.splitlines()
      if x.startswith("::add-mask::")}, out_x[-200:])
    c_o2, c_g, out_s, rc_s, pc_s = girdi_kos(METIN, {**temel, "mod": "sahte_ornek", "receipt": "", "sahte_kisisel": SKV}, py_dur=False)
    t("C bilinen PASS: sahte_ornek + sahte_kisisel -> Girdi adimi gecer, Drive OKUMASI YOK (lsf / copy cagrisi 0), girdi betigi kosar",
      c_o2 == 0 and c_g == 0 and not rc_s and bool(pc_s), f"o2 {c_o2} girdi {c_g} rclone {rc_s} py {pc_s} {out_s[-300:]}")
    t("G bash kosularinda ag cagrisi yok (sahte arac / socket)", not T.ag_cagrisi(), " ".join(T.ag_cagrisi())[:200])
    for ad, ok, ek in SONUC:
        print(("PASS " if ok else "FAIL ") + ad + ("" if ok else f"  [{ek}]"))
    gec = sum(1 for _, ok, _ in SONUC if ok)
    print(f"SONUC: {gec}/{len(SONUC)} PASS")
    shutil.rmtree(TD, ignore_errors=True)
    return 0 if gec == len(SONUC) else 1


if __name__ == "__main__":
    sys.exit(main())
