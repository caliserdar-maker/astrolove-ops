#!/usr/bin/env python3
"""ISIM_DUZEN B yerlesimi testi (2 Ara 2026, Serdar KARARLAR_20261202_137). Ag kapali. GERCEK kod: halka_yama/siparis_uret.py'nin ISIM_DUZEN
blogu (kaynaktan ayiklanip calistirilir) + GERCEK motor sablonu (d2b414ee olustur_alfa_sablon.py, git'ten; ALFA_TEMIZ=0 yalniz temizlik adimini
atlar, konumlar ayni). Bilinen PASS: AQUARIUS_PISCES ve asimetrik CAPRICORN_SAGITTARIUS / ARIES_LEO: sonsuz merkezi x 3600 (+-1), semboller sonsuzdan
esit 600 px (Serdar 3 Ara: 2 kat; once 300), satir cember capi icinde, uc oge ayni dikey merkezde, satir merkezi = (blok alti + mesaj ustu) / 2 (+-1), isim1 / isim2 yok, tam sablon yazildi.
Bilinen FAIL: eski satir ortalamasi (14b3fa9d..1b12b5cc) AQUARIUS_PISCES'te sonsuzu 3600'den > 30 px kaydirir (inceleme YUKSEK 1).
Kullanim: python test_isim_duzen.py   (git: d2b414ee nesnesi gerekir; CI fetch eder)"""
import os, socket, subprocess, sys, tempfile
from pathlib import Path
import numpy as np


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
KOK = Path(__file__).resolve().parents[2]
URET = KOK / "scripts/siparis_onizle/halka_yama/siparis_uret.py"
HATA = []


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def blok(src):
    b = src[src.index("    DUZEN = os.environ.get('ISIM_DUZEN', '')"):src.index("np.savez_compressed(f'{IS}/{c}_alfa.npz', **z)")]
    return "\n".join(l[4:] for l in b.splitlines())


def bb(z, ad):
    i = [str(a) for a in z["_ad"]].index(ad); x, y = z["_konum"][i]; ys, xs = np.nonzero(z[ad] > 0)
    return x + xs.min(), y + ys.min(), x + xs.max() + 1, y + ys.max() + 1


def kos(kod, sablon, duzen, td, mesaj="", bosluk=None):
    z = dict(np.load(sablon)); kon = z["_konum"].copy(); IS = str(td); c = "X"
    g = dict(np=np, os=os, sys=sys, z=z, kon=kon, IS=IS, c=c, log=lambda *a: None)
    os.environ["ISIM_DUZEN"] = duzen; os.environ["MESAJ_SATIRI"] = mesaj
    if bosluk is None:
        os.environ.pop("ISIM_DUZEN_B_BOSLUK", None)
    else:
        os.environ["ISIM_DUZEN_B_BOSLUK"] = str(bosluk)
    exec(kod, g)
    return g["z"]


with tempfile.TemporaryDirectory() as t:
    td = Path(t); m = td / "motor"
    subprocess.run(f"git -C {KOK} archive d2b414ee motor_gpt | tar -x -C {td}", shell=True, check=True); (td / "motor_gpt").rename(m)
    sab = (m / "olustur_alfa_sablon.py").read_text().replace("'/home/claude/blender/'", repr(str(m) + "/")).replace(
        "sys.path.insert(0, '/home/claude/blender')", f"sys.path.insert(0, {str(m)!r})").replace("'/home/claude/motor_klon/motor/font/'", repr(str(m / "font") + "/"))
    (m / "sablon_t.py").write_text(sab)
    import json
    _c = json.loads((m / "cember.json").read_text())["cember"]; CX, R = _c["cx"], _c["R"]
    yeni = blok(URET.read_text())
    ESKI = """            x_bas = 3600 - (gen['kucuk1'] + gen['sonsuz'] + gen['kucuk2'] + 2 * bos_) / 2
            xs_hedef = {'kucuk1': x_bas, 'sonsuz': x_bas + gen['kucuk1'] + bos_, 'kucuk2': x_bas + gen['kucuk1'] + gen['sonsuz'] + 2 * bos_}"""   # 1b12b5cc satir ortalamasi
    _y = blok(URET.read_text()).splitlines()
    _i = next(i for i, l in enumerate(_y) if "s_sol = 3600" in l)
    eski = "\n".join(_y[:_i] + ["\n".join(x[4:] for x in ESKI.splitlines())] + _y[_i + 2:])
    for cift, i1, i2 in (("AQUARIUS_PISCES", "AQUARIUS", "PISCES"), ("CAPRICORN_SAGITTARIUS", "CAPRICORN", "SAGITTARIUS"), ("ARIES_LEO", "ARIES", "LEO"), ("CAPRICORN_CAPRICORN", "CAPRICORN", "CAPRICORN"), ("AQUARIUS_AQUARIUS", "AQUARIUS", "AQUARIUS")):
        f = td / f"{cift}.npz"
        r = subprocess.run([sys.executable, str(m / "sablon_t.py"), cift, i1, i2, "Two Signs, One Story", str(f)], env=dict(os.environ, ALFA_TEMIZ="0"),
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-600:]
        z0 = dict(np.load(f)); z = kos(yeni, f, "B", td)
        k1, s_, k2 = bb(z, "kucuk1"), bb(z, "sonsuz"), bb(z, "kucuk2")
        blok_alt = max(bb(z0, "ana")[3], bb(z0, "cember")[3]); tag_ust = bb(z0, "tagline")[1]
        cy = [(q[1] + q[3]) / 2 for q in (k1, s_, k2)]
        kontrol(f"{cift} B: sonsuz merkezi x 3600 (+-1)", abs((s_[0] + s_[2]) / 2 - 3600) <= 1, str(s_))
        kontrol(f"{cift} B: semboller sonsuzdan esit 600 px (Serdar 3 Ara, 2 kat)", abs((s_[0] - k1[2]) - 600) <= 1 and abs((k2[0] - s_[2]) - 600) <= 1, f"{s_[0] - k1[2]} {k2[0] - s_[2]}")
        kontrol(f"{cift} B: satir cember capini asmaz", k1[0] >= CX - R and k2[2] <= CX + R, f"{k1[0]} {k2[2]} cember {CX - R:.0f}-{CX + R:.0f}")
        kontrol(f"{cift} B: uc oge ayni dikey merkez, satir = (blok alti + mesaj ustu) / 2", max(cy) - min(cy) <= 1 and abs(cy[1] - (blok_alt + tag_ust) / 2) <= 1,
                f"{cy} {(blok_alt + tag_ust) / 2}")
        kontrol(f"{cift} B: isim1 / isim2 yok, tam sablon var, diger ogeler ayni", "isim1" not in z and "isim2" not in z and (td / "X_alfa_tam.npz").exists()
                and all(bb(z, a) == bb(z0, a) for a in ("ana", "cember", "tagline")))
        za = kos(yeni, f, "A", td)
        kontrol(f"{cift} A: isimler yok, ogeler yerinde", "isim1" not in za and all(bb(za, a) == bb(z0, a) for a in ("kucuk1", "kucuk2", "sonsuz", "tagline")))
        zb = kos(yeni, f, "", td)
        kontrol(f"{cift} bos: degismedi", sorted(map(str, zb["_ad"])) == sorted(map(str, z0["_ad"])) and np.array_equal(zb["_konum"], z0["_konum"]))
        # 3 Ara MESAJ_SATIRI=yok (yalniz B): tagline cizilmez; satir merkezi = (blok alti + (10800 - cember ustu)) / 2; 600 ve 300 px
        for bos in (600, 300):
            zy = kos(yeni, f, "B", td, "yok", None if bos == 600 else bos)
            k1, s_, k2 = bb(zy, "kucuk1"), bb(zy, "sonsuz"), bb(zy, "kucuk2"); cy = [(q[1] + q[3]) / 2 for q in (k1, s_, k2)]
            hedef = (blok_alt + (10800 - bb(z0, "cember")[1])) / 2
            kontrol(f"{cift} B mesajsiz {bos}: tagline yok, isim yok, sonsuz x 3600, bosluk {bos}, satir y = denge noktasi",
                    "tagline" not in zy and "isim1" not in zy and abs((s_[0] + s_[2]) / 2 - 3600) <= 1 and abs((s_[0] - k1[2]) - bos) <= 1
                    and abs((k2[0] - s_[2]) - bos) <= 1 and max(cy) - min(cy) <= 1 and abs(cy[1] - hedef) <= 1
                    and all(bb(zy, a) == bb(z0, a) for a in ("ana", "cember")), f"{cy} {hedef} {s_}")
        if cift == "AQUARIUS_PISCES":
            ze = kos(eski, f, "B", td); se = bb(ze, "sonsuz")
            kontrol("bilinen FAIL: eski satir ortalamasi sonsuzu > 30 px kaydirir (kapi c FAIL verirdi)", abs((se[0] + se[2]) / 2 - 3600) > 30, str(se))
    for d_, m_ in (("A", "yok"), ("", "yok"), ("B", "evet")):
        try:
            kos(yeni, td / "AQUARIUS_PISCES.npz", d_, td, m_); ok = False
        except SystemExit as e:
            ok = e.code == 8
        kontrol(f"bilinen FAIL: MESAJ_SATIRI={m_} ISIM_DUZEN={d_!r} -> cikis 8", ok)
    os.environ["ISIM_DUZEN"] = "C"; os.environ["MESAJ_SATIRI"] = ""
    try:
        kos(yeni, td / "AQUARIUS_PISCES.npz", "C", td); ok = False
    except SystemExit as e:
        ok = e.code == 7
    kontrol("bilinen FAIL: ISIM_DUZEN C -> cikis 7", ok)
print("isim_duzen testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
