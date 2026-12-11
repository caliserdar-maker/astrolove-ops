"""hazirla.py --duzen 9 testi (galeri duzeltme 11 Ara: 39 kart yeniden uretimi, canli 9'lu galeri 10 Ara yedegi 20261210_205601).
Canli eslesme 9'lu siradan (W09_PW -> r7, W10_WP -> r8); yanlis duzen / yanlis yedek siralari DUR ya da eslesmez. Ag yok (dosya sistemi).
Bilinen PASS + bilinen FAIL + mutasyon (SIRA9 / --duzen baglantisi bozulunca takim FAIL)."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image


def _ag_yok(*a, **k):
    raise RuntimeError("ag kapali (test)")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok

HERE = Path(__file__).resolve().parent
KAYNAK = (HERE / "hazirla.py").read_text(encoding="utf-8")
C = "ARIES_LEO"


def gorsel(tohum):
    r = np.random.default_rng(tohum)
    x = np.linspace(0, 1, 3000)[None, :, None]; y = np.linspace(0, 1, 2250)[:, None, None]
    z = np.zeros((2250, 3000, 1))
    a = (np.concatenate([x * 200 + 20 + z, y * 180 + 30 + z, (x + y) * 90 + 10 + z], 2) + r.integers(0, 40, (1, 1, 3))).clip(0, 255)
    b = r.integers(0, 2250 - 400); a[b:b + 400, 600:2400] = r.integers(0, 255, 3)   # kartlari ayiran blok
    return Image.fromarray(a.astype(np.uint8))


def kur(d, canli_sira, eslesme):
    """eslesme: {ek: canli sira} -> o siraya girdi dosyasinin aynisi; diger siralar farkli gorsel"""
    g, c, m = d / "g", d / "c", d / "m"
    for p in (g, c, m):
        p.mkdir(parents=True, exist_ok=True)
    gir = {"W09_PW": gorsel(9), "W10_WP": gorsel(10)}
    for ek, im in gir.items():
        im.save(g / f"{C}_{ek}.jpg", quality=95)
    for r in canli_sira:
        ek = next((e for e, s in eslesme.items() if s == r), None)
        (gir[ek] if ek else gorsel(100 + r)).save(c / f"r{r}_{1000 + r}.jpg", quality=85)


def tablo(kaynak, ad):
    """kaynak metindeki modul duzeyi sozluk (SIRA / SIRA9) ya da galeri_api DUZEN9['KART_RANK'] (ast; ithal etmeden)"""
    import ast
    for n in ast.parse(kaynak).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == ad:
            if isinstance(n.value, ast.Call):   # DUZEN9 = dict(..., KART_RANK={...}, ...)
                return ast.literal_eval(next(k.value for k in n.value.keywords if k.arg == "KART_RANK"))
            return ast.literal_eval(n.value)
    return None


def kos(kaynak, d, duzen):
    t = d / "hazirla.py"; t.write_text(kaynak, encoding="utf-8")
    p = subprocess.run([sys.executable, str(t), "--girdi", str(d / "g"), "--cift", C, "--manifest", str(d / "m"), "--canli", str(d / "c"),
                        "--sadece", "W09_PW,W10_WP"] + ([] if duzen is None else ["--duzen", str(duzen)]) + ["--is-cikti", str(d / "IS.json"), "--rapor", str(d / "R.json")],
                       capture_output=True, text=True, timeout=300)
    R = json.loads((d / "R.json").read_text()) if (d / "R.json").exists() else {}
    IS = json.loads((d / "IS.json").read_text()) if (d / "IS.json").exists() else {}
    return p.returncode, R, IS, p.stdout + p.stderr


def takim(kaynak):
    S = []
    def kk(ad, ok, bilgi=""):
        S.append((ad, bool(ok), str(bilgi)[:300]))
    # inceleme ORTA-1: 7 ekin hepsi (W03, W06-W11) yazicinin (galeri_api DUZEN9) sirasiyla birebir; 11'li tablo degismedi
    g9 = tablo((HERE / "galeri_api.py").read_text(encoding="utf-8"), "DUZEN9")
    kk("SIRA9 == galeri_api DUZEN9 KART_RANK (7 ek)", tablo(kaynak, "SIRA9") == g9 and g9 and len(g9) == 7, (tablo(kaynak, "SIRA9"), g9))
    kk("SIRA (11) degismedi", tablo(kaynak, "SIRA") == {"W03_KISISEL": 3, "W06_GENEL": 6, "W07_MB": 7, "W08_DB": 8, "W09_PW": 9,
                                                         "W10_WP": 10, "W11_CI": 11}, tablo(kaynak, "SIRA"))
    with tempfile.TemporaryDirectory() as td:
        d = Path(td) / "a"; kur(d, range(1, 10), {"W09_PW": 7, "W10_WP": 8})
        rc, R, IS, o = kos(kaynak, d, 9)
        kk("PASS duzen 9: W09 canli r7, W10 canli r8 ile eslesir, ikisi de islenir", rc == 0 and R.get("durum") == "PASS"
           and sorted(IS) == [f"{C}_W09_PW.jpg", f"{C}_W10_WP.jpg"] and R.get("duzen") == 9, (rc, R.get("durum"), R.get("hata"), R.get("islenmeyen"), o[-200:]))
        rc, R, IS, o = kos(kaynak, d, 11)
        kk("FAIL ayni 9'lu yedek duzen 11 ile: r9 / r10 yanlis karta bakar -> eslesme yok, islenmez (DUR)", rc != 0 and not IS
           and R.get("durum") == "DUR", (rc, R.get("durum"), R.get("islenmeyen")))
        d = Path(td) / "b"; kur(d, range(1, 10), {"W09_PW": 9, "W10_WP": 10})
        rc, R, IS, o = kos(kaynak, d, 9)
        kk("FAIL duzen 9, kart canlida 11'lik sirada (r9): W09 eslesmez, islenmez", f"{C}_W09_PW.jpg" not in IS
           and any("W09_PW" in x and "r7" in x for x in R.get("islenmeyen") or []), (rc, R.get("durum"), R.get("islenmeyen")))
        d = Path(td) / "c"; kur(d, range(1, 12), {"W09_PW": 7, "W10_WP": 8})
        rc, R, IS, o = kos(kaynak, d, 9)
        kk("FAIL duzen 9, yedekte r1..r11 (11'lik okuma): DUR", rc != 0 and R.get("durum") == "DUR"
           and any("r1..r9" in x for x in R.get("hata") or []), (rc, R.get("durum"), R.get("hata")))
        d = Path(td) / "f"; kur(d, list(range(1, 9)) + [10], {"W09_PW": 7, "W10_WP": 8})
        rc, R, IS, o = kos(kaynak, d, 9)
        kk("FAIL duzen 9, yedekte r1..r8 + r10 (eksik / kaymis sira): DUR (inceleme DUSUK-1)", rc != 0 and R.get("durum") == "DUR"
           and any("r1..r9" in x for x in R.get("hata") or []), (rc, R.get("durum"), R.get("hata")))
        d = Path(td) / "e"; kur(d, range(1, 12), {"W09_PW": 9, "W10_WP": 10})
        rc, R, IS, o = kos(kaynak, d, None)
        kk("PASS --duzen verilmeden (varsayilan 11): W09 r9, W10 r10 (inceleme DUSUK-2)", rc == 0 and R.get("durum") == "PASS"
           and R.get("duzen") == 11 and sorted(IS) == [f"{C}_W09_PW.jpg", f"{C}_W10_WP.jpg"], (rc, R.get("durum"), R.get("hata")))
        rc, R, IS, o = kos(kaynak, d, 11)
        kk("PASS duzen 11 (varsayilan davranis degismedi): W09 r9, W10 r10", rc == 0 and R.get("durum") == "PASS"
           and sorted(IS) == [f"{C}_W09_PW.jpg", f"{C}_W10_WP.jpg"], (rc, R.get("durum"), R.get("hata"), R.get("islenmeyen")))
    return S


MUTASYONLAR = [
    ("SIRA9 W09 r9", [("'W09_PW': 7, 'W10_WP': 8, 'W11_CI': 9}", "'W09_PW': 9, 'W10_WP': 8, 'W11_CI': 9}")]),
    ("duzen 9 -> SIRA", [("DUZEN_SIRA = {11: SIRA, 9: SIRA9}", "DUZEN_SIRA = {11: SIRA, 9: SIRA}")]),
    ("sira yerine SIRA", [("        c = canli.get(sira[ek])", "        c = canli.get(SIRA[ek])")]),
    ("9'lu yedek sira kapisi", [("    if a.duzen == 9 and canli and sorted(canli) != list(range(1, 10)):", "    if False:")]),
    ("9'lu yedek kapisi len > 9 gevsetmesi", [("    if a.duzen == 9 and canli and sorted(canli) != list(range(1, 10)):", "    if a.duzen == 9 and canli and len(canli) > 9:")]),
    ("SIRA9 W06 r6", [("SIRA9 = {'W03_KISISEL': 3, 'W06_GENEL': 4,", "SIRA9 = {'W03_KISISEL': 3, 'W06_GENEL': 6,")]),
    ("SIRA9 W11 r11", [("'W10_WP': 8, 'W11_CI': 9}", "'W10_WP': 8, 'W11_CI': 11}")]),
    ("SIRA9 W03 r2", [("SIRA9 = {'W03_KISISEL': 3,", "SIRA9 = {'W03_KISISEL': 2,")]),
    ("SIRA9 W07 / W08 yer degistirir", [("'W07_MB': 5, 'W08_DB': 6, 'W09_PW': 7, 'W10_WP': 8, 'W11_CI': 9}", "'W07_MB': 6, 'W08_DB': 5, 'W09_PW': 7, 'W10_WP': 8, 'W11_CI': 9}")]),
    ("--duzen varsayilan 9", [("ap.add_argument('--duzen', type=int, default=11,", "ap.add_argument('--duzen', type=int, default=9,")]),
]


def yml_kapi():
    """galeri-yeni-altin.yml: duzen girdi kapisi (bash) + uret adimi hazirla'ya --duzen gecirir"""
    import re
    y = (HERE.parent.parent / ".github/workflows/galeri-yeni-altin.yml").read_text(encoding="utf-8")
    sat = [l.strip() for l in y.splitlines() if '"$DZ"' in l and ("[[" in l or "if [" in l)]
    S = []
    S.append(("yml: duzen kapisi satirlari (2) var", len(sat) == 2, sat))
    S.append(("yml: uret hazirla --duzen \"$DZ\" alir", y.count('--sadece "$IS" --duzen "$DZ"') == 1, ""))
    S.append(("yml: duzen girdisi choice 11 | 9", re.search(r'duzen: \{[^}]*options: \["11", "9"\], default: "11"\}', y) is not None, ""))
    bash = shutil.which("bash")
    for ad, env, bek in (("PASS 9 + uret + 20261210_205601", dict(DZ="9", MOD="uret", YD="20261210_205601"), 0),
                         ("PASS 11 + liste", dict(DZ="11", MOD="liste", YD=""), 0),
                         ("FAIL 9 + baska yedek", dict(DZ="9", MOD="uret", YD="20261211_010203"), 1),
                         ("FAIL 9 + kart78", dict(DZ="9", MOD="kart78", YD="20261210_205601"), 1),
                         ("FAIL duzen 10", dict(DZ="10", MOD="uret", YD="20261210_205601"), 1)):
        p = subprocess.run([bash, "-e", "-c", "\n".join(sat)], env=dict(os.environ, **env), capture_output=True, text=True)
        S.append((f"yml kabuk: {ad}", (p.returncode == 0) == (bek == 0), (p.returncode, p.stdout[-120:])))
    return S


def main():
    S = takim(KAYNAK) + yml_kapi()
    for ad, ok, b in S:
        print(("PASS " if ok else "FAIL ") + ad + ("" if ok else f" | {b}"))
    for ad, pr in MUTASYONLAR:
        k = KAYNAK
        for e, y in pr:
            if k.count(e) != 1:
                S.append((f"MUTASYON {ad}: desen bulunamadi", False, e)); print(f"FAIL MUTASYON {ad}: desen {k.count(e)} kez"); break
            k = k.replace(e, y)
        else:
            f = sum(1 for _, ok, _ in takim(k) if not ok)
            S.append((f"MUTASYON {ad}", f > 0, f)); print(("PASS" if f else "FAIL") + f" MUTASYON {ad}: takim FAIL veriyor ({f} test)")
    n = sum(1 for _, ok, _ in S if ok)
    print(f"SONUC: {n}/{len(S)} " + ("PASS" if n == len(S) else "FAIL"))
    return 0 if n == len(S) else 1


if __name__ == "__main__":
    sys.exit(main())
