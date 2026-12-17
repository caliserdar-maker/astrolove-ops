#!/usr/bin/env python3
"""Any Sign Pair MADE-TO-ORDER dijital siparis akisi (U2, 18 Ara 2026; Merkez karari).

Alici iki kisisellestirme alanina burclarini yazar ("Your sign: Scorpio" / "Partner's sign: Pisces"). Bu betik:
  Etsy receipt (SALT OKUMA) -> ilan config/any_sign_pair_ilanlar.json'da mi (listing_id -> G1 | G2) -> burc_normalize -> uretim adaptoru
  (any_sign_uretim.uret) -> Drive ASTROLOVE/SIPARIS_DIJITAL/<receipt>/ (PDF'ler + NOT_SERDAR.txt).
Belirsiz / eksik burc, uretim hatasi, Etsy dosya siniri (en cok 5 dosya, her biri 20 MB) -> URETILMEZ / YUKLENMEZ; ayni klasore
UYARI_SERDAR.txt yazilir.
MUSTERIYE HICBIR SEY GONDERILMEZ, ETSY'YE YAZIM YOK (Etsy'de siparise dosya yukleyen public API yok: teslim Serdar'in
"Orders & Shipping > Complete order > Upload" adimidir; depo CLAUDE.md "MUSTERIYE DOKUNAN HER EYLEM").
Cift islem: hedefte <receipt>/ klasoru varsa receipt ATLANIR (yeniden uretim icin klasor elle silinir).
Musteri verisi: alici adi / adres / e-posta / tutar okunmaz (siparis_kisisel.ozet); loga yalniz sayilar basilir; kisisellestirme
metni yalniz gizli Drive notuna yazilir.

Kullanim:
  any_sign_pair.py --receipt-json R.json [R2.json ...] [--hedef gdrive:ASTROLOVE/SIPARIS_DIJITAL | G:/My Drive/ASTROLOVE/SIPARIS_DIJITAL]
  any_sign_pair.py --etsy --since-days 14     (canli salt okuma; TOKEN_FILE, ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID;
                                                Actions'ta kilit_bekle.py adimindan sonra)
  --kuru: uretim ve Drive yazimi yok, yalniz karar sayimi.
Cikis: 0 (uyari / hata yok), 1 (en az bir UYARI ya da hata; ayrinti Drive notunda), 2 (yapilandirma hatasi).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

BURADA = Path(__file__).resolve().parent
KOK = BURADA.parents[1]
sys.path.insert(0, str(BURADA))
sys.path.insert(0, str(KOK / "scripts" / "etsy"))
import burc_normalize as BN          # noqa: E402
import any_sign_uretim as AU         # noqa: E402

CONFIG = KOK / "config" / "any_sign_pair_ilanlar.json"
VARSAYILAN_HEDEF = "gdrive:ASTROLOVE/SIPARIS_DIJITAL"
URUNLER = ("G1", "G2")
ETSY_DOSYA_SAYI = 5
ETSY_DOSYA_MB = 20_000_000                  # ortak.BOYUT_SINIRI["dijital"] ile ayni (Etsy 20 MB)
NOT_DOSYA = "NOT_SERDAR.txt"
UYARI_DOSYA = "UYARI_SERDAR.txt"
# Kisisellestirme olmayan varyasyonlar (bicim / boy / renk); kalan her deger burc metni sayilir
SECENEK_RE = re.compile(r"size|format|paper|colou?r|renk|boy|olcu|quantity|style|option", re.I)
BOS_DEGER_RE = re.compile(r"^\s*(not requested on this item\.?|n/?a|none|-)\s*$", re.I)


# ---------------------------------------------------------------- yapilandirma
def ilanlari_oku(yol=CONFIG):
    """config -> {listing_id(str): 'G1'|'G2'}. Bozuk deger DUR (fail-closed)."""
    d = json.loads(Path(yol).read_text(encoding="utf-8"))
    out = {}
    for lid, urun in (d.get("ilanlar") or {}).items():
        if not str(lid).isdigit() or urun not in URUNLER:
            raise ValueError(f"config gecersiz satir: {lid} -> {urun}")
        out[str(lid)] = urun
    return out


# ---------------------------------------------------------------- receipt
def ozetle(rc):
    """Ham Etsy receipt ya da siparis_kisisel.ozet bicimi -> ozet (musteri kimligi yok)."""
    if "kalemler" in rc:
        return rc
    from siparis_kisisel import ozet
    return ozet(rc)


def kisisel_degerler(kalem):
    """kalem varyasyonlarindan kisisellestirme degerleri (secenek alanlari ve 'Not requested' haric), Etsy sirasiyla."""
    out = []
    for v in kalem.get("varyasyon") or []:
        ad, deger = str(v.get("ad") or ""), v.get("deger")
        if deger is None or SECENEK_RE.search(ad) or BOS_DEGER_RE.match(str(deger)):
            continue
        out.append(str(deger))
    return out


# ---------------------------------------------------------------- hedef (Drive)
def _yerel_mi(h):
    return re.match(r"^[A-Za-z]:[\\/]", h) is not None or ":" not in h


class Hedef:
    """Drive hedefi: yerel yol (G:/My Drive/... esitlenen klasor ya da test dizini) ya da rclone uzagi (gdrive:...)."""

    def __init__(self, kok):
        self.kok = str(kok).rstrip("/\\")
        self.yerel = _yerel_mi(self.kok)

    def var_mi(self, ad):
        """True / False; okunamazsa RuntimeError (bos varsayilanla devam YOK: cift uretim riski)."""
        if self.yerel:
            return (Path(self.kok) / ad).exists()
        r = subprocess.run(["rclone", "lsf", self.kok, "--dirs-only"], capture_output=True, text=True)
        if r.returncode != 0:
            if "directory not found" in (r.stderr or "").lower():
                return False
            raise RuntimeError("Drive hedefi okunamadi")
        return f"{ad}/" in r.stdout.splitlines()

    def yukle(self, yerel_klasor, ad):
        """klasoru hedef/<ad>/ altina kopyalar ve dosya adlarini geri okuyarak dogrular."""
        beklenen = sorted(str(p.relative_to(yerel_klasor)).replace("\\", "/") for p in Path(yerel_klasor).rglob("*") if p.is_file())
        if self.yerel:
            h = Path(self.kok) / ad
            shutil.copytree(yerel_klasor, h, dirs_exist_ok=False)
            geri = sorted(str(p.relative_to(h)).replace("\\", "/") for p in h.rglob("*") if p.is_file())
        else:
            u = f"{self.kok}/{ad}"
            if subprocess.run(["rclone", "copy", str(yerel_klasor), u], capture_output=True, text=True).returncode != 0:
                raise RuntimeError("Drive yuklemesi FAIL")
            r = subprocess.run(["rclone", "lsf", u, "-R", "--files-only"], capture_output=True, text=True)
            if r.returncode != 0:
                raise RuntimeError("Drive geri okuma FAIL")
            geri = sorted(s for s in r.stdout.splitlines() if s)
        if geri != beklenen:
            raise RuntimeError("Drive geri okuma farkli")
        return geri


# ---------------------------------------------------------------- notlar
TESLIM_ADIMLARI = """Teslim (yalniz Serdar; musteriye mesaj YOK):
1. Once PDF'leri ac: kapakta cift adi ({gorunen}) dogru mu bak.
2. Etsy > Shop Manager > Orders & Shipping.
3. Siparisi ac: #{receipt}.
4. "Complete order" > "Upload" ile bu klasordeki PDF dosyalarini ekle (en cok 5 dosya, her biri 20 MB alti).
5. "Complete order" ile bitir. Etsy aliciya indirme e-postasini kendisi gonderir."""


def not_metni(receipt, kalemler, simdi):
    s = [f"ANY SIGN PAIR SIPARISI #{receipt}  ({time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(simdi))})", ""]
    gorunen = []
    for i, k in enumerate(kalemler, 1):
        b1, b2 = k["cift"].split("_")
        g = f"{BN.GORUNEN[b1]} & {BN.GORUNEN[b2]}"
        gorunen.append(g)
        s.append(f"Kalem {i}: {k['urun']} {AU.URUN_AD[k['urun']]} | ilan {k['listing_id']} | adet {k['adet']}")
        s.append(f"  Cift: {g} ({k['cift']})")
        s.append("  Alicinin yazdigi: " + " | ".join(f'"{d}"' for d in k["degerler"]))
        for n in k["notlar"]:
            s.append(f"  Not: {n}")
        for d in k["dosyalar"]:
            s.append(f"  Dosya: {d}")
        if (k["adet"] or 1) > 1:
            s.append("  Adet 1'den fazla: ayni dosyalar tek kez yuklenir.")
        s.append("")
    s.append(TESLIM_ADIMLARI.format(gorunen=", ".join(gorunen), receipt=receipt))
    return "\n".join(s) + "\n"


def uyari_metni(receipt, sorunlar, simdi):
    s = [f"ANY SIGN PAIR SIPARISI #{receipt}: UYARI, URETIM YAPILMADI  ({time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(simdi))})", ""]
    for k in sorunlar:
        s.append(f"Kalem: {k['urun']} {AU.URUN_AD.get(k['urun'], '')} | ilan {k['listing_id']}")
        s.append("  Alicinin yazdigi: " + (" | ".join(f'"{d}"' for d in k["degerler"]) or "(bos)"))
        for u in k["uyarilar"]:
            s.append(f"  Sorun: {u}")
        s.append("")
    s.append("Musteriye otomatik hicbir sey gitmedi. Merkez cifti belirler; gerekirse musteriye soruyu Serdar sorar.")
    s.append("Cift belli olunca bu klasor silinip betik yeniden kosulur ya da tek cift elle uretilir.")
    return "\n".join(s) + "\n"


# ---------------------------------------------------------------- akis
def receipt_isle(rc, ilanlar, hedef, simdi, uretici=None, tmp=None, kuru=False):
    """-> 'ilan_disi' | 'atla' | 'hazir' | 'uyari' (kuru: 'kuru_hazir' | 'kuru_uyari')."""
    uretici = uretici or AU.uret
    o = ozetle(rc)
    r = str(o.get("receipt_id") or "")
    if not r.isdigit():
        raise ValueError("receipt_id gecersiz")
    kalemler = [k for k in o.get("kalemler") or [] if str(k.get("listing_id")) in ilanlar]
    if not kalemler:
        return "ilan_disi"
    if not kuru and hedef.var_mi(r):
        return "atla"
    islenen, sorunlar = [], []
    for k in kalemler:
        urun = ilanlar[str(k.get("listing_id"))]
        degerler = kisisel_degerler(k)
        n = BN.normalize(degerler)
        kayit = dict(listing_id=str(k.get("listing_id")), urun=urun, adet=k.get("adet"), degerler=degerler, cift=n.cift,
                     notlar=n.notlar, uyarilar=list(n.uyarilar), dosyalar=[])
        (islenen if n.ok else sorunlar).append(kayit)
    if kuru:
        return "kuru_uyari" if sorunlar else "kuru_hazir"
    with tempfile.TemporaryDirectory(dir=tmp) as td:
        kok = Path(td) / r
        kok.mkdir()
        if not sorunlar:
            for i, k in enumerate(islenen, 1):
                alt = kok if len(islenen) == 1 else kok / f"kalem{i}_{k['urun']}_{k['cift']}"
                try:
                    dosyalar = uretici(k["urun"], k["cift"], alt)
                except Exception as e:   # noqa: BLE001  (uretim hatasi -> UYARI, kosu surer)
                    k["uyarilar"].append(f"uretim hatasi: {str(e)[:200]}")
                    sorunlar.append(k)
                    continue
                if len(dosyalar) > ETSY_DOSYA_SAYI:
                    k["uyarilar"].append(f"Etsy siniri: {len(dosyalar)} dosya > {ETSY_DOSYA_SAYI}")
                for d in dosyalar:
                    if Path(d).stat().st_size > ETSY_DOSYA_MB:
                        k["uyarilar"].append(f"Etsy siniri: {Path(d).name} 20 MB ustu")
                if k["uyarilar"]:
                    sorunlar.append(k)
                k["dosyalar"] = [f"{Path(d).name} ({Path(d).stat().st_size / 1e6:.2f} MB)" for d in dosyalar]
            toplam = sum(len(k["dosyalar"]) for k in islenen)
            if not sorunlar and toplam > ETSY_DOSYA_SAYI:
                for k in islenen:
                    k["uyarilar"].append(f"Etsy siniri: siparis toplam {toplam} dosya > {ETSY_DOSYA_SAYI} (ZIP ya da bolme karari Merkez'de)")
                sorunlar = list(islenen)
        if sorunlar:
            for p in list(kok.iterdir()):                          # yarim / kurala aykiri uretim yuklenmez
                shutil.rmtree(p) if p.is_dir() else p.unlink()
            (kok / UYARI_DOSYA).write_text(uyari_metni(r, sorunlar, simdi), encoding="utf-8")
            hedef.yukle(kok, r)
            return "uyari"
        (kok / NOT_DOSYA).write_text(not_metni(r, islenen, simdi), encoding="utf-8")
        hedef.yukle(kok, r)
        return "hazir"


def isle(receiptler, ilanlar, hedef, simdi=None, uretici=None, tmp=None, kuru=False):
    simdi = time.time() if simdi is None else simdi
    say = dict(okunan=len(receiptler), ilan_disi=0, atla=0, hazir=0, uyari=0, hata=0, kuru_hazir=0, kuru_uyari=0)
    for rc in receiptler:
        try:
            say[receipt_isle(rc, ilanlar, hedef, simdi, uretici=uretici, tmp=tmp, kuru=kuru)] += 1
        except Exception:   # noqa: BLE001  (Drive / girdi hatasi: bu receipt hata, digerleri surer; deger basilmaz)
            say["hata"] += 1
    return say


def json_receiptler(yollar):
    out = []
    for y in yollar:
        d = json.loads(Path(y).read_text(encoding="utf-8"))
        if isinstance(d, dict) and "results" in d:
            d = d["results"]
        out += d if isinstance(d, list) else [d]
    return out


def etsy_receiptler(since_days):
    sys.path.insert(0, str(KOK / "scripts" / "siparis_otomatik"))
    from tara import oku                                        # ayni salt okuma + kota kapisi (KOTA_SINIRI 10)
    from etsy_common import Etsy, TokenStore
    store = TokenStore(os.environ["TOKEN_FILE"], os.environ["ETSY_API_KEY"], os.environ["ETSY_SHARED_SECRET"])
    if store.needs_refresh():
        store.refresh()
    api = Etsy(store)
    try:
        return oku(api, os.environ["ETSY_SHOP_ID"], int(time.time() - since_days * 86400))
    finally:
        store.write()


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--receipt-json", nargs="+")
    g.add_argument("--etsy", action="store_true")
    ap.add_argument("--since-days", type=int, default=14)
    ap.add_argument("--hedef", default=os.environ.get("ANY_SIGN_HEDEF", VARSAYILAN_HEDEF))
    ap.add_argument("--config", default=str(CONFIG))
    ap.add_argument("--kuru", action="store_true")
    a = ap.parse_args(argv)
    try:
        ilanlar = ilanlari_oku(a.config)
    except (OSError, ValueError) as e:
        print(f"DUR: config okunamadi: {e}")
        return 2
    if not ilanlar:
        print("ANY_SIGN_PAIR config bos (pilot sonrasi listing_id eklenecek): islenecek ilan yok")
        return 0
    rcs = json_receiptler(a.receipt_json) if a.receipt_json else etsy_receiptler(a.since_days)
    say = isle(rcs, ilanlar, Hedef(a.hedef), kuru=a.kuru)
    print("ANY_SIGN_PAIR", json.dumps(say), flush=True)
    return 1 if (say["uyari"] or say["hata"] or say["kuru_uyari"]) else 0


if __name__ == "__main__":
    sys.exit(main())
