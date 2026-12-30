#!/usr/bin/env python3
"""30 gunluk plan olcumunun ozeti (Serdar 30 Ara 2026 21:45). Etsy'ye baglanmaz: sira-okuma tur=magaza ciktisini (ILAN.csv, SORGU.csv,
SIRA.csv, OZET.json) grup listesiyle birlestirir, istenirse onceki olcumle farkini alir.
views = Etsy'nin ilan omru boyunca TOPLAM goruntulenmesi; donem sayisi = bugunku toplam - onceki toplam.
Kullanim: olcum30_ozet.py --ham <klasor> --gruplar gruplar_olcum.json --cikti <klasor> [--onceki OLCUM_<tarih>_ilan.csv]
Grup listesi (gruplar_olcum.json): grup, hedef (21 posterin aramasi), burc (tek burc ilanlarinin burcu), yayin (yeni urunun yayin ani).
Onceki olcumde olmayan ilanin farki yalniz "yayin" kaydi varsa alinir: Etsy'nin state_timestamp alani satista da degisir
(ozel_gun_78.py SATIS), original_creation_timestamp taslagin acildigi andir; ikisi de yayin tarihi yerine kullanilmaz.
Eksik olcumun dosya adlarina _EKSIK eklenir; --onceki olarak kabul edilmez.
Cikti: OLCUM_<tarih>_ilan.csv, OLCUM_<tarih>_sira.csv, OZET_<tarih>.md (tarih = olcumun Istanbul gunu; var olan dosyanin ustune yazmaz)."""
import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo

ILAN_ALAN = ["listing_id", "grup", "hedef_arama", "baslik", "goruntulenme_toplam", "onceki_toplam", "donem_goruntulenme", "donem_gun",
             "gunluk_ortalama", "yayindan_gunluk", "favori", "yayin", "olcum_utc"]
SIRA_ALAN = ["sorgu", "kume", "toplam_sonuc", "okunan_sonuc", "en_iyi_sira", "en_iyi_ilan", "en_iyi_grup", "hedef_en_iyi_sira", "hedef_var",
             "ilk48_ilan", "ilk100_ilan", "ilk500_ilan", "ilk100_liste", "durum", "olcum_utc"]
AD = {"poster_buyuk_yazili": "Poster, büyük arama, kapak yazılı", "poster_buyuk_yazisiz": "Poster, büyük arama, kapak yazısız",
      "poster_artan": "Poster, araması yok (artan)", "poster_kiyas": "Poster, kıyas", "poster_korunan": "Poster, dokunulmaz", "dijital_yenilenen": "Çift dijital, yenilenen",
      "dijital_eski": "Çift dijital, eski", "tek_burc_poster": "Tek burç poster", "tek_burc_dijital": "Tek burç dijital",
      "tek_burc_akrep": "Akrep (yenilenmiş) poster + dijital", "takvim_eski": "Eski çift takvimi", "takvim_yeni": "Yeni 2027 takvimi",
      "set_iki_burc": "Setler ve iki burç", "anlik": "Hemen indirilen, 30 Aralık öncesi", "yeni_dar": "Yeni ürün, dar arama",
      "yeni_buyuk": "Yeni ürün, büyük arama", "yeni_diger": "Yeni ürün, kıyas dışı",
      "yeni_sinifsiz": "Yeni ürün, grubu yazılmamış"}


def oku(p):
    with open(p, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def zaman(s):
    return datetime.fromisoformat(s)


def yayin_ani(lid, s):
    try:
        t = zaman(s)
    except ValueError:
        t = None
    if t is None or t.tzinfo is None:
        raise SystemExit(f"HATA: {lid} yayin kaydi saat dilimiyle yazilmali (ornek 2026-12-30T20:51:00+03:00): {s}")
    return t


def hesapla(ilan, sorgu, sira, gruplar, onceki=None, supheli=()):
    grup, hedef, burc, yayinlar = (gruplar[k] for k in ("grup", "hedef", "burc", "yayin"))
    bilinmeyen = sorted(set(grup.values()) - set(AD))
    if bilinmeyen:
        raise SystemExit(f"HATA: grup listesinde tanimsiz grup adi: {bilinmeyen}")
    esk = {r["listing_id"]: r for r in onceki or []}
    I, uyari = [], []
    for r in ilan:
        lid, v, t = r["listing_id"], int(r["views"]), zaman(r["olcum_utc"])
        yayin = yayin_ani(lid, yayinlar[lid]) if lid in yayinlar else None
        yas = (t - yayin).total_seconds() / 86400 if yayin else 0
        s = dict(listing_id=lid, grup=grup.get(lid, "yeni_sinifsiz"), hedef_arama=hedef.get(lid, ""), baslik=r["baslik"],
                 goruntulenme_toplam=v, onceki_toplam="", donem_goruntulenme="", donem_gun="", gunluk_ortalama="",
                 yayindan_gunluk=round(v / yas, 3) if yas > 0 else "",
                 favori=r["num_favorers"], yayin=yayinlar.get(lid, ""), olcum_utc=r["olcum_utc"])
        if s["grup"].startswith("yeni_") and yayin is None:
            uyari.append(f"{lid}: yeni ürün ama yayın kaydı yok, günlük ortancaya girmedi (gruplar_olcum.json, yayin)")
        elif yayin and yas <= 0:
            uyari.append(f"{lid}: yayın kaydı ölçümden sonra ({yayinlar[lid]}), kayıt yanlış")
        if esk:
            o = esk.get(lid)
            if o:
                once, bas = int(o["goruntulenme_toplam"]), zaman(o["olcum_utc"])
            else:                                  # onceki olcumde yoktu: yayin kaydi varsa sayac sifirdan baslar
                once, bas = 0, yayin
            if v < once:
                uyari.append(f"{lid}: toplam azaldı ({once} -> {v}), farkı alınmadı")
            elif bas is None:
                uyari.append(f"{lid}: önceki ölçümde yoktu ve yayın kaydı yok, farkı alınmadı (gruplar_olcum.json, yayin)")
            elif t > bas:
                gun = (t - bas).total_seconds() / 86400
                s.update(onceki_toplam=once, donem_goruntulenme=v - once, donem_gun=round(gun, 2),
                         gunluk_ortalama=round((v - once) / gun, 3))
        I.append(s)
    simdiki = {r["listing_id"] for r in ilan}
    uyari += [f"{x}: önceki ölçümde vardı, artık yayında değil" for x in sorted(set(esk) - simdiki)]
    uyari += [f"{r['listing_id']}: grup listesinde yok ({r['baslik'][:60]})" for r in I if r["grup"] == "yeni_sinifsiz"]
    G = {r["listing_id"]: r["grup"] for r in I}
    okunan = {q["sorgu"] for q in sorgu if q["kume"] == "buyuk"}
    fazla, eksik = sorted(okunan - set(hedef.values())), sorted(set(hedef.values()) - okunan)
    if fazla:
        uyari.append(f"grup listesinde hedef ilanı olmayan arama (sayıma girmedi): {', '.join(fazla)}")
    if eksik:
        uyari.append(f"grup listesinde hedefi olan ama okunmayan arama: {', '.join(eksik)}")
    S = []
    for q in sorgu:
        b = sorted((int(x["sira"]), x["listing_id"]) for x in sira if x["sorgu"] == q["sorgu"])
        # hedef: buyuk aramada o aramanin 3 posteri; burc aramasinda O burcun tek burc ilanlari
        h = [n for n, lid in b if (hedef.get(lid) == q["sorgu"] if q["kume"] == "buyuk" else f"{burc.get(lid)} gift" == q["sorgu"])]
        S.append(dict(sorgu=q["sorgu"], kume=q["kume"], toplam_sonuc=q["toplam_sonuc"], okunan_sonuc=q["okunan_sonuc"],
                      en_iyi_sira=b[0][0] if b else "", en_iyi_ilan=b[0][1] if b else "", en_iyi_grup=G.get(b[0][1], "") if b else "",
                      hedef_en_iyi_sira=h[0] if h else "",
                      hedef_var="evet" if (q["sorgu"] in hedef.values() if q["kume"] == "buyuk" else q["sorgu"] in {f"{x} gift" for x in burc.values()}) else "hayir", ilk48_ilan=sum(n <= 48 for n, _ in b), ilk100_ilan=sum(n <= 100 for n, _ in b),
                      ilk500_ilan=len(b),
                      ilk100_liste="; ".join(f"{n}: {lid} ({G.get(lid, '')})" for n, lid in b if n <= 100), durum="EKSIK" if q["sorgu"] in supheli else "tamam", olcum_utc=q["olcum_utc"]))
    return I, S, uyari


def ozet_md(I, S, uyari, oz, tarih, onceki_ad):
    sat = [f"# Ölçüm {tarih}", "",
           f"Kaynak: Etsy API, kendi okumamız. {len(I)} yayındaki ilan, {len(S)} arama, {oz['istek']} hak kullanıldı, kalan {oz['kalan_kota']}.", ""]
    if oz["durum"] != "bitti":
        sat += [f"**EKSİK ÖLÇÜM:** {oz['durum']}", ""]
    sat += ["## Görüntülenme", ""]
    if onceki_ad:
        sat += [f"Etsy'nin verdiği sayı toplamdır. Dönem = bu ölçüm eksi önceki ölçüm ({onceki_ad}).", "",
                "| Grup | İlan | Toplam | Dönem | İlan başına ortanca dönem | Günlük ortanca |", "|---|---|---|---|---|---|"]
    else:
        sat += ["Etsy'nin verdiği sayı, ilanın yayına çıktığı günden beri TOPLAM görüntülenmedir. Dönem sayısı sonraki ölçümden bu ölçüm "
                "çıkarılarak hesaplanır; bugünkü toplamlar gruplar arasında kıyaslanmaz (ilanların yaşı farklı).", "",
                "| Grup | İlan | Toplam | İlan başına ortanca |", "|---|---|---|---|"]
    D = {}
    for g in AD:
        x = [r for r in I if r["grup"] == g]
        if not x:
            continue
        top = [r["goruntulenme_toplam"] for r in x]
        d = D[g] = [r["donem_goruntulenme"] for r in x if r["donem_goruntulenme"] != ""]
        o = [r["gunluk_ortalama"] for r in x if r["gunluk_ortalama"] != ""]
        sat.append(f"| {AD[g]} | {len(x)} | {sum(top)} | " + (f"{sum(d)} | {median(d) if d else '-'} | {median(o) if o else '-'} |" if onceki_ad
                                                          else f"{median(top)} |"))
    say = lambda k: sum(r[k] for r in I if r[k] != "")  # noqa: E731
    sat.append(f"| **Hepsi** | {len(I)} | {say('goruntulenme_toplam')} | " + (f"{say('donem_goruntulenme')} | | |" if onceki_ad else "|"))
    for kume, bas, hed in (("buyuk", "poster araması", "Hedef 3 posterin en iyisi"), ("burc", "burç hediyesi araması", "Tek burç ilanımızın en iyisi")):
        x = [r for r in S if r["kume"] == kume]
        sat += ["", f"## {len(x)} {bas}", "", f"| Arama | Rakip ilan | Bizim en iyi sıra | {hed} |", "|---|---|---|---|"]
        tam = [r for r in x if r["durum"] == "tamam" and r["hedef_var"] == "evet"]
        yok = lambda r: f"ilk {r['okunan_sonuc']} sonuçta yok" if r["durum"] == "tamam" else "OKUNAMADI"  # noqa: E731
        sat += [f"| {r['sorgu']} | {r['toplam_sonuc']} | {r['en_iyi_sira'] or yok(r)} | {r['hedef_en_iyi_sira'] or (yok(r) if r['hedef_var'] == 'evet' else 'hedef yok')} |" for r in x]
        n = 48 if kume == "buyuk" else 100
        sat += ["", f"Hedef ilanımızın ilk {n}'de olduğu arama: **{sum(r['hedef_en_iyi_sira'] != '' and r['hedef_en_iyi_sira'] <= n for r in tam)}** / {len(tam)} tam okunan"
                f" (herhangi bir ilanımız: {sum(r['en_iyi_sira'] != '' and r['en_iyi_sira'] <= n for r in tam)})."]
    if onceki_ad:
        a, b = D.get("poster_buyuk_yazili", []), D.get("poster_buyuk_yazisiz", [])
        c, e = D.get("dijital_yenilenen", []), D.get("dijital_eski", [])
        oran = lambda p, q: f"{(sum(p) / len(p)) / (sum(q) / len(q)):.2f}" if p and q and sum(q) else "hesaplanamadı"  # noqa: E731
        toran = lambda p, q: f"{sum(p) / sum(q):.2f}" if p and q and sum(q) else "hesaplanamadı"  # noqa: E731
        sat += ["", "## Plan sorularının sayıları (karar değil)", "",
                f"- Kapak yazısı: yazılı / yazısız, toplamda {toran(a, b)} kat, ilan başına {oran(a, b)} kat (ilan sayısı {len(a)} ve {len(b)}; planın eşiği toplamda 1,6 devam, 1,2 altı bırak); yazılılardan "
                f"{sum(v > median(b) for v in a) if b else '-'} ilan yazısızların ortancasının üstünde (eşik: 10 ilanın 7'si).",
                f"- Dijital: yenilenen / eski, ilan başına {oran(c, e)} kat (eşik 1,5)."]
    yeni = {g: [r["yayindan_gunluk"] for r in I if r["grup"] == g and r["yayindan_gunluk"] != ""] for g in ("yeni_dar", "yeni_buyuk")}
    if any(yeni.values()):
        sat += ["", "## Yeni ürünler, yayından beri günlük görüntülenme (ortanca)", ""]
        sat += [f"- {AD[g]}: {median(x):.2f} ({sum(r['grup'] == g for r in I)} ilandan {len(x)}'i)" for g, x in yeni.items() if x]
    sat += ["", "## Notlar", "", "- Sıra, Etsy'nin geliştirici kanalından okunur; alıcının gördüğü sıra kişiye göre değişir.",
            "- Etsy bu sayımı günde bir kez günceller; son günün görüntülenmesi eksik olabilir."]
    sat += [f"- UYARI {u}" for u in uyari]
    return "\n".join(sat) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    for a in ("--ham", "--gruplar", "--cikti"):
        ap.add_argument(a, required=True)
    ap.add_argument("--onceki", default="")
    a = ap.parse_args(argv)
    ham, cik = Path(a.ham), Path(a.cikti)
    oz = json.loads((ham / "OZET.json").read_text(encoding="utf-8"))
    ilan = oku(ham / "ILAN.csv")
    if not ilan:
        raise SystemExit("HATA: ILAN.csv bos, ozet yazilmaz")
    onceki = oku(a.onceki) if a.onceki else None
    if a.onceki and (not onceki or max(r["olcum_utc"] for r in onceki) >= min(r["olcum_utc"] for r in ilan)):
        raise SystemExit("HATA: onceki olcum bos ya da bu olcumden eski degil")
    if "_EKSIK" in Path(a.onceki).name:
        raise SystemExit("HATA: onceki olcum eksik; tam olcum verilmeli")
    I, S, uyari = hesapla(ilan, oku(ham / "SORGU.csv"), oku(ham / "SIRA.csv"), json.loads(Path(a.gruplar).read_text(encoding="utf-8")),
                          onceki, oz["supheli_sorgu"])
    if len(S) < oz["sorgu_istenen"]:
        uyari.append(f"{oz['sorgu_istenen'] - len(S)} arama hiç okunmadı, tabloda yok")
    tarih = zaman(oz["baslangic_utc"]).astimezone(ZoneInfo("Europe/Istanbul")).strftime("%Y-%m-%d")
    tarih += ("_yalniz_ilan" if oz["tur"] == "magaza_ilan" else "") + ("" if oz["durum"] == "bitti" else "_EKSIK")
    y = {n: cik / n for n in (f"OLCUM_{tarih}_ilan.csv", f"OLCUM_{tarih}_sira.csv", f"OZET_{tarih}.md")}
    var = [n for n, p in y.items() if p.exists()]
    if var:
        raise SystemExit(f"HATA: var olan dosyanin ustune yazilmaz: {var}")
    cik.mkdir(parents=True, exist_ok=True)
    (pi, ps, pm) = y.values()
    for p, alan, rows in ((pi, ILAN_ALAN, I), (ps, SIRA_ALAN, S)):
        with open(p, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=alan)
            w.writeheader()
            w.writerows(rows)
    pm.write_text(ozet_md(I, S, uyari, oz, tarih, Path(a.onceki).name if a.onceki else ""), encoding="utf-8")
    print("\n".join(str(p) for p in y.values()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
