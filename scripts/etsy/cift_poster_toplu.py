#!/usr/bin/env python3
"""YAYINDAKI cift posterleri, grup grup. Boga-Basak'ta (4570226386) denenen degisikligi oteki 77 ilana tasir: 14 yeni gorsel, 24x30 kalkar (13 boy), EN + 9 ceviride
ayni bes cumle (A4 notu Soru 152; teslim ve onizleme cumleleri, tekrar eden cizim cumlesi, 12 Yengecli ilanda "cancer": Serdar 24 Ara 15:39 "Yazılar + süre 5-10 iş günü"). Eski 5 renkli 17 ilanda boy adlari ve renkler de magazanin 6 rengine cevrilir (fiyat ayni). 12 Yengecli ilanin basligindaki fazla "Cancer" 10 dilde kalkar (Serdar 24 Ara 20:45 "Evet", gece listesi 4). Fiyat, etiket, kutular, film, durum degistirilmez.
HAZIRLIK: Serdar 24 Ara 2026 08:12 "Evet" yalniz hazirliga; CANLIYA YAZMAK AYRI ONAY ister. Yazim yalniz plandaki grupta VE yedegi sabitlenmis ilana yapilir.

  --mod yedek   : SALT OKUMA. Gruptaki her ilanin tamami + gorsel ve film dosyalari.
  --mod prova   : SALT OKUMA. Hedef yedekten kurulur, canli hal yedekle karsilastirilir.
  --mod yaz     : --confirm CIFT_POSTER_CANLI (serdar-yayin onayi). Once butun dosyalar ve hedefler dogrulanir, sonra ilanlar SIRAYLA yazilir ve geri okunur; ilk hatada durur.
                  Yarida kalirsa yeniden kosulur: biten ilan atlanir. Kota yetmezse sonraki ilana baslanmaz.
  --mod geri    : --confirm CIFT_POSTER_GERI (serdar-yayin onayi). Yazilmis (ya da yarim) ilanlar yedege doner; --ilan ile tek ilan.
  --mod kontrol : SALT OKUMA. Canli hal hedefle karsilastirilir (--hedef yeni | eski).
Yazan kod boga_basak_ilan.py'dedir (ayni kapilar); bu betik ilan basina plani kurar. Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import boga_basak_ilan as B  # noqa: E402
import ilan_kapisi as K  # noqa: E402

E, dur, kaydet, oku_json = B.E, B.dur, B.kaydet, B.oku_json
TOPLU = json.loads(Path(__file__).with_name("cift_poster_toplu.json").read_text(encoding="utf-8"))
ILANLAR = {r["cift"]: r for r in csv.DictReader(open(Path(__file__).resolve().parents[2] / "data/pod/pod78_ids.csv", encoding="utf-8"))}
ONAY = {"yaz": "CIFT_POSTER_CANLI", "geri": "CIFT_POSTER_GERI"}
DISARDA = "TAURUS_VIRGO"          # kendi araciyla yazildi
UZAK = {"yol": ""}


def durum_kaydet(yol, d):
    """Yukleme kaydi her adimda Drive'a da yazilir; yuklemeden ONCEKI kayit ("suren") kaydedilemezse Etsy'ye yazilmaz."""
    kaydet(yol, d)
    if UZAK["yol"] and not any(subprocess.run(["rclone", "copyto", str(yol), f"{UZAK['yol']}/{Path(yol).name}"]).returncode == 0 for _ in range(3)):
        if "suren" in d or "basladi_simdi" in d:
            dur("durum Drive'a kaydedilemedi; bu adim yazilmadi")
        E.log("::warning::durum Drive'a kaydedilemedi; kosu sonunda yeniden denenecek")


def plan_kur(cift):
    """Cift -> boga_basak_ilan'in bekledigi plan. Burclar pod78_ids.csv'den gelir ve ilanin isim kutulariyla dogrulanir (ilan_mi)."""
    r = ILANLAR.get(cift)
    if not r or cift == DISARDA or cift != f"{r['a']}_{r['b']}".upper():
        dur(f"taninmayan cift {cift!r}")
    a, b, lid = r["a"], r["b"], r["listing_id"]
    ayni, eski = a == b, cift in TOPLU["eski_renkli"]
    y, yengec = TOPLU["yedek"].get(lid) or {}, "Cancer" in (a, b)      # 12 Yengecli ilanda acilis cumlesi urunu yalniz Yengec posteri gibi anlatiyordu
    return dict(ilan=lid, cift=cift, kutular=[f"Name Under {a} (Left)", f"Name Under {a} (Right)"] if ayni else [f"Name Under {a}", f"Name Under {b}"],
                kaldir_boy=TOPLU["kaldir_boy_eski" if eski else "kaldir_boy"], boylar=TOPLU["boylar"], secenek_donusum=TOPLU["donusum"] if eski else None,
                yedek_kosu=y.get("kosu", ""), yedek_sha256=y.get("sha256", ""), metin=TOPLU["metin"] + (TOPLU["metin_yengec"] if yengec else []),
                metin_ceviri={x: c + (TOPLU["metin_yengec_ceviri"][x] if yengec else []) for x, c in TOPLU["metin_ceviri"].items()}, baslik=TOPLU["baslik_yengec"] if yengec else [],
                baslik_ceviri=TOPLU["baslik_yengec_ceviri"] if yengec else {}, film=dict(eski_id=None, sha256="", acik=[]),
                gorseller=[dict(dosya=g["dosya"], alt=(TOPLU["ornek_kapak"]["alt"] if g["dosya"] == "01_KAPAK.jpg" and cift in TOPLU["ornek_kapak"]["cift"] else g.get("alt_ayni") if ayni and g.get("alt_ayni") else g["alt"]).format(a=a, b=b) + (f", with the words {TOPLU['hediye_kapak'][cift]} below the poster" if g["dosya"] == "01_KAPAK.jpg" and cift in TOPLU["hediye_kapak"] else ""), sha256=s, **({"renk": g["renk"]} if g.get("renk") else {}))
                           for g, s in zip(TOPLU["gorseller"], TOPLU["gorsel_sha"][cift], strict=True)], **{"not": "cercevesiz"})


def sec(P):
    """Yazan modulu bu ilana baglar: izin listesi yalniz bu numarayi yazar."""
    B.PLAN, B.LID = P, P["ilan"]


def grup(ad, ilan=""):
    c = TOPLU["gruplar"].get(ad) or dur(f"planda {ad!r} grubu yok")
    P = [plan_kur(x) for x in c]
    if len({p["ilan"] for p in P}) != len(P):
        dur("grupta ayni ilan iki kez")
    kapali = [p["cift"] for p in P if p["secenek_donusum"] and p["cift"] not in TOPLU["eski_renkli_acik"]]      # Etsy'nin ozellik sirasi davranisi olculmedi (inceleme 24 Ara): once tek ilan denemesi (Koc-Yengec)
    if kapali:
        dur("eski 5 renkli ilanlar kapali: " + ", ".join(kapali))
    P = [p for p in P if ilan in ("", p["ilan"])]
    return P or dur(f"{ilan} bu grupta degil")


def imza(P):
    return B.sha(json.dumps(P, ensure_ascii=False, sort_keys=True).encode())


def hazirla(P, a):
    """Yedek + iki hedef; eksik ya da bozuk dosyada DUR. Etsy'ye istek yok."""
    sec(P)
    y = Path(a.yedek, P["ilan"])
    Y = B.yedek_oku(y)
    P["film"]["eski_id"] = Y["film"][0]["id"] if len(Y["film"]) == 1 else dur(f"{P['cift']}: yedekte tek film yok ({len(Y['film'])})")
    return Y, B.hedef_yeni(Y, Path(a.medya, P["cift"]), y), B.hedef_eski(Y, y)


def yaz(api, shop, isler, a, geri):
    rapor, rc = [], 0
    for P, (Y, yeni, eski) in isler:
        sec(P)
        durum, out, ad = Path(a.durum, P["ilan"] + ".json"), Path(a.out, P["ilan"]), f"{P['cift']} {P['ilan']}"
        d = oku_json(durum)
        if geri and not d.get("basladi"):
            rapor.append([ad, "HIC YAZILMAMIS"])
            continue
        if not geri and d.get("bitti") == imza(P):
            rapor.append([ad, "ZATEN TAMAM"])
            continue
        if api.remaining is None:
            api.get(f"/listings/{P['ilan']}")             # kalan kota basligi
        if int(api.remaining or 0) < B.ISTEK + E.KOTA_SINIRI:
            rapor.append([ad, "KOTA YETMEDI"])
            rc = 1
            break
        d.pop("bitti", None)
        d["basladi"] = imza(P)
        durum_kaydet(durum, dict(d, basladi_simdi=True))
        kaydet(durum, d)
        try:
            rc = B.uygula(api, shop, Y, eski if geri else yeni, durum, out)
        except BaseException as e:
            rapor.append([ad, f"DURDU: {str(e)[:200]}"])
            kaydet(Path(a.out, "RAPOR.json"), rapor)
            raise
        d = oku_json(durum)
        if not rc:
            d.update({} if geri else {"bitti": imza(P)})
            if geri:
                d.pop("basladi", None)
        durum_kaydet(durum, d)
        rapor.append([ad, "FAIL" if rc else "PASS"])
        kaydet(Path(a.out, "RAPOR.json"), rapor)
        if rc:
            break
    kaydet(Path(a.out, "RAPOR.json"), rapor)
    kalan = len(isler) - len([x for x in rapor if x[1] in ("PASS", "ZATEN TAMAM", "HIC YAZILMAMIS")])
    E.log(f"TOPLU {'geri' if geri else 'yaz'}: {len(isler) - kalan}/{len(isler)} tamam, {kalan} kaldi | kota {api.remaining}")
    return rc


def iki_yol(is_, hazir, api):
    """is_(okuyucu) -> 0 | 1. Toplu okumayla FAIL ya da DUR olursa eski yolla (her parca kendi ucundan) bir kez daha; son soz onun (DUR'u da oldugu gibi gecer)."""
    try:
        if not is_(hazir):
            return 0
    except SystemExit as e:
        E.log(f"  toplu okuma: {str(e.code)[:160]}; tekil okunuyor")
    return is_(B.TO.tekil(api))


def oku(api, shop, isler, a):
    """yedek / prova / kontrol: yalniz GET. Grup toplu okunur (toplu_okuma), sonuc ilan ilan toplanir. Bkz. iki_yol."""
    ozet, rc, hz = {}, 0, B.TO.toplu(api, [P["ilan"] for P, _ in isler], haric=("videos", "personalization") if a.mod != "prova" else ())      # yedekte ve ayri okumada film ve kutular kendi ucundan
    for P, h in isler:
        sec(P)
        out, durum = Path(a.out, P["ilan"]), oku_json(Path(a.durum, P["ilan"] + ".json"))
        if a.mod == "yedek":
            r = iki_yol(lambda x: B.yedek(x, shop, out), hz[P["ilan"]], api)
            o = oku_json(out / "OZET.json")
            ozet[P["ilan"]] = dict(cift=P["cift"], sha256=o["ilan_sha256"], gorsel=o["gorsel"], film=o["film"], boylar=len(o["boylar"]), renkler=o["renkler"], ceviri=len(o["ceviri"]))
        else:
            Y, yeni, eski = h
            H = eski if a.mod == "prova" or a.hedef == "eski" else yeni
            r = iki_yol(lambda x: B.kontrol(x, shop, Y, H, durum, out), hz[P["ilan"]], api)
            c = B.celiskiler(yeni["metin"], {x: dict(t, description=yeni["ceviri"].get(x, t["description"])) for x, t in Y["ceviri"].items()}) if a.mod == "prova" else {}
            eksik = sorted(set(B.DILLER) - set(Y["ceviri"]))
            r = 1 if r or c or eksik else 0
            ozet[P["ilan"]] = dict(cift=P["cift"], sonuc="FAIL" if r else "PASS", kotu=oku_json(out / "KONTROL.json").get("kotu"), celiski=c, eksik_ceviri=eksik)
        rc |= r
    kaydet(Path(a.out, "TOPLU.json"), dict(mod=a.mod, ilanlar=ozet, kota=api.remaining))
    E.log(f"TOPLU {a.mod}: {len(ozet)} ilan, {'FAIL' if rc else 'PASS'} | kota {api.remaining}")
    return rc


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mod", required=True, choices=("yedek", "prova", "kontrol", "yaz", "geri"))
    ap.add_argument("--grup", required=True)
    ap.add_argument("--ilan", default="")
    ap.add_argument("--hedef", choices=("yeni", "eski"), default="yeni")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", default="_medya")
    ap.add_argument("--yedek", default="_yedek")
    ap.add_argument("--durum", default="_work/DURUM")
    ap.add_argument("--durum-uzak", default="")
    ap.add_argument("--out", default="_out")
    a = ap.parse_args(argv)
    if a.mod in ONAY and a.confirm != ONAY[a.mod]:
        dur(f"--confirm {ONAY[a.mod]} gerekli")
    UZAK["yol"], B.durum_kaydet = a.durum_uzak, durum_kaydet
    P = grup(a.grup, a.ilan)
    isler = [(p, None if a.mod == "yedek" else hazirla(p, a)) for p in P]      # butun dosyalar ve hedefler ILK istekten once
    if a.mod in ("prova", "yaz"):
        K.toplu_kapi(isler)                                # Serdar 25 Ara 2026 "Evet, bağla": celiskili ilan yazilmaz
    shop = os.environ["ETSY_SHOP_ID"]
    store = E.TokenStore(os.environ["TOKEN_FILE"], os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", ""))
    if store.needs_refresh():
        store.refresh()
    api = B.Istemci(store)
    return yaz(api, shop, isler, a, a.mod == "geri") if a.mod in ONAY else oku(api, shop, isler, a)


if __name__ == "__main__":
    sys.exit(main())
