#!/usr/bin/env python3
"""YAYIN KILIDI testi (Serdar KARARLAR_20261218_72, Merkez KARARLAR_20261218_75, inceleme I3). Ag yok, Etsy yok, sir yok.
u2_env_koruma.py --is-akisi-kok statik denetimi: ilani yayina alabilen betigi kosan her job serdar-yayin korumasinda. Iki sinif:
'aktif' (PATCH state=active yazabilir) ve 'taslak' (canli state korumasi olmadan ya da taslak hedefleyerek updateListing yazar; taslaga
updateListing taslagi yayina alir, CLAUDE.md 7 Eyl).
  A  depo PASS; korunacak betik kumesi ve siniflari beklenen; CLI cikis 0.
  B  bilinen FAIL: 11 is akisinin kapisiz (18 Ara main) hali + her korumayi tek tek bozan mutasyonlar (assert ile hata listesi; cokme yok)
     + yeni korumasiz is akisi + satir ici PATCH + u2 bozulmalari; kapisiz depo kopyasinda CLI cikis 1.
  C  betik siniflama: cok satirli yuk, cok satirli cagri, dict(state=...), degiskenle state, x["state"] = ..., x.update(state=...),
     **birlesim, kosullu ifade; guvenli haller (inactive / draft sabiti, GET params); taslak sinifi (korumasiz, korumali, taslak hedefi,
     yalniz inactive); ithal kapanisi (riskli fonksiyon, modul.fonksiyon, okuyucu yardimci, sabit).
  D  anlam: yazan adim / bayrak her dosyada kapidaki yazim moduyla (W) ayni.
  E  kabuk: "Serdar onay sonucu" adimi gercek bash ile (yazim modu x kapi sonucu x deneme no); "Onay denemesi" adimi; kapi korumasi
     adimi u2'deki adimla birebir.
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
import ast  # noqa: E402
import u2_env_koruma as EK  # noqa: E402

WF = KOK / ".github" / "workflows"
# dosya -> (yazan job, yazim modu W)
CANLI = "inputs.apply && inputs.confirm == 'CANLI'"     # I4 5: confirm=CANLI degilse onay sorulmaz (kapi atlanir, girdi kapisi DUR)
KAPILI = {"wp-listing-activate.yml": ("activate", CANLI),
          "ana-ilan.yml": ("ana-ilan", "(inputs.mod == 'yayin' && inputs.confirm == 'ANA_ILAN_YAYIN') || (inputs.mod == 'canli' && inputs.confirm == 'ANA_ILAN_CANLI')"),
          "set-ilan.yml": ("set-ilan", "(inputs.mod == 'yayin' && inputs.confirm == 'SET_ILAN_YAYIN') || (inputs.mod == 'yenile' && inputs.confirm == 'SET_ILAN_YENILE') || (inputs.mod == 'yenile_yayin' && inputs.confirm == 'SET_ILAN_YENILE_YAYIN')"),
          "dijital-ilan.yml": ("dijital-ilan", "(inputs.mod == 'yayin' && inputs.confirm == 'DIJITAL_ILAN_YAYIN') || (inputs.mod == 'degistir' && inputs.confirm == 'DIJITAL_ILAN_DEGISTIR')"),
          "dijital-ilan-sirali.yml": ("dijital-ilan-sirali", "inputs.confirm == 'DIJITAL_ILAN_SIRALI_YAYIN'"),   # 31 Ara: tek onayla 2-4 dijital urun
          "dijital77.yml": ("dijital77", "(inputs.mod == 'etkinlestir-hepsi' && inputs.confirm == 'DIJITAL77_YAYIN') || (inputs.mod == 'tek' && inputs.confirm == 'DIJITAL77_TEK') || (inputs.mod == 'parti' && inputs.confirm == 'DIJITAL77_PARTI')"),
          "pod-night.yml": ("night", "!inputs.dry_run"),
          "pod-desc-update.yml": ("desc", "!inputs.dry_run"),
          "pod-listing-update.yml": ("update", "!inputs.dry_run"),
          "etsy-listing-update.yml": ("update", "!inputs.dry_run"),
          "pod-crosslink.yml": ("crosslink", CANLI),
          "pod-inventory-update.yml": ("update", "!inputs.dry_run"),
          "pod-listing-create.yml": ("create", "!inputs.dry_run"),
          "pod-night2.yml": ("night", "!inputs.dry_run"),
          "pod-xsell.yml": ("xsell", CANLI),
          "pod-desc-set.yml": ("desc", CANLI),      # I4 4: pod_desc_set.py --allow-draft taslaga yazar
          "magaza-standart-guncelle-258.yml": ("magaza_258_standart", "!inputs.dry_run && inputs.confirm == 'MAGAZA_258_STANDART'"),   # 23 Ara (Merkez)
          "seo51.yml": ("is", "(inputs.mod == 'geri' && inputs.onay == 'GERIAL') || (inputs.mod == 'yaz' && inputs.onay == 'SEO51')")}   # I4 4: seo51_yaz geri yolu korumasiz
BEKLENEN = {"ana_ilan_ac": "aktif", "set_ilan_ac": "aktif", "dijital_ilan_ac": "aktif", "dijital_ilan_sirali": "aktif", "dijital77": "aktif", "pod_publish": "aktif", "u2_ilan_yazici": "aktif", "wp_ilan_yayinla": "aktif",
            "pod_crosslink": "taslak", "pod_desc_update": "taslak", "pod_inventory_update": "taslak", "pod_listing_create": "taslak",
            "pod_listing_update": "taslak", "wp_listing_update": "taslak", "xsell_links": "taslak", "pod_desc_set": "taslak",
            "seo51_yaz": "taslak", "magaza_standart_guncelle_258": "taslak"}
SINIF = EK.korunacak_betikler(str(KOK))


def _oku(ad):
    return (WF / ad).read_text(encoding="utf-8")


def _denetle(ad, metin):
    return EK.is_akisi_denetle(ad, metin, SINIF)


def _kapisiz(ad, t=None):
    """Kapisiz hal (18 Ara main): sablon metinleri cikarilir (git gecmisi okunmaz; sig klonda da kosar)."""
    t = _oku(ad) if t is None else t
    job, w = KAPILI[ad]
    t2 = re.sub(r"  serdar-onay:\n(?:(?:    |      |        |          ).*\n|[ \t]*\n)*?(?=  " + re.escape(job) + r":\n)", "", t)
    t2 = t2.replace(EK.KAPI_BAGLANTI.format(kif=EK.kapili_if(w)), "", 1).replace(EK.onay_sonucu_metni(w), "", 1)
    assert "serdar-onay" not in t2 and "Serdar onay sonucu" not in t2, ad
    return t2


# ------------------------------------------------------------------ A
def test_a_depo_pass():
    assert {m: s for m, (s, _) in SINIF.items()} == BEKLENEN, {m: s for m, (s, _) in SINIF.items()}
    _, n, hatalar = EK.depo_denetle(str(KOK))
    assert n > 100 and not hatalar, hatalar
    for ad in list(KAPILI) + ["u2-ilan-yazici.yml"]:
        assert not _denetle(ad, _oku(ad)), (ad, _denetle(ad, _oku(ad)))
    assert EK.main(["--is-akisi-kok", str(KOK)]) == 0


# ------------------------------------------------------------------ B
def _mutasyonlar(ad):
    t = _oku(ad)
    job, w = KAPILI[ad]
    kif = EK.kapili_if(w)
    return t, {
        "kapisiz (18 Ara main)": _kapisiz(ad),
        "needs yok": t.replace("    needs: serdar-onay\n", "", 1),
        "if always": t.replace("    if: " + kif + "\n", "    if: ${{ always() }}\n", 1),
        "if kapi skipped her zaman": t.replace("(!(" + w + ") && needs.serdar-onay.result == 'skipped')",
                                               "needs.serdar-onay.result == 'skipped'", 1),
        "kapida environment yok": t.replace("    environment: serdar-yayin\n", "", 1),
        "kapida baska environment": t.replace("    environment: serdar-yayin\n", "    environment: sosyal-onay\n", 1),
        "kapida korumasi adimi yok": t.replace("python3 scripts/etsy/u2_env_koruma.py --sahip", "true", 1),
        "kapi W farkli": t.replace("    if: ${{ " + w + " }}\n    environment: serdar-yayin\n",
                                   "    if: ${{ false }}\n    environment: serdar-yayin\n", 1),
        "kapida sir": t.replace("          SAHIP: ${{ github.repository_owner }}\n",
                                "          SAHIP: ${{ github.repository_owner }}\n          X: ${{ secrets.ETSY_API_KEY }}\n", 1),
        "kapida deneme ciktisi yok": t.replace("    outputs:\n      deneme: ${{ steps.onay.outputs.deneme }}\n", "", 1),
        "kapida deneme sabit": t.replace('          echo "deneme=$DENEME" >> "$GITHUB_OUTPUT"\n',
                                         '          echo "deneme=1" >> "$GITHUB_OUTPUT"\n', 1),
        "onay sonucu adimi yok": t.replace(EK.onay_sonucu_metni(w), "", 1),
        "onay sonucu YAZIM farkli": t.replace("          YAZIM: ${{ " + w + " }}\n", "          YAZIM: ${{ false }}\n", 1),
        "onay sonucu success kontrolu yok": t.replace('[ "$ONAY" = "success" ]', '[ "$ONAY" != "x" ]', 1),
        "onay sonucu deneme kontrolu yok": t.replace('[ "$ONAY_DENEME" = "$KOSU_DENEME" ]', "true", 1),
        "onay sonucu main ref kontrolu yok (I4)": t.replace('[ "$REF" = "refs/heads/main" ]', "true", 1),
        "onay sonucu REF sabit (I4)": t.replace("          REF: ${{ github.ref }}\n", "          REF: refs/heads/main\n", 1),
        "kapida dal politikasi okunmuyor (I4)": t.replace(' --politika "$PF"', "", 1),
        "onay sonucu ikinci adim": t.replace(EK.onay_sonucu_metni(w), "      - run: echo once\n" + EK.onay_sonucu_metni(w), 1),
        "kapi job'u liste": t.replace("  serdar-onay:\n    # YAYIN KILIDI", "  serdar-onay: []\n  eski-kapi:\n    # YAYIN KILIDI", 1),
        "kapisiz ikinci job": t.rstrip("\n") + "\n  kacak:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: python3 scripts/etsy/"
                              + re.search(r"scripts/(?:etsy|pod)/(" + "|".join(SINIF) + r")\.py", t).group(1) + ".py --apply\n",
    }


def test_b_bilinen_fail():
    kotu, n = [], 0
    for ad, (job, w) in KAPILI.items():
        t, muts = _mutasyonlar(ad)
        for m, mt in muts.items():
            assert mt != t, (ad, m, "mutasyon uygulanmadi")
            try:
                h = _denetle(ad, mt)
            except Exception as e:          # cokme kabul edilmez: hata listesi donmeli
                raise AssertionError(f"{ad} / {m}: denetim coktu ({type(e).__name__}: {e})")
            n += 1
            if not h:
                kotu.append((ad, m))
        h = _denetle(ad, _kapisiz(ad))
        assert len(h) == 1 and "korumasi OLMADAN" in h[0], h
        print(f"  bilinen FAIL ({ad}): {h[0]}")
    assert not kotu, f"FAIL vermesi gereken hal PASS: {kotu}"
    assert n >= len(KAPILI) * 21, n
    assert len(KAPILI) == 18
    yeni = "on: workflow_dispatch\njobs:\n  x:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: python3 scripts/etsy/pod_publish.py --apply\n"
    assert _denetle("yeni.yml", yeni)
    yeni_t = yeni.replace("pod_publish.py --apply", "xsell_links.py --mode digital --apply")
    assert _denetle("yeni_taslak.yml", yeni_t) and "taslaga updateListing yazar" in _denetle("yeni_taslak.yml", yeni_t)[0]
    satir = ("on: workflow_dispatch\njobs:\n  x:\n    runs-on: ubuntu-24.04\n    steps:\n"
             "      - run: curl -X PATCH -d '{\"state\": \"active\"}' https://openapi.etsy.com/v3/application/shops/1/listings/2\n")
    assert _denetle("satir.yml", satir)
    for bozuk in ("jobs: []\n", "jobs:\n  x: 5\n", "- a\n", "jobs:\n  x:\n    steps: 5\n", "{bozuk"):
        assert isinstance(_denetle("bozuk.yml", bozuk), list)          # cokme yok
    u2 = _oku("u2-ilan-yazici.yml")
    assert _denetle("u2-ilan-yazici.yml", u2.replace("    if: ${{ inputs.mod != 'yayin' }}\n", "    if: ${{ true }}\n", 1))
    assert _denetle("u2-ilan-yazici.yml", u2.replace("    environment: serdar-yayin\n", "", 1))
    assert _denetle("u2-ilan-yazici.yml", u2.replace("python3 scripts/etsy/u2_env_koruma.py --sahip", "true", 1))
    assert _denetle("baska.yml", u2)   # istisna yalniz u2 ilan job'u
    tmp = Path(tempfile.mkdtemp(prefix="ykilit_"))
    try:
        shutil.copytree(KOK / "scripts" / "etsy", tmp / "scripts" / "etsy")
        (tmp / ".github" / "workflows").mkdir(parents=True)
        for ad in KAPILI:
            (tmp / ".github" / "workflows" / ad).write_text(_kapisiz(ad), encoding="utf-8")
        assert EK.main(["--is-akisi-kok", str(tmp)]) == 1, "kapisiz depo: CLI cikis 1 olmali"
        _, _, h = EK.depo_denetle(str(tmp))
        bulunan = sorted(x.split(":")[0] for x in h)
        assert bulunan == sorted(KAPILI), (bulunan, sorted(KAPILI))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ C
AKTIF_ORNEK = {
    "tek satir": 'def f(api):\n    api.patch(f"/shops/{s}/listings/{l}", {"state": "active"})\n',
    "cok satirli yuk": 'def f(api):\n    api.patch(\n        f"/shops/{s}/listings/{l}",\n        {\n            "state":\n                "active",\n        },\n    )\n',
    "cok satirli cagri _call": 'def f(e):\n    e._call(\n        "PATCH",\n        f"/shops/{s}/listings/{l}",\n        data={"state": "active"})\n',
    "dict(state=...)": 'def f(api):\n    api.patch(f"/shops/{s}/listings/{l}", dict(state="active"))\n',
    "degisken yuk": 'def f(api):\n    govde = {"state": "active"}\n    api.patch(f"/shops/{s}/listings/{l}", govde)\n',
    "degisken state": 'def f(api):\n    hedef = "active"\n    api.patch(f"/shops/{s}/listings/{l}", {"state": hedef})\n',
    "parametre state": 'def f(api, st):\n    api.patch(f"/shops/{s}/listings/{l}", {"state": st})\n',
    "x[state] = ...": 'def f(api):\n    b = {"title": "t"}\n    b["state"] = "active"\n    api.patch(f"/shops/{s}/listings/{l}", b)\n',
    "x.update(state=...)": 'def f(api):\n    b = {}\n    b.update(state="active")\n    api.put(f"/shops/{s}/listings/{l}", b)\n',
    "**birlesim": 'def f(api):\n    a = {"state": "active"}\n    api.patch(f"/shops/{s}/listings/{l}", {**a, "title": "t"})\n',
    "kosullu": 'def f(api, x):\n    api.patch(f"/shops/{s}/listings/{l}", {"state": "active" if x else "inactive"})\n',
    "requests.request": 'import requests\ndef f():\n    requests.request("PATCH", URL, data={"state": "active"})\n',
    "call(patch)": 'def f(call):\n    call("patch", f"/shops/{s}/listings/{l}", {"state": "active"})\n',
    "json_body kw": 'def f(e):\n    e._call("PATCH", "/x", json_body={"state": "active"})\n',
    # I5 J: inactive korumasi + govde yerel yardimcidan {"state": "active"} (inactive ilani yayina alir)
    "J yardimci govde": 'def govde():\n    return {"state": "active", "title": "t"}\ndef f(api, L):\n'
                        '    if L["state"] != "inactive":\n        return\n    api.patch(f"/shops/{s}/listings/{l}", govde())\n',
}
GUVENLI_ORNEK = {
    "inactive sabit": 'def f(api):\n    api.patch(f"/shops/{s}/listings/{l}", {"state": "inactive"})\n',
    "draft sabit": 'def f(api):\n    api.patch(f"/shops/{s}/listings/{l}/x", {"state": "draft"})\n',
    "degisken yalniz inactive": 'def f(api):\n    st = "inactive"\n    api.patch(f"/shops/{s}/listings/{l}", {"state": st})\n',
    "GET params": 'def f(api):\n    api.get(f"/shops/{s}/listings", params={"state": "active"})\n',
    "yorum": '# api.patch(f"/shops/{s}/listings/{l}", {"state": "active"})\nx = 1\n',
    "korumali updateListing": 'def f(api, L):\n    if L["state"] != "active":\n        return\n    api.patch(f"/shops/{s}/listings/{l}", {"description": "d"})\n',
    "envanter PUT": 'def f(api):\n    api.put_json(f"/listings/{l}/inventory", {"products": []})\n',
    # I5: koruma sayilan bicimler (bilinen PASS)
    "dongu continue": 'def f(api, Ls):\n    for L in Ls:\n        if L["state"] != "active":\n            continue\n        Y\n',
    "active dali": 'def f(api, L):\n    if L["state"] == "active":\n        Y\n',
    "koruma else dali": 'def f(api, L):\n    if L["state"] != "active":\n        print("x")\n    else:\n        Y\n',
    "yukselten yardimci": 'class D(Exception): pass\ndef k(L):\n    if L["state"] != "active":\n        raise D()\ndef f(api, L):\n    k(L)\n    Y\n',
    "try + sonlanan except": 'class D(Exception): pass\ndef k(L):\n    if L["state"] != "active":\n        raise D()\n'
                             'def f(api, L):\n    try:\n        k(L)\n    except D:\n        return\n    Y\n',
    "hata listesi yardimcisi": 'def d(L):\n    h = []\n    if L["state"] != "active":\n        h.append("x")\n    return 1, h\n'
                               'def f(api, L):\n    k, h = d(L)\n    if h:\n        return\n    Y\n',
    "yerel hata listesi + else": 'def f(api, L):\n    h = []\n    if L["state"] != "active":\n        h.append("x")\n'
                                 '    if h:\n        r = 1\n    else:\n        Y\n',
    "cagiran korumali (tum cagri yerleri)": 'def yaz(api):\n    Y\ndef f(api, L):\n    if L["state"] != "active":\n        return\n    yaz(api)\n',
    "on kontrol dongusu raise": 'def f(api, Ls):\n    for L in Ls:\n        if L["state"] != "active":\n            raise SystemExit(1)\n'
                                '    for L in Ls:\n        Y\n',
}
TASLAK_ORNEK = {
    "korumasiz updateListing": 'def f(api):\n    api.patch(f"/shops/{s}/listings/{l}", {"description": "d"})\n',
    "cok satirli korumasiz": 'def f(api):\n    api.patch(\n        f"/shops/{s}/listings/{l}",\n        {"tags": "a,b"})\n',
    "bayrakla atlatilabilir koruma (I4)": 'def f(api, L, a):\n    if L["state"] != "active" and not a.allow_draft:\n'
                                          '        return\n    api.patch(f"/shops/{s}/listings/{l}", {"description": "d"})\n',
    # I5 ORTA-1: koruma sayilmayan bicimler (hepsi bilinen FAIL)
    "A elif bayrak": 'def f(api, a, L):\n    if a.allow_draft:\n        pass\n    elif L["state"] != "active":\n        return\n    Y\n',
    "B ic ice bayrak": 'def f(api, a, L):\n    if not a.allow_draft:\n        if L["state"] != "active":\n            return\n    Y\n',
    "C yalniz uyari": 'def f(api, L):\n    if L["state"] != "active":\n        print("uyari")\n    Y\n',
    "D ilgisiz fonksiyon": 'def g(L):\n    if L["state"] != "active":\n        return\ndef f(api, L):\n    Y\n',
    "E yutulan try (yardimci)": 'class D(Exception): pass\ndef k(L):\n    if L["state"] != "active":\n        raise D()\n'
                                'def f(api, L):\n    try:\n        k(L)\n    except D:\n        pass\n    Y\n',
    "E2 try ici koruma": 'def f(api, L):\n    try:\n        if L["state"] != "active":\n            raise ValueError()\n'
                         '    except ValueError:\n        pass\n    Y\n',
    "I yol degiskende": 'def f(api, s, l):\n    yol = f"/shops/{s}/listings/{l}"\n    api.patch(yol, {"description": "d"})\n',
    "I2 yol .format": 'YOL = "/shops/{s}/listings/{l}"\ndef f(api, s, l):\n    api.patch(YOL.format(s=s, l=l), {"description": "d"})\n',
    "H cagiran yerlerden biri korumasiz": 'def yaz(api):\n    Y\ndef f(api, L):\n    if L["state"] != "active":\n        return\n'
                                          '    yaz(api)\ndef h(api):\n    yaz(api)\n',
    "K geri cagirim (cagri disi kullanim)": 'def yaz(api):\n    Y\ndef f(api, L):\n    if L["state"] != "active":\n        return\n'
                                            '    yaz(api)\nIS = [yaz]\n',
    "on kontrol dongusu continue": 'def f(api, Ls):\n    for L in Ls:\n        if L["state"] != "active":\n            continue\n'
                                   '    for L in Ls:\n        Y\n',
    "koruma PATCH'ten sonra": 'def f(api, L):\n    api.patch(f"/shops/{s}/listings/{l}", {"description": "d"})\n'
                              '    if L["state"] != "active":\n        return\n',
    "taslak hedefi (korumali olsa da)": 'def f(api, L):\n    r = api.get(f"/shops/{s}/listings", params={"state": "draft"})\n'
                                       '    if L["state"] != "active":\n        pass\n    api.patch(f"/shops/{s}/listings/{l}", {"tags": "a"})\n',
}


Y_YAZ = 'api.patch(f"/shops/{s}/listings/{l}", {"description": "d"})'
for _s in (GUVENLI_ORNEK, TASLAK_ORNEK):
    for _k in list(_s):
        _s[_k] = _s[_k].replace("    Y\n", "    " + Y_YAZ + "\n").replace("        Y\n", "        " + Y_YAZ + "\n")


def test_c_betik_siniflama():
    assert all(" Y\n" not in m for s in (GUVENLI_ORNEK, TASLAK_ORNEK) for m in s.values())
    kotu = []
    for ad, m in AKTIF_ORNEK.items():
        s = EK.betik_sinifi(m)[0]
        if s != "aktif":
            kotu.append(("aktif bekleniyordu", ad, s))
    for ad, m in GUVENLI_ORNEK.items():
        s = EK.betik_sinifi(m)[0]
        if s is not None:
            kotu.append(("guvenli bekleniyordu", ad, s))
    for ad, m in TASLAK_ORNEK.items():
        s = EK.betik_sinifi(m)[0]
        if s != "taslak":
            kotu.append(("taslak bekleniyordu", ad, s))
    assert not kotu, kotu
    # mutasyon: kesif fonksiyonu bozulursa (state okumasi kaldirilir) aktif ornekler yakalanmaz -> bu test FAIL verir
    asil = EK._state_degerleri
    try:
        EK._state_degerleri = lambda *a, **k: []
        kacan = [ad for ad, m in AKTIF_ORNEK.items() if EK.betik_sinifi(m)[0] == "aktif"]
        assert not kacan, kacan
    finally:
        EK._state_degerleri = asil
    tmp = Path(tempfile.mkdtemp(prefix="ykesif_"))
    try:
        d = tmp / "scripts" / "x"
        d.mkdir(parents=True)
        (d / "yayinla.py").write_text('def yaz(api):\n    api.patch("/shops/1/listings/2", {"state": "active"})\n'
                                      'def oku(api):\n    return api.get("/x")\nSECTION_ID = 1\n', encoding="utf-8")
        (d / "cagiran.py").write_text("from yayinla import yaz\nyaz(None)\n", encoding="utf-8")
        (d / "zincir.py").write_text("import cagiran\n", encoding="utf-8")
        (d / "modul.py").write_text("import yayinla\nyayinla.yaz(None)\n", encoding="utf-8")
        (d / "cok_satir.py").write_text("from yayinla import (\n    oku,\n    yaz,\n)\n", encoding="utf-8")
        (d / "okuyucu.py").write_text("from yayinla import oku\n", encoding="utf-8")
        (d / "modul_okur.py").write_text("import yayinla\nyayinla.oku(None)\n", encoding="utf-8")
        (d / "sabit.py").write_text("from yayinla import SECTION_ID  # noqa\n", encoding="utf-8")
        (d / "test_yayinla.py").write_text('api.patch("/x", {"state": "active"})\n', encoding="utf-8")
        s = {m: k for m, (k, _) in EK.korunacak_betikler(str(tmp)).items()}
        assert s == {"yayinla": "aktif", "cagiran": "aktif", "zincir": "aktif", "modul": "aktif", "cok_satir": "aktif"}, s
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # I4 4: pod_desc_set.py (koruma "and not a.allow_draft" ile atlatilabilir) taslak; pod-desc-set kapisizken FAIL (test B)
    assert SINIF["pod_desc_set"][0] == "taslak", SINIF.get("pod_desc_set")
    # seo51_yaz: yaz yolu PATCH'ten once state denetler (korumali); geri yolu yedekten korumasiz yazar -> taslak (eski modul yedegi
    # ayni fonksiyondaki SONRAKI korumayi sayiyordu, I4 4 ile kapandi)
    assert SINIF["seo51_yaz"][0] == "taslak", SINIF.get("seo51_yaz")
    assert "pod_audit" not in SINIF   # pod_audit yalniz sabit (pod_publish) ve okuyucu (pod_inventory_update.sections) ithal eder


def _seo51_cagrilari(metin):
    agac = ast.parse(metin)
    b = EK._Baglam(agac)
    yaz = [c for c in ast.walk(agac) if isinstance(c, ast.Call) and EK._ad(c.func) == "patch"
           and "bek" in {getattr(v, "id", None) for a in c.args[1:] if isinstance(a, ast.Dict) for v in a.values}]
    geri = [c for c in ast.walk(agac) if isinstance(c, ast.Call) and EK._ad(c.func) == "patch" and c not in yaz]
    assert len(yaz) == 1 and len(geri) == 1, (len(yaz), len(geri))
    return b, yaz[0], geri[0]


def test_f_seo51_yaz_yolu():
    """I5 ORTA-2: yaz modunun ek guvenligi seo51_yaz.py'deki canli state denetimine bagli. Yaz yolundaki
    PATCH korumali, geri yolundaki korumasiz olmali; state denetim satiri kaldirilinca yaz yolu korumasiz cikmali (bilinen FAIL)."""
    metin = (KOK / "scripts" / "etsy" / "seo51_yaz.py").read_text(encoding="utf-8")
    b, yaz, geri = _seo51_cagrilari(metin)
    assert EK._konum_korumali(b, yaz), "seo51_yaz yaz yolu korumali olmali"
    assert not EK._konum_korumali(b, geri), "seo51_yaz geri yolu korumasiz (kapili) olmali"
    satir = '        if once["state"] != "active": h.append(f"state {once[\'state\']}")\n'
    assert metin.count(satir) == 1, "seo51_yaz state denetim satiri degisti: test guncellenmeli"
    b2, yaz2, _ = _seo51_cagrilari(metin.replace(satir, ""))
    assert not EK._konum_korumali(b2, yaz2), "mutasyon: state denetimi kaldirilinca yaz yolu korumasiz cikmali"
    b3, yaz3, _ = _seo51_cagrilari(metin.replace(satir, satir.replace('!= "active"', '!= "active" and not a.zorla')))
    assert not EK._konum_korumali(b3, yaz3), "mutasyon: bayrakla atlatilabilen denetim korumasiz cikmali"
    # I6 (tur 4 M3 / M4 / M5): hata listesi bayrakla sifirlanir / bosaltilir ya da esikle denetlenir -> korumasiz
    ifh = "        if h:\n            r = dict("
    assert metin.count(ifh) == 1, "seo51_yaz `if h:` satiri degisti: test guncellenmeli"
    for ad, mt in (("M3 h = [] bayrakla", metin.replace(satir, satir + "        if a.zorla: h = []\n")),
                   ("M5 h.clear() bayrakla", metin.replace(satir, satir + "        if a.zorla: h.clear()\n")),
                   ("M4 len(h) > 99", metin.replace(ifh, "        if len(h) > 99:\n            r = dict("))):
        bm, ym, _ = _seo51_cagrilari(mt)
        assert mt != metin and not EK._konum_korumali(bm, ym), f"mutasyon: {ad} korumasiz cikmali"
    # kapi W: geri ve (23 Ara, calisma ani kilidi) yaz
    assert KAPILI["seo51.yml"][1] == "(inputs.mod == 'geri' && inputs.onay == 'GERIAL') || (inputs.mod == 'yaz' && inputs.onay == 'SEO51')"


def test_g_kapili_her_akista_isaret():
    """Kapi job'u olan HER is akisi onay isaretini de yazar (yoksa onaylanan kosu ilk yazimda YAZIM KILIDI ile durur)."""
    ad = [p.name for p in sorted(WF.glob("*.yml")) if re.search(r"(?m)^    environment: serdar-yayin$", p.read_text(encoding="utf-8"))]
    assert len(ad) >= 19 and {"boga-basak-ilan.yml", "dijital-cift-ilan.yml", "u2-ilan-yazici.yml", *KAPILI} <= set(ad), ad
    eksik = [a for a in ad if EK.ISARET not in _oku(a)]
    assert not eksik, eksik


def _tek_job(run, env=False):
    r = run.replace("\n", "\n          ")
    return ("on: workflow_dispatch\njobs:\n  x:\n    runs-on: ubuntu-24.04\n" + ("    environment: serdar-yayin\n" if env else "")
            + "    steps:\n      - run: |\n          " + r + "\n")


def test_g_is_akisi_tarama_bicimleri():
    """I5 ORTA-3: betik `.py` olmadan da (python -m, python -c, heredoc ithali, degiskendeki ad) yakalanir; riskli olmayan sabit ithali
    yakalanmaz; adi hic gecmeyen cagri yakalanmaz (belgedeki bilinen sinir)."""
    r = sorted(x for x in SINIF.riskli["pod_publish"] if x != "*")
    assert r, SINIF.riskli["pod_publish"]
    fail = {
        "python -m": "python3 -m scripts.etsy.pod_publish --apply",
        "python -c import": "python3 -c 'import pod_publish; pod_publish.main()'",
        "python -c from import riskli": f"python3 -c 'from pod_publish import {r[0]}'",
        "heredoc from import riskli": f"python3 - <<'EOF'\nfrom pod_publish import {r[0]}\n{r[0]}()\nEOF",
        "heredoc import": "python3 - <<'EOF'\nimport pod_publish\nEOF",
        "degiskende ad": "B=pod_publish\npython3 scripts/etsy/$B.py --apply",
        "degiskende ad (taslak betik)": "B=xsell_links\npython3 \"scripts/etsy/${B}.py\" --apply",
        "sabit + riskli ithal": f"python3 -c 'from pod_publish import ({r[0]}, X)'",
        "sabit ithali + ayrica -m": "python3 -c 'from pod_listing_create import DIGITAL_ORDER'\npython3 -m pod_listing_create",
        "ters bolu ile satir devami (I6 W1)": f"python3 - <<'EOF'\nfrom pod_publish import SABIT, \\\n    {r[0]}\n{r[0]}()\nEOF",
    }
    kotu = [ad for ad, run in fail.items() if not _denetle("x.yml", _tek_job(run))]
    assert not kotu, f"yakalanmasi gereken bicim PASS: {kotu}"
    # environment'ta (kapi) ayni bicimler PASS (yanlis FAIL yok); korumasi adimi olmadigi icin hata verir -> yalniz yakalama sinanir
    gecen = {
        "riskli olmayan sabit ithali (etsy-ru-probe deseni)": "python3 - <<'EOF'\nfrom pod_listing_create import DIGITAL_ORDER\nEOF",
        "benzer ad (onek)": "python3 scripts/etsy/pod_publish_rapor.py",
        "benzer ad (tire)": "echo pod-publish",
    }
    kotu = [(ad, _denetle("x.yml", _tek_job(run))) for ad, run in gecen.items() if _denetle("x.yml", _tek_job(run))]
    assert not kotu, kotu
    # bilinen sinir (belgede yazili): adi hic gecmeyen cagri yakalanmaz
    sinir = {"girdiden betik adi": "python3 scripts/etsy/${{ inputs.betik }}.py --apply",
             "dongu degiskeni": 'for t in scripts/etsy/*.py; do python3 "$t"; done',
             "kabuk betigi": "bash scripts/etsy/yayinla.sh"}
    assert not [ad for ad, run in sinir.items() if _denetle("x.yml", _tek_job(run))], "sinir degisti: belge + test guncellenmeli"
    belge = (KOK / "docs" / "YAYIN_KILIDI.md").read_text(encoding="utf-8")
    for ifade in ("${{ inputs.betik }}.py", 'python3 "$t"', "kabuk betigi", "composite action"):
        assert ifade in belge, f"belge bilinen siniri yazmiyor: {ifade}"


# ------------------------------------------------------------------ I6 (tur 4): belge kodlari <-> test ornekleri
# I6 ORTA-A: tur 4'te kacan bayrak / uyari bicimleri artik bilinen FAIL (u2_env_koruma sikilastirildi)
TASLAK_ORNEK.update({
    "X3 yardimcida bayrakla erken donus": 'def k(L, a):\n    if a.allow_draft:\n        return\n    if L["state"] != "active":\n'
                                          '        raise SystemExit(1)\ndef f(api, L, a):\n    k(L, a)\n    ' + Y_YAZ + '\n',
    "X4 sonlandirici yardimcida bayrakla donus": 'def dur(a):\n    if a.allow_draft:\n        return\n    raise SystemExit(1)\n'
                                                 'def f(api, L, a):\n    if L["state"] != "active":\n        dur(a)\n    ' + Y_YAZ + '\n',
    "X5 yerel exit": 'def exit(m):\n    print(m)\ndef f(api, L):\n    if L["state"] != "active":\n        exit("uyari")\n    ' + Y_YAZ + '\n',
    "X6 log.abort": 'def f(api, L, log):\n    if L["state"] != "active":\n        log.abort("uyari")\n    ' + Y_YAZ + '\n',
    "X7 hata listesi bayrakla sifirlanir": 'def f(api, L, a):\n    h = []\n    if L["state"] != "active":\n        h.append(1)\n'
                                           '    if a.allow_draft:\n        h = []\n    if h:\n        return\n    ' + Y_YAZ + '\n',
    "X7b hata listesi clear": 'def f(api, L, a):\n    h = []\n    if L["state"] != "active":\n        h.append(1)\n'
                              '    if a.allow_draft:\n        h.clear()\n    if h:\n        return\n    ' + Y_YAZ + '\n',
    "X8 hata listesi esik": 'def f(api, L):\n    h = []\n    if L["state"] != "active":\n        h.append(1)\n    if len(h) > 99:\n'
                            '        return\n    ' + Y_YAZ + '\n',
    "X10 on kontrolde bayrakla break": 'def f(api, Ls, a):\n    for L in Ls:\n        if a.allow_draft:\n            break\n'
                                       '        if L["state"] != "active":\n            raise SystemExit(1)\n    for L in Ls:\n        ' + Y_YAZ + '\n',
    "X22 while on kontrol": 'def f(api, L, a):\n    while a.x:\n        if L["state"] != "active":\n            return\n        break\n    ' + Y_YAZ + '\n',
})
GUVENLI_ORNEK.update({
    "sys.exit ile koruma": 'import sys\ndef f(api, L):\n    if L["state"] != "active":\n        sys.exit(1)\n    ' + Y_YAZ + '\n',
    "hata listesi len(h) > 0": 'def f(api, L):\n    h = []\n    if L["state"] != "active":\n        h.append(1)\n    if len(h) > 0:\n'
                               '        return\n    ' + Y_YAZ + '\n',
    "hata listesi araya append": 'def f(api, L, x):\n    h = []\n    if L["state"] != "active":\n        h.append(1)\n    if x:\n'
                                 '        h.append(2)\n    if h:\n        return\n    ' + Y_YAZ + '\n',
})
# belge [F-..] kodu -> test C ornek adlari (TASLAK_ORNEK / AKTIF_ORNEK)
SAYILMAYAN = {
    "F-YARDIMCI-GOVDE": ["J yardimci govde"],
    "F-YOL-DEGISKEN": ["I yol degiskende"],
    "F-YOL-FORMAT": ["I2 yol .format"],
    "F-AND-BAYRAK": ["bayrakla atlatilabilir koruma (I4)"],
    "F-ELIF": ["A elif bayrak"],
    "F-IC-ICE": ["B ic ice bayrak"],
    "F-UYARI": ["C yalniz uyari"],
    "F-YEREL-EXIT": ["X5 yerel exit"],
    "F-OZNITELIK": ["X6 log.abort"],
    "F-YUTULAN-TRY": ["E yutulan try (yardimci)", "E2 try ici koruma"],
    "F-ILGISIZ": ["D ilgisiz fonksiyon"],
    "F-SONRA": ["koruma PATCH'ten sonra"],
    "F-YARDIMCI-ERKEN-DONUS": ["X3 yardimcida bayrakla erken donus"],
    "F-SONLANDIRICI-DONUS": ["X4 sonlandirici yardimcida bayrakla donus"],
    "F-LISTE-SIFIR": ["X7 hata listesi bayrakla sifirlanir", "X7b hata listesi clear"],
    "F-LISTE-ESIK": ["X8 hata listesi esik"],
    "F-ON-CONTINUE": ["on kontrol dongusu continue"],
    "F-ON-BREAK": ["X10 on kontrolde bayrakla break"],
    "F-ON-WHILE": ["X22 while on kontrol"],
    "F-CAGRI-YERI": ["H cagiran yerlerden biri korumasiz"],
    "F-GERI-CAGIRIM": ["K geri cagirim (cagri disi kullanim)"],
}
_YOL = 'f"/shops/{s}/listings/{l}"'
# belge [S-..] kodu -> (tur, girdi, bugunku sonuc). tur betik: betik_sinifi; is: is akisi denetimi hata listesi bos mu; modul: depo
SINIRLAR = {
    "S-SABIT-KARSILASTIRMA": ("betik", 'def f(api, L):\n    if "active" != "active":\n        return\n    ' + Y_YAZ + '\n', None),
    "S-ILGISIZ-DEGISKEN": ("betik", 'def f(api, L, a):\n    if a.mod != "active":\n        return\n    ' + Y_YAZ + '\n', None),
    "S-YENIDEN-ATAMA": ("betik", 'def f(api, L, M):\n    if L["state"] != "active":\n        return\n    L = M\n    ' + Y_YAZ + '\n', None),
    "S-SABIT-ACTIVE-DALI": ("betik", 'def f(api, L):\n    if "active" == "active":\n        ' + Y_YAZ + '\n', None),
    "S-YARDIMCIYA-SAHTE": ("betik", 'def k(L):\n    if L["state"] != "active":\n        raise SystemExit(1)\ndef f(api, L):\n'
                                    '    k({"state": "active"})\n    ' + Y_YAZ + '\n', None),
    "S-ON-BOS-KUME": ("betik", 'def f(api, Ls):\n    for L in []:\n        if L["state"] != "active":\n            raise SystemExit(1)\n'
                               '    for L in Ls:\n        ' + Y_YAZ + '\n', None),
    "S-YOL-YUZDE": ("betik", 'def f(api, s, l):\n    api.patch("/shops/%s/listings/%s" % (s, l), {"description": "d"})\n', None),
    "S-YOL-ARTI-AD": ("betik", 'API = "https://openapi.etsy.com/v3/application"\ndef f(s, l, requests):\n'
                               '    requests.patch(API + ' + _YOL + ', data={"description": "d"})\n', None),
    "S-YOL-FSTRING-SABIT": ("betik", 'SHOP = "/shops/1"\ndef f(api, l):\n    api.patch(f"{SHOP}/listings/{l}", {"description": "d"})\n', None),
    "S-YOL-YARDIMCI": ("betik", 'def yol(s, l):\n    return ' + _YOL + '\ndef f(api, s, l):\n    api.patch(yol(s, l), {"description": "d"})\n',
                       None),
    "S-SARMALAYICI-AKTIF": ("betik", 'def gonder(api, yol, govde):\n    api.patch(yol, govde)\ndef f(api, s, l):\n'
                                     '    gonder(api, ' + _YOL + ', {"state": "active"})\n', None),
    "S-SARMALAYICI-TASLAK": ("betik", 'def gonder(api, yol, govde):\n    api.patch(yol, govde)\ndef f(api, s, l):\n'
                                      '    gonder(api, ' + _YOL + ', {"description": "d"})\n', None),
    "S-GOVDE-PARAMETRE": ("betik", 'def gonder(api, govde):\n    api.patch(' + _YOL + ', govde)\ndef f(api, L):\n'
                                   '    if L["state"] != "inactive":\n        return\n    gonder(api, {"state": "active"})\n', None),
    "S-MODULLER-ARASI": ("modul", {"modul_a.py": 'def yaz(api):\n    ' + Y_YAZ + '\ndef main(api, L):\n'
                                                 '    if L["state"] != "active":\n        return\n    yaz(api)\n',
                                  "modul_b.py": "from modul_a import yaz\nyaz(None)\n"}, {}),
    "S-DINAMIK": ("betik", 'def f(api):\n    getattr(api, "patch")(' + _YOL + ', {"state": "active"})\n', None),
    "S-ITHAL-YAN-ETKI": ("is", "python3 -c 'from yan_etki import SABIT'", []),
    "S-GIRDI-ADI": ("is", "python3 scripts/etsy/${{ inputs.betik }}.py --apply", []),
    "S-DONGU-DEGISKENI": ("is", 'for t in scripts/etsy/*.py; do python3 "$t"; done', []),
    "S-AD-BIRLESTIRME": ("is", "python3 -c 'import importlib; importlib.import_module(\"pod_\" + \"publish\").main()'", []),
    "S-GLOB": ("is", "python3 scripts/etsy/pod_pub*.py --apply", []),
    "S-KABUK-BETIGI": ("is", "bash scripts/etsy/yayinla.sh", []),
    "S-REUSABLE": ("yml", "on: workflow_dispatch\njobs:\n  x:\n    uses: ./.github/workflows/pod-night.yml\n", []),
}


def _sinir_sonucu(kod):
    tur, girdi, _ = SINIRLAR[kod]
    if tur == "betik":
        return EK.betik_sinifi(girdi)[0]
    if tur == "modul":
        tmp = Path(tempfile.mkdtemp(prefix="ysinir_"))
        try:
            d = tmp / "scripts" / "x"
            d.mkdir(parents=True)
            for ad, m in girdi.items():
                (d / ad).write_text(m, encoding="utf-8")
            return {m: k for m, (k, _) in EK.korunacak_betikler(str(tmp)).items()}
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    if tur == "is":
        if "yan_etki" in girdi:          # riskli fonksiyonu ust duzeyde cagiran modul (sabit ithali yurutur)
            s = EK._Siniflar({"yan_etki": ("aktif", "")})
            s.riskli = {"yan_etki": {"main"}}
            return EK.is_akisi_denetle("x.yml", _tek_job(girdi), s)
        return _denetle("x.yml", _tek_job(girdi))
    return _denetle("x.yml", girdi)


def test_i_bilinen_sinirlar():
    """I6: belgedeki her bilinen sinir [S-..] bugunku davranisiyla sabit (yakalanmaz). Biri yakalanmaya baslarsa test FAIL: belge +
    test guncellenir (sinir kalkti). Ayrica her sinir orneginin 'yakalanirsa' beklenen sinifi mantikli: ornekler gercekten yazim."""
    kotu = [(k, _sinir_sonucu(k), v[2]) for k, v in SINIRLAR.items() if _sinir_sonucu(k) != v[2]]
    assert not kotu, f"bilinen sinir degisti (belge + test guncellenmeli): {kotu}"
    # sinir ornekleri gercekten yazim iceriyor (bos ornekle sinir 'kanitlanmaz'): koruma / yol duzeltilince yakalanmalari gerekir
    for k in ("S-SABIT-KARSILASTIRMA", "S-ILGISIZ-DEGISKEN", "S-YENIDEN-ATAMA"):
        m = SINIRLAR[k][1]
        korumasiz = re.sub(r"    if [^\n]*:\n        (return|raise SystemExit\(1\))\n", "", m)
        assert EK.betik_sinifi(korumasiz)[0] == "taslak", (k, korumasiz)
    for k in ("S-YOL-YUZDE", "S-YOL-ARTI-AD", "S-YOL-FSTRING-SABIT", "S-YOL-YARDIMCI"):
        assert "listings/" in SINIRLAR[k][1] and "patch(" in SINIRLAR[k][1], k


def test_h_belge_kodla_birebir():
    """I6: belgedeki [F-..] ve [S-..] kodlari testteki SAYILMAYAN / SINIRLAR ile birebir; her F kodu test C'de FAIL veren ornege,
    her S kodu test I'da sabitlenen ornege bagli. Belgede olup testte olmayan (ya da tersi) kod FAIL."""
    belge = (KOK / "docs" / "YAYIN_KILIDI.md").read_text(encoding="utf-8")
    f_belge = set(re.findall(r"\[(F-[A-Z0-9-]+)\]", belge))
    s_belge = set(re.findall(r"\[(S-[A-Z0-9-]+)\]", belge))
    assert f_belge == set(SAYILMAYAN), (sorted(f_belge ^ set(SAYILMAYAN)))
    assert s_belge == set(SINIRLAR), (sorted(s_belge ^ set(SINIRLAR)))
    for kod, adlar in SAYILMAYAN.items():
        for ad in adlar:
            m = TASLAK_ORNEK.get(ad) or AKTIF_ORNEK.get(ad)
            assert m is not None, (kod, ad)
            assert EK.betik_sinifi(m)[0] == ("aktif" if ad in AKTIF_ORNEK else "taslak"), (kod, ad)
    assert "dogrula" in belge and "prevent_self_review" in belge


# ------------------------------------------------------------------ D
def _job(ad):
    d = yaml.safe_load(_oku(ad))
    return d["jobs"], d["jobs"][KAPILI[ad][0]], d


def test_d_anlam():
    for ad, (job, w) in KAPILI.items():
        jobs, j, d = _job(ad)
        assert list(jobs)[0] == "serdar-onay" and jobs["serdar-onay"]["if"] == "${{ " + w + " }}", ad
        assert j["needs"] == "serdar-onay" and j["if"] == EK.kapili_if(w), ad
        assert j["steps"][0] == EK._sablon_ilk_adim(w), ad
        assert "schedule" not in (d.get(True) or d.get("on") or {}), ad      # zamanlanmis yazim yok (W girdisiz bos olurdu)
        r = "\n".join(str(a.get("run") or "") for a in j["steps"])
        if w == "!inputs.dry_run":   # yazim: dry_run true degilse --apply
            assert re.search(r'(\$DRY_RUN|\$\{\{ inputs\.dry_run \}\})"? = "true"', r), ad
            assert "--apply" in r or 'mode=--apply' in r, ad
        elif w == CANLI:
            yaz = [a for a in j["steps"] if "--apply" in str(a.get("run") or "")]
            assert yaz and all("inputs.apply" in str(a.get("if") or "") or 'if [ "${{ inputs.apply }}" = "true" ]' in str(a.get("run"))
                               for a in yaz), ad
            # confirm=CANLI denetimi ilk yazimdan ONCE (apply=true + confirm yanlis: kapi atlanir, bu adim DUR verir)
            ilk = min(i for i, a in enumerate(j["steps"]) if "--apply" in str(a.get("run") or ""))
            assert any("confirm tam olarak 'CANLI'" in str(a.get("run") or "") for a in j["steps"][1:ilk]), ad
            girdi = (d.get(True) or d.get("on"))["workflow_dispatch"]["inputs"]
            assert girdi["apply"]["default"] is False and girdi["confirm"]["default"] == "", ad
        r_tum = "\n".join(str(a.get("run") or "") for a in j["steps"][:1])
        assert '[ "$REF" = "refs/heads/main" ]' in r_tum and j["steps"][0]["env"]["REF"] == "${{ github.ref }}", ad
    _, j, _ = _job("dijital77.yml")
    et = [a for a in j["steps"] if "--etkinlestir-hepsi" in str(a.get("run"))]
    assert len(et) == 1 and et[0]["if"] == "${{ inputs.mod == 'etkinlestir-hepsi' }}"
    assert 'DIJITAL77_YAYIN" ] ||' in "\n".join(str(a.get("run") or "") for a in j["steps"])
    # u2 yayin: girdi kapisi yayin modunu yalniz main ref'te gecirir (I4 1)
    u2 = yaml.safe_load(_oku("u2-ilan-yazici.yml"))["jobs"]
    for jb in ("ilan", "yayin"):
        k = [a for a in u2[jb]["steps"] if a.get("name") == "Onay ve girdi kapisi (checkout oncesi)"][0]
        assert k["env"]["REF"] == "${{ github.ref }}" and '"$REF" = "refs/heads/main"' in k["run"], jb
    # DRY_RUN kaynagi: dry_run false (ya da bos) -> yazim; W = !inputs.dry_run bu durumda true
    for ad in ("pod-night.yml", "pod-night2.yml"):
        assert _job(ad)[1]["env"]["DRY_RUN"] == "${{ inputs.dry_run || 'false' }}", ad
    for ad in ("pod-desc-update.yml", "pod-inventory-update.yml", "pod-listing-create.yml", "pod-listing-update.yml"):
        assert "DRY_RUN: ${{ inputs.dry_run }}" in _oku(ad), ad


# ------------------------------------------------------------------ E
def _bash():
    for b in (shutil.which("bash"), r"C:\Program Files\Git\bin\bash.exe"):
        if b and "system32" not in b.lower() and Path(b).exists():
            return b
    raise AssertionError("bash yok")


def _kos(adim, **env):
    e = dict(os.environ)
    e.update(env)
    return subprocess.run([_bash(), "-e", "-c", adim], env=e, capture_output=True, text=True, timeout=60)


def _kos_isaret(adim, **e):
    """Adimi kosar; (sonuc, GITHUB_ENV'e yazilan metin)."""
    tmp = Path(tempfile.mkdtemp(prefix="yisaret_"))
    try:
        (tmp / "env").write_text("", encoding="utf-8")
        r = _kos(adim, GITHUB_ENV=str(tmp / "env"), GITHUB_RUN_ID="77", **e)
        return r, (tmp / "env").read_text(encoding="utf-8")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_j_isaret_yalniz_sablonda():
    """SERDAR_YAYIN_ONAY sablon disinda gecerse FAIL (kilit elle acilamaz); onayli bicimler PASS."""
    for ad in list(KAPILI) + ["u2-ilan-yazici.yml"]:
        assert not _denetle(ad, _oku(ad)), ad
    t, u2 = _oku("set-ilan.yml"), _oku("u2-ilan-yazici.yml")
    m258 = _oku("magaza-standart-guncelle-258.yml")
    kotu = {
        "job env": t.replace("    env:\n", "    env:\n      SERDAR_YAYIN_ONAY: ${{ github.run_id }}.1\n", 1),
        "run ile yazma": t.replace("        run: bash scripts/rclone_kur.sh\n", "        run: echo SERDAR_YAYIN_ONAY=$GITHUB_RUN_ID.1 >> $GITHUB_ENV\n", 1),
        "u2: isaret korumasiz job'da": u2.replace("    environment: serdar-yayin\n", "", 1),
        "u2: isaret adimi degisik": u2.replace("[ \"$GITHUB_REF\" = \"refs/heads/main\" ]", "true", 1),
        "u2: isaret korumasindan once": _isaret_basa(u2),
        "258: kapi environment'siz": m258.replace("    environment: serdar-yayin\n", "", 1),
        "258: needs yok": m258.replace("    needs: serdar-onay\n", "", 1),
        "258: ikinci yazim": m258.rstrip("\n") + "\n  kacak:\n    runs-on: ubuntu-24.04\n    env: {SERDAR_YAYIN_ONAY: \"1.1\"}\n    steps: []\n"}
    asil = {"set-ilan.yml": t, "u2-ilan-yazici.yml": u2, "magaza-standart-guncelle-258.yml": m258}
    for k, mt in kotu.items():
        ad = "u2-ilan-yazici.yml" if k.startswith("u2") else "magaza-standart-guncelle-258.yml" if k.startswith("258") else "set-ilan.yml"
        assert mt != asil[ad], (k, "mutasyon uygulanmadi")
        assert any(EK.ISARET in x for x in _denetle(ad, mt)), (k, _denetle(ad, mt))


def _isaret_basa(u2):
    """Isaret adimini u2 yayin job'unda korumasi adiminin ONUNE tasir."""
    a = "      - name: " + EK.ENV_ADIM_ANAHTAR
    t = u2.replace(EK.ISARET_ADIMI, "", 1)
    return t.replace(a, EK.ISARET_ADIMI + a, 1)


def test_e_kabuk():
    u2 = yaml.safe_load(_oku("u2-ilan-yazici.yml"))["jobs"]["yayin"]["steps"]
    u2_kor = [a for a in u2 if EK.ENV_ADIM_ANAHTAR in str(a.get("name"))][0]
    sab = EK._sablon_job("x")
    kor = [a for a in sab["steps"] if EK.ENV_ADIM_ANAHTAR in str(a.get("name"))][0]
    assert kor == u2_kor, "kapi korumasi adimi u2 ile birebir degil"
    # Onay denemesi adimi: GITHUB_OUTPUT'a deneme no; bos / gecersiz -> FAIL
    den = [a for a in sab["steps"] if a.get("id") == "onay"][0]["run"]
    tmp = Path(tempfile.mkdtemp(prefix="ydeneme_"))
    try:
        for deneme, bek in (("1", 0), ("3", 0), ("", 1), ("0", 1), ("x", 1)):
            out = tmp / "out"
            out.write_text("", encoding="utf-8")
            r = _kos(den, DENEME=deneme, GITHUB_OUTPUT=str(out))
            assert (r.returncode == 0) == (bek == 0), (deneme, r.returncode)
            if bek == 0:
                assert out.read_text(encoding="utf-8").strip() == f"deneme={deneme}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    kotu = []
    for ad, (job, w) in KAPILI.items():
        adim = _job(ad)[1]["steps"][0]["run"]
        for yazim, onay, od, kd, bek in (
                ("true", "success", "1", "1", 0), ("true", "success", "2", "2", 0),
                ("true", "success", "1", "2", 1),          # Re-run failed jobs: eski onay (deneme 1) deneme 2'de
                ("true", "success", "", "2", 1), ("true", "success", "1", "", 1),
                ("true", "skipped", "", "1", 1), ("true", "failure", "1", "1", 1), ("true", "cancelled", "1", "1", 1),
                ("true", "", "1", "1", 1), ("false", "skipped", "", "1", 0), ("false", "skipped", "", "2", 0),
                ("false", "success", "1", "1", 0), ("", "success", "1", "1", 1), ("evet", "success", "1", "1", 1)):
            r, isaret = _kos_isaret(adim, YAZIM=yazim, ONAY=onay, ONAY_DENEME=od, KOSU_DENEME=kd, REF="refs/heads/main")
            if (r.returncode == 0) != (bek == 0):
                kotu.append((ad, yazim, onay, od, kd, r.returncode, r.stdout[-200:]))
            # calisma ani kilidi: isaret YALNIZ onayli yazim modunda, bu kosu ve denemeyle yazilir
            if isaret != (f"SERDAR_YAYIN_ONAY=77.{kd}\n" if bek == 0 and yazim == "true" else ""):
                kotu.append((ad, "ISARET", yazim, onay, od, kd, isaret))
        # I4 1: yazim modu yalniz main ref'ten (eski dallardan tetiklenen main yml'leri icin savunma)
        for yazim, onay, od, ref, bek in (
                ("true", "success", "1", "refs/heads/eski-dal", 1), ("true", "success", "1", "", 1),
                ("true", "success", "1", "refs/tags/main", 1), ("true", "success", "1", "refs/heads/main-x", 1),
                ("false", "skipped", "", "refs/heads/eski-dal", 0), ("false", "skipped", "", "", 0)):
            r, isaret = _kos_isaret(adim, YAZIM=yazim, ONAY=onay, ONAY_DENEME=od, KOSU_DENEME="1", REF=ref)
            if (r.returncode == 0) != (bek == 0) or isaret:
                kotu.append((ad, "REF", yazim, ref, r.returncode, r.stdout[-200:]))
    assert not kotu, kotu


if __name__ == "__main__":
    n = 0
    for ad, f in sorted((k, v) for k, v in globals().items() if k.startswith("test_") and callable(v)):
        f()
        n += 1
        print(f"PASS {ad}")
    print(f"test_yayin_kilidi: {n}/{n} PASS")
