#!/usr/bin/env python3
"""SIRA OKUMASI (Subat plani v3 §4.5 / §9; U1 gorevi, Merkez 18 Ara onayi). SALT OKUMA: yalniz GET, yalniz API anahtari.

Ne okur:
  1) Her cift icin cift adi sorgusu ("{a} and {b}", kucuk harf): findAllListingsActive keywords, sort_on=score, limit 100,
     offset 0..400 (ilk 500). Bizim o ciftteki poster VE dijital ilanimiz bulununca sorgu erken biter. Bulunamayan ilan 501.
  2) Genel sorgular (--genel, ';' ile): ilk 500'de bizim 156 ilanimizdan bulunanlarin sirasi; bulunamayan 501.
  3) Ilan istatistigi: /listings/batch (100'luk) -> views, num_favorers (ikinci gosterge).
Sinir: API sort_on=score sirasi Etsy arama sayfasindaki kisisellestirilmis siraya birebir esit degildir; kol karsilastirmasi
icin ayni olcum yontemi her okumada ayni kalir (plan §4.5-1).
Kota: her istekten once kalan - 1 < --kota-alt ise temiz DUR (cikis 3); varsayilan etsy_common.KOTA_SINIRI (10). Kalan ilk
yanittan once bilinmez: ilk istek her durumda gider (en cok 1 istek).
Plan kurali (KARARLAR_20261216_14) "kalan 2.000'in altina inmez" kosu girdisi olarak verilir.
Cikti (--out): SIRA.csv (sorgu x ilan), ILAN_ISTAT.csv, OZET.json. Log: yalniz sayilar (KimlikSuz).
Etsy istemcisinin SystemExit'i (3. kez 5xx, uzun 429, 400, kota basligi yok) yakalanir: o ana kadarki kismi cikti yazilir, cikis 1.
MAGAZA modu (--tur magaza; Serdar 30 Ara 2026 21:45 plani, bolum 5-6): cift sorgusu yok. Once magazanin BUTUN aktif ilanlari
okunur (GET /shops/39729443/listings/active; views, num_favorers), sonra config/u1_sira/olcum30_sorgu.csv'deki 19 arama (ilk 500).
--tur magaza_ilan: yalniz ilan okumasi (3-4 istek), arama yok. Views birikimlidir (19 ve 23 Ara okumalari: 156 ilanda azalan yok);
iki okumanin farki alinir. Cikti: ILAN.csv, SORGU.csv (sorgu basina toplam / okunan), SIRA.csv (yalniz bulunan ilanlar), OZET.json.
SORGU.csv'de satiri olan sorguda SIRA.csv'de olmayan ilan = ilk 500'de yok; SORGU.csv'de olmayan sorgu = OKUNMADI.
Cikis: 0 temiz, 3 kota, 1 hata."""
import argparse
import csv
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402
import dijital_arastirma as D  # noqa: E402

SAYFA_N = 100
SAYFA_AZAMI = 5            # ilk 500
BULUNAMADI = 501
BATCH_N = 100
KOK = Path(__file__).resolve().parents[2] / "config" / "u1_sira"
GENEL_VARSAYILAN = {
    "poster": ["zodiac couple print", "couple wall art", "astrology gift"],
    "dijital": ["zodiac couple printable", "zodiac digital download", "astrology gift"],
}
SIRA_ALAN = ["olcum_utc", "sorgu", "sorgu_turu", "listing_id", "cift", "urun", "sira", "toplam_sonuc", "okunan_sayfa"]
ISTAT_ALAN = ["olcum_utc", "listing_id", "cift", "urun", "views", "num_favorers", "state"]
MAGAZA = "39729443"
SORGU_DOSYA = KOK / "olcum30_sorgu.csv"
ILAN_AZAMI_SAYFA = 20
ILAN_ALAN = ["olcum_utc", "listing_id", "baslik", "views", "num_favorers", "state", "state_timestamp",
             "original_creation_timestamp", "last_modified_timestamp"]
SORGU_ALAN = ["olcum_utc", "sorgu", "kume", "toplam_sonuc", "okunan_sayfa", "okunan_sonuc", "bizden_bulunan"]
MSIRA_ALAN = ["olcum_utc", "sorgu", "kume", "listing_id", "sira"]


class KotaDur(Exception):
    pass


def log(m):
    print(m, flush=True)


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ilanlar_oku(kok=KOK):
    """-> liste[{listing_id, cift, urun, a, b}]; iki dosyada ayni 78 cift olmali."""
    out = []
    for urun, ad in (("poster", "poster78.csv"), ("dijital", "dijital78.csv")):
        with open(kok / ad, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                a, b = r["cift"].split("_")
                out.append({"listing_id": str(int(r["listing_id"])), "cift": r["cift"], "urun": urun,
                            "a": a.lower(), "b": b.lower()})
    p = {x["cift"] for x in out if x["urun"] == "poster"}
    d = {x["cift"] for x in out if x["urun"] == "dijital"}
    if p != d or len(p) != 78:
        raise SystemExit(f"HATA: cift listeleri uyusmuyor (poster {len(p)}, dijital {len(d)})")
    return out


def cift_sorgusu(ilan):
    return f"{ilan['a']} and {ilan['b']}"


class Okuyucu:
    def __init__(self, api, kota_alt):
        self.api = api
        self.kota_alt = kota_alt
        self.istek = 0

    def kapi(self, sonraki=0):
        """Kalan - sonraki istek sayisi < kota_alt ise DUR (kalan kota_alt'in altina hic inmez)."""
        r = self.api.remaining
        if r is not None and int(r) - sonraki < self.kota_alt:
            raise KotaDur(f"kalan {r} < {self.kota_alt} + {sonraki}")

    def al(self, yol, params):
        self.kapi(sonraki=1)
        j = self.api.get(yol, params=params)
        self.istek += 1
        return j or {}

    def ara(self, sorgu, hedefler, kesikte_sur=False):
        """hedefler: aranan listing_id kumesi (bos = hepsini topla). -> (sira dict, toplam, okunan sayfa)."""
        sira, toplam, sayfa = {}, None, 0
        self.okunan, self.kisa = 0, 0
        for k in range(SAYFA_AZAMI):
            j = self.al("/listings/active", {"keywords": sorgu, "sort_on": "score", "limit": SAYFA_N,
                                             "offset": SAYFA_N * k})
            sayfa += 1
            if toplam is None:
                toplam = j.get("count")
            res = j.get("results") or []
            self.okunan += len(res)
            if len(res) < 0.95 * min(SAYFA_N, max(0, (toplam or 0) - SAYFA_N * k)):
                self.kisa += 1   # beklenenden belirgin az sonuc donen sayfa
            for i, L in enumerate(res):
                lid = str(L.get("listing_id"))
                if lid in hedefler and lid not in sira:
                    sira[lid] = SAYFA_N * k + i + 1
            if kesikte_sur:   # magaza olcumu: 98 sonucluk sayfa aramayi bitirmez; son sayfa sayidan anlasilir
                if not res or (isinstance(toplam, int) and SAYFA_N * (k + 1) >= toplam):
                    break
                continue
            if len(res) < SAYFA_N or (hedefler and set(hedefler) <= set(sira)):
                break
        return sira, toplam, sayfa


def calis(out, api, tur, genel, kota_alt, ilanlar=None, cift_sec=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ilanlar = ilanlar if ilanlar is not None else ilanlar_oku()
    bizim = {x["listing_id"]: x for x in ilanlar}
    ok = Okuyucu(api, kota_alt)
    t0 = utc()
    satir, istat, durum = [], [], "bitti"
    ciftler = sorted({x["cift"] for x in ilanlar})
    if cift_sec:
        ciftler = [c for c in ciftler if c in cift_sec]
    try:
        ok.kapi()
        for c in ciftler:
            grup = [x for x in ilanlar if x["cift"] == c]
            q = cift_sorgusu(grup[0])
            sira, toplam, sayfa = ok.ara(q, {x["listing_id"] for x in grup})
            for x in grup:
                satir.append({"olcum_utc": utc(), "sorgu": q, "sorgu_turu": "cift", "listing_id": x["listing_id"],
                              "cift": c, "urun": x["urun"], "sira": sira.get(x["listing_id"], BULUNAMADI),
                              "toplam_sonuc": toplam, "okunan_sayfa": sayfa})
        for q in genel:
            sira, toplam, sayfa = ok.ara(q, set(bizim))
            for lid, x in bizim.items():
                if tur != "hepsi" and x["urun"] != tur and q not in GENEL_VARSAYILAN.get(x["urun"], []):
                    continue
                satir.append({"olcum_utc": utc(), "sorgu": q, "sorgu_turu": "genel", "listing_id": lid,
                              "cift": x["cift"], "urun": x["urun"], "sira": sira.get(lid, BULUNAMADI),
                              "toplam_sonuc": toplam, "okunan_sayfa": sayfa})
        ids = list(bizim)
        for i in range(0, len(ids), BATCH_N):
            j = ok.al("/listings/batch", {"listing_ids": ",".join(ids[i:i + BATCH_N])})
            for L in j.get("results") or []:
                lid = str(L.get("listing_id"))
                if lid in bizim:
                    istat.append({"olcum_utc": utc(), "listing_id": lid, "cift": bizim[lid]["cift"],
                                  "urun": bizim[lid]["urun"], "views": L.get("views"),
                                  "num_favorers": L.get("num_favorers"), "state": L.get("state")})
    except KotaDur as e:
        durum = f"kota: {e}"
    except SystemExit as e:   # Etsy istemcisi (etsy_common._call): kismi cikti yazilir, cikis 1
        durum = f"hata: {str(e)[:300]}"
    for ad, alan, rows in (("SIRA.csv", SIRA_ALAN, satir), ("ILAN_ISTAT.csv", ISTAT_ALAN, istat)):
        with open(out / ad, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=alan)
            w.writeheader()
            w.writerows(rows)
    bulunan = sum(1 for r in satir if r["sorgu_turu"] == "cift" and r["sira"] != BULUNAMADI)
    ozet = {"baslangic_utc": t0, "bitis_utc": utc(), "durum": durum, "tur": tur, "cift_sayisi": len(ciftler),
            "genel": genel, "istek": ok.istek, "kalan_kota": api.remaining, "kota_alt": kota_alt,
            "sira_satiri": len(satir), "cift_sorgusunda_bulunan": bulunan, "istat_satiri": len(istat),
            "yontem": "findAllListingsActive sort_on=score, ilk 500, bulunamayan 501"}
    (out / "OZET.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"istek {ok.istek}, kalan {api.remaining}, sira satiri {len(satir)}, cift bulunan {bulunan}, durum "
        f"{durum.split(':')[0]}")
    if durum == "bitti":
        return 0
    return 3 if durum.startswith("kota") else 1


def sorgular_oku(yol=SORGU_DOSYA):
    with open(yol, encoding="utf-8") as f:
        r = [(" ".join(x["sorgu"].split()).lower(), x["kume"].strip()) for x in csv.DictReader(f)]
    if not r or len({q for q, _ in r}) != len(r) or not all(q and k for q, k in r):
        raise SystemExit("HATA: sorgu listesi bos, tekrarli ya da eksik")
    return r


def magaza_ilanlari(ok):
    """Butun aktif ilanlar. Sayfalama eksik / tekrarli ya da views yoksa SystemExit: aramalara hak harcanmadan durur."""
    out, toplam = [], None
    for k in range(ILAN_AZAMI_SAYFA):
        j = ok.al(f"/shops/{MAGAZA}/listings/active", {"limit": SAYFA_N, "offset": SAYFA_N * k})
        res, c = j.get("results") or [], j.get("count")
        if not isinstance(c, int) or (toplam is not None and c != toplam):
            raise SystemExit(f"HATA: aktif ilan sayisi okunamadi ya da degisti ({toplam} -> {c})")
        toplam = c
        out += res
        if not res or len(out) >= toplam:
            break
    if not out or len(out) != toplam or len({str(x.get("listing_id")) for x in out}) != toplam:
        raise SystemExit(f"HATA: okunan ilan {len(out)}, magaza sayisi {toplam}")
    eksik = sum(1 for x in out if type(x.get("views")) is not int)
    if eksik:
        raise SystemExit(f"HATA: {eksik} ilanda goruntulenme (views) yok")
    return out


def calis_magaza(out, api, kota_alt, sorgular):
    """sorgular: [(sorgu, kume)]; bos = yalniz ilan okumasi."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ok = Okuyucu(api, kota_alt)
    t0, durum = utc(), "bitti"
    ilan, sorgu_s, sira_s, supheli = [], [], [], []
    try:
        for L in magaza_ilanlari(ok):
            r = {a: L.get(a) for a in ILAN_ALAN}
            r.update(olcum_utc=utc(), listing_id=str(L["listing_id"]), baslik=L.get("title"))
            ilan.append(r)
        bizim = {r["listing_id"] for r in ilan}
        ok.kapi(sonraki=SAYFA_AZAMI * len(sorgular))   # yarim olcum yerine hic baslamaz
        for q, kume in sorgular:
            sira, toplam, sayfa = ok.ara(q, bizim, kesikte_sur=True)
            # bir sayfa bile beklenenin %95'inden az donduyse "ilk 500'de yok" denemez
            if not isinstance(toplam, int) or not toplam or ok.kisa:
                supheli.append(q)
            sorgu_s.append({"olcum_utc": utc(), "sorgu": q, "kume": kume, "toplam_sonuc": toplam, "okunan_sayfa": sayfa,
                            "okunan_sonuc": ok.okunan, "bizden_bulunan": len(sira)})
            sira_s += [{"olcum_utc": utc(), "sorgu": q, "kume": kume, "listing_id": lid, "sira": n}
                       for lid, n in sorted(sira.items(), key=lambda t: t[1])]
        if supheli:
            durum = f"hata: {len(supheli)} aramada sonuc eksik dondu: {'; '.join(supheli)}"
    except KotaDur as e:
        durum = f"kota: {e}"
    except SystemExit as e:
        durum = f"hata: {str(e)[:300]}"
    except Exception as e:  # noqa: BLE001 ag kopmasi: o ana kadar okunan kaybolmaz, cikis 1
        durum = f"hata: {type(e).__name__}"
    for ad, alan, rows in (("ILAN.csv", ILAN_ALAN, ilan), ("SORGU.csv", SORGU_ALAN, sorgu_s), ("SIRA.csv", MSIRA_ALAN, sira_s)):
        with open(out / ad, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=alan)
            w.writeheader()
            w.writerows(rows)
    ozet = {"baslangic_utc": t0, "bitis_utc": utc(), "durum": durum, "tur": "magaza" if sorgular else "magaza_ilan",
            "istek": ok.istek, "kalan_kota": api.remaining, "kota_alt": kota_alt, "ilan": len(ilan),
            "views_toplam": sum(r["views"] for r in ilan), "sorgu_istenen": len(sorgular), "sorgu_okunan": len(sorgu_s),
            "supheli_sorgu": supheli, "sira_satiri": len(sira_s),
            "yontem": "findAllListingsActive sort_on=score, ilk 500; views birikimli"}
    (out / "OZET.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"istek {ok.istek}, kalan {api.remaining}, ilan {len(ilan)}, sorgu {len(sorgu_s)}/{len(sorgular)}, durum "
        f"{durum.split(':')[0]}")
    if durum == "bitti":
        return 0
    return 3 if durum.startswith("kota") else 1


def main():
    sys.stdout = D.KimlikSuz(sys.stdout)
    sys.stderr = D.KimlikSuz(sys.stderr)
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--tur", choices=["poster", "dijital", "hepsi", "magaza", "magaza_ilan"], default="hepsi",
                    help="genel sorgu kumesi; cift sorgulari her turda poster + dijital birlikte okunur")
    ap.add_argument("--genel", default="", help="';' ile genel sorgular (bos = tura gore varsayilan)")
    ap.add_argument("--kota-alt", type=int, default=E.KOTA_SINIRI)
    ap.add_argument("--cift", default="", help="';' ile cift kodlari (bos = 78)")
    a = ap.parse_args()
    if a.tur in ("magaza", "magaza_ilan"):
        if a.genel.strip() or a.cift.strip():
            raise SystemExit("HATA: magaza olcumunde --genel / --cift kullanilmaz (sorgular olcum30_sorgu.csv, her olcumde ayni)")
        sorgular = sorgular_oku() if a.tur == "magaza" else []
        api = D.SaltOkur(E.APIKeyStore(os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")))
        return calis_magaza(a.out, api, a.kota_alt, sorgular)
    if a.genel.strip():
        genel = [" ".join(s.split()).lower() for s in a.genel.split(";") if s.strip()]
    elif a.tur == "hepsi":
        genel = list(dict.fromkeys(GENEL_VARSAYILAN["poster"] + GENEL_VARSAYILAN["dijital"]))
    else:
        genel = GENEL_VARSAYILAN[a.tur]
    cift_sec = {s.strip().upper() for s in a.cift.split(";") if s.strip()} or None
    st = E.APIKeyStore(os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", ""))
    api = D.SaltOkur(st)
    t = time.time()
    kod = calis(a.out, api, a.tur, genel, a.kota_alt, cift_sec=cift_sec)
    log(f"sure {int(time.time() - t)} sn")
    return kod


if __name__ == "__main__":
    sys.exit(main())
