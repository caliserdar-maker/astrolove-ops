#!/usr/bin/env python3
"""O2 (4 Ara 2026) test (b-tam): her kusur kimligi GERCEK kapilarla (siparis_kapi, kesit_olcum, halka_kapi; tam cozunurluk) olculur.
Is akisinin GERCEK adim metinleri (.github/workflows/siparis-yardimci.yml siparis_v2 isi: mod kapisi, Girdi, Uret, O2 kusur uygula, Kapilar,
Gizli V2 klasorune yaz) sirayla, bash -e ile kosar (5 Ara R-84-3: kusur kosusunda goruntuler Drive'a gitmez; adlar KUSUR_YAZILMAYAN.json'dan); /tmp yollari test kokune tasinir, Drive yerine sahte rclone (yerel klasor). Drive kaynagi yok:
ana katman = motorun kendi sablon alfasi + duz altin (sentetik), T5 yildiz posteri sentetik (yoksa yazilir), referans poster = kusursuz uretimin
kendisi. Kusursuz koşu (K00) butun kapilarda PASS; her kusurda FAIL veren kapi kumesi katalogdaki beklenen_fail ile AYNI; sinir kusurunda olcut
esigin hemen ustunde / altinda; FAIL kosusunda Drive'a 'AstroLoveArt_' ile baslayan dosya gitmez, yol ASTROLOVE/TEMP/HAT_TAMAMLAMA_<gun>/.
Ag: test sureci ve alt surec Python'lari (sitecustomize) soket acamaz; rclone / curl / gh PATH'te sahte.
Gerekenler (hat-o2-test.yml kurar): /home/claude/blender = motor_gpt d2b414ee + halka_yama + venv (is akisiyla ayni surumler), /tmp/vo (olcum ortami).
Ortam: TEST_KUSURLAR=A2,K1 (alt kume), TEST_PARALEL (kusur, varsayilan 3), TEST_DUZ_PARALEL (uretim, varsayilan 2), TEST_KOK (calisma klasoru; varsayilan gecici).
Kullanim: python3 scripts/siparis_onizle/test_kusur_kapi.py  -> SONUC n/n PASS, cikis 1 = FAIL"""
import json
import os
import shutil
import socket
import urllib.request
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops"))
import ci_parca  # noqa: E402  (6 Ara: CI parcalama; CI_PARCA yoksa 0/1 = eski davranis)


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


# TEST AGI (CLAUDE.md:124; emsal scripts/ops/test_workflows.py:15-35): ad yamalari + denetim kancasi (AF_UNIX haric)
socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
socket.socket.sendto = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok
urllib.request.urlopen = _ag_yok


def _ag_kanca(olay, arg):
    if olay in ("socket.connect", "socket.sendto", "socket.sendmsg"):
        if getattr(arg[0], "family", None) == getattr(socket, "AF_UNIX", -1):
            return
        raise AssertionError("gercek ag acilmaya calisildi: " + olay)
    if olay in ("socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr", "socket.getnameinfo"):
        raise AssertionError("gercek ag acilmaya calisildi: " + olay)


sys.addaudithook(_ag_kanca)

KOK = Path(__file__).resolve().parents[2]
YML = KOK / ".github" / "workflows" / "siparis-yardimci.yml"
KAT = json.loads((KOK / "data" / "pod" / "sahte_kusur.json").read_text(encoding="utf-8"))["kusurlar"]
MOTOR = Path("/home/claude/blender")
VO = os.environ.get("VO_KOK", "/tmp/vo")
SONUC = []
CIFT, OLCU = "CANCER_LEO", "11x14"
DUZENEK = {"S00": dict(senaryo="", format="Personalized Print"), "C06": dict(senaryo="C06", format="Personalized Print"),
           "N00": dict(senaryo="N00", format="Digital, No Names"),
           "C10": dict(senaryo="C10", format="Personalized Print"), "C15": dict(senaryo="C15", format="Personalized Print")}
SEN = json.loads((KOK / "data" / "pod" / "sahte_senaryo.json").read_text(encoding="utf-8"))["senaryolar"]


def kontrol(ad, kosul, ayrinti=""):
    SONUC.append(bool(kosul))
    print(("PASS " if kosul else "FAIL ") + ad + ("" if kosul else f"  [{ayrinti}]"), flush=True)


def adimlar():
    d = yaml.safe_load(YML.read_text(encoding="utf-8"))
    return {s.get("name", ""): s for s in d["jobs"]["siparis_v2"]["steps"]}


ADIM = adimlar()


def adim(bas):
    a = [s for n, s in ADIM.items() if n.startswith(bas)]
    assert len(a) == 1, bas
    return a[0]


def ifade(deger, girdi):
    """step env ${{ inputs.x }} / secrets / vars -> deger (yalniz bu bicimler; baska ifade -> hata)."""
    import re
    def r(m):
        k = m.group(1).strip()
        if k.startswith("inputs."):
            return girdi.get(k[7:], "")
        if k.startswith("secrets.") or k.startswith("vars."):
            return ""
        raise AssertionError(f"bilinmeyen ifade {k}")
    return re.sub(r"\$\{\{([^}]*)\}\}", r, str(deger))


def sahte_araclar(d):
    b = d / "bin"; b.mkdir(parents=True, exist_ok=True)
    drive = d / "drive"
    (b / "rclone").write_text(f"""#!/bin/bash
# sahte rclone: copy YEREL gdrive:YOL -> {drive}/YOL ; check -> 0 ; baska -> 1
echo "rclone $*" >> {d}/rclone.log
if [ "$1" = copy ]; then src="$2"; dst="${{3#gdrive:}}"; mkdir -p "{drive}/$dst"; cp -r "$src"/. "{drive}/$dst"/; exit 0; fi
if [ "$1" = check ]; then exit 0; fi
exit 1
""")
    for arac in ("curl", "gh", "wget"):
        (b / arac).write_text(f"#!/bin/bash\necho \"{arac} $*\" >> {d}/ag.log\nexit 1\n")
    for f in b.iterdir():
        f.chmod(0o755)
    sc = d / "sc"; sc.mkdir(exist_ok=True)
    (sc / "sitecustomize.py").write_text("import socket, sys\ndef _y(*a, **k):\n    raise OSError('test: ag kapali')\n"
                                         "socket.socket.connect = _y\nsocket.socket.connect_ex = _y\nsocket.create_connection = _y\n"
                                         "socket.getaddrinfo = _y\n"
                                         "def _k(o, a):\n    if o in ('socket.connect', 'socket.sendto') and getattr(a[0], 'family', None) != getattr(socket, 'AF_UNIX', -1):\n"
                                         "        raise OSError('test: ag kapali ' + o)\n    if o == 'socket.getaddrinfo':\n        raise OSError('test: ag kapali ' + o)\n"
                                         "sys.addaudithook(_k)\n")
    return b, sc


def kos(d, bas, girdi, genv, ek_env=None):
    """yml adimini d/tmp koku ile bash -e kosar; GITHUB_ENV birikir. Doner (cikis, cikti)."""
    st = adim(bas); m = st["run"]
    m = m.replace("/tmp/vo/", "@@VO@@/").replace("/tmp/", f"{d}/tmp/").replace("@@VO@@", VO)
    (d / "adim.sh").write_text(m)
    b, sc = d / "bin", d / "sc"
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_ENV", "SENARYO", "KUSUR")}
    env.update(genv)
    env.update({k: ifade(v, girdi) for k, v in (st.get("env") or {}).items()})
    env.update(dict(PATH=f"{b}:{env['PATH']}", GITHUB_ENV=str(d / "genv"), GITHUB_EVENT_PATH=str(d / "olay.json"), GITHUB_RUN_ID="9000000001",
                    GITHUB_SHA="0" * 40, GITHUB_WORKSPACE=str(KOK), HALKA_DUZELT="1", PYTHONPATH=f"{sc}:{env.get('PYTHONPATH', '')}"))
    env.update(ek_env or {})
    (d / "genv").write_text("")
    r = subprocess.run(["bash", "--noprofile", "--norc", "-e", str(d / "adim.sh")], cwd=KOK, capture_output=True, text=True, env=env, timeout=3600)
    for satir in (d / "genv").read_text().splitlines():
        if "=" in satir:
            k, v = satir.split("=", 1); genv[k] = v
    return r.returncode, r.stdout + r.stderr


def duzenek(kok, ad):
    """Girdi + sentetik kaynak + Uret (gercek adimlar). Doner (d, girdi, genv)."""
    t0 = time.time(); z = DUZENEK[ad]; d = kok / f"duz_{ad}"; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    sahte_araclar(d)
    girdi = dict(mod="sahte_ornek", tani=f"{CIFT}:{OLCU}", format=z["format"], renk="MIDNIGHT_BLUE", senaryo=z["senaryo"], kusur="", hedef="", isim_duzen="")
    (d / "olay.json").write_text(json.dumps({"inputs": {"receipt": ""}}))
    genv = {}
    for bas in ("O2 senaryo / kusur mod kapisi", "Girdi (KISISEL.json)"):
        rc, o = kos(d, bas, girdi, genv)
        assert rc == 0, (bas, o[-1500:])
    # sentetik kaynak: sablon alfa -> ana katman (duz altin), referans sonra
    ist = json.loads((d / "tmp/g/istek.json").read_text())
    import base64
    K = json.loads((MOTOR / "KILIT_GPTGIRDI.json").read_text())
    ortam = dict(os.environ, **K["ortam"]); ortam.update(AYAR=json.dumps(K["AYAR"]), PALET_KAYNAK=str(MOTOR / "palet/chatgpt_altin.png"),
                                                       PYTHONPATH=f"{d / 'sc'}:{os.environ.get('PYTHONPATH', '')}")   # alt surecte ag kapali
    (d / "tmp/k").mkdir(parents=True, exist_ok=True); (d / "tmp/ref").mkdir(parents=True, exist_ok=True)
    sab = d / "tmp/k/_sablon.npz"
    p = subprocess.run([str(MOTOR / "venv/bin/python"), str(MOTOR / "olustur_alfa_sablon.py"), ist["cift"], ist["isim1"], ist["isim2"],
                        base64.b64decode(ist["mesaj_b64"]).decode("utf-8"), str(sab)], env=ortam, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr[-800:]
    import numpy as np
    from PIL import Image
    zz = np.load(sab); adl = [str(a) for a in zz["_ad"]]; i = adl.index("ana"); x, y = (int(v) for v in zz["_konum"][i]); al = zz["ana"]
    kat = np.zeros((*al.shape, 4), np.uint8); kat[..., 0], kat[..., 1], kat[..., 2] = 214, 172, 92; kat[..., 3] = al
    Image.fromarray(kat, "RGBA").save(d / f"tmp/k/{CIFT}_ana.png")
    (d / f"tmp/k/{CIFT}_ana.png.json").write_text(json.dumps(dict(x=x, y=y, h=int(al.shape[0]), w=int(al.shape[1]))))
    t5 = Path("/home/claude/ao/KANIT/SCORPIO_VIRGO_T5_FAIL_tam.png")
    if not t5.exists():
        t5.parent.mkdir(parents=True, exist_ok=True); r = np.random.default_rng(5); a = np.zeros((675, 450, 3), np.uint8); a[...] = (12, 20, 48)
        for _ in range(300):
            a[r.integers(0, 675), r.integers(0, 450)] = (230, 230, 240)
        Image.fromarray(a).save(t5)
    rc, o = kos(d, "Uret (MB", girdi, genv)
    if ad in OLCUM:                                                     # senaryo olcumu: uretim FAIL temiz sonuc sayilir (deger yazilmaz)
        genv["_URET_RC"] = str(rc); genv["_URET_HATA"] = "1" if "::error::" in o else ""
        if rc != 0:
            print(f"duzenek {ad}: uretim cikis {rc} ({round(time.time() - t0)} sn)", flush=True); return d, girdi, genv
    assert rc == 0, ("Uret", o[-1500:])
    son = d / f"tmp/is/AstroLoveArt_{CIFT.split('_')[0].capitalize()}_{CIFT.split('_')[1].capitalize()}.jpg"
    shutil.copy2(son, d / f"tmp/ref/{CIFT}_7200x10800.jpg"); shutil.copy2(d / f"tmp/is/{CIFT}_alfa.npz", d / f"tmp/k/{CIFT}_std_alfa.npz")
    print(f"duzenek {ad}: {round(time.time() - t0)} sn", flush=True)
    return d, girdi, genv


OLCUM = ("C10", "C15")                                                  # Merkez KARARLAR_217 madde 3: uretim + kapilar uctan uca


def senaryo_olc(kok, duz, ad):
    """kusursuz: duzenegin Kapilar + yazim adimlari. Doner (uretim rc, FAIL kumesi, yazim rc)."""
    d0, girdi, genv0 = duz; genv = dict(genv0)
    if genv.get("_URET_RC", "0") != "0":
        return dict(uretim=int(genv["_URET_RC"]), temiz=bool(genv.get("_URET_HATA")), fail=None, yaz=None)
    rcG, _ = kos(d0, "Kapilar", girdi, genv); rcY, _ = kos(d0, "Gizli V2 klasorune yaz", girdi, genv)
    v = {}
    for ad_, f in (("KAPI", d0 / "tmp/is/KAPI.json"), ("KESIT", d0 / "tmp/out/KESIT_OZET.json")):
        v[ad_] = json.loads(f.read_text()) if f.exists() else {}
    fail = sorted([f"KAPI.{k}" for k, x in v["KAPI"].items() if isinstance(x, dict) and x.get("PASS") is False]
                  + [f"KESIT.{k}" for k, x in v["KESIT"].items() if isinstance(x, dict) and x.get("PASS") is False]
                  + [f"HALKA.{json.loads(f.read_text()).get('tur')}" for f in (d0 / "tmp/out").glob("HALKA_KAPI_*.json") if json.loads(f.read_text()).get("PASS") is False])
    yuk = sorted(str(p.relative_to(d0 / "drive")) for p in (d0 / "drive").rglob("*") if p.is_file()) if (d0 / "drive").exists() else []
    ag = (d0 / "ag.log").read_text() if (d0 / "ag.log").exists() else ""
    return dict(uretim=0, temiz=True, fail=fail, yaz=rcY, yol_temp=bool(yuk) and all(y.startswith("ASTROLOVE/TEMP/HAT_TAMAMLAMA_") for y in yuk), ag=ag)


def yol_al(o, yol):
    for p in yol.split("."):
        if isinstance(o, list):
            o = o[int(p)]
        else:
            o = (o or {}).get(p)
    return o


def esik_al(veri, e):
    if isinstance(e, (int, float)):
        return float(e)
    if "*" in e:                                                     # "KAPI.e.ust.komsu*1.5+0.6"
        y, rest = e.split("*", 1); k, c = rest.split("+")
        return float(yol_al(veri, y)) * float(k) + float(c)
    return float(yol_al(veri, e))


def kusur_kos(kok, duz, kimlik):
    """duzenek kopyasinda: kusur adimi + Kapilar + Yaz. Doner sonuc sozlugu."""
    t0 = time.time(); d0, girdi0, genv0 = duz
    d = kok / f"k_{kimlik}"; shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(d0, d, symlinks=True, ignore=shutil.ignore_patterns("drive", "rclone.log"))
    for p in ("bin", "sc"):
        shutil.rmtree(d / p)
    sahte_araclar(d)
    girdi = dict(girdi0, kusur=kimlik); genv = dict(genv0)
    rc0, o0 = kos(d, "O2 senaryo / kusur mod kapisi", girdi, genv)
    if rc0 == 0:                                                       # KARARLAR_242: KUSUR'u ortama yalniz Girdi adimi yazar (gercek adim yeniden kosar)
        rc0, oG0 = kos(d, "Girdi (KISISEL.json)", girdi, genv); o0 += oG0
    rcK, oK = kos(d, "O2 kusur uygula", girdi, genv) if rc0 == 0 else (None, "")
    rcG, oG = kos(d, "Kapilar", girdi, genv) if rcK == 0 else (None, "")
    rcY, oY = kos(d, "Gizli V2 klasorune yaz", girdi, genv) if rcK == 0 else (None, "")
    v = {}
    for ad_, f in (("KAPI", d / "tmp/is/KAPI.json"), ("KESIT", d / "tmp/out/KESIT_OZET.json")):
        v[ad_] = json.loads(f.read_text()) if f.exists() else {}
    v["HALKA"] = {}
    for f in sorted((d / "tmp/out").glob("HALKA_KAPI_*.json")):
        h = json.loads(f.read_text()); v["HALKA"][h.get("tur")] = h
    kus = [l for l in oK.splitlines() if l.startswith("KUSUR ")]
    v["KUSUR"] = json.loads(kus[-1].split(" ", 2)[2]) if kus else {}
    fail = sorted([f"KAPI.{k}" for k, x in v["KAPI"].items() if isinstance(x, dict) and x.get("PASS") is False]
                  + [f"KESIT.{k}" for k, x in v["KESIT"].items() if isinstance(x, dict) and x.get("PASS") is False]
                  + [f"HALKA.{k}" for k, x in v["HALKA"].items() if x.get("PASS") is False])
    yuk = sorted(str(p.relative_to(d / "drive")) for p in (d / "drive").rglob("*") if p.is_file()) if (d / "drive").exists() else []
    ag = (d / "ag.log").read_text() if (d / "ag.log").exists() else ""
    sn = round(time.time() - t0)
    yz = [p for p in (d / "drive").rglob("KUSUR_YAZILMAYAN.json")] if (d / "drive").exists() else []
    yazilmayan = json.loads(yz[0].read_text()) if len(yz) == 1 else None             # 5 Ara (R-84-3)
    out = dict(kimlik=kimlik, rc=(rc0, rcK, rcG, rcY), fail=fail, veri=v, yuk=yuk, ag=ag, sn=sn, log=(o0 + oK)[-1200:], logY=oY[-800:], yazilmayan=yazilmayan)
    if os.environ.get("TEST_TUT") != "1":
        shutil.rmtree(d, ignore_errors=True)
    return out


def degerlendir(r):
    k = r["kimlik"]; kat = KAT[k]; bek = sorted(kat["beklenen_fail"])
    kontrol(f"{k}: kusur adimi uygulandi (cikis 0)", r["rc"][0] == 0 and r["rc"][1] == 0, f"rc {r['rc']} {r['log']}")
    if r["rc"][1] != 0:
        return
    kontrol(f"{k}: FAIL kumesi == katalog {bek}", r["fail"] == bek, f"olculen {r['fail']}")
    if kat.get("sinir"):
        o = kat["olcut"]; deg = yol_al(r["veri"], o["yol"])
        try:
            e = esik_al(r["veri"], o["esik"]); deg = float(deg)
            pay = o.get("pay", 0) if "pay_oran" not in o else e * o["pay_oran"]
            if o["yon"] == "ust":
                ok = (e <= deg if o.get("esit_dahil") else e < deg) and deg <= e + pay
            else:
                ok = e - pay <= deg < e
        except (TypeError, ValueError):
            ok, e = False, None
        kontrol(f"{k}: sinir olcutu {o['yol']} = {deg} esigin hemen {'ustu' if o['yon'] == 'ust' else 'alti'} (esik {e})", ok, f"deger {deg}")
    for yol_, bek_ in (kat.get("neden") or {}).items():
        kontrol(f"{k}: neden {yol_} == {bek_}", yol_al(r["veri"], yol_) == bek_, str(yol_al(r["veri"], yol_)))
    if kat.get("bulgu"):
        kz = r["veri"]["KESIT"].get("kesit") or {}
        print(f"BULGU {k}: {kat['bulgu'][:160]} | kesit isim_kume {kz.get('isim_kume')} kucuk_kume {kz.get('kucuk_kume')} "
              f"mesaj_merkez_sapma_W {kz.get('mesaj_merkez_sapma_W')} | kusur {json.dumps(r['veri'].get('KUSUR'))[:200]}", flush=True)
    yol_ok = all(y.startswith("ASTROLOVE/TEMP/HAT_TAMAMLAMA_") for y in r["yuk"])
    kontrol(f"{k}: Drive yazimi yalniz ASTROLOVE/TEMP/HAT_TAMAMLAMA_ ({len(r['yuk'])} dosya)", yol_ok and len(r["yuk"]) > 0, str(r["yuk"][:5]))
    # 5 Ara (R-84-3): kusur kosusu Drive'a goruntu YAZMAZ; yazim adiminin sectigi goruntu adlari KUSUR_YAZILMAYAN.json'da (karar ayni denetlenir)
    goruntu = [y for y in r["yuk"] if not y.endswith(".json")]
    kontrol(f"{k}: kusur kosusunda Drive'a goruntu yazilmadi (R-84-3), KUSUR_YAZILMAYAN.json var", not goruntu and r["yazilmayan"] is not None, str(goruntu[:3]))
    adlar = r["yuk"] + (r["yazilmayan"] or [])
    musteri = [y for y in adlar if Path(y).name.startswith("AstroLoveArt_")]
    yk = [y for y in adlar if Path(y).name.startswith("YALNIZ_KONTROL_")]
    if bek:
        kontrol(f"{k}: FAIL kosusu cikis 1 ve 'AstroLoveArt_' ile baslayan dosya 0", r["rc"][3] == 1 and not musteri, f"rc {r['rc'][3]} {musteri[:3]}")
        if "yalniz_kontrol" in kat:
            kontrol(f"{k}: YALNIZ_KONTROL {'var' if kat['yalniz_kontrol'] else 'yok'}", bool(yk) == kat["yalniz_kontrol"], str(yk[:3]))
        else:
            kontrol(f"{k}: YALNIZ_KONTROL_ dosyasi yok", not yk, str(yk[:3]))
    else:
        kontrol(f"{k}: kusursuz kosu cikis 0, teslim + onizleme yazildi", r["rc"][3] == 0 and len(musteri) >= 2, f"rc {r['rc'][3]} {r['logY']}")
    kontrol(f"{k}: ag araci cagrilmadi", r["ag"] == "", r["ag"][:200])
    print(f"SURE {k} {r['sn']} sn; olcum {json.dumps(r['veri'].get('KUSUR'))[:300]}", flush=True)


def main():
    t0 = time.time()
    sec = [k for k in os.environ.get("TEST_KUSURLAR", "").split(",") if k] or list(KAT)
    olc = [k for k in os.environ.get("TEST_SENARYOLAR", ",".join(OLCUM)).split(",") if k]
    bilinmeyen = [k for k in sec if k not in KAT]
    assert not bilinmeyen, bilinmeyen
    tum = [("k", x) for x in sec] + [("o", x) for x in olc]   # kusurlar + senaryo olcumleri tek listede; parca j % N == i
    secilen = ci_parca.sec(tum)
    idx = [j for j, _ in secilen]
    sec = [x for j, (t, x) in secilen if t == "k"]
    olc = [x for j, (t, x) in secilen if t == "o"]
    kok = Path(os.environ.get("TEST_KOK") or tempfile.mkdtemp(prefix="o2kusur_")); kok.mkdir(parents=True, exist_ok=True)
    gerek = sorted({(KAT[k].get("gerekli") or {}).get("senaryo") or "S00" for k in sec} | set(olc))
    with ThreadPoolExecutor(min(len(gerek), int(os.environ.get("TEST_DUZ_PARALEL", "2")))) as ex:   # 3 paralel uretim 15 GB makinede bellek yetmedi
        duz = dict(zip(gerek, ex.map(lambda a: duzenek(kok, a), gerek)))
    print(f"SURE duzenekler {round(time.time() - t0)} sn", flush=True)
    with ThreadPoolExecutor(int(os.environ.get("TEST_PARALEL", "3"))) as ex:
        sonuclar = list(ex.map(lambda k: kusur_kos(kok, duz[(KAT[k].get("gerekli") or {}).get("senaryo") or "S00"], k), sec))
    for r in sonuclar:
        degerlendir(r)
    for ad in olc:                                                     # senaryo olcumu (C10 emoji, C15 isimde satir sonu)
        o = senaryo_olc(kok, duz[ad], ad); bek = SEN[ad].get("olculen_y1")
        print(f"SENARYO {ad}: {json.dumps(o)}", flush=True)
        sessiz = o["uretim"] == 0 and o["fail"] == []
        if sessiz:
            print(f"BULGU {ad}: YUKSEK: senaryo uretimden ve TUM kapilardan sessiz gecti ({SEN[ad]['aciklama'][:80]})", flush=True)
        kontrol(f"{ad}: olculen sonuc katalogdaki olculen_y1 ile ayni (gecis = bulgu suruyor)", bek is not None and {k: o[k] for k in ("uretim", "fail")} == bek, json.dumps(o))
        if o["uretim"] == 0:
            kontrol(f"{ad}: Drive yazimi yalniz ASTROLOVE/TEMP/HAT_TAMAMLAMA_, ag araci cagrilmadi", o["yol_temp"] and o["ag"] == "", json.dumps(o)[:300])
    yak = [k for k in sec if KAT[k].get("bulgu") and not KAT[k]["beklenen_fail"]]
    print(f"YAKALANMAYAN {len(yak)}: {', '.join(yak)} (K2 'yakalanmayan 0' esigi icin Merkez'e; CI bunlari bulgu olarak gecer)", flush=True)
    print(f"SURE toplam {round(time.time() - t0)} sn ({len(sec)} kusur)")
    if not os.environ.get("TEST_KOK"):
        shutil.rmtree(kok, ignore_errors=True)
    ci_parca.yaz("hat_o2_kusur", len(tum), idx, SONUC)
    print(f"SONUC: {sum(SONUC)}/{len(SONUC)} PASS")
    return 0 if all(SONUC) and SONUC else 1


if __name__ == "__main__":
    sys.exit(main())
