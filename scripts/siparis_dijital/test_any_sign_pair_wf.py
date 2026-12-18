#!/usr/bin/env python3
"""any-sign-pair.yml + any_sign_pair.py yeni bayraklari testleri (U2, 18 Ara 2026). AG KAPALI (soket bastan; alt surec araclari sahte:
rclone / python3 / venv python PATH'e konan ya da yola yazilan sahte betikler; emsal test_kolye_pazar.py:73-85). Etsy / Drive / musteri yok.
Kapsam:
  A yml yapisi: yalniz workflow_dispatch, zamanlama / concurrency yok, permissions {contents: read, actions: read}, girdiler yalniz env:
    (run: icinde ${{ inputs / github.event }} yok), adim sirasi config -> kurulum -> kilit -> token -> Etsy okuma(+ token geri yazimi) ->
    onbellek -> uretim, timeout >= 120 + 30; Etsy yazim cagrisi (post / put / patch / delete / createReceiptShipment) yml'de yok.
  B ETSY'YE YAZMA YOK: any_sign_pair / any_sign_uretim / burc_normalize kaynaginda yazim cagrisi yok; etsy_receiptler sahte istemciyle
    (GET disi her yontem AssertionError) tarama GET /shops/{shop}/receipts, tek mod GET /shops/{shop}/receipts/{id} (gun siniri yok);
    tek modda bulunamayan / ilan disi receipt ::error + cikis 1; --ozet-yaz musteri kimligi yazmaz.
  C kabuk adimlari (is akisinin bash'i ile, gercek metin yml'den): girdi kapisi (bilinen PASS: tara / rakam; bilinen FAIL: harf, bos, satir
    sonu, komut ikamesi, 13 hane, kuru=yes), config kapisi (bos -> bos=true + notice; dolu -> false; bozuk -> FAIL), Etsy okuma adimi (tek
    modda --receipt-id, token geri yazimi her durumda denenir, okuma FAIL -> kirmizi), onbellek adimi (bos liste -> cagri yok; bicim disi
    cift -> FAIL), uretim adimi (kuru -> --kuru; --sir-json her zaman).
  D sir taramasi: NOT dosyasinda token degeri -> receipt yuklenmez (HATA); temiz -> yuklenir + _TAMAM. _HATA/<r>_UYARI da taranir (k5).
  Girdi: receipt_id env'de degil, GITHUB_EVENT_PATH olay dosyasindan (#195 O1).
Cikis: 0 PASS, 1 FAIL. Son satir "N/N PASS".
"""
import contextlib
import io
import json
import os
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import textwrap
import traceback
import types
from pathlib import Path

BURADA = Path(__file__).resolve().parent
KOK = BURADA.parents[1]
YML = KOK / ".github" / "workflows" / "any-sign-pair.yml"
sys.path.insert(0, str(BURADA))


def _ag_yok(*a, **k):
    raise AssertionError("TEST AGI KAPALI")


socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok

import yaml  # noqa: E402

import any_sign_pair as A  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="test_asp_wf_"))
BASH = shutil.which("bash")
TESTLER = []


def test(f):
    TESTLER.append(f)
    return f


def wf():
    d = yaml.safe_load(YML.read_text(encoding="utf-8"))
    on = d.get("on", d.get(True))
    return d, on, d["jobs"]["any-sign-pair"]["steps"]


def adim(ad_parca):
    s = [x for x in wf()[2] if ad_parca in (x.get("name") or "")]
    assert len(s) == 1, ad_parca
    return s[0]


def rc(no, lid, degerler, ek=None):
    return dict({"receipt_id": no, "name": "TEST ALICI", "buyer_email": "x@example.invalid", "first_line": "adres",
                 "transactions": [{"listing_id": int(lid), "sku": "", "quantity": 1,
                                   "variations": [{"formatted_name": a, "formatted_value": v} for a, v in degerler]}]}, **(ek or {}))


# ---------------------------------------------------------------- A yml
@test
def a_yml_yapisi():
    d, on, adimlar = wf()
    assert set(on) == {"workflow_dispatch"}, on
    assert set(on["workflow_dispatch"]["inputs"]) == {"receipt_id", "kuru"}
    assert on["workflow_dispatch"]["inputs"]["kuru"]["default"] is True
    assert d["permissions"] == {"contents": "read", "actions": "read"}
    assert "concurrency" not in d and "concurrency" not in d["jobs"]["any-sign-pair"]
    assert d["jobs"]["any-sign-pair"]["timeout-minutes"] >= 150
    metin = YML.read_text(encoding="utf-8")
    for s in adimlar:
        run = s.get("run") or ""
        assert "${{" not in run, f"run icinde ifade: {s.get('name')}"            # girdiler ve sirlar yalniz env:
    assert len(re.findall(r"\$\{\{\s*inputs\.", metin)) == 1 and "github.event.inputs" not in metin
    for s in adimlar:                                   # #195 O1: receipt_id hicbir adimin env'inde yok (env loga duser)
        for k, v in (s.get("env") or {}).items():
            assert "receipt" not in f"{k} {v}".lower(), (s.get("name"), k)
    assert "RECEIPT_ID" not in metin and "GITHUB_EVENT_PATH" in adim("Girdi kapisi")["run"] and "GITHUB_EVENT_PATH" in adim("Etsy okuma")["run"]
    ad = [s.get("name") or s.get("uses") for s in adimlar]
    sira = [next(i for i, x in enumerate(ad) if k in x) for k in
            ("Girdi kapisi", "actions/checkout", "Config kapisi", "Kurulum", "Etsy kilidi", "Etsy token", "Etsy okuma", "Sembol onbellegi",
             "PDF uretimi", "Temizlik")]
    assert sira == sorted(sira), ad
    assert "kilit_bekle.py" in adim("Etsy kilidi")["run"] and adim("Etsy kilidi")["env"]["GH_TOKEN"] == "${{ github.token }}"
    assert "token_geri_yaz.sh" in adim("Etsy okuma")["run"]
    for s in adimlar[adimlar.index(adim("Config kapisi")) + 1:-1]:
        assert "steps.config.outputs.bos == 'false'" in s.get("if", ""), s.get("name")          # config bos -> hicbiri kosmaz
    assert adim("Temizlik")["if"] == "${{ always() }}"
    assert not re.search(r"createReceiptShipment|\.(post|put|patch|delete)\(|-X\s*(POST|PUT|PATCH|DELETE)|api\.etsy\.com", metin, re.I)


# ---------------------------------------------------------------- B Etsy'ye yazma yok
@test
def b_kaynakta_etsy_yazimi_yok():
    for f in ("any_sign_pair.py", "any_sign_uretim.py", "burc_normalize.py"):
        t = (BURADA / f).read_text(encoding="utf-8")
        assert not re.search(r"\.(post|put|patch|delete|post_file|_call)\s*\(|createReceiptShipment|requests\.", t), f


class SahteEtsy:
    cagri = []

    def __init__(self, store):
        self.remaining = 5000

    def get(self, path, params=None, ok404=False):
        SahteEtsy.cagri.append(("GET", path, dict(params or {})))
        m = re.fullmatch(r"/shops/39729443/receipts/([0-9]+)", path)
        if m:                                                     # tek receipt: bulunamazsa 404 (ok404 -> None, yoksa hata)
            for r in SahteEtsy.veri:
                if str(r["receipt_id"]) == m.group(1):
                    return dict(r)
            assert ok404, "404 ok404'suz"
            return None
        assert path == "/shops/39729443/receipts", path
        return dict(count=len(SahteEtsy.veri), results=list(SahteEtsy.veri))

    def __getattr__(self, ad):                                    # GET disi her yontem (post / put / patch / delete / _call ...) FAIL
        raise AssertionError(f"Etsy yazim / ham cagri denendi: {ad}")


class SahteStore:
    def __init__(self, *a):
        self.yazildi = False

    def needs_refresh(self):
        return False

    def write(self):
        SahteStore.yazildi = True


@contextlib.contextmanager
def sahte_etsy(veri):
    eski = sys.modules.get("etsy_common")
    sys.modules["etsy_common"] = types.SimpleNamespace(Etsy=SahteEtsy, TokenStore=SahteStore)
    SahteEtsy.cagri, SahteEtsy.veri, SahteStore.yazildi = [], veri, False
    env = {"TOKEN_FILE": str(TMP / "tok.json"), "ETSY_API_KEY": "k", "ETSY_SHARED_SECRET": "s", "ETSY_SHOP_ID": "39729443"}
    eski_env = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        yield
    finally:
        if eski is None:
            sys.modules.pop("etsy_common", None)
        else:
            sys.modules["etsy_common"] = eski
        for k, v in eski_env.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def config(ilanlar):
    p = TMP / f"config_{len(list(TMP.glob('config_*')))}.json"
    p.write_text(json.dumps({"ilanlar": ilanlar}), encoding="utf-8")
    return str(p)


@test
def b_etsy_yalniz_get_ve_ozet():
    veri = [rc(9000000001, 1111111111, [("Your sign", "Scorpio"), ("Partner's sign", "Pisces")]),
            rc(9000000002, 3333333333, [("Size", "8x10")]),                                   # ilan disi
            rc(9000000003, 2222222222, [("Your sign", "Leo"), ("Partner's sign", "Leo")])]
    cfg = config({"1111111111": "G1", "2222222222": "G2"})
    oz, cf = TMP / "ozet.json", TMP / "ciftler.txt"
    with sahte_etsy(veri), contextlib.redirect_stdout(io.StringIO()) as o:
        r = A.main(["--etsy", "--config", cfg, "--ozet-yaz", str(oz), "--ciftler-yaz", str(cf)])
    assert r == 0, o.getvalue()
    assert [c[0] for c in SahteEtsy.cagri] == ["GET"] and SahteEtsy.cagri[0][1] == "/shops/39729443/receipts"
    p = SahteEtsy.cagri[0][2]
    assert p["was_paid"] == "true" and p["was_shipped"] == "false" and p["was_canceled"] == "false"
    assert SahteStore.yazildi                                                                  # token yazildi (geri yazim icin)
    d = json.loads(oz.read_text(encoding="utf-8"))
    assert [x["receipt_id"] for x in d] == [9000000001, 9000000003]
    ham = oz.read_text(encoding="utf-8")
    assert "TEST ALICI" not in ham and "example.invalid" not in ham and "adres" not in ham      # musteri kimligi yok
    assert cf.read_text(encoding="utf-8").split() == ["LEO_LEO", "PISCES_SCORPIO"]
    # --receipt-id: tek GET /receipts/{id} (gun siniri / min_created yok, #195 O2), yalniz o
    with sahte_etsy(veri), contextlib.redirect_stdout(io.StringIO()):
        assert A.main(["--etsy", "--config", cfg, "--receipt-id", "9000000003", "--ozet-yaz", str(oz)]) == 0
    assert SahteEtsy.cagri == [("GET", "/shops/39729443/receipts/9000000003", {})], SahteEtsy.cagri
    assert [x["receipt_id"] for x in json.loads(oz.read_text(encoding="utf-8"))] == [9000000003]
    # bilinen FAIL (#195 O2): tek modda bulunamayan (404) ya da ilan disi receipt -> ::error + cikis 1, no basilmaz, ozet yazilmaz
    for no, neden in (("9000000099", "bulunamadi"), ("9000000002", "kalem icermiyor")):
        for ek in (["--ozet-yaz", str(TMP / f"oz_{no}.json")], ["--kuru"]):
            with sahte_etsy(veri), contextlib.redirect_stdout(io.StringIO()) as o:
                r = A.main(["--etsy", "--config", cfg, "--receipt-id", no] + ek)
            assert r == 1 and "::error title=ANY SIGN PAIR::" in o.getvalue() and neden in o.getvalue(), (no, ek, o.getvalue())
            assert no not in o.getvalue() and not (TMP / f"oz_{no}.json").exists()
    # bilinen FAIL: --receipt-id --etsy'siz ya da rakam disi; --ozet-yaz --etsy'siz
    with contextlib.redirect_stdout(io.StringIO()):
        assert A.main(["--receipt-json", str(oz), "--config", cfg, "--receipt-id", "1"]) == 2
        assert A.main(["--etsy", "--config", cfg, "--receipt-id", "12a"]) == 2
        assert A.main(["--receipt-json", str(oz), "--config", cfg, "--ozet-yaz", str(TMP / "x.json")]) == 2
    # sahte istemcinin kendisi FAIL verebiliyor (zayif test degil): GET disi cagri yakalanir
    try:
        SahteEtsy(None).post("/x", {})
        raise SystemExit("sahte istemci post'u yakalamadi")
    except AssertionError:
        pass


@test
def b_config_bos_etsy_yok():
    with sahte_etsy([]), contextlib.redirect_stdout(io.StringIO()) as o:
        assert A.main(["--etsy", "--config", config({}), "--ozet-yaz", str(TMP / "bos.json")]) == 0
    assert SahteEtsy.cagri == [] and "config bos" in o.getvalue()


# ---------------------------------------------------------------- C kabuk adimlari
def kos(betik, env=None, cwd=None, yol_ek=None):
    e = {k: v for k, v in os.environ.items() if not k.startswith(("GITHUB_", "RECEIPT", "MOD", "KURU"))}
    gh = TMP / f"gh_{len(list(TMP.glob('gh_*')))}"
    gh.mkdir()
    for f in ("GITHUB_ENV", "GITHUB_OUTPUT"):
        (gh / f).write_text("", encoding="utf-8")
        e[f] = str(gh / f).replace("\\", "/")
    if yol_ek:
        e["PATH"] = str(yol_ek) + os.pathsep + e["PATH"]
    e.update(env or {})
    b = gh / "adim.sh"
    b.write_bytes(betik.replace("\r\n", "\n").encode("utf-8"))
    r = subprocess.run([BASH, "-e", str(b)], capture_output=True, text=True, env=e, cwd=cwd, encoding="utf-8")
    oku = lambda f: (gh / f).read_text(encoding="utf-8")  # noqa: E731
    return r, oku("GITHUB_ENV"), oku("GITHUB_OUTPUT")


def olay(receipt, eksik=False):
    """workflow_dispatch olay dosyasi (GITHUB_EVENT_PATH); receipt_id env'den degil buradan okunur (#195 O1)."""
    p = TMP / f"olay_{len(list(TMP.glob('olay_*')))}.json"
    p.write_text(json.dumps({"inputs": {} if eksik else {"receipt_id": receipt, "kuru": "true"}}), encoding="utf-8")
    return str(p).replace("\\", "/")


@test
def c_girdi_kapisi():
    run = adim("Girdi kapisi")["run"]
    r, env, _ = kos(run, {"GITHUB_EVENT_PATH": olay("tara"), "GIRDI_KURU": "true"}, yol_ek=PYBIN)
    assert r.returncode == 0 and "MOD=tara" in env and "KURU=true" in env and "RECEIPT" not in env, (r.stderr, env)
    assert "::add-mask::" not in r.stdout
    r, env, _ = kos(run, {"GITHUB_EVENT_PATH": olay("9000000001"), "GIRDI_KURU": "false"}, yol_ek=PYBIN)
    assert r.returncode == 0 and "MOD=tek" in env and "KURU=false" in env, (r.stderr, env)
    assert "9000000001" not in env and "RECEIPT" not in env                                            # GITHUB_ENV'e no yazilmaz
    assert "::add-mask::9000000001" in r.stdout and r.stdout.index("::add-mask::") == 0               # maske ILK cikti
    for kotu, kuru in (("12a", "true"), ("", "true"), ("tara\n1", "true"), ("1\r", "true"), ("123\n", "true"), ("$(id)", "true"),
                       ("1" * 13, "true"), ("1234", "true"), (9000000001, "true"), ("TARA", "true"), (" 123", "true"), ("123 ", "true"), (None, "true"), (["1"], "true"),
                       ("123", "yes"), ("123", "")):
        r, env, _ = kos(run, {"GITHUB_EVENT_PATH": olay(kotu), "GIRDI_KURU": kuru}, yol_ek=PYBIN)
        assert r.returncode != 0 and "MOD=" not in env, (kotu, kuru, r.stdout, r.stderr)
        k = kotu.strip() if isinstance(kotu, str) else ""
        assert "::add-mask::" not in r.stdout and (len(k) < 3 or k not in r.stdout + r.stderr), "deger basildi"
    for ev in (olay("1", eksik=True), str(TMP / "yok.json").replace("\\", "/")):                    # girdi yok / olay dosyasi yok
        r, env, _ = kos(run, {"GITHUB_EVENT_PATH": ev, "GIRDI_KURU": "true"}, yol_ek=PYBIN)
        assert r.returncode != 0 and "MOD=" not in env, ev


def kopya_kok(ilanlar_metni):
    k = TMP / f"kok_{len(list(TMP.glob('kok_*')))}"
    shutil.copytree(BURADA, k / "scripts" / "siparis_dijital", ignore=shutil.ignore_patterns("__pycache__", "_onbellek"))
    (k / "config").mkdir()
    (k / "config" / "any_sign_pair_ilanlar.json").write_text(ilanlar_metni, encoding="utf-8")
    (k / "scripts" / "etsy").mkdir()
    shutil.copy2(KOK / "scripts" / "etsy" / "token_geri_yaz.sh", k / "scripts" / "etsy" / "token_geri_yaz.sh")
    return k


@test
def c_config_kapisi():
    run = adim("Config kapisi")["run"]
    r, _, out = kos(run, cwd=kopya_kok(json.dumps({"ilanlar": {}})), yol_ek=PYBIN)
    assert r.returncode == 0 and "bos=true" in out and "::notice title=ANY SIGN PAIR::" in r.stdout, (r.stdout, r.stderr)
    r, _, out = kos(run, cwd=kopya_kok(json.dumps({"ilanlar": {"1111111111": "G1"}})), yol_ek=PYBIN)
    assert r.returncode == 0 and "bos=false" in out, (r.stdout, r.stderr)
    r, _, out = kos(run, cwd=kopya_kok(json.dumps({"ilanlar": {"abc": "G9"}})), yol_ek=PYBIN)
    assert r.returncode != 0 and "bos=" not in out
    r, _, out = kos(run, cwd=kopya_kok("{bozuk"), yol_ek=PYBIN)
    assert r.returncode != 0 and "bos=" not in out


def sahte_arac(d, ad, govde):
    d.mkdir(parents=True, exist_ok=True)
    p = d / ad
    p.write_text("#!/usr/bin/env bash\n" + textwrap.dedent(govde), encoding="utf-8", newline="\n")
    p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return p


@test
def c_etsy_okuma_adimi():
    run = adim("Etsy okuma")["run"]
    for mod, rid, py_rc, rclone_rc, beklenen_rc in (("tek", "9000000001", 0, 0, 0), ("tara", "tara", 0, 0, 0), ("tara", "tara", 1, 0, 1),
                                                     ("tara", "tara", 0, 1, 1), ("tek", "tara", 0, 0, 1), ("tara", "9000000001", 0, 0, 1),
                                                     ("", "tara", 0, 0, 1), ("tek", "12a", 0, 0, 1)):
        kok = kopya_kok("{}")
        (kok / "_work").mkdir()
        (kok / "_work" / "ETSY_TOKEN.json").write_text("{}", encoding="utf-8")
        (kok / "_work" / "ETSY_TOKEN.json.updated").write_text("1", encoding="utf-8")
        arac = TMP / f"arac_{len(list(TMP.glob('arac_*')))}"
        log = arac / "log.txt"
        sahte_arac(arac, "python3", f"""
            [ "$1" = "-c" ] && exec "{Path(sys.executable).as_posix()}" "$@"     # adimin girdi okuyucusu gercek python
            echo "python3 $*" >> "{log.as_posix()}"
            prev=""; for a in "$@"; do [ "$prev" = "--ozet-yaz" ] && echo '[]' > "$a"; [ "$prev" = "--ciftler-yaz" ] && echo "" > "$a"; prev="$a"; done
            exit {py_rc}
        """)
        sahte_arac(arac, "rclone", f'echo "rclone $*" >> "{log.as_posix()}"; exit {rclone_rc}\n')
        sahte_arac(arac, "sleep", "exit 0\n")
        r, _, _ = kos(run, {"MOD": mod, "GITHUB_EVENT_PATH": olay(rid)}, cwd=kok, yol_ek=arac)
        L = log.read_text(encoding="utf-8") if log.exists() else ""
        assert (r.returncode == 0) == (beklenen_rc == 0), (mod, rid, py_rc, rclone_rc, r.stdout, r.stderr)
        if beklenen_rc == 0 and mod == "tek":
            assert "--receipt-id 9000000001" in L and "--etsy" in L and "::add-mask::9000000001" in r.stdout
        if mod == "tara" and rid == "tara":
            assert "--receipt-id" not in L and "--ozet-yaz _work/ozet.json" in L
            assert "rclone copyto _work/ETSY_TOKEN.json gdrive:ASTROLOVE/TEMP/ETSY_TOKEN.json" in L       # okuma FAIL olsa da geri yazim
        if (mod, rid) in (("tek", "tara"), ("tara", "9000000001"), ("", "tara"), ("tek", "12a")):     # uyusmazlik / MOD bos / bicim
            assert "python3" not in L and "12a" not in r.stdout + r.stderr


@test
def c_onbellek_ve_uretim_adimi():
    run_o = adim("Sembol onbellegi")["run"]
    run_u = adim("PDF uretimi")["run"]
    arac = TMP / "arac_ou"
    log = arac / "log.txt"
    vp = sahte_arac(arac, "vpython", f'echo "vpython $*" >> "{log.as_posix()}"\n')
    sahte_arac(arac, "python3", f'echo "python3 $*" >> "{log.as_posix()}"\n')
    run_o = run_o.replace("/tmp/vd/bin/python", vp.as_posix())
    kok = TMP / "kok_ou"
    (kok / "_work").mkdir(parents=True)
    for icerik, ok, cagri in (("\n", True, False), ("PISCES_SCORPIO LEO_LEO\n", True, True), ("PISCES_SCORPIO pisces;rm\n", False, False)):
        (kok / "_work" / "ciftler.txt").write_text(icerik, encoding="utf-8", newline="\n")
        if log.exists():
            log.unlink()
        r, _, _ = kos(run_o, cwd=kok, yol_ek=arac)
        assert (r.returncode == 0) == ok, (icerik, r.stderr)
        L = log.read_text(encoding="utf-8") if log.exists() else ""
        assert ("--cift PISCES_SCORPIO LEO_LEO" in L) == cagri and ("--onbellek /tmp/sembol_onbellek" in L) == cagri, L
    for kuru, var in (("true", True), ("false", False), ("", True)):
        if log.exists():
            log.unlink()
        r, _, _ = kos(run_u, {"KURU": kuru}, cwd=kok, yol_ek=arac)
        L = log.read_text(encoding="utf-8")
        assert r.returncode == 0 and ("--kuru" in L) == var and "--sir-json _work/ETSY_TOKEN.json" in L, (kuru, L)
        assert "--receipt-json _work/ozet.json" in L and "--hedef gdrive:ASTROLOVE/SIPARIS_DIJITAL" in L


# ---------------------------------------------------------------- D sir taramasi
def sahte_uretici(urun, cift, alt):
    Path(alt).mkdir(parents=True, exist_ok=True)
    p = Path(alt) / f"{urun}_{cift}.pdf"
    p.write_bytes(b"%PDF-1.4 sahte\n")
    return [p]


@test
def d_sir_taramasi():
    tok = TMP / "tok_sir.json"
    sir = "SAHTE_REFRESH_TOKEN_0123456789"
    tok.write_text(json.dumps({"refresh_token": sir}), encoding="utf-8")
    ilan = {"1111111111": "G1"}
    hedef = A.Hedef(str(TMP / "drive"))
    temiz = rc(9000000011, 1111111111, [("Your sign", "Scorpio"), ("Partner's sign", "Pisces")])
    kirli = rc(9000000012, 1111111111, [("Your sign", "Scorpio"), ("Partner's sign", f"Pisces {sir}")])
    with contextlib.redirect_stdout(io.StringIO()):
        s1 = A.isle([temiz], ilan, hedef, simdi=1797552000.0, uretici=sahte_uretici, sir_json=str(tok))
    assert s1["hazir"] == 1 and (TMP / "drive" / "9000000011" / "_TAMAM.txt").is_file(), s1
    # kirli: degerde sir -> normalizasyon UYARI olsa da UYARI dosyasi alicinin yazdigini icerir -> tarama yakalar, yukleme yok
    with contextlib.redirect_stdout(io.StringIO()):
        s2 = A.isle([kirli], ilan, hedef, simdi=1797552000.0, uretici=sahte_uretici, sir_json=str(tok))
    assert s2["hata"] == 1 and not (TMP / "drive" / "9000000012").exists(), s2
    assert (TMP / "drive" / "_HATA" / "9000000012_UYARI_SERDAR.txt").is_file()
    assert sir not in (TMP / "drive" / "_HATA" / "9000000012_UYARI_SERDAR.txt").read_text(encoding="utf-8")


class HataHedef(A.Hedef):
    """var_mi HedefHatasi atar (mesaj = verilen metin) -> isle except yolu _HATA/<r>_UYARI yazar."""
    mesaj = ""

    def var_mi(self, r):
        raise A.HedefHatasi(HataHedef.mesaj)


@test
def d_hata_uyari_sir_taramasi_k5():
    tok = TMP / "tok_k5.json"
    sir = "SAHTE_REFRESH_TOKEN_K5_987654321"
    tok.write_text(json.dumps({"refresh_token": sir}), encoding="utf-8")
    ilan = {"1111111111": "G1"}
    kayit = rc(9000000021, 1111111111, [("Your sign", "Scorpio"), ("Partner's sign", "Pisces")])
    uyari = lambda kok: Path(kok) / "_HATA" / "9000000021_UYARI_SERDAR.txt"  # noqa: E731
    # kirli + sir_json: UYARI dosyasi taramadan gecemez -> YAZILMAZ
    HataHedef.mesaj = f"drive hatasi {sir}"
    k1 = TMP / "drive_k5a"
    with contextlib.redirect_stdout(io.StringIO()) as o:
        s = A.isle([kayit], ilan, HataHedef(str(k1)), simdi=1797552000.0, uretici=sahte_uretici, sir_json=str(tok))
    assert s["hata"] == 1 and not uyari(k1).exists() and "UYARI dosyasi da yazilamadi" in o.getvalue() and sir not in o.getvalue()
    # ayni hata sir_json'suz: dosya yazilir ve siri icerir (tarama olmasa sizinti olurdu: test FAIL verebilir)
    k2 = TMP / "drive_k5b"
    with contextlib.redirect_stdout(io.StringIO()):
        A.isle([kayit], ilan, HataHedef(str(k2)), simdi=1797552000.0, uretici=sahte_uretici)
    assert uyari(k2).is_file() and sir in uyari(k2).read_text(encoding="utf-8")
    # temiz hata + sir_json: taramadan gecer, yazilir
    HataHedef.mesaj = "drive hatasi gecici"
    k3 = TMP / "drive_k5c"
    with contextlib.redirect_stdout(io.StringIO()):
        A.isle([kayit], ilan, HataHedef(str(k3)), simdi=1797552000.0, uretici=sahte_uretici, sir_json=str(tok))
    assert uyari(k3).is_file() and "gecici" in uyari(k3).read_text(encoding="utf-8")


PYBIN = None


def main():
    global PYBIN
    PYBIN = TMP / "pybin"                                     # adimlar 'python3' cagirir: bu yorumlayiciya yonlendir
    sahte_arac(PYBIN, "python3", f'exec "{Path(sys.executable).as_posix()}" "$@"\n')
    gecen = 0
    for t in TESTLER:
        try:
            t()
            gecen += 1
            print(f"PASS {t.__name__}")
        except Exception:
            print(f"FAIL {t.__name__}")
            traceback.print_exc()
    print(f"{gecen}/{len(TESTLER)} PASS")
    shutil.rmtree(TMP, ignore_errors=True)
    return 0 if gecen == len(TESTLER) else 1


if __name__ == "__main__":
    sys.exit(main())
