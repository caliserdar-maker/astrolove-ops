#!/usr/bin/env python3
"""Kisiye ozel DIJITAL urunlerin uretimi (24 Ara 2026). Tasarim kodu DEPODA DEGIL: her urunun onayli uretim klasoru dondurulmus paket olarak Drive'dadir (config/siparis_ozel_paket.json).

Paket icindeki dosyalar proje klasorundeki yerlesimle durur; ac() paketin KENDI dosyalarindaki "/mnt/project-files/" yolunu acildigi klasore cevirir. Siparis tasarim paketinin dosyalari ham acilir (yolu PROJE degiskeninden alir): yeni urun, proje klasoru gorunmeyen bir ortamda da denenir.
TASARIM: siparis tasarim paketi + yeni altin paketi + urun paketi ayni klasorde; cift cizimleri semboller78 / semboller12 altinda (onayli piksellerle ayni olmali).
Kullanim: ozel_uret.py ISTEK.json TASARIM CIKTI_KLASORU   |   --ac PAKET.tar.xz TASARIM   |   --paket URUN (uzak yol ve sha satirlari)   |   --pdf-mi URUN   |   --maske ISTEK.json   |   --onizleme ISTEK.json CIKTI_KLASORU"""
import contextlib
import io
import json
import os
import pickle
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import girdi  # noqa: E402
import ozel  # noqa: E402

PAKET = girdi.KOK / "config" / "siparis_ozel_paket.json"
KAYNAK = "/mnt/project-files/"
ARA = re.compile(rb"/tmp/dh(?=[/'\"])")                    # PDF urunlerinin calisma klasoru: pakette dh/
GENEL = girdi.ALTIN_ORNEK                                  # standart/ALTIN2/yeni_altin.GENEL: cifte bagli olmayan ogelerin altini
ONIZLE = {"bulusma": [("Phone.pdf", [0, 1]), ("Deck_Letter.pdf", [1, 18]), ("Extras.zip/Extras_Letter.pdf", [2, 3, 4]), ("Deck_Letter.pdf", [20])],
          "onikiev": [("Houses_*_Letter.pdf", [0, 1, 3, 4, 5, 18]), ("Letter_print.pdf", [0]), ("By_Moonlight.pdf", [0])],
          "gelinoyun": [("Midnight_Blue.zip/Blue_5x7_Cards.pdf", [0, 1, 2, 6, 7, 9, 12]), ("Midnight_Blue.zip/Blue_Letter.pdf", [4]), ("Black_Cream_and_White.zip/Cream_5x7_Cards.pdf", [12]), ("Couple.pdf", [0])],
          "dogumraporu": [("Report_Tablet_or_Print_*.pdf", [0, 1, 2, 3, 4, 5, 6, 7]), ("Report_for_Phone_*.pdf", [0, 1, 2, 3])]}      # (dosya sonu, sayfalar)
TAKVIM = re.compile(rb"/tmp/astro(?=[/'\"])")             # takvimin gok hesabi: pakette takvim/astro
METIN = {".py", ".js", ".mjs", ".sh", ".css", ".html", ".json"}


def ac(tar, T):
    """paketi acar: ayni adli dosya tasarim klasorunde VARSA ayni olmali (sessizce ezilmez)"""
    T = Path(T).resolve()
    with tarfile.open(tar) as t:
        for u in t:
            h = (T / u.name).resolve()
            if not u.isfile() or T not in h.parents:
                raise SystemExit("DUR: paket icerigi")
            ham = b = t.extractfile(u).read()
            if h.suffix in METIN:
                b = TAKVIM.sub(f"{T}/takvim/astro".encode(), ARA.sub(f"{T}/dh".encode(), b.replace(KAYNAK.encode(), f"{T}/".encode()))).replace(b"/tmp/v/bin/python", sys.executable.encode())
            if h.exists() and h.read_bytes() not in (b, ham):          # tasarim paketi ham acilir
                raise SystemExit(f"DUR: paketler cakisiyor ({u.name})")
            h.parent.mkdir(parents=True, exist_ok=True)
            h.write_bytes(b)


def ortam(i, T, g):
    """cizim kodunun ortami: magaza standardi kurulur, ciftin onayli cizimleri denetlenip hazirlanir, yalniz bu ciftin altin tablosu acilir"""
    import uret
    uret.sembol_denetle(T, i["cift"])
    subprocess.run(["bash", str(T / "standart/SON/kod/kur.sh"), str(g)], check=True, stdout=subprocess.DEVNULL)
    uret.altin_ac(T / "standart/ALTIN2", i["cift"])
    e = {k: v for k, v in os.environ.items() if k not in ("ALTIN", "ALTIN2_TABLO", "ECL_KAT", "ES", "HIZA", "KUCUK", "ORTA", "QS", "SEM", "KUC", "PURUZSUZ")}   # tasarim kodunun deneme ayarlari
    e.update(KUR=f"{g}/w", OGE=f"{g}/oge", PROJE=f"{T}/", PYTHONPATH=str(T / "uretici"), PYTHONDONTWRITEBYTECODE="1")
    kod = "import sys,cift_hazirla as C;C.cift(sys.argv[1]);[C.tek(b) for b in set(sys.argv[1].split('_'))]"
    calis([sys.executable, "-c", kod, i["cift"]], e, i)
    return e


def calis(k, e, i, cwd=None):
    """uretim adimi; ciktisi musteri adini tasiyabilir: ekrana yazilmaz. Hata satirindan yalniz adi bilinen neden soylenir."""
    r = subprocess.run(k, env=e, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        son = (r.stderr.strip().splitlines() or [""])[-1]
        if any(s in son + r.stdout[-2000:] for s in ("yazi tipinde olmayan harf", "harf disi karakter", "fontta olmayan karakter", "noktalama yan yana", "8 puntodan kucuk", "yazi tipinde olmayan karakter", "harfi yazilamiyor")):
            print("GIRDI DUR OZEL_ISIM_HARF")
            print(f"YAPILACAK: {girdi.yapilacak('OZEL_ISIM_HARF')}")
            raise SystemExit(2)
        m = re.match(r"DUR: ([^:]{1,20}): (.*)", son)          # dogum raporunun kendi durma nedenleri; k: sabit ad ya da gezegen
        if m and "gun burc degistiriyor" in m[2]:
            print("GIRDI DUR OZEL_SAAT_GEREK")
            print(f"YAPILACAK: {girdi.yapilacak('OZEL_SAAT_GEREK')}")
            raise SystemExit(2)
        if m and i["urun"] in RAPOR:
            raise SystemExit(f"DUR: RAPOR {re.sub(r'[^A-Za-z ]', '', m[1])}: elle bakilmali, siparis konusuna yaz")
        if m := re.fullmatch(r"ModuleNotFoundError: No module named '(\w+)'", son):      # musteri bilgisi degil
            raise SystemExit(f"DUR: eksik program parcasi {m[1]} (gereksinim.txt)")
        if i["urun"].startswith("takvim"):
            kod = next((k for s, k in (("basilamayan", "OZEL_ISIM_HARF"), ("burcuna uymuyor", "OZEL_BURC_TARIH_UYMUYOR"), ("ayri tarih dusuyor", "OZEL_TAKVIM_COK_TARIH")) if s in son), None)
            if kod:
                print(f"GIRDI DUR {kod}")
                print(f"YAPILACAK: {girdi.yapilacak(kod)}")
                raise SystemExit(2)
            oz = Path(k[-1]) / "OZET.json"
            if oz.is_file() and (m := re.search(r"No such file or directory: '(\w+)'", " ".join(map(str, json.loads(oz.read_text(encoding="utf-8")).get("hatalar", {}).values())).replace("\\'", "'"))):
                raise SystemExit(f"DUR: eksik arac {m[1]}")      # musteri bilgisi degil
            raise SystemExit("DUR: TAKVIM programi durdu: " + ("yazi sigmiyor" if "sigmi" in son + r.stdout else "elle bakilmali, takvim konusuna yaz"))
        if "bolunme cizgisi elle ayar" in son:
            raise SystemExit("DUR: BOLUNME_YERI (bu ciftin sembolu icin bolunme yeri elle secilmeli: tasarim konusuna yaz)")
        if son.startswith("DUR: kapi"):
            raise SystemExit("DUR: TASARIM_KAPISI (cizimin kendi zemin kontrolu gecmedi)")
        raise SystemExit(f"DUR: uretim adimi {Path(k[1]).name if len(k) > 1 and not k[1].startswith('-') else 'hazirlik'}: {'ISLEM_OLDURULDU' if r.returncode < 0 else son.split(':')[0].split('(')[0][:60]}")
    return r.stdout


def ikitelefon(i, T, g, K):
    e = ortam(i, T, g)
    B = "dijital-50-fikir/ornekler/iki-telefon-tek-sembol"
    calis([sys.executable, str(T / B / "uretici/genis_yay.py"), i["cift"], i["renk"], i["isim1"], i["isim2"], str(g / "o"), "m"], e, i)
    from tek_dijital_uret import isaretsiz
    for p in sorted((g / "o").glob("AstroLoveArt_*.jpg")):
        (K / p.name).write_bytes(isaretsiz(p.read_bytes()))           # araclarin ic isareti musteriye gitmez; goruntu baytlari ayni
    shutil.copyfile(T / B / "SON/AstroLoveArt_Lock_Screens_Read_Me.pdf", K / "AstroLoveArt_Lock_Screens_Read_Me.pdf")


def pdf_ortam(i, T, g):
    """PDF urunleri: 12 burc simgesi denetlenir, genel altin tablosu da acilir, dh/ calisma klasoru ayarlanir. node + playwright: hat.sh (pdf_ortam.sh) kurar."""
    import uret
    liste = json.loads((T / "sembol_piksel_sha.json").read_text())
    for b in ozel.BURC:
        if uret.piksel_sha(T / f"semboller12/{b.upper()}.png") != liste[f"{b.upper()}.png"]:
            raise SystemExit(f"DUR: {b} simgesi onayli cizimle ayni degil")
    e = ortam(i, T, g)
    uret.altin_ac(T / "standart/ALTIN2", GENEL)
    p = g / "w/p2/ogeler.pkl"                              # siparis paketinde ornek ciftin cizimleri bos yer tutucudur: bu ciftin cizimleri konur
    o = pickle.loads(p.read_bytes())
    o["ana"] = pickle.loads((g / f"oge/{i['cift']}.pkl").read_bytes())["ana"]
    o["i1"], o["i2"] = (pickle.loads((g / f"oge/_{b}.pkl").read_bytes()) for b in i["cift"].split("_"))
    p.write_bytes(pickle.dumps(o))
    e.update(OUT=f"{T}/dh/img", PY=sys.executable, OMP_NUM_THREADS="1")
    return e


MUAF = "import sys,json,runpy;m=json.loads(sys.argv[1]);sys.argv=sys.argv[2:];sys.path.insert(0,sys.argv[0].rsplit('/',1)[0]);import ortak;ortak.Belge.muaf=m;runpy.run_path(sys.argv[0],run_name='__main__')"


def bulusma(i, T, g, K):
    """78 Bulusma Karti: gorseller, sonra PDF'ler (3'er 3'er); teslim paketini urunun kendi paket.py'si kurar"""
    e, D, sip = pdf_ortam(i, T, g), g / i["renk"], g / "sip.json"
    D.mkdir()
    a = {k: i[k] for k in ("isim1", "burc1", "isim2", "burc2", "dogum1", "dogum2", "renk", "gun", "yer", "sarki") if i[k]}
    sip.write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
    calis([sys.executable, str(T / "dh/kart/gorsel80.py"), str(sip), str(g / "h")], e, i)
    muaf = json.dumps([m.replace("'", "\u2019") for m in (i["yer"], i["sarki"]) if m])      # musterinin kendi sozu ilan metni kuralina takilmaz
    L = [(f"{a}_{k}", t, k) for a, t in (("deck", "tam"), ("extras", "ek")) for k in ("letter", "a4")] + [("phone", "telefon")] + [(f"deck_{k}_white", "tam", k, "beyaz") for k in ("letter", "a4") if i["renk"] != "PW"]
    with ThreadPoolExecutor(3) as h:
        list(h.map(lambda x: calis([sys.executable, "-c", MUAF, muaf, str(T / "dh/kart/uret80.py"), str(sip), str(g / "h"), str(D / f"{x[0]}.pdf"), *x[1:]], e, i), L))
    calis([sys.executable, str(T / "yeni-dijital-urunler/paket.py"), "kart", str(D), ozel.latin_harf(i["isim1"]), ozel.latin_harf(i["isim2"]), str(g / "paket")], e, i)
    for p in (g / "paket").iterdir():
        shutil.move(p, K / p.name)


def onikiev(i, T, g, K):
    """Cift oyunu: urunun kendi siparis adimi (siparis.py) uretir ve kendi kapilarindan gecirir"""
    e = pdf_ortam(i, T, g)
    e["REPO"] = str(girdi.KOK)
    calis([sys.executable, str(T / "yeni-dijital-urunler/11-burc-cift-oyunu/surum6/uretici/siparis.py"), "--burc1", i["burc1"], "--ad1", i["isim1"], "--burc2", i["burc2"], "--ad2", i["isim2"],
           "--renk", i["renk_ad"].replace("_", " "), "--cikti", str(g / "o")], e, i)
    for p in (g / "o/deneme/teslim").iterdir():
        shutil.move(p, K / p.name)


def gelinoyun(i, T, g, K):
    """Gelin partisi oyunlari: sembol klasoru, 6 renkte uretim + urunun butun kapilari (yap3.sh), 5 dosyalik paket"""
    e, U, P = pdf_ortam(i, T, g), T / "yeni-dijital-urunler/06-gelin-partisi-oyunlari/surum8/uretici", "siparis"
    isim = [i[f"isim{n}"].replace("'", "\u2019") for n in (1, 2)]
    # ad_onay: bas harfi kucuk parca (Maria de Luz) ya da kisa BUYUK ad musterinin yazdigi gibi basilir
    s = {f"p{n}": {"ad": a, "burc": i[f"burc{n}"], **({"ad_onay": True} if any(x[0].islower() for x in re.split(r"[ -]+", a) if x) or (len(a) > 2 and a == a.upper()) else {})} for n, a in enumerate(isim, 1)}
    ay = [i[f"dogum{n}"].split()[0] for n in (1, 2)]
    s.update(etkinlik=i["etkinlik"], cevap={"quiz": [*i["cevap"][:8], *ay], **({"tanisma": i["cevap"][8]} if i["cevap"][8] else {})})
    (g / "sip.json").write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    calis([sys.executable, str(U / "varlik.py"), str(g / "img"), i["cift"]], e, i)
    calis(["bash", str(U / "yap3.sh"), str(g / "sip.json"), str(g / "img"), P, "jpg"], e, i, cwd=U)
    calis([sys.executable, str(U / "paket3.py"), str(g / "sip.json"), P, str(g / "paket")], e, i, cwd=U)
    for p in (g / "paket").iterdir():
        shutil.move(p, K / p.name)


RAPOR = {"dogumraporu"}
GOK = "import sys,json,gok;from datetime import datetime;print(json.dumps([{b:gok.lon(b,gok.jd(datetime.fromisoformat(t))) for b in gok.BODIES[:10]} for t in sys.argv[1:]]))"


def gok_denetle(i, T, e, tarih, saat, tz):
    """raporun gezegen hesabi bagimsiz hesapla ayni burclari vermeli; sinira cok yakin gezegende DUR (yanlis burc yazmaktansa insan bakar)"""
    import gokyuzu
    z = [gokyuzu.an(tarih, saat, tz)] if saat else gokyuzu.gun(tarih, tz)
    u = json.loads(calis([sys.executable, "-c", GOK, *(x.isoformat() for x in z)], dict(e, PYTHONPATH=str(T / "dh/r7")), i))
    gecti, neden = gokyuzu.burc_kesin(tarih, saat, tz, u)
    if not gecti:
        raise SystemExit(f"DUR: GOK_HESABI {neden}: elle bakilmali, siparis konusuna yaz")


def rapor_ortam(T, g, i):
    """tek kisilik PDF urunu: ortam altin ornegi ciftle kurulur (o cift basilmaz)"""
    e = pdf_ortam(dict(i, cift=GENEL), T, g)
    e["RENK"] = i["renk"]
    return e


def dogumraporu(i, T, g, K):
    """Dogum haritasi raporu: tablet / baski PDF'i + telefon PDF'i. sinir_onay, saat_onay, yer_onay: raporun "elle bak" dedigi yerler burada bagimsiz hesap ve sehir tablosuyla denetlendi"""
    e, sip = rapor_ortam(T, g, i), g / "sip.json"
    gok_denetle(i, T, e, i["tarih"], i["saat"], i["tz"])
    a = {k: i[k] for k in ("tarih", "saat", "tz", "enlem", "boylam", "yer", "ithaf", "bugun")}
    sip.write_text(json.dumps(dict(a, isim=i["isim1"], yer_onay=True, sinir_onay=True), ensure_ascii=False), encoding="utf-8")
    calis([sys.executable, str(T / "dh/r7/rapor3.py"), str(sip), str(g / "rapor.pdf"), str(g / "h"), "--telefon"], e, i, cwd=T / "dh/r7")
    calis([sys.executable, str(T / "yeni-dijital-urunler/paket.py"), "rapor", str(g / "rapor.pdf"), ozel.latin_harf(i["isim1"]), "-", str(g / "paket")], e, i)
    for p in (g / "paket").iterdir():
        shutil.move(p, K / p.name)


def takvim(i, T, g, K):
    """2027 cift takvimi: dijital (secilen renk + koyu renkte krem kopya; US Letter ve A4 PDF) ya da basili (26 PNG). Cizim, sayfa kapilari ve PDF kapisi tasarimin kendi programinda"""
    import uret
    e, s = ortam(i, T, g), i["takvim"]
    uret.altin_ac(T / "standart/ALTIN2", GENEL)
    e.update(EBG_ITALIK=str(girdi.KOK / "assets/fonts/EBGaramond-Italic.ttf"))
    sip = dict(cift=i["cift"], isim1=i["isim1"], isim2=i["isim2"], renk=i["renk"], urun="basili" if i["teslim"] == "baski" else "dijital", dogum1=i["dogum1"], dogum2=i["dogum2"], **s)
    (g / "sip.json").write_text(json.dumps(sip, ensure_ascii=False), encoding="utf-8")
    calis([sys.executable, str(T / "takvim/siparis_uret.py"), str(g / "sip.json"), str(g / "c")], e, i, cwd=T / "takvim")
    if json.loads((g / "c/OZET.json").read_text(encoding="utf-8"))["sonuc"] != "PASS":
        raise SystemExit("DUR: TAKVIM kapisi gecmedi")
    L = json.loads((g / "c/OZET.json").read_text(encoding="utf-8"))["dosyalar"]
    uzun = i["teslim"] != "baski" and max(map(len, L)) > 70      # Etsy: ad en cok 70 harf; sigmazsa isimler BUTUN dosya adlarindan cikar
    for n in L:
        kisa = re.sub(r"(_2027_).*?(_(?:Midnight_Blue|Burgundy_Night|Emerald_Night|Deep_Black|Light_Cream|Pure_White)_)", r"_2027\2", n) if uzun else n
        shutil.move(g / "c" / n, K / kisa)


URET = {"takvim": takvim, "takvim_basili": takvim, "ikitelefon": ikitelefon, "bulusma": bulusma, "onikiev": onikiev, "gelinoyun": gelinoyun, "dogumraporu": dogumraporu}


def pano(L, en):
    """goruntuleri satirda "en" tane, acik gri zeminde yan yana dizer"""
    from PIL import Image
    satir = [L[n:n + en] for n in range(0, len(L), en)]
    H = max(m.height for m in L) + 20
    a = Image.new("RGB", (max(sum(m.width + 20 for m in r) for r in satir) + 20, H * len(satir) + 20), (205, 203, 200))
    for y, r in enumerate(satir):
        x = 20
        for m in r:
            a.paste(m, (x, H * y + 20))
            x += m.width + 20
    return a


def onizleme(i, K):
    """Serdar'in bakacagi kucuk goruntu (musteriye gitmez): teslim edilecek JPG'ler ya da PDF'lerin secili sayfalari yan yana"""
    import uret
    from PIL import Image
    ad = K / f"AstroLoveArt_{ozel.AD[i['urun']]}_{i['renk_ad']}_Preview.jpg"
    if i["urun"] == "takvim_basili":
        L = []
        for p in sorted(K.glob("AstroLoveArt_*_Print_*.png")):
            with Image.open(p) as m:
                L.append(m.convert("RGB").resize((round(620 * m.width / m.height), 620), Image.LANCZOS))
        return pano(L, 5).save(ad, quality=93, subsampling=0)
    if i["urun"] == "takvim":                       # Letter boyunun butun sayfalari (koyu renkte iki dosya)
        import pypdfium2
        L = [p[n].render(scale=620 / p[n].get_size()[1]).to_pil().convert("RGB") for z in sorted(K.glob("AstroLoveArt_*US_Letter*.pdf")) for p in [pypdfium2.PdfDocument(z)] for n in range(len(p))]
        return pano(L, 5).save(ad, quality=93, subsampling=0)
    if i["urun"] in ozel.PDF:
        import pypdfium2
        L = []
        for son, sayfalar in ONIZLE[i["urun"]]:
            z = next(K.glob(f"AstroLoveArt_*{son.split('/')[0]}"))
            veri = zipfile.ZipFile(z).read(next(n for n in zipfile.ZipFile(z).namelist() if n.endswith(son.split("/")[1]))) if "/" in son else z.read_bytes()
            p = pypdfium2.PdfDocument(veri)
            p.init_forms()                                 # doldurulmus kutular da gorunsun
            L += [p[n].render(scale=900 / p[n].get_size()[1]).to_pil().convert("RGB") for n in sayfalar]
        return pano(L, 4).save(ad, quality=93, subsampling=0)
    L = [Image.open(p).convert("RGB") for a in ("Left", "Right", "Home_Screen") for p in K.glob(f"AstroLoveArt_*{a}.jpg")]
    w, h = L[0].size
    a = Image.new("RGB", (3 * w + 200, h), (205, 203, 200))
    for n, m in enumerate(L):
        a.paste(m, (n * w + (200 if n == 2 else 0), 0))               # sol ve sag bitisik: birlesme de gorunur
    return uret.kucult(a, (round(1500 * a.width / a.height), 1500)).save(ad, quality=95, subsampling=0)


def main(a):
    if a[0] == "--ac":
        return ac(a[1], a[2])
    if a[0] == "--pdf-mi":
        return print(int(a[1] in ozel.PDF))
    if a[0] == "--paket":
        for p in json.loads(PAKET.read_text(encoding="utf-8"))[a[1]]:
            print(p["uzak"], p["sha"])
        return None
    i = json.loads(Path(a[-1 if a[0] == "--maske" else -2 if a[0] == "--onizleme" else 0]).read_text(encoding="utf-8"))
    os.umask(0o077)
    if a[0] == "--maske":
        return print(*("::add-mask::" + m.replace("%", "%25") for m in ozel.gizli(i)), sep="\n")
    if a[0] == "--onizleme":
        return onizleme(i, Path(a[-1]))
    T, K = Path(a[1]).resolve(), Path(a[2])
    K.mkdir(parents=True, exist_ok=True)
    if any(K.iterdir()):
        raise SystemExit("DUR: cikti klasoru bos degil")
    with tempfile.TemporaryDirectory(prefix="ozel_") as g, contextlib.redirect_stdout(io.StringIO()) as o:
        try:
            URET[i["urun"]](i, T, Path(g), K)
        except SystemExit:
            print(o.getvalue(), end="", file=sys.stderr)
            raise
    print("OZEL URETILDI", len(list(K.iterdir())), "dosya")
    return None


if __name__ == "__main__":
    main(sys.argv[1:])
