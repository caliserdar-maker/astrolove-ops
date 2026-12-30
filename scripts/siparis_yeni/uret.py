#!/usr/bin/env python3
"""Yeni tasarim uretimi (23 Ara 2026; ayri kopya). istek.json + tasarim paketi -> teslim dosyasi + onizleme.

Tasarim kodu ve cizimler DEPODA DEGIL: Drive'daki tasarim paketi (TASARIM klasoru): standart/SON/kod (magaza standardi), standart/kaynak2,
uretici (boy_uret, cift_hazirla, cift_ciz; tek burc: tek_uret, parilti_tek.json), semboller12, semboller78/<CIFT>_ana.png, sembol_piksel_sha.json.
Yeni altin (istek "altin": 2) ayri pakettedir: standart/ALTIN2 (altin2.py, yeni_altin.py, tablolar.npy, ciftler.json, tablo/LISTE.json).
- Sembol ve iki burc simgesi onayli piksellerle ayni degilse DUR (dosya adi yetmez).
- Paketin ogeler dosyasinda cift sembolu yer tutucudur: cift secilmeden cizim baska ciftin sembolunu basamaz.
- Baski: PNG (kayipsiz, dokunulmaz). Dijital: halkasiz zemin (puruzsuz.py: ayni isik ve renk, ince film dokusu; altin, yazi, siyah, krem, beyaz degismez),
  sonra JPG, 20 MB altina sigan en ince ayrinti (4:4:4). Onizleme her teslimde ayni aractan gecer. Kapidan (zemin_kontrol.py) gecmeyen dosya yazilmaz: DUR.
  Serdar 23 Ara 16:14 (kalici kural) ve 16:54 ("Evet, dijital dosyalar da").
Kullanim: uret.py ISTEK.json TASARIM CIKTI_KLASORU"""
import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from girdi import KOK, SET_DUVAR, SET_ONIZLEME, SET_PANO, cizimler, dosya_adi  # noqa: E402
from puruzsuz import hazirla, kaydet as ekran_kaydet  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
DIJITAL_HEDEF = 19_500_000                                 # Etsy siniri 20 MB (docs/OLCU_TABLOSU.md)


def piksel_sha(yol):
    a = np.asarray(Image.open(yol))
    return hashlib.sha256(repr(a.shape).encode() + a.tobytes()).hexdigest()


def sembol_denetle(T, cift):
    liste = json.loads((T / "sembol_piksel_sha.json").read_text())
    s78, s12 = cizimler(cift)
    for ad in [f"semboller78/{c}_ana.png" for c in s78] + [f"semboller12/{b}.png" for b in s12]:
        if piksel_sha(T / ad) != liste[Path(ad).name]:
            raise SystemExit(f"DUR: {Path(ad).name} onayli cizimle ayni degil")


def harf_denetle(i, T):
    """isim Cinzel, mesaj Cormorant Italic yazi tipinde olmali; yoksa DUR (hangi harf oldugu yazilmaz)"""
    from fontTools.ttLib import TTFont
    for alan, f in (("isim1", "Cinzel-VF.ttf"), ("isim2", "Cinzel-VF.ttf"), ("mesaj", "Corm-Italic-VF.ttf")):
        if any(ord(c) not in TTFont(str(T / "standart/SON/kod/run" / f)).getBestCmap() for c in i[alan]):
            print(f"DUR: {alan} alaninda yazi tipinde olmayan harf ya da isaret var")
            raise SystemExit(2)                            # siparis bilgisi: insan bakar


def altin_ac(A, cift):
    """altin2 paketi (paket_altin.py): 78 tablo tek dosyada, 1/256 basamak, komsu farklari. Yalniz bu ciftin tablosu yeni_altin'in bekledigi yere yazilir;
    altin2 onu paketteki tablo/LISTE.json ozetiyle denetler."""
    z = np.load(A / "tablolar.npy", mmap_mode="r")[:, json.loads((A / "ciftler.json").read_text()).index(cift)].astype(np.int32)
    z = z[0] | z[1] << 8
    F = np.cumsum(np.cumsum((z >> 1) ^ -(z & 1), axis=1), axis=0) % 65536
    (A / "tablo").mkdir(exist_ok=True)
    np.savez(A / "tablo" / f"{cift}.npz", F=(F / 256).astype(np.float32))


def ciz(i, T, gecici):
    for ad in ("ALTIN", "ALTIN2_TABLO", "ECL_KAT", "ES", "HIZA", "KUCUK", "ORTA", "QS", "SEM"):   # tasarim kodunun deneme ayarlari: disaridan gelirse baska poster cizilir
        os.environ.pop(ad, None)
    subprocess.run(["bash", str(T / "standart/SON/kod/kur.sh"), str(gecici)], check=True, stdout=subprocess.DEVNULL)
    os.environ.update(KUR=f"{gecici}/w", OGE=f"{gecici}/oge", PROJE=f"{T}/")
    sys.path.insert(0, str(T / "uretici"))
    if i.get("set"):                                        # poster seti; 3'lu: [sol, orta, sag]
        sys.path[:0] = [str(T / "standart/ALTIN2")]
        os.environ.update(TEK=str(T / "uretici"), ALTIN2=str(T / "standart/ALTIN2"))
        altin_ac(T / "standart/ALTIN2", i["cift"])
        if not (T / "uretici/yildiz_set.json").is_file():   # yoksa cizim kodu kendisi yeni yildiz yeri uretir
            raise SystemExit("DUR: paket")
        if i["set"] == 2:                                   # 2'li set: [sol, sag]; tasarim 5 = kesin hal (Serdar 23 Ara 14:30)
            if not (T / "uretici/yildiz_ikili4.json").is_file():
                raise SystemExit("DUR: paket")
            os.environ.update(SET=str(T / "uretici"))
            import ikili4 as Q
            return Q.takim(5, i["burc1"], i["burc2"], i["renk"], *Q.BOY[i["olcu"]], i["isim1"], i["isim2"]), Q.kaydet
        import set_uret as Q
        return Q.takim("UC", i["burc1"], i["burc2"], i["renk"], *Q.BOY[i["olcu"]], i["isim1"], i["isim2"], i["mesaj"]), Q.kaydet
    if i.get("hayvan"):                                     # kedi / kopek posteri (kesin tasarim: Serdar 23 Ara 17:40, boy "3")
        H, cift = T / "uretici/hayvan", i["cift"] if i["burc2"] else f"{i['burc1']}_{i['burc1']}"
        sys.path[:0] = [str(H), str(T / "standart/ALTIN2")]
        os.environ.update(RENK=i["renk"], BOYUT="3")
        import cift_hazirla as C
        C.cift(cift)
        for b in set(cift.split("_")):
            C.tek(b)
        altin_ac(T / "standart/ALTIN2", cift)
        import cift_ciz as Z
        Z.sec(cift)                                         # paketteki yer tutucu cizimler kalmasin
        import ornek as O
        return O.poster({"KEDI": "KEDI", "KOPEK": "KOPEK_2"}[i["hayvan"]], "B" if i["burc2"] else "A", *O.T.BOY[i["olcu"]], i["burc1"], i["isim1"], i["mesaj"],
                        i["burc2"] or None, i["isim2"] or None), O.BU.kaydet
    if "_" not in i["cift"]:                                # tek burc posteri
        if i["teslim"] != "baski" or i["altin"] != 2:       # dijital ilan 5 oranlik paket ister: tek_dijital_uret.py
            raise SystemExit("DUR: tek burc dijital bu betikle uretilmez")
        if not (T / "uretici/parilti_tek.json").is_file():  # yoksa cizim kodu kendisi yeni yildiz yeri uretir
            raise SystemExit("DUR: paket")
        b2 = f"{i['cift']}_{i['cift']}"                     # yeni altin (Serdar 23 Ara 13:35), burcun kendi ciftinin tablosu
        sys.path.insert(0, str(T / "standart/ALTIN2"))
        altin_ac(T / "standart/ALTIN2", b2)
        import cift_hazirla as C
        C.cift(b2), C.tek(i["cift"])
        import cift_ciz as Z
        Z.sec(b2)                                           # paketin ogeler dosyasinda cift sembolu yer tutucudur; secilmezse altin boyamasi durur
        import tek_uret as U
        import yeni_altin as YA
        import kova_sembol
        (kova_sembol.uygula if i.get("kova") else kova_sembol.geri_al)(U)      # ayni surecte onceki siparisten kalmasin
        return YA.tek_poster(i["cift"], i["renk"], *U.BOY[i["olcu"]], i["isim1"], i["mesaj"]), U.kaydet
    import cift_hazirla as C
    C.cift(i["cift"])
    for b in set(i["cift"].split("_")):
        C.tek(b)
    import cift_ciz as Z
    poster = i["renk"], *Z.BOY[i["olcu"]], (i["isim1"], i["isim2"], i["mesaj"])
    if i["altin"] == 2:                                     # yeni altin (Serdar 23 Ara 13:35)
        sys.path.insert(0, str(T / "standart/ALTIN2"))
        altin_ac(T / "standart/ALTIN2", i["cift"])
        import yeni_altin as YA                             # tablo eksik, bozuk ya da baska ciftinse durur
        return YA.cift_poster(i["cift"], *poster), Z.kaydet
    Z.sec(i["cift"])
    return Z.poster(*poster), Z.kaydet


def kucult(im, boy):
    """kayan noktada ucgen suzgec (BOX tam kat olmayan boyda altin kenari dalgalandirir), titresimle yuvarlanir (gecis basamaklanmasin; kapi: kesit_olcum.onizleme_denetle)"""
    F = np.stack([np.asarray(c.convert("F").resize(boy, Image.BILINEAR), np.float32) for c in im.convert("RGB").split()], -1)
    r = np.random.default_rng(7)
    F += r.random(F.shape, dtype=np.float32) - r.random(F.shape, dtype=np.float32)
    return Image.fromarray(np.clip(np.round(F), 0, 255).astype(np.uint8))


def onizleme(im, yol, isikli, uzun=2000):
    """uzun kenari 2000 onizleme, halkasiz zemin"""
    k = uzun / max(im.size)
    ekran_kaydet(hazirla(kucult(im, tuple(round(x * k) for x in im.size)), tam_sayfa=isikli), str(yol))


def onizleme_yap(teslim, mo, uzun=2000, seed=7):
    """Musteri onizlemesi. siparis_onizle/kesit_olcum.onizleme_yap ile ayni yontem (kayan noktada kucultme + TPDF + Gauss titresim, JPEG q95 luma, kroma 1,
    4:4:4), TEK fark suzgec: BOX tam kat olmayan boyda (5x7, 11x14, A...) sirayla 1 / 2 ya da 2 / 3 pikseli ortaliyor, altin kenar dalgali cikiyordu;
    BILINEAR = ucgen suzgec. Oradaki dosya eski siparis_v2 hattinin ONAYLI_BETIKLER'inde dondurulmus: bu yuzden degistirilmedi, burada kendi kopyasi var."""
    with Image.open(teslim) as it:
        rgb = it.convert("RGB")
    k = uzun / max(rgb.size); hw = (round(rgb.width * k), round(rgb.height * k))
    F = np.stack([np.asarray(c.convert("F").resize(hw, Image.BILINEAR), np.float32) for c in rgb.split()], -1); r = np.random.default_rng(seed)
    n = r.random(F.shape, dtype=np.float32) - r.random(F.shape, dtype=np.float32) + r.standard_normal(F.shape, dtype=np.float32)
    U, b = Image.fromarray(np.clip(np.round(F + n), 0, 255).astype(np.uint8)), io.BytesIO()
    U.save(b, "JPEG", quality=95, subsampling=0); luma = list(Image.open(b).quantization[0])
    U.save(mo, "JPEG", qtables=[luma, [1] * 64], subsampling=0, dpi=(300, 300), optimize=True)


def set_onizleme(yollar, mo):
    """panolar yan yana, gri duvarda, tek onizleme (musteri seti asili gorsun), halkasiz zemin"""
    en, ara = SET_ONIZLEME
    P = []
    for y in yollar:
        with Image.open(y) as p:
            P.append(kucult(p, (en, round(en * p.height / p.width))))
    im = Image.new("RGB", (len(P) * (en + ara) + ara, P[0].height + 2 * ara), SET_DUVAR)
    for n, p in enumerate(P):
        im.paste(p, (ara + n * (en + ara), ara))
    ekran_kaydet(hazirla(im), str(mo))


def main(a):
    i, T, K = json.loads(Path(a[0]).read_text(encoding="utf-8")), Path(a[1]).resolve(), Path(a[2]).resolve()
    os.umask(0o077)
    K.mkdir(parents=True, exist_ok=True)
    if any(K.iterdir()):
        raise SystemExit("DUR: cikti klasoru bos degil (eski siparis dosyasi karisabilir)")
    sembol_denetle(T, i["cift"])
    harf_denetle(i, T)
    with tempfile.TemporaryDirectory(prefix="yeni_") as g:
        try:                                               # tasarim kodunun ekrana yazdigi (isim gecebilir) gosterilmez
            with contextlib.redirect_stdout(io.StringIO()):
                im, kaydet = ciz(i, T, Path(g))
        except (Exception, SystemExit) as e:
            raise SystemExit(f"DUR: cizim durdu ({type(e).__name__})") from None
    ad, q = dosya_adi(i), None
    isikli = i["renk"] in ("MB", "BN", "EN")                # dosyanin tamami tek poster: doku sembolun ici dahil butun zemine; siyah, krem, beyaz dokulanmaz
    if i.get("set"):
        yollar = [K / f"{ad}_{n}_{p}.png" for n, p in enumerate(SET_PANO[i["set"]], 1)]
        for p, yol in zip(im, yollar):
            kaydet(p, str(yol))
        set_onizleme(yollar, K / f"{ad}_Preview.jpg")
        print("URETIM", json.dumps(dict(dosya=[y.name for y in yollar], MB=[round(y.stat().st_size / 1e6, 1) for y in yollar])))
        return 0
    if i["teslim"] == "baski":
        yol = K / f"{ad}.png"
        kaydet(im, str(yol))
    else:
        yol = K / f"{ad}.jpg"
        q, _ = ekran_kaydet(hazirla(im, tam_sayfa=isikli), str(yol), sinir=DIJITAL_HEDEF)
    onizleme(im, K / f"{ad}_Preview.jpg", isikli)
    print("URETIM", json.dumps(dict(dosya=yol.name, MB=round(yol.stat().st_size / 1e6, 1), jpg_ayrinti=q)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
