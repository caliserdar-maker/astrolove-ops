#!/usr/bin/env python3
"""publish.py sir koruma testi (10 Ara 2026; eski publish.py:256 raise_for_status riski).

AG KAPALI: socket ve requests HTTPAdapter.send bastan engellenir; requests.request / get / post, rclone_cat, rclone_put
ve head_ok taklit. Sahte token degerleri; gercek sir yok.
Bilinen PASS: 200 yanit normal doner (token istekte gider); Graph 400 / baglanti hatasi / yenileme hatasi / yakalanmayan
hata metinlerinde token YOK (ham, URL kodlu, kayitsiz access_token=); Actions'ta token okunur okunmaz ::add-mask::.
Bilinen FAIL (mutasyon): raise_for_status geri gelirse, log temizlemezse, gizle cagrilmazsa, ana() izi temizlemezse
bu test kirmizi olur (mutasyon kaniti: rapor)."""
import contextlib
import io
import json
import os
import socket
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote, quote_plus

import requests  # ssl socket.socket'i alt sinif yapar: ag engeli bu importtan SONRA (yoksa import kirilir)


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok
requests.adapters.HTTPAdapter.send = _ag_yok   # taklit disinda kalan her requests cagrisi testi kirar

_SAHTE = Path(tempfile.mkdtemp(prefix="publish_sir_"))
_IZ = _SAHTE / "rclone_cagrildi"
(_SAHTE / "rclone").write_text(f"#!/bin/sh\necho x >> '{_IZ}'\nexit 1\n")
(_SAHTE / "rclone").chmod(0o755)
os.environ["PATH"] = f"{_SAHTE}{os.pathsep}{os.environ.get('PATH', '')}"   # gercek rclone yerine sahte (dis ag yok)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish as P  # noqa: E402

P.time.sleep = lambda *_: None
TOK = "IGAAsahteTOKEN0123456789abcdefXYZ"
TOK_OZEL = "IGAAsahte+tok/en=Z9_0123456789xyz"     # URL kodlamada degisen karakterler
YENI = "IGAAyeniSAHTE9876543210zyxwvuTSR"
SONUC = []


def kontrol(ad, kosul):
    SONUC.append((ad, bool(kosul)))
    print(("PASS " if kosul else "FAIL ") + ad)


def yanit(kod, govde, url="https://graph.instagram.com/v21.0/x"):
    r = requests.models.Response()
    r.status_code = kod
    r._content = json.dumps(govde).encode()
    r.url = url
    r.reason = "Bad Request" if kod >= 400 else "OK"
    return r


class Sahte:
    """requests.request taklidi: sirayla verilen yanitlar ya da hatalar; gelen istekleri kaydeder."""

    def __init__(self, *adim):
        self.adim, self.istekler = list(adim), []

    def __call__(self, yontem, url, **kw):
        self.istekler.append((yontem, url, kw))
        a = self.adim.pop(0)
        if isinstance(a, BaseException):
            raise a
        return a


def kur(s):
    """Taklidi takar: publish'in kullanabilecegi her requests giris noktasi (request / get / post) ayni sahteye gider."""
    P.requests.request = s
    P.requests.get = lambda url, **kw: s("GET", url, **kw)
    P.requests.post = lambda url, **kw: s("POST", url, **kw)
    return s


def tokenli_url(t, kodla=False):
    q = requests.models.RequestEncodingMixin._encode_params({"fields": "status_code", "access_token": t})
    return f"https://graph.instagram.com/v21.0/178?{q}" if kodla else \
        f"https://graph.instagram.com/v21.0/178?fields=status_code&access_token={t}"


def baglanti_hatasi(t, kodla=False):
    yol = tokenli_url(t, kodla).split("graph.instagram.com", 1)[1]
    return requests.exceptions.ConnectionError(
        f"HTTPSConnectionPool(host='graph.instagram.com', port=443): Max retries exceeded with url: {yol} "
        "(Caused by NameResolutionError('Failed to resolve'))")


def sifirla(gh=False):
    getattr(P, "_SIRLAR", set()).clear()
    if gh:
        os.environ["GITHUB_ACTIONS"] = "true"
    else:
        os.environ.pop("GITHUB_ACTIONS", None)


def yakala(f, *a, **k):
    o, e = io.StringIO(), io.StringIO()
    hata, kod = None, None
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
        try:
            sonuc = f(*a, **k)
        except SystemExit as x:
            sonuc, kod = None, x.code
        except Exception as x:  # noqa: BLE001
            sonuc, hata = None, x
    return sonuc, hata, kod, o.getvalue(), e.getvalue()


# 0) bilinen PASS: 200 yanit normal; token istekte gider (islev bozulmadi)
def vaka_0():
    sifirla()
    s = Sahte(yanit(200, {"status_code": "FINISHED"}))
    kur(s)
    g = P.Graph(TOK, "1784")
    r, h, _, _, _ = yakala(g._get, "178", fields="status_code")
    kontrol("0 _get 200 -> json doner", r == {"status_code": "FINISHED"} and h is None)
    kontrol("0 token istekte gidiyor (params)", s.istekler and s.istekler[0][2]["params"].get("access_token") == TOK)


# 1) Graph 400: hata metninde token yok (eski raise_for_status 'for url: ...access_token=TOK' basiyordu)
def vaka_1():
    sifirla()
    kur(Sahte(yanit(400, {"error": {"message": "bad"}}, url=tokenli_url(TOK))))
    g = P.Graph(TOK, "1784")
    _, h, _, _, _ = yakala(g._get, "178", fields="status_code")
    kontrol("1 _get 400 -> RuntimeError", isinstance(h, RuntimeError))
    kontrol("1 _get 400 metninde token yok", h is not None and TOK not in str(h) and "HTTP 400" in str(h))


# 2) baglanti hatasi (URL'de token) process_kind icinde: log ve Sheet degerinde token yok, sonuc ERR
def vaka_2():
    sifirla()

    class SahteSheet:
        def __init__(self):
            self.yazilan = []

        def write(self, row, col, value):
            self.yazilan.append(value)

    P.head_ok = lambda u: (True, 200)
    kur(Sahte(yanit(200, {"id": "C1"}), baglanti_hatasi(TOK)))
    sh = SahteSheet()
    rec = {"GUN": 5, "_row": 7, "PAIR": "ARIES_LEO", "EDITION": "e", "CAROUSEL_EDITION": "c",
           "REEL_URL": "https://m/r.mp4", "STORY_URL": "https://m/s.mp4", "CAPTION_REEL": "", "CAPTION_CAROUSEL": "",
           "ST_REEL": "", "ST_CAR": "", "ST_STORY": ""}
    r, h, _, out, err = yakala(P.process_kind, "STORY", rec, [rec], sh, P.Graph(TOK, "1784"), False)
    kontrol("2 process_kind baglanti hatasi -> ERR", r == "ERR" and h is None)
    kontrol("2 log ciktisinda token yok", TOK not in out + err and "ConnectionError" in out)
    kontrol("2 Sheet degerlerinde token yok", sh.yazilan and all(TOK not in v for v in sh.yazilan))


# 3) URL kodlu token (+ / = karakterleri) de temizlenir
def vaka_3():
    sifirla()
    P.gizle(TOK_OZEL)
    m = P.temizle(str(baglanti_hatasi(TOK_OZEL, kodla=True)))
    kontrol("3 URL kodlu token temizlendi", TOK_OZEL not in m and "tok%2Fen" not in m and "%2B" not in m)
    m = P.temizle(f"govde input={quote_plus(TOK_OZEL)} yol={quote(TOK_OZEL, safe='')} ham={TOK_OZEL}")
    kontrol("3 on eksiz URL kodlu / ham token temizlendi", m.count("***") == 3 and "tok" not in m.split("govde", 1)[1])


# 4) kayitsiz token: sorgudaki access_token= degeri yine de '***'
def vaka_4():
    sifirla()
    m = P.temizle(tokenli_url("KAYITSIZ_token_degeri_123456"))
    kontrol("4 kayitsiz access_token= degeri temizlendi", "KAYITSIZ_token_degeri_123456" not in m and "access_token=***" in m)


# 5) yenileme baglanti hatasi: RuntimeError metninde token yok; Actions'ta token ilk istekten once maskelendi
def vaka_5():
    sifirla(gh=True)
    P.rclone_cat = lambda yol: json.dumps({"token": TOK, "ig_id": "1784"})
    s = Sahte(baglanti_hatasi(TOK))
    kur(s)
    _, h, _, out, _ = yakala(P.load_ig_identity, False)
    kontrol("5 yenileme hatasi -> RuntimeError, metinde token yok", isinstance(h, RuntimeError) and TOK not in str(h))
    kontrol("5 ::add-mask:: token icin basildi (1 kez)", out.count(f"::add-mask::{TOK}\n") == 1)


# 6) yenileme basarili: yeni token da maskelenir; Drive'a geri yazilir (taklit)
def vaka_6():
    sifirla(gh=True)
    P.rclone_cat = lambda yol: json.dumps({"token": TOK, "ig_id": "1784"})
    yazilan = {}
    P.rclone_put = lambda yol, metin: yazilan.update(json.loads(metin))
    kur(Sahte(yanit(200, {"access_token": YENI, "expires_in": 5184000})))
    r, h, _, out, _ = yakala(P.load_ig_identity, False)
    kontrol("6 yenileme -> yeni token doner ve geri yazilir", h is None and r[0] == YENI and yazilan.get("token") == YENI)
    kontrol("6 yeni token ::add-mask:: ile maskelendi", f"::add-mask::{YENI}\n" in out)


# 7) Actions disinda ::add-mask:: basilmaz
def vaka_7():
    sifirla()
    _, _, _, out, _ = yakala(P.gizle, TOK)
    kontrol("7 Actions disinda add-mask yok", "::add-mask::" not in out)


# 7b) log(): kayitli token ham gelse de yazilmaz
def vaka_7b():
    sifirla()
    P.gizle(TOK)
    _, _, _, out, _ = yakala(P.log, f"hata ayrintisi {TOK} son")
    kontrol("7b log() ham tokeni yazmaz", TOK not in out and "hata ayrintisi *** son" in out)
    kontrol("7b short() (Sheet ERR degeri) ham tokeni yazmaz", TOK not in P.short(f"x {TOK}", n=200))


# 8) ana(): yakalanmayan hatanin izi temizlenir, cikis 1
def vaka_8():
    sifirla()
    P.gizle(TOK)
    eski_main = P.main

    def patlayan():
        raise RuntimeError(f"beklenmeyen: {tokenli_url(TOK)} ve ham {TOK}")

    P.main = patlayan
    try:
        _, h, kod, out, err = yakala(P.ana)
    finally:
        P.main = eski_main
    kontrol("8 ana() cikis kodu 1", kod == 1)
    kontrol("8 ana() izinde token yok", TOK not in out + err and "RuntimeError" in err)


# 9) publish() ve _post: Graph hata mesaji token iceriyorsa temizlenir
def vaka_9():
    sifirla()
    kur(Sahte(yanit(400, {"error": {"message": f"Invalid token {TOK}"}})))
    _, h, _, _, _ = yakala(P.Graph(TOK, "1784").publish, "C1")
    kontrol("9 publish hata metninde token yok", isinstance(h, RuntimeError) and TOK not in str(h))
    kur(Sahte(yanit(400, {"error": {"message": f"Invalid token {TOK}"}})))
    _, h, _, _, _ = yakala(P.Graph(TOK, "1784").create_container, media_type="STORIES", video_url="u")
    kontrol("9 _post hata metninde token yok", isinstance(h, RuntimeError) and TOK not in str(h))


# 10) Google katmani: client_secret / refresh_token / access_token maskelenir; hata govdesindeki sir temizlenir
def vaka_10():
    sifirla(gh=True)
    gs, gr, ga = "GOCSPX-sahteSECRET0123456789", "1//sahteREFRESH0123456789abc", "ya29.sahteACCESS0123456789xyz"
    conf = _SAHTE / "rclone.conf"
    conf.write_text("[gdrive]\nclient_id = 123.apps.googleusercontent.com\nclient_secret = " + gs +
                    "\ntoken = " + json.dumps({"refresh_token": gr}) + "\n")
    P.RCLONE_CONF = conf
    os.environ.pop("RCLONE_CONFIG_GDRIVE_CLIENT_SECRET", None)
    kur(Sahte(yanit(200, {"access_token": ga})))
    r, h, _, out, _ = yakala(P.google_access_token)
    kontrol("10 Google token doner", h is None and r == ga)
    kontrol("10 client_secret / refresh / access ::add-mask::",
            all(f"::add-mask::{x}\n" in out for x in (gs, gr, ga)))
    kur(Sahte(yanit(400, {"error": "invalid_grant", "yanki": f"refresh={gr} secret={gs}"})))
    _, h, _, _, _ = yakala(P.google_access_token)
    kontrol("10 Google hata govdesindeki sirlar temizlendi", isinstance(h, RuntimeError) and gr not in str(h) and gs not in str(h))


# 11) IG yenileme 200 disi: yanit govdesi token yankilasa da hata metninde yok
def vaka_11():
    sifirla()
    P.rclone_cat = lambda yol: json.dumps({"token": TOK, "ig_id": "1784"})
    kur(Sahte(yanit(400, {"error": {"message": f"bad token {TOK}"}})))
    _, h, _, _, _ = yakala(P.load_ig_identity, False)
    kontrol("11 yenileme 400 govdesindeki token temizlendi", isinstance(h, RuntimeError) and TOK not in str(h))


# 12) hicbir vaka gercek rclone'a / alt surece gitmedi
def vaka_12():
    kontrol("12 sahte rclone hic cagrilmadi", not _IZ.exists())


# 13) Graph API surumu (16 Ara): IG_API_VERSION varsayilani v27.0 (v21.0 degil); ortam degiskeni verilmezse kullanilan surum
def vaka_13():
    import re
    kaynak = (Path(__file__).resolve().parent / "publish.py").read_text(encoding="utf-8")
    m = re.search(r'os\.environ\.get\("IG_API_VERSION", "(v[0-9.]+)"\)', kaynak)
    kontrol("13 IG_API_VERSION varsayilani v27.0 (kaynak) ve ortam yoksa API_VER v27.0",
            m is not None and m.group(1) == "v27.0"
            and ("IG_API_VERSION" in os.environ or P.API_VER == "v27.0"))


for _f in [vaka_0, vaka_1, vaka_2, vaka_3, vaka_4, vaka_5, vaka_6, vaka_7, vaka_7b, vaka_8, vaka_9, vaka_10, vaka_11, vaka_12, vaka_13]:
    try:
        _f()
    except Exception as _e:  # noqa: BLE001  (orn. eski publish.py'de islev yok): vaka FAIL
        kontrol(f"{_f.__name__} calisamadi: {type(_e).__name__}", False)

basarisiz = [a for a, k in SONUC if not k]
print(f"{len(SONUC) - len(basarisiz)}/{len(SONUC)} PASS")
sys.exit(1 if basarisiz else 0)
