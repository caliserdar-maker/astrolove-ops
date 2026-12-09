#!/usr/bin/env python3
"""O3 E testi (4 Ara 2026, plan Ek B 13): kilit_bekle aktif kosu penceresi. Ag KAPALI (socket); GitHub API sahte (urllib.request.urlopen
taklit: status / per_page / page sorgusunu GitHub gibi uygular, en yeni once). Gercek api_kosular + calis kosar (getir enjekte EDILMEZ).
  1) 150 kosuluk liste, kumedeki aktif kilit kosusu en yeniden 120. sirada (eski tek per_page=100 cagrisinin disinda): gorulur, bekler,
     kilit kosusu bitince alinir. Bugunku main kodunda gorulmez (mutasyon kaniti: eski api_kosular ile ayni test FAIL).
  2) queued durumunda 130 kosu (2 sayfa), kilit kosusu 2. sayfada: gorulur.
  3) --mod atla: 120. siradaki aktif kume kosusu -> atla=true.
  4) sayfalama sirasinda liste kayarsa (1. sayfadan kosu biter) tutarsizlik yakalanir, kilit ALINMAZ; liste duzelince alinir.
  5) istek butcesi (inceleme O3 tur 1 YUKSEK 1): bekleme turunda yalniz ondeki kosu (GET runs/{id}, 1 istek); tam okuma (5 durum) yalniz
     kararda; 60 dk bekleme (ondeki pending / waiting / in_progress) <= 200 istek (GITHUB_TOKEN 1000/saat/depo).
  6) kilit ARDISIK iki bos tam okumayla alinir: ilk tam okumada (durum gecisiyle) gorunmeyen kosu ikincide gorulurse beklenir.
  7) ondeki kosu silinmis (404) -> bitmis sayilir, kilit alinir (6 hatayla FAIL degil)."""
import io
import json
import os
import socket
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kilit_bekle as K  # noqa: E402

HATA = []
KOK = tempfile.mkdtemp()
W = Path(KOK, ".github/workflows"); W.mkdir(parents=True)
(W / "yazici.yml").write_text("steps:\n  - run: python3 scripts/etsy/kilit_bekle.py\n")
(W / "ilgisiz.yml").write_text("jobs: {}\n")


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def kosu(i, wf, st, sira):
    """sira 0 = en yeni. created_at sira buyudukce eskir."""
    return {"id": 50000 - sira, "path": f".github/workflows/{wf}.yml", "status": st,
            "created_at": f"2026-12-04T{(23 - sira // 60) % 24:02d}:{59 - sira % 60:02d}:00Z"}


class SahteAPI:
    """GitHub actions/runs: status filtresi, per_page, page; en yeni once. Istek gunlugu tutulur."""
    def __init__(self, kosular):
        self.kosular, self.istek, self.kanca = kosular, [], None

    def __call__(self, req, timeout=None):
        u = urllib.parse.urlparse(req.full_url if hasattr(req, "full_url") else req)
        q = dict(urllib.parse.parse_qsl(u.query))
        tek = u.path.rstrip("/").split("/")[-1]
        if tek.isdigit():                                                  # GET runs/{id}
            self.istek.append({"tek": tek})
            k = next((x for x in self.kosular if str(x["id"]) == tek and not x.get("silindi")), None)
            if k is None:
                raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, None)
            return io.BytesIO(json.dumps(k).encode())
        self.istek.append(q)
        if self.kanca:
            self.kanca(q)
        liste = sorted([k for k in self.kosular if not k.get("silindi") and not k.get("gizli")], key=lambda k: k["created_at"], reverse=True)
        if "status" in q:
            liste = [k for k in liste if k["status"] == q["status"]]
        pp, pg = int(q.get("per_page", 30)), int(q.get("page", 1))
        return io.BytesIO(json.dumps({"total_count": len(liste), "workflow_runs": liste[(pg - 1) * pp:pg * pp]}).encode())


class Saat:
    def __init__(self, api=None, bitir=None, sonra=0):
        self.t, self.n, self.api, self.bitir, self.sonra = 0.0, 0, api, bitir, sonra

    def __call__(self):
        return self.t

    def uyku(self, s):
        self.t += s; self.n += 1
        if self.bitir and self.n >= self.sonra:
            self.bitir["status"] = "completed"


def liste(kilit_sira=119, kilit_durum="in_progress", n=150, kuyruk=0):
    ks = [kosu(0, "yazici", "in_progress", 0)]                            # bu kosu (en yeni)
    for s in range(1, n):
        if s == kilit_sira:
            ks.append(kosu(s, "yazici", kilit_durum, s))
        else:
            ks.append(kosu(s, "ilgisiz", "queued" if s <= kuyruk else "completed", s))
    return ks, ks[kilit_sira]


def kos(api, mod="bekle", saat=None, asim=120):
    urllib.request.urlopen = api
    out = Path(KOK, "out.txt"); out.write_text("")
    os.environ.update(GITHUB_OUTPUT=str(out), GH_TOKEN="sahte", GITHUB_REPOSITORY="sahte/depo", GITHUB_RUN_ID=str(50000), GITHUB_WORKFLOW="yazici")
    saat = saat or Saat()
    import contextlib
    f = io.StringIO()
    with contextlib.redirect_stdout(f):
        rc = K.calis(mod, KOK, uyku=saat.uyku, saat=saat, aralik=20, zaman_asimi_dk=asim)
    return rc, f.getvalue(), out.read_text(), saat


# 1) 120. sirada aktif kilit kosusu
ks, kilit = liste()
kontrol("kurulum: kilit kosusu en yeniden 120. sirada, eski tek cagri penceresinin (per_page=100) disinda",
        sorted(ks, key=lambda k: k["created_at"], reverse=True).index(kilit) == 119)
api = SahteAPI(ks)
rc, log, out, s = kos(api, saat=Saat(bitir=kilit, sonra=3))
kontrol("1) 120. siradaki aktif kilit kosusu GORULUR: once BEKLIYOR (kilit kosusu adiyla), 3 tur sonra (kosu bitince) KILIT ALINDI",
        rc == 0 and "BEKLIYOR" in log and f"#{kilit['id']}" in log and "KILIT ALINDI" in log and s.n == 3 and "atla=false" in out, log[-400:])
liste_ist = [q for q in api.istek if "tek" not in q]
kontrol("1) tam okumalarin hicbiri status'suz / 100 pencereli degil (status + per_page=100 + page); tek kosu okumalari kilit kosusunu okur",
        liste_ist and all(q.get("status") in K.AKTIF and q.get("per_page") == "100" and q.get("page") for q in liste_ist)
        and all(q["tek"] == str(kilit["id"]) for q in api.istek if "tek" in q), api.istek[:3])
tur = ["T" if "tek" in q else q.get("status") for q in api.istek]
SIRA = list(getattr(K, "AKTIF_SIRA", ()))
kontrol("5) istek dizisi: tam okuma (5) + 3 tek kosu okumasi (2 aktif, 1 bitti) + iki teyit tam okuma (5 + 5) = 18; log 'GitHub API istek 18'",
        tur == SIRA + ["T", "T", "T"] + SIRA + SIRA and "GitHub API istek 18" in log, (len(tur), tur))
SIRA_, HZ = getattr(K, "AKTIF_SIRA", ()), getattr(K, "HIZLI", ("yok",))
kontrol("5) yasam sirasi requested, pending, waiting, queued, in_progress; AKTIF kumesiyle ayni", SIRA_ == ("requested", "pending", "waiting", "queued", "in_progress")
        and set(SIRA_) == K.AKTIF and set(HZ) <= K.AKTIF)
# 1b) kilit kosusu yalniz tam okumada gorunen durumda (waiting / pending / requested): hizli okuma bos -> tam okuma gorur, bekler
for d in ("waiting", "pending", "requested"):
    ks, kilit = liste(kilit_durum=d)
    rc, log, out, s = kos(SahteAPI(ks), saat=Saat(bitir=kilit, sonra=2))
    kontrol(f"1b) 120. sirada {d} kilit kosusu tam okumada GORULUR (hizli okuma bos olsa da): bekler, sonra alir",
            rc == 0 and "BEKLIYOR" in log and f"#{kilit['id']}" in log and s.n == 2, log[-300:])
# 2) queued 130 kosu, kilit kosusu queued 2. sayfada
ks, kilit = liste(kilit_sira=125, kilit_durum="queued", n=160, kuyruk=130)
api = SahteAPI(ks)
sira_q = [k for k in sorted(ks, key=lambda k: k["created_at"], reverse=True) if k["status"] == "queued"].index(kilit)
rc, log, out, s = kos(api, saat=Saat(bitir=kilit, sonra=1))
kontrol(f"2) queued 130 kosu (2 sayfa), kilit kosusu queued listesinde {sira_q + 1}. sirada: gorulur, bekler",
        sira_q >= 100 and rc == 0 and "BEKLIYOR" in log and f"#{kilit['id']}" in log and any(q.get("page") == "2" for q in api.istek), log[-300:])
# 3) atla
ks, kilit = liste()
rc, log, out, s = kos(SahteAPI(ks), mod="atla")
kontrol("3) --mod atla: 120. siradaki aktif kume kosusu -> atla=true", rc == 0 and "atla=true" in out and "ATLA" in log, log[-300:])
ks[119]["status"] = "completed"
rc, log, out, s = kos(SahteAPI(ks), mod="atla")
kontrol("3) --mod atla: kume bos -> atla=false (tam okumayla)", rc == 0 and "atla=false" in out, log[-300:])
# 4) sayfa kaymasi: queued 150 kosu; 1. sayfa okunduktan sonra 1. sayfadaki bir kosu biter -> 2. sayfa bir kayit kayar, kilit kosusu atlanir
ks, kilit = liste(kilit_sira=101, kilit_durum="queued", n=160, kuyruk=150)
api = SahteAPI(ks)
kaydir = {"kalan": 1}


def kanca(q):
    if q.get("status") == "queued" and q.get("page") == "2" and kaydir["kalan"]:
        kaydir["kalan"] -= 1
        next(k for k in ks if k["status"] == "queued" and k is not kilit)["status"] = "completed"   # en yeni queued biter: liste 1 kayar


api.kanca = kanca
q_sira = [k for k in sorted(ks, key=lambda k: k["created_at"], reverse=True) if k["status"] == "queued"].index(kilit)
rc, log, out, s = kos(api, saat=Saat(bitir=kilit, sonra=2))
kontrol(f"4) sayfa kaymasi (kilit kosusu queued {q_sira + 1}. sirada, sayfa sinirinda): tutarsizlik yakalanir ya da kosu gorulur; kilit kosusu"
        " bitmeden ALINMAZ", rc == 0 and "KILIT ALINDI" in log and s.n >= 2 and f"#{kilit['id']}" in log, log[-500:])
kontrol("4) tutarsizlik yakalandi (liste degisti -> yeniden okuma)", "sayfalama sirasinda liste degisti" in log, log[-500:])
# 5b) butce: 60 dk bekleme, ondeki kosu hic bitmez (pending / waiting / in_progress) -> zaman asimi FAIL, istek <= 200
for d in ("pending", "waiting", "in_progress"):
    ks, kilit = liste(kilit_durum=d)
    api = SahteAPI(ks)
    rc, log, out, s = kos(api, saat=Saat(), asim=60)
    kontrol(f"5b) 60 dk bekleme, ondeki {d}: zaman asimi FAIL (cikis 1) ve istek {len(api.istek)} <= 200 (1000/saat/depo butcesi)",
            rc == 1 and "zaman asimi" in log and len(api.istek) <= 200, (rc, len(api.istek)))
# 6) ilk tam okumada gorunmeyen (gizli) kosu ikinci teyit okumasinda gorulur -> beklenir
ks, kilit = liste(kilit_durum="queued")
kilit["gizli"] = True
api = SahteAPI(ks)
sayac = {"n": 0}


def kanca6(q):
    if q.get("status") == "in_progress":
        sayac["n"] += 1
        if sayac["n"] == 1:
            kilit["gizli"] = False                                     # 1. tam okuma bittikten sonra gorunur hale gelir


api.kanca = kanca6
rc, log, out, s = kos(api, saat=Saat(bitir=kilit, sonra=1))
kontrol("6) ilk tam okumada kacan kosu ikinci teyit okumasinda gorulur: KILIT hemen ALINMAZ, once BEKLIYOR",
        rc == 0 and -1 < log.find("BEKLIYOR") < log.find("KILIT ALINDI") and f"#{kilit['id']}" in log and s.n >= 1, log[-400:])
# 7) ondeki kosu silinmis (404)
ks, kilit = liste()
api = SahteAPI(ks)


class SaatSil(Saat):
    def uyku(self, s_):
        super().uyku(s_); kilit["silindi"] = True


rc, log, out, s = kos(api, saat=SaatSil())
kontrol("7) ondeki kosu silindi (404) -> bitmis sayilir, kilit alinir (API hatasi FAIL'i yok)", rc == 0 and "KILIT ALINDI" in log
        and "GitHub API hatasi" not in log and s.n == 1, log[-400:])
# 8) kendi kosum ilk tam okumada gorunmez (liste gecikmesi): sonradan olusan aktif kume kosusu "onde" sanilir; liste DONDURULMAZ,
#    sonraki tam okumada kendi kosum gorulunce kilit alinir (inceleme tur 2 ORTA 1)
ks = [kosu(0, "yazici", "in_progress", 1), kosu(0, "yazici", "in_progress", 0)]   # id 49999 (ben, sira 1), id 50000 (sonra olusan)
ks[0]["id"], ks[1]["id"] = 50000, 50001
ks[0]["gizli"] = True
api = SahteAPI(ks)
gor = {"n": 0}


def kanca8(q):
    if q.get("status") == "in_progress":
        gor["n"] += 1
        if gor["n"] >= 2:
            ks[0]["gizli"] = False                                         # ilk tam okuma bittikten SONRA kendi kosum listede


api.kanca = kanca8
rc, log, out, s = kos(api, saat=Saat(), asim=10)
kontrol("8) kendi kosum ilk okumada yok -> sonra olusan kosu beklenmez (dondurulmus liste yok): kilit alinir, zaman asimi yok",
        rc == 0 and "KILIT ALINDI" in log and "zaman asimi" not in log and s.n <= 2, (rc, s.n, log[-300:]))
print("kilit pencere testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
