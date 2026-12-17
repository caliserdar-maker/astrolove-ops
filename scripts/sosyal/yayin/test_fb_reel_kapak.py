#!/usr/bin/env python3
"""fb_reel_kapak sahte testi. AG KAPALI (socket engelli); Drive ve kimlik fonksiyonlari taklit, HTTP sahte oturum.
Bilinen PASS: kuru yazim yok + plan; pilot tek reel; hepsi tum eslesenler, lacivert bayt gider.
Bilinen FAIL: test reel / cifti olmayan reel atlanir; pilot plan disi -> 2; kapak 1080x1920 degil -> HATA, cikis 1;
thumbnails 400 -> HATA, digerleri surer; ayar yok -> yazim yok; birden cok farkli cift -> belirsiz atlanir; yayinda olmayan
(published False / status hazir degil) atlanir; ayni id bir kez; Graph 613 -> DUR, kalanlar yapilmaz; onceki AYNI kapakla TAMAM atlanir (kapak
degistiyse yeniden), onceki sonuc bozuksa yazim yok. Mutasyon: test filtresi / yayin filtresi / finditer kalkinca test FAIL."""
import hashlib
import json
import os
import socket
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok
KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
TMP = Path(tempfile.mkdtemp(prefix="fbkapak_test_"))
VAYAR = TMP / "v.json"
os.environ["SOSYAL_VIDEO_KAYNAK"] = str(VAYAR)
AYAR = {"klasor": "SOSYAL", "ad_kalibi": "{a}-and-{b}.mp4", "kapak_klasor": "SOSYAL/KAPAK", "kapak_kalibi": "{a}-and-{b}-kapak.jpg",
        "onay": "SERDAR_20261126", "platform_kapak_klasor": "LAC/916", "platform_kapak_kalibi": "{a}-and-{b}-k-916.jpg",
        "platform_kapak_manifest": str(TMP / "man.json")}
VAYAR.write_text(json.dumps(AYAR))

import ortak  # noqa: E402
import fb_reel_kapak as R  # noqa: E402


def jpeg(w, h, ek=b""):
    sof = b"\xff\xc0" + (17).to_bytes(2, "big") + b"\x08" + h.to_bytes(2, "big") + w.to_bytes(2, "big") + b"\x03" + b"\x01\x11\x00\x02\x11\x00\x03\x11\x00"
    return b"\xff\xd8" + b"\xff\xe0" + (4 + len(ek)).to_bytes(2, "big") + b"JF" + ek + sof + b"\xff\xd9"


DRIVE, YAZILAN, ONCEKI = {}, {}, {}
R.drive_oku = lambda yol: ONCEKI[yol] if yol in ONCEKI else (_ for _ in ()).throw(ortak.Hata("not found"))


def _rclone(*a, **k):
    assert a[0] == "lsf" and a[1] == f"{ortak.RCLONE_REMOTE}:{R.DRIVE_KLASOR}", a
    return "".join(y.rsplit("/", 1)[-1] + "\n" for y in ONCEKI) + "PLAN.json\n"


R.rclone = _rclone
R.drive_indir = lambda yol, hedef, timeout=None: Path(hedef).write_bytes(DRIVE[yol]) if yol in DRIVE else (_ for _ in ()).throw(ortak.Hata("not found"))
R.drive_yaz = lambda yol, metin: YAZILAN.__setitem__(yol, metin)
R.kimlik.oku = lambda p: {"token": "FBTOKEN_SAHTE_0123456789", "page_id": "9001"}


class Y:
    def __init__(self, kod=200, j=None):
        self.status_code, self._j, self.text = kod, j if j is not None else {}, ""

    def json(self):
        return self._j


YAYIN = {"published": True, "status": {"video_status": "ready", "publishing_phase": {"status": "complete", "publish_status": "published"}}}
UZUN = "Scorpio and Taurus, as one? Watch two signs become one gold symbol. " + "x" * 200
REELS = [
    {"id": "11", "description": UZUN, "created_time": "2026-12-01", **YAYIN},
    {"id": "12", "description": "Leo & Cancer love art. Cancer and Leo forever.", "created_time": "2026-12-02", **YAYIN},
    {"id": "13", "description": "Cancer and Libra love story. Draft test by AstroLoveArt.", "created_time": "2026-11-25", **YAYIN},
    {"id": "14", "description": "Gold symbol art", "created_time": "2026-12-03", **YAYIN},
]
EK_REELS = [
    {"id": "12", "description": "Leo & Cancer love art. Cancer and Leo forever.", "created_time": "2026-12-02", **YAYIN},  # tekrar
    {"id": "15", "description": "Aries and Leo, as one? Also Virgo & Pisces.", "created_time": "2026-12-04", **YAYIN},
    {"id": "16", "description": "Cancer and Leo draft", "created_time": "2026-12-05", "published": False},
    {"id": "17", "description": "Cancer and Leo hidden", "created_time": "2026-12-06", "published": True,
     "status": {"video_status": "processing"}},
    {"id": "18", "description": "Cancer and Leo unpublished", "created_time": "2026-12-07", "published": True,
     "status": {"video_status": "ready", "publishing_phase": {"publish_status": "not_published"}}},
    {"id": "19", "description": "Cancer and Leo no field", "created_time": "2026-12-08"},
]


class Oturum:
    def __init__(self, hata_id=None, kod=None, ek=False):
        self.cagri, self.hata_id, self.kod, self.ek = [], hata_id, kod, ek

    def request(self, m, url, params=None, data=None, json=None, files=None, headers=None, timeout=None):
        assert "token" not in (params or {}) and (headers or {}).get("Authorization") == "Bearer FBTOKEN_SAHTE_0123456789"
        bayt = files["source"].read() if files else None
        self.cagri.append((m, url, dict(params or {}), data, bayt))
        if url.endswith("/me"):
            return Y(j={"id": "9001", "name": "AstroLoveArt"})
        if url.endswith("/9001/video_reels") and m == "GET":
            assert "published" in params["fields"] and "status" in params["fields"]
            if params.get("after") == "C2":
                return Y(j={"data": REELS[2:] + (EK_REELS if self.ek else []), "paging": {"cursors": {"after": "C3"}}})
            return Y(j={"data": REELS[:2], "paging": {"cursors": {"after": "C2"}, "next": "https://x"}})
        if url.endswith("/thumbnails") and m == "POST":
            assert data == {"is_preferred": "true"} and bayt
            if self.hata_id and f"/{self.hata_id}/" in url:
                e = {"message": "thumb blocked"}
                if self.kod:
                    e["code"] = self.kod
                return Y(400, {"error": e})
            return Y(j={"success": True})
        raise AssertionError(f"beklenmeyen istek {m} {url}")


SONUC = []


def kontrol(ad, k):
    SONUC.append((ad, bool(k)))
    print(("PASS " if k else "FAIL ") + ad)


UYKU = []


def kos(otr, *arg):
    UYKU.clear()
    return R.main(list(arg), http=ortak.Http(otr, uyku=lambda *_: None), uyku=lambda s: UYKU.append(s))


def thumbs(otr):
    return [(u.split("/")[-2], b) for m, u, p, d, b in otr.cagri if u.endswith("/thumbnails")]


LAC_ST = jpeg(1080, 1920, b"ST")
LAC_CL = jpeg(1080, 1920, b"CL")


MAN = {"scorpio-and-taurus-k-916.jpg": hashlib.sha256(LAC_ST).hexdigest(), "cancer-and-leo-k-916.jpg": hashlib.sha256(LAC_CL).hexdigest()}
(TMP / "man.json").write_text(json.dumps(MAN))


def sifirla(st=LAC_ST, cl=LAC_CL):
    DRIVE.clear()
    YAZILAN.clear()
    ONCEKI.clear()
    DRIVE["LAC/916/scorpio-and-taurus-k-916.jpg"] = st
    DRIVE["LAC/916/cancer-and-leo-k-916.jpg"] = cl


def main():
    sifirla()
    otr = Oturum()
    rc = kos(otr, "kuru")
    plan = json.loads(YAZILAN.get(f"{R.DRIVE_KLASOR}/PLAN.json", "{}"))
    kontrol("kuru: yazim yok, iki sayfa okundu, plan Drive'a", rc == 0 and not thumbs(otr) and
            sum(1 for c in otr.cagri if c[1].endswith("/video_reels")) == 2)
    kontrol("kuru: eslesen 11 SCORPIO_TAURUS, 12 CANCER_LEO (alfabetik)", [(x["id"], x["cift"]) for x in plan.get("eslesen", [])]
            == [("11", "SCORPIO_TAURUS"), ("12", "CANCER_LEO")])
    kontrol("FAIL kuru: test reel (13) ve cifti olmayan reel (14) atlanir", sorted((x["id"], x["neden"]) for x in plan.get("atlanan", []))
            == [("13", "test reel"), ("14", "aciklamada cift yok")])
    e11 = (plan.get("eslesen") or [{}])[0]
    kontrol("kuru: plan kaydinda aciklama[:160] ve kapak_hazir", e11.get("aciklama") == UZUN[:160] and len(e11["aciklama"]) == 160
            and [x["kapak_hazir"] for x in plan["eslesen"]] == [True, True])
    sifirla()
    otr = Oturum(ek=True)
    rc = kos(otr, "kuru")
    plan = json.loads(YAZILAN.get(f"{R.DRIVE_KLASOR}/PLAN.json", "{}"))
    at = {x["id"]: x["neden"] for x in plan.get("atlanan", [])}
    kontrol("FAIL kuru: iki farkli cift (15) belirsiz atlanir, tahmin yok", at.get("15") == "belirsiz: ARIES_LEO,PISCES_VIRGO"
            and "15" not in [x["id"] for x in plan["eslesen"]])
    kontrol("kuru: ayni ciftin tekrari (12) belirsiz degil, eslesir; ayni id (12) bir kez",
            [x["id"] for x in plan["eslesen"]] == ["11", "12"] and sum(1 for x in plan["eslesen"] + plan["atlanan"] if x["id"] == "12") == 1)
    kontrol("FAIL kuru: yayinda olmayan reel'ler (16 taslak, 17 isleniyor, 18 yayinlanmamis, 19 alan yok) atlanir",
            all(at.get(i, "").startswith("yayinda degil") for i in ("16", "17", "18", "19")))
    sifirla()
    otr = Oturum()
    rc = kos(otr, "pilot", "--video", "12")
    kontrol("pilot: yalniz 12'ye CANCER_LEO lacivert bayt", rc == 0 and thumbs(otr) == [("12", LAC_CL)])
    sifirla()
    otr = Oturum()
    kontrol("FAIL pilot: plan disi reel (13 test) -> 2, yazim yok", kos(otr, "pilot", "--video", "13") == 2 and not thumbs(otr))
    kontrol("FAIL pilot: --video yok -> 2", kos(Oturum(), "pilot") == 2)
    sifirla()
    otr = Oturum()
    rc = kos(otr, "hepsi")
    s = json.loads(YAZILAN.get(f"{R.DRIVE_KLASOR}/SONUC_hepsi.json", "{}"))
    kontrol("hepsi: 11 ve 12'ye dogru cift baytlari, test reel'e dokunulmaz", rc == 0 and sorted(thumbs(otr)) == [("11", LAC_ST), ("12", LAC_CL)]
            and [x["sonuc"] for x in s["sonuc"]] == ["TAMAM", "TAMAM"])
    kontrol("hepsi: iki yazim arasinda bir bekleme (1-2 sn)", UYKU == [R.YAZIM_ARASI] and 1 <= R.YAZIM_ARASI <= 2)
    sifirla()
    ONCEKI[f"{R.DRIVE_KLASOR}/SONUC_pilot.json"] = json.dumps({"sonuc": [{"id": "12", "sonuc": "TAMAM"}, {"id": "11", "sonuc": "TAMAM"}]})
    otr = Oturum()
    kontrol("FAIL hepsi: onceki TAMAM ama kayitta kapak_sha yok (eski kapak) -> ikisi de yeniden yazilir", kos(otr, "hepsi") == 0
            and sorted(thumbs(otr)) == [("11", LAC_ST), ("12", LAC_CL)])
    sifirla()
    ONCEKI[f"{R.DRIVE_KLASOR}/SONUC_pilot.json"] = json.dumps({"sonuc": [{"id": "12", "sonuc": "TAMAM", "kapak_sha": MAN["cancer-and-leo-k-916.jpg"]},
                                                                       {"id": "11", "sonuc": "TAMAM", "kapak_sha": "0" * 64}]})
    otr = Oturum()
    rc = kos(otr, "hepsi")
    s = json.loads(YAZILAN.get(f"{R.DRIVE_KLASOR}/SONUC_hepsi.json", "{}"))
    kontrol("hepsi: ayni kapakla TAMAM olan 12 atlanir (ONCEKI_TAMAM); 11 farkli kapakla TAMAM -> yeniden yazilir",
            rc == 0 and thumbs(otr) == [("11", LAC_ST)]
            and sorted((x["id"], x["sonuc"]) for x in s["sonuc"]) == [("11", "TAMAM"), ("12", "ONCEKI_TAMAM")]
            and all(x.get("kapak_sha") == MAN[n] for x, n in zip(sorted(s["sonuc"], key=lambda y: y["id"]),
                                                                ("scorpio-and-taurus-k-916.jpg", "cancer-and-leo-k-916.jpg"))))
    ONCEKI.clear()
    ONCEKI[f"{R.DRIVE_KLASOR}/SONUC_hepsi.json"] = json.dumps(s)
    otr = Oturum()
    kontrol("hepsi: ikinci kosu (SONUC_hepsi'de TAMAM + ONCEKI_TAMAM) hicbir reel'e yazmaz", kos(otr, "hepsi") == 0 and not thumbs(otr))
    sifirla()
    ONCEKI[f"{R.DRIVE_KLASOR}/SONUC_hepsi.json"] = "{bozuk"
    otr = Oturum()
    kontrol("FAIL hepsi: onceki sonuc bozuk -> DUR, hicbir yazim yok, cikis 1", kos(otr, "hepsi") == 1 and not thumbs(otr))
    sifirla()
    otr = Oturum(hata_id="11", kod=80001)
    kontrol("FAIL hepsi: Graph 80001 -> DUR, 12 denenmez", kos(otr, "hepsi") == 1 and len(thumbs(otr)) == 1)
    sifirla()
    otr = Oturum(hata_id="11", kod=613)
    rc = kos(otr, "hepsi")
    s = json.loads(YAZILAN.get(f"{R.DRIVE_KLASOR}/SONUC_hepsi.json", "{}"))
    kontrol("FAIL hepsi: Graph 613 -> DUR, 12 denenmez (YAPILMADI), cikis 1", rc == 1 and len(thumbs(otr)) == 1
            and [x["sonuc"][:9] for x in s["sonuc"]] == ["HATA POST", "YAPILMADI"] and s["dur"] == "Graph kodu 613")
    sifirla(st=jpeg(1080, 1350, b"ST"))
    otr = Oturum()
    rc = kos(otr, "hepsi")
    kontrol("FAIL hepsi: kapak 1080x1920 degil -> o reel HATA (gonderilmez), digeri TAMAM, cikis 1", rc == 1 and thumbs(otr) == [("12", LAC_CL)])
    sifirla(st=jpeg(1080, 1920, b"BASKA"))
    otr = Oturum()
    rc = kos(otr, "hepsi")
    kontrol("FAIL hepsi: Drive'daki kapak manifest sha'siyla ayni degil -> o reel'e yazim yok, cikis 1", rc == 1 and thumbs(otr) == [("12", LAC_CL)])
    (TMP / "man.json").write_text(json.dumps({"cancer-and-leo-k-916.jpg": MAN["cancer-and-leo-k-916.jpg"]}))
    sifirla()
    otr = Oturum()
    rc = kos(otr, "hepsi")
    kontrol("FAIL hepsi: manifestte olmayan cift -> yazim yok, digeri TAMAM, cikis 1", rc == 1 and thumbs(otr) == [("12", LAC_CL)])
    (TMP / "man.json").write_text(json.dumps(MAN))
    sifirla()
    otr = Oturum(hata_id="11")
    rc = kos(otr, "hepsi")
    s = json.loads(YAZILAN[f"{R.DRIVE_KLASOR}/SONUC_hepsi.json"])
    kontrol("FAIL hepsi: thumbnails 400 -> HATA kaydi, digeri surer, cikis 1", rc == 1 and s["sonuc"][0]["sonuc"].startswith("HATA")
            and s["sonuc"][1]["sonuc"] == "TAMAM")
    sifirla()
    del DRIVE["LAC/916/scorpio-and-taurus-k-916.jpg"]
    otr = Oturum()
    kontrol("FAIL hepsi: lacivert dosya Drive'da yok -> HATA, cikis 1", kos(otr, "hepsi") == 1 and thumbs(otr) == [("12", LAC_CL)])
    VAYAR.write_text(json.dumps({k: v for k, v in AYAR.items() if not k.startswith("platform_")}))
    sifirla()
    otr = Oturum()
    kontrol("FAIL hepsi: platform_kapak ayari yok -> hicbir reel'e yazim yok, cikis 1", kos(otr, "hepsi") == 1 and not thumbs(otr))
    VAYAR.write_text(json.dumps(AYAR))
    kontrol("cift_bul: '&', ayni burc, kucuk harf degil", R.cift_bul("Leo & Leo") == "LEO_LEO" and R.cift_bul("leo and leo") is None
            and R.cift_bul("Aquarius and Aries") == "AQUARIUS_ARIES")
    kontrol("FAIL cift_bul: iki farkli cift -> BELIRSIZ; ters sirali ayni cift -> tek", R.cift_bul("Aries and Leo, Leo & Virgo") == R.BELIRSIZ
            and R.cift_bul("Leo and Aries. Aries & Leo") == "ARIES_LEO")
    kontrol("FAIL cift_bul: ust uste binen 'Aries and Leo & Virgo' -> BELIRSIZ (lookahead)", R.cift_bul("Aries and Leo & Virgo") == R.BELIRSIZ
            and R.ciftler("Aries and Leo & Virgo") == ["ARIES_LEO", "LEO_VIRGO"])
    kontrol("DUR_KODLARI: 4, 17, 32, 613, 80001, 368, 190", R.DUR_KODLARI == {4, 17, 32, 613, 80001, 368, 190})
    sifirla()
    ONCEKI[f"{R.DRIVE_KLASOR}/SONUC_pilot.json"] = json.dumps({"sonuc": [{"id": "11", "sonuc": "TAMAM", "kapak_sha": MAN["scorpio-and-taurus-k-916.jpg"]}]})
    kos(Oturum(), "pilot", "--video", "12")
    s = json.loads(YAZILAN.get(f"{R.DRIVE_KLASOR}/SONUC_pilot.json", "{}"))
    kontrol("pilot: onceki pilot kaydi (11) korunur, yeni (12) eklenir, zaman damgasi var",
            sorted(x["id"] for x in s.get("sonuc", [])) == ["11", "12"] and s.get("zaman", "").endswith("Z"))
    sifirla()
    eski_yaz = R.drive_yaz
    R.drive_yaz = lambda yol, metin: (_ for _ in ()).throw(ortak.Hata("rclone rcat: 503"))
    try:
        otr = Oturum()
        try:
            rc = kos(otr, "hepsi")
            disari = False
        except Exception:
            rc, disari = None, True
    finally:
        R.drive_yaz = eski_yaz
    kontrol("FAIL hepsi (inceleme 2): Drive yazilamaz -> ilk TAMAM'dan sonra DUR, 12 denenmez, istisna yok, cikis 1",
            not disari and rc == 1 and thumbs(otr) == [("11", LAC_ST)])
    eski_rc = R.rclone
    try:
        R.rclone = lambda *a, **k: (_ for _ in ()).throw(ortak.Hata("rclone lsf: error listing: directory not found"))
        sifirla()
        otr = Oturum()
        kontrol("hepsi: Drive klasoru yoksa (ilk kosu) onceki sonuc bos, iki yazim", kos(otr, "hepsi") == 0 and len(thumbs(otr)) == 2)
    finally:
        R.rclone = eski_rc
    # mutasyon: test filtresi kalkinca test reel eslesir
    eski = R.plan_kur
    src = Path(R.__file__).read_text().replace('re.search(r"(?i)\\btest\\b", d)', "False")
    ns = {}
    try:
        ns.update({"__name__": "mut", "__file__": R.__file__})
        exec(compile(src, "mut", "exec"), ns)
        p = ns["plan_kur"](REELS)
        kontrol("mutasyon: test filtresi kalkinca 13 eslesir (yukaridaki atlama kontrolu FAIL verirdi)", any(x["id"] == "13" for x in p["eslesen"]))
    finally:
        R.plan_kur = eski
    kaynak = Path(R.__file__).read_text()
    for ad, eski_m, yeni_m, olc in [
        ("yayin filtresi kalkinca 16 eslesir", "engel = yayin_engeli(r)", "engel = ''",
         lambda n: any(x["id"] == "16" for x in n["plan_kur"](REELS + EK_REELS)["eslesen"])),
        ("finditer yerine ilk eslesme: 15 belirsiz olmaz", "for m in BURC_RX.finditer(metin or \"\"):",
         "for m in [x for x in [BURC_RX.search(metin or \"\")] if x]:",
         lambda n: n["cift_bul"]("Aries and Leo, Leo & Virgo") != n["BELIRSIZ"]),
    ]:
        assert kaynak.count(eski_m) == 1, ad
        n = {"__name__": "mut", "__file__": R.__file__}
        exec(compile(kaynak.replace(eski_m, yeni_m), "mut", "exec"), n)
        kontrol(f"mutasyon: {ad} (yukaridaki kontrol FAIL verirdi)", olc(n))
    bad = [a for a, ok in SONUC if not ok]
    print(f"\n{len(SONUC) - len(bad)}/{len(SONUC)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
