#!/usr/bin/env python3
"""dijital_ilan_sirali + dijital_urunler testi: ag KAPALI. Her urun test_dijital_ilan_yayin.py'nin sahte ilanidir; Magaza hepsini tek magazada, tek ve azalan kotayla birlestirir. Drive: sahte rclone.
Kullanim: python3 scripts/etsy/test_dijital_ilan_sirali.py"""
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ.pop("GITHUB_STEP_SUMMARY", None)          # sahte raporlar gercek kosu sayfasina yazilmasin
BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))
_kaynak, _ayrac, _ = (BURASI / "test_dijital_ilan_yayin.py").read_text(encoding="utf-8").partition("\ndurum = lambda d")
assert _ayrac, "test_dijital_ilan_yayin.py bicimi degismis"
_kod = compile(_kaynak, "test_dijital_ilan_yayin.py", "exec")
import dijital_ilan_ac  # noqa: E402
_PLAN, Token_ = copy.deepcopy(dijital_ilan_ac.A.PLAN), dijital_ilan_ac.E.TokenStore          # Token_: gercek anahtar sinifi
ILK, ANLIK, OZEL = "ayniay", ("kapiaskisi", "merkur", "takimyildiz"), "ikitelefon"
SIRA = [ANLIK[0], OZEL, *ANLIK[1:]]
NO = {ILK: 801, ANLIK[0]: 811, OZEL: 812, ANLIK[1]: 813, ANLIK[2]: 814}
GIRDI = ",".join(SIRA)


def dunya(urun, medya):
    """Urunun kendi sahte Etsy'si, plani ve acilmis taslagi -> ad alani. medya: yayinda gorsel ve dosyalar da degisiyor mu."""
    n = {"__file__": str(BURASI / "test_dijital_ilan_yayin.py"), "__name__": "dunya"}
    dijital_ilan_ac.A.PLAN, dijital_ilan_ac.PLAN_KOK = copy.deepcopy(_PLAN), BURASI          # onceki urunun plani kalmasin
    exec(_kod, n)          # noqa: S102
    n["YENI"] = NO[urun]
    if urun == OZEL:
        n["LINK"] += re.findall(r"listing/(\d+)", n["IKI"]["aciklama"])
        n.update(U=n["IKI"], NG=len(n["IKI"]["gorseller"]), ND=0)
    U = n["U"]
    U["baslik"], U["aciklama"] = f"{urun.title()} Kit", f"{urun.title()} set.\n\n" + U["aciklama"]
    n["p"], n["y"] = n["kur"](urun, U, medya, **({"fiyat": 12.49} if urun == OZEL else {}))
    n["z"], n["d"] = n["acik"](urun)
    n["plan_kok"] = n["D"].PLAN_KOK
    return n


DUNYA = {u: dunya(u, u in (ANLIK[0], OZEL)) for u in (ILK, *SIRA)}
N0 = DUNYA[ILK]
D, E, kontrol, HATA, Token = N0["D"], N0["E"], N0["kontrol"], N0["HATA"], N0["Token"]
import dijital_ilan_sirali as S  # noqa: E402
import dijital_urunler as Q  # noqa: E402

assert S.D is D
S.time.sleep = lambda n: None
ILK_Z = {u: copy.deepcopy(DUNYA[u]["z"].__dict__) for u in DUNYA}          # taslaklarin ilk hali: her deneme buradan baslar
D.siparis_hazir = lambda lid: []

ARAC = tempfile.mkdtemp()          # sahte rclone: gdrive:X -> $DRIVE/X. $BOZ dosyasindaki desene uyan yazim basarisiz
Path(ARAC, "rclone").write_text("""#!/bin/bash
yol() { case "$1" in gdrive:*) echo "$DRIVE/${1#gdrive:}" ;; *) echo "$1" ;; esac; }
echo "$*" >> "$DRIVE/LOG"
if [ -s "$DRIVE/BOZ" ] && echo "$*" | grep -qE -f "$DRIVE/BOZ"; then exit 5; fi
S="$(yol "$2")"
case "$1" in
  lsf) ls -p "$S" ;;
  copyto) [ -f "$S" ] || exit 3; H="$(yol "$3")"; mkdir -p "$(dirname "$H")"; cp "$S" "$H" ;;
  copy) [ -d "$S" ] || exit 3; H="$(yol "$3")"; mkdir -p "$H"; cp -r "$S"/. "$H"/ ;;
  *) exit 9 ;; esac
""")
Path(ARAC, "sleep").write_text("#!/bin/bash\nexit 0\n")
[os.chmod(Path(ARAC, a), 0o755) for a in ("rclone", "sleep")]
os.environ["PATH"] = ARAC + ":" + os.environ["PATH"]


class Magaza:
    """Butun urunler tek magazada: ilan no'suna gore dagitir, listeleri birlestirir, her istekte ortak kotayi 1 dusurur."""
    def __init__(self, kota=5000, ilk_aktif=True, once=None):
        self.kota, self.once, self.yazan, self.n = kota, once, [], 0
        self.z = {}
        for u, w in DUNYA.items():
            self.z[u] = w["Etsy_"]()
            self.z[u].__dict__.update(copy.deepcopy(ILK_Z[u]))
        if ilk_aktif:
            y, L = N0["y"], self.z[ILK].ilan[NO[ILK]]
            L.update(state="active", title=y["baslik"], description=y["aciklama"], tags=y["etiketler"])

    def _git(self, ad, yontem, url, a, k):
        self.kota -= 1
        self.n += 1
        m = re.search(r"/listings/(8\d\d)\b", url)
        u = next((x for x, no in NO.items() if m and no == int(m.group(1))), ILK)
        if yontem != "GET":
            self.yazan.append((u, yontem))
        if self.once:
            self.once(self, u, yontem, url)
        z = self.z[u]
        z.kota = max(self.kota, 0)
        if yontem == "GET" and url.endswith("/shops/1/listings"):
            asil = z.ilan
            z.ilan = {i: x for w in self.z.values() for i, x in w.ilan.items()}
            try:
                return getattr(z, ad)(*a, **k)
            finally:
                z.ilan = asil
        return getattr(z, ad)(*a, **k)

    def request(self, method, url, **k):
        return self._git("request", method, url, (method, url), k)

    def post(self, url, **k):
        return self._git("post", "POST", url, (url,), k)

    def hal(self):
        return [self.z[u].ilan[NO[u]]["state"] for u in SIRA]


class Deney:
    """Bir kosunun klasorleri: planlar, _is/<urun>, sahte Drive."""
    def __init__(self, m=None, ilk=None):
        self.m, self.t = m or Magaza(), Path(tempfile.mkdtemp())
        self.plan, self.kok, self.drive = self.t / "plan", self.t / "_is", self.t / "drive"
        [k.mkdir() for k in (self.plan, self.kok, self.drive)]
        for u, w in DUNYA.items():
            for f in w["plan_kok"].glob("*.json"):
                shutil.copy(f, self.plan)
            k = self.kok / u
            k.mkdir()
            if u != ILK:
                (k / "_medya").symlink_to(w["YMEDYA"])
                (k / "_eski").symlink_to(w["MEDYA"])
            shutil.copy(Path(w["d"], "DURUM.json"), k)
        j = self.durum(ILK)
        if self.m.z[ILK].ilan[NO[ILK]]["state"] == "active":
            (self.kok / ILK / "DURUM.json").write_text(json.dumps(dict(j, yayin_deneme=True, yayin_saat=int(time.time()) - 3600) | (ilk or {})))
        self.tur = 0

    def durum(self, u):
        return json.loads((self.kok / u / "DURUM.json").read_text())

    def drive_durum(self, u):
        p = self.drive / f"H_{u}" / "DURUM.json"
        return json.loads(p.read_text()) if p.is_file() else None

    def kos(self, urunler=GIRDI, ilk=ILK, confirm=S.CONFIRM, post=None, token=None):
        self.tur += 1
        self.out = self.t / f"out{self.tur}"
        self.log = []
        D.PLAN_KOK = self.plan
        E.requests.request, E.requests.post, E.TokenStore = self.m.request, post or self.m.post, token or Token
        os.environ.update(DRIVE=str(self.drive), HEDEF_KOK="gdrive:H_", TOKEN_FILE=str(self.t / "ETSY_TOKEN.json"))
        eski, E.log = E.log, self.log.append
        asil = S.on_kontrol

        def olc(*a):
            self.tahmin = asil(*a)
            return self.tahmin
        S.on_kontrol = olc
        try:
            return S.main(["--urunler", urunler, "--ilk", ilk, "--confirm", confirm, "--kok", str(self.kok), "--out", str(self.out)])
        except SystemExit as e:
            return str(e.code)
        finally:
            E.log, S.on_kontrol = eski, asil

    def rapor(self):
        r = json.loads((self.out / "RAPOR.json").read_text())
        return [x["hal"] for x in r["urunler"]], r["neden"]

    def yeni_plan(self, u, **ek):
        f = self.plan / f"dijital_{u}_yeni.json"
        f.write_text(json.dumps(dict(json.loads(f.read_text()), **ek), ensure_ascii=False))


# --- dogru yol
x = Deney(); r = x.kos()
hepsi = all(DUNYA[u]["bitti"](x.m.z[u], DUNYA[u]["p"], DUNYA[u]["y"]) for u in SIRA)
kontrol(f"4 urun (biri siparise ozel, biri gorsel ve dosya degisimli): hepsi yayinda, planla ayni, cikis 0 {r}", r == 0 and hepsi and x.rapor() == ([S.YAYINDA] * 4, ""))
sirasi = [u for i, (u, _) in enumerate(x.m.yazan) if not i or x.m.yazan[i - 1][0] != u]
kontrol("yazimlar girdideki sirayla, urunler ic ice gecmeden; ilk urune ve listede olmayana yazim yok", sirasi == SIRA)
kontrol("her urun icin tek yayin istegi", all(sum(k == (u, "PATCH") for k in x.m.yazan) == 1 for u in SIRA))
kontrol("her urunun durumu Drive'a yazildi", all(x.drive_durum(u) == x.durum(u) and x.durum(u)["yayin_deneme"] for u in SIRA) and x.drive_durum(ILK) is None)
top = x.tahmin
kontrol(f"harcanan istek ({x.m.n}) on_kontrol'un tahmininin altinda ({top}); kota tam tahmin kadarken de hepsi biter", x.m.n < top)
y_ = Deney(Magaza(kota=top + 3 * S.LISTE_ISTEK + E.KOTA_SINIRI + 40)); r = y_.kos()          # 40: ilk urunun okunmasi
kontrol("kota sinirda: parti yarida kalmaz", r == 0 and y_.m.hal() == ["active"] * 4)
y_ = Deney(Magaza(kota=top + 3 * 120 + E.KOTA_SINIRI - 1)); r = str(y_.kos())
kontrol("aradaki beklemelerin hakki (3 x 120) da bastan istenir: eksikse hicbiri baslamaz", "kalan kota" in r and not y_.m.yazan)
x2 = Deney(); r = x2.kos(f"{SIRA[0]},{SIRA[1]}")
r2 = str(x2.kos(f"{SIRA[2]},{SIRA[3]}", ilk=SIRA[0]))
kontrol("sirali yayinlanan urun sonraki partinin ilk urunu olamaz; tek basina yayinlanan yine olur", r == 0 and "tek basina yayinlanmamis" in r2 and x2.m.hal() == ["active", "active", "draft", "draft"] and x2.kos(f"{SIRA[2]},{SIRA[3]}") == 0)
n = len(x.m.yazan)
r = x.kos()
kontrol("ayni kosu yinelenirse hicbir sey yazmaz, yalniz geri okur, PASS", r == 0 and len(x.m.yazan) == n)

# --- ortada sorun: kalanlar baslamaz
def fark(m, u, yontem, url):
    m.z[SIRA[1]].yanlis = dict(title="z")
x = Deney(Magaza(once=fark)); r = x.kos()
kontrol("2. urunde yayindan sonra fark: 1 yayinda, 2 FARK VAR, 3 ve 4 baslamadi", r == 1 and x.rapor()[0] == [S.YAYINDA, S.FARK, S.BASLAMADI, S.BASLAMADI] and x.m.hal() == ["active", "active", "draft", "draft"] and not {u for u, _ in x.m.yazan} & set(SIRA[2:]))
kontrol("... neden ve kalanlarin baslamadigi kosu ekraninda yazar; 2. urunun durumu Drive'da, 3. urununki degil", any("SIRALI YAYIN DURDU" in s for s in x.log) and x.drive_durum(SIRA[1])["yayin_deneme"] and x.drive_durum(SIRA[2]) is None)


def patch_hatasi(kod, islendi, u=SIRA[2]):
    def f(m, *a):
        m.z[u].patch_kod, m.z[u].patch_islendi = kod, islendi
    return f


for kod, islendi, hal in ((400, False, S.YAZILMADI), (500, True, S.BELKI), (500, False, S.BELKI)):
    x = Deney(Magaza(once=patch_hatasi(kod, islendi))); r = x.kos()
    kontrol(f"3. urunde yayin istegi {kod} ({'islendi' if islendi else 'islenmedi'}): {hal}, 4 baslamadi", r == 1 and x.rapor()[0] == [S.YAYINDA, S.YAYINDA, hal, S.BASLAMADI] and x.m.hal()[3] == "draft")
    x.m.once, x.m.z[SIRA[2]].patch_kod, x.m.z[SIRA[2]].patch_islendi = None, 200, True
    n = len([k for k in x.m.yazan if k[0] in SIRA[:2]]); g = len(x.m.z[SIRA[2]].govdeler)
    r = x.kos()          # Serdar'in yeni onayiyla yeni kosu
    kontrol("... yeni kosu kaldigi yerden tamamlar; yayindakilere yazmaz", r == 0 and x.m.hal() == ["active"] * 4 and len([k for k in x.m.yazan if k[0] in SIRA[:2]]) == n and len(x.m.z[SIRA[2]].govdeler) == g + (not islendi))

say = {"n": 0}
def yarim(m, u, yontem, url):
    if u == SIRA[1] and yontem == "POST":
        say["n"] += 1
        if say["n"] == 4:
            raise ConnectionError("koptu")
x = Deney(Magaza(once=yarim)); r = x.kos()
kontrol("2. urunun gorselleri yuklenirken ag kopar: yarim urun yayina girmez, kalanlar baslamaz", r == 1 and x.rapor()[0] == [S.YAYINDA, S.YAZILMADI, S.BASLAMADI, S.BASLAMADI] and x.m.hal() == ["active", "draft", "draft", "draft"])
kontrol("... yayin istegi gitmeyen urunde sirali isareti kalmaz", "sirali" not in x.durum(SIRA[1]) and x.durum(SIRA[0])["sirali"])
kontrol("... yarim degisimin kaydi Drive'da", x.drive_durum(SIRA[1])["degisim"]["tamam"] is False if "tamam" in x.drive_durum(SIRA[1])["degisim"] else bool(x.drive_durum(SIRA[1])["degisim"]))
r = x.kos()
kontrol("... yeni kosu yarim urunu tamamlar, kalanlari yayinlar", r == 0 and all(DUNYA[u]["bitti"](x.m.z[u], DUNYA[u]["p"], DUNYA[u]["y"]) for u in SIRA))


def kapat(m, u, yontem, url):
    if u == SIRA[1] and yontem == "POST":
        m.z[u].ilan[NO[u]]["state"] = "active"
x = Deney(Magaza(once=kapat)); r = x.kos()
kontrol("2. urun degisirken kendiliginden yayina cikarsa: yayin istegi yok, kalanlar baslamaz, YARIM ILAN alarmi", r == 1 and not x.m.z[SIRA[1]].govdeler and x.m.hal()[2:] == ["draft", "draft"] and any("YARIM ILAN" in s for s in x.log) and x.rapor()[0] == [S.YAYINDA, S.BELKI, S.BASLAMADI, S.BASLAMADI])

# --- Etsy'nin ilan sayaci yayindan sonra geri kalir (31 Ara 2026: 285 ilan / sayac 284)
def sayac(tur, fark=-1, urun=SIRA[0]):
    """urun yayina girince active sayaci `tur` okuma boyunca `fark` kadar yanlis"""
    h = {"basla": False, "kalan": tur}

    def f(m, u, yontem, url):
        if u == urun and yontem == "PATCH":
            h["basla"] = True
        liste = yontem == "GET" and url.endswith("/shops/1/listings")
        if liste and h["basla"]:
            m.z[ILK].kesik = fark if h["kalan"] > 0 else 0
            h["kalan"] -= 1
    return f


uyku = []; S.time.sleep = uyku.append
x = Deney(Magaza(once=sayac(3))); r = x.kos()
kontrol(f"sayac bir sure geri kalir: beklenir, dort urun de yayinlanir ({uyku.count(S.LISTE_ARA)} bekleme)", r == 0 and x.m.hal() == ["active"] * 4 and any("bekleniyor" in s and "kesik okundu" in s for s in x.log) and uyku.count(S.LISTE_ARA) >= 4)
for fark in (-1, 1):
    uyku.clear(); x = Deney(Magaza(once=sayac(10 ** 6, fark))); r = x.kos(); hal, neden = x.rapor()
    kontrol(f"sayac hic oturmaz ({fark:+d}): sinirli beklenir, 1 yayinda, kalanlara yazim yok", r == 1 and hal == [S.YAYINDA] + [S.BASLAMADI] * 3 and "oturmadi" in neden and uyku.count(S.LISTE_ARA) == S.LISTE_TUR - 1 and not {u for u, _ in x.m.yazan} & set(SIRA[1:]))


def gidip_gelen(m, u, yontem, url, h={"n": 0, "basla": False}):          # bir tur temiz, bir tur kesik
    h["basla"] = h["basla"] or (u, yontem) == (SIRA[0], "PATCH")
    if yontem == "GET" and url.endswith("/shops/1/listings") and h["basla"]:
        m.z[ILK].kesik = -1 if h["n"] % 6 == 5 else 0          # temiz tur 5 durum okur, sonraki turun ilk okumasi kesik
        h["n"] += 1
x = Deney(Magaza(once=gidip_gelen)); r = x.kos()
kontrol("sayac gidip gelirse (ust uste iki temiz tur yok): kalanlar baslamaz", r == 1 and x.rapor()[0] == [S.YAYINDA] + [S.BASLAMADI] * 3 and "oturmadi" in x.rapor()[1] and any("temiz" in s for s in x.log))


def bekle_kota(m, u, yontem, url, asil=sayac(10 ** 6)):          # beklerken hak biter
    asil(m, u, yontem, url)
    if m.z[ILK].kesik:
        m.kota = min(m.kota, 14)
x = Deney(Magaza(once=bekle_kota)); r = x.kos()
kontrol(f"beklerken hak biterse: taban durdurur, kalanlar baslamaz ({x.rapor()[1][:80]})", r == 1 and x.rapor()[0] == [S.YAYINDA] + [S.BASLAMADI] * 3 and "oturmadi" not in x.rapor()[1] and x.m.kota >= E.KOTA_SINIRI - 1)
def kopuk(m, u, yontem, url, asil=sayac(1)):
    asil(m, u, yontem, url)
    if m.z[ILK].kesik:
        raise ConnectionError("koptu")
x = Deney(Magaza(once=kopuk)); r = x.kos()
kontrol("beklerken ag koparsa kalanlar baslamaz", r == 1 and x.rapor()[0] == [S.YAYINDA] + [S.BASLAMADI] * 3)
S.time.sleep = lambda n: None

# --- hak
x = Deney(Magaza(kota=700)); r = str(x.kos())
kontrol(f"baslangicta hak hepsine yetmiyorsa hicbiri baslamaz ({r[:60]})", "kalan kota" in r and not x.m.yazan)


def kota_dus(m, u, yontem, url):          # baska bir is ayni anda hakki bitirdi
    if u == SIRA[1] and yontem == "PATCH":
        m.kota = 60
x = Deney(Magaza(once=kota_dus)); r = x.kos(); hal = x.rapor()[0]
kontrol(f"ortada hak biterse: yayindaki 2 urun tam, 3 yazilmadan durur, 4 baslamaz ({x.rapor()[1][:70]})", r == 1 and hal == [S.YAYINDA, S.YAYINDA, S.YAZILMADI, S.BASLAMADI] and "kalan kota" in x.rapor()[1] and not {u for u, _ in x.m.yazan} & set(SIRA[2:]))
kontrol("kota tabani 10", E.KOTA_SINIRI == 10)

# --- Drive ve sure
x = Deney(); (x.drive / "BOZ").write_text(f"H_{SIRA[0]}/DURUM.json\n"); r = x.kos()
kontrol("yayin temiz ama durum Drive'a yazilamadi: kalanlar baslamaz, durum logda", r == 1 and x.rapor()[0] == [S.YAYINDA] + [S.BASLAMADI] * 3 and "Drive'a yazilamadi" in x.rapor()[1] and any('"listing_id"' in s for s in x.log))
x = Deney(); (x.t / "ETSY_TOKEN.json").write_text("{}"); (x.t / "ETSY_TOKEN.json.updated").write_text(""); (x.drive / "BOZ").write_text("ETSY_TOKEN\n"); r = x.kos()
kontrol("yenilenen anahtar Drive'a yazilamadi: kalanlar baslamaz", r == 1 and x.rapor()[0] == [S.YAYINDA] + [S.BASLAMADI] * 3)
t_ = iter([0, 0, 0, S.AZAMI_DK * 60 + 1]); S.saat = lambda: next(t_)
x = Deney(); r = x.kos(); S.saat = time.monotonic
kontrol("sure dolunca yeni urun baslamaz", r == 1 and x.rapor()[0] == [S.YAYINDA] * 2 + [S.BASLAMADI] * 2 and "dakika doldu" in x.rapor()[1])

x = Deney(); jeton = x.t / "ETSY_TOKEN.json"; yenileme = []
jeton.write_text(json.dumps(dict(keystring="k", shared_secret="s", access_token="a0", refresh_token="r0", obtained_at="2020-01-01 00:00:00", expires_in=3600)))


def post_(url, **k):
    if url != E.TOKEN_URL:
        return x.m.post(url, **k)
    assert k["data"]["refresh_token"] == f"r{len(yenileme)}", "eski anahtar yeniden kullanildi"
    yenileme.append(1)
    return N0["Yanit"](dict(access_token=f"a{len(yenileme)}", refresh_token=f"r{len(yenileme)}", expires_in=1), 5000)          # hemen eskir: her urun yeniden yeniler


r = x.kos(post=post_, token=Token_)
kontrol(f"anahtar urunler arasinda yenilenir ({len(yenileme)} kez): hep son anahtar kullanilir ve Drive'a yazilir", r == 0 and len(yenileme) >= 5 and json.loads((x.drive / "ASTROLOVE/TEMP/ETSY_TOKEN.json").read_text())["refresh_token"] == f"r{len(yenileme)}")

# --- baslamadan durduran kapilar: biri bile eksikse hicbir urune yazilmaz
def dur(ad, soz, boz=None, m=None, istek=False, **k):
    x = Deney(m)
    if boz:
        boz(x)
    r = str(x.kos(**k))
    kontrol(f"{ad} -> DUR, yazim yok{'' if istek else ', Etsy istegi yok'}", soz in r and not x.m.yazan and (istek or not x.m.n))


son = SIRA[-1]
dur("son urunde Serdar'in sozu yok", "yayin sozu yok", lambda x: x.yeni_plan(son, yayin=dict(onay="", eksik=[])))
dur("son urunde onay Merkez'in", "yayin sozu yok", lambda x: x.yeni_plan(son, yayin=dict(onay='Merkez 24 Ara 2026 10:00: "yayinla"', eksik=[])))
dur("son urunde eksik is var", "yayin sozu yok", lambda x: x.yeni_plan(son, yayin=dict(onay=N0["ONAY"], eksik=["kapak"])))
dur("son urunun yayin dosyasi yok", "", lambda x: (x.plan / f"dijital_{son}_yeni.json").unlink())
dur("son urunde indirme cumlesi yok", "indirme cumlesi", lambda x: x.yeni_plan(son, aciklama=DUNYA[son]["p"]["aciklama"]))
dur("son urunde yasak ifade", "yasak", lambda x: x.yeni_plan(son, baslik="Premium kit"))
dur("son urunun taslagi acilmamis", "taslak acilmamis", lambda x: (x.kok / son / "DURUM.json").write_text("{}"))
dur("iki urun ayni ilani gosteriyor", "ayni ilani", lambda x: shutil.copy(x.kok / SIRA[0] / "DURUM.json", x.kok / son / "DURUM.json"))


def dosya_boz(x):
    k = x.kok / SIRA[0] / "_medya"
    k.unlink(); shutil.copytree(DUNYA[SIRA[0]]["YMEDYA"], k); (k / DUNYA[SIRA[0]]["y"]["gorseller"][-1]["dosya"]).write_bytes(b"x")


dur("indirilen dosya onaylanandan farkli", "onaylanandan farkli", dosya_boz)
D.siparis_hazir = lambda lid: ["siparis anahtari kapali"] if str(lid) == str(NO[OZEL]) else []
dur("siparise ozel urunun siparis yolu kapali", "siparis sistemi hazir degil")
D.siparis_hazir = lambda lid: []
dur("confirm yanlis", S.CONFIRM, confirm=D.CONFIRM_YAYIN)
for ad, soz, k in (("5 urun", "2-4", dict(urunler=GIRDI + ",tutulma")), ("tek urun", "2-4", dict(urunler=SIRA[0])), ("ayni urun iki kez", "farkli", dict(urunler=f"{SIRA[0]},{SIRA[0]}")), ("listede olmayan urun", "listede olmayan", dict(urunler=SIRA[0] + ",olmayanurun")),
                   ("ilk urun de listede", "ilk urun", dict(urunler=f"{ILK},{SIRA[0]}")), ("ilk urun taninmiyor", "listede olmayan", dict(ilk="olmayanurun")), ("boslukla yazilmis liste", "bosluksuz", dict(urunler=GIRDI.replace(",", ", "))), ("bos liste", "bosluksuz", dict(urunler=""))):
    dur(ad, soz, **k)
ILK_YOK = "tek basina yayinlanmamis"
dur("ilk urun hala taslak", ILK_YOK, m=Magaza(ilk_aktif=False))
dur("ilk urunun yayin istegi gitmis ama ilan yayinda degil", "yayinda ve plandaki gibi degil", lambda x: x.m.z[ILK].ilan[NO[ILK]].update(state="inactive"), istek=True)
for ad, ek in {"12 saatten eski": dict(yayin_saat=int(time.time()) - S.ILK_SAAT * 3600 - 60), "saati yok (eski kosu)": dict(yayin_saat=None), "saati gelecekte": dict(yayin_saat=int(time.time()) + 9999), "bu aracla yayinlanmis": dict(sirali=int(time.time()) - 3700)}.items():
    x = Deney(ilk=ek); r = str(x.kos())
    kontrol(f"ilk urunun yayini {ad} -> DUR, Etsy istegi yok", ILK_YOK in r and not x.m.n)
bozuk = Magaza(); bozuk.z[ILK].ilan[NO[ILK]]["title"] = "z"
dur("ilk urunun canli basligi plandakinden farkli", "yayinda ve plandaki gibi degil", m=bozuk, istek=True)
x = Deney(ilk=dict(sirali=int(time.time()) - 6 * 3600))
kontrol("kesilen eski kosudan kalan isaret, sonradan tek basina yayinlanan urunu ilk olmaktan cikarmaz", x.kos() == 0)
x = Deney(); f = x.kok / SIRA[0] / "DURUM.json"; f.write_text(json.dumps(dict(x.durum(SIRA[0]), yayin_deneme=True, yayin_saat=int(time.time()) - 30 * 3600)))
r = x.kos(f"{SIRA[0]},{SIRA[1]}"); r2 = str(x.kos(f"{SIRA[2]},{SIRA[3]}", ilk=SIRA[0]))
kontrol("onceki istegi belirsiz kalmis taslak bu aracla yayinlanirsa yine isaretlenir, ilk olamaz", r == 0 and ILK_YOK in r2)
kontrol("isaretin suresi is akisinin suresi kadar", f"timeout-minutes: {S.IS_DK} " in (BURASI.parents[1] / ".github/workflows/dijital-ilan-sirali.yml").read_text(encoding="utf-8"))
x = Deney(); (x.t / "out1" / SIRA[0]).mkdir(parents=True); r = x.kos()
kontrol("urunun cikti klasoru zaten varsa yazmadan durur", r == 1 and not x.m.yazan)

# --- liste ve onay oncesi tablo
L = json.loads((BURASI / "dijital_urunler.json").read_text(encoding="utf-8"))["urunler"]
kontrol("listedeki her urunun plani var ve turu okunuyor", all((BURASI / f"dijital_{u}.json").is_file() and Q.tur(u) in ("ozel", "anlik") for u in L))
for ad, icerik in {"tekrarli": ["a", "a"], "buyuk harf": ["Ab"], "bos": [], "yol": ["a/b"]}.items():
    f = Path(tempfile.mkdtemp(), "l.json"); f.write_text(json.dumps(dict(urunler=icerik)))
    try:
        Q.liste_oku(f); r = ""
    except SystemExit as e:
        r = str(e)
    kontrol(f"urun listesi {ad} -> DUR", r.startswith("DUR"))
x = Deney(); D.PLAN_KOK = x.plan; ozet = Path(tempfile.mkdtemp(), "ozet.md"); os.environ["GITHUB_STEP_SUMMARY"] = str(ozet)
r = Q.main(["goster", "--urunler", GIRDI, "--ilk", ILK]); m_ = ozet.read_text(); os.environ.pop("GITHUB_STEP_SUMMARY")
kontrol("onay oncesi tablo: 4 urunun adi, yeni basligi, yeni fiyati ve Serdar'in sozu", r == 0 and all(f"| {i} | {u} | {DUNYA[u]['y']['baslik']} | {12.49 if u == OZEL else DUNYA[u]['p']['fiyat']} USD | {N0['ONAY']} |" in m_ for i, u in enumerate(SIRA, 1)))

# --- is akisi: adimlarin kabugu sahte rclone ile
import yaml  # noqa: E402
KOK = BURASI.parents[1]
W = yaml.safe_load((KOK / ".github/workflows/dijital-ilan-sirali.yml").read_text(encoding="utf-8"))
IS = W["jobs"]["dijital-ilan-sirali"]
adim = lambda bas: next(s for s in IS["steps"] if s.get("name", "").startswith(bas))["run"]          # noqa: E731
kontrol("is akisi: urun adlari kosu adinda, liste isi sirsiz ve kapidan bagimsiz", "inputs.urunler" in W["run-name"] and "secrets" not in json.dumps(W["jobs"]["liste"]) and "needs" not in W["jobs"]["liste"] and IS["needs"] == "serdar-onay")
adlar = [s.get("name", s.get("uses", "")) for s in IS["steps"]]
yer = lambda bas: next(i for i, a in enumerate(adlar) if a.startswith(bas))          # noqa: E731
kontrol("is akisi sirasi: girdi kapisi, test, indirme, kilit, anahtar, yayin, geri yazim", [yer(a) for a in ("Girdi", "Kurulum", "rclone.conf", "Etsy kilidi", "Token", "Sirali yayin", "Durumlar")] == sorted(yer(a) for a in ("Girdi", "Kurulum", "rclone.conf", "Etsy kilidi", "Token", "Sirali yayin", "Durumlar")))


def kabuk(bas, t, **ek):
    return subprocess.run(["bash", "-e", "-c", adim(bas)], cwd=t, capture_output=True, text=True, env=dict(PATH=os.environ["PATH"], HOME=str(t / "ev"), DRIVE=str(t / "drive"), GITHUB_ENV=str(t / "env"), RCLONE_CONF_B64="eA==", URUNLER="kapiaskisi,ikitelefon", ILK="merkur", MOD="yayin", HEDEF_KOK=IS["env"]["HEDEF_KOK"],
                                                                                                           CONFIRM=S.CONFIRM, REF="refs/heads/main", GITHUB_RUN_ID="5", GITHUB_RUN_ATTEMPT="1", **{}) | ek)


t = Path(tempfile.mkdtemp())
kontrol("girdi kapisi: dogru girdi gecer; dal, soz, tek urun, 5 urun, yabanci karakter durur", kabuk("Girdi", t).returncode == 0 and all(kabuk("Girdi", t, **k).returncode == 1 for k in (dict(REF="refs/heads/x"), dict(CONFIRM="x"), dict(URUNLER="a"), dict(URUNLER="a,b,c,d,e"), dict(URUNLER="a,b;ls"), dict(URUNLER=""), dict(ILK=""), dict(ILK="../a"))))
(t / "drive").mkdir(); (t / "scripts").symlink_to(KOK / "scripts")
for a, b in {"kapiaskisi/GORSEL/1.jpg": "a", "kapiaskisi/DOSYA/x.zip.parca0": "1", "kapiaskisi/DOSYA/x.zip.parca1": "2", "kapiaskisi/YENI/GORSEL/1.jpg": "A", "ikitelefon/GORSEL/1.jpg": "b", "merkur/GORSEL/1.jpg": "m", **{f"{u}/DURUM.json": json.dumps(dict(listing_id=u)) for u in ("kapiaskisi", "ikitelefon", "merkur", "tutulma")}}.items():
    q = t / "drive/ASTROLOVE/TEMP" / f"DIJITAL_ILAN_{a}"; q.parent.mkdir(parents=True, exist_ok=True); q.write_text(b)
(t / "drive/ASTROLOVE/TEMP/ETSY_TOKEN.json").write_text('{"access_token": "gizlianahtar12345", "refresh_token": "gizliyenileme12345"}')
r = kabuk("rclone.conf", t)
oku_ = lambda *k: {q.name: q.read_text() for q in sorted((t / "_is").joinpath(*k).glob("*"))}          # noqa: E731
kontrol(f"indirme: her urun kendi klasorunde, yeni gorsel ustte, eski yedekte {r.stderr[-200:]}", r.returncode == 0 and oku_("kapiaskisi", "_medya")["1.jpg"] == "A" and oku_("kapiaskisi", "_medya")["x.zip"] == "12" and oku_("kapiaskisi", "_eski")["1.jpg"] == "a" and oku_("ikitelefon", "_medya") == {"1.jpg": "b"} and not (t / "_medya").exists())
r = kabuk("Token", t)
kontrol("durumlar kilitten sonra iner; listede olmayan urunun durumu inmez", r.returncode == 0 and all(json.loads((t / f"_is/{u}/DURUM.json").read_text())["listing_id"] == u for u in ("kapiaskisi", "ikitelefon", "merkur")) and not (t / "_is/tutulma").exists())
kontrol("bir urunun durumu yoksa is baslamadan durur", kabuk("Token", t, URUNLER="kapiaskisi,bulusma").returncode != 0)
(t / "_is/kapiaskisi/DURUM.json").write_text('{"yayin_deneme": true}'); (t / "_is/ikitelefon/DURUM.json").write_text('{"dokunulmadi": 1}'); (t / "_out/kapiaskisi").mkdir(parents=True); (t / "_out/kapiaskisi/YAYIN.json").write_text("{}"); (t / "_out/RAPOR.json").write_text("{}")
yedek = t.parent / (t.name + "_y"); shutil.copytree(t, yedek, symlinks=True)
r = kabuk("Durumlar", t); T_ = t / "drive/ASTROLOVE/TEMP"
kontrol(f"son adim: baslayan urunun durumu ve ciktilar Drive'da; baslamayana dokunmaz; anahtar silinir {r.stdout[-200:]}{r.stderr[-200:]}", r.returncode == 0 and "yayin_deneme" in (T_ / "DIJITAL_ILAN_kapiaskisi/DURUM.json").read_text() and "dokunulmadi" not in (T_ / "DIJITAL_ILAN_ikitelefon/DURUM.json").read_text() and (T_ / "DIJITAL_ILAN_SIRALI/5_1/RAPOR.json").is_file() and not (t / "_work").exists())
(yedek / "_out/RAPOR.json").write_text("gizlianahtar12345"); r = kabuk("Durumlar", yedek)
kontrol("son adim: ciktida anahtar varsa Drive'a gitmez, is kirmizi; durum yine yazilir", r.returncode == 1 and not (yedek / "drive/ASTROLOVE/TEMP/DIJITAL_ILAN_SIRALI").exists() and "yayin_deneme" in (yedek / "drive/ASTROLOVE/TEMP/DIJITAL_ILAN_kapiaskisi/DURUM.json").read_text())

print(f"\n{'FAIL ' + str(HATA) if HATA else 'HEPSI PASS'}")
sys.exit(1 if HATA else 0)
