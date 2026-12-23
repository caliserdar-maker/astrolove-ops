#!/usr/bin/env python3
"""Siparis otomasyonu ZAMANLANMIS TARAMA (5 Ara 2026; KARARLAR_20261205_51/75). SALT OKUMA: Etsy'ye yazma / mesaj YOK.

Ortak Etsy istemcisi (etsy_common.Etsy; dogrudan requests YOK): GET /shops/{shop}/receipts was_paid=true, was_shipped=false,
was_canceled=false, min_created=BASLANGIC (repo degiskeni SIPARIS_OTOMATIK_BASLANGIC, epoch sn; otomasyon oncesi elle islenmis acik
siparisler yeniden uretilmesin diye ZORUNLU), limit 100, sayfali. Receipt listesi kalem + varyasyonu icerir: siparis basina EK istek YOK.
Her receipt ONCE maskelenir. Yalniz 78 poster ilani (data/pod/pod78_ids.csv; yeni akis aciksa 78 dijital ilan da) iceren receipt'ler islenir; digerleri yalniz sayilir.

Cift islem / yarim kalma (gizli Drive durum klasoru, her siparis icin <iz>.json; iz = opak HMAC, receipt dosya adinda YOK):
  yok                       -> yeni: tetikle (deneme 1)
  tamam | belirsiz | fail   -> atla (son durum; belirsiz = Serdar degisken yazar, fail = kapi FAIL, Merkez)
  zaman_asimi               -> atla (uretim suruyor olabilir; Merkez)
  tetiklendi | uretimde, yas < YARIM_DK (240) -> atla (suruyor)
  tetiklendi | uretimde | yarim, deneme < AZAMI_DENEME, yas >= YARIM_DK (yarim icin yas sarti yok) -> yeniden tetikle (deneme + 1);
      ANCAK uretim is akislarinda aktif kosu varsa (GitHub API; hata = var) bu tur ertelenir
  uretimde ve kaynak etsy degil (form), yas >= YARIM_DK -> 'fail' (Etsy'deki ilk bilgiyle uretilmez)
  tetiklendi | uretimde | yarim, deneme >= AZAMI_DENEME -> 'fail' yazilir (yarim, deneme bitti), kosu kirmizi
Kota kapisi (CLAUDE.md KOTA SINIRI 10, "tahmini istek + 10"): ilk sayfadan sonra her sonraki sayfa isteginden ONCE kalan >= kalan sayfa
sayisi + 10; degilse DUR (cikis 3). Istemci her istekten once sert taban 10'u ayrica uygular.
Cikti (OUT, umask 077; yalniz runner): tetikle.tsv (receipt<TAB>iz<TAB>deneme), <iz>/KISISEL.json, durum_yaz/<iz>.json, OZET.json
(yalniz sayilar). Loga yalniz sayilar basilir.
Kullanim: tara.py --durum DURUM_DIZINI --out OUT [--kuru]"""
import argparse
import json
import os
import pathlib
import sys
import time

KOK = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "etsy"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ortak import iz, maske, utc, yeni_acik  # noqa: E402

YARIM_DK = 240                     # tetiklenen / uretimdeki kosu bu surede sonuc yazmadiysa yarim (giris kosusu en fazla 210 dk + kuyruk payi)
URETIM_AKISLARI = {"siparis-yeni.yml", "siparis-otomatik.yml", "siparis-yardimci.yml", "siparis-giris.yml", "siparis-dijital.yml"}
AZAMI_DENEME = 2                   # CLAUDE.md "en fazla 2 deneme"
SAYFA = 100


def poster_ilanlari(yeni=None):
    """78 poster ilani; yeni tasarim akisi aciksa (config/siparis_yeni.json) 78 dijital ilan da."""
    import csv
    if yeni is None:
        yeni = yeni_acik()
    return {str(r["listing_id"]).strip() for d in (("pod78", "dijital78") if yeni else ("pod78",))
            for r in csv.DictReader(open(KOK / "data" / "pod" / f"{d}_ids.csv", encoding="utf-8"))}


def karar_ver(durum, simdi):
    """durum: <iz>.json icerigi ya da None -> (eylem, yeni_deneme). eylem: tetikle | atla | fail."""
    if not durum:
        return "tetikle", 1
    d, n = durum.get("durum"), int(durum.get("deneme") or 0)
    if d in ("tamam", "belirsiz", "fail", "zaman_asimi", "kontrol_et"):
        return "atla", n                                          # zaman_asimi: uretim suruyor olabilir, otomatik yeniden deneme YOK
    if d not in ("tetiklendi", "uretimde", "yarim"):
        return "atla", n                                          # bilinmeyen durum: dokunma (temkinli)
    yas = (simdi - float(durum.get("zaman_epoch") or 0)) / 60
    if d in ("tetiklendi", "uretimde") and yas < YARIM_DK:
        return "atla", n
    if n >= AZAMI_DENEME or d == "uretimde" and durum.get("kaynak") not in (None, "etsy"):
        return "fail", n                                          # formla (duzeltilmis bilgiyle) baslayan kosu yarida kaldi: Etsy'deki ilk bilgiyle URETILMEZ
    return "tetikle", n + 1


def oku(api, shop, baslangic):
    """Etsy acik siparisleri (sayfali). Her sayfadan once kota kapisi (ilk sayfa haric: kalan bilinmiyor)."""
    out, ofs, toplam = [], 0, None
    while True:
        if toplam is not None:
            kalan_sayfa = max(1, -(-(toplam - ofs) // SAYFA))
            if api.remaining is None or int(api.remaining) < kalan_sayfa + 10:
                raise SystemExit(f"DUR: kota kapisi: kalan {api.remaining} < tahmini {kalan_sayfa} + 10")
        d = api.get(f"/shops/{shop}/receipts", params={"was_paid": "true", "was_shipped": "false", "was_canceled": "false",
                                                       "min_created": int(baslangic), "limit": SAYFA, "offset": ofs}) or {}
        res = d.get("results") or []
        for rc in res:                                            # ONCE maske (receipt no)
            if rc.get("receipt_id") is not None:
                print(maske(rc["receipt_id"]), flush=True)
        out += res
        toplam = int(d.get("count") or 0)
        ofs += SAYFA
        if len(res) < SAYFA or ofs >= toplam:
            return out


def aktif_uretim_var():
    """Yeniden denemeden ONCE (inceleme YUKSEK 2): uretim is akislarinda aktif (queued / in_progress) kosu var mi. API hatasi = var (temkinli:
    yeniden deneme bu tur ertelenir)."""
    import urllib.request
    for st in ("in_progress", "queued"):
        u = f"{os.environ.get('GITHUB_API_URL', 'https://api.github.com')}/repos/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs?status={st}&per_page=100"
        q = urllib.request.Request(u, headers={"Authorization": f"Bearer {os.environ.get('GH_TOKEN', '')}", "Accept": "application/vnd.github+json"})
        try:
            with urllib.request.urlopen(q, timeout=30) as y:
                j = json.loads(y.read().decode())
        except Exception:   # noqa: BLE001
            return True
        if any(os.path.basename(str(k.get("path") or "")) in URETIM_AKISLARI for k in j.get("workflow_runs") or []):
            return True
    return False


def isle(receiptler, durum_dizini, out, simdi, posterler, aktif=aktif_uretim_var):
    from siparis_kisisel import ozet
    out = pathlib.Path(out)
    (out / "durum_yaz").mkdir(parents=True, exist_ok=True)
    say = dict(okunan=len(receiptler), poster_degil=0, atla=0, tetikle=0, fail=0, izsiz=0, ertele=0)
    aktif_bel = []
    satir = []
    for rc in receiptler:
        r = str(rc.get("receipt_id") or "")
        o = ozet(rc)
        if not any(str(k.get("listing_id")) in posterler for k in o["kalemler"]):
            say["poster_degil"] += 1
            continue
        i = iz(r)
        if not i:
            say["izsiz"] += 1
            continue
        p = pathlib.Path(durum_dizini) / f"{i}.json"
        durum = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None
        eylem, n = karar_ver(durum, simdi)
        if eylem == "atla":
            say["atla"] += 1
            continue
        if eylem == "fail":
            say["fail"] += 1
            (out / "durum_yaz" / f"{i}.json").write_text(json.dumps(dict(durum="fail", deneme=n, zaman=utc(simdi), zaman_epoch=simdi,
                                                                         sebep="yarim kaldi, otomatik deneme yok (Merkez)")), encoding="utf-8")
            continue
        if durum and n > 1:                                       # yeniden deneme: aktif uretim varken YOK (eszamanli cift uretim riski)
            if not aktif_bel:
                aktif_bel.append(bool(aktif()))
            if aktif_bel[0]:
                say["ertele"] += 1
                continue
        say["tetikle"] += 1
        (out / i).mkdir(exist_ok=True)
        (out / i / "KISISEL.json").write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")
        (out / "durum_yaz" / f"{i}.json").write_text(json.dumps(dict(durum="tetiklendi", deneme=n, zaman=utc(simdi), zaman_epoch=simdi,
                                                                     kaynak="etsy")), encoding="utf-8")
        satir.append(f"{r}\t{i}\t{n}\n")
    (out / "tetikle.tsv").write_text("".join(satir), encoding="utf-8")
    return say


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--durum", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--kuru", action="store_true", help="yalniz sayim; tetikleme / durum yazimi yok")
    a = ap.parse_args()
    os.umask(0o077)
    b = os.environ.get("BASLANGIC", "")
    if not b.isdigit() or int(b) < 1700000000:
        print("::error::SIPARIS_OTOMATIK_BASLANGIC (epoch sn) tanimsiz / gecersiz: otomasyon oncesi acik siparisler yeniden uretilebilir, DUR")
        return 2
    if not iz("1"):
        print("::error::SIPARIS_IZ_ANAHTARI yok: cift islem kontrolu yapilamaz, DUR")
        return 2
    from etsy_common import Etsy, TokenStore
    store = TokenStore(os.environ["TOKEN_FILE"], os.environ["ETSY_API_KEY"], os.environ["ETSY_SHARED_SECRET"])
    if store.needs_refresh():
        store.refresh()
    api = Etsy(store)
    try:
        rcs = oku(api, os.environ["ETSY_SHOP_ID"], b)
    finally:
        store.write()
    simdi = time.time()
    say = isle(rcs, a.durum, a.out, simdi, poster_ilanlari())
    if a.kuru:
        import shutil
        for p in pathlib.Path(a.out).iterdir():
            shutil.rmtree(p) if p.is_dir() else p.unlink()
        say["kuru"] = True
    say.update(istek=api.calls, kota_kalan=api.remaining)
    (pathlib.Path(a.out) / "OZET.json").write_text(json.dumps(say), encoding="utf-8")
    print("TARA", json.dumps(say), flush=True)
    return 1 if say["fail"] or say["izsiz"] else 0


if __name__ == "__main__":
    sys.exit(main())
