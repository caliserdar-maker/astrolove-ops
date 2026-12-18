#!/usr/bin/env python3
"""Any Sign Pair MADE-TO-ORDER dijital siparis akisi (U2, 18 Ara 2026; Merkez karari).

Alici iki kisisellestirme alanina burclarini yazar ("Your sign: Scorpio" / "Partner's sign: Pisces"). Bu betik:
  Etsy receipt (SALT OKUMA) -> ilan config/any_sign_pair_ilanlar.json'da mi (listing_id -> G1 | G2) -> burc_normalize -> uretim adaptoru
  (any_sign_uretim.uret) -> Drive ASTROLOVE/SIPARIS_DIJITAL/<receipt>/ (PDF'ler + NOT_SERDAR.txt).
Belirsiz / eksik burc, uretim hatasi, Etsy dosya siniri (en cok 5 dosya, her biri 20 MB) -> URETILMEZ / YUKLENMEZ; ayni klasore
UYARI_SERDAR.txt yazilir.
MUSTERIYE HICBIR SEY GONDERILMEZ, ETSY'YE YAZIM YOK (Etsy'de siparise dosya yukleyen public API yok: teslim Serdar'in
"Orders & Shipping > Complete order > Upload" adimidir; depo CLAUDE.md "MUSTERIYE DOKUNAN HER EYLEM").
Cift islem: hedefte <receipt>/ klasoru TAMAM isaretiyle (_TAMAM.txt, yukleme + geri okuma bittikten SONRA yazilir) varsa receipt ATLANIR
(yeniden uretim icin klasor elle silinir). Isaretsiz (yarim yuklenmis) klasor ATLANMAZ, uzerine de yazilmaz: receipt HATA olur ve
<hedef>/_HATA/<receipt>_UYARI_SERDAR.txt yazilir (Serdar elle bakar, klasoru silip yeniden kosar).
Receipt duzeyindeki hata loga yalniz hata turu + maskeli receipt no ile basilir (deger / token yok).
Musteri verisi: alici adi / adres / e-posta / tutar okunmaz (siparis_kisisel.ozet); loga yalniz sayilar basilir; kisisellestirme
metni yalniz gizli Drive notuna yazilir.

Kullanim:
  any_sign_pair.py --receipt-json R.json [R2.json ...] [--hedef gdrive:ASTROLOVE/SIPARIS_DIJITAL | G:/My Drive/ASTROLOVE/SIPARIS_DIJITAL]
  any_sign_pair.py --etsy --since-days 14     (canli salt okuma; TOKEN_FILE, ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID;
                                                Actions'ta kilit_bekle.py adimindan sonra)
  any_sign_pair.py --etsy [--receipt-id N] --ozet-yaz OZET.json [--ciftler-yaz CIFTLER.txt]
                                               (yalniz Etsy OKUMASI: config'teki ilanlari iceren receipt'lerin musteri kimliksiz
                                                ozeti + gereken cift listesi yazilir; uretim / Drive YOK. any-sign-pair.yml bunu
                                                kilit altinda kosar, sonra token geri yazilir, sonra --receipt-json OZET.json ile uretir)
  --kuru: uretim ve Drive yazimi yok, yalniz karar sayimi.
  --sir-json F: her receipt klasoru Drive'a yuklenmeden ONCE scripts/guvenlik/sir_koru.py tara (F'deki sir degerleri + desenler);
                bulgu varsa o receipt YUKLENMEZ (HATA).
  Uretim: ANY_SIGN_PYTHON (dijital_g1g2/requirements.txt pinli venv'in python'u) + ANY_SIGN_SEMBOL_ONBELLEK (sembol_onbellek.py ile
  hazirlanmis onbellek). Surum ya da onbellek tutmazsa receipt UYARI olur (PDF yok).
Cikis: 0 (uyari / hata yok), 1 (en az bir UYARI ya da hata; ayrinti Drive notunda), 2 (yapilandirma hatasi).
"""
import argparse
import html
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
TAMAM_DOSYA = "_TAMAM.txt"                  # son adimda yazilir; yalniz bu dosyasi olan klasor "var" sayilir
HATA_KLASOR = "_HATA"
# Kisisellestirme olmayan varyasyonlar (bicim / boy / renk); kalan her deger burc metni sayilir. Sozcuk sinirli
# ("Boyfriend's sign" boy degil); ad BN.sade ile (kucuk harf, Turkce harf ASCII) karsilastirilir.
SECENEK_RE = re.compile(r"(?<![a-z])(sizes?|formats?|papers?|colou?rs?|renk|renkler|boy|boyut|olcu|quantity|styles?|options?)(?![a-z])")
BOS_DEGER_RE = re.compile(r"^\s*(not requested on this item\.?|n/?a|none|-)\s*$", re.I)


# ---------------------------------------------------------------- yapilandirma
def sir_tara(klasor, sir_json):
    """yuklemeden once sir taramasi (sir_koru.py tara: deger basmaz). Bulgu ya da tarama hatasi -> HedefHatasi (yukleme yok)."""
    r = subprocess.run([sys.executable, str(KOK / "scripts" / "guvenlik" / "sir_koru.py"), "tara", "--sir-json", str(sir_json),
                        str(klasor)], capture_output=True, text=True)
    if r.returncode != 0:
        raise HedefHatasi("sir taramasi FAIL: klasor yuklenmedi")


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
        ad, deger = html.unescape(str(v.get("ad") or "")), v.get("deger")
        if deger is None:
            continue
        deger = html.unescape(str(deger))                     # Etsy formatted_value HTML kodlu gelir (&amp; &#39; ...)
        if SECENEK_RE.search(BN.sade(ad)) or BOS_DEGER_RE.match(deger):
            continue
        out.append(deger)
    return out


def maskele(receipt):
    """log icin receipt no: yalniz son 3 hane."""
    r = str(receipt or "")
    return ("*" * max(len(r) - 3, 3)) + r[-3:] if r.isdigit() else "(gecersiz)"


# ---------------------------------------------------------------- hedef (Drive)
def _yerel_mi(h):
    return re.match(r"^[A-Za-z]:[\\/]", h) is not None or ":" not in h


class HedefHatasi(RuntimeError):
    """Drive hatasi; mesaji deger / token icermez (loga ve UYARI dosyasina yazilabilir)."""


class Hedef:
    """Drive hedefi: yerel yol (G:/My Drive/... esitlenen klasor ya da test dizini) ya da rclone uzagi (gdrive:...).
    Yukleme: dosyalar -> geri okuma (ad listesi birebir) -> SON ADIM _TAMAM.txt -> TAMAM geri okuma. Yarida kalan yukleme TAMAM'siz kalir."""

    def __init__(self, kok):
        self.kok = str(kok).rstrip("/\\")
        self.yerel = _yerel_mi(self.kok)

    def _rc(self, arg):
        return subprocess.run(["rclone", *arg], capture_output=True, text=True)

    def durum(self, ad):
        """'yok' | 'tamam' | 'yarim' (klasor var, TAMAM isareti yok). Okunamazsa HedefHatasi (bos varsayilanla devam YOK)."""
        if self.yerel:
            k = Path(self.kok) / ad
            if not k.exists():
                return "yok"
            return "tamam" if (k / TAMAM_DOSYA).is_file() else "yarim"
        r = self._rc(["lsf", self.kok, "--dirs-only"])
        if r.returncode != 0:
            if "directory not found" in (r.stderr or "").lower():
                return "yok"
            raise HedefHatasi("Drive hedefi okunamadi")
        if f"{ad}/" not in r.stdout.splitlines():
            return "yok"
        r = self._rc(["lsf", f"{self.kok}/{ad}", "--files-only"])
        if r.returncode != 0:
            raise HedefHatasi("Drive receipt klasoru okunamadi")
        return "tamam" if TAMAM_DOSYA in r.stdout.splitlines() else "yarim"

    def var_mi(self, ad):
        """yalniz TAMAM isaretli klasor True. Isaretsiz (yarim) klasor HedefHatasi: atlanmaz, uzerine yazilmaz."""
        d = self.durum(ad)
        if d == "yarim":
            raise HedefHatasi("hedefte yarim yukleme var (TAMAM isareti yok): klasor elle kontrol edilip silinmeli")
        return d == "tamam"

    def _listele(self, ad):
        if self.yerel:
            h = Path(self.kok) / ad
            return sorted(str(p.relative_to(h)).replace("\\", "/") for p in h.rglob("*") if p.is_file())
        r = self._rc(["lsf", f"{self.kok}/{ad}", "-R", "--files-only"])
        if r.returncode != 0:
            raise HedefHatasi("Drive geri okuma FAIL")
        return sorted(s for s in r.stdout.splitlines() if s)

    def yukle(self, yerel_klasor, ad, simdi=None):
        """klasoru hedef/<ad>/ altina kopyalar, dosya adlarini geri okuyarak dogrular, SONRA TAMAM isaretini yazar ve onu da dogrular."""
        yerel_klasor = Path(yerel_klasor)
        if (yerel_klasor / TAMAM_DOSYA).exists():
            raise HedefHatasi("yerel klasorde TAMAM isareti olmamali")
        beklenen = sorted(str(p.relative_to(yerel_klasor)).replace("\\", "/") for p in yerel_klasor.rglob("*") if p.is_file())
        if self.yerel:
            shutil.copytree(yerel_klasor, Path(self.kok) / ad, dirs_exist_ok=False)
        elif self._rc(["copy", str(yerel_klasor), f"{self.kok}/{ad}"]).returncode != 0:
            raise HedefHatasi("Drive yuklemesi FAIL")
        if self._listele(ad) != beklenen:
            raise HedefHatasi("Drive geri okuma farkli")
        isaret = f"yukleme tamam {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(simdi or time.time()))}\n"
        self.dosya_yaz(f"{ad}/{TAMAM_DOSYA}", isaret)
        if self._listele(ad) != sorted(beklenen + [TAMAM_DOSYA]):
            raise HedefHatasi("TAMAM isareti geri okunamadi")
        return beklenen

    def dosya_yaz(self, goreli, metin):
        """tek metin dosyasi hedef/<goreli> (UYARI / TAMAM)."""
        if self.yerel:
            y = Path(self.kok) / goreli
            y.parent.mkdir(parents=True, exist_ok=True)
            y.write_text(metin, encoding="utf-8")
            return
        with tempfile.TemporaryDirectory() as td:
            t = Path(td) / Path(goreli).name
            t.write_text(metin, encoding="utf-8")
            if self._rc(["copyto", str(t), f"{self.kok}/{goreli}"]).returncode != 0:
                raise HedefHatasi("Drive dosya yazimi FAIL")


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


def hata_metni(receipt, hata, simdi):
    """receipt duzeyindeki hata (Drive / girdi): hata turu + (yalniz HedefHatasi / UretimHatasi icin) degersiz mesaj; musteri metni / token yok."""
    s = [f"ANY SIGN PAIR SIPARISI #{receipt}: HATA, URETIM / YUKLEME TAMAMLANMADI  ({time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(simdi))})",
         "", f"Hata turu: {type(hata).__name__}"]
    if isinstance(hata, (HedefHatasi, AU.UretimHatasi)):
        s.append(f"Ayrinti: {str(hata)[:200]}")
    s += ["", "Musteriye otomatik hicbir sey gitmedi. SIPARIS_DIJITAL/<receipt>/ klasoru varsa (TAMAM isareti yoksa yarimdir) elle",
          "kontrol edilir; silinip betik yeniden kosulur."]
    return "\n".join(s) + "\n"


# ---------------------------------------------------------------- akis
def receipt_isle(rc, ilanlar, hedef, simdi, uretici=None, tmp=None, kuru=False, sir_json=None):
    """-> 'ilan_disi' | 'atla' | 'hazir' | 'uyari' (kuru: 'kuru_hazir' | 'kuru_uyari')."""
    uretici = uretici or AU.uret
    o = ozetle(rc)
    r = str(o.get("receipt_id") or "")
    if not r.isdigit():
        raise ValueError("receipt_id gecersiz")
    kalemler = [k for k in o.get("kalemler") or [] if str(k.get("listing_id")) in ilanlar]
    if not kalemler:
        return "ilan_disi"
    if not kuru and hedef.var_mi(r):                   # yarim (TAMAM'siz) klasor HedefHatasi -> receipt HATA, atlanmaz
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
            izinli = []
            for i, k in enumerate(islenen, 1):
                alt = kok if len(islenen) == 1 else kok / f"kalem{i}_{k['urun']}_{k['cift']}"
                try:
                    dosyalar = [Path(d) for d in uretici(k["urun"], k["cift"], alt)]
                except Exception as e:   # noqa: BLE001  (uretim hatasi -> UYARI, kosu surer)
                    k["uyarilar"].append(f"uretim hatasi: {str(e)[:200]}")
                    sorunlar.append(k)
                    continue
                if any(not d.is_file() or d.resolve().parent != Path(alt).resolve() for d in dosyalar):
                    k["uyarilar"].append("uretim dosyasi cikti klasorunun disinda ya da yok")
                    sorunlar.append(k)
                    continue
                izinli += dosyalar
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
            if not sorunlar:
                AU.yalniz_bunlar(kok, izinli)               # yuklemeden once klasorde yalniz donen dosyalar (+ sonra NOT) kalir
        if sorunlar:
            for p in list(kok.iterdir()):                          # yarim / kurala aykiri uretim yuklenmez
                shutil.rmtree(p) if p.is_dir() else p.unlink()
            (kok / UYARI_DOSYA).write_text(uyari_metni(r, sorunlar, simdi), encoding="utf-8")
            if sir_json:
                sir_tara(kok, sir_json)
            hedef.yukle(kok, r, simdi)
            return "uyari"
        (kok / NOT_DOSYA).write_text(not_metni(r, islenen, simdi), encoding="utf-8")
        if sir_json:
            sir_tara(kok, sir_json)
        hedef.yukle(kok, r, simdi)
        return "hazir"


def isle(receiptler, ilanlar, hedef, simdi=None, uretici=None, tmp=None, kuru=False, sir_json=None):
    simdi = time.time() if simdi is None else simdi
    say = dict(okunan=len(receiptler), ilan_disi=0, atla=0, hazir=0, uyari=0, hata=0, kuru_hazir=0, kuru_uyari=0)
    for rc in receiptler:
        try:
            say[receipt_isle(rc, ilanlar, hedef, simdi, uretici=uretici, tmp=tmp, kuru=kuru, sir_json=sir_json)] += 1
        except Exception as e:   # noqa: BLE001  (Drive / girdi hatasi: bu receipt hata, digerleri surer)
            say["hata"] += 1
            r = str((rc or {}).get("receipt_id") or "") if isinstance(rc, dict) else ""
            print(f"HATA receipt {maskele(r)}: {type(e).__name__}", flush=True)       # yalniz tur + maskeli no; deger / token yok
            if kuru or not r.isdigit():
                continue
            try:                                                                  # mumkunse Serdar'a Drive'da UYARI
                metin = hata_metni(r, e, simdi)
                if sir_json:                                                      # #195 k5: UYARI dosyasi da sir taramasindan gecer
                    with tempfile.TemporaryDirectory() as td:
                        Path(td, UYARI_DOSYA).write_text(metin, encoding="utf-8")
                        sir_tara(td, sir_json)                                    # bulgu -> HedefHatasi (yazilmaz)
                hedef.dosya_yaz(f"{HATA_KLASOR}/{r}_{UYARI_DOSYA}", metin)
            except Exception as e2:   # noqa: BLE001
                print(f"HATA receipt {maskele(r)}: UYARI dosyasi da yazilamadi ({type(e2).__name__})", flush=True)
    return say


def json_receiptler(yollar):
    out = []
    for y in yollar:
        d = json.loads(Path(y).read_text(encoding="utf-8"))
        if isinstance(d, dict) and "results" in d:
            d = d["results"]
        out += d if isinstance(d, list) else [d]
    return out


def ilgili_ozetler(receiptler, ilanlar):
    """config'teki ilanlardan en az bir kalem iceren receipt'lerin musteri kimliksiz ozeti (siparis_kisisel.ozet)."""
    out = []
    for rc in receiptler:
        o = ozetle(rc)
        if any(str(k.get("listing_id")) in ilanlar for k in o.get("kalemler") or []):
            out.append(o)
    return out


def gerekli_ciftler(receiptler, ilanlar):
    """sembol onbellegi icin: normalizasyonu TAMAM olan kalemlerin cift anahtarlari (alfabetik, tekil)."""
    s = set()
    for rc in receiptler:
        for k in ozetle(rc).get("kalemler") or []:
            if str(k.get("listing_id")) in ilanlar:
                n = BN.normalize(kisisel_degerler(k))
                if n.ok:
                    s.add(n.cift)
    return sorted(s)


def etsy_receiptler(since_days, receipt_id=None):
    """SALT OKUMA (ortak Etsy istemcisi, kota kapisi). Tarama: GET /shops/{shop}/receipts (tara.oku, son since_days gun).
    Tek mod (receipt_id): GET /shops/{shop}/receipts/{id} (gun siniri yok, #195 O2); 404 ya da no uyusmazligi -> []."""
    sys.path.insert(0, str(KOK / "scripts" / "siparis_otomatik"))
    from tara import oku                                        # ayni salt okuma + kota kapisi (KOTA_SINIRI 10)
    from etsy_common import Etsy, TokenStore
    store = TokenStore(os.environ["TOKEN_FILE"], os.environ["ETSY_API_KEY"], os.environ["ETSY_SHARED_SECRET"])
    if store.needs_refresh():
        store.refresh()
    api = Etsy(store)
    try:
        if receipt_id:
            rc = api.get(f"/shops/{os.environ['ETSY_SHOP_ID']}/receipts/{receipt_id}", ok404=True)
            rcs = [rc] if isinstance(rc, dict) and str(rc.get("receipt_id")) == str(receipt_id) else []
        else:
            rcs = oku(api, os.environ["ETSY_SHOP_ID"], int(time.time() - since_days * 86400))
    finally:
        store.write()
    return rcs


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--receipt-json", nargs="+")
    g.add_argument("--etsy", action="store_true")
    ap.add_argument("--since-days", type=int, default=14)
    ap.add_argument("--hedef", default=os.environ.get("ANY_SIGN_HEDEF", VARSAYILAN_HEDEF))
    ap.add_argument("--config", default=str(CONFIG))
    ap.add_argument("--kuru", action="store_true")
    ap.add_argument("--receipt-id", help="--etsy ile: yalniz bu siparis (rakam)")
    ap.add_argument("--ozet-yaz", help="--etsy ile: yalniz oku, ilgili receipt ozetlerini JSON'a yaz (uretim / Drive yok)")
    ap.add_argument("--ciftler-yaz", help="gereken cift anahtarlarini (bosluklu tek satir) dosyaya yaz")
    ap.add_argument("--sir-json", help="yuklemeden once sir taramasi (sir_koru.py --sir-json)")
    a = ap.parse_args(argv)
    if a.receipt_id is not None and (not a.etsy or not re.fullmatch(r"[0-9]{1,12}", a.receipt_id)):
        print("DUR: --receipt-id yalniz --etsy ile ve yalniz rakam")
        return 2
    if a.ozet_yaz and not a.etsy:
        print("DUR: --ozet-yaz yalniz --etsy ile")
        return 2
    try:
        ilanlar = ilanlari_oku(a.config)
    except (OSError, ValueError) as e:
        print(f"DUR: config okunamadi: {e}")
        return 2
    if not ilanlar:
        print("ANY_SIGN_PAIR config bos (pilot sonrasi listing_id eklenecek): islenecek ilan yok")
        return 0
    rcs = json_receiptler(a.receipt_json) if a.receipt_json else etsy_receiptler(a.since_days, a.receipt_id)
    if a.receipt_id is not None:                       # #195 O2: tek modda bos sonuc sessiz basari degil (no basilmaz)
        if not rcs:
            print("::error title=ANY SIGN PAIR::tek mod: siparis Etsy'de bulunamadi (404 ya da no uyusmazligi); uretim yok", flush=True)
            return 1
        if not ilgili_ozetler(rcs, ilanlar):
            print("::error title=ANY SIGN PAIR::tek mod: siparis config'teki Any Sign Pair ilanlarindan kalem icermiyor; uretim yok",
                  flush=True)
            return 1
    if a.ciftler_yaz:
        c = gerekli_ciftler(rcs, ilanlar)
        Path(a.ciftler_yaz).write_text(" ".join(c) + "\n", encoding="utf-8")
        print(f"ANY_SIGN_PAIR gereken cift sayisi: {len(c)}", flush=True)
    if a.ozet_yaz:
        oz = ilgili_ozetler(rcs, ilanlar)
        Path(a.ozet_yaz).write_text(json.dumps(oz, ensure_ascii=False), encoding="utf-8")
        print("ANY_SIGN_PAIR", json.dumps(dict(okunan=len(rcs), ilgili=len(oz))), flush=True)
        return 0
    say = isle(rcs, ilanlar, Hedef(a.hedef), kuru=a.kuru, sir_json=a.sir_json)
    print("ANY_SIGN_PAIR", json.dumps(say), flush=True)
    return 1 if (say["uyari"] or say["hata"] or say["kuru_uyari"]) else 0


if __name__ == "__main__":
    sys.exit(main())
