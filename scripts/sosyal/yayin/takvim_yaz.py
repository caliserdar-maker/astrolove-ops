#!/usr/bin/env python3
"""PLAN78 -> SOSYAL_TAKVIM yazici (Merkez 16 Ara 2026; tekrar kosulabilir, varsayilan KURU).

Akis: plan78 --duzen 78 (ayni is icinde, depodaki koddan) PLAN CSV uretir (cikis 0 sart: KAPI PASS + HAZIRLIK TAMAM) ->
takvim (SOSYAL_TAKVIM_ID, sayfa TAKVIM) okunur -> kapilar:
  * takvimdeki en buyuk satir_no == --mevcut-en-buyuk (degilse DUR), plandaki hicbir satir_no takvimde yok,
  * dolu her satirin satir_no'su sayi, baslikta tekrar yok, plan CSV basligi == secim.SUTUNLAR, 546 satir,
    satir_no ardisik --ilk-no'dan, ONAY / ONAY_OZET / DURUM / sonuc_no bos, hucre <= 50000 karakter (Sheets siniri).
Yazim (yalniz --yaz): eksik baslik sutunlari (yalniz secim.OPSIYONEL: alt_metin, kapak) baslik satirinin SONUNA eklenir (mevcut
hucreye dokunulmaz); 546 satir mevcut son dolu satirin ALTINA yazilir; tek values:batchUpdate, valueInputOption RAW (Sheets
hicbir degeri yorumlamaz: '+'/'=' ile baslayan ve cok satirli metin, "2026-12-17 18:00" ve "3" metin olarak kalir). Yazmadan
hemen once takvim yeniden okunur, ilk okumayla ayni degilse DUR. Gerekirse sayfaya yalniz bos satir/sutun eklenir.
Geri okuma: tum sayfa yeniden okunur; baslik, eski satirlar (degismemis olmali) ve yazilan her hucre CSV ile BAYT BAYT
karsilastirilir; ayrica UNFORMATTED okumada yeni hucrelerin hepsi metin (sayi/tarih degil) ve takvim.Takvim.oku (calis.py'nin
okuyucusu) yeni satirlari CSV ile ayni okur. Tek fark = cikis 1.
Cikis: 0 tamam (kuru: kapilar PASS); 1 yazim/geri okuma FARK; 2 DUR (hicbir sey yazilmadi).
Kullanim: takvim_yaz.py --baslangic 2026-12-17 --ilk-no 3 --mevcut-en-buyuk 2 [--sona-al CANCER_LEO] --cikti-dir OUT [--yaz]"""
import argparse
import contextlib
import csv
import hashlib
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan78  # noqa: E402
import secim  # noqa: E402
import takvim  # noqa: E402
from ortak import Hata, Http, log  # noqa: E402

HUCRE_SINIR = 50000
BOS_OLMALI = ("ONAY", "ONAY_OZET", "DURUM", "sonuc_no")
PLAN_AD = "PLAN78_TAKVIM.csv"
RAPOR_AD = "TAKVIM_YAZ_RAPOR.txt"


class Dur(Exception):
    pass


def _dolu(r):
    return any(str(v).strip() for v in r)


def _pad(r, n):
    r = [("" if v is None else str(v)) for v in r]
    return r + [""] * (n - len(r))


def _kisa(v):
    v = str(v)
    return f"{len(v)} kr, sha256 {hashlib.sha256(v.encode()).hexdigest()[:12]}"


def plan_csv(x, yol):
    arg = ["--duzen", "78", "--baslangic", x.baslangic, "--cikti", yol, "--ilk-no", str(x.ilk_no),
           "--mevcut-en-buyuk", str(x.mevcut_en_buyuk)] + [a for c in x.sona_al for a in ("--sona-al", c)]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = plan78.main(arg)
    for s in out.getvalue().splitlines():
        log(f"  {s}")
    if rc != 0 or not os.path.exists(yol):
        raise Dur(f"plan78 cikis {rc} (0 degil: KAPI FAIL / EKSIK / DUR); takvime yazilmaz")
    with open(yol, "rb") as f:
        ham = f.read()
    rd = csv.reader(io.StringIO(ham.decode("utf-8"), newline=""))
    satir = list(rd)
    return satir[0], [dict(zip(satir[0], r)) for r in satir[1:]], hashlib.sha256(ham).hexdigest()


def plan_denetle(baslik, satirlar, ilk_no):
    h = []
    if baslik != secim.SUTUNLAR:
        h.append("plan CSV basligi secim.SUTUNLAR degil")
    if len(satirlar) != 546:
        h.append(f"plan satir sayisi {len(satirlar)} != 546")
    if [s.get("satir_no") for s in satirlar] != [str(ilk_no + i) for i in range(len(satirlar))]:
        h.append(f"plan satir_no ardisik degil ({ilk_no}..)")
    for s in satirlar:
        for c in BOS_OLMALI:
            if s.get(c):
                h.append(f"plan satir {s.get('satir_no')}: {c} bos degil")
        for c, v in s.items():
            if len(v or "") > HUCRE_SINIR:
                h.append(f"plan satir {s.get('satir_no')}: {c} {len(v)} karakter > {HUCRE_SINIR} (Sheets hucre siniri)")
    return h


def takvim_denetle(rows, plan_nolar, mevcut):
    """rows: sayfanin ham degerleri (0 = baslik). (hatalar, en_buyuk, eksik_sutunlar)."""
    h = []
    if not rows or not _dolu(rows[0]):
        return ["takvim bos (baslik yok)"], None, []
    bas = [str(c).strip() for c in rows[0]]
    dolu_bas = [c for c in bas if c]
    if len(dolu_bas) != len(set(dolu_bas)):
        h.append("takvim basliginda tekrar eden sutun adi")
    eksik_zor = [c for c in secim.SUTUNLAR if c not in bas and c not in secim.OPSIYONEL]
    if eksik_zor:
        h.append(f"takvimde zorunlu sutun yok: {', '.join(eksik_zor)}")
    eksik = [c for c in secim.SUTUNLAR if c not in bas and c in secim.OPSIYONEL]
    nolar = []
    if "satir_no" in bas:
        k = bas.index("satir_no")
        for i, r in enumerate(rows[1:], start=2):
            if not _dolu(r):
                continue
            v = str(r[k]).strip() if k < len(r) else ""
            if not v.isdigit():
                h.append(f"Sheet satir {i}: satir_no sayi degil ({v!r}); bilinmeyen satir varken yazilmaz")
                continue
            nolar.append(int(v))
    if len(nolar) != len(set(nolar)):
        h.append("takvimde tekrarlanan satir_no")
    en_buyuk = max(nolar) if nolar else 0
    if en_buyuk != mevcut:
        h.append(f"takvimdeki en buyuk satir_no {en_buyuk} != --mevcut-en-buyuk {mevcut}")
    ortak_ = sorted(set(nolar) & set(plan_nolar))
    if ortak_:
        h.append(f"plandaki satir_no takvimde zaten var: {ortak_[:10]}")
    return h, en_buyuk, eksik


def ham_oku(tk, bicim=None):
    p = {"valueRenderOption": bicim} if bicim else None
    j, _ = tk.http.iste("GET", f"{takvim.API}/{tk.id}/values/{tk.sayfa}", token=tk.token, params=p)
    return j.get("values", [])


def izgara(tk):
    j, _ = tk.http.iste("GET", f"{takvim.API}/{tk.id}", token=tk.token, params={"fields": "sheets.properties"})
    for s in j.get("sheets", []):
        p = s.get("properties", {})
        if p.get("title") == tk.sayfa:
            g = p.get("gridProperties", {})
            return p.get("sheetId"), int(g.get("rowCount", 0)), int(g.get("columnCount", 0))
    raise Dur(f"sayfa {tk.sayfa} bulunamadi")


def geri_oku_karsilastir(tk, eski, yeni_bas, bas_n, matris, ilk_satir, csv_satirlar):
    """Fark listesi (bos = BAYT BAYT ayni)."""
    f = []
    rows = ham_oku(tk)
    n = len(yeni_bas)
    if _pad(rows[0] if rows else [], n) != _pad(yeni_bas, n):
        f.append("baslik satiri beklenenden farkli")
    for i in range(1, len(eski)):   # eski satirlar degismemis olmali
        a = rows[i] if i < len(rows) else []
        m = max(len(a), len(eski[i]))
        if _pad(a, m) != _pad(eski[i], m):
            f.append(f"Sheet satir {i + 1}: ESKI satir degisti")
    son = ilk_satir + len(matris) - 1
    if len(rows) != son:
        f.append(f"sayfadaki son dolu satir {len(rows)} != beklenen {son}")
    for k, bek in enumerate(matris):
        r = ilk_satir - 1 + k
        a = rows[r] if r < len(rows) else []
        if len(a) > n:
            f.append(f"Sheet satir {r + 1}: baslik disinda dolu hucre")
        a = _pad(a, n)
        for c in range(n):
            if a[c] != bek[c]:
                f.append(f"Sheet satir {r + 1} sutun {yeni_bas[c]!r}: beklenen ({_kisa(bek[c])}) != okunan ({_kisa(a[c])})")
    ham = ham_oku(tk, "UNFORMATTED_VALUE")
    for k in range(len(matris)):
        r = ilk_satir - 1 + k
        for c, v in enumerate(ham[r] if r < len(ham) else []):
            if not isinstance(v, str):
                f.append(f"Sheet satir {r + 1} sutun {yeni_bas[c]!r}: metin degil ({type(v).__name__})")
    oku = {d["satir_no"]: d for d in tk.oku()}   # calis.py'nin okuyucusu
    for s in csv_satirlar:
        d = oku.get(s["satir_no"])
        if d is None:
            f.append(f"Takvim.oku: satir_no {s['satir_no']} yok")
            continue
        for c in secim.SUTUNLAR:
            if (d.get(c) or "") != (s.get(c) or ""):
                f.append(f"Takvim.oku satir_no {s['satir_no']} {c}: CSV ile ayni degil")
        if secim.zaman(d) is None:
            f.append(f"Takvim.oku satir_no {s['satir_no']}: tarih_saat_TR okunamadi")
    return f


def main(argv=None, http=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--baslangic", required=True)
    ap.add_argument("--ilk-no", type=int, required=True)
    ap.add_argument("--mevcut-en-buyuk", type=int, required=True)
    ap.add_argument("--sona-al", action="append", default=[])
    ap.add_argument("--cikti-dir", required=True)
    ap.add_argument("--yaz", action="store_true", help="verilmezse KURU: hicbir sey yazilmaz")
    x = ap.parse_args(argv)
    os.makedirs(x.cikti_dir, exist_ok=True)
    rapor = []

    def r(s):
        rapor.append(s)
        log(s)

    def bitir(kod):
        r(f"SONUC {'TAMAM' if kod == 0 else 'FARK' if kod == 1 else 'DUR'} (cikis {kod})")
        with open(os.path.join(x.cikti_dir, RAPOR_AD), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(rapor) + "\n")
        return kod

    r(f"TAKVIM_YAZ mod {'YAZ' if x.yaz else 'KURU (yazim yok)'} | baslangic {x.baslangic} | ilk_no {x.ilk_no} | "
      f"mevcut_en_buyuk {x.mevcut_en_buyuk} | sona_al {','.join(x.sona_al) or '-'}")
    try:
        bas_csv, satirlar, sha = plan_csv(x, os.path.join(x.cikti_dir, PLAN_AD))
        r(f"PLAN CSV {PLAN_AD} sha256 {sha} | satir {len(satirlar)} | "
          f"{satirlar[0]['tarih_saat_TR'] if satirlar else '-'} -> {satirlar[-1]['tarih_saat_TR'] if satirlar else '-'}")
        h = plan_denetle(bas_csv, satirlar, x.ilk_no)
        if h:
            raise Dur("; ".join(h[:10]))
        http = http or Http()
        tk = takvim.Takvim(http, takvim.google_token(http))
        eski = ham_oku(tk)
        h, en_buyuk, eksik = takvim_denetle(eski, [int(s["satir_no"]) for s in satirlar], x.mevcut_en_buyuk)
        dolu = sum(1 for row in eski[1:] if _dolu(row))
        r(f"TAKVIM okundu: sayfa {tk.sayfa} | son dolu Sheet satiri {len(eski)} | dolu veri satiri {dolu} | "
          f"en buyuk satir_no {en_buyuk}")
        if h:
            raise Dur("; ".join(h[:10]))
        tk.oku()   # calis.py okuyucusu da kabul etmeli (eksik zorunlu sutun / tekrar satir_no)
        bas_ham = [str(c) for c in eski[0]]
        yeni_bas = bas_ham + eksik
        sutun = [c.strip() for c in yeni_bas]
        n = len(yeni_bas)
        matris = [[(s.get(c) or "") if c in secim.SUTUNLAR else "" for c in sutun] for s in satirlar]
        ilk_satir, son_satir = len(eski) + 1, len(eski) + len(matris)
        son_harf = takvim._harf(n - 1)
        sid, satir_say, sutun_say = izgara(tk)
        r(f"BASLIGA EKLENECEK sutun: {', '.join(eksik) or '-'} ({takvim._harf(len(bas_ham))}1'den itibaren)")
        r(f"YAZILACAK: {len(matris)} satir, aralik {tk.sayfa}!A{ilk_satir}:{son_harf}{son_satir} "
          f"(satir_no {satirlar[0]['satir_no']}..{satirlar[-1]['satir_no']}); Sheet satir 1-{len(eski)} DEGISMEZ")
        r(f"IZGARA: {satir_say} satir x {sutun_say} sutun; gereken {son_satir} x {n}"
          + ("" if satir_say >= son_satir and sutun_say >= n else " -> yazimda bos satir/sutun eklenir"))
        uzun = max(len(v) for row in matris for v in row)
        r(f"EN UZUN HUCRE {uzun} karakter (sinir {HUCRE_SINIR}); valueInputOption RAW")
        if not x.yaz:
            r("KURU: kapilar PASS, hicbir sey yazilmadi")
            return bitir(0)
        if ham_oku(tk) != eski:
            raise Dur("takvim ilk okumadan sonra degisti; yazilmadi")
        ek = []
        if satir_say < son_satir:
            ek.append({"appendDimension": {"sheetId": sid, "dimension": "ROWS", "length": son_satir - satir_say}})
        if sutun_say < n:
            ek.append({"appendDimension": {"sheetId": sid, "dimension": "COLUMNS", "length": n - sutun_say}})
        if ek:
            http.iste("POST", f"{takvim.API}/{tk.id}:batchUpdate", token=tk.token, json_govde={"requests": ek})
            r(f"IZGARA genisletildi: {len(ek)} istek")
        veri = []
        if eksik:
            veri.append({"range": f"{tk.sayfa}!{takvim._harf(len(bas_ham))}1:{son_harf}1", "values": [eksik]})
        veri.append({"range": f"{tk.sayfa}!A{ilk_satir}:{son_harf}{son_satir}", "values": matris})
        yaz_hata = None
        try:
            j, _ = http.iste("POST", f"{takvim.API}/{tk.id}/values:batchUpdate", token=tk.token,
                             json_govde={"valueInputOption": "RAW", "data": veri})
            r(f"YAZILDI: totalUpdatedCells {j.get('totalUpdatedCells')}")
        except Hata as e:
            yaz_hata = e
            r(f"YAZIM HATASI ({'sonuc belirsiz' if e.belirsiz else 'yazilmadi'}): {e}; geri okuma yine yapilir")
        fark = geri_oku_karsilastir(tk, eski, yeni_bas, n, matris, ilk_satir, satirlar)
        r(f"GERI OKUMA: {len(matris)} satir x {n} sutun = {len(matris) * n} hucre, baslik + {len(eski) - 1} eski satir; "
          f"FARK {len(fark)}")
        for e in fark[:200]:
            r(f"FARK {e}")
        return bitir(1 if (fark or yaz_hata) else 0)
    except Dur as e:
        r(f"DUR: {e}")
        return bitir(2)
    except Hata as e:
        r(f"DUR (hata): {e}")
        return bitir(2)


if __name__ == "__main__":
    sys.exit(main())
