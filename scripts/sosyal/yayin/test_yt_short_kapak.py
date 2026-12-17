#!/usr/bin/env python3
"""yt_short_kapak sahte testi. AG KAPALI (socket engelli); Drive ve kimlik taklit, HTTP sahte oturum.
Bilinen PASS: kuru yazim yok + plan (iki sayfa playlistItems); pilot tek Short; hepsi tum eslesenler, onayli bayt gider.
Bilinen FAIL: test / gizli / islenmemis / uzun (Short degil) / ciftsiz / belirsiz / videos.list'te olmayan atlanir; pilot plan
disi -> 2; pilot id bicimi -> 2; kapak 1080x1920 degil ya da sha farkli -> HATA; thumbnails 400 -> HATA, digerleri surer;
403 (kota) -> DUR, kalanlar yapilmaz; onceki AYNI kapakla TAMAM atlanir; onceki sonuc bozuksa yazim yok.
Takip: baslik once (aciklamadan eslesme isaretli), P0D atlanir, Drive klasoru yoksa bos, SONUC her yazimdan sonra, pilot onceki
kaydi korur. Mutasyon: gorunurluk / sure / test filtresi / baslik onceligi kalkinca test FAIL."""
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
TMP = Path(tempfile.mkdtemp(prefix="ytkapak_test_"))
VAYAR = TMP / "v.json"
os.environ["SOSYAL_VIDEO_KAYNAK"] = str(VAYAR)
os.environ["YT_CLIENT_ID"] = "cid_sahte"
os.environ["YT_CLIENT_SECRET"] = "csec_SAHTE_0123456789"
AYAR = {"klasor": "SOSYAL", "ad_kalibi": "{a}-and-{b}.mp4", "kapak_klasor": "SOSYAL/KAPAK", "kapak_kalibi": "{a}-and-{b}-kapak.jpg",
        "onay": "SERDAR_20261126", "platform_kapak_klasor": "LAC/916", "platform_kapak_kalibi": "{a}-and-{b}-k-916.jpg",
        "platform_kapak_manifest": str(TMP / "man.json")}
VAYAR.write_text(json.dumps(AYAR))

import ortak  # noqa: E402
import yt_short_kapak as R  # noqa: E402

TOKEN = "ya29.SAHTE_ERISIM_0123456789"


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
R.kimlik.oku = lambda p: {"refresh_token": "1//SAHTE_REFRESH_0123456789", "kanal_id": "UCkanal"}


class Y:
    def __init__(self, kod=200, j=None):
        self.status_code, self._j, self.text, self.headers = kod, j if j is not None else {}, "", {}

    def json(self):
        return self._j


def vid(i, baslik, acik="", gizlilik="public", yukleme="processed", sure="PT15S"):
    return {"id": i, "snippet": {"title": baslik, "description": acik, "publishedAt": "2026-12-01T00:00:00Z"},
            "status": {"privacyStatus": gizlilik, "uploadStatus": yukleme}, "contentDetails": {"duration": sure}}


VIDS = {
    "AAAAAAAAAA1": vid("AAAAAAAAAA1", "Scorpio & Taurus, as one?", "Watch two signs become one gold symbol."),
    "AAAAAAAAAA2": vid("AAAAAAAAAA2", "Leo & Cancer, as one?", "Cancer and Leo forever."),
    "AAAAAAAAAA3": vid("AAAAAAAAAA3", "Cancer and Libra test upload"),
    "AAAAAAAAAA4": vid("AAAAAAAAAA4", "Gold symbol art"),
    "AAAAAAAAAA5": vid("AAAAAAAAAA5", "Aries & Leo, Virgo and Pisces", "x"),
    "AAAAAAAAAB1": vid("AAAAAAAAAB1", "Gold zodiac couple art", "Perfect gift for Scorpio and Taurus couples"),   # cift yalniz aciklamada
    "AAAAAAAAAB2": vid("AAAAAAAAAB2", "Leo & Cancer, as one?", "Also Virgo and Pisces."),       # baslik tek cift, aciklama baska
    "AAAAAAAAAB3": vid("AAAAAAAAAB3", "Cancer & Leo zero", sure="P0D"),
    "AAAAAAAAAA6": vid("AAAAAAAAAA6", "Cancer & Leo private", gizlilik="private"),
    "AAAAAAAAAA7": vid("AAAAAAAAAA7", "Cancer & Leo processing", yukleme="uploaded"),
    "AAAAAAAAAA8": vid("AAAAAAAAAA8", "Cancer & Leo long video", sure="PT4M10S"),
}
SAYFA1 = ["AAAAAAAAAA1", "AAAAAAAAAA2", "AAAAAAAAAA3", "AAAAAAAAAA4"]
SAYFA2 = ["AAAAAAAAAA5", "AAAAAAAAAA6", "AAAAAAAAAA7", "AAAAAAAAAA8", "AAAAAAAAAA9", "AAAAAAAAAA1"]
EK = ["AAAAAAAAAB1", "AAAAAAAAAB2", "AAAAAAAAAB3"]   # takip PR'i: baslik once, P0D   # 9 videos.list'te yok, 1 tekrar


class Oturum:
    def __init__(self, hata_id=None, kod=400, ek=False):
        self.cagri, self.hata_id, self.kod, self.ek = [], hata_id, kod, ek

    def request(self, m, url, params=None, data=None, json=None, files=None, headers=None, timeout=None):
        self.cagri.append((m, url, dict(params or {}), data))
        if url.endswith("/token"):
            assert m == "POST" and data["grant_type"] == "refresh_token"
            return Y(j={"access_token": TOKEN})
        assert (headers or {}).get("Authorization") == f"Bearer {TOKEN}", url
        assert not any("token" in k.lower() and k != "pageToken" for k in (params or {})), params
        if url.endswith("/youtube/v3/channels"):
            if params.get("mine") == "true":
                return Y(j={"items": [{"id": "UCkanal", "snippet": {"title": "AstroLoveArt"}}]})
            assert params == {"part": "contentDetails", "id": "UCkanal"}
            return Y(j={"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UUkanal"}}}]})
        if url.endswith("/youtube/v3/playlistItems"):
            assert params["playlistId"] == "UUkanal"
            if params.get("pageToken") == "P2":
                return Y(j={"items": [{"contentDetails": {"videoId": v}} for v in SAYFA2 + (EK if self.ek else [])]})
            return Y(j={"items": [{"contentDetails": {"videoId": v}} for v in SAYFA1], "nextPageToken": "P2"})
        if url.endswith("/youtube/v3/videos") and m == "GET":
            ids = params["id"].split(",")
            assert len(ids) <= 50
            return Y(j={"items": [VIDS[i] for i in ids if i in VIDS]})
        if url.endswith("/upload/youtube/v3/thumbnails/set") and m == "POST":
            assert params["uploadType"] == "media" and headers["Content-Type"] == "image/jpeg" and data
            if self.hata_id and params["videoId"] == self.hata_id:
                return Y(self.kod, {"error": {"code": self.kod, "message": "blocked", "errors": [{"reason": "quotaExceeded"}]}})
            return Y(j={"items": [{"default": {"url": "https://i.ytimg.com/x.jpg"}}]})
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
    return [(p["videoId"], d) for m, u, p, d in otr.cagri if u.endswith("/thumbnails/set")]


K_ST = jpeg(1080, 1920, b"ST")
K_CL = jpeg(1080, 1920, b"CL")
MAN = {"scorpio-and-taurus-k-916.jpg": hashlib.sha256(K_ST).hexdigest(), "cancer-and-leo-k-916.jpg": hashlib.sha256(K_CL).hexdigest()}
(TMP / "man.json").write_text(json.dumps(MAN))


def sifirla(st=K_ST, cl=K_CL):
    DRIVE.clear()
    YAZILAN.clear()
    ONCEKI.clear()
    DRIVE["LAC/916/scorpio-and-taurus-k-916.jpg"] = st
    DRIVE["LAC/916/cancer-and-leo-k-916.jpg"] = cl


def plan_oku():
    return json.loads(YAZILAN.get(f"{R.DRIVE_KLASOR}/PLAN.json", "{}"))


def main():
    sifirla()
    otr = Oturum()
    rc = kos(otr, "kuru")
    plan = plan_oku()
    kontrol("kuru: yazim yok, iki playlist sayfasi okundu, plan Drive'a", rc == 0 and not thumbs(otr)
            and sum(1 for c in otr.cagri if c[1].endswith("/playlistItems")) == 2 and plan)
    kontrol("kuru: eslesen 1 SCORPIO_TAURUS, 2 CANCER_LEO (alfabetik); tekrar eden id bir kez",
            [(x["id"], x["cift"]) for x in plan.get("eslesen", [])] == [("AAAAAAAAAA1", "SCORPIO_TAURUS"), ("AAAAAAAAAA2", "CANCER_LEO")])
    at = {x["id"]: x["neden"] for x in plan.get("atlanan", [])}
    kontrol("FAIL kuru: test(3), ciftsiz(4), belirsiz(5), gizli(6), islenmemis(7), uzun(8), listede yok(9) atlanir",
            at.get("AAAAAAAAAA3") == "test video" and at.get("AAAAAAAAAA4") == "baslik/aciklamada cift yok"
            and at.get("AAAAAAAAAA5", "") == "belirsiz (baslik): ARIES_LEO,PISCES_VIRGO"
            and at.get("AAAAAAAAAA6", "").startswith("herkese acik degil") and at.get("AAAAAAAAAA7", "").startswith("islenmedi")
            and at.get("AAAAAAAAAA8") == "short degil (sure=250)" and at.get("AAAAAAAAAA9") == "videos.list donmedi"
            and len(plan["atlanan"]) == 7)
    kontrol("kuru: kapak_hazir iki eslesende True", [x["kapak_hazir"] for x in plan["eslesen"]] == [True, True])
    sifirla()
    otr = Oturum()
    kontrol("pilot: yalniz AAAAAAAAAA2'ye CANCER_LEO bayt", kos(otr, "pilot", "--video", "AAAAAAAAAA2") == 0
            and thumbs(otr) == [("AAAAAAAAAA2", K_CL)])
    sifirla()
    otr = Oturum()
    kontrol("FAIL pilot: plan disi (test 3) -> 2, yazim yok", kos(otr, "pilot", "--video", "AAAAAAAAAA3") == 2 and not thumbs(otr))
    kontrol("FAIL pilot: id bicimi yanlis -> 2", kos(Oturum(), "pilot", "--video", "123") == 2 and kos(Oturum(), "pilot") == 2)
    sifirla()
    otr = Oturum()
    rc = kos(otr, "hepsi")
    s = json.loads(YAZILAN.get(f"{R.DRIVE_KLASOR}/SONUC_hepsi.json", "{}"))
    kontrol("hepsi: 1 ve 2'ye dogru baytlar, kapak_sha kaydi", rc == 0 and sorted(thumbs(otr)) == [("AAAAAAAAAA1", K_ST), ("AAAAAAAAAA2", K_CL)]
            and [x["sonuc"] for x in s["sonuc"]] == ["TAMAM", "TAMAM"]
            and [x["kapak_sha"] for x in s["sonuc"]] == [MAN["scorpio-and-taurus-k-916.jpg"], MAN["cancer-and-leo-k-916.jpg"]])
    kontrol("hepsi: iki yazim arasi tek bekleme", UYKU == [R.YAZIM_ARASI])
    ONCEKI[f"{R.DRIVE_KLASOR}/SONUC_hepsi.json"] = json.dumps(s)
    otr = Oturum()
    kontrol("hepsi: ikinci kosu ayni kapakla TAMAM olanlara yazmaz", kos(otr, "hepsi") == 0 and not thumbs(otr))
    sifirla()
    ONCEKI[f"{R.DRIVE_KLASOR}/SONUC_pilot.json"] = json.dumps({"sonuc": [{"id": "AAAAAAAAAA1", "sonuc": "TAMAM", "kapak_sha": "0" * 64}]})
    otr = Oturum()
    kontrol("FAIL hepsi: onceki TAMAM farkli kapakla -> yeniden yazilir", kos(otr, "hepsi") == 0 and len(thumbs(otr)) == 2)
    sifirla()
    ONCEKI[f"{R.DRIVE_KLASOR}/SONUC_hepsi.json"] = "{bozuk"
    otr = Oturum()
    kontrol("FAIL hepsi: onceki sonuc bozuk -> DUR, yazim yok, cikis 1", kos(otr, "hepsi") == 1 and not thumbs(otr))
    sifirla()
    otr = Oturum(hata_id="AAAAAAAAAA1", kod=403)
    rc = kos(otr, "hepsi")
    s = json.loads(YAZILAN.get(f"{R.DRIVE_KLASOR}/SONUC_hepsi.json", "{}"))
    kontrol("FAIL hepsi: 403 quotaExceeded -> DUR, 2 denenmez (YAPILMADI), cikis 1", rc == 1 and len(thumbs(otr)) == 1
            and [x["sonuc"][:9] for x in s["sonuc"]] == ["HATA POST", "YAPILMADI"] and s["dur"] == "HTTP 403")
    sifirla()
    otr = Oturum(hata_id="AAAAAAAAAA1", kod=400)
    rc = kos(otr, "hepsi")
    s = json.loads(YAZILAN.get(f"{R.DRIVE_KLASOR}/SONUC_hepsi.json", "{}"))
    kontrol("FAIL hepsi: 400 -> HATA, digeri surer, DUR yok, cikis 1", rc == 1 and len(thumbs(otr)) == 2 and s["dur"] == ""
            and s["sonuc"][1]["sonuc"] == "TAMAM")
    sifirla(st=jpeg(1080, 1350, b"ST"))
    otr = Oturum()
    kontrol("FAIL hepsi: kapak 1080x1920 degil -> gonderilmez", kos(otr, "hepsi") == 1 and thumbs(otr) == [("AAAAAAAAAA2", K_CL)])
    sifirla(st=jpeg(1080, 1920, b"BASKA"))
    otr = Oturum()
    kontrol("FAIL hepsi: sha manifestten farkli -> gonderilmez", kos(otr, "hepsi") == 1 and thumbs(otr) == [("AAAAAAAAAA2", K_CL)])
    sifirla(st=jpeg(1080, 1920, b"BUYUK") + b"\0" * (2 * 1024 * 1024))
    (TMP / "man.json").write_text(json.dumps({**MAN, "scorpio-and-taurus-k-916.jpg": hashlib.sha256(DRIVE["LAC/916/scorpio-and-taurus-k-916.jpg"]).hexdigest()}))
    otr = Oturum()
    kontrol("FAIL hepsi: kapak 2 MB'tan buyuk -> gonderilmez", kos(otr, "hepsi") == 1 and thumbs(otr) == [("AAAAAAAAAA2", K_CL)])
    (TMP / "man.json").write_text(json.dumps(MAN))
    kontrol("sure_sn: PT15S=15, PT1M5S=65, PT4M10S=250, bos/P=None", R.sure_sn("PT15S") == 15 and R.sure_sn("PT1M5S") == 65
            and R.sure_sn("PT4M10S") == 250 and R.sure_sn("") is None and R.sure_sn("P") is None and R.sure_sn("xx") is None)
    sifirla()
    otr = Oturum(ek=True)
    kos(otr, "kuru")
    plan = plan_oku()
    es = {x["id"]: (x["cift"], x["cift_kaynak"]) for x in plan.get("eslesen", [])}
    at = {x["id"]: x["neden"] for x in plan.get("atlanan", [])}
    kontrol("kuru: baslikta tek cift (B2 Leo & Cancer) aciklamadaki baska cifte ragmen eslesir, kaynak baslik",
            es.get("AAAAAAAAAB2") == ("CANCER_LEO", "baslik") and es.get("AAAAAAAAAA1") == ("SCORPIO_TAURUS", "baslik"))
    kontrol("kuru: baslikta cift yoksa aciklamadan eslesir, kaynak 'aciklama' olarak isaretlenir (B1)",
            es.get("AAAAAAAAAB1") == ("SCORPIO_TAURUS", "aciklama"))
    kontrol("FAIL kuru: sure P0D (0 sn) Short sayilmaz, atlanir (B3)", at.get("AAAAAAAAAB3") == "short degil (sure=0)")
    sifirla()
    otr = Oturum(ek=True)
    rc = kos(otr, "hepsi")
    s = json.loads(YAZILAN.get(f"{R.DRIVE_KLASOR}/SONUC_hepsi.json", "{}"))
    durum = {x["id"]: x["sonuc"] for x in s.get("sonuc", [])}
    kontrol("FAIL hepsi (inceleme 1): cifti yalniz aciklamadan bulunan B1'e YAZILMAZ, SONUC'ta ATLANDI_ACIKLAMA; baslikli B2 yazilir",
            rc == 0 and "AAAAAAAAAB1" not in [v for v, _ in thumbs(otr)] and durum.get("AAAAAAAAAB1") == "ATLANDI_ACIKLAMA"
            and durum.get("AAAAAAAAAB2") == "TAMAM" and len(thumbs(otr)) == 3)
    sifirla()
    otr = Oturum(ek=True)
    kontrol("FAIL pilot (inceleme 1): aciklamadan eslesen B1 pilotta da yazilmaz", kos(otr, "pilot", "--video", "AAAAAAAAAB1") == 0
            and not thumbs(otr))
    # inceleme 2: SONUC Drive'a yazilamazsa ayni video hem TAMAM hem HATA olmaz, DUR, istisna disari cikmaz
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
    kontrol("FAIL hepsi (inceleme 2): Drive yazilamaz -> ilk TAMAM'dan sonra DUR, 2. video denenmez, istisna yok, cikis 1",
            not disari and rc == 1 and thumbs(otr) == [("AAAAAAAAAA1", K_ST)])
    # klasor yoksa (ilk kosu) bos kume; baska rclone hatasi DUR
    eski_rc = R.rclone
    try:
        R.rclone = lambda *a, **k: (_ for _ in ()).throw(ortak.Hata("rclone lsf: error listing: directory not found"))
        sifirla()
        otr = Oturum()
        kontrol("hepsi: Drive klasoru yoksa onceki sonuc bos sayilir, iki yazim", kos(otr, "hepsi") == 0 and len(thumbs(otr)) == 2)
        R.rclone = lambda *a, **k: (_ for _ in ()).throw(ortak.Hata("rclone lsf: couldn't connect"))
        sifirla()
        otr = Oturum()
        kontrol("FAIL hepsi: baska rclone hatasi -> DUR, yazim yok", kos(otr, "hepsi") == 1 and not thumbs(otr))
    finally:
        R.rclone = eski_rc
    # SONUC her yazimdan sonra: ikinci yazimda DUR olsa da ilk TAMAM kaydi Drive'da
    sifirla()
    yazimlar = []
    eski_yaz = R.drive_yaz
    R.drive_yaz = lambda yol, metin: (yazimlar.append((yol, json.loads(metin))), YAZILAN.__setitem__(yol, metin))
    try:
        otr = Oturum(hata_id="AAAAAAAAAA2", kod=429)
        kos(otr, "hepsi")
    finally:
        R.drive_yaz = eski_yaz
    ara = [j for y, j in yazimlar if y.endswith("SONUC_hepsi.json")]
    kontrol("hepsi: SONUC her TAMAM'dan sonra yazilir (ilk ara kayit yalniz 1 TAMAM), son kayitta 429 DUR + zaman",
            len(ara) == 2 and [x["sonuc"] for x in ara[0]["sonuc"]] == ["TAMAM"] and ara[1]["dur"] == "HTTP 429"
            and ara[1]["zaman"].endswith("Z"))
    # pilot onceki pilot kayitlarini korur
    sifirla()
    ONCEKI[f"{R.DRIVE_KLASOR}/SONUC_pilot.json"] = json.dumps({"sonuc": [{"id": "AAAAAAAAAA1", "sonuc": "TAMAM",
                                                                       "kapak_sha": MAN["scorpio-and-taurus-k-916.jpg"]}]})
    otr = Oturum()
    kos(otr, "pilot", "--video", "AAAAAAAAAA2")
    s = json.loads(YAZILAN.get(f"{R.DRIVE_KLASOR}/SONUC_pilot.json", "{}"))
    kontrol("pilot: onceki pilot kaydi (1) korunur, yeni (2) eklenir", sorted(x["id"] for x in s.get("sonuc", [])) == ["AAAAAAAAAA1", "AAAAAAAAAA2"])
    ONCEKI[f"{R.DRIVE_KLASOR}/SONUC_pilot.json"] = "{bozuk"
    otr = Oturum()
    kontrol("FAIL pilot: onceki pilot kaydi bozuk -> DUR, yazim yok", kos(otr, "pilot", "--video", "AAAAAAAAAA2") == 1 and not thumbs(otr))
    kaynak = Path(R.__file__).read_text()
    for ad, eski_m, yeni_m, vid_id in [
        ("baslik onceligi kalkinca B2 belirsiz olur (eslesmez)", 'c, kaynak = FR.cift_bul(baslik), "baslik"',
         'c, kaynak = None, "baslik"', "-B2"),
        ("gorunurluk filtresi kalkinca gizli 6 eslesir", 'if st.get("privacyStatus") != "public":', "if False:", "AAAAAAAAAA6"),
        ("sure filtresi kalkinca uzun 8 eslesir", "if not s or s > SHORT_AZAMI_SN:", "if False:", "AAAAAAAAAA8"),
        ("test filtresi kalkinca 3 eslesir", 'if re.search(r"(?i)\\btest\\b", baslik + "\\n" + acik):', "if False:", "AAAAAAAAAA3"),
    ]:
        assert kaynak.count(eski_m) == 1, ad
        n = {"__name__": "mut", "__file__": R.__file__}
        exec(compile(kaynak.replace(eski_m, yeni_m), "mut", "exec"), n)
        ids = [x["id"] for x in n["plan_kur"](list(VIDS.values()))["eslesen"]]
        ok = ("AAAAAAAAAB2" not in ids) if vid_id == "-B2" else (vid_id in ids)
        kontrol(f"mutasyon: {ad} (yukaridaki kontrol FAIL verirdi)", ok)
    bad = [a for a, ok in SONUC if not ok]
    print(f"\n{len(SONUC) - len(bad)}/{len(SONUC)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
