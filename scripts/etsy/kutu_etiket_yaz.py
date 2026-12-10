#!/usr/bin/env python3
"""Poster ilanlari kisisellestirme kutusu etiketi + zorunluluk YAZIMI (10 Ara 2026, KARARLAR_20261210 madde 43; Merkez kararlari a, b, f).
Kapsam: YALNIZ 78 poster ilani (data/pod/pod78_ids.csv). Dijital ilanlar (dijital78_ids.csv) ve ceviri dilleri YAZILMAZ.
Degisen: iki isim kutusunun soru metni (pod_listing_create.personalization_questions: "Name Under <Burc>", ayni burcta "(Left)" / "(Right)")
ve uc metin kutusunun required = true. Talimat (instructions), max_allowed_characters, soru tipi ve sira canli degerden AYNEN kalir.
Ilan basina akis: kota (KOTA_SINIRI 10 + Merkez DUR: kalan < 50) -> GET ilan (state active olmali) -> GET kisisellestirme ->
on kapilar (3 metin kutusu, mesaj kutusu "Your message", isim kutulari eski etiket ya da zaten yeni) -> zaten hedefteyse ATLA (yazim yok) ->
POST /shops/{shop}/listings/{id}/personalization?supports_multiple_personalization_questions=true (tek istek) -> geri okuma (beklenenle birebir;
state degismedi). Herhangi bir fark, hata ya da kota < 50: DUR (cikis 1), kalan ilanlar yazilmaz.
--yaz yoksa KURU: yalniz GET, ilan basina eski -> yeni tablo. --yaz: en cok 10 ilan; ilk yazim (pilot) icin --pilot ile tek ilan.
Cikti: <out>/SONUC.csv, <out>/ONCE/<id>.json (yazimdan hemen once ham kisisellestirme: geri alma kaynagi), <out>/SONRA/<id>.json.
#126 inceleme duzeltmeleri (10 Ara): (2) kota her POST'tan hemen once okunur; okunamamissa (remaining None) ya da < 50 DUR. (3) Pilot
kodda sabit (PILOT_ID 4570155327, GEMINI_VIRGO; Merkez onayi c); parti (--yaz, --pilot yok) ancak --pilot-kanit ile: pilot kosusunun
SONUC.csv'si (tek satir PILOT_ID YAZILDI, geri okuma True) + ONCE/SONRA yedegi + pilot ilan canlida hedefte; yoksa DUR. (4) geri okuma ayrica
ONCE yedegiyle karsilastirilir: yalniz metin kutularinin etiketi ve required degisebilir, diger her alan (talimat, max, tip, sira, dropdown
secenekleri ve required) aynen; question_id / option_id Etsy'nin atadigi okuma alanidir, karsilastirilmaz. Herhangi bir hata da DUR.
Kullanim: kutu_etiket_yaz.py --ids ID[,ID...] --out OUT [--yaz] [--pilot | --pilot-kanit PILOT_CIKTI]"""
import argparse
import csv
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from etsy_common import Etsy, TokenStore, mask  # noqa: E402
from pod_listing_create import personalization_questions  # noqa: E402

KOK = pathlib.Path(__file__).resolve().parents[2]
POSTER = KOK / "data" / "pod" / "pod78_ids.csv"
PARTI_AZAMI = 10              # Merkez f: API ile 10'luk partiler
KOTA_DUR = 50                 # Merkez f: kota < 50 DUR (KOTA_SINIRI 10 sert taban ayrica etsy_common'da)
PILOT_ID = "4570155327"      # Merkez onayi c (10 Ara): pilot ilan GEMINI_VIRGO
OKUMA_ALANI = {"question_id", "option_id"}   # Etsy'nin atadigi kimlikler (POST govdesine gitmez)
ALANLAR = ("question_type", "question_text", "instructions", "required", "max_allowed_characters", "max_allowed_files", "options")
SUTUN = ["listing_id", "cift", "durum", "eski_1", "eski_2", "eski_3", "eski_required", "yeni_1", "yeni_2", "yeni_3", "yeni_required", "geri_okuma", "not"]


def poster_ciftleri():
    return {r["listing_id"].strip(): r["cift"].strip().upper() for r in csv.DictReader(open(POSTER, encoding="utf-8"))}


def eski_etiketler(cift):
    """Kabul edilen eski isim etiketleri (sol, sag): 10 Ara canli 78/78 "Left name" / "Right name"; eski kaynak "Name under <Burc>"."""
    s1, s2 = (p.capitalize() for p in cift.split("_", 1))
    if s1 == s2:                                  # ayni burc: iki ozdes "Name under X" sol / sag belirsiz -> kabul edilmez (DUR)
        return {("Left name", "Right name")}
    return {("Left name", "Right name"), (f"Name under {s1}", f"Name under {s2}")}


def metin_kutulari(q):
    return [i for i, x in enumerate(q) if x.get("question_type") != "dropdown"]


def temiz(x):
    """POST govdesine yalniz yazilabilir alanlar (question_id vb. okuma alanlari gitmez); options yalniz label."""
    o = {k: x[k] for k in ALANLAR if k in x and x[k] is not None}
    if "options" in o:
        o["options"] = [{"label": y.get("label")} for y in o["options"] or []]
        if not o["options"]:
            o.pop("options")
    return o


def hedef_sorular(cift, canli):
    """Canli sorulardan beklenen yeni liste; kapi ihlalinde ValueError (DUR). Doner (yeni_liste, zaten_hedefte)."""
    hedef = [q["question_text"] for q in personalization_questions(cift)]
    m = metin_kutulari(canli)
    if len(m) != 3:
        raise ValueError(f"metin kutusu sayisi {len(m)} (3 degil)")
    ad = [canli[i].get("question_text") for i in m]
    if ad[0] == ad[1]:
        raise ValueError("iki isim kutusu ayni etiket (sol / sag belirsiz)")
    if ad[2] != "Your message":
        raise ValueError("ucuncu metin kutusu 'Your message' degil")
    zaten = ad == hedef and all(canli[i].get("required") is True for i in m)
    if not zaten and tuple(ad[:2]) not in eski_etiketler(cift) and ad[:2] != hedef[:2]:
        raise ValueError("isim kutusu etiketi beklenen eski ya da yeni etiket degil")
    yeni = [temiz(x) for x in canli]
    for j, i in enumerate(m):
        yeni[i]["question_text"] = hedef[j]
        yeni[i]["required"] = True
        if len(hedef[j]) > 45:
            raise ValueError("soru metni 45 karakteri asiyor")
    return yeni, zaten


def ayni(canli, beklenen):
    """Geri okuma: soru sayisi, sira, metin, tip, required, max, talimat, secenek etiketleri birebir."""
    a = [(x.get("question_text"), x.get("question_type"), bool(x.get("required")), x.get("max_allowed_characters"),
          x.get("instructions") or None, [o.get("label") for o in x.get("options") or []]) for x in canli]
    b = [(x.get("question_text"), x.get("question_type"), bool(x.get("required")), x.get("max_allowed_characters"),
          x.get("instructions") or None, [o.get("label") for o in x.get("options") or []]) for x in beklenen]
    return a == b


def _norm(x, haric):
    """Bos deger (None, []) ile alanin hic olmamasi esdeger (Etsy GET null doner, POST govdesi bos alani gondermez)."""
    o = {k: v for k, v in x.items() if k not in haric and k not in OKUMA_ALANI and v not in (None, [])}
    if "options" in o:
        o["options"] = [{k: v for k, v in (y or {}).items() if k not in OKUMA_ALANI} for y in o["options"] or []]
    return o


def once_ile_ayni(once, sonra):
    """Geri okuma ONCE yedegiyle: soru sayisi ve sira ayni; metin kutularinda yalniz question_text ve required degisebilir; diger her alan
    (dropdown'larin tamami dahil) aynen. Okuma kimlikleri (question_id, option_id) haric."""
    m = metin_kutulari(once)
    if len(once) != len(sonra) or metin_kutulari(sonra) != m:
        return False
    return all(_norm(a, {"question_text", "required"} if i in m else set()) == _norm(b, {"question_text", "required"} if i in m else set())
               for i, (a, b) in enumerate(zip(once, sonra)))


def kota_dur(api, ne):
    """Yazimdan hemen once: kota okunmus olmali ve >= KOTA_DUR; degilse DUR (RuntimeError). remaining None = basligi okunmadi."""
    api.kota_kapisi(ne)
    if api.remaining is None:
        raise RuntimeError(f"kota okunamadi (x-remaining-today yok), {ne} yazilmadi")
    if int(api.remaining) < KOTA_DUR:
        raise RuntimeError(f"kota {api.remaining} < {KOTA_DUR}, {ne} yazilmadi")


def pilot_kanit(yol):
    """Parti oncesi pilot kaydi (Drive yaz_<pilot kosusu>): tek satir PILOT_ID YAZILDI + geri okuma True, ONCE/SONRA yedegi. Yoksa ValueError."""
    d = pathlib.Path(yol)
    f = d / "SONUC.csv"
    if not f.is_file():
        raise ValueError(f"pilot kaydi yok ({f})")
    rows = list(csv.DictReader(open(f, encoding="utf-8")))
    if len(rows) != 1 or rows[0].get("listing_id") != PILOT_ID or rows[0].get("durum") != "YAZILDI" or rows[0].get("geri_okuma") != "True":
        raise ValueError("pilot kaydi gecersiz (tek satir, PILOT_ID, YAZILDI, geri okuma True olmali)")
    for alt in ("ONCE", "SONRA"):
        g = d / alt / f"{PILOT_ID}.json"
        if not g.is_file() or not (json.loads(g.read_text(encoding="utf-8")) or {}).get("personalization_questions"):
            raise ValueError(f"pilot {alt} yedegi yok ya da bos")


def main(api=None, shop=None, argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--yaz", action="store_true")
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--pilot-kanit", default="")
    a = ap.parse_args(argv)
    ids = [x.strip() for x in a.ids.split(",") if x.strip()]
    P = poster_ciftleri()
    if not ids or not all(re.fullmatch(r"\d+", x) for x in ids) or len(set(ids)) != len(ids):
        raise SystemExit("DUR: ids bos, sayi disi ya da tekrarli")
    if any(x not in P for x in ids):
        raise SystemExit("DUR: ids yalniz 78 poster ilani olabilir (pod78_ids.csv); dijital ilan yazilmaz")
    if a.yaz and (len(ids) > PARTI_AZAMI or (a.pilot and len(ids) != 1)):
        raise SystemExit(f"DUR: yazimda en cok {PARTI_AZAMI} ilan; --pilot tek ilan")
    if a.yaz and a.pilot and ids != [PILOT_ID]:
        raise SystemExit(f"DUR: pilot yalniz {PILOT_ID} (Merkez onayi c)")
    if a.yaz and a.pilot and a.pilot_kanit:
        raise SystemExit("DUR: --pilot ile --pilot-kanit birlikte verilmez")
    if a.yaz and not a.pilot:
        if not a.pilot_kanit:
            raise SystemExit("DUR: parti yazimi pilot kaydi ister (--pilot-kanit); once pilot")
        try:
            pilot_kanit(a.pilot_kanit)
        except ValueError as e:
            raise SystemExit(f"DUR: {e}")
    out = pathlib.Path(a.out)
    for d in ("ONCE", "SONRA"):
        (out / d).mkdir(parents=True, exist_ok=True)
    if api is None:
        k_, s_ = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
        mask(k_); mask(s_)
        store = TokenStore(os.environ["TOKEN_FILE"], k_, s_)
        if store.needs_refresh():
            store.refresh()
        api, shop = Etsy(store), os.environ["ETSY_SHOP_ID"]
    rows, rc = [], 0

    def yaz_csv():
        with open(out / "SONUC.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=SUTUN); w.writeheader(); w.writerows(rows)

    if a.yaz and not a.pilot:                     # pilot ilan canlida hala hedefte mi (pilot sonrasi biri degistirdiyse parti yok)
        try:
            api.kota_kapisi("pilot canli kontrol")
            kp = (api.get(f"/listings/{PILOT_ID}/personalization") or {}).get("personalization_questions") or []
            if not hedef_sorular(P[PILOT_ID], kp)[1]:
                raise ValueError("pilot ilan canlida hedefte degil")
        except (Exception, SystemExit) as e:      # noqa: BLE001
            print(f"DUR pilot kontrolu: {e}")
            return 1
    for n, lid in enumerate(ids, 1):
        cift = P[lid]
        r = dict(listing_id=lid, cift=cift, durum="", geri_okuma="", **{"not": ""})
        try:
            api.kota_kapisi(f"kutu {lid}")
            if api.remaining is not None and int(api.remaining) < KOTA_DUR:      # ilk istekten once None olabilir; yazim oncesi kota_dur kesin
                raise RuntimeError(f"kota {api.remaining} < {KOTA_DUR}")
            ilan = api.get(f"/listings/{lid}") or {}
            if ilan.get("state") != "active":
                raise RuntimeError(f"state {ilan.get('state')} (active degil; updateListing taslagi yayina alabilir, dokunulmaz)")
            k = api.get(f"/listings/{lid}/personalization") or {}
            canli = k.get("personalization_questions") or []
            (out / "ONCE" / f"{lid}.json").write_text(json.dumps(k, ensure_ascii=False, indent=1), encoding="utf-8")
            yeni, zaten = hedef_sorular(cift, canli)
            m = metin_kutulari(canli)
            r.update({f"eski_{j + 1}": canli[i].get("question_text") for j, i in enumerate(m)},
                     eski_required="|".join(str(canli[i].get("required")) for i in m),
                     **{f"yeni_{j + 1}": yeni[i]["question_text"] for j, i in enumerate(m)}, yeni_required="True|True|True")
            if zaten:
                r["durum"] = "ATLA (zaten hedefte)"
            elif not a.yaz:
                r["durum"] = "KURU"
            else:
                kota_dur(api, lid)
                api.post_json(f"/shops/{shop}/listings/{lid}/personalization?supports_multiple_personalization_questions=true",
                              {"personalization_questions": yeni})
                k2 = api.get(f"/listings/{lid}/personalization") or {}
                (out / "SONRA" / f"{lid}.json").write_text(json.dumps(k2, ensure_ascii=False, indent=1), encoding="utf-8")
                ilan2 = api.get(f"/listings/{lid}") or {}
                sonra = k2.get("personalization_questions") or []
                ok = ayni(sonra, yeni) and once_ile_ayni(canli, sonra) and ilan2.get("state") == "active"
                r.update(durum="YAZILDI", geri_okuma=str(ok))
                if not ok:
                    raise RuntimeError("geri okuma farki (POST govdesi, ONCE yedegi ya da state)")
        except (Exception, SystemExit) as e:      # noqa: BLE001  herhangi bir hata DUR (Merkez f)
            r["durum"] = r["durum"] or "DUR"
            r["not"] = str(e)
            rows.append(r); yaz_csv()
            print(f"DUR {lid} {cift}: {e}")
            return 1
        rows.append(r); yaz_csv()
        print(f"{n}/{len(ids)} {lid} {cift} {r['durum']} geri_okuma={r['geri_okuma'] or '-'} kalan_kota={api.remaining}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
