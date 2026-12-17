#!/usr/bin/env python3
"""fb_reel_kapak sahte testi. AG KAPALI (socket engelli); Drive ve kimlik fonksiyonlari taklit, HTTP sahte oturum.
Bilinen PASS: kuru yazim yok + plan; pilot tek reel; hepsi tum eslesenler, lacivert bayt gider.
Bilinen FAIL: test reel / cifti olmayan reel atlanir; pilot plan disi -> 2; kapak 1080x1920 degil -> HATA, cikis 1;
thumbnails 400 -> HATA, digerleri surer; ayar yok -> yazim yok. Mutasyon: test filtresi kalkinca test FAIL."""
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


DRIVE, YAZILAN = {}, {}
R.drive_indir = lambda yol, hedef, timeout=None: Path(hedef).write_bytes(DRIVE[yol]) if yol in DRIVE else (_ for _ in ()).throw(ortak.Hata("not found"))
R.drive_yaz = lambda yol, metin: YAZILAN.__setitem__(yol, metin)
R.kimlik.oku = lambda p: {"token": "FBTOKEN_SAHTE_0123456789", "page_id": "9001"}


class Y:
    def __init__(self, kod=200, j=None):
        self.status_code, self._j, self.text = kod, j if j is not None else {}, ""

    def json(self):
        return self._j


REELS = [
    {"id": "11", "description": "Scorpio and Taurus, as one? Watch two signs...", "created_time": "2026-12-01"},
    {"id": "12", "description": "Leo & Cancer love art", "created_time": "2026-12-02"},
    {"id": "13", "description": "Cancer and Libra love story. Draft test by AstroLoveArt.", "created_time": "2026-11-25"},
    {"id": "14", "description": "Gold symbol art", "created_time": "2026-12-03"},
]


class Oturum:
    def __init__(self, hata_id=None):
        self.cagri, self.hata_id = [], hata_id

    def request(self, m, url, params=None, data=None, json=None, files=None, headers=None, timeout=None):
        assert "token" not in (params or {}) and (headers or {}).get("Authorization") == "Bearer FBTOKEN_SAHTE_0123456789"
        bayt = files["source"].read() if files else None
        self.cagri.append((m, url, dict(params or {}), data, bayt))
        if url.endswith("/me"):
            return Y(j={"id": "9001", "name": "AstroLoveArt"})
        if url.endswith("/9001/video_reels") and m == "GET":
            if params.get("after") == "C2":
                return Y(j={"data": REELS[2:], "paging": {"cursors": {"after": "C3"}}})
            return Y(j={"data": REELS[:2], "paging": {"cursors": {"after": "C2"}, "next": "https://x"}})
        if url.endswith("/thumbnails") and m == "POST":
            assert data == {"is_preferred": "true"} and bayt
            if self.hata_id and f"/{self.hata_id}/" in url:
                return Y(400, {"error": {"message": "thumb blocked"}})
            return Y(j={"success": True})
        raise AssertionError(f"beklenmeyen istek {m} {url}")


SONUC = []


def kontrol(ad, k):
    SONUC.append((ad, bool(k)))
    print(("PASS " if k else "FAIL ") + ad)


def kos(otr, *arg):
    return R.main(list(arg), http=ortak.Http(otr, uyku=lambda *_: None))


def thumbs(otr):
    return [(u.split("/")[-2], b) for m, u, p, d, b in otr.cagri if u.endswith("/thumbnails")]


LAC_ST = jpeg(1080, 1920, b"ST")
LAC_CL = jpeg(1080, 1920, b"CL")


MAN = {"scorpio-and-taurus-k-916.jpg": hashlib.sha256(LAC_ST).hexdigest(), "cancer-and-leo-k-916.jpg": hashlib.sha256(LAC_CL).hexdigest()}
(TMP / "man.json").write_text(json.dumps(MAN))


def sifirla(st=LAC_ST, cl=LAC_CL):
    DRIVE.clear()
    YAZILAN.clear()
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
    bad = [a for a, ok in SONUC if not ok]
    print(f"\n{len(SONUC) - len(bad)}/{len(SONUC)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
