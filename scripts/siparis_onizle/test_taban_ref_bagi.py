#!/usr/bin/env python3
"""Motor ref <-> halka_yama tabani bagi (10 Ara 2026, #120 incelemesi DUSUK-d; #121 incelemesi madde 1 ve 6). Ag KAPALI, git gerekmez.

siparis-giris GPT_REF varsayilani degisir de halka_yama/TABAN_<sha>.sha256, bindir.sh ve bindir.sh'i cagiran islerin motor checkout'lari
ayni commit'e cekilmezse, bindir.sh 'motor tabani ... degil' ile cikis 1 verir (MB siparisi / test durur). Bu test kaymayi push aninda yakalar:
  1) halka_yama altinda TEK TABAN_*.sha256 var ve adi TABAN_<GPT_REF[:8]>.sha256; bindir.sh ayni dosyayi ve kisa sha'yi kullanir.
  2) .github/workflows altindaki HER is akisi YAML olarak okunur (tirnak, bosluk, cok satirli `with:` bicimi fark etmez): run adiminda
     halka_yama/bindir.sh cagiran her isin motor_gpt checkout ref'i GPT_REF (siparis-giris'te "${{ env.GPT_REF }}").
     Kapsam bugun: siparis-giris 1, siparis-yardimci 5, hat-o2-test 1, galeri-yeni-altin 2 checkout.
  3) Sayim kapisi: her dosyada YAML'in buldugu motor_gpt checkout sayisi, metindeki `sparse-checkout: motor_gpt` sayisina esit
     (ayristirici bir bicimi kacirirsa FAIL); siparis-yardimci'de tam 5.
  4) bilinen FAIL (metin mutasyonlari, dosyalar degismez): GPT_REF tek karakter; ikinci TABAN dosyasi; siparis-yardimci bir checkout'u
     tek tirnakla / cift boslukla / cok satirli with: ile baska ref'e (M12-M14); hat-o2 ve galeri checkout'u baska ref'e."""
import re
import socket
import sys
from pathlib import Path

import yaml


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok
KOK = Path(__file__).resolve().parents[2]
WF = KOK / ".github/workflows"
HY = KOK / "scripts/siparis_onizle/halka_yama"
BEKLENEN = {"siparis-giris.yml": 1, "siparis-yardimci.yml": 5, "hat-o2-test.yml": 1, "galeri-yeni-altin.yml": 2}
HATA = []
BASKA = "d05dccb0e83da6aecb6608a741a84c86ff200867"


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def gpt_ref(giris):
    m = re.findall(r"^  GPT_REF: \$\{\{ vars\.SIPARIS_GPT_REF \|\| '([0-9a-f]{40})' \}\}", giris, re.M)
    return m[0] if len(m) == 1 else None


def metin_sayim(metin):
    """Metindeki motor_gpt (tam, alt dizin degil) sparse-checkout sayisi; tirnak / bosluk / blok skaler bicimlerinden bagimsiz."""
    return len(re.findall(r"sparse-checkout:[ \t]*(?:[|>][-+]?[ \t]*\n[ \t]+)?[\"']?motor_gpt[\"']?[ \t]*(?=[,}\n#])", metin))


_YC = {}


def yukle(metin):
    if metin not in _YC:
        _YC[metin] = yaml.load(metin, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)) or {}
    return _YC[metin]


def motor_checkoutlar(metin):
    """YAML: [(is, ref, bindir_cagirir)] motor_gpt checkout'lari (sparse-checkout satirlarindan biri tam 'motor_gpt')."""
    y = yukle(metin)
    out = []
    for ad, j in (y.get("jobs") or {}).items():
        adimlar = j.get("steps") or []
        bd = any("halka_yama/bindir.sh" in str(s.get("run", "")) for s in adimlar)
        for s in adimlar:
            w = s.get("with") or {}
            if str(s.get("uses", "")).startswith("actions/checkout") and "motor_gpt" in str(w.get("sparse-checkout", "")).split():
                out.append((ad, str(w.get("ref", "")), bd))
    return out


def bag(ref, metinler, tabanlar, bindir):
    """Bulgular listesi (bos = bag tamam)."""
    k = ref[:8] if ref else "YOK"; b = []
    if tabanlar != [f"TABAN_{k}.sha256"]:
        b.append(f"taban {tabanlar}")
    if not (f'sha256sum -c --quiet "$Y/TABAN_{k}.sha256"' in bindir and f"motor tabani {k} degil" in bindir):
        b.append("bindir.sh taban satiri / hata metni")
    bd_dosya = {}
    for ad, m in metinler.items():
        co = motor_checkoutlar(m); ms = metin_sayim(m)
        if len(co) != ms:
            b.append(f"{ad}: YAML {len(co)} motor checkout != metin {ms}")
        for is_, r, bd in co:
            if not bd:
                continue
            bd_dosya[ad] = bd_dosya.get(ad, 0) + 1
            if r not in (ref, "${{ env.GPT_REF }}" if ad == "siparis-giris.yml" else ref):
                b.append(f"{ad}/{is_}: ref {r[:12]} != GPT_REF")
        if any("halka_yama/bindir.sh" in str(s.get("run", "")) for j in (yukle(m).get("jobs") or {}).values()
               for s in (j.get("steps") or [])) and ad not in bd_dosya:
            b.append(f"{ad}: bindir.sh cagriliyor ama motor_gpt checkout'u bulunamadi")
    for ad, n in BEKLENEN.items():
        if bd_dosya.get(ad, 0) != n:
            b.append(f"{ad}: bindir isi motor checkout {bd_dosya.get(ad, 0)} != {n}")
    if set(bd_dosya) - set(BEKLENEN):
        b.append(f"yeni bindir.sh kullanicisi: {sorted(set(bd_dosya) - set(BEKLENEN))} (BEKLENEN'e ekle)")
    return b


METIN = {p.name: p.read_text(encoding="utf-8") for p in sorted(WF.glob("*.yml"))}
METIN = {a: m for a, m in METIN.items() if "motor_gpt" in m or "bindir.sh" in m}   # yalniz ilgili dosyalar YAML ile okunur (hiz)
bindir = (HY / "bindir.sh").read_text(encoding="utf-8")
tabanlar = sorted(p.name for p in HY.glob("TABAN_*.sha256"))
REF = gpt_ref(METIN["siparis-giris.yml"])
kontrol("siparis-giris GPT_REF varsayilani tek ve 40 hex", REF is not None, REF)
b0 = bag(REF, METIN, tabanlar, bindir)
kontrol(f"bag tamam: TABAN_{(REF or 'YOK')[:8]}.sha256 tek, bindir.sh ayni, bindir cagiran islerin motor ref'leri GPT_REF "
        f"({', '.join(f'{a} {n}' for a, n in BEKLENEN.items())}), YAML sayimi = metin sayimi", not b0, b0)
kontrol("siparis-yardimci metin sayimi tam 5", metin_sayim(METIN["siparis-yardimci.yml"]) == 5, metin_sayim(METIN["siparis-yardimci.yml"]))

# 4) bilinen FAIL
YAR = METIN["siparis-yardimci.yml"]; SAT = f'        with: {{ ref: "{REF}", fetch-depth: 1, sparse-checkout: "motor_gpt", path: mg }}\n'
kontrol("mutasyon onkosulu: siparis-yardimci checkout satiri beklenen bicimde (5)", YAR.count(SAT) == 5, YAR.count(SAT))
MUT = {
    "GPT_REF tek karakter (taban cekilmedi)": ({"siparis-giris.yml": METIN["siparis-giris.yml"].replace(REF, ("0" if REF[0] != "0" else "1") + REF[1:], 1)}, None),
    "ikinci TABAN dosyasi (eski taban unutuldu)": ({}, tabanlar + ["TABAN_00000000.sha256"]),
    "M12 tek tirnakla baska ref": ({"siparis-yardimci.yml": YAR.replace(SAT, f"        with: {{ ref: '{BASKA}', fetch-depth: 1, sparse-checkout: 'motor_gpt', path: mg }}\n", 1)}, None),
    "M13 cift boslukla baska ref": ({"siparis-yardimci.yml": YAR.replace(SAT, f'        with: {{ ref:  "{BASKA}",  fetch-depth: 1,  sparse-checkout:  "motor_gpt", path: mg }}\n', 1)}, None),
    "M14 cok satirli with: ile baska ref": ({"siparis-yardimci.yml": YAR.replace(SAT, f"        with:\n          ref: {BASKA}\n          fetch-depth: 1\n"
                                                                                        "          sparse-checkout: |\n            motor_gpt\n          path: mg\n", 1)}, None),
    "hat-o2-test checkout baska ref": ({"hat-o2-test.yml": METIN["hat-o2-test.yml"].replace(f'ref: "{REF}"', f'ref: "{BASKA}"', 1)}, None),
    "galeri-yeni-altin 2. checkout baska ref": ({"galeri-yeni-altin.yml": METIN["galeri-yeni-altin.yml"][::-1].replace(f'ref: "{REF}"'[::-1], f'ref: "{BASKA}"'[::-1], 1)[::-1]}, None),
    "siparis-yardimci bir checkout silindi (sayi 5 degil)": ({"siparis-yardimci.yml": YAR.replace(SAT, "", 1)}, None),
    "sayim kapisi: yeni is akisinda YAML'in tanimadigi checkout bicimi (metin sayar, YAML saymaz)": ({"zz-yeni.yml": (
        "name: zz\non: {push: {}}\njobs:\n  a:\n    runs-on: ubuntu-24.04\n    steps:\n      - uses: ./.github/yerel-checkout\n"
        f'        with: {{ ref: "{BASKA}", fetch-depth: 1, sparse-checkout: "motor_gpt", path: mg }}\n')}, None),
}
for ad, (deg, tb) in MUT.items():
    mm = dict(METIN, **deg)
    degisti = any(mm[k] != METIN.get(k) for k in deg) or tb is not None
    r = gpt_ref(mm["siparis-giris.yml"]) or "YOK"
    bb = bag(r, mm, tb if tb is not None else tabanlar, bindir)
    kontrol(f"bilinen FAIL: {ad} -> bag FAIL ({bb[0][:70] if bb else 'bulgu yok'})", degisti and bool(bb), bb)
print("taban ref bagi testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
