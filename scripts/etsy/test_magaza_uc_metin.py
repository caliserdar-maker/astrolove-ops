#!/usr/bin/env python3
"""magaza_uc_metin sahte magaza testi (ag yok, rclone yok). Gercek ESKI sha'lar ayrica denetlenir; kosularda sahte metinden kurulur."""
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import urllib.request


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok
urllib.request.urlopen = _ag_yok
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import magaza_uc_metin as m  # noqa: E402

ESKI = {"title": "Old one, we don't stop", "sale_message": "Old thanks.\n\nWe don't stop."}
DUYURU = "Serdar&#39;s own\r\nannouncement"   # arac gondermez; ayni kalmali
ASIL = dict(m.ALAN)
YENI = {a: (m.KLASOR / f"{a}.txt").read_text(encoding="utf-8").strip() for a in ASIL}
API = lambda t: t.replace("\n", "\r\n").replace("'", "&#39;")  # noqa: E731  Etsy'nin dondurdugu bicim


class Magaza:
    def __init__(self, shop, kota=500, donus=API, bozan="", hata="", atla=""):
        self.ilk, self.shop, self.remaining, self.donus, self.bozan, self.hata, self.puts, self.gets, self.atla = dict(shop), dict(shop), kota, donus, bozan, hata, [], 0, atla

    def get(self, path):
        self.gets += 1
        if self.hata == "get2" and self.puts:
            raise ConnectionError("koptu")
        return dict(self.shop)

    def put(self, path, data):
        assert path == "/shops/1", path
        self.puts.append(dict(data))
        if self.hata == "put":
            raise TimeoutError("zaman asimi")
        if self.hata == "kota":
            raise SystemExit("DUR: YAZIM KILIDI: x")
        if self.hata == "http":
            raise SystemExit("HATA: PUT /shops/1 -> 400: x")
        self.shop.update({k: self.donus(v) for k, v in data.items() if k != self.atla})
        if self.bozan:
            self.shop[self.bozan] = {"is_vacation": True, "num_favorers": 6, "languages": ["fr"], "policy_welcome": ""}.get(self.bozan, "degisti")


class Store:
    def __init__(self, *a):
        pass

    def needs_refresh(self):
        return False


def kos(mod, shop, confirm=None, uzak="gdrive:X", yedek=None, sonra=None, rclone=0, **k):
    api, cagri = Magaza({"announcement": DUYURU, "digital_sale_message": "d", "policy_refunds": "p", "shop_id": 1, "is_vacation": False, "num_favorers": 5, "icon_url_fullxfull": "a", "languages": ["en-US"], "policy_welcome": None, **shop}, **k), []
    ilk = dict(api.shop)

    def sahte_run(cmd, check=False, timeout=None):
        assert cmd[:2] == ["rclone", "copyto"] and pathlib.Path(cmd[2]).is_file(), cmd
        assert not (api.puts and cmd[-1].endswith("YEDEK_ESKI.json")), "yedek PUT'tan sonra yuklendi"
        assert check is True, "rclone hatasi yutulur"
        d = json.loads(pathlib.Path(cmd[2]).read_text(encoding="utf-8"))
        assert d == (ilk if cmd[-1].endswith("YEDEK_ESKI.json") else api.shop), "yuklenen dosyanin icerigi yanlis"
        cagri.append(cmd)
        if rclone:
            raise subprocess.CalledProcessError(rclone, cmd)
    m.Etsy, m.TokenStore, m.subprocess.run = (lambda s: api), Store, sahte_run
    out = tempfile.mkdtemp()
    sys.argv = ["x", "--mod", mod, "--out", out, "--uzak", uzak, "--confirm", m.ONAY[mod] if confirm is None else confirm]
    if yedek is not None:
        p = pathlib.Path(out) / "y.json"
        p.write_text(json.dumps(yedek), encoding="utf-8")
        sys.argv += ["--yedek", str(p)]
    if sonra is not None:
        p = pathlib.Path(out) / "s.json"
        p.write_text(json.dumps(sonra), encoding="utf-8")
        sys.argv += ["--sonra", str(p)]
    try:
        m.main()
        kod = 0
    except SystemExit as e:
        kod = e.code
    return kod, api, cagri, pathlib.Path(out)


def main():
    os.environ.update(ETSY_SHOP_ID="1", TOKEN_FILE="/dev/null")
    s = []
    s.append(("onayli dosyalar koddaki sha256 ile ayni", all(m.sha(YENI[a]) == ASIL[a][1] for a in ASIL)))
    eski_mesaj = (m.KLASOR.parent / "UC_METIN_20261224" / "sale_message.txt").read_text(encoding="utf-8")
    s.append(("eski sha256'lar 24 Ara canli metinleriyle ayni", ASIL["sale_message"][0] == m.sha(eski_mesaj) and ASIL["title"][0] == m.sha("78 Original Designs for Every Zodiac Couple")))
    m.ALAN = {a: (m.sha(ESKI[a]), y) for a, (_, y) in ASIL.items()}
    canli = {a: API(t) for a, t in ESKI.items()}
    yeni_canli = {a: API(t) for a, t in YENI.items()}
    tam = {"announcement": DUYURU, "digital_sale_message": "d", "policy_refunds": "p", "shop_id": 1, "is_vacation": False, "languages": ["en-US"], **canli}

    kod, api, c, out = kos("kontrol", canli)
    s.append(("kontrol: yazmaz, 1 istek", kod == 0 and not api.puts and api.gets == 1 and not c))
    kod, api, c, out = kos("yaz", canli)
    s.append(("yaz: PASS, tek PUT, yalniz baslik + mesaj; duyuru ayni", kod == 0 and api.puts == [YENI] and set(YENI) == {"title", "sale_message"} and api.shop["announcement"] == DUYURU))
    s.append(("yaz: yedek eski metin ve Drive'a PUT'tan once", {k: v for k, v in json.loads((out / "ONCE.json").read_text()).items() if k in canli} == canli
              and json.loads((out / "ONCE.json").read_text())["policy_refunds"] == "p"
              and [x[-1] for x in c] == ["gdrive:X/YEDEK_ESKI.json", "gdrive:X/SONRA.json"]))
    for ad, kw in (("confirm yanlis", {"confirm": "X"}), ("kota 11", {"kota": 11}), ("kota okunamadi", {"kota": None}),
                   ("yedek yuklenemedi", {"rclone": 1}), ("uzak yok", {"uzak": ""})):
        kod, api, c, _ = kos("yaz", canli, **kw)
        s.append((f"yaz: {ad} -> DUR, PUT yok", kod == 3 and not api.puts))
    for a in ASIL:
        kod, api, c, _ = kos("yaz", {**canli, a: "elle degismis"})
        s.append((f"yaz: canli {a} baska -> DUR", kod == 3 and not api.puts))
        kod, api, c, _ = kos("yaz", {**canli, a: yeni_canli[a]})
        s.append((f"yaz: {a} zaten yeni -> DUR", kod == 3 and not api.puts))
    kod, api, c, _ = kos("yaz", canli, donus=lambda v: v[:-1])
    s.append(("yaz: Etsy metni kesti -> FAIL", kod == 2 and len(api.puts) == 1))
    kod, api, c, _ = kos("yaz", canli, bozan="policy_refunds")
    s.append(("yaz: baska alan degisti -> FAIL", kod == 2))
    for x in ("announcement", "digital_sale_message"):
        kod, api, c, out = kos("yaz", canli, bozan=x)
        elle = out / f"ELLE_GERI_{x}.txt"
        s.append((f"yaz: {x} degisti -> FAIL, onceki metin elle geri icin yazildi", kod == 2 and elle.is_file() and elle.read_bytes() == m.norm(api.ilk[x]).encode("utf-8")))
    kod, api, c, _ = kos("yaz", canli, bozan="is_vacation")
    s.append(("yaz: ayar alani degisti -> FAIL", kod == 2))
    kod, api, c, _ = kos("yaz", canli, bozan="languages")
    s.append(("yaz: liste alani degisti -> FAIL", kod == 2))
    kod, api, c, _ = kos("yaz", canli, hata="http")
    s.append(("yaz: PUT HTTP hatasi -> belirsiz, HATA 1", kod == 1))
    kod, api, c, out = kos("geri", {**yeni_canli, "policy_refunds": "bozuk"}, yedek=tam)
    s.append(("geri: obur alan yedekten farkli kaldi -> FAIL, elle geri dosyasi yazilmaz", kod == 2 and not list(out.glob("ELLE_GERI_*"))))
    for x in ("icon_url_fullxfull", "num_favorers", "policy_welcome"):
        kod, api, c, _ = kos("yaz", canli, bozan=x)
        s.append((f"yaz: {x} degisti -> yine PASS", kod == 0))
    kod, api, c, _ = kos("yaz", canli, hata="kota")
    s.append(("yaz: istek gonderilmeden durdu -> DUR 3", kod == 3))
    kod, api, c, _ = kos("yaz", canli, atla="sale_message")
    yarim = dict(api.shop)
    s.append(("yaz: bir alan yazilmadi -> FAIL", kod == 2))
    kod, api, c, _ = kos("geri", yarim, yedek=tam)
    s.append(("geri: yarim yazimdan sonra calisir", kod == 0 and api.puts == [ESKI]))
    kesik = {**yeni_canli, "sale_message": yeni_canli["sale_message"][:40]}
    kod, api, c, _ = kos("geri", kesik, yedek=tam, sonra=kesik)
    s.append(("geri: Etsy'nin kestigi kendi metnimiz -> calisir", kod == 0 and api.puts == [ESKI]))
    kod, api, c, _ = kos("geri", kesik, yedek=tam, sonra=yeni_canli)
    s.append(("geri: baskasinin yazdigi metin -> DUR", kod == 3 and not api.puts))
    for h in ("put", "get2"):
        kod, api, c, _ = kos("yaz", canli, hata=h)
        s.append((f"yaz: {h} hatasi -> HATA 1, ikinci PUT yok", kod == 1 and len(api.puts) == 1))
    sakla = m.KLASOR
    m.KLASOR = pathlib.Path(tempfile.mkdtemp())
    for a in ASIL:
        (m.KLASOR / f"{a}.txt").write_text(YENI[a] + " x", encoding="utf-8")
    kod, api, c, _ = kos("yaz", canli)
    s.append(("yaz: dosya onayli metin degil -> DUR, istek yok", kod == 3 and not api.gets))
    uzun = "Zodiac " * 8
    for ad, t in (("56 karakter", uzun.strip() + "s"), ("iki satir", "Zodiac\nPosters"), ("uzun tire", "Zodiac \u2014 Posters"), ("Art'siz marka", "AstroLove Posters")):
        (m.KLASOR / "sale_message.txt").write_text(YENI["sale_message"], encoding="utf-8")
        (m.KLASOR / "title.txt").write_text(t, encoding="utf-8")
        alan, m.ALAN = m.ALAN, {**m.ALAN, "title": (m.ALAN["title"][0], m.sha(t))}
        kod, api, c, _ = kos("yaz", canli)
        m.ALAN = alan
        s.append((f"yaz: baslik {ad} -> DUR, istek yok", kod == 3 and not api.gets and (ad != "56 karakter" or len(t) == 56)))
    m.KLASOR = sakla
    kod, api, c, _ = kos("geri", yeni_canli, yedek=tam)
    s.append(("geri: PASS, eski metinler", kod == 0 and api.puts == [ESKI]))
    kod, api, c, _ = kos("geri", yeni_canli, yedek={**canli, "sale_message": "x"})
    s.append(("geri: yedek bozuk -> DUR", kod == 3 and not api.puts))
    kod, api, c, _ = kos("geri", yeni_canli)
    s.append(("geri: yedek yok -> DUR", kod == 3 and not api.puts))
    kod, api, c, _ = kos("geri", canli, yedek=tam)
    s.append(("geri: canli zaten eski -> DUR", kod == 3 and not api.puts))
    try:
        m.yaz(Magaza({}), 1, {"announcement": "Printed by Printful."})
        kapi = False
    except SystemExit:
        kapi = True
    s.append(("yasak ifade kapisi (ENGEL) PUT'tan once durdurur", kapi))
    for ad, t in (("cumle icinde kisi adi", "Written by Lena."), ("imzaya benzer satir", "Lena & Serdar!"), ("premium", "A premium print.")):
        try:
            m.yasak_kapisi({"sale_message": f"Hi.\n{t}\nLena & Serdar"})
            kapi = False
        except SystemExit:
            kapi = True
        s.append((f"yasak ifade kapisi: {ad} -> durur", kapi))
    for ad, ok in s:
        print(("PASS " if ok else "FAIL ") + ad)
    n = sum(ok for _, ok in s)
    print(f"magaza_uc_metin testleri: {n}/{len(s)} PASS")
    sys.exit(0 if n == len(s) else 1)


if __name__ == "__main__":
    main()
