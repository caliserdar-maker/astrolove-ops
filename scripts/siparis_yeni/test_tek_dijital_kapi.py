#!/usr/bin/env python3
"""tek_dijital_kapi.py bilinen PASS / bilinen FAIL ornekleri. Tasarim depoda yok: ortamda TASARIM (acilmis tasarim + yeni altin paketi, semboller78 / semboller12), EK (acilmis tek burc dijital paketi),
PAKET_DIJITAL (hazir Oglak paketi: test_hat_dijital.sh SAKLA ciktisi; isim Testanna, not "gizli mesaj", Midnight Blue); yoksa cikis 3 (ATLANDI).   Bolum: 'kap' (saniyeler) | 'olcum' (~1 dk) | 'altin' (~5 dk)"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

S = Path(__file__).resolve().parent
HATA = []


def t(ad, kosul, ek=""):
    print(("ok   " if kosul else "HATA ") + ad + ("" if kosul else f" [{ek}]"), flush=True)
    HATA.extend([] if kosul else [ad])


def kap(T, EK, P):
    """dosya adlari, ZIP icerikleri, kilavuz (goruntu olculmez)"""
    Z = {n: f"AstroLoveArt_Capricorn_{n}.zip" for n in ("2_Print_Files_2x3_Ratio", "3_Print_Files_3x4_Ratio", "4_Print_Files_4x5_Ratio")}
    a, b, c = Z.values()

    def ekle(k):
        with zipfile.ZipFile(k / a, "a") as z:
            z.writestr("OZET.json", "x")

    def degis(k):
        (k / a).rename(k / "x"), (k / b).rename(k / a), (k / "x").rename(k / b)

    def kilavuz(k):
        p = next(k.glob("*Guide.pdf"))
        p.write_bytes(p.read_bytes() + b"x")

    for ad, f, istek, bek in (("dogru paket", lambda k: None, {}, 0), ("ZIP'te fazla dosya", ekle, {}, 1), ("iki ZIP'in adi yer degismis", degis, {}, 1), ("kilavuz degismis", kilavuz, {}, 1),
                              ("ZIP eksik", lambda k: (k / c).unlink(), {}, 1), ("baska burcun istegi", lambda k: None, {"cift": "SCORPIO"}, 1), ("baska rengin istegi", lambda k: None, {"renk": "DB"}, 1), ("beyaz istegine iki renk", lambda k: None, {"renk": "PW"}, 1)):
        with tempfile.TemporaryDirectory() as g:
            k = Path(g) / "k"
            k.mkdir()
            for p in P.iterdir():
                if p.suffix in (".zip", ".pdf"):
                    shutil.copy(p, k)
            f(k)
            (Path(g) / "i.json").write_text(json.dumps({"cift": "CAPRICORN", "isim1": "TESTANNA", "isim2": "", "mesaj": "gizli mesaj", "renk": "MB", **istek}))
            r = subprocess.run([sys.executable, str(S / "tek_dijital_kapi.py"), f"{g}/i.json", str(T), str(k), str(EK), "--kap"], capture_output=True, text=True)
            t(f"kap: {ad} -> {bek}", r.returncode == bek and f"KAP\n  {'FAIL' if bek else 'PASS'}" in r.stdout, r.stdout[-300:] + r.stderr[-300:])


def olcum(T, EK, P):
    """tek dosyanin tum olcumu (11x14, beyaz): dogru / yanlis isim / yanlis not / PDF'te baska goruntu / yanlis boy"""
    sys.path.insert(0, str(S))
    import tek_dijital_kapi as K
    z = zipfile.ZipFile(next(P.glob("*_5_Print_Files*.zip")))
    ad = "AstroLoveArt_Capricorn_Pure_White_11x14in"
    j, p, b = z.read(ad + ".jpg"), z.read(ad + ".pdf"), z.read("AstroLoveArt_Capricorn_Midnight_Blue_11x14in.pdf")
    i = dict(cift="CAPRICORN", isim1="TESTANNA", isim2="", mesaj="gizli mesaj", renk="MB")
    from concurrent.futures import ProcessPoolExecutor
    d = [("dogru", ad, p, {}, None), ("isim yanlis", ad, p, {"isim1": "TESTANNE"}, "isim"), ("not yanlis", ad, p, {"mesaj": "gizli mesai"}, "not"), ("istenmeyen not", ad, p, {"mesaj": ""}, "aciklanamayan_murekkep"),
         ("PDF'te baska goruntu", ad, b, {}, "pdf"), ("adi baska boy", ad.replace("11x14in", "4x5_ratio_up_to_16x20in"), p, {}, "piksel")]
    with ProcessPoolExecutor(2) as ex:
        for (n, *_, bek), (_, s, _) in zip(d, ex.map(K.tek, [(a + ".jpg", j, q, dict(i, **e), str(T), EK) for _, a, q, e, _ in d])):
            kalan = [k for k, v in s.items() if not v[0]]
            t(f"olcum: {n} -> {bek or 'PASS'}", (bek in kalan) if bek else not kalan, {k: s[k] for k in kalan})


def altin(T, EK):
    """isim / not / eclips / ortadaki burc altini ve kapali halkanin ici (Boga, lacivert, 11x14)"""
    import numpy as np
    g = tempfile.mkdtemp()
    subprocess.run(["bash", str(T / "standart/SON/kod/kur.sh"), g], check=True, stdout=subprocess.DEVNULL)
    os.environ.update(KUR=f"{g}/w", OGE=f"{g}/oge", PROJE=f"{T}/")
    sys.path[:0] = [str(S), str(T / "uretici"), str(T / "standart/ALTIN2"), str(EK / "zemin_sabit")]
    import uret
    uret.altin_ac(T / "standart/ALTIN2", "TAURUS_TAURUS")
    import cift_hazirla as C
    C.cift("TAURUS_TAURUS"), C.tek("TAURUS")
    import cift_ciz as CC
    CC.sec("TAURUS_TAURUS")
    import kapi_tek as KT
    import importlib.util                                  # tek burc paketinin KENDI dondurulmus zemin araci; ayni adli depo dosyasi (uret.py, kapi.py) degil
    spec = importlib.util.spec_from_file_location("puruzsuz_sabit", EK / "zemin_sabit/puruzsuz.py")
    P = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(P)
    import tek_dijital_kapi as K
    import tek_dijital_uret as PU
    import tek_uret as U
    import yeni_altin as YA
    W, H = U.BOY["11x14"]
    A = ("TAURUS", "MB", W, H, "OLIVIA", "April 28, 1994")
    eski = np.asarray(U.poster1(*A)).copy()
    im = YA.tek_poster(*A)
    yeni = np.asarray(im).copy()
    i = dict(cift="TAURUS", isim1="OLIVIA", isim2="", mesaj="April 28, 1994", renk="MB")
    y1, y2 = int(H * .775), int(H * .845)
    gri = yeni.copy()
    b = gri[y1:y2]
    gri[y1:y2] = np.where(b.max(2, keepdims=True) > 70, b.mean(2, keepdims=True).astype(np.uint8), b)
    yazi, dis = yeni.copy(), eski.copy()
    yazi[y1:] = eski[y1:]
    c = slice(int(H * .24), int(H * .50)), slice(int(W * .33), int(W * .67))
    dis[c] = yeni[c]
    for ad, a, bek in (("dogru", yeni, True), ("isim gri", gri, False), ("isim ve not eski altin", yazi, False), ("burc disinda her sey eski altin", dis, False), ("hepsi eski altin", eski, False)):
        s = K.altin_boya(a, i, T, KT)
        t(f"altin: {ad} -> {'PASS' if bek else 'FAIL'}", s[0] == bek, s)
    s = K.halka_ici(np.asarray(P.hazirla(im)), "MB")
    t("halka ici dokusuz -> FAIL", not s[0], s)
    PU.tam_poster(P)
    s = K.halka_ici(np.asarray(P.hazirla(im)), "MB")
    t("halka ici dokulu -> PASS", s[0], s)
    shutil.rmtree(g)


if __name__ == "__main__":
    if any(not os.path.exists(os.environ.get(v, "/yok")) for v in ("TASARIM", "EK", "PAKET_DIJITAL")):
        print("test_tek_dijital_kapi ATLANDI: tasarim yok")
        sys.exit(3)
    T, EK = (Path(os.environ[v]).resolve() for v in ("TASARIM", "EK"))
    b = sys.argv[1:] or ["kap", "olcum", "altin"]
    if "kap" in b:
        kap(T, EK, Path(os.environ["PAKET_DIJITAL"]))
    if "olcum" in b:
        olcum(T, EK, Path(os.environ["PAKET_DIJITAL"]))
    if "altin" in b:
        altin(T, EK)
    print("test_tek_dijital_kapi", "FAIL" if HATA else "PASS")
    sys.exit(1 if HATA else 0)
