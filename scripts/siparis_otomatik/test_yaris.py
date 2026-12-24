#!/usr/bin/env python3
"""sahiplen.yaris(): ayni siparisi ayni anda isteyen kosulardan TAM BIRI uretir (23 Ara 2026). Ag YOK.
1. MODEL (surec yok): Drive ve GitHub bellekte, gercek main() kosar.
Zamana guvenilmez: kosularin her Drive / GitHub adimi bir siralayicidan gecer, 2 kosuda BUTUN siralar, 3 ve 4 kosuda rastgele siralar denenir. Beklemeler
sifir sayilir (en kotu durum); yalniz degisiklik bekleyen yoklama durdurulur. Bir kosunun herhangi bir adimda olmesi de denenir. Mutasyonlar bilinen FAIL.
2. SUREC: gercek betik ayri sureclerde, gercek Drive gibi davranan sahte rclone ile (ayni adli iki dosya olusabilir, yeni dosya listede gec gorunur)."""
import functools
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.update(GITHUB_REPOSITORY="sahte/depo", GITHUB_RUN_ID="0")
os.environ.pop("GITHUB_ENV", None)
os.environ.pop("GITHUB_RUN_ATTEMPT", None)
KAYNAK = (Path(__file__).resolve().parent / "sahiplen.py").read_text(encoding="utf-8")
IZ = "a" * 16


class Oldu(BaseException):
    """kosu yarida oldu (runner kapandi)"""


@functools.lru_cache(maxsize=None)
def derle(kaynak):
    return compile(kaynak, "sahiplen_model", "exec")


class Dunya:
    """secim(secenekler, onceki) -> siradaki kosu. Ayni anda yalniz bir kosu bir adim atar."""

    def __init__(self, kaynak, kosular, secim, olum=None):
        self.dosya, self.durum, self.bitti, self.rc, self.surum = set(), None, set(), {}, 0
        self.kosular, self.secim, self.olum, self.adim_no = kosular, secim, olum, {k: 0 for k in kosular}
        self.gordu, self.bekler, self.onceki = {}, set(), set()
        self.kapi = {k: threading.Semaphore(0) for k in kosular}
        self.don = threading.Semaphore(0)
        self.yerel = threading.local()
        self.M = {"__file__": str(Path(__file__).with_name("sahiplen.py")), "__name__": "sahiplen_model"}
        exec(derle(kaynak), self.M)                                                   # noqa: S102 (derlenmis gercek kaynak ya da mutasyonu)
        self.M.update(rc_yaz=self.rc_yaz, talepler=self.talepler, kosu_durumu=self.kosu_durumu, durum_oku=self.durum_oku, uyu=self.uyu,
                      durum_yaz_kendi=self.durum_yaz_kendi, print=lambda *a, **k: None,
                      os=type("O", (), {"environ": self})(), json=json)

    # os.environ taklidi: her kosunun kendi numarasi
    def get(self, ad, vars=None):
        return {"GITHUB_RUN_ID": str(self.ben())}.get(ad, vars)

    def __getitem__(self, ad):
        return self.get(ad)

    def ben(self):
        return self.yerel.k

    def adim(self):
        k = self.ben()
        self.don.release(); self.kapi[k].acquire()
        self.adim_no[k] += 1
        if self.olum == (k, self.adim_no[k]):
            raise Oldu

    def rc_yaz(self, icerik, uzak):
        self.adim(); self.dosya.add(uzak.rsplit("/", 1)[1]); self.surum += 1
        return True

    def talepler(self, ad):
        self.adim(); self.gordu[self.ben()] = self.surum
        t = {}
        for x in self.dosya:
            _, k, a = x.split("."); t.setdefault((int(k.split("-")[0]), int(k.split("-")[1])), set()).add(a)
        return t

    def kosu_durumu(self, k):
        self.adim()
        return "completed" if int(k) in self.bitti | self.onceki else "in_progress"

    def durum_oku(self, ad):
        self.adim()
        return self.durum is not None, dict(self.durum) if self.durum else None

    def durum_yaz_kendi(self, ad, icerik, kendi):
        self.adim(); self.durum = dict(icerik); self.surum += 1
        return ""

    def uyu(self, carpan=1.0):
        if self.gordu.get(self.ben()) == self.surum:                           # yeni bir sey yokken yoklama: baska kosu ilerleyene kadar siradan cikar
            self.bekler.add(self.ben())

    def kosu(self, k):
        self.yerel.k = k
        self.kapi[k].acquire()
        try:
            rc = self.M["main"]("etsy", IZ)
            if rc == 0:                                                        # uretti: sonucu yazar (bitir.py), sonra kosu biter
                self.adim(); self.durum = dict(self.durum, durum="tamam"); self.surum += 1
        except Oldu:
            rc = "oldu"
        except SystemExit:
            rc = 1
        self.rc[k] = rc; self.bitti.add(k); self.surum += 1
        self.don.release()

    def calistir(self):
        ip = [threading.Thread(target=self.kosu, args=(k,), daemon=True) for k in self.kosular]
        [i.start() for i in ip]
        eski, n = self.surum, 0
        while len(self.bitti) < len(self.kosular):
            if self.surum != eski:
                self.bekler.clear(); eski = self.surum
            acik = [k for k in self.kosular if k not in self.bitti]
            k = self.secim([x for x in acik if x not in self.bekler] or acik)
            self.kapi[k].release(); self.don.acquire(); n += 1
            if n > 4000:
                raise RuntimeError("bitmeyen yaris")
        return [self.rc[k] for k in self.kosular]


def tum_siralar(kaynak, kosular, kotude_dur=False):
    """butun siralari dolasir (derinlik once, her sira bastan kosulur) -> (sira sayisi, {sonuc: adet})"""
    yol, sonuc, n = [], {}, 0
    while True:
        d = 0

        def sec(s):
            nonlocal d
            if d == len(yol):
                yol.append([0, len(s)])
            i = yol[d][0]; d += 1
            return s[i]
        w = Dunya(kaynak, kosular, sec); rc = tuple(w.calistir()); n += 1
        sonuc[rc] = sonuc.get(rc, 0) + 1
        kilit_bak(w, rc)
        while yol and yol[-1][0] + 1 == yol[-1][1]:
            yol.pop()
        if not yol or (kotude_dur and rc.count(0) != 1):
            return n, sonuc
        yol[-1][0] += 1


KOTU = []


def kilit_bak(w, rc):
    """kimse uretmedi ve bir kosu olduyse: yeni bir kosu tek basina uretebilmeli"""
    if rc.count(0) == 0 and "oldu" in rc and w.durum is None:                  # kimse uretmedi, bir kosu oldu: siparis kilitli kalmamali
        w2 = Dunya(KAYNAK, [max(w.kosular) + 1], lambda s: s[0])
        w2.dosya, w2.onceki = set(w.dosya), set(w.bitti)
        if w2.calistir() != [0]:
            KOTU.append(rc)


def rastgele(kaynak, kosular, tur, tohum, olum=False):
    r, sonuc = random.Random(tohum), {}
    for _ in range(tur):
        ol = (r.choice(kosular), r.randint(1, 9)) if olum else None
        agir = {k: r.random() ** 3 + .01 for k in kosular}                     # kosular farkli hizda: biri cok geride kalabilsin
        w = Dunya(kaynak, kosular, lambda s: r.choices(s, [agir[k] for k in s])[0], ol)
        rc = tuple(w.calistir()); sonuc[rc] = sonuc.get(rc, 0) + 1
        kilit_bak(w, rc)
    return sonuc


HATA = []


def t(ad, ok, ek=""):
    print("ok  " if ok else "FAIL", ad, "" if ok else ek)
    ok or HATA.append(ad)


def mut(a, b):
    assert KAYNAK.count(a) == 1, a
    return KAYNAK.replace(a, b)


RCLONE = r'''#!PY
# Drive gibi sahte: ayni adli kopya olabilir; LAG sn: YENI dosya listede (ve ada gore aramada) gec gorunur; EZ: <ad>.json yazilir yazilmaz baska kosu ustune yazar
import json, os, sys, time, uuid
D, LAG = os.environ["DF"], float(os.environ["LAG"]); c = sys.argv[1]; a = [x for x in sys.argv[2:] if x[0] != "-"]
ls = lambda: sorted(x for x in os.listdir(D) if x[0] != "." and time.time() - float(x.split("@")[1]) >= LAG)
uygun = lambda r: [x for x in ls() if x.split("@")[0] == os.path.basename(r)]
if c == "copyto":
    ad = os.path.basename(a[1]); v = uygun(ad); h = v[-1] if v else f"{ad}@{time.time()}@{uuid.uuid4().hex}"
    m = open(a[0]).read() if not (os.environ.get("EZ") and ad.endswith(".json")) else '{"durum": "uretimde", "kosu": "999"}'
    g = os.path.join(D, "." + uuid.uuid4().hex); open(g, "w").write(m); os.replace(g, os.path.join(D, h))
elif c in ("lsf", "lsjson"):
    ad = [x.split("@")[0] for x in ls()] if a[0].endswith("OTOMATIK_DURUM") else ["OTOMATIK_DURUM/"] if a[0].endswith("SIPARIS") else [x.split("@")[0] for x in uygun(a[0])]
    if not ad and not a[0].endswith("OTOMATIK_DURUM"): sys.exit(3)
    print("\n".join(ad) if c == "lsf" else json.dumps([{"Name": x, "IsDir": False} for x in ad]))
elif c == "cat":
    v = uygun(a[0]); sys.stdout.write(open(os.path.join(D, v[0])).read()) if v else sys.exit(3)
'''


def surec(kaynak, kosular, lag=0., bekle=.3, dosyalar=(), arg=("etsy", IZ), **ek):
    """-> [(cikis, cikti)]; kosular ayni anda baslar. GitHub API kapali: baska kosunun durumu okunamaz."""
    k = Path(tempfile.mkdtemp())
    for d in ("bin", "drive", "kod", "site"):
        (k / d).mkdir()
    (k / "bin/rclone").write_text(RCLONE.replace("#!PY", f"#!{sys.executable} -S")); (k / "bin/rclone").chmod(0o755)
    (k / "site/sitecustomize.py").write_text("import socket\ndef yok(*a, **k):\n    raise OSError('ag kapali')\nsocket.socket.connect = socket.create_connection = socket.getaddrinfo = yok\n")
    (k / "kod/sahiplen.py").write_text(kaynak, encoding="utf-8"); shutil.copy(Path(__file__).with_name("ortak.py"), k / "kod")
    for n, (ad, icerik) in enumerate(dosyalar):
        (k / f"drive/{ad}@{n}@x").write_text(icerik)
    e = dict(os.environ, PATH=f"{k / 'bin'}:{os.environ['PATH']}", PYTHONPATH=str(k / "site"), DF=str(k / "drive"), LAG=str(lag), SAHIP_BEKLE_SN=str(bekle), GITHUB_API_URL="http://127.0.0.1:9", **ek)
    ps = [subprocess.Popen([sys.executable, str(k / "kod/sahiplen.py"), *arg], env=dict(e, GITHUB_RUN_ID=str(x)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for x in kosular]
    r = [(o, p.returncode) for p in ps for o in [p.communicate(timeout=120)[0]]]
    ad = [x.name.split("@")[0] for x in (k / "drive").iterdir()]
    shutil.rmtree(k)
    return [x[1] for x in r], "\n".join(x[0] for x in r), ad


def surec_testleri():
    # bekle: en az yoklama suresi 60 tur x .2 x bekle; hizli makinede de lag'i asmali (24 Ara: .05 = .6 sn + surec sureleri < 1,5 sn oldu, iki kosu da durdu; gercekte bekle 5 sn = en az 60 sn)
    durum = lambda d, no: (f"{IZ}.json", json.dumps(dict(durum=d, kosu=str(no))))
    talep = lambda no, *a: [(f"{IZ}.{no}.{x}", x) for x in a]
    for ad, n, lag, tur in (("3 kosu", 3, 0, 5), ("2 kosu, dosyalar listede 1 sn gec gorunur", 2, 1., 4)):
        s = [surec(KAYNAK, range(101, 101 + n), lag)[0].count(0) for _ in range(tur)]
        t(f"surec: {ad}, {tur} tekrar: her seferinde tam biri uretir", s == [1] * tur, str(s))
    kapali = mut("    if not yaz(\"istek\"):", "    return \"\"\n    if not yaz(\"istek\"):")
    s = []
    while len(s) < 6 and s.count(1) == len(s):
        s.append(surec(kapali, [101, 102, 103], 1.)[0].count(0))
    t(f"mutasyon, bilinen FAIL: yaris kapali -> {len(s)}. tekrarda kazanan {s[-1]}", s[-1] != 1, str(s))
    eski = [("yarim", 50)]
    for ad, a, beklenen, metin, (m1, m2) in (
            ("tek kosu, dosya listede 1,5 sn gec gorunur -> uretir", dict(lag=1.5), 0, "SAHIPLENDI", ("        if n > 0:\n            break\n        uyu(.2)", "        break")),
            ("kendi dosyam gorunmeden karar verilmez (2 kosu, 1,5 sn gec) -> biri", dict(lag=1.5, kosular=(101, 102), bekle=.15), 0, "", ("            if asama in t.get(ben, ()):", "            if True:")),
            ("durum dosyasindan iki kopya -> DUR", dict(dosyalar=[durum("yarim", 50)] * 2), 1, "ayni adli dosya sayisi 2", ("    if n != 1:", "    if n < 1:")),
            ("durum dosyasinin ustune baska kosu yazdi -> DUR", dict(EZ="1"), 1, "bu kosunun degil", ("    if str(k) != kendi:", "    if False:")),
            ("kazanmis kosunun durumu GitHub'dan okunamadi -> DUR, nedeni yazar", dict(dosyalar=talep("50-1", "istek", "aday", "kazandi")), 1, "GitHub'dan okunamadi", ("return durumlar[k] is None or durumlar[k] in AKTIF", "return durumlar[k] in AKTIF")),
            ("yeniden calistirilmis (2. deneme) kazanan, eski durum kaydi -> bitmis sayilmaz, DUR", dict(dosyalar=[durum("yarim", 50), *talep("50-2", "kazandi")]), 1, "GitHub'dan okunamadi", ("return k[1] == 1 and bool(d)", "return bool(d)")),
            ("bitti isaretli eski kazanan GitHub'a sorulmaz -> uretir", dict(dosyalar=[*talep("50-1", "istek", "aday", "kazandi", "bitti")]), 0, "SAHIPLENDI", ('not a & {"cekildi", "bitti"}', 'not a & {"cekildi"}'))):
        a = dict(a); kosular = a.pop("kosular", (101,)); say = lambda r: r[0].count(0) == (1 if beklenen == 0 else 0) and metin in r[1] and sum(x.endswith("-1.kazandi") and "." + "50-" not in x for x in r[2]) == (beklenen == 0 or "DUR" in ad and "durum dosyasi" in ad)
        r = surec(KAYNAK, kosular, **a)
        t(f"surec: {ad}", say(r), str(r))
        r = surec(mut(m1, m2), kosular, **a)
        t("   mutasyon bilinen FAIL", not say(r), str(r))
    r = surec(KAYNAK, (101,), dosyalar=[durum(*eski[0]), *talep("50-1", "istek", "aday", "kazandi"), *talep("40-1", "istek", "cekildi")])
    t("surec: kazanan, sonucunu yazmis eski kazanana bitti isareti koyar (cekilene koymaz)", r[0] == [0] and f"{IZ}.50-1.bitti" in r[2] and f"{IZ}.40-1.bitti" not in r[2], str(r))
    a = dict(kosular=(101,), dosyalar=talep("150-1", "istek"))                 # suren (durumu okunamayan) sonraki kosu
    r = surec(KAYNAK, **a)
    t("surec: suren kosuya bitti isareti konmaz", r[0] == [0] and f"{IZ}.150-1.bitti" not in r[2], str(r))
    r = surec(mut("                    r[k] = a\n", "                    r[k] = a; bitmis.add(k)\n"), **a)
    t("   mutasyon bilinen FAIL", f"{IZ}.150-1.bitti" in r[2], str(r))
    r = surec(KAYNAK, (101, 102), lag=.5, arg=("form", "anahtar"))
    t("surec: ayni form iki kez ayni anda -> biri", r[0].count(0) == 1, str(r))
    M = {"__file__": str(Path(__file__).with_name("sahiplen.py")), "__name__": "sahiplen_api"}
    exec(derle(KAYNAK), M)                                                             # noqa: S102
    for ad, hata, beklenen in (("2 kez kopar, 3.de okunur", 2, "completed"), ("hep kopuk -> okunamadi", 9, None)):
        say = []

        def ac(q, timeout):
            say.append(1)
            if len(say) <= hata:
                raise OSError
            return io.BytesIO(b'{"status": "completed"}')
        M.update(uyu=lambda *a: None, urllib=type("U", (), {"request": type("R", (), {"Request": staticmethod(lambda *a, **k: 0), "urlopen": staticmethod(ac)})}))
        t(f"GitHub sorusu: {ad}", M["kosu_durumu"](5) == beklenen and len(say) == 3, str(say))


def dirilen_kosu(kaynak):
    """50 bitmis; 101 bunu gorur; 101 aday olurken 50 Re-run ile (2. deneme) yeniden baslar ve kazanir: 101 cekilmeli -> cikis"""
    dosya, aktif = {f"{IZ}.50-1.istek", f"{IZ}.50-1.aday"}, set()
    M = {"__file__": str(Path(__file__).with_name("sahiplen.py")), "__name__": "sahiplen_dirilen"}
    exec(derle(kaynak), M)                                                             # noqa: S102

    def yaz(icerik, uzak):
        ad = uzak.rsplit("/", 1)[1]
        dosya.add(ad)
        if ad.endswith("101-1.aday"):
            aktif.add(50); dosya.update(f"{IZ}.50-2.{x}" for x in ("istek", "aday", "kazandi"))
        return True

    def tal(ad):
        r = {}
        for x in dosya:
            _, k, a = x.split("."); r.setdefault(tuple(map(int, k.split("-"))), set()).add(a)
        return r
    M.update(rc_yaz=yaz, talepler=tal, uyu=lambda *a: None, print=lambda *a, **k: None, durum_oku=lambda ad: (False, None), durum_yaz_kendi=lambda *a: "",
             kosu_durumu=lambda k: "in_progress" if int(k) in aktif else "completed", os=type("O", (), {"environ": {"GITHUB_RUN_ID": "101"}}))
    return M["main"]("etsy", IZ), f"{IZ}.50-2.bitti" in dosya


if __name__ == "__main__":
    t0 = time.time(); H = float(os.environ.get("YARIS_KAT", "1"))
    n, s = tum_siralar(KAYNAK, [101, 102])
    t(f"2 kosu, BUTUN siralar ({n}): her sirada tam biri uretir", all(rc.count(0) == 1 for rc in s) and len(s) == 2, str(s))
    s = rastgele(KAYNAK, [101, 102, 103], int(1000 * H), 1)
    t(f"3 kosu, rastgele {sum(s.values())} sira: tam biri uretir; her kosunun kazandigi sira var", all(rc.count(0) == 1 for rc in s) and len(s) == 3, str(s))
    s = rastgele(KAYNAK, [101, 102, 103, 104], int(500 * H), 2)
    t(f"4 kosu, rastgele {sum(s.values())} sira: tam biri uretir", all(rc.count(0) == 1 for rc in s), str(s))
    s = rastgele(KAYNAK, [101, 102, 103], int(1000 * H), 3, olum=True)
    t(f"bir kosu yarida olur, {sum(s.values())} sira: en cok biri uretir; kimse uretmediyse sonraki kosu uretebilir (siparis kilitlenmez)", all(rc.count(0) <= 1 for rc in s) and not KOTU and any("oldu" in rc for rc in s), f"{s} {KOTU[:3]}")
    for ad, k in (("2. asamada kucuk numara kontrolu yok", mut('    hata, kazanan, once, _ = rakipler("aday")', '    hata, kazanan, _, _ = rakipler("aday"); once = 0')),
                  ("aday olmus rakip beklenmez", mut("        if not aday:\n            break", "        break")),
                  ("kazandiktan sonra durum yeniden okunmaz", mut("            baslik, h, d = engel()                   # kazanana", "            pass  # kazanana"))):
        n, s = tum_siralar(k, [101, 102], kotude_dur=True)
        t(f"mutasyon, bilinen FAIL: {ad} -> {n}. sirada tam bir uretici yok", any(rc.count(0) != 1 for rc in s), str(s))
    t("yeniden baslatilan (2. deneme) kosu bitmis sayilmaz", dirilen_kosu(KAYNAK) == (1, False), str(dirilen_kosu(KAYNAK)))
    s = dirilen_kosu(mut("if durumlar.get(k) != \"completed\":", "if durumlar.get(k[0]) != \"completed\":").replace("durumlar[k] = kosu_durumu(k[0])", "durumlar[k[0]] = kosu_durumu(k[0])").replace("durumlar[k] is None or durumlar[k] in", "durumlar[k[0]] is None or durumlar[k[0]] in"))
    t("   mutasyon bilinen FAIL", s == (0, True), str(s))
    surec_testleri()
    print(f"test_yaris {'FAIL' if HATA else 'PASS'} ({time.time() - t0:.0f} sn)")
    sys.exit(1 if HATA else 0)
