#!/usr/bin/env python3
"""Etsy sirlari environment testi (KARARLAR_20261219_13; scripts/etsy/etsy_ortam.py, docs/SECRETS.md). Ag yok, Etsy yok, sir yok.
  A  depo PASS: Etsy sirrina erisen her job `etsy` ya da `serdar-yayin` environment'inda; tek istisna etsy-secret-gecis (env'siz).
  B  bilinen FAIL: env'siz job, baska / bilinmeyen environment, is akisi duzeyi env'deki sir, dinamik sir erisimi, yeniden kullanilan
     is akisi, istisnaya environment; gercek is akislarindan satir silinince FAIL; CLI cikis 1.
  C  ekle(): yalniz satir ekler (cok satirli runs-on, tirnakli job adi, yorum satiri), mevcut environment'a dokunmaz, ikinci kosu 0.
  D  yayin kilidi ile uyum: u2-ilan-yazici `ilan` istisna job'u env'siz ya da `etsy` ile PASS; serdar-yayin / sosyal-onay ile FAIL.
Kullanim: python3 scripts/etsy/test_etsy_ortam.py (pyyaml gerekir)."""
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

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(KOK, "scripts", "etsy"))
import etsy_ortam as eo  # noqa: E402
import u2_env_koruma as uk  # noqa: E402

WF = os.path.join(KOK, ".github", "workflows")


def _oku(ad):
    with open(os.path.join(WF, ad), encoding="utf-8", newline="") as fh:
        return fh.read()


def _job(env="", sir="ETSY_API_KEY", ek=""):
    return ("on: workflow_dispatch\njobs:\n  x:\n    runs-on: ubuntu-24.04\n" + env + ek
            + "    steps:\n      - run: echo a\n        env:\n          K: ${{ secrets." + sir + " }}\n")


def test_a_depo_pass():
    hatalar, sayac, _ = eo.depo_denetle(KOK)
    assert not hatalar, hatalar
    assert sayac.get("etsy", 0) >= 170 and sayac.get("serdar-yayin") == 1 and sayac.get("None") == 1, sayac
    assert set(sayac) == {"etsy", "serdar-yayin", "None"}, sayac
    _, joblar = eo.is_akisi_denetle("etsy-secret-gecis.yml", _oku("etsy-secret-gecis.yml"))
    assert joblar == [("gecis", None)], joblar
    _, joblar = eo.is_akisi_denetle("u2-ilan-yazici.yml", _oku("u2-ilan-yazici.yml"))
    assert sorted(joblar) == [("ilan", "etsy"), ("yayin", "serdar-yayin")], joblar
    r = subprocess.run([sys.executable, os.path.join(KOK, "scripts", "etsy", "etsy_ortam.py"), "--kok", KOK],
                       capture_output=True, text=True)
    assert r.returncode == 0 and "hata 0 PASS" in r.stdout, r.stdout + r.stderr


def test_b_bilinen_fail():
    pass_ornek = {
        "etsy": _job("    environment: etsy\n"),
        "dict etsy": _job("    environment:\n      name: etsy\n"),
        "serdar-yayin": _job("    environment: serdar-yayin\n"),
        "sirsiz job": _job("", sir="RCLONE_CONF_B64"),
        "gecis gecici adlari (kelime siniri)": _job("", sir="ETSY_SHARED_SECRET_YENI"),
    }
    for ad, m in pass_ornek.items():
        h, _ = eo.is_akisi_denetle("t.yml", m)
        assert not h, (ad, h)
    fail_ornek = {
        "env yok API_KEY": _job(""),
        "env yok SHARED_SECRET": _job("", sir="ETSY_SHARED_SECRET"),
        "env yok SHOP_ID": _job("", sir="ETSY_SHOP_ID"),
        "sosyal-onay": _job("    environment: sosyal-onay\n"),
        "bilinmeyen env": _job("    environment: etsy-test\n"),
        "dict baska ad": _job("    environment:\n      name: etsyx\n"),
        "is akisi duzeyi env": "on: workflow_dispatch\nenv:\n  K: ${{ secrets.ETSY_API_KEY }}\njobs:\n  x:\n"
                               "    runs-on: ubuntu-24.04\n    steps:\n      - run: echo a\n",
        "dinamik secrets[]": _job("    environment: etsy\n").replace("secrets.ETSY_API_KEY", "secrets['ETSY_API_KEY']") + "# secrets.ETSY_API_KEY\n",
        "toJSON(secrets)": _job("    environment: etsy\n", ek="    env:\n      T: ${{ toJSON(secrets) }}\n"),
        "yeniden kullanilan is akisi": "on: workflow_dispatch\njobs:\n  x:\n    uses: ./.github/workflows/a.yml\n"
                                        "    secrets:\n      K: ${{ secrets.ETSY_API_KEY }}\n",
        "kucuk harf sir adi": _job("", sir="etsy_api_key"),
        "karisik harf sir adi": _job("    environment: sosyal-onay\n", sir="Etsy_Shared_Secret"),
        "secrets: inherit": "on: workflow_dispatch\njobs:\n  x:\n    uses: ./.github/workflows/a.yml\n    secrets: inherit\n",
        "bozuk YAML": "on: [\njobs:\n  x: ${{ secrets.ETSY_API_KEY }}\n",
        "cok belgeli YAML": _job("    environment: etsy\n") + "---\n" + _job(""),
        "tek tirnak / satir ici": "on: workflow_dispatch\njobs:\n  x:\n    runs-on: ubuntu-24.04\n    steps:\n"
                                  "      - run: 'K=${{ secrets.ETSY_SHARED_SECRET }} python3 a.py'\n",
    }
    beklenen = {"dinamik secrets[]": "dinamik", "toJSON(secrets)": "dinamik", "yeniden kullanilan is akisi": "yeniden kullanilan",
                "secrets: inherit": "inherit", "bozuk YAML": "YAML okunamadi", "cok belgeli YAML": "YAML okunamadi"}
    for ad, m in fail_ornek.items():
        h, _ = eo.is_akisi_denetle("t.yml", m)
        assert h and all(beklenen.get(ad, "") in " | ".join(h) for _ in [0]), (ad, h)
    # istisna job'una environment verilirse FAIL (repo duzeyi sirri yazar; uyarlama ayri PR)
    g = _oku("etsy-secret-gecis.yml")
    m = re.search(r"^(\s+)runs-on: .*$", g, re.M)
    h, _ = eo.is_akisi_denetle("etsy-secret-gecis.yml", g[:m.end()] + "\n" + m.group(1) + "environment: etsy" + g[m.end():])
    assert h and "istisna" in h[0], h
    # gercek is akislarindan environment satiri silinince FAIL (siparis, okuma, yazim, u2 ilan)
    for ad in ("pod-order-router.yml", "siparis-kisisel-oku.yml", "seo-live-snapshot.yml", "dijital77.yml", "u2-ilan-yazici.yml"):
        t = _oku(ad)
        s = re.sub(r"^ +environment: etsy\b.*\n", "", t, count=1, flags=re.M)
        assert s != t, ad
        h, _ = eo.is_akisi_denetle(ad, s)
        assert h, ad
        h, _ = eo.is_akisi_denetle(ad, t.replace("environment: etsy ", "environment: sosyal-onay ", 1))
        assert h, ad
    # CLI: bozuk depo kopyasinda cikis 1
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, ".github", "workflows"))
        shutil.copy(os.path.join(WF, "pod-order-router.yml"), os.path.join(d, ".github", "workflows"))
        with open(os.path.join(d, ".github", "workflows", "yeni.yml"), "w", encoding="utf-8") as fh:
            fh.write(_job(""))
        r = subprocess.run([sys.executable, os.path.join(KOK, "scripts", "etsy", "etsy_ortam.py"), "--kok", d],
                           capture_output=True, text=True)
        assert r.returncode == 1 and "FAIL yeni.yml:x" in r.stdout and "pod-order-router" not in r.stdout.split("FAIL", 1)[1], r.stdout


def test_c_ekle():
    m = ("name: t\non: workflow_dispatch\nenv:\n  A: 1\njobs:\n"
         "  'tirnakli':\n    # yorum\n    runs-on:\n      - self-hosted\n      - linux\n    steps:\n      - run: echo ${{ secrets.ETSY_API_KEY }}\n"
         "  hazir:\n    runs-on: ubuntu-24.04\n    environment: serdar-yayin\n    steps:\n      - run: echo ${{ secrets.ETSY_SHOP_ID }}\n"
         "  sirsiz:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo b\n"
         "  son:\n    runs-on: ubuntu-24.04   # yorum\n    needs: [hazir]\n    steps:\n      - run: echo ${{ secrets.ETSY_SHARED_SECRET }}\n")
    h0, _ = eo.is_akisi_denetle("t.yml", m)
    assert len(h0) == 2, h0
    y, e = eo.ekle("t.yml", m)
    assert sorted(e) == ["son", "tirnakli"], e
    h, joblar = eo.is_akisi_denetle("t.yml", y)
    assert not h and dict(joblar) == {"tirnakli": "etsy", "hazir": "serdar-yayin", "son": "etsy"}, (h, joblar)
    eklenen = [s for s in y.split("\n") if s not in m.split("\n")]
    assert eklenen == ["    environment: etsy   # Etsy sirlari environment'ta (KARARLAR_20261219_13)"] * 2 and len(y.split("\n")) == len(m.split("\n")) + 2
    assert y.index("      - linux\n    environment: etsy") > 0, y   # cok satirli runs-on bolunmedi
    y2, e2 = eo.ekle("t.yml", y)
    assert y2 == y and e2 == []
    # ic anahtar job adini tasisa da satir job'un kendisine eklenir (yalniz job girintisi); CRLF dosyada eklenen satir CRLF
    m4 = ("on: workflow_dispatch\njobs:\n  a:\n    runs-on: ubuntu-24.04\n    steps:\n      - uses: x/y@v1\n        with:\n          b:\n"
          "            runs-on: z\n  b:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo ${{ secrets.ETSY_API_KEY }}\n")
    y4, e4 = eo.ekle("t.yml", m4)
    assert e4 == ["b"] and dict(eo.is_akisi_denetle("t.yml", y4)[1]) == {"b": "etsy"} and "            runs-on: z\n  b:\n    runs-on: ubuntu-24.04\n    environment: etsy" in y4, y4
    m5 = m.replace("\n", "\r\n")
    y5, e5 = eo.ekle("t.yml", m5)
    assert sorted(e5) == ["son", "tirnakli"] and y5.count("\n") == y5.count("\r\n") == m5.count("\r\n") + 2 and not eo.is_akisi_denetle("t.yml", y5)[0]
    # runs-on yoksa dokunulmaz, denetim FAIL'i kalir
    m3 = "on: workflow_dispatch\njobs:\n  x:\n    steps:\n      - run: echo ${{ secrets.ETSY_API_KEY }}\n"
    y3, e3 = eo.ekle("t.yml", m3)
    assert y3 == m3 and e3 == [] and eo.is_akisi_denetle("t.yml", y3)[0]


def test_d_yayin_kilidi_uyumu():
    u2 = _oku("u2-ilan-yazici.yml")
    akt = uk._Siniflar({"u2_ilan_yazici": ("aktif", "")}) if hasattr(uk, "_Siniflar") else {"u2_ilan_yazici": ("aktif", "")}
    assert not uk.is_akisi_denetle("u2-ilan-yazici.yml", u2, akt)
    s = u2.replace("    environment: etsy   # Etsy sirlari environment'ta (KARARLAR_20261219_13)\n", "", 1)
    assert s != u2 and not uk.is_akisi_denetle("u2-ilan-yazici.yml", s, akt)   # env'siz istisna (onceki bicim) PASS
    for env in ("serdar-yayin", "sosyal-onay", "etsy-x"):
        b = u2.replace("    environment: etsy   #", f"    environment: {env}   #", 1)
        assert b != u2 and uk.is_akisi_denetle("u2-ilan-yazici.yml", b, akt), env


if __name__ == "__main__":
    for ad, f in sorted(globals().items()):
        if ad.startswith("test_") and callable(f):
            f()
            print("PASS", ad)
    print("TAMAM 4/4")
