#!/usr/bin/env python3
"""siparis-yeni.yml girisi: form / Etsy secimi, maske ve KISISEL.json (23 Ara 2026). Ekrana isim, mesaj, siparis no YAZILMAZ (yalniz ::add-mask:: ve neden).

- Siparis no bos: DENEME (sahte siparis, ayar kapaliyken de kosar; durum / link yazilmaz).
- Siparis no dolu: gercek siparis; yalniz config/siparis_yeni.json "acik": true iken. kaynak=etsy: forma isim, burc, renk yazilmaz (tek kaynak Etsy
  okumasi). kaynak=degisken: belirsiz kalan siparisi Serdar formla cozer (Etsy okumasi yine sart: cift ve
  baski / dijital o sipariste yoksa DURUR); isim burcuyla birlikte alfabetik siraya gecer.
- Isim ve mesajin ucu de bossa klasik surum (girdi.py); biri bossa girdi kapisi durur.
Kullanim: giris.py OLAY.json CIKTI_DIZINI  -> R, KAYNAK, YENIDEN, (degisken) KISISEL.json.   giris.py denetle OKUMA.json SIPARIS_NO [FORM_KISISEL.json] -> KONTROL"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from girdi import HAYVAN, KOK, MESAJ_ALAN, OLCU_ALAN, RENK, RENK_ALAN, TEK_DIJITAL_OLCU, TEK_RENK, acik, ana_coz, ana_teslim, cift_altin, hayvan_ilani, hayvan_soru, ilan, olcu_coz, oku, set_ilani, temiz, yer_tutucu  # noqa: E402
from girdi import Dur as GirdiDur  # noqa: E402
import ozel  # noqa: E402
from girdi import ozel_baski, ozel_dijital  # noqa: E402
from sahte_siparis import SAHTE_NO, kur, kur_hayvan, kur_set  # noqa: E402

sys.path.insert(0, str(KOK / "scripts" / "siparis_otomatik"))
from ortak import maske, yeni_acik  # noqa: E402

FORM = ("burc1", "burc2", "isim1", "isim2", "mesaj", "renk", "olcu", "teslim")
SATIR = re.compile("[\r\n\x0b\x0c\x1c-\x1e\x85\u2028\u2029]")


class Dur(Exception):
    pass


def maskeler(d):
    """tam deger, BUYUK hali, 3+ harfli kelimeleri"""
    return sorted({y for v in d if v.strip() for x in [v, v.strip(), *(w for w in v.split() if len(w) >= 3)] for y in (x, x.upper())}, key=len, reverse=True)


def secilen(u):
    """urunun listeden secilen sorulari: burc ve renk, maskelenmez"""
    return {ozel.duz(q["question_text"]) for q in ozel.SORU[u] if q["question_type"] == "dropdown"}


def yazili(x):
    """kisiye ozel dijital kalemde musterinin YAZDIGI cevaplar (listeden secilen burc ve renk maskelenmez), satir satir"""
    s = secilen((ozel_dijital(x["listing_id"]) or ozel_baski(x["listing_id"]))["urun"])
    return [t for a in x["varyasyon"] if ozel.duz(a["ad"]) not in s for t in a["deger"].splitlines()]


def olay(yol, K):
    g = json.loads(Path(yol).read_text(encoding="utf-8"))                   # is akisi yalniz girdileri verir; ham olay dosyasi da okunur
    g = (g.get("inputs") if "inputs" in g else g) or {}
    r, kaynak = str(g.get("receipt") or ""), g.get("kaynak")
    f = {k: "" if g.get(k) in (None, "-") else str(g[k]) for k in FORM}
    urun, cevap = str(g.get("urun") or "-"), str(g.get("cevaplar") or "")
    if any(SATIR.search(v) for v in (r, cevap, *f.values())):               # maskeden ONCE: cok satirli degerin kalani ekrana dusebilir
        raise Dur("alanlar tek satir olmali")
    for m in maskeler([r, f["isim1"], f["isim2"], f["mesaj"]]):
        print(maske(m))
    if cevap:
        print(maske(cevap))
        if kaynak == "etsy":
            raise Dur("etsy: formda cevaplar doldurulmaz (tek kaynak Etsy okumasi)")
        try:
            cevap = json.loads(cevap)
            kalem = ozel.kalem(urun, cevap)
        except ValueError:                                                     # hata metni cevabi tasir: yazilmaz
            raise Dur("cevaplar: kisiye ozel dijital urun secilmeli ve cevaplar, ilandaki soru sirasiyla, [\"...\", \"...\"] biciminde olmali") from None
        for m in maskeler(yazili(kalem)):
            print(maske(m))
    if not re.fullmatch("[0-9]*", r):
        raise Dur("siparis no yalniz rakam")
    if kaynak not in ("etsy", "degisken"):
        raise Dur("kaynak etsy | degisken")
    if r and not yeni_acik():
        raise Dur("yeni akis canliya BAGLI DEGIL (config/siparis_yeni.json): gercek siparis uretilmez")
    if kaynak == "etsy":
        if not r:
            raise Dur("etsy: siparis no zorunlu")
        if any(f[k] for k in FORM if k != "teslim"):
            raise Dur("etsy: formda burc, isim, mesaj, renk, boy doldurulmaz (tek kaynak Etsy okumasi)")
    elif urun in ozel.SORU or cevap:                                            # kisiye ozel dijital: yalniz "cevaplar" doldurulur
        if not cevap or any(f.values()) or str(g.get("yeni_altin")).lower() == "true":
            raise Dur("kisiye ozel dijital urunde yalniz urun ve cevaplar doldurulur (burc, isim, renk, boy, teslim bos)")
        (K / "KISISEL.json").write_text(json.dumps({"receipt_id": int(r or SAHTE_NO), "kaynak": "degisken" if r else "sahte", "kalemler": [kalem]}, ensure_ascii=False), encoding="utf-8")
    else:
        boysuz = f["teslim"] == "dijital" and not f["burc2"]                 # tek burc dijital paketi: 5 oran birlikte, boy secilmez
        if not all(f[k] for k in ("burc1", "renk", "teslim")) or not (f["olcu"] or boysuz):
            raise Dur("burc, renk, boy ya da teslim secilmedi")
        if boysuz and f["olcu"]:
            raise Dur("tek burc dijital pakette boy secilmez (5 oran birlikte): boy '-' kalsin; cift siparisiyse 2. burc da secilsin")
        if urun not in ("-", "set2", "set3", "kedi", "kopek"):
            raise Dur("urun taninmadi")
        if urun in ("kedi", "kopek"):                                         # burc1 / isim1 hayvanin, burc2 / isim2 sahibinin; sahip istege bagli
            if not f["isim1"] or not f["mesaj"] or bool(f["burc2"]) != bool(f["isim2"]) or f["teslim"] != "baski":
                raise Dur("kedi / kopek: hayvanin burcu, adi ve mesaj dolu; sahibin burcu ve adi ikisi birden dolu ya da bos; teslim baski olmali")
            k = kur_hayvan(urun.upper(), *(f[a] for a in ("burc1", "burc2", "renk", "olcu", "isim1", "isim2", "mesaj")))
        elif urun != "-":                                                     # poster seti: 1. burc sol, 2. burc sag pano (siralanmaz)
            if not all(f[k] for k in FORM if k != "mesaj") or bool(f["mesaj"]) != (urun == "set3") or f["teslim"] != "baski":
                raise Dur("poster seti: iki burc ve iki isim dolu, teslim baski olmali; mesaj 3'lu sette zorunlu, 2'li sette bos")
            k = kur_set(*(f[a] for a in ("burc1", "burc2", "renk", "olcu", "isim1", "isim2", "mesaj")), n=int(urun[3]))
        elif f["burc2"]:
            (b1, i1), (b2, i2) = sorted([(f["burc1"], f["isim1"]), (f["burc2"], f["isim2"])], key=lambda x: x[0])   # ayni burcta form sirasi kalir
            k = kur(f"{b1}_{b2}", f["renk"], f["olcu"], f["teslim"], i1, i2, f["mesaj"])
        else:                                                               # tek burc posteri: isim1 + mesaj (not), ikisi de istege bagli
            if f["isim2"]:
                raise Dur("2. burc secilmedi ama 2. isim yazilmis")
            k = kur(f["burc1"], f["renk"], f["olcu"] or "-", f["teslim"], f["isim1"], "", f["mesaj"])
        if str(g.get("yeni_altin")).lower() == "true":      # yalniz deneme: gercek sipariste altin, siparisteki ilandan belli olur
            if r:
                raise Dur("yeni altin secenegi yalniz denemede (siparis no bos) kullanilir")
            k["kalemler"][0]["altin"] = 2
        k.update(receipt_id=int(r or SAHTE_NO), kaynak="degisken" if r else "sahte")
        (K / "KISISEL.json").write_text(json.dumps(k, ensure_ascii=False), encoding="utf-8")
    (K / "R").write_text(r)
    (K / "KAYNAK").write_text(kaynak)
    (K / "YENIDEN").write_text("1" if str(g.get("yeniden_uret")).lower() == "true" else "0")


def ilan_ya_da_yok(lid):
    try:
        return ilan(lid)
    except GirdiDur:
        return None


def coz(x):
    """ana ilan kalemi -> ayni ciftin kendi ilanindaki kalem; secilen burc okunamiyorsa kalem aynen kalir (denetle insana birakir)"""
    try:
        return ana_coz(x) if ana_teslim(x.get("listing_id")) else x
    except GirdiDur:
        return x


def ana_ilan_mi(x):
    try:
        return bool(ana_teslim(x.get("listing_id")))
    except GirdiDur:
        return True


def ozel_mi(x):
    """kendi anahtari olan urun: "set3" / "set2" / "KEDI" / "KOPEK"; degilse "". Tablo bozuksa "?" (hicbir anahtar acmaz)."""
    try:
        n = set_ilani(x.get("listing_id"))
        return f"set{n}" if n else hayvan_ilani(x.get("listing_id"))
    except GirdiDur:
        return "?"


def tek_mi(x):
    return "_" not in (ilan_ya_da_yok(x.get("listing_id")) or ["_"])[0]


def paket_mi(x):
    """tek burc DIJITAL ilani: boy sorulmaz, renk tek yerde"""
    return tek_mi(x) and ilan(x.get("listing_id"))[1] == "dijital"


def renk_alan(x):
    return (TEK_RENK,) if paket_mi(x) else (*RENK_ALAN, TEK_RENK) if tek_mi(x) else RENK_ALAN


def boy_renk(x):
    """boy ve renk; alan yoksa, iki kez varsa ya da listede yoksa ''. Tek burc ilaninda renk iki alanda sorulur: ikisi de var ve ayni olmali."""
    v = [(temiz(a.get("ad")), temiz(a.get("deger"))) for a in x.get("varyasyon") or []]
    b, r = [d for ad, d in v if ad == OLCU_ALAN], [d.casefold() for ad, d in v if ad in renk_alan(x)]
    if paket_mi(x):
        return TEK_DIJITAL_OLCU if not b else "", r[0] if len(r) == 1 and r[0] in RENK else ""
    return olcu_coz(b[0]) if len(b) == 1 else "", r[0] if len(r) == 1 + tek_mi(x) and len(set(r)) == 1 and r[0] in RENK else ""


def yazi_kutulari(x):
    return [a for a in x.get("varyasyon") or [] if temiz(a.get("ad")) not in (OLCU_ALAN, *renk_alan(x))]


def yazi(x):
    """basilacak (isim1, isim2, mesaj; sette sol ve sag burc da), siparis kapisinin kendi kurallariyla (girdi.oku); kutular o kapidan gecmiyorsa None"""
    renk = [{"ad": a, "deger": "Midnight Blue"} for a in ((TEK_RENK,) if paket_mi(x) else ("Primary color", TEK_RENK) if tek_mi(x) else ("Color",))]
    try:                                                                    # "sahte": yalniz karsilastirma, tek burc anahtari burada aranmaz (hat.sh'ta aranir)
        i = oku({"kaynak": "sahte", "kalemler": [dict(x, adet=1, varyasyon=[*yazi_kutulari(x), *([] if paket_mi(x) else [{"ad": "Size", "deger": "16x20"}]), *renk])]})
    except GirdiDur:
        return None
    return i["isim1"], i["isim2"], i["mesaj"], i.get("burc1"), i.get("burc2")


def farklar(etsy, form):
    """formdaki urun Etsy'dekinden nerede farkli (deger yazilmaz). Etsy'de okunamayan alan ve eski renk adi da farktir."""
    (b, r), (fb, fr) = boy_renk(etsy), boy_renk(form)
    return [ad for ad, fark in (("burclar (Etsy'de okunamadi)", ana_teslim(etsy.get("listing_id"))), ("boy", not b or b != fb), ("renk (Etsy'de eski ya da bilinmeyen ad)", not r), ("renk", r and r != fr), ("burc, isim ya da mesaj" if ozel_mi(etsy) else "isim ya da mesaj", yazi(etsy) != yazi(form))) if fark]


def bos_birakilan(x, uretilen):
    """musterinin yazmadigi istege bagli kutu -> insanin gorecegi cumle (kedi / kopek: sahip adi). uretilen: dosyasi uretilen kalem (Etsy okumasi ya da form)"""
    h = ozel_mi(x)
    if h not in HAYVAN:
        return ""
    duz = lambda t: " ".join(temiz(t).replace("\u2019", "'").split()).casefold()
    soru = [duz(s) for s in hayvan_soru(h)]
    dolu = lambda k: any(temiz(a.get("deger")) for a in k.get("varyasyon") or [] if duz(a.get("ad")) == soru[3])
    kutu = yazi_kutulari(x)
    if dolu(x):
        return ""
    if dolu(uretilen):
        return "Etsy'de SAHIP ADI yok, dosyadaki sahip adi formdan"
    if any(a.get("deger") is None or duz(a.get("ad")) not in (*soru, MESAJ_ALAN.casefold()) for a in kutu):
        return "Etsy'de taninmayan ya da okunamayan kutu var: sahip adi yazilmis mi, siparise bak"
    return f"musteri SAHIP ADI yazmadi{'' if any(duz(a.get('ad')) == soru[3] for a in kutu) else ' (Etsy kutuyu gondermedi)'}: onizlemede yalniz hayvanin adi olmali"


def musteri_yazmis(x):
    """isim ya da mesaj kutusunda yer tutucu olmayan bir cevap var mi"""
    return any(temiz(a.get("deger")) and not yer_tutucu(temiz(a.get("deger"))) for a in yazi_kutulari(x) if re.search("name|message|personalization|note", temiz(a.get("ad")).casefold()))


def denetle(okuma, r, form=None):
    """Etsy okumasi istenen siparisin mi; form varsa ayni cift + ayni teslim bu sipariste var mi. KONTROL dosyasi: uretilse de insanin bakacagi neden (bos = yok)."""
    k = json.loads(Path(okuma).read_text(encoding="utf-8"))
    ham = k.get("kalemler") or []
    kalemler, fark = [coz(x) for x in ham], ""
    for h, x in zip(ham, kalemler):
        c, tur = ilan_ya_da_yok(x.get("listing_id")) or ("", "")
        x["altin"] = 2 if ana_ilan_mi(h) or ("_" in c and cift_altin(c, tur) == 2) else 1   # ana ilanin gorselleri yeni altinla: formla cozulse de ayni altin
    ana, takim = [x for x in ham if ana_ilan_mi(x)], [x for x in ham if ozel_mi(x)]          # takim: poster seti, kedi, kopek
    print(*map(maske, maskeler([str(v.get("deger") or "") for x in k.get("kalemler") or [] for v in x.get("varyasyon") or []
                                if v.get("ad") not in ("Size", "Color", "Primary color", "Background Color", "Format") and not (ozel_urun(x) and ozel.duz(temiz(v.get("ad"))) in secilen(ozel_urun(x)))])), sep="\n")
    if str(k.get("receipt_id")) != r:
        raise Dur("okunan siparis no istenenle ayni degil")
    if form and ana and not acik("ana_ilan_acik"):          # formdaki kalem cift ilaniyla kurulur: girdi.oku bu anahtari goremez
        raise Dur("ANA_ILAN_KAPALI: burcu listeden secilen ilan henuz acilmadi")
    kisiye = [x for x in ham if ozel_urun(x)]
    if form and ozel_urun(json.loads(Path(form).read_text(encoding="utf-8"))["kalemler"][0]):
        return denetle_ozel(okuma, ham, kisiye, json.loads(Path(form).read_text(encoding="utf-8"))["kalemler"][0])
    if form:
        f = json.loads(Path(form).read_text(encoding="utf-8"))
        fs = ozel_mi(f["kalemler"][0])
        if fs and not acik(f"{fs}_acik" if fs[:3] == "set" else "hayvan_acik"):
            raise Dur("SET_KAPALI: poster seti siparisi henuz acilmadi" if fs[:3] == "set" else "HAYVAN_KAPALI: kedi / kopek posteri siparisi henuz acilmadi")
        urun = None if fs else ilan(f["kalemler"][0]["listing_id"])
        ayni = [x for x in takim if ozel_mi(x) == fs] if fs else [x for x in kalemler if ilan_ya_da_yok(x.get("listing_id")) == urun or ("_" in urun[0] and ana_teslim(x.get("listing_id")) == urun[1])]   # ikincisi: burc secimi okunamayan ana ilan; yazi() None: kontrol_et kalir
        if not ayni:
            raise Dur("formda secilen urun (poster seti, kedi ya da kopek) bu Etsy siparisinde yok" if fs else "formdaki cift ya da baski / dijital secimi bu Etsy siparisinde yok")
        if not tek_mi(f["kalemler"][0]) and not musteri_yazmis(f["kalemler"][0]) and all(map(musteri_yazmis, ayni)):   # tek burcta bos form "yazisiz" demektir: asagida kontrol_et
            raise Dur("formda isim ve mesaj bos ama musteri Etsy'de yazmis: isimleri ve mesaji forma da yaz (musteri isimsiz istiyorsa isim kutularina burc adlari, mesaja Two Signs, One Bond)")
        if len({x["altin"] for x in ayni}) > 1:             # eski ve yeni altin ayni sipariste: hangisi istendi, form soyleyemez
            raise Dur("ayni cift bu sipariste hem kendi ilanindan hem listeden secilen ilandan alinmis: iki urun ayri ayri ele alinmali")
        if ayni[0]["altin"] == 2:
            f["kalemler"][0]["altin"] = 2
            Path(form).write_text(json.dumps(f, ensure_ascii=False), encoding="utf-8")
        fark = ", ".join(min((farklar(x, f["kalemler"][0]) for x in ayni), key=len))
        if fark:
            fark = f"formdaki {fark} Etsy siparisinden farkli"
            print(f"::warning title=FORM FARKLI::{fark}: dosya uretilir, siparis kontrol_et kalir")
    if form and paket_mi(f["kalemler"][0]) and not acik("tek_burc_bos_yazisiz", f["kalemler"][0].get("listing_id")) and not (yazi(f["kalemler"][0]) or [""])[0]:
        fark = f"dosyalar ISIMSIZ uretildi, ilan metni ise bos isimde burc adi yazilacagini soyluyor. {fark}".strip()
    if ana or takim:                                                  # gercek sipariste listeden secilen degerin yazimi OLCULMEDI: olculup bu satir kaldirilana kadar insan bakar
        fark = f"burclar alicinin listeden secimi, isim ve burc eslesmesine Etsy'den bak. {fark}".strip()
    if form:
        bos = bos_birakilan(min(ayni, key=lambda x: len(farklar(x, f["kalemler"][0]))), f["kalemler"][0])      # formdaki urune en yakin kalem
    else:
        bos = next(filter(None, (bos_birakilan(x, x) for x in takim)), "")
    if bos:
        fark = f"{bos}. {fark}"
    if kisiye and not form:
        fark = f"{ozel_kontrol(kisiye[0])}. {fark}".strip()
    Path(okuma).with_name("KONTROL").write_text(adet_notu(kalemler, fark))


def adet_notu(kalemler, fark):
    adet = sum(x["adet"] if type(x.get("adet")) is int else 1 for x in kalemler)
    if adet > 1:
        fark = f"sipariste {adet} urun var, bu kosu 1 urun uretti. {fark}".strip()
    elif any(type(x.get("adet")) is not int or x["adet"] != 1 for x in kalemler):
        fark = f"siparisteki adet okunamadi ya da 1 degil. {fark}".strip()
    return fark


def ozel_urun(x):
    """kisiye ozel urun (dijital ya da basili) anahtari ya da ""; tablo bozuksa girdi.oku zaten DURUR"""
    try:
        return (ozel_dijital(x.get("listing_id")) or ozel_baski(x.get("listing_id")) or {}).get("urun", "")
    except GirdiDur:
        return ""


def ozel_oku(x):
    try:
        return oku({"kaynak": "sahte", "kalemler": [dict(x, adet=1)]})           # yalniz karsilastirma: anahtar burada aranmaz
    except GirdiDur:
        return None


def ozel_kontrol(x):
    """dosya uretilse de insanin bakacagi neden (urunun sabit notu + okumanin notu)"""
    return ". ".join(filter(None, ((ozel_oku(x) or {}).get("kontrol"), ozel.KONTROL)))


def denetle_ozel(okuma, ham, kisiye, form):
    """formla cozulen kisiye ozel dijital siparis: ayni urun bu sipariste olmali; cevaplar Etsy'dekinden farkliysa insan bakar"""
    u = ozel_urun(form)
    if not acik(f"{u}_acik"):
        raise Dur("OZEL_URUN_KAPALI: bu dijital urunun siparisi henuz acilmadi")
    ayni = [x for x in kisiye if ozel_urun(x) == u]
    if not ayni:
        raise Dur("formda secilen urun bu Etsy siparisinde yok")
    fark = "" if ozel_oku(form) in [ozel_oku(x) for x in ayni] else "formdaki cevaplar Etsy siparisinden farkli"
    if fark:
        print(f"::warning title=FORM FARKLI::{fark}: dosya uretilir, siparis kontrol_et kalir")
    Path(okuma).with_name("KONTROL").write_text(adet_notu(ham, ". ".join(filter(None, (fark, ozel_kontrol(form))))))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        denetle(*sys.argv[2:5]) if sys.argv[1] == "denetle" else olay(sys.argv[1], Path(sys.argv[2]))
    except (Dur, GirdiDur) as e:
        print(f"::error title=GIRIS::{e}")
        sys.exit(1)
