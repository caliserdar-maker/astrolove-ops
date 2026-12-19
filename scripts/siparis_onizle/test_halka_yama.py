#!/usr/bin/env python3
"""halka_yama testi (18 Kas, siparis V2B). Ag kapali. Gercek fonksiyon (olcu.yaz) iki kez kosar: bayrak YOK -> aed20f78 olcu.yaz ile
BAYT AYNI cikti (varsayilan davranis degismez); HALKA_DUZELT=1 -> kroma q100 (kroma nicemleme tablosu 1'ler, dosya buyur). Ayrica yama
farki yalniz bayrak korumali satirlar mi (aed20f78'ye gore). Bilinen FAIL: bayrak korumasi kaldirilmis olcu.py bayt ayni testinde FAIL."""
import io, json, os, re, socket, subprocess, sys, tempfile
from pathlib import Path
import numpy as np


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
KOK = Path(__file__).resolve().parents[2]; YAMA = KOK / "scripts/siparis_onizle/halka_yama"; REF = "aed20f78e8335a1bcb150e44903c2e2b94cf59bf"
HATA = []
AGSIZ = ("import socket\ndef _ag(*a, **k):\n    raise AssertionError('gercek ag acilmaya calisildi')\n"
         "socket.socket.connect = _ag; socket.create_connection = _ag\n")   # inceleme F ORTA 8: alt surecte de ag kapali


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def git(*a, b=False):
    r = subprocess.run(["git", "-C", str(KOK), *a], capture_output=True); assert r.returncode == 0, r.stderr[-300:]
    return r.stdout if b else r.stdout.decode()


def yaz_kos(olcu_kaynak, td, bayrak, ad):
    """olcu.yaz'i verilen kaynak metinle ayri surecte kosar (ayni girdi, ayni tohum); cikti baytlarini doner."""
    k = td / f"m_{ad}"; k.mkdir(); (k / "olcu.py").write_text(olcu_kaynak)
    (k / "teslim_jpg.py").write_bytes(git("show", f"{REF}:motor_gpt/teslim_jpg.py", b=True) if "eski" in ad else (YAMA / "teslim_jpg.py").read_bytes())
    (k / "halka_kodla.py").write_bytes((YAMA / "halka_kodla.py").read_bytes())
    kod = f"""
import sys, numpy as np, os
sys.path.insert(0, {str(k)!r}); os.environ['MOTOR_KOK'] = {str(k)!r}
import olcu
H, W = 840, 660; yy, xx = np.mgrid[0:H, 0:W]
P2 = np.stack([10 + 30 * np.exp(-np.hypot(xx - 330, yy - 340) / 300)] * 3, -1).astype(np.float32); P2[..., 2] *= 1.8
M2 = np.zeros((H, W), np.uint8); M2[400:420, 300:360] = 1
b = dict(olcu='11x14', hedef_px=[660, 840], _kutu=[(20, 20, 200, 200), (460, 20, 640, 200), (20, 600, 200, 800), (460, 600, 640, 800)])
olcu.yaz(P2, M2, b, {str(td / ('o_' + ad + '.jpg'))!r}, {str(td / 'cjpeg')!r})
"""
    env = dict(os.environ); env.pop("HALKA_DUZELT", None)
    if bayrak:
        env["HALKA_DUZELT"] = "1"
    r = subprocess.run([sys.executable, "-I", "-c", AGSIZ + kod], capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == 0, r.stderr[-800:]
    return (td / f"o_{ad}.jpg").read_bytes()


def _ornek(bayt):
    from PIL import Image, JpegImagePlugin
    im = Image.open(io.BytesIO(bayt)); return JpegImagePlugin.get_sampling(im), tuple(round(float(x)) for x in im.info.get("dpi", (0, 0)))


def _oni(yol, kaynak):
    from PIL import Image
    if not Path(yol).exists():
        return False
    im = Image.open(yol); w, h = im.size
    return max(w, h) == 2000 and abs(w / h - kaynak[0] / kaynak[1]) < 0.002 and all(set(v) == {1} for v in im.quantization.values())


def dqt(bayt):
    from PIL import Image
    return Image.open(io.BytesIO(bayt)).quantization


with tempfile.TemporaryDirectory() as t:
    td = Path(t)
    (td / "cjpeg").write_bytes(git("show", f"{REF}:motor_gpt/bin/cjpeg-mozjpeg-4.1.1", b=True)); (td / "cjpeg").chmod(0o755)
    eski = git("show", f"{REF}:motor_gpt/olcu.py"); yeni = (YAMA / "olcu.py").read_text()
    a = yaz_kos(eski, td, False, "eski"); b = yaz_kos(yeni, td, False, "yeni0"); c = yaz_kos(yeni, td, True, "yeni1")
    kontrol("bayrak YOK: yamali olcu.yaz cikti aed20f78 ile BAYT AYNI", a == b, f"{len(a)} != {len(b)}")
    qa, qc = dqt(a), dqt(c)
    kontrol("bayrak YOK: kroma tablosu 1'ler DEGIL (q97)", any(v > 1 for v in qa.get(1, [])), str(qa.get(1, [])[:8]))
    kontrol("HALKA_DUZELT=1: luma ve kroma tablolari tum 1 (q100), 4:4:4, 300 dpi", all(set(v) == {1} for v in qc.values()) and len(qc) == 2 and _ornek(c) == (0, (300, 300)), str({k_: v[:4] for k_, v in qc.items()}))
    kontrol("HALKA_DUZELT=1: onizleme yazildi (uzun kenar 2000, ayni oran, tablolar 1)", _oni(td / "o_yeni1_Preview.jpg", (660, 840)))
    kontrol("bayrak YOK: onizleme YAZILMAZ", not (td / "o_yeni0_Preview.jpg").exists())
    bozuk = yeni.replace("    if os.environ.get('HALKA_DUZELT') == '1':                          # 19 Kas", "    if True:                          # 19 Kas")
    kontrol("bilinen FAIL (mutasyon): olcu.yaz bayrak korumasi kaldirilinca bayt ayni testi FAIL", bozuk != yeni and yaz_kos(bozuk, td, False, "bozuk") != a)

def tj_kos(kaynak, td, bayrak, ad):
    k = td / f"tj_{ad}"; k.mkdir(); (k / "teslim_jpg.py").write_text(kaynak); (k / "halka_kodla.py").write_bytes((YAMA / "halka_kodla.py").read_bytes())
    kod = f"""
import sys, numpy as np
sys.path.insert(0, {str(k)!r}); import teslim_jpg
H, W = 10800, 7200; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)   # teslim_jpg kutulari 7200x10800 olceginde sabit
P = np.empty((H, W, 3), np.float32); r = np.hypot(xx - 3600, yy - 4392); del xx, yy
P[..., 0] = P[..., 1] = 8 + 20 * np.exp(-r / 3000); P[..., 2] = 2.2 * P[..., 0]; del r
z = dict(_konum=np.array([[3000, 4000]]), _ad=np.array(['ana']), ana=np.full((400, 1200), 255, np.uint8))
print(teslim_jpg.yaz(P, z, {str(td / ('tj_' + ad + '.jpg'))!r}, {str(td / 'cjpeg')!r}).get('q'))
"""
    env = dict(os.environ); env.pop("HALKA_DUZELT", None)
    if bayrak:
        env["HALKA_DUZELT"] = "1"
    r = subprocess.run([sys.executable, "-I", "-c", AGSIZ + kod], capture_output=True, text=True, env=env, timeout=400)
    assert r.returncode == 0, r.stderr[-800:]
    return (td / f"tj_{ad}.jpg").read_bytes()


with tempfile.TemporaryDirectory() as t:
    td = Path(t)
    (td / "cjpeg").write_bytes(git("show", f"{REF}:motor_gpt/bin/cjpeg-mozjpeg-4.1.1", b=True)); (td / "cjpeg").chmod(0o755)
    eski = git("show", f"{REF}:motor_gpt/teslim_jpg.py"); yeni = (YAMA / "teslim_jpg.py").read_text()
    a = tj_kos(eski, td, False, "eski"); b = tj_kos(yeni, td, False, "yeni0"); c = tj_kos(yeni, td, True, "yeni1")
    kontrol("teslim_jpg (24x36) bayrak YOK: cikti aed20f78 ile BAYT AYNI", a == b)
    kontrol("teslim_jpg HALKA_DUZELT=1: tablolar tum 1, 4:4:4, onizleme var", all(set(v) == {1} for v in dqt(c).values()) and _ornek(c)[0] == 0
            and _oni(td / "tj_yeni1_Preview.jpg", (7200, 10800)))
    bozuk = yeni.replace("    if os.environ.get('HALKA_DUZELT') == '1':                           # 19 Kas", "    if True:                           # 19 Kas")
    kontrol("bilinen FAIL (mutasyon): teslim_jpg bayrak korumasi kaldirilinca bayt ayni testi FAIL", bozuk != yeni and tj_kos(bozuk, td, False, "bozuk") != a)

# yama farki: aed20f78'ye gore eklenen her satir bayrak korumasinda ya da korunan blogun icinde; silinen tek satir olcu.py cjpeg cagrisi
import re  # noqa: E402

KOSUL_ACIK = re.compile(r"^(\s*)if os\.environ\.get\('(?:HALKA_DUZELT|DOKU_ESLE)'\) == '1':(\s*#.*)?$")   # 19 Ara: DOKU_ESLE da bayrak (kapaliyken metin aed20f78)
KOSUL_KAPALI = re.compile(r"^(\s*)if os\.environ\.get\('HALKA_DUZELT'\) != '1':(\s*#.*)?$")


def _g(s):
    return len(s) - len(s.lstrip())


def _blok(sat, i, ind):
    """sat[i] blok basi (girinti ind); govde satirlarinin bitis indeksi (ilk bos olmayan, girintisi <= ind satir)."""
    j = i + 1
    while j < len(sat) and (not sat[j].strip() or _g(sat[j]) > ind):
        j += 1
    while j > i + 1 and not sat[j - 1].strip():                 # sondaki bos satirlar bloga ait degil
        j -= 1
    return j


def bayrak_kapali(sat):
    """Yamali dosyanin HALKA_DUZELT kapaliyken calisan metni: '== 1' bloklari atilir (else kolu girintisi 4 azaltilip kalir), '!= 1' govdesi
    girintisi 4 azaltilip kalir, `def _yaz_halka` atilir. Kosul YALNIZ tam bicimle taninir (yorumdaki ya da baska bicimdeki ad korumaz)."""
    out, i = [], 0
    while i < len(sat):
        s = sat[i]; m1 = KOSUL_ACIK.match(s); m2 = KOSUL_KAPALI.match(s)
        if m1:
            ind = len(m1.group(1)); j = _blok(sat, i, ind)
            if j < len(sat) and sat[j].strip() == "else:" and _g(sat[j]) == ind:
                k = _blok(sat, j, ind); out += bayrak_kapali([x[4:] if x.strip() else x for x in sat[j + 1:k]]); i = k
            else:
                i = j
            continue
        if m2:
            ind = len(m2.group(1)); j = _blok(sat, i, ind); out += bayrak_kapali([x[4:] if x.strip() else x for x in sat[i + 1:j]]); i = j
            continue
        if s.startswith("def _yaz_halka("):
            j = _blok(sat, i, 0)
            i = j; out_bos = 0
            while out and not out[-1].strip() and out_bos < 2:   # fonksiyonun oncesindeki iki bos satir eklenmisti
                out.pop(); out_bos += 1
            continue
        out.append(s); i += 1
    return out


for f in ("siparis_uret.py", "renk_uyum.py", "olcu.py", "teslim_jpg.py", "siparis_kapi.py", "kapi_db_pw.py"):   # 18 Ara: kapi_db_pw L iki kol (DOKU_ESLE)
    eski = git("show", f"{REF}:motor_gpt/{f}").splitlines(); yeni = (YAMA / f).read_text().splitlines()
    kapali = bayrak_kapali(yeni)
    fark = [k for k in range(max(len(eski), len(kapali))) if (eski[k] if k < len(eski) else None) != (kapali[k] if k < len(kapali) else None)]
    kontrol(f"bayrak KAPALI metni aed20f78 ile satir satir AYNI: {f}", not fark and any(KOSUL_ACIK.match(x) for x in yeni),
            f"ilk fark satir {fark[0] + 1 if fark else '-'}: {(kapali[fark[0]] if fark and fark[0] < len(kapali) else '')[:80]}")
    subprocess.run([sys.executable, "-m", "py_compile", str(YAMA / f)], check=True)
# bilinen FAIL (inceleme G ORTA 7 mutasyonlari): else koluna, '!= 1' blokuna ve yorumunda bayrak adi gecen korumasiz satira ekleme
_r = (YAMA / "renk_uyum.py").read_text().splitlines(); _e = git("show", f"{REF}:motor_gpt/renk_uyum.py").splitlines()
for ad, fn in (("else koluna eklenen satir", lambda y: y.insert(next(i for i, x in enumerate(y) if x.strip() == "else:") + 1, "    print('ek')")),
               ("'!= 1' blokuna eklenen satir", lambda y: y.insert(next(i for i, x in enumerate(y) if KOSUL_KAPALI.match(x)) + 1, "    print('ek')")),
               ("yorumunda HALKA_DUZELT gecen korumasiz satir", lambda y: y.insert(len(y) - 1, "print('ek')   # HALKA_DUZELT"))):
    y = list(_r); fn(y)
    kontrol(f"bilinen FAIL (mutasyon): {ad} bayrak kapali metni bozar", bayrak_kapali(y) != _e)
# B2 (Serdar karar 1): boyut kapisi baski 100 MB, dijital 20 MB; bayrak KAPALI iken 20 MB (eski). Gercek kod: olcu.kapi_g (boyut yamali),
# siparis_kapi.py'nin g blogu (kaynaktan ayiklanip calistirilir).
def kapi_g_kos(bayrak, tur, bayt):
    with tempfile.TemporaryDirectory() as t:
        k = Path(t); (k / "olcu.py").write_text((YAMA / "olcu.py").read_text()); (k / "teslim_jpg.py").write_text((YAMA / "teslim_jpg.py").read_text())
        kod = f"""
import sys, os, numpy as np
from PIL import Image
sys.path.insert(0, {str(k)!r}); os.environ['MOTOR_KOK'] = {str(k)!r}
import olcu
Image.new('RGB', (60, 80)).save({str(k / 'a.jpg')!r}, quality=95, subsampling=0, dpi=(300, 300))
olcu.halka_olc = lambda *a: (0.01, {{}}); olcu.os.path.getsize = lambda p: {bayt}
g = olcu.kapi_g({str(k / 'a.jpg')!r}, np.zeros((80, 60, 3), np.float32), np.ones((80, 60), bool), dict(hedef_px=[60, 80], _kutu=[]))
print(g['PASS'], g.get('sinir_bayt'))
"""
        env = {x: v for x, v in os.environ.items() if x not in ("HALKA_DUZELT", "TESLIM_TUR")}
        if bayrak:
            env["HALKA_DUZELT"] = "1"
        if tur:
            env["TESLIM_TUR"] = tur
        r = subprocess.run([sys.executable, "-I", "-c", AGSIZ + kod], capture_output=True, text=True, env=env, timeout=60)
        assert r.returncode == 0, r.stderr[-600:]
        return r.stdout.split()[0] == "True"


def sk_kos(bayrak, tur, bayt):
    src = (YAMA / "siparis_kapi.py").read_text().splitlines()
    b = next(i for i, x in enumerate(src) if x.startswith("    g['PASS'] = bool(g['bayt'] < 20_000_000")); e = next(i for i in range(b, len(src)) if src[i].startswith("else:"))
    kod = "\n".join(x[4:] for x in src[b:e])
    g = dict(bayt=bayt, boyut=[10, 10], ornekleme_444=True, dpi_teslim=[300, 300], dpi_ana=[300, 300], halka=0.01)
    ortam = {"HALKA_DUZELT": "1"} if bayrak else {}
    if tur:
        ortam["TESLIM_TUR"] = tur

    class _O:
        ESIK_HALKA = 0.10

    class _OS:
        environ = ortam
    exec(kod, {"g": g, "hw_": [10, 10], "_olcu": _O, "os": _OS})
    return g["PASS"]


for ad, bay, tur, bayt, bek in (("baski 25 MB", 1, "baski", 25_000_000, True), ("baski 99 MB", 1, "baski", 99_000_000, True),
                                ("baski 100.1 MB", 1, "baski", 100_100_000, False), ("dijital 25 MB", 1, "dijital", 25_000_000, False),
                                ("dijital 19 MB", 1, "dijital", 19_000_000, True), ("tur yok 25 MB (siki)", 1, None, 25_000_000, False),
                                ("bayrak KAPALI baski 25 MB (eski 20 MB)", 0, "baski", 25_000_000, False), ("bayrak KAPALI 19 MB", 0, None, 19_000_000, True)):
    a1 = kapi_g_kos(bay, tur, bayt); a2 = sk_kos(bay, tur, bayt)
    kontrol(f"boyut kapisi ({'PASS' if bek else 'FAIL'} beklenir) {ad}: olcu.kapi_g ve siparis_kapi g", a1 is bek and a2 is bek, f"kapi_g {a1} siparis_kapi {a2}")


def yerel_leke_testi():
    """Kapi j yerel leke (PR #200 inceleme 1-3; Merkez 18 Ara): sentetik dokulu halka cizgi. Bilinen PASS: ayni sayfa, genel germe 1.5x / 2x,
    tona bagli germe (ton eslemesinin olagan etkisi). Bilinen FAIL: tek yerel leke (Gauss sigma 4 px, ~12 px) 8 / 16 / 32 L*. Esik ve olcu
    adi siparis_kapi.py'den okunur (kapi ile ayni sayi). Eski ortanca leke orani yerel lekeyi GORMEZ (belgelenir)."""
    import cv2
    sys.path.insert(0, str(YAMA)); import doku_esle as de
    src = (YAMA / "siparis_kapi.py").read_text()
    m_ = re.search(r"YEREL_OLCU, DOKU_YEREL, DOKU_KAYDIRMA = '(\w+)', ([0-9.]+), ([0-9.]+)", src)
    kontrol("yerel leke: esik siparis_kapi.py'de", m_ is not None)
    if m_ is None: return
    olcu, esik = m_.group(1), float(m_.group(2))
    H, W = 360, 600; yy, xx = np.mgrid[0:H, 0:W]; rng = np.random.default_rng(1)
    a = np.zeros((H, W), np.uint8); cv2.ellipse(a, (300, 180), (220, 120), 0, 0, 360, 255, 60); a = cv2.GaussianBlur(a, (0, 0), 1.0)
    dt = cv2.distanceTransform((a > 128).astype(np.uint8), cv2.DIST_L2, 5)
    L = (60 + 12 * np.clip(dt / 30, 0, 1) + 4.5 * cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 1.0)
         + 16 * cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 8)).astype(np.float32)

    def rgb(L_):
        Lab = np.stack([L_, np.full_like(L_, 10), np.full_like(L_, 50)], -1).astype(np.float32)
        return np.clip(cv2.cvtColor(Lab, cv2.COLOR_Lab2RGB) * 255, 0, 255).astype(np.float32)

    def leke_ekle(L_, A):
        L_ = L_.copy(); ys, xs = np.nonzero(dt >= 10); k = len(ys) // 3
        return L_ - A * np.exp(-((yy - ys[k]) ** 2 + (xx - xs[k]) ** 2) / 32.0).astype(np.float32)
    once = rgb(L); med = float(np.median(L[a > 242]))
    for ad, L_, bek in (("ayni", L, True), ("genel germe 1.5x", med + 1.5 * (L - med), True), ("genel germe 2x", med + 2 * (L - med), True),
                        ("tona bagli germe", L + 0.8 * np.clip(L - med, 0, None), True),
                        ("yerel leke 8 L*", leke_ekle(L, 8), False), ("yerel leke 16 L*", leke_ekle(L, 16), False), ("yerel leke 32 L*", leke_ekle(L, 32), False)):
        r = de.leke_yerel(rgb(L_), once, a)[olcu]
        kontrol(f"yerel leke ({'PASS' if bek else 'FAIL'} beklenir) {ad}: {olcu} {r} esik {esik}", (r <= esik) is bek, r)
    r_ = de.leke(rgb(leke_ekle(L, 16)), a) / de.leke(once, a)
    kontrol(f"eski ortanca leke orani yerel 16 L* lekeyi gormez ({r_:.3f} < 1.55; yerel olcu gerekcesi)", r_ < 1.55, r_)
    # esle yerel siniri (doku_esle.yerel_sinirla): kaynakta 3 L* yerel gecis eslemede 6x (18 L*) olmus -> sinir sonrasi olcu esik altina iner;
    # genel germe sinir katinda (YEREL_SINIR) neredeyse hic degismez. Bozuk sinir (duzeltme 0) bu testte FAIL verir.
    Lb = L - 3 * np.exp(-((yy - 60) ** 2 + (xx - 300) ** 2) / 50.0).astype(np.float32); Ls = Lb - 15 * np.exp(-((yy - 60) ** 2 + (xx - 300) ** 2) / 50.0).astype(np.float32)
    r0 = de.leke_yerel(rgb(Ls), rgb(Lb), a)[olcu]
    dz = de.yerel_sinirla(Ls, Lb, a, de.YEREL_SINIR); r1 = de.leke_yerel(rgb(Ls - dz), rgb(Lb), a)[olcu]
    kontrol(f"esle yerel siniri: 6x gerilmis yerel gecis {r0} > esik {esik}, sinir sonrasi {r1} <= esik", r0 > esik and r1 <= esik, (r0, r1))
    Lg = med + de.YEREL_SINIR * (L - med); dzg = de.yerel_sinirla(Lg, L, a, de.YEREL_SINIR)
    kontrol(f"esle yerel siniri: genel germe {de.YEREL_SINIR}x (sinirda) degismez (en buyuk duzeltme {float(np.abs(dzg).max()):.3f} L* < 0.5)", float(np.abs(dzg).max()) < 0.5)


def beklenen_testi():
    """PW L kapisi beklenen sayfa kolu (kapi_db_pw.py, DOKU_ESLE=1; Merkez 18 Ara): kapi renk_uyum'u yeniden kosar, beklenen sayfa ile bu sayfa
    leke_kontrol.py (aed20f78, AYNEN) ile karsilastirilir. Bilinen PASS: ayni sayfa (belirlenimci uretim). Bilinen FAIL: son sayfaya 10 L* leke uc
    boyda (L'nin en kucuk duyarliligi ~1.2 x esik, orta ~4 x esik, buyuk = oge alaninin %20'si). Gercek leke_kontrol ayri surecte, ag kapali."""
    import cv2
    from PIL import Image
    src = (YAMA / "kapi_db_pw.py").read_text(encoding="utf-8")
    kontrol("kapi_db_pw: DOKU_ESLE kolunda renk_uyum.py yeniden kosulur ve leke_kontrol beklenen sayfa ile bu sayfayi karsilastirir",
            "B + 'renk_uyum.py', c, TB, BD]" in src and "leke_kontrol.py', bk, ana," in src and "La.get('PASS') is True and Lb.get('PASS') is True" in src)
    H, W = 420, 700; yy, xx = np.mgrid[0:H, 0:W]; rng = np.random.default_rng(3)
    al = np.zeros((H, W), np.uint8); cv2.ellipse(al, (350, 210), (260, 150), 0, 0, 360, 255, 60)
    dt = cv2.distanceTransform((al > 127).astype(np.uint8), cv2.DIST_L2, 5); ic = dt > 3
    L = (45 + 30 * np.clip(dt / 30, 0, 1) + 8 * np.sin(xx / 37.0) + 3 * cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 2)).astype(np.float32)

    def rgb(L_):
        lab = np.stack([L_, np.full_like(L_, 8), np.full_like(L_, 40)], -1).astype(np.float32)
        return np.clip(np.round(cv2.cvtColor(lab, cv2.COLOR_Lab2RGB) * 255), 0, 255).astype(np.uint8)
    with tempfile.TemporaryDirectory() as t:
        td = Path(t); (td / "leke_kontrol.py").write_text(AGSIZ + git("show", f"{REF}:motor_gpt/leke_kontrol.py"), encoding="utf-8")
        np.savez(td / "alfa.npz", _konum=np.array([[0, 0]]), _ad=np.array(["cember"]), cember=al)
        Image.fromarray(rgb(L)).save(td / "bek.jpg", quality=100, subsampling=0)

        def kos(ad):
            r = subprocess.run([sys.executable, str(td / "leke_kontrol.py"), str(td / "bek.jpg"), str(td / ad), str(td / "alfa.npz"), "--json", str(td / "o.json")],
                               capture_output=True, text=True)
            return json.loads((td / "o.json").read_text()) if (td / "o.json").exists() else dict(PASS=None, hata=r.stderr[-300:])
        (td / "ayni.jpg").write_bytes((td / "bek.jpg").read_bytes()); m_ = kos("ayni.jpg")
        kontrol(f"beklenen sayfa: ayni sayfa PASS (kume {m_.get('cember', {}).get('kume_px')})", m_.get("PASS") is True, m_)
        esik = m_["cember"]["esik_px"]; ys, xs = np.nonzero(dt >= dt.max() - 1); cy, cx = int(ys[len(ys) // 2]), int(xs[len(xs) // 2])
        for ad, hedef in (("en kucuk duyarlilik (1.2 x esik)", 1.2 * esik), ("orta (4 x esik)", 4 * esik), ("buyuk (oge alaninin %20'si)", 0.2 * ic.sum())):
            rr = 1.0
            while (((yy - cy) ** 2 + (xx - cx) ** 2 <= rr * rr) & ic).sum() < hedef: rr += 1
            Image.fromarray(rgb(L + 10.0 * (((yy - cy) ** 2 + (xx - cx) ** 2 <= rr * rr) & (al > 127)))).save(td / "lk.jpg", quality=100, subsampling=0)
            m_ = kos("lk.jpg")
            kontrol(f"beklenen sayfa: 10 L* leke {ad} ({int(hedef)} px) FAIL (kume {m_['cember']['kume_px']} > {esik})", m_.get("PASS") is False, m_)


def f1_kaydirma_testi():
    """Merkez 18 Ara F1 + 19 Ara R -> I kaydirma kontrolu. F1: girdi_beklenen renk_uyum.py oge kaydirmasini (kaynak kod parcasi AYNEN kosulur)
    birebir verir. R -> I: renk_uyum.py kaydirma + DOKU_ESLE blogu (kaydirma_ri + esle; ESLEMELI) kaynaktan AYNEN kosulur: temiz PASS; renk_uyum
    kaynak kodu mutasyonu (I'ye +2 / -2 L*, yanlis oge, alfasiz kaydirma) esik (siparis_kapi.py DOKU_KAYF) ustu -> FAIL. F2 geri alindi (19 Ara)."""
    import cv2
    sys.path.insert(0, str(YAMA)); import doku_esle as de
    kontrol("F2 geri alindi: doku_esle'de YEREL_MUTLAK_TUR yok, X adimi oran turunun icinde", not hasattr(de, 'YEREL_MUTLAK_TUR')
            and "        if YEREL_MUTLAK:" in (YAMA / "doku_esle.py").read_text(encoding="utf-8"))
    rng = np.random.default_rng(5)
    Hp, Wp = 700, 900; P = np.full((Hp, Wp, 3), 20, np.float32); z = {}; K = {}
    def oge(ad, x, y, Lk, ak, bk):
        al = np.zeros((300, 400), np.uint8); cv2.ellipse(al, (200, 150), (150, 100), 0, 0, 360, 255, 40); al = cv2.GaussianBlur(al, (0, 0), 1.2)
        Lr = Lk + 3 * cv2.GaussianBlur(rng.standard_normal(al.shape).astype(np.float32), (0, 0), 2)
        lab = np.stack([Lr, np.full_like(Lr, ak), np.full_like(Lr, bk)], -1).astype(np.float32)
        c = np.clip(cv2.cvtColor(lab, cv2.COLOR_Lab2RGB) * 255, 0, 255); A = (al.astype(np.float32) / 255)[..., None]
        P[y:y + 300, x:x + 400] = c * A + P[y:y + 300, x:x + 400] * (1 - A); z[ad] = al; K[ad] = (x, y)
    oge('ana', 20, 20, 70, 8, 45); oge('isim1', 460, 20, 58, 6, 38); oge('cember', 240, 380, 66, 9, 47)
    P = np.round(P)                                              # renk_uyum P'yi goruntuden okur: tam sayi
    z['_konum'] = np.array([K[k] for k in ('ana', 'isim1', 'cember')]); z['_ad'] = np.array(['ana', 'isim1', 'cember'])
    src = (YAMA / "renk_uyum.py").read_text(encoding="utf-8")
    def kos(parca, esle=False):
        Pr = P.copy(); gl = dict(np=np, cv2=cv2, P=Pr, z=z, K=K, OGELER=de.OGELER_RU, log=lambda *a_: None, SADECE_OLC=False, de00=lambda *a_: 0.0, os=os, sys=sys,
                                __file__=str(YAMA / "renk_uyum.py"), lab=lambda x: cv2.cvtColor((x.reshape(-1, 1, 3) / 255).astype(np.float32), cv2.COLOR_RGB2Lab).reshape(-1, 3))
        e0 = os.environ.get('DOKU_ESLE'); os.environ['DOKU_ESLE'] = '1' if esle else '0'; d0 = de._de00
        try:
            import skimage  # noqa: F401
        except ImportError:                                      # test ortaminda skimage yok: esle raporundaki dE00 renk_uyum.py de00 ile (piksele etkisi yok)
            ns = {}; exec("import numpy as np\n" + src[src.index("def de00"):src.index("lab = lambda")], ns)
            de._de00 = lambda x_, y_: ns["de00"](tuple(map(float, x_)), tuple(map(float, y_)))
        try: exec(parca, gl)
        finally:
            de._de00 = d0
            if e0 is None: os.environ.pop('DOKU_ESLE', None)
            else: os.environ['DOKU_ESLE'] = e0
        return Pr, gl
    i, j = src.index("def ic(ad):"), src.index("sonra = {ad: round")
    Pr, _ = kos(src[i:j])
    Ib, d = de.girdi_beklenen(P, z, K); fk = float(np.abs(Ib - Pr).max())
    kontrol(f"F1: girdi_beklenen = renk_uyum.py oge kaydirmasi (en buyuk fark {fk:.5f}; d isim1 {np.round(d['isim1'], 2).tolist()})", fk < 1e-3 and abs(float(d['isim1'][0])) > 5, fk)
    m_ = re.search(r"DOKU_KAYF = ([0-9.]+)\n", (YAMA / "siparis_kapi.py").read_text(encoding="utf-8"))
    kontrol("R -> I kaydirma kontrolu: esik siparis_kapi.py'de (DOKU_KAYF)", m_ is not None)
    if m_ is None: return
    ek = float(m_.group(1)); j2 = src.index('# ChatGPT "&"'); blok = src[i:j2]
    sat = "    L = lab(reg[sec]) + d[None, :] * a[sec][:, None]"; kon = "    x, y = K[ad]; a, m = ic(ad); h, w = a.shape\n    d = Lana - ortanca(ad)"
    kontrol("renk_uyum.py: kaydirma satiri, kaydirma_ri esleme ONCESI ve doku_olcum.json'a yazim", sat in blok and kon in blok
            and blok.index("_de.kaydirma_ri(_R8, P, z, K)") < blok.index("_de.esle(P, z, K, OGELER)") and "kaydirma_ri=_kri" in src)
    if sat not in blok or kon not in blok: return
    mut = [("temiz (eslemeli)", blok, True),
           ("I'ye +2 L*", blok.replace(sat, "    L = lab(reg[sec]) + (d + np.array([2.0, 0, 0], np.float32))[None, :] * a[sec][:, None]"), False),
           ("I'ye -2 L*", blok.replace(sat, "    L = lab(reg[sec]) + (d - np.array([2.0, 0, 0], np.float32))[None, :] * a[sec][:, None]"), False),
           ("yanlis oge (isim1 <-> cember)", blok.replace(kon, "    x, y = K[{'isim1': 'cember', 'cember': 'isim1'}.get(ad, ad)]; a, m = ic(ad); h, w = a.shape\n    d = Lana - ortanca(ad)"), False),
           ("alfasiz kaydirma", blok.replace(sat, "    L = lab(reg[sec]) + d[None, :]"), False)]
    for ad, kod, bek in mut:
        Pe, gl = kos(kod, esle=True); kr = gl.get('_kri') or {}; en = max(kr.values()) if kr else None
        esle_kostu = bool(gl.get('_doku_esle')) and float(np.abs(Pe - P).max()) > 0
        ok = en is not None and esle_kostu and set(kr) == {'isim1', 'cember'} and ((en <= ek) is bek)
        kontrol(f"R -> I kaydirma ({'PASS' if bek else 'FAIL'} beklenir) {ad}: oge basina en buyuk dE76 {kr} (esik {ek}; esleme kostu {esle_kostu})", ok, kr)
    ks = (YAMA / "siparis_kapi.py").read_text(encoding="utf-8")
    kontrol("kapi j: farkd6 / uc3 referansi girdi_beklenen (F1); kaydirma_ri doku_olcum.json'dan, yoksa / esik ustu ENGEL", "_de.girdi_beklenen(_O, z, K)[0]" in ks
            and "once=_O, girdi=_Ig" in ks and "_kr = dict(_dj.get('kaydirma_ri') or {})" in ks
            and "(['kaydirma_ri'] if (not isinstance(v_.get('kaydirma_ri'), (int, float)) or v_['kaydirma_ri'] > DOKU_KAYF) else [])" in ks
            and "'kaydirma_ri: '" in ks and "kaydirma_formul" not in ks)


yerel_leke_testi()
beklenen_testi()
f1_kaydirma_testi()
print("halka_yama testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
