#!/usr/bin/env python3
"""siparis_v2 PURE_WHITE yolu testi (4 Ara 2026, Secenek A). Ag KAPALI (socket + alt surecler), sahte veri (TESTA / TESTB, sahte receipt
900000001), gercek goruntu YOK. Gercek kod kosar; her kapi bilinen PASS + bilinen FAIL ile:
  1) pw_duzenle.py: onayli PW ciktisi -> siparis_v2 duzeni; kapi_db_pw / olcu / L / K FAIL, eksik dosya, cift / olcu / renk uyusmazligi.
  2) pw_ornek_girdi.py -> siparis_v2_girdi.py (PURE_WHITE, 16x24, ilan ARIES_TAURUS) PASS; bilinmeyen cift FAIL.
  3) kesit_olcum: renk_secim yoksa teslim BULUNMAZ (eski sessiz MIDNIGHT_BLUE varsayimi yok); PURE_WHITE kok adi Pure_White.
  4) beyaz zemin: kesit_olcum.kirmizi_tara (baski) temiz PASS / kenarda parlak kirmizi FAIL (pw_ornek_fail.py ile); motor halka
     olcusu (d2b414ee olcu.halka_olc, KAPI g esigi 0.10) beyaz zeminde temiz PASS / halkali FAIL.
  5) siparis-yardimci.yml siparis_v2 GERCEK adim metinleri (yaml'dan), sahte arac (rclone, motor python) ile: Girdi (renk, pw_ornek,
     SIPARIS_IZI denetimden once), Kapilar (PW: kapi_db_pw + pw_duzenle, halka_kapi BILGI; MB: degismedi, halka_kapi --kaynak karar verir),
     Yazim (pw_ornek TEMP/TEST_PW_ORNEK_<kosu>, siparis V2_<kosu>; pw_ornek_fail FAIL -> kosu FAIL).
Adim metninde yalniz MUTLAK yollar (/tmp/..., /home/claude/blender/venv/bin/python) test dizinine cevrilir; mantik satirlari degismez."""
import json
import re
import os
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml
from PIL import Image


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
B = Path(__file__).resolve().parent
KOK = B.parents[1]
sys.path.insert(0, str(B))
import kesit_olcum as KO  # noqa: E402
import pw_ornek_fail as PF  # noqa: E402

HATA = []
AGSIZ = ("import socket\ndef _ag(*a, **k):\n    raise AssertionError('gercek ag acilmaya calisildi')\n"
         "socket.socket.connect = _ag; socket.create_connection = _ag\n")
AGSIZ_PY = AGSIZ + r'''import runpy, sys
a = sys.argv[1:]
if a[:1] == ["-c"]:
    sys.argv = ["-c"] + a[2:]; exec(compile(a[1], "<-c>", "exec"), {"__name__": "__main__"})
elif a[:1] == ["-"]:
    sys.argv = ["-"]; exec(compile(sys.stdin.read(), "<stdin>", "exec"), {"__name__": "__main__"})
else:
    sys.argv = a; sys.path.insert(0, __import__("os").path.dirname(a[0])); runpy.run_path(a[0], run_name="__main__")
'''


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def py(betik, *arg):
    kod = AGSIZ + "import runpy, sys\nsys.argv = %r\nsys.path.insert(0, %r)\nrunpy.run_path(%r, run_name='__main__')\n" % (
        [str(betik), *map(str, arg)], str(B), str(betik))
    return subprocess.run([sys.executable, "-I", "-c", kod], capture_output=True, text=True, timeout=300)


# ---------- 1) pw_duzenle ----------
KOKAD = "AstroLoveArt_Aries_Taurus_Pure_White"


def dbpw(d, olcu="16x24", cift="ARIES_TAURUS", kapi=None, eksik=()):
    """onayli db_pw_uret + kapi_db_pw cikti duzeni (kucuk sahte dosyalar)."""
    (d / "PURE_WHITE").mkdir(parents=True, exist_ok=True)
    for ad in (f"{KOKAD}_{olcu}.jpg", f"{KOKAD}.jpg", f"{KOKAD}_2000.jpg"):
        if ad not in eksik:
            Image.new("RGB", (8, 12), (250, 250, 250)).save(d / "PURE_WHITE" / ad)
    s = dict(cift=cift, isim1="TESTA", isim2="TESTB", tagline="Test message one", katman="k.png", siparis_olcu=olcu,
             renk={"MIDNIGHT_BLUE": {"teslim": {}}, "PURE_WHITE": {"teslim": {"olcu": olcu}, "sonra": 0.4}}, plaka={}, amp=None, sure_sn=1)
    (d / "siparis.json").write_text(json.dumps(s))
    g = dict(PASS=True, dosya=f"AstroLoveArt_Aries_Taurus_{olcu}.jpg", olcu=olcu, bayt=123)
    k = kapi if kapi is not None else {"PURE_WHITE": {olcu: {"b": {"PASS": True}, "c": {"PASS": True}, "d": {"PASS": True}, "e": {"PASS": True},
                                                            "g": g, "h": {"PASS": True}, "i": {"PASS": True}, "PASS": True},
                                                      "L": {"PASS": True}, "K": {"PASS": True}, "N": {"kontrast_orani": 2.0}, "PASS": True}, "PASS": True}
    if k == "BOZUK":
        (d / "KAPI_DBPW.json").write_text("")
    elif k != "YOK":
        (d / "KAPI_DBPW.json").write_text(json.dumps(k))


def duzen(**kw):
    with tempfile.TemporaryDirectory() as t:
        d = Path(t); src, hed = d / "isr", d / "is"; dbpw(src, **{a: v for a, v in kw.items() if a in ("olcu", "cift", "kapi", "eksik")})
        r = py(B / "pw_duzenle.py", src, hed, kw.get("hcift", "ARIES_TAURUS"), kw.get("holcu", "16x24"), kw.get("hrenk", "PURE_WHITE"))
        kp = json.loads((hed / "KAPI.json").read_text()) if (hed / "KAPI.json").exists() else None
        sp = json.loads((hed / "siparis.json").read_text()) if (hed / "siparis.json").exists() else None
        return r.returncode, kp, sp, sorted(p.name for p in hed.iterdir()) if hed.exists() else [], r.stdout + r.stderr


rc, kp, sp, ls, out = duzen()
kontrol("pw_duzenle bilinen PASS: cikis 0, KAPI PASS, g.bayt/olcu korunur, siparis.json renk_secim PURE_WHITE / olcu / isim_duzen bos, 3 dosya",
        rc == 0 and kp and kp["PASS"] is True and kp["g"]["olcu"] == "16x24" and kp["g"]["bayt"] == 123 and "N" not in kp
        and sp and sp["renk_secim"] == "PURE_WHITE" and sp["olcu"] == "16x24" and sp["isim_duzen"] == "" and sp["cift"] == "ARIES_TAURUS"
        and {f"{KOKAD}_16x24.jpg", f"{KOKAD}.jpg", f"{KOKAD}_2000.jpg", "KAPI_DBPW_N.json"} <= set(ls), f"{rc} {kp} {ls} {out[-300:]}")


def kp_degis(yol, deger):
    k = {"PURE_WHITE": {"16x24": {"b": {"PASS": True}, "g": {"PASS": True, "olcu": "16x24", "bayt": 1}, "PASS": True},
                        "L": {"PASS": True}, "K": {"PASS": True}, "PASS": True}, "PASS": True}
    o = k
    for a in yol[:-1]:
        o = o[a]
    o[yol[-1]] = deger
    return k


for ad, kw in (("kapi_db_pw olcu FAIL (g)", dict(kapi=kp_degis(["PURE_WHITE", "16x24", "g"], {"PASS": False, "olcu": "16x24", "bayt": 1}))),
               ("olcu PASS false", dict(kapi=kp_degis(["PURE_WHITE", "16x24", "PASS"], False))),
               ("L leke FAIL", dict(kapi=kp_degis(["PURE_WHITE", "L"], {"PASS": False}))),
               ("K kesik uc FAIL", dict(kapi=kp_degis(["PURE_WHITE", "K"], {"PASS": False}))),
               ("renk PASS false", dict(kapi=kp_degis(["PURE_WHITE", "PASS"], False))),
               ("ust PASS false", dict(kapi=kp_degis(["PASS"], False))),
               ("L yok", dict(kapi={"PURE_WHITE": {"16x24": {"b": {"PASS": True}, "PASS": True}, "K": {"PASS": True}, "PASS": True}, "PASS": True})),
               ("KAPI_DBPW.json yok", dict(kapi="YOK")), ("KAPI_DBPW.json bozuk / bos", dict(kapi="BOZUK")),
               ("baska olcu sonucu (24x36)", dict(kapi=kp_degis(["PURE_WHITE", "24x36"], {"PASS": True}) | {})),
               ("teslim dosyasi yok", dict(eksik=(f"{KOKAD}_16x24.jpg",))), ("_2000 yok", dict(eksik=(f"{KOKAD}_2000.jpg",))),
               ("olcu uyusmuyor (dispatch 24x36)", dict(holcu="24x36")), ("cift uyusmuyor", dict(hcift="ARIES_VIRGO")),
               ("renk DEEP_BLACK", dict(hrenk="DEEP_BLACK"))):
    if ad == "baska olcu sonucu (24x36)":
        k = kp_degis(["PASS"], True); k["PURE_WHITE"]["24x36"] = k["PURE_WHITE"].pop("16x24"); kw = dict(kapi=k)
    rc, kp, sp, ls, out = duzen(**kw)
    kontrol(f"pw_duzenle bilinen FAIL: {ad} -> cikis 1, KAPI PASS false", rc == 1 and kp is not None and kp["PASS"] is False, f"{rc} {kp}")

# ---------- 2) pw_ornek_girdi -> siparis_v2_girdi ----------
with tempfile.TemporaryDirectory() as t:
    d = Path(t)
    r = py(B / "pw_ornek_girdi.py", "ARIES_TAURUS", "16x24", "PURE_WHITE", "Print", d / "K.json")
    k = json.loads((d / "K.json").read_text()) if (d / "K.json").exists() else {}
    kal = (k.get("kalemler") or [{}])[0]; v = {x["ad"]: x["deger"] for x in kal.get("varyasyon", [])}
    kontrol("pw_ornek_girdi: sahte KISISEL (receipt yok, ilan ARIES_TAURUS 4570140539, TESTA / TESTB, Pure White, 16x24)",
            r.returncode == 0 and k.get("receipt_id") is None and kal.get("listing_id") == 4570140539
            and v.get("Name under Aries") == "TESTA" and v.get("Name under Taurus") == "TESTB" and v.get("Color") == "Pure White"
            and KO.olcu_oku(v.get("Size", "")) == "16x24" and v.get("Format") == "Print", f"{r.returncode} {k}")
    r = py(B / "siparis_v2_girdi.py", d / "K.json", "ARIES_TAURUS", "16x24", "PURE_WHITE", "Print", d / "istek.json")
    ist = json.loads((d / "istek.json").read_text()) if (d / "istek.json").exists() else {}
    kontrol("pw_ornek_girdi -> siparis_v2_girdi PURE_WHITE PASS (gercek girdi kapisi)", r.returncode == 0 and ist.get("renk") == "PURE_WHITE"
            and ist.get("isim1") == "TESTA" and ist.get("isim2") == "TESTB", f"{r.returncode} {r.stdout[-300:]}")
    r = py(B / "siparis_v2_girdi.py", d / "K.json", "ARIES_TAURUS", "16x24", "MIDNIGHT_BLUE", "Print", d / "istek2.json")
    kontrol("ayni sahte girdi MIDNIGHT_BLUE ile -> FAIL (renk Etsy ile ayni olmali)", r.returncode == 1 and not (d / "istek2.json").exists())
    r = py(B / "pw_ornek_girdi.py", "ARIES_ZZZ", "16x24", "PURE_WHITE", "Print", d / "K3.json")
    kontrol("pw_ornek_girdi: bilinmeyen cift -> cikis 1, dosya yok", r.returncode == 1 and not (d / "K3.json").exists())

# ---------- 3) kesit_olcum renk_secim ----------
with tempfile.TemporaryDirectory() as t:
    d = Path(t); ur, out = d / "is", d / "out"; ur.mkdir()
    var = [dict(ad="Name under Aries", deger="TESTA"), dict(ad="Name under Taurus", deger="TESTB"), dict(ad="Your message", deger="Test message one"),
           dict(ad="Color", deger="Pure White"), dict(ad="Size", deger="16x24 in"), dict(ad="Format", deger="Print")]
    (d / "K.json").write_text(json.dumps({"receipt_id": None, "kalemler": [{"varyasyon": var}]}))
    for ad, rs, bek_kok in (("renk_secim YOK", None, "AstroLoveArt_Aries_Taurus_RENK_YOK"), ("renk_secim PURE_WHITE", "PURE_WHITE", KOKAD)):
        s = dict(cift="ARIES_TAURUS", isim1="TESTA", isim2="TESTB", tagline="Test message one", olcu="16x24", **({"renk_secim": rs} if rs else {}))
        (ur / "siparis.json").write_text(json.dumps(s))
        r = py(B / "kesit_olcum.py", ur, d / "K.json", out)
        oz = json.loads((out / "KESIT_OZET.json").read_text()) if (out / "KESIT_OZET.json").exists() else {}
        kontrol(f"kesit_olcum {ad}: kok {bek_kok}, teslim yok -> FAIL (cikis 1)" + (", girdi renk_ayni False" if not rs else ", girdi renk_ayni True"),
                r.returncode == 1 and oz.get("kok") == bek_kok and oz.get("teslim", {}).get("PASS") is False
                and oz.get("girdi", {}).get("renk_ayni") is bool(rs), f"{r.returncode} {oz.get('kok')} {oz.get('girdi')}")

# ---------- 4) beyaz zemin: kirmizi nokta + motor halka ----------
def beyaz(W, H, seed=5):
    """sahte PW zemini: 250 civari beyaz + hafif gren + altin yay (kirmizi DEGIL: R - G < 60)."""
    a = np.full((H, W, 3), 250.0, np.float32) + np.random.default_rng(seed).standard_normal((H, W, 3)).astype(np.float32) * 1.2
    yy, xx = np.mgrid[0:H, 0:W]; yay = np.abs(np.hypot(xx - W / 2, yy - H / 2) - W / 4) < 6; a[yay] = (205, 160, 70)
    return np.clip(np.round(a), 0, 255).astype(np.uint8)


A = beyaz(1500, 2100)
kontrol("kirmizi (beyaz zemin, baski): temiz PASS", KO.kirmizi_tara(Image.fromarray(A))["PASS"] is True)
kontrol("kirmizi (beyaz zemin, baski): kenarda 6x6 parlak kirmizi -> FAIL (bilinen FAIL)", KO.kirmizi_tara(Image.fromarray(PF.nokta_ekle(A)))["PASS"] is False)
with tempfile.TemporaryDirectory() as t:
    d = Path(t); y = d / "t.jpg"; Image.fromarray(A).save(y, quality=97, subsampling=0, dpi=(300, 300))
    r = py(B / "pw_ornek_fail.py", y, "5x7", d / "o")
    o = json.loads((d / "o" / "PW_KAPI_OLCUM.json").read_text()) if (d / "o" / "PW_KAPI_OLCUM.json").exists() else {}
    print("  olcum pw_ornek_fail (sahte beyaz 5x7):", json.dumps(o.get("halka_mavi_bilgi")))
    kontrol("pw_ornek_fail: kirmizi beklentisi tuttu (temiz PASS, nokta FAIL) -> cikis 0", r.returncode == 0 and o.get("kirmizi", {}).get("beklenti_tuttu") is True,
            f"{r.returncode} {r.stderr[-300:]}")
    cagri = []; asil = PF.jpeg; PF.jpeg = lambda a, q=97: (cagri.append(q), asil(a, q))[1]     # 2. tur DUSUK 5: kodlama gercekten uygulaniyor mu
    try:
        rc_ic = PF.main([str(y), "5x7", str(d / "o2")])
    finally:
        PF.jpeg = asil
    kontrol("pw_ornek_fail: nokta ornegi JPEG q97 ile yeniden kodlanip taraniyor (jpeg() 1 kez, q 97)", cagri == [97] and rc_ic == 0, f"{cagri} {rc_ic}")
    Image.fromarray(np.full((2100, 1500, 3), 250, np.uint8)).save(y, quality=97)   # kirmizi kapi bozuk olsaydi: nokta da PASS -> cikis 1 olmali
    o2 = PF.KO.kirmizi_tara(Image.fromarray(PF.nokta_ekle(np.asarray(Image.open(y).convert("RGB")))))
    kontrol("pw_ornek_fail sozlesmesi: nokta eklenmis duz beyaz da FAIL (beklenti_tuttu yalniz kapi calisirsa True)", o2["PASS"] is False)

# motor halka (KAPI g): d2b414ee olcu.halka_olc, git'ten (main gecmisinde yok; CI fetch eder)
with tempfile.TemporaryDirectory() as t:
    td = Path(t)
    subprocess.run(f"git -C {KOK} archive d2b414ee motor_gpt/olcu.py | tar -x -C {td}", shell=True, check=True)
    sys.path.insert(0, str(td / "motor_gpt")); import olcu as MO  # noqa: E402
    W, H = 1200, 1800; ideal = np.full((H, W, 3), 250.0, np.float32)
    bg = np.ones((H, W), bool); kutu = [(100, 100, 700, 700), (500, 1000, 1100, 1600)]
    import io
    b = io.BytesIO(); Image.fromarray(np.clip(np.round(ideal + np.random.default_rng(2).standard_normal(ideal.shape) * 1.2), 0, 255).astype(np.uint8)).save(b, "JPEG", quality=97, subsampling=0)
    dec = np.asarray(Image.open(b).convert("RGB"))
    hk0, _ = MO.halka_olc(dec, ideal, bg, kutu)
    yy, xx = np.mgrid[0:H, 0:W]; r_ = np.hypot(xx - W / 2, yy - H / 2)
    dec2 = np.clip(dec.astype(np.float32) - 3.0 * (0.5 + 0.5 * np.sin(2 * np.pi * r_ / 120))[..., None], 0, 255).astype(np.uint8)
    hk1, _ = MO.halka_olc(dec2, ideal, bg, kutu)
    print(f"  olcum motor halka (beyaz 250): temiz q97 {hk0}, halkali (genlik 3, periyot 120 px) {hk1}, esik {MO.ESIK_HALKA}")
    kontrol("motor halka (KAPI g) beyaz zeminde: temiz q97 PASS (<= 0.10), halkali FAIL (> 0.10); esik 0.10 degismedi",
            MO.ESIK_HALKA == 0.10 and MO.SIGMA_HALKA == 8 and hk0 is not None and hk0 <= MO.ESIK_HALKA and hk1 is not None and hk1 > MO.ESIK_HALKA, f"{hk0} {hk1}")

# ---------- 5) siparis-yardimci.yml siparis_v2 adimlari ----------
YARD = yaml.safe_load((KOK / ".github/workflows/siparis-yardimci.yml").read_text())
ISK = YARD["jobs"]["siparis_v2"]
kontrol("is kosulu: siparis_v2 VEYA pw_ornek VEYA sahte_ornek (4 Ara F)",
        ISK["if"].replace(" ", "") == "${{inputs.mod=='siparis_v2'||inputs.mod=='pw_ornek'||inputs.mod=='sahte_ornek'}}", ISK["if"])
GIR = (YARD.get("on") or YARD.get(True))["workflow_dispatch"]["inputs"]
# GitHub workflow_dispatch girdi siniri 10 -> 25 (GitHub changelog 2025-12-04 "workflow_dispatch workflows now support 25 inputs"; siparis-dijital.yml 14 girdi)
kontrol("renk girdisi var, varsayilan MIDNIGHT_BLUE; girdi sayisi <= 25 (GitHub siniri)", GIR.get("renk", {}).get("default") == "MIDNIGHT_BLUE" and len(GIR) <= 25, str(len(GIR)))
ADIM = {s.get("name", ""): s for s in ISK["steps"]}


def adim(bas):
    return next(s for n, s in ADIM.items() if n.startswith(bas))["run"]


SAHTE_RCLONE = r'''#!/bin/bash
echo "$*" >> "$SAHTE_LOG"
cmd="$1"; shift
case "$cmd" in
  copy) src="$1"; dst="$2"; case "$src" in /*) ;; *) src="$SAHTE_KOK/$src";; esac; case "$dst" in /*) ;; *) dst="$SAHTE_KOK/$dst";; esac
        mkdir -p "$dst"; shift 2; inc=()
        while [ $# -gt 0 ]; do case "$1" in --include) inc+=("$2"); shift 2;; --exclude|--max-depth) shift 2;; *) shift;; esac; done
        [ -d "$src" ] || exit 0
        if [ ${#inc[@]} -eq 0 ]; then cp -r "$src"/. "$dst"/; exit 0; fi
        for p in "${inc[@]}"; do for f in "$src"/$p; do [ -f "$f" ] && cp "$f" "$dst"/; done; done; exit 0 ;;
  check) exit 0 ;;
  lsf) [ -n "${SAHTE_LSF:-}" ] && printf '%s\n' $SAHTE_LSF; exit 0 ;;
  *) echo "sahte rclone: bilinmeyen $cmd" >&2; exit 2 ;;
esac
'''
# sahte motor python: betik adina gore davranir; cagrilari $SAHTE_LOG'a yazar
SAHTE_MOTOR = r'''#!/bin/bash
echo "MOTOR $*" >> "$SAHTE_LOG"
b=$(basename "$1")
case "$b" in
  kapi_db_pw.py) j=""; for ((i=1;i<=$#;i++)); do [ "${!i}" = "--json" ] && { n=$((i+1)); j="${!n}"; }; done
                 [ -n "$j" ] && printf '%s' "$SAHTE_KAPI_DBPW" > "$j"; echo "KAPI_DBPW_ENV HALKA_DUZELT=${HALKA_DUZELT:-YOK} KAPI_OLCULER=${KAPI_OLCULER:-YOK}" >> "$SAHTE_LOG"
                 exit "${SAHTE_KAPI_RC:-0}" ;;
  siparis_kapi.py) j=""; for ((i=1;i<=$#;i++)); do [ "${!i}" = "--json" ] && { n=$((i+1)); j="${!n}"; }; done
                 printf '%s' "${SAHTE_KAPI_MB:-{\"PASS\": true}}" > "$j"; exit "${SAHTE_KAPI_RC:-0}" ;;
  halka_kapi.py) o="$3"; mkdir -p "$o"; echo '{"PASS": false, "tur": "x"}' > "$o/HALKA_KAPI_$(basename "$2" .jpg).json"; exit "${SAHTE_HALKA_RC:-0}" ;;
  pw_ornek_fail.py) exit "${SAHTE_PWF_RC:-0}" ;;
  *) echo "sahte motor: bilinmeyen $b" >&2; exit 2 ;;
esac
'''
# sahte olcum python (/tmp/vo): pw_duzenle GERCEK kosar (ag kapali), kesit_olcum sahte (KESIT_OZET + onizleme)
SAHTE_VO = r'''#!/bin/bash
echo "VO $*" >> "$SAHTE_LOG"
case "$(basename "$1")" in
  kesit_olcum.py) o="$4"; mkdir -p "$o"; ur="$2"; k=$(cd "$ur" && ls AstroLoveArt_*_${OLCU}.jpg 2>/dev/null | head -1)
                  echo '{"PASS": true}' > "$o/KESIT_OZET.json"; [ -n "$k" ] && cp "$ur/$k" "$o/${k%.jpg}_Preview.jpg" && cp "$ur/$k" "$o/KESIT_1x1_$k"; exit "${SAHTE_KESIT_RC:-0}" ;;
  *) exec "$SAHTE_GERCEK_PY" -I "$SAHTE_AGSIZ" "$@" ;;
esac
'''


def calis(metin, env_ek, d):
    """adim metni: /tmp -> d/tmp, motor python -> sahte; bash -e (is akisinin varsayilan kabugu), cikis + GITHUB_ENV + log."""
    (d / "bin").mkdir(exist_ok=True); tmp = d / "tmp"; tmp.mkdir(exist_ok=True)
    for ad, ic in (("rclone", SAHTE_RCLONE),):
        (d / "bin" / ad).write_text(ic); (d / "bin" / ad).chmod(0o755)
    (d / "agsiz.py").write_text(AGSIZ_PY)
    (d / "bin" / "python3").write_text(f'#!/bin/bash\nexec {sys.executable} -I {d / "agsiz.py"} "$@"\n'); (d / "bin" / "python3").chmod(0o755)
    (d / "motor_py").write_text(SAHTE_MOTOR); (d / "motor_py").chmod(0o755)
    (tmp / "vo" / "bin").mkdir(parents=True, exist_ok=True); (tmp / "vo" / "bin" / "python").write_text(SAHTE_VO); (tmp / "vo" / "bin" / "python").chmod(0o755)
    m = metin.replace("/tmp/", f"{tmp}/").replace("/home/claude/blender/venv/bin/python", str(d / "motor_py"))   # once /tmp (motor yolu da /tmp altinda)
    assert m.count(f"{tmp}/") == metin.count("/tmp/")                  # her mutlak /tmp yolu test dizinine cevrildi
    (d / "adim.sh").write_text(m)
    for f in ("env", "ozet", "log"):
        (d / f).touch()
    if not (d / "scripts").exists():
        (d / "scripts").symlink_to(KOK / "scripts")
    env = {"PATH": f"{d / 'bin'}:{os.environ.get('PATH', '')}", "GITHUB_ENV": str(d / "env"), "GITHUB_STEP_SUMMARY": str(d / "ozet"),
           "SAHTE_LOG": str(d / "log"), "SAHTE_KOK": str(d / "drive"), "GITHUB_RUN_ID": "1", "GITHUB_SHA": "abc", "HOME": str(d),
           "SAHTE_GERCEK_PY": sys.executable, "SAHTE_AGSIZ": str(d / "agsiz.py"), "HALKA_DUZELT": "1"}
    env.update(env_ek)
    r = subprocess.run(["bash", "--noprofile", "--norc", "-e", str(d / "adim.sh")], cwd=d, capture_output=True, text=True, env=env, timeout=120)
    genv = dict(s.split("=", 1) for s in (d / "env").read_text().splitlines() if "=" in s)
    return r.returncode, r.stdout + r.stderr, genv, (d / "log").read_text()


GIRDI = adim("Girdi (KISISEL.json)")
kontrol("Girdi: SIPARIS_IZI notu denetimlerden ONCE (set -e oncesi, ilk kontrol satirindan once)",
        GIRDI.index("title=SIPARIS_IZI") < GIRDI.index("set -euo pipefail") < GIRDI.index("[ -z \"$GH\" ]"))


def girdi(rk="MIDNIGHT_BLUE", mod="siparis_v2", receipt="900000001", fmt="Print", co="ARIES_TAURUS:16x24", color="Pure White", anahtar="k", lsf="OKUMA_1/",
          kis_rid=900000001, etsy_fmt="Print", isimler=("TESTA", "TESTB", "Test message one"), adet=1):
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        var = [dict(ad="Name under Aries", deger=isimler[0]), dict(ad="Name under Taurus", deger=isimler[1]), dict(ad="Your message", deger=isimler[2]),
               dict(ad="Color", deger=color), dict(ad="Size", deger="16x24 in"), dict(ad="Format", deger=etsy_fmt)]
        src = d / "drive" / "gdrive:ASTROLOVE" / "SIPARIS" / "900000001" / "OKUMA_1"; src.mkdir(parents=True)
        (src / "KISISEL.json").write_text(json.dumps({"receipt_id": kis_rid, "kalemler": [{"listing_id": 4570140539, **({} if adet == "YOK" else {"adet": adet}),
                                                                                         "varyasyon": var}]}))   # O3 C: adet (YOK = alan yok)
        (d / "olay.json").write_text(json.dumps({"inputs": {"receipt": receipt} if receipt else {}}))
        rc, out, genv, log = calis(GIRDI, {"GITHUB_EVENT_PATH": str(d / "olay.json"), "GH": "", "CO": co, "FMT": fmt, "ID_": "", "RK": rk, "MOD": mod,
                                           "SIPARIS_IZ_ANAHTARI": anahtar, "SAHTE_LSF": lsf}, d)
        ist = d / "tmp" / "g" / "istek.json"; kis = d / "tmp" / "g" / "KISISEL.json"
        return rc, out, genv, json.loads(ist.read_text()) if ist.exists() else None, json.loads(kis.read_text()) if kis.exists() else None


def iz(out):
    return next((s.split("::", 2)[2] for s in out.splitlines() if s.startswith("::notice title=SIPARIS_IZI::")), None)


rc, out, genv, ist, _ = girdi(rk="PURE_WHITE")
kontrol("Girdi bilinen PASS: PURE_WHITE Print -> istek PURE_WHITE, RENK=PURE_WHITE, OLCU 16x24, iz 16 hex", rc == 0 and ist and ist["renk"] == "PURE_WHITE"
        and genv.get("RENK") == "PURE_WHITE" and genv.get("OLCU") == "16x24" and genv.get("TESLIM_TUR") == "baski" and len(iz(out) or "") == 16, f"{rc} {out[-400:]}")
iz_pw = iz(out)
for ad, kw, bek in (("PURE_WHITE Digital File", dict(rk="PURE_WHITE", fmt="Digital File"), "PURE_WHITE yalniz baski"),
                    ("renk bos", dict(rk=""), "renk MIDNIGHT_BLUE | PURE_WHITE"), ("renk DEEP_BLACK", dict(rk="DEEP_BLACK"), "renk MIDNIGHT_BLUE | PURE_WHITE"),
                    ("MIDNIGHT_BLUE iken Etsy Pure White", dict(rk="MIDNIGHT_BLUE"), None), ("KISISEL receipt_id girdiyle ayni degil", dict(rk="PURE_WHITE", kis_rid=900000002), "KISISEL receipt_id girdiyle ayni degil"),
                    ("KISISEL receipt_id yok", dict(rk="PURE_WHITE", kis_rid=None), "KISISEL receipt_id girdiyle ayni degil"),
                    ("pw_ornek MIDNIGHT_BLUE", dict(mod="pw_ornek", receipt="", lsf=""), "pw_ornek yalniz PURE_WHITE"),
                    ("OKUMA klasoru yok", dict(rk="PURE_WHITE", lsf=""), "OKUMA klasoru yok"), ("mod bos", dict(mod=""), "mod siparis_v2 | pw_ornek"),
                    ("siparis_v2 receipt yok", dict(receipt=""), "receipt (yalniz rakam)"), ("pw_ornek ama receipt verilmis", dict(mod="pw_ornek", rk="PURE_WHITE"), "pw_ornek: receipt VERILMEZ")):
    rc, out, genv, ist, _ = girdi(**kw)
    i_ = iz(out)
    iz_ok = (i_ == iz_pw) if kw.get("receipt", "900000001") else (i_ == "yok")
    kontrol(f"Girdi bilinen FAIL: {ad} -> cikis != 0, istek yok, SIPARIS_IZI yine basildi ({'ayni iz' if kw.get('receipt', '900000001') else 'yok'})",
            rc != 0 and ist is None and iz_ok and (bek is None or bek in out) and "RENK" not in genv, f"{rc} iz {i_} {out[-300:]}")
rc, out, genv, ist, _ = girdi(rk="PURE_WHITE", kis_rid="900000001")
kontrol("Girdi bilinen PASS: KISISEL receipt_id metin \"900000001\" de ayni sayilir", rc == 0 and ist is not None, f"{rc} {out[-300:]}")
rc, out, genv, ist, kis = girdi(rk="PURE_WHITE", mod="pw_ornek", receipt="", lsf="")
kontrol("Girdi pw_ornek: receipt yok -> sahte KISISEL (TESTA / TESTB), Drive okunmaz, istek PURE_WHITE, iz 'yok'", rc == 0 and ist and ist["renk"] == "PURE_WHITE"
        and kis and kis["receipt_id"] is None and iz(out) == "yok", f"{rc} {out[-400:]}")

# 4 Ara (Serdar): Etsy Format "Personalized Print" = baski (Print aynen kalir); dispatch format Etsy'deki ad AYNEN
rc, out, genv, ist, _ = girdi(rk="PURE_WHITE", fmt="Personalized Print", etsy_fmt="Personalized Print")
kontrol("Girdi bilinen PASS: Personalized Print (Etsy de Personalized Print) + PURE_WHITE -> TESLIM_TUR=baski, FMT aynen", rc == 0 and ist is not None
        and genv.get("TESLIM_TUR") == "baski" and genv.get("FMT") == "Personalized Print" and genv.get("RENK") == "PURE_WHITE", f"{rc} {out[-300:]}")
rc, out, genv, ist, _ = girdi(rk="MIDNIGHT_BLUE", color="Midnight Blue", fmt="Personalized Print", etsy_fmt="Personalized Print")
kontrol("Girdi bilinen PASS: Personalized Print + MIDNIGHT_BLUE -> TESLIM_TUR=baski", rc == 0 and ist is not None and genv.get("TESLIM_TUR") == "baski", f"{rc} {out[-300:]}")
for ad, kw, bek in (("dispatch Personalized Print, Etsy Print", dict(fmt="Personalized Print", etsy_fmt="Print"), '"format_ayni": false'),
                    ("dispatch Print, Etsy Personalized Print (bugunku FAIL)", dict(fmt="Print", etsy_fmt="Personalized Print"), '"format_ayni": false'),
                    ("personalized digital (kucuk harf)", dict(fmt="personalized digital", etsy_fmt="personalized digital"), "::error::format Print | Personalized Print"),
                    ("Personalized Digital + PURE_WHITE (PW yalniz baski)", dict(fmt="Personalized Digital", etsy_fmt="Personalized Digital"), "::error::PURE_WHITE yalniz baski"),
                    ("personalized print (kucuk harf)", dict(fmt="personalized print", etsy_fmt="personalized print"), "::error::format Print | Personalized Print")):
    rc, out, genv, ist, _ = girdi(rk="PURE_WHITE", **kw)
    kontrol(f"Girdi bilinen FAIL: {ad} -> cikis != 0, istek yok", rc != 0 and ist is None and (bek is None or bek in out), f"{rc} {out[-300:]}")
# 4 Ara gece (Siparis-Hatti-Tamamlama D1): canli Etsy Format "Personalized Digital" = dijital (TESLIM_TUR=dijital, Etsy'deki ad aynen)
rc, out, genv, ist, _ = girdi(rk="MIDNIGHT_BLUE", color="Midnight Blue", fmt="Personalized Digital", etsy_fmt="Personalized Digital")
kontrol("Girdi bilinen PASS: Personalized Digital + MIDNIGHT_BLUE -> TESLIM_TUR=dijital, FMT aynen", rc == 0 and ist is not None
        and genv.get("TESLIM_TUR") == "dijital" and genv.get("FMT") == "Personalized Digital", f"{rc} {out[-300:]}")
rc, out, genv, ist, _ = girdi(rk="MIDNIGHT_BLUE", color="Midnight Blue", fmt="Personalized Digital", etsy_fmt="Personalized Print")
kontrol("Girdi bilinen FAIL: dispatch Personalized Digital, Etsy Personalized Print -> format_ayni false", rc != 0 and ist is None
        and '"format_ayni": false' in out, f"{rc} {out[-300:]}")
for ad, ism, bek in (("isim alanlari bos", ("", "", "Test message one"), '"isimler_dolu": false'),
                     ("mesaj bos", ("TESTA", "TESTB", ""), '"mesaj_dolu": false')):         # inceleme D1 DUSUK 2: No Names gibi bos kabul edilmez
    rc, out, genv, ist, _ = girdi(rk="MIDNIGHT_BLUE", color="Midnight Blue", fmt="Personalized Digital", etsy_fmt="Personalized Digital", isimler=ism)
    kontrol(f"Girdi bilinen FAIL: Personalized Digital {ad} -> cikis != 0, istek yok", rc != 0 and ist is None and bek in out, f"{rc} {out[-300:]}")
# 4 Ara F: mod=sahte_ornek Girdi: KISISEL gercek Etsy adlarindan (sahte_ornek_girdi.py GERCEK kosar), receipt yok, Drive okunmaz
rc, out, genv, ist, kis = girdi(rk="MIDNIGHT_BLUE", mod="sahte_ornek", receipt="", lsf="", fmt="Personalized Print", co="CANCER_LEO:11x14")
kontrol("Girdi sahte_ornek bilinen PASS: CANCER_LEO 11x14 MB Personalized Print -> sahte KISISEL (SAHTE-HAT-ORNEK, receipt yok), istek TESTA / TESTB, TESLIM_TUR baski",
        rc == 0 and ist and kis and kis["receipt_id"] is None and kis["kalemler"][0]["sku"] == "SAHTE-HAT-ORNEK" and ist["isim1"] == "TESTA"
        and genv.get("TESLIM_TUR") == "baski", f"{rc} {out[-400:]}")
rc, out, genv, ist, kis = girdi(rk="MIDNIGHT_BLUE", mod="sahte_ornek", receipt="", lsf="", fmt="Personalized Digital", co="LEO_LEO:8x10")
kontrol("Girdi sahte_ornek bilinen PASS (D2): LEO_LEO 8x10 MB Personalized Digital -> Left / Right, TESLIM_TUR dijital",
        rc == 0 and ist and ist["cift"] == "LEO_LEO" and genv.get("TESLIM_TUR") == "dijital", f"{rc} {out[-400:]}")
for ad, kw, bek in (("receipt verilirse", dict(receipt="900000001"), "sahte_ornek: receipt VERILMEZ"),
                    ("Etsy'de olmayan Format (Print)", dict(receipt="", fmt="Print"), "Etsy'de"),
                    ("PW dijital", dict(receipt="", rk="PURE_WHITE", fmt="Personalized Digital"), "PURE_WHITE yalniz baski")):
    a = dict(rk="MIDNIGHT_BLUE", mod="sahte_ornek", lsf="", fmt="Personalized Print", co="CANCER_LEO:11x14"); a.update(kw)
    rc, out, genv, ist, kis = girdi(**a)
    kontrol(f"Girdi sahte_ornek bilinen FAIL: {ad} -> cikis != 0, istek yok", rc != 0 and ist is None and bek in out, f"{rc} {out[-300:]}")
# O3 C (4 Ara): siparis_v2 GERCEK Girdi adimi --adet-zorunlu ile; adet alani yok / 2 -> temiz FAIL (::error title=ADET::, sayi yok)
for ad, a in (("adet alani yok (O3 oncesi okuma)", "YOK"), ("adet 2", 2), ("adet metin '1'", "1")):
    rc, out, genv, ist, _ = girdi(rk="PURE_WHITE", adet=a)
    kontrol(f"Girdi bilinen FAIL (O3 C): siparis_v2 {ad} -> cikis != 0, istek yok, adet_1 false, ::error title=ADET::", rc != 0 and ist is None
            and '"adet_1": false' in out and "::error title=ADET::adet ya da kalem > 1: Merkez'e tek satir" in out, f"{rc} {out[-300:]}")
rc, out, genv, ist, kis = girdi(rk="PURE_WHITE", mod="pw_ornek", receipt="", lsf="")
kontrol("Girdi bilinen PASS (O3 C): pw_ornek bayraksiz, sahte KISISEL adet tasimaz -> PASS", rc == 0 and ist is not None and kis is not None
        and "adet" not in kis["kalemler"][0] and "--adet-zorunlu" not in out, f"{rc} {out[-300:]}")
import kesit_olcum as KO2  # noqa: E402
kontrol("kesit_olcum: Personalized Digital FORMATLAR'da ve DIJITAL_FORMATLAR'da, BASKI_FORMATLAR'da degil",
        "Personalized Digital" in KO2.FORMATLAR and "Personalized Digital" in KO2.DIJITAL_FORMATLAR and "Personalized Digital" not in KO2.BASKI_FORMATLAR)
kontrol("kesit_olcum: Personalized Print -> 100 MB (baski), Digital File / bilinmeyen -> 20 MB; FORMATLAR'da; DIJITAL_FORMATLAR'da DEGIL",
        KO2.boyut_siniri("Personalized Print") == 100_000_000 == KO2.boyut_siniri("Print") and KO2.boyut_siniri("Digital File") == 20_000_000
        and KO2.boyut_siniri("Personalized Digital") == 20_000_000 and "Personalized Print" in KO2.FORMATLAR and "Personalized Print" not in KO2.DIJITAL_FORMATLAR)

# Kapilar
KAPILAR = adim("Kapilar")
DBPW_PASS = json.dumps({"PURE_WHITE": {"16x24": {"b": {"PASS": True}, "g": {"PASS": True, "olcu": "16x24", "bayt": 5}, "h": {"PASS": True}, "PASS": True},
                                       "L": {"PASS": True}, "K": {"PASS": True}, "N": {}, "PASS": True}, "PASS": True})


def kapilar(renk, kapi_json=DBPW_PASS, kapi_rc=0, halka_rc=0, kesit_rc=0):
    with tempfile.TemporaryDirectory() as t:
        d = Path(t); tmp = d / "tmp"; tmp.mkdir()
        (tmp / "g").mkdir(); (tmp / "g" / "KISISEL.json").write_text("{}")
        if renk == "PURE_WHITE":
            dbpw(tmp / "isr")
        else:
            (tmp / "is").mkdir()
            for ad in ("AstroLoveArt_Cancer_Leo_11x14.jpg", "AstroLoveArt_Cancer_Leo_11x14_Preview.jpg", "AstroLoveArt_Cancer_Leo.jpg", "AstroLoveArt_Cancer_Leo_2000.jpg"):
                Image.new("RGB", (8, 12), (10, 10, 40)).save(tmp / "is" / ad)
        ol = "16x24" if renk == "PURE_WHITE" else "11x14"; ci = "ARIES_TAURUS" if renk == "PURE_WHITE" else "CANCER_LEO"
        rc, out, genv, log = calis(KAPILAR, {"RENK": renk, "OLCU": ol, "CIFT": ci, "FMT": "Print", "HALKA_KAPI_ATLA": "", "SAHTE_KAPI_DBPW": kapi_json,
                                             "SAHTE_KAPI_RC": str(kapi_rc), "SAHTE_HALKA_RC": str(halka_rc), "SAHTE_KESIT_RC": str(kesit_rc)}, d)
        ls = sorted(p.name for p in (tmp / "is").iterdir()) if (tmp / "is").exists() else []
        su = json.loads((tmp / "is" / "SURE.json").read_text()) if (tmp / "is" / "SURE.json").exists() else {}
        return rc, out, genv, log, ls, su


rc, out, genv, log, ls, su = kapilar("PURE_WHITE", halka_rc=1)
kontrol("Kapilar PW bilinen PASS: kapi_db_pw (HALKA_DUZELT YOK, KAPI_OLCULER 16x24) + pw_duzenle; halka_kapi kaynaksiz BILGI (cikis 1 karar vermez) -> TUM_RC 0, HALKA_RC 00",
        genv.get("TUM_RC") == "0" and genv.get("HALKA_RC") == "00" and "KAPI_DBPW_ENV HALKA_DUZELT=YOK KAPI_OLCULER=16x24" in log
        and "--kaynak" not in "".join(x for x in log.splitlines() if "halka_kapi.py" in x) and log.count("halka_kapi.py") == 2
        and all("/out/HALKA_BILGI " in x for x in log.splitlines() if "halka_kapi.py" in x), f"{genv} {log[-600:]}")
kontrol("Kapilar PW: teslim / onizleme / KAPI / siparis / SURE /tmp/is'te, ad Pure_White (yeniden adlandirma yok), SURE halka_duzelt 0 renk PURE_WHITE",
        {f"{KOKAD}_16x24.jpg", f"{KOKAD}_16x24_Preview.jpg", "KAPI.json", "siparis.json", "SURE.json"} <= set(ls)
        and not any("Pure_White_Pure_White" in x for x in ls) and su.get("halka_duzelt") == 0 and su.get("renk") == "PURE_WHITE", f"{ls} {su}")
for ad, kw in (("kapi_db_pw FAIL (cikis 1 + olcu PASS false)", dict(kapi_json=json.loads(DBPW_PASS) | {}, kapi_rc=1)),
               ("kapi_db_pw cikti yok", dict(kapi_json="", kapi_rc=1)), ("kesit FAIL", dict(kesit_rc=1))):
    if "kapi_json" in kw and isinstance(kw["kapi_json"], dict):
        k = kw["kapi_json"]; k["PURE_WHITE"]["16x24"]["PASS"] = False; kw["kapi_json"] = json.dumps(k)
    rc, out, genv, log, ls, su = kapilar("PURE_WHITE", **kw)
    kontrol(f"Kapilar PW bilinen FAIL: {ad} -> TUM_RC > 0", genv.get("TUM_RC", "0") != "0", f"{genv}")
rc, out, genv, log, ls, su = kapilar("MIDNIGHT_BLUE", halka_rc=1)
kontrol("Kapilar MB regresyon: siparis_kapi, halka_kapi --kaynak (_teslim_REF / _Preview_REF) karar verir (cikis 1 -> HALKA_RC 11, TUM_RC > 0), kapi_db_pw KOSMAZ",
        genv.get("HALKA_RC") == "11" and genv.get("TUM_RC", "0") != "0" and "siparis_kapi.py" in log and "kapi_db_pw" not in log and "pw_duzenle" not in log
        and log.count("--kaynak") == 2 and "CANCER_LEO_teslim_REF.png" in log and "CANCER_LEO_teslim_Preview_REF.png" in log, f"{genv} {log[-500:]}")
kontrol("Kapilar MB regresyon: dosyalar _Midnight_Blue adina, SURE halka_duzelt 1",
        {"AstroLoveArt_Cancer_Leo_Midnight_Blue_11x14.jpg", "AstroLoveArt_Cancer_Leo_Midnight_Blue_11x14_Preview.jpg", "AstroLoveArt_Cancer_Leo_Midnight_Blue.jpg"} <= set(ls)
        and su.get("halka_duzelt") == 1, f"{ls} {su}")
rc, out, genv, log, ls, su = kapilar("MIDNIGHT_BLUE")
kontrol("Kapilar MB bilinen PASS: TUM_RC 0, HALKA_RC 00", genv.get("TUM_RC") == "0" and genv.get("HALKA_RC") == "00", f"{genv}")

# Yazim
YAZ = adim("Gizli V2 klasorune yaz")


def yaz(mod, receipt, tum_rc="0", pwf_rc=0, renk="PURE_WHITE", eksik=(), fmt="Print"):
    with tempfile.TemporaryDirectory() as t:
        d = Path(t); tmp = d / "tmp"
        for k_ in ("is", "out", "g"):
            (tmp / k_).mkdir(parents=True)
        pw = renk == "PURE_WHITE"                                         # PW: halka_kapi BILGI ciktisi yalniz HALKA_BILGI altinda (kosudaki gibi)
        for f in (f"is/{KOKAD}_16x24.jpg", f"is/{KOKAD}_16x24_Preview.jpg", "is/siparis.json", "is/KAPI.json", "is/SURE.json", "out/KESIT_OZET.json",
                  f"out/KESIT_1x1_{KOKAD}_16x24.jpg", *(("is/KAPI_DBPW_N.json", "out/HALKA_BILGI/HALKA_KAPI_x.json", "out/HALKA_BILGI/KONTROL_x.jpg") if pw
                                                       else ("out/HALKA_KAPI_x.json", "out/KONTROL_x.jpg"))):
            if f not in eksik:
                (tmp / f).parent.mkdir(parents=True, exist_ok=True); (tmp / f).write_text("x")
        (d / "olay.json").write_text(json.dumps({"inputs": {"receipt": receipt} if receipt else {}}))
        rc, out, genv, log = calis(YAZ, {"GITHUB_EVENT_PATH": str(d / "olay.json"), "MOD": mod, "TUM_RC": tum_rc, "OLCU": "16x24", "RENK": renk,
                                         "FMT": fmt, "HALKA_RC": "00", "SAHTE_PWF_RC": str(pwf_rc)}, d)
        yuk = sorted(str(p.relative_to(d / "drive")) for p in (d / "drive").rglob("*") if p.is_file()) if (d / "drive").exists() else []
        return rc, out, log, yuk


rc, out, log, yuk = yaz("siparis_v2", "900000001")
kontrol("Yazim siparis_v2 PW PASS: teslim + onizleme + KESIT + siparis.json + HALKA_BILGI yuklenir (KONTROL /tmp/out'ta yok, cp dusmez)",
        rc == 0 and any(x.endswith(f"{KOKAD}_16x24.jpg") for x in yuk) and any("HALKA_BILGI/HALKA_KAPI_x.json" in x for x in yuk)
        and not any(x.endswith("/HALKA_KAPI_x.json") and "HALKA_BILGI" not in x for x in yuk), f"{rc} {yuk} {out[-300:]}")
rc, out, log, yuk = yaz("siparis_v2", "900000001", fmt="Personalized Print")
kontrol("Yazim siparis_v2 PW Personalized Print PASS: teslim yuklenir, cikis 0", rc == 0 and any(x.endswith(f"{KOKAD}_16x24.jpg") for x in yuk), f"{rc} {yuk}")
rc, out, log, yuk = yaz("siparis_v2", "900000001", renk="MIDNIGHT_BLUE")
kontrol("Yazim siparis_v2 MB PASS (regresyon): HALKA_KAPI json + KONTROL /tmp/out'tan yuklenir", rc == 0 and any(x.endswith("/HALKA_KAPI_x.json") for x in yuk)
        and any(x.endswith("/KONTROL_x.jpg") for x in yuk), f"{rc} {yuk} {out[-300:]}")
rc, out, log, yuk = yaz("pw_ornek", "")
kontrol("Yazim pw_ornek: hedef ASTROLOVE/TEMP/TEST_PW_ORNEK_1 (siparis klasoru DEGIL), pw_ornek_fail kosar, cikis 0",
        rc == 0 and "gdrive:ASTROLOVE/TEMP/TEST_PW_ORNEK_1" in log and "SIPARIS" not in log and "pw_ornek_fail.py" in log, f"{rc} {log} {out[-300:]}")
rc, out, log, yuk = yaz("pw_ornek", "", pwf_rc=1)
kontrol("Yazim pw_ornek: pw_ornek_fail FAIL -> kosu FAIL (musteri dosyasi kopyalanmaz)", rc != 0 and "::error::kapi FAIL" in out, f"{rc} {out[-300:]}")
rc, out, log, yuk = yaz("pw_ornek", "900000001")
kontrol("Yazim pw_ornek: receipt verilirse DUR", rc != 0 and "pw_ornek: receipt verilmez" in out)
# 4 Ara F: mod=sahte_ornek (gercek Etsy adlari, sahte isim): hedef TEMP/HAT_TAMAMLAMA_<TR tarih>/<kosu>, siparis klasoru DEGIL
rc, out, log, yuk = yaz("sahte_ornek", "", renk="MIDNIGHT_BLUE", fmt="Personalized Print")
kontrol("Yazim sahte_ornek: hedef ASTROLOVE/TEMP/HAT_TAMAMLAMA_<tarih>/1 (SIPARIS degil), pw_ornek_fail KOSMAZ, cikis 0",
        rc == 0 and re.search(r"gdrive:ASTROLOVE/TEMP/HAT_TAMAMLAMA_20[0-9]{6}/1\b", log) is not None and "SIPARIS" not in log
        and "pw_ornek_fail" not in log, f"{rc} {log} {out[-300:]}")
rc, out, log, yuk = yaz("sahte_ornek", "900000001", renk="MIDNIGHT_BLUE", fmt="Personalized Print")
kontrol("Yazim sahte_ornek: receipt verilirse DUR, yukleme yok", rc != 0 and "sahte_ornek: receipt verilmez" in out and not yuk, f"{rc} {yuk}")
rc, out, log, yuk = yaz("siparis_v2", "900000001")
kontrol("Yazim siparis_v2: hedef SIPARIS/<receipt>/V2_1, pw_ornek_fail KOSMAZ, cikis 0", rc == 0 and "gdrive:ASTROLOVE/SIPARIS/900000001/V2_1" in log
        and "pw_ornek_fail" not in log, f"{rc} {log}")
rc, out, log, yuk = yaz("siparis_v2", "900000001", tum_rc="1")
kontrol("Yazim siparis_v2 TUM_RC 1: musteri dosyasi yuklenmez (AstroLoveArt_ / KESIT_1x1 / siparis.json YOK; yalniz JSON), cikis 1",
        rc == 1 and "::error::kapi FAIL" in out and yuk and not any(("AstroLoveArt_" in x or "KESIT_1x1" in x or x.endswith("siparis.json")) for x in yuk), f"{rc} {yuk} {out[-300:]}")
rc, out, log, yuk = yaz("pw_ornek", "", pwf_rc=1)
kontrol("Yazim pw_ornek pw_ornek_fail FAIL: AstroLoveArt_ / KESIT_1x1 yuklenmez", rc != 0 and not any(("AstroLoveArt_" in x or "KESIT_1x1" in x) for x in yuk), f"{yuk}")
for ad, ek in (("HALKA_KAPI json yok", ("out/HALKA_KAPI_x.json",)), ("KONTROL yok", ("out/KONTROL_x.jpg",))):
    rc, out, log, yuk = yaz("siparis_v2", "900000001", renk="MIDNIGHT_BLUE", eksik=ek)
    kontrol(f"Yazim MB bilinen FAIL (set -e korunur): {ad} -> cikis != 0, yukleme yok", rc != 0 and not yuk, f"{rc} {yuk}")
print("siparis_v2 PW testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
