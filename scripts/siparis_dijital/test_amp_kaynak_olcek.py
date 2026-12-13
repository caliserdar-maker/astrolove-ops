#!/usr/bin/env python3
"""amp_eski.kapi_amp kaynak_W testleri (10 Ara, oncelik 1: tek JPG A2 -> A4/A3 kucultmede & kapisi yanlis FAIL).
Sentetik sayfa; musteri verisi yok. Aile sayfasi: beklenen satir aile olceginde cizilir, kagit + murekkep; tek JPG gibi INTER_AREA ile
kucultulur. Bilinen PASS: kaynak_W ile temiz sayfa. Bilinen FAIL: ayni sayfada son kelime kaymis / & kaymis / harf eksik (kaynak_W ile);
eski davranis (kaynak_W yok) temiz sayfada FAIL (duzeltilen hata). kaynak_W <= W: eski davranisla ayni rapor.
Font ve pilot12 kisisel-v1 dalindan: KISISEL_KOK ZORUNLU (o daldan cikarilmis scripts/kisisel + assets koku; hat-o1-test is akisi
test adimindan ONCE cikarir). Test ag acmaz (soket kapali; depo CLAUDE.md test agi maddesi).
Kullanim: python3 scripts/siparis_dijital/test_amp_kaynak_olcek.py -> SONUC n/n PASS (cikis 1 = FAIL)."""
import os
import socket
import sys
import urllib.request
from pathlib import Path

import cv2
import numpy as np

BURA = Path(__file__).resolve().parent
sys.path.insert(0, str(BURA))
sonuc = []


def k(ad, kosul, ayr=""):
    sonuc.append(bool(kosul)); print(("PASS " if kosul else "FAIL ") + ad + ("" if kosul else f"  [{ayr}]"), flush=True)


def _ag_yok(*a, **kw):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok
urllib.request.urlopen = _ag_yok

if not os.environ.get("KISISEL_KOK") or not (Path(os.environ["KISISEL_KOK"]) / "scripts" / "kisisel" / "pilot12.py").exists():
    print("FAIL KISISEL_KOK yok ya da scripts/kisisel/pilot12.py icermiyor"); print("SONUC 0/1 FAIL"); sys.exit(1)
KK = Path(os.environ["KISISEL_KOK"])
sys.path.insert(0, str(KK / "scripts" / "kisisel"))
import pilot12  # noqa: E402
import amp_eski  # noqa: E402

CIZ = getattr(pilot12.ciz_cap, "eski", pilot12.ciz_cap)
FP, WG = pilot12.FONT_DIR / pilot12.TAG_FONT, pilot12.TAG_W
METIN = "FOREVER AND ALWAYS, MY LOVE & LIGHT"
WK = int(os.environ.get("AMP_TEST_WK", "3508"))               # aile sayfasi genisligi (A3 300 dpi); oran A serisi
HK = int(round(WK * 7016 / 4960))
A = amp_eski.amp_alfa()


def kelimeler(el, punto):
    """Cok kelimeli ilk metin parcasinin kelime pencereleri (aile olcegi, satir E koordinati): amp_eski.kapi_amp ile ayni onek cizimi."""
    tur, a, b = el[0]
    ks = METIN.split("&")[0].split()
    gen = lambda q: CIZ(FP, WG, punto, q)[0].width  # noqa: E731
    out = []
    for i, kw in enumerate(ks):
        sag = gen(" ".join(ks[:i + 1]))
        out.append((kw, a + sag - gen(kw), a + sag))
    return out


def aile(kusur=None):
    """Aile sayfasi: kagit 236 + hafif gren, beklenen satir (aile olceginde) murekkep. kusur: (tur, eleman sirasi, dx); tur 'kay' / 'sil'
    elemana, 'kelime' ilk (cok kelimeli) parcanin o sirali KELIMESINE uygulanir. Doner sayfa, elemanlar, kelime pencereleri (sayfa x'i)."""
    cap = 71.0 * WK / 2400
    E, el, bilgi = amp_eski._beklenen(CIZ, FP, WG, METIN, cap, A)
    kel = kelimeler(el, bilgi.get("punto"))
    pad = int(cap)                                             # kaydirma payi (satir kirpimi murekkebe dayali)
    E = np.pad(E, ((0, 0), (pad, pad)))
    if kusur:
        tur, j, dx = kusur
        _, a, b = kel[j] if tur == "kelime" else el[j]
        a, b = int(round(a)) + pad, int(round(b)) + pad
        parca = E[:, a:b].copy(); E[:, a:b] = 0
        if tur in ("kay", "kelime"):
            E[:, a + dx:b + dx] = np.maximum(E[:, a + dx:b + dx], parca)
        elif tur == "sil":                                     # elemanin ilk 1/4'u (ilk harf) silinir
            E[:, a + (b - a) // 4:b] = parca[:, (b - a) // 4:]
    rng = np.random.default_rng(7)
    S = np.full((HK, WK, 3), 236, np.float32) + rng.normal(0, 1.5, (HK, WK, 1))
    y0, x0 = int(HK * 0.80), (WK - E.shape[1]) // 2
    S[y0:y0 + E.shape[0], x0:x0 + E.shape[1]] -= E[..., None] * np.array([150, 160, 175], np.float32)
    return np.clip(S, 0, 255).astype(np.uint8), el, [(kw, x0 + pad + a, x0 + pad + b) for kw, a, b in kel]


def kucult(S, w):
    return cv2.resize(S, (w, int(round(w * 7016 / 4960))), interpolation=cv2.INTER_AREA)


def kapi(P, kw):
    return amp_eski.kapi_amp(P, METIN, CIZ, FP, WG, y_bant=(0.70, 0.97), kaynak_W=kw)


S, EL, KEL = aile()
WT = int(round(WK * 2480 / 3508))                                # A3 -> A4 orani
P = kucult(S, WT)
r = kapi(P, WK)
k(f"bilinen PASS: temiz sayfa {WK} -> {WT} px, kaynak_W ile PASS (f {r.get('f')}, d {r.get('d')})", r.get("PASS") is True, r)
k("rapor: kaynak_olcek = WK / WT", abs(r.get("kaynak_olcek", 0) - WK / WT) < 1e-3, r.get("kaynak_olcek"))
# kelime pencereleri (inceleme PR114 b2): ilk parcanin her kelimesinin rapor kutusu merkezi gercek konumun (sayfa olcegi) +-2 px icinde
km = [e for e in r.get("elemanlar", []) if e["tur"] == "metin"][:len(KEL)]
sapma = [round((e["kutu"][0] + e["kutu"][2]) / 2 - (a + b) / 2 * WT / WK, 2) for e, (_, a, b) in zip(km, KEL)]
k(f"kelime kutulari gercek konumda (+-2 px; {len(KEL)} kelime, sapma {sapma})", len(km) == len(KEL) and all(abs(x) <= 2 for x in sapma), sapma)
r0 = kapi(P, None)
k(f"duzeltilen hata: ayni sayfa kaynak_W yok (eski davranis) FAIL (d {r0.get('d')})", r0.get("PASS") is False, r0)
r1 = kapi(S, WK)
r2 = kapi(S, None)
k("kaynak_W = W (aile sayfasinin kendisi): eski davranisla ayni rapor", r1 == r2 and r1.get("PASS") is True, (r1.get("d"), r2.get("d")))
r3 = kapi(P, WT // 2)
k("kaynak_W < W: eski davranisla ayni rapor (yalniz kucultmede devreye girer)", r3 == r0, (r3.get("d"), r0.get("d")))

cap_k = 71.0 * WK / 2400
ia = [j for j, e in enumerate(EL) if e[0] == "amp"][0]
im = len(EL) - 1
for ad, kus in (("son metin parcasi kaymis", ("kay", im, int(0.3 * cap_k))), ("& kaymis", ("kay", ia, int(0.3 * cap_k))),
                ("son metin parcasinin ilk harfi silinmis", ("sil", im, 0)),
                ("cok kelimeli parcada 'MY' kaymis", ("kelime", 3, int(0.3 * cap_k))),
                ("cok kelimeli parcada 'ALWAYS,' kaymis", ("kelime", 2, int(0.3 * cap_k)))):
    Sk, _, _ = aile(kus)
    rk = kapi(kucult(Sk, WT), WK)
    k(f"bilinen FAIL: {ad} -> kaynak_W ile FAIL (f {rk.get('f')}, d {rk.get('d')})", rk.get("PASS") is False, rk)

print(f"SONUC {sum(sonuc)}/{len(sonuc)} {'PASS' if all(sonuc) else 'FAIL'}")
sys.exit(0 if all(sonuc) else 1)
