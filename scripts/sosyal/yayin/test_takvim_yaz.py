#!/usr/bin/env python3
"""plan78 --sona-al + takvim_yaz.py sahte testi. AG KAPALI (socket bastan engellenir); Google token ve Sheets sahte oturum.
Depodaki gercek metin seti / video ayariyla plan uretilir (yazim yok). Bilinen PASS: bayraksiz cikti degismez, sona alinan cift son
gunde, digerleri birer gun once ve sira korunur, kapilar PASS; kuru kosu yazmaz; yazim RAW, eksik baslik sonda, eski satirlar
degismez, geri okuma bayt bayt, Takvim.oku ayni okur. Bilinen FAIL: bilinmeyen/tekrarli cift, duzen 78 disi, en buyuk satir_no
farkli, satir_no cakismasi, sayi olmayan satir_no, hucre > 50000, yazimda bozulan hucre (cikis 1), RAW olmayan yazim,
yazim oncesi takvim degisti, ikinci kosu reddedilir."""
import contextlib
import csv
import io
import json
import os
import shutil
import socket
import sys
import tempfile
from collections import Counter
from datetime import date, timedelta
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
TMP = Path(tempfile.mkdtemp(prefix="takvim_yaz_test_"))
CONF = TMP / "rclone.conf"
CONF.write_text('[gdrive]\ntype = drive\nclient_id = cid\nclient_secret = GSECRET0123456789\ntoken = {"refresh_token": "GREFRESH0123456789"}\n')
os.environ.update(RCLONE_CONFIG=str(CONF), SOSYAL_TAKVIM_ID="SHEET1", GITHUB_ACTIONS="")
for k in ("RCLONE_CONFIG_GDRIVE_CLIENT_ID", "RCLONE_CONFIG_GDRIVE_CLIENT_SECRET", "SOSYAL_TAKVIM_SAYFA",
          "SOSYAL_ICERIK_AYAR", "SOSYAL_VIDEO_KAYNAK"):
    os.environ.pop(k, None)

import ortak  # noqa: E402
import plan78  # noqa: E402
import secim  # noqa: E402
import takvim_yaz  # noqa: E402

SONUC = []


def kontrol(ad, kosul):
    SONUC.append((ad, bool(kosul)))
    print(("PASS " if kosul else "FAIL ") + ad)


class Y:
    def __init__(self, kod=200, j=None):
        self.status_code, self._j, self.text = kod, j, json.dumps(j)

    def json(self):
        return self._j


ESKI_BASLIK = [c for c in secim.SUTUNLAR if c not in secim.OPSIYONEL]   # alt_metin, kapak yok (gercek takvim gibi)


def eski_satir(no, **k):
    d = {"satir_no": str(no), "tarih_saat_TR": "2026-12-10 18:00", "platform": "threads", "tur": "metin", "metin": "deneme",
         "yz_beyani": "hayir", "ONAY": "SERDAR_20261210", "DURUM": "TAMAM 2026-12-10T18:01", **k}
    return [d.get(c, "") for c in ESKI_BASLIK]


class Sheets:
    """Sahte Sheets: hucre izgarasi (metin). values GET sondaki bos hucre/satirlari kirpar (gercek API gibi)."""

    def __init__(self, satirlar=None, baslik=None, satir_say=1000, sutun_say=26):
        self.g = [list(baslik or ESKI_BASLIK)] + [list(r) for r in (satirlar if satirlar is not None else
                                                                   [eski_satir(1), eski_satir(2)])]
        self.satir_say, self.sutun_say = satir_say, sutun_say
        self.cagri = []
        self.boz = None           # (satir, sutun) yazimdan sonra bozulur
        self.ara_degisim = False  # ilk okumadan sonra takvime biri satir ekler
        self.sayi_yap = False     # satir_no'yu sayi olarak saklar (UNFORMATTED kapisi)
        self.oku_say = 0

    def _kirp(self):
        out = []
        for r in self.g:
            r = list(r)
            while r and r[-1] == "":
                r.pop()
            out.append(r)
        while out and not out[-1]:
            out.pop()
        return out

    @staticmethod
    def _a1(a1):
        col = "".join(ch for ch in a1 if ch.isalpha())
        row = int("".join(ch for ch in a1 if ch.isdigit()))
        ci = 0
        for ch in col:
            ci = ci * 26 + ord(ch) - 64
        return row - 1, ci - 1

    def request(self, m, url, params=None, data=None, json=None, files=None, headers=None, timeout=None):
        self.cagri.append((m, url, dict(params or {}), json))
        if url.startswith("https://oauth2.googleapis.com/token"):
            assert data["refresh_token"] == "GREFRESH0123456789"
            return Y(j={"access_token": "GACCESS_SAHTE_99"})
        assert url.startswith("https://sheets.googleapis.com/v4/spreadsheets/SHEET1"), url
        assert (headers or {}).get("Authorization") == "Bearer GACCESS_SAHTE_99"
        yol = url[len("https://sheets.googleapis.com/v4/spreadsheets/SHEET1"):]
        if m == "GET" and yol == "":
            return Y(j={"sheets": [{"properties": {"sheetId": 7, "title": "BASKA"}},
                                   {"properties": {"sheetId": 0, "title": "TAKVIM",
                                                   "gridProperties": {"rowCount": self.satir_say, "columnCount": self.sutun_say}}}]})
        if m == "GET" and yol == "/values/TAKVIM":
            self.oku_say += 1
            if self.ara_degisim and self.oku_say == 2:
                self.g.append(eski_satir(99))
            v = self._kirp()
            if (params or {}).get("valueRenderOption") == "UNFORMATTED_VALUE" and self.sayi_yap:
                v = [[int(x) if (j == 0 and i > 0 and str(x).isdigit()) else x for j, x in enumerate(r)] for i, r in enumerate(v)]
            return Y(j={"range": "TAKVIM!A1:Z", "values": v})
        if m == "POST" and yol == ":batchUpdate":
            for q in json["requests"]:
                a = q["appendDimension"]
                assert a["sheetId"] == 0
                if a["dimension"] == "ROWS":
                    self.satir_say += a["length"]
                else:
                    self.sutun_say += a["length"]
            return Y(j={"replies": [{}]})
        if m == "POST" and yol == "/values:batchUpdate":
            ham = json["valueInputOption"] == "RAW"
            n = 0
            for d in json["data"]:
                bas, son = d["range"].split("!")[1].split(":")
                r0, c0 = self._a1(bas)
                r1, c1 = self._a1(son)
                if r1 >= self.satir_say or c1 >= self.sutun_say:
                    return Y(400, {"error": {"message": "exceeds grid limits"}})
                assert len(d["values"]) == r1 - r0 + 1 and all(len(x) == c1 - c0 + 1 for x in d["values"])
                for i, row in enumerate(d["values"]):
                    while len(self.g) <= r0 + i:
                        self.g.append([])
                    rr = self.g[r0 + i]
                    for j, v in enumerate(row):
                        while len(rr) <= c0 + j:
                            rr.append("")
                        if not ham:   # USER_ENTERED benzeri: formul/sayi/tarih yorumlanir (RAW olmayan yazim bozar)
                            v = v.lstrip("=+'") if isinstance(v, str) else v
                            v = v.replace(" ", "T", 1) if isinstance(v, str) and v[:2] == "20" and len(v) == 16 else v
                        rr[c0 + j] = v
                        n += 1
            if self.boz:
                r, c = self.boz
                self.g[r][c] = self.g[r][c] + "x"
            return Y(j={"totalUpdatedCells": n})
        raise AssertionError(f"beklenmeyen istek {m} {url}")


def kos(otr, *arg):
    out = io.StringIO()
    d = TMP / f"out{len(SONUC)}"
    with contextlib.redirect_stdout(out):
        rc = takvim_yaz.main(["--baslangic", "2026-12-17", "--cikti-dir", str(d), *arg], http=ortak.Http(otr, uyku=lambda *_: None))
    return rc, out.getvalue(), d


TEMEL = ["--ilk-no", "3", "--mevcut-en-buyuk", "2", "--sona-al", "CANCER_LEO"]


def _plan_csv(*ek):
    yol = TMP / f"p{len(SONUC)}.csv"
    with contextlib.redirect_stdout(io.StringIO()) as o:
        rc = plan78.main(["--duzen", "78", "--baslangic", "2026-12-17", "--cikti", str(yol), "--ilk-no", "3",
                          "--mevcut-en-buyuk", "2", *ek])
    return rc, (yol.read_bytes() if yol.exists() else b""), o.getvalue()


def senaryo_sona_al():
    rc0, b0, _ = _plan_csv()
    rc1, b1, o1 = _plan_csv("--sona-al", "CANCER_LEO")
    kontrol("sona_al: bayraksiz ve bayrakli cikis 0, KAPI PASS", rc0 == 0 and rc1 == 0 and "KAPI PASS" in o1)
    # bayraksiz: plan() sona_al=() ile ayni (CSV bayt bayt); varsayilan cift sirasi sira() ile ayni
    D = plan78.plan(date(2026, 12, 17), 1, 3, duzen="78")
    S = plan78.plan(date(2026, 12, 17), 1, 3, duzen="78", sona_al=["CANCER_LEO"])
    f = io.StringIO(newline="")
    w = csv.DictWriter(f, fieldnames=secim.SUTUNLAR, extrasaction="ignore", lineterminator="\r\n")
    w.writeheader()
    w.writerows(D)
    kontrol("sona_al: bayraksiz CSV = plan(sona_al yok) bayt bayt", f.getvalue().encode() == b0)
    gun = lambda s: plan78.et_zaman(s).date()
    sira_d = [c for c, _ in sorted({(s["_cift"], gun(s)) for s in D}, key=lambda x: x[1])]
    sira_s = [c for c, _ in sorted({(s["_cift"], gun(s)) for s in S}, key=lambda x: x[1])]
    kontrol("sona_al: bayraksiz gun sirasi = sira() (CANCER_LEO ilk gun)", sira_d == plan78.sira() and sira_d[0] == "CANCER_LEO")
    kontrol("sona_al: CANCER_LEO son gunde (2027-03-04 ET), digerleri sirasini korur",
            sira_s == sira_d[1:] + ["CANCER_LEO"] and {gun(s) for s in S if s["_cift"] == "CANCER_LEO"} == {date(2027, 3, 4)})
    alan = [c for c in secim.SUTUNLAR if c not in ("satir_no", "tarih_saat_TR")]
    dk = {(s["_cift"], s["platform"], s["tur"]): s for s in D}
    ok_kay, ok_ayni = True, True
    for s in S:
        d = dk[(s["_cift"], s["platform"], s["tur"])]
        fark = 77 if s["_cift"] == "CANCER_LEO" else -1
        if plan78.et_zaman(s) != plan78.et_zaman(d) + timedelta(days=fark):
            ok_kay = False
        if any(s[c] != d[c] for c in alan):
            ok_ayni = False
    kontrol("sona_al: diger ciftler tam 1 gun once, ayni ET saati; CANCER_LEO +77 gun", ok_kay)
    kontrol("sona_al: tarih/satir_no disinda her alan ayni (metin, medya, link, kapak, alt_metin)", ok_ayni)
    kontrol("sona_al: 546 satir, satir_no 3..548 ardisik, ilk/son tarih ayni",
            len(S) == 546 and [s["satir_no"] for s in S] == [str(i) for i in range(3, 549)]
            and S[0]["tarih_saat_TR"] == D[0]["tarih_saat_TR"] and S[-1]["tarih_saat_TR"] == D[-1]["tarih_saat_TR"])
    h, e = plan78.kapilar(S, 1, "78")
    kontrol("sona_al: tum kapilar (kapi78, kapi78_set ...) PASS", h == [] and e == [])
    gc = Counter(gun(s) for s in S)
    kontrol("sona_al: 78 ardisik gun, gunde 7 satir", len(gc) == 78 and set(gc.values()) == {7})
    S2 = plan78.plan(date(2026, 12, 17), 1, 3, duzen="78", sona_al=["CANCER_LEO", "PISCES_VIRGO"])
    s2 = [c for c, _ in sorted({(s["_cift"], gun(s)) for s in S2}, key=lambda x: x[1])]
    kontrol("sona_al: iki cift verilis sirasiyla son iki gunde", s2[-2:] == ["CANCER_LEO", "PISCES_VIRGO"]
            and s2[:-2] == [c for c in sira_d if c not in ("CANCER_LEO", "PISCES_VIRGO")] and plan78.kapilar(S2, 1, "78") == ([], []))
    rc, b, _ = _plan_csv("--sona-al", "CANCER_LEO,PISCES_VIRGO")
    rc_, b_, _ = _plan_csv("--sona-al", "CANCER_LEO", "--sona-al", "PISCES_VIRGO")
    kontrol("sona_al: virgullu liste = tekrarli bayrak (bayt bayt)", rc == 0 and b == b_ and rc_ == 0)
    for ad, ek, desen in [("bilinmeyen cift", ["--sona-al", "CANCER_LEOX"], "bilinmeyen cift"),
                          ("kucuk harf", ["--sona-al", "cancer_leo"], "bilinmeyen cift"),
                          ("tekrar", ["--sona-al", "CANCER_LEO,CANCER_LEO"], "birden cok"),
                          ("bos", ["--sona-al", ","], "bos")]:
        rc, b, o = _plan_csv(*ek)
        kontrol(f"FAIL sona_al: {ad} -> DUR (2), dosya yok", rc == 2 and desen in o and b == b"")
    for duz in ("156", "eski"):
        yol = TMP / f"d{duz}.csv"
        with contextlib.redirect_stdout(io.StringIO()) as o:
            rc = plan78.main(["--duzen", duz, "--baslangic", "2026-12-14", "--cikti", str(yol), "--ilk-no", "3",
                              "--mevcut-en-buyuk", "2", "--sona-al", "CANCER_LEO"])
        kontrol(f"FAIL sona_al: --duzen {duz} ile DUR (2)", rc == 2 and "yalniz --duzen 78" in o.getvalue() and not yol.exists())
    try:
        plan78.plan(date(2026, 12, 14), 1, 3, duzen="156", sona_al=["CANCER_LEO"])
        kontrol("FAIL sona_al: plan() duzen 156 ValueError", False)
    except ValueError:
        kontrol("FAIL sona_al: plan() duzen 156 ValueError", True)


def _csv_satirlar(d):
    with open(d / takvim_yaz.PLAN_AD, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def senaryo_takvim_yaz():
    yaz_say = lambda o: sum(1 for c in o.cagri if c[0] == "POST" and "sheets" in c[1])
    s = Sheets()
    rc, out, d = kos(s, *TEMEL)
    kontrol("takvim_yaz kuru: cikis 0, yazim YOK (POST 0)", rc == 0 and yaz_say(s) == 0 and "KURU: kapilar PASS" in out)
    kontrol("takvim_yaz kuru: rapor 546 satir, en buyuk 2, eklenecek alt_metin+kapak, aralik A4:Q549",
            "satir 546" in out and "en buyuk satir_no 2" in out and "BASLIGA EKLENECEK sutun: alt_metin, kapak (P1" in out
            and "TAKVIM!A4:Q549" in out and (d / takvim_yaz.RAPOR_AD).exists() and (d / takvim_yaz.PLAN_AD).exists())
    kontrol("takvim_yaz: rapor/log'da sir yok", all(x not in out for x in ("GSECRET0123456789", "GREFRESH0123456789", "GACCESS_SAHTE_99")))

    s = Sheets()
    eski = [list(r) for r in s.g]
    rc, out, d = kos(s, *TEMEL, "--yaz")
    csvs = _csv_satirlar(d)
    post = [c for c in s.cagri if c[0] == "POST" and c[1].endswith("values:batchUpdate")]
    kontrol("takvim_yaz yaz: cikis 0, GERI OKUMA FARK 0", rc == 0 and "FARK 0" in out and "SONUC TAMAM" in out)
    kontrol("takvim_yaz yaz: tek values:batchUpdate, valueInputOption RAW", len(post) == 1 and post[0][3]["valueInputOption"] == "RAW")
    kontrol("takvim_yaz yaz: baslik eski hucreler aynen + sonda alt_metin, kapak", s.g[0] == ESKI_BASLIK + ["alt_metin", "kapak"])
    kontrol("takvim_yaz yaz: eski satir 1-2 aynen", s.g[1:3] == eski[1:3])
    yeni = s.g[3:]
    kontrol("takvim_yaz yaz: 546 satir eski satirlarin altinda, her hucre CSV ile ayni",
            len(yeni) == 546 and all(r == [c_.get(k, "") for k in ESKI_BASLIK + ["alt_metin", "kapak"]] for r, c_ in zip(yeni, csvs)))
    kontrol("takvim_yaz yaz: ONAY/ONAY_OZET/DURUM/sonuc_no bos, satir_no/tarih metin",
            all(r[ESKI_BASLIK.index(c)] == "" for r in yeni for c in takvim_yaz.BOS_OLMALI)
            and yeni[0][0] == "3" and yeni[0][1] == "2026-12-17 18:00" and all(isinstance(v, str) for r in yeni for v in r))
    import takvim
    tk = takvim.Takvim(ortak.Http(s), "GACCESS_SAHTE_99")
    oku = [x for x in tk.oku() if int(x["satir_no"]) >= 3]
    kontrol("takvim_yaz yaz: Takvim.oku (calis okuyucusu) 546 satiri CSV ile ayni okur, satir_no sirali",
            len(oku) == 546 and all(all((a.get(k) or "") == b[k] for k in secim.SUTUNLAR) for a, b in zip(oku, csvs))
            and all(secim.zaman(a) is not None for a in oku))
    ozel = [r for r in csvs if r["metin"].startswith(("+", "=")) or "\n" in r["metin"]]
    kontrol("takvim_yaz yaz: cok satirli metinler korunur", len([r for r in csvs if "\n" in r["metin"]]) > 300 and len(ozel) > 0)

    rc, out, _ = kos(s, *TEMEL, "--yaz")
    kontrol("FAIL takvim_yaz: ikinci kosu reddedilir (en buyuk 548 != 2), yazim yok",
            rc == 2 and "548 != --mevcut-en-buyuk 2" in out and yaz_say(s) == 1)

    s = Sheets()
    rc, out, _ = kos(s, "--ilk-no", "4", "--mevcut-en-buyuk", "3", "--sona-al", "CANCER_LEO", "--yaz")
    kontrol("FAIL takvim_yaz: en buyuk satir_no farkli -> DUR, POST yok", rc == 2 and "2 != --mevcut-en-buyuk 3" in out and yaz_say(s) == 0)
    s = Sheets(satirlar=[eski_satir(1), eski_satir("x")])
    rc, out, _ = kos(s, *TEMEL, "--yaz")
    kontrol("FAIL takvim_yaz: sayi olmayan satir_no -> DUR", rc == 2 and "sayi degil" in out and yaz_say(s) == 0)
    s = Sheets(satirlar=[eski_satir(1), eski_satir(2), eski_satir(2)])
    rc, out, _ = kos(s, *TEMEL, "--yaz")
    kontrol("FAIL takvim_yaz: tekrar satir_no -> DUR", rc == 2 and "tekrarlanan" in out and yaz_say(s) == 0)
    h, _, _ = takvim_yaz.takvim_denetle([ESKI_BASLIK, eski_satir(1), eski_satir(5)], [5, 6], 5)
    kontrol("FAIL takvim_yaz: plan satir_no takvimde var -> hata", any("zaten var" in e for e in h))
    h, _, _ = takvim_yaz.takvim_denetle([ESKI_BASLIK + ["metin"], eski_satir(1)], [3], 1)
    kontrol("FAIL takvim_yaz: baslikta tekrar sutun -> hata", any("tekrar eden" in e for e in h))
    bas = list(secim.SUTUNLAR)
    sat = [{c: "" for c in bas} for _ in range(546)]
    for i, x in enumerate(sat):
        x["satir_no"] = str(3 + i)
    kontrol("takvim_yaz: plan_denetle temiz ornek PASS", takvim_yaz.plan_denetle(bas, sat, 3) == [])
    sat[5]["metin"] = "a" * 50001
    sat[6]["DURUM"] = "TAMAM"
    h = takvim_yaz.plan_denetle(bas, sat, 3)
    kontrol("FAIL takvim_yaz: hucre > 50000 ve dolu DURUM plan kapisinda", any("50000" in e for e in h) and any("DURUM bos degil" in e for e in h))

    s = Sheets(satirlar=[eski_satir(1), eski_satir(2)])
    s.ara_degisim = True
    rc, out, _ = kos(s, *TEMEL, "--yaz")
    kontrol("FAIL takvim_yaz: yazim oncesi takvim degisti -> DUR, yazim yok", rc == 2 and "degisti" in out and yaz_say(s) == 0)

    s = Sheets()
    s.boz = (100, ESKI_BASLIK.index("metin"))
    rc, out, _ = kos(s, *TEMEL, "--yaz")
    kontrol("FAIL takvim_yaz: yazimda bozulan tek hucre -> cikis 1, FARK satir 101 metin",
            rc == 1 and "FARK 0" not in out and "Sheet satir 101 sutun 'metin'" in out and "SONUC FARK" in out)
    s = Sheets()
    s.sayi_yap = True
    rc, out, _ = kos(s, *TEMEL, "--yaz")
    kontrol("FAIL takvim_yaz: satir_no sayi olarak saklandi (UNFORMATTED) -> cikis 1", rc == 1 and "metin degil (int)" in out)

    s = Sheets(satir_say=100, sutun_say=15)
    rc, out, _ = kos(s, *TEMEL)
    kontrol("takvim_yaz kuru: izgara kucuk -> yalniz raporlanir, POST yok", rc == 0 and "bos satir/sutun eklenir" in out and yaz_say(s) == 0)
    rc, out, _ = kos(s, *TEMEL, "--yaz")
    ek = [c for c in s.cagri if c[0] == "POST" and c[1].endswith(":batchUpdate") and "values" not in c[1]]
    kontrol("takvim_yaz yaz: izgara genisletilir (satir 449, sutun 2) ve yazim TAMAM",
            rc == 0 and len(ek) == 1 and ek[0][3]["requests"] == [
                {"appendDimension": {"sheetId": 0, "dimension": "ROWS", "length": 449}},
                {"appendDimension": {"sheetId": 0, "dimension": "COLUMNS", "length": 2}}])

    s = Sheets(baslik=list(secim.SUTUNLAR), satirlar=[eski_satir(1) + ["", ""], eski_satir(2) + ["", ""]])
    rc, out, _ = kos(s, *TEMEL, "--yaz")
    post = [c for c in s.cagri if c[0] == "POST" and c[1].endswith("values:batchUpdate")]
    kontrol("takvim_yaz yaz: basliklar tamsa baslik yazilmaz (tek aralik)", rc == 0 and len(post[0][3]["data"]) == 1
            and s.g[0] == list(secim.SUTUNLAR))

    # mutasyon: RAW yerine USER_ENTERED yazan kod -> geri okuma FARK verir (test FAIL yakalar)
    kaynak = Path(takvim_yaz.__file__).read_text(encoding="utf-8")
    eski_k = '"valueInputOption": "RAW", "data": veri'
    kontrol("mutasyon takvim_yaz: RAW satiri kaynakta tek", kaynak.count(eski_k) == 1)
    import types
    mm = types.ModuleType("takvim_yaz_mut")
    mm.__file__ = takvim_yaz.__file__
    exec(compile(kaynak.replace(eski_k, '"valueInputOption": "USER_ENTERED", "data": veri'), takvim_yaz.__file__, "exec"), mm.__dict__)
    s = Sheets()
    with contextlib.redirect_stdout(io.StringIO()) as o:
        rc = mm.main(["--baslangic", "2026-12-17", "--cikti-dir", str(TMP / "mut"), *TEMEL, "--yaz"], http=ortak.Http(s))
    kontrol("mutasyon takvim_yaz: USER_ENTERED yazim -> cikis 1 (tarih hucresi FARK)", rc == 1 and "tarih_saat_TR" in o.getvalue())


def senaryo_yml():
    import yaml
    d = yaml.safe_load((KOK.parents[2] / ".github/workflows/sosyal-takvim-yaz.yml").read_text(encoding="utf-8"))
    g = d[True]["workflow_dispatch"]["inputs"]
    kontrol("yml takvim-yaz: yalniz workflow_dispatch, kuru varsayilan true", list(d[True]) == ["workflow_dispatch"] and g["kuru"]["default"] is True)
    adim = d["jobs"]["yaz"]["steps"]
    run = next(a["run"] for a in adim if a.get("name", "").startswith("Plan + takvim yaz"))
    kontrol("yml takvim-yaz: --yaz yalniz KURU=false", "false) args+=(--yaz)" in run and run.count("--yaz") == 1)
    kontrol("yml takvim-yaz: sir girdi degil, izin contents: read", d["permissions"] == {"contents": "read"}
            and not any(k.upper().startswith(("OAUTH", "TOKEN", "SECRET", "KOD")) for k in g))
    kontrol("yml takvim-yaz: artifact + Drive OFIS/SOSYAL_YAYIN_20261216", any("upload-artifact" in str(a.get("uses")) for a in adim)
            and any("gdrive:ASTROLOVE/OFIS/SOSYAL_YAYIN_20261216/" in str(a.get("run")) for a in adim))


if __name__ == "__main__":
    try:
        for f in (senaryo_sona_al, senaryo_takvim_yaz, senaryo_yml):
            try:
                f()
            except Exception as e:
                import traceback
                traceback.print_exc()
                kontrol(f"{f.__name__} istisna {type(e).__name__}: {e}", False)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    bad = [a for a, ok in SONUC if not ok]
    print(f"\n{len(SONUC) - len(bad)}/{len(SONUC)} PASS")
    sys.exit(1 if bad else 0)
