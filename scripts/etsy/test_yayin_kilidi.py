#!/usr/bin/env python3
"""YAYIN KILIDI testi (Serdar KARARLAR_20261218_72, Merkez KARARLAR_20261218_75). Ag yok, Etsy yok, sir yok.
u2_env_koruma.py --is-akisi-kok statik denetimi: ilani yayina alan betigi (PATCH state=active) kosan her job serdar-yayin korumasinda.
  A  depo PASS; yayina alan betik kumesi beklenen 4 betik (pod_audit sabit ithali sayilmaz).
  B  bilinen FAIL: uc is akisinin kapisiz (18 Ara main) hali + her korumayi tek tek bozan mutasyonlar + yeni korumasiz is akisi.
  C  betik kesfi: dogrudan PATCH, fonksiyon ithali (kapanis), sabit ithali, test dosyasi.
  D  uc is akisinin anlami: yazan adim / bayrak kapidaki yazim moduyla (W) ayni.
  E  kabuk: "Serdar onay sonucu" adimi gercek bash ile (yazim modu x kapi sonucu); kapi korumasi adimi u2'deki adimla birebir.
Kullanim: python3 scripts/etsy/test_yayin_kilidi.py (pyyaml gerekir)."""
import socket
import urllib.request


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok
urllib.request.urlopen = _ag_yok

import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "etsy"))
import u2_env_koruma as EK  # noqa: E402

WF = KOK / ".github" / "workflows"
UC = {"wp-listing-activate.yml": ("activate", "inputs.apply"),
      "dijital77.yml": ("dijital77", "inputs.mod == 'etkinlestir-hepsi'"),
      "pod-night.yml": ("night", "!inputs.dry_run")}
AKTIF = EK.yayina_alan_betikler(str(KOK))


def _oku(ad):
    return (WF / ad).read_text(encoding="utf-8")


def _denetle(ad, metin):
    return EK.is_akisi_denetle(ad, metin, AKTIF)


def _kapisiz(ad):
    """18 Ara main hali: kapi job'u, needs/if ve onay sonucu adimi yok."""
    t = _oku(ad)
    job, w = UC[ad]
    t = re.sub(r"  serdar-onay:\n(?:    .*\n|      .*\n|\s*\n)*?(?=  " + re.escape(job) + r":\n)", "", t)
    t = t.replace("    needs: serdar-onay\n    if: " + EK.kapili_if(w) + "\n", "")
    t = re.sub(r"      - name: Serdar onay sonucu \(yazim modunda zorunlu\)\n(?:        .*\n|          .*\n)*", "", t)
    assert "serdar-onay" not in t and "Serdar onay sonucu" not in t, ad
    return t


# ------------------------------------------------------------------ A
def test_a_depo_pass():
    assert AKTIF == {"dijital77", "pod_publish", "u2_ilan_yazici", "wp_ilan_yayinla"}, AKTIF
    aktif, n, hatalar = EK.depo_denetle(str(KOK))
    assert n > 100 and not hatalar, hatalar
    for ad in list(UC) + ["u2-ilan-yazici.yml"]:
        assert not _denetle(ad, _oku(ad)), ad
    assert EK.main(["--is-akisi-kok", str(KOK)]) == 0


# ------------------------------------------------------------------ B
def test_b_bilinen_fail():
    kotu = []
    for ad, (job, w) in UC.items():
        t = _oku(ad)
        kapisiz = _kapisiz(ad)
        muts = {
            "kapisiz (18 Ara main)": kapisiz,
            "needs yok": t.replace("    needs: serdar-onay\n", "", 1),
            "if always": t.replace("    if: " + EK.kapili_if(w) + "\n", "    if: ${{ always() }}\n", 1),
            "if kapi skipped her zaman": t.replace("(!(" + w + ") && needs.serdar-onay.result == 'skipped')",
                                                   "needs.serdar-onay.result == 'skipped'", 1),
            "kapida environment yok": t.replace("    environment: serdar-yayin\n", "", 1),
            "kapida baska environment": t.replace("    environment: serdar-yayin\n", "    environment: sosyal-onay\n", 1),
            "kapida korumasi adimi yok": t.replace("python3 scripts/etsy/u2_env_koruma.py --sahip", "true", 1),
            "kapi W farkli": t.replace("    if: ${{ " + w + " }}\n    environment: serdar-yayin\n",
                                       "    if: ${{ false }}\n    environment: serdar-yayin\n", 1),
            "kapida sir": t.replace("          SAHIP: ${{ github.repository_owner }}\n",
                                    "          SAHIP: ${{ github.repository_owner }}\n          X: ${{ secrets.ETSY_API_KEY }}\n", 1),
            "onay sonucu adimi yok": re.sub(r"      - name: Serdar onay sonucu \(yazim modunda zorunlu\)\n(?:        .*\n|          .*\n)*", "", t),
            "onay sonucu YAZIM farkli": t.replace("          YAZIM: ${{ " + w + " }}\n", "          YAZIM: ${{ false }}\n", 1),
            "onay sonucu success kontrolu yok": t.replace('[ "$ONAY" = "success" ]', '[ "$ONAY" != "x" ]', 1),
        }
        for m, mt in muts.items():
            assert mt != t, (ad, m, "mutasyon uygulanmadi")
            if not _denetle(ad, mt):
                kotu.append((ad, m))
        # bilinen FAIL mesaji (rapor icin): kapisiz hal
        h = _denetle(ad, kapisiz)
        assert len(h) == 1 and "korumasi OLMADAN" in h[0], h
    assert not kotu, f"FAIL vermesi gereken hal PASS: {kotu}"
    # yeni korumasiz is akisi (betik ve satir ici PATCH) + u2 bozulmalari
    yeni = "on: workflow_dispatch\njobs:\n  x:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: python3 scripts/etsy/pod_publish.py --apply\n"
    assert _denetle("yeni.yml", yeni)
    satir = ("on: workflow_dispatch\njobs:\n  x:\n    runs-on: ubuntu-24.04\n    steps:\n"
             "      - run: curl -X PATCH -d '{\"state\": \"active\"}' https://openapi.etsy.com/v3/application/shops/1/listings/2\n")
    assert _denetle("satir.yml", satir)
    u2 = _oku("u2-ilan-yazici.yml")
    assert _denetle("u2-ilan-yazici.yml", u2.replace("    if: ${{ inputs.mod != 'yayin' }}\n", "    if: ${{ true }}\n", 1))
    assert _denetle("u2-ilan-yazici.yml", u2.replace("    environment: serdar-yayin\n", "", 1))
    assert _denetle("u2-ilan-yazici.yml", u2.replace("python3 scripts/etsy/u2_env_koruma.py --sahip", "true", 1))
    # istisna yalniz u2 ilan job'u icin: ayni job adi baska dosyada istisna sayilmaz
    assert _denetle("baska.yml", u2)
    # CLI cikis kodu: kapisiz depo kopyasi FAIL
    tmp = Path(tempfile.mkdtemp(prefix="ykilit_"))
    try:
        shutil.copytree(KOK / "scripts" / "etsy", tmp / "scripts" / "etsy")
        (tmp / ".github" / "workflows").mkdir(parents=True)
        for ad in UC:
            (tmp / ".github" / "workflows" / ad).write_text(_kapisiz(ad), encoding="utf-8")
        assert EK.main(["--is-akisi-kok", str(tmp)]) == 1
        _, _, h = EK.depo_denetle(str(tmp))
        assert sorted(x.split(":")[0] for x in h) == sorted(UC), h
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ C
def test_c_betik_kesfi():
    tmp = Path(tempfile.mkdtemp(prefix="ykesif_"))
    try:
        d = tmp / "scripts" / "x"
        d.mkdir(parents=True)
        (d / "yayinla.py").write_text('def f(api):\n    api.patch("/shops/1/listings/2", {"state": "active"})\n', encoding="utf-8")
        (d / "cagiran.py").write_text("from yayinla import f\n", encoding="utf-8")
        (d / "zincir.py").write_text("import cagiran\n", encoding="utf-8")
        (d / "sabit.py").write_text("from yayinla import SECTION_ID, RETURN_ID  # noqa\n", encoding="utf-8")
        (d / "pasif.py").write_text('def f(api):\n    api.patch("/shops/1/listings/2", {"state": "inactive"})\n', encoding="utf-8")
        (d / "okur.py").write_text('def f(api):\n    api.get("/shops/1/listings", {"state": "active"})\n', encoding="utf-8")
        (d / "test_yayinla.py").write_text('api.patch("/x", {"state": "active"})\n', encoding="utf-8")
        assert EK.yayina_alan_betikler(str(tmp)) == {"yayinla", "cagiran", "zincir"}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    assert "pod_audit" not in AKTIF and "pod_publish" in AKTIF   # pod_audit yalniz sabit ithal eder


# ------------------------------------------------------------------ D
def _job(ad):
    d = yaml.safe_load(_oku(ad))
    return d["jobs"], d["jobs"][UC[ad][0]]


def test_d_anlam():
    for ad, (job, w) in UC.items():
        jobs, j = _job(ad)
        assert list(jobs)[0] == "serdar-onay" and jobs["serdar-onay"]["if"] == "${{ " + w + " }}", ad
        assert j["needs"] == "serdar-onay" and j["if"] == EK.kapili_if(w), ad
        assert j["steps"][0]["name"] == EK.ONAY_SONUC_AD, ad
    # wp: --apply yalniz inputs.apply true iken; W = inputs.apply
    _, j = _job("wp-listing-activate.yml")
    yaz = [a for a in j["steps"] if "wp_ilan_yayinla.py" in str(a.get("run"))]
    assert len(yaz) == 1 and 'if [ "${{ inputs.apply }}" = "true" ]; then args+=(--apply); fi' in yaz[0]["run"]
    # dijital77: --etkinlestir-hepsi yalniz if inputs.mod == 'etkinlestir-hepsi' adiminda; baska adimda yok
    _, j = _job("dijital77.yml")
    et = [a for a in j["steps"] if "--etkinlestir-hepsi" in str(a.get("run"))]
    assert len(et) == 1 and et[0]["if"] == "${{ inputs.mod == 'etkinlestir-hepsi' }}"
    # pod-night: yazim (--apply) yalniz DRY_RUN != true; DRY_RUN = inputs.dry_run || 'false' -> W = !inputs.dry_run
    _, j = _job("pod-night.yml")
    assert j["env"]["DRY_RUN"] == "${{ inputs.dry_run || 'false' }}"
    for a in j["steps"]:
        r = str(a.get("run"))
        if "pod_publish.py" in r or "pod_desc_update.py" in r:
            assert '[ "$DRY_RUN" = "true" ] && mode=--dry-run ||' in r and '"$mode"' in r, a.get("name")
    assert "schedule" not in yaml.safe_load(_oku("pod-night.yml"))[True]


# ------------------------------------------------------------------ E
def _bash():
    for b in (shutil.which("bash"), r"C:\Program Files\Git\bin\bash.exe"):
        if b and "system32" not in b.lower() and Path(b).exists():
            return b
    raise AssertionError("bash yok")


def test_e_kabuk():
    u2 = yaml.safe_load(_oku("u2-ilan-yazici.yml"))["jobs"]["yayin"]["steps"]
    u2_kor = [a for a in u2 if EK.ENV_ADIM_ANAHTAR in str(a.get("name"))][0]
    kotu = []
    for ad, (job, w) in UC.items():
        jobs, j = _job(ad)
        kor = [a for a in jobs["serdar-onay"]["steps"] if EK.ENV_ADIM_ANAHTAR in str(a.get("name"))][0]
        assert kor["run"] == u2_kor["run"] and kor["env"] == u2_kor["env"] and kor["name"] == u2_kor["name"], ad
        adim = j["steps"][0]["run"]
        for yazim, onay, bek in (("true", "success", 0), ("true", "skipped", 1), ("true", "failure", 1), ("true", "cancelled", 1),
                                 ("true", "", 1), ("false", "skipped", 0), ("false", "success", 0), ("", "success", 1),
                                 ("evet", "success", 1)):
            e = dict(os.environ, YAZIM=yazim, ONAY=onay)
            r = subprocess.run([_bash(), "-e", "-c", adim], env=e, capture_output=True, text=True, timeout=60)
            if (r.returncode == 0) != (bek == 0):
                kotu.append((ad, yazim, onay, r.returncode, r.stdout[-200:]))
    assert not kotu, kotu


if __name__ == "__main__":
    n = 0
    for ad, f in sorted((k, v) for k, v in globals().items() if k.startswith("test_") and callable(v)):
        f()
        n += 1
        print(f"PASS {ad}")
    print(f"test_yayin_kilidi: {n}/{n} PASS")
