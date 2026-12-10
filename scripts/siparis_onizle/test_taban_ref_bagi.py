#!/usr/bin/env python3
"""Motor ref <-> halka_yama tabani bagi (10 Ara 2026, #120 incelemesi DUSUK-d; #121 incelemesi madde 1, 6 ve 2. tur DUSUK-1..4). Ag KAPALI, git gerekmez.

siparis-giris GPT_REF varsayilani degisir de halka_yama/TABAN_<sha>.sha256, bindir.sh ve bindir.sh'i cagiran islerin motor checkout'lari
ayni commit'e cekilmezse, bindir.sh 'motor tabani ... degil' ile cikis 1 verir (MB siparisi / test durur). Bu test kaymayi push aninda yakalar:
  1) halka_yama altinda TEK TABAN_*.sha256 var ve adi TABAN_<GPT_REF[:8]>.sha256; bindir.sh ayni dosyayi ve kisa sha'yi kullanir.
  2) .github/workflows altindaki HER is akisi YAML olarak okunur (tirnak, bosluk, cok satirli `with:` bicimi fark etmez). Bir is, run
     metninde (yorumlar haric) `bindir.sh` gecen her bicimle (`cd halka_yama && bash ./bindir.sh`, `$H/bindir.sh` dahil) bindir
     kullanicisi sayilir. Her bindir isinde: en az bir motor checkout'u olmali; motor checkout'larinin ve ayni `path`'e yazan diger her
     checkout'un ref'i GPT_REF (siparis-giris'te "${{ env.GPT_REF }}"). Motor checkout = sparse-checkout ogelerinden biri motor_gpt
     ya da altindaki bir yol (motor_gpt/, /motor_gpt, ./motor_gpt, motor_gpt/font ...).
  3) GPT_REF ezilemez: hicbir is akisinda is ya da adim duzeyinde `env: GPT_REF` yok, run metninde GPT_REF atamasi ya da GPT_REF'i GITHUB_ENV'e
     yazan satir yok; ust duzey env GPT_REF yalniz siparis-giris'te ve YAML'da da beklenen ifade.
  4) Sayim kapisi: her dosyada YAML'in buldugu motor checkout sayisi, metinde degeri motor_gpt iceren `sparse-checkout:` sayisina esit
     (ayristirici bir bicimi kacirirsa FAIL); siparis-yardimci'de tam 5. Dosya metninde (yorumlar haric) `bindir.sh` geciyor ama hicbir
     isin run adiminda taninmiyorsa FAIL. Kapsam bugun: siparis-giris 1, siparis-yardimci 5, hat-o2-test 1, galeri-yeni-altin 2; listede
     olmayan yeni bindir kullanicisi FAIL.
  5) bilinen FAIL (metin mutasyonlari, dosyalar degismez): asagidaki MUT sozlugu (M12-M14 ve 2. tur mut 5, 7, 8, 10, 11 dahil).
  6) Taranan dosyalar: .github/workflows/*.yml ve *.yaml + .github/actions/**/action.yml|yaml (composite action'in runs.steps'i tek is
     sayilir; composite icinde bindir.sh cagrisi BEKLENEN'de olmadigi icin FAIL).
Bilinen sinirlar (#121 3. tur incelemesi; bu test YAKALAMAZ, son guvence calisma aninda bindir.sh'in sha256 kontroludur: motor
tabani TABAN_<sha>.sha256 ile uyusmazsa bindir.sh 'motor tabani ... degil' ile acik FAIL / cikis 1 verir):
  - GPT_REF repo degiskeni (vars.SIPARIS_GPT_REF) tanimlanirsa uretim onu kullanir; test yalniz varsayilani gorur.
  - B5: bindir yolu env degiskeniyle verilirse (env: {B: .../bindir.sh} + run: bash "$B"); B9: ad parcalanirsa ("bin""dir.sh",
    $X.sh); B10: bindir.sh'i cagiran sarmalayici betik (run'da yalniz sarmalayici adi gecer).
  - B12 / B13: GITHUB_ENV'e dolayli yazim (degiskende tutulan ad, betik icinden yazim, cok satirli { ...; } >> blogu).
  - B11 / B14 / B15: yalniz sayim kapisiyla (YAML = metin, BEKLENEN) yakalanan bicimler; sayiyi koruyan bir degisim gecebilir.
  - Yanlis FAIL: bindir.sh run icinde echo metninde, name: alaninda ya da URL'de gecerse test FAIL verir; mesaj bunu soyler
    (kapi gevsetilmedi; boyle bir is akisi degisikliginde mesaj okunup karar verilir)."""
import posixpath
import re
import socket
import sys
import tempfile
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


def yorum_sil(satir):
    """Satirdaki # yorumunu atar (tirnak disinda, satir basinda ya da bosluktan sonra gelen #); YAML ve kabuk icin ayni kural."""
    tek = cift = False
    for i, c in enumerate(satir):
        if c == "'" and not cift:
            tek = not tek
        elif c == '"' and not tek:
            cift = not cift
        elif c == "#" and not tek and not cift and (i == 0 or satir[i - 1] in " \t"):
            return satir[:i]
    return satir


def yorumsuz(metin):
    return "\n".join(yorum_sil(s) for s in metin.split("\n"))


def metin_sayim(metin):
    """Metinde degeri motor_gpt iceren `sparse-checkout:` sayisi (satir ici, akis eslemi, | / > blok); YAML'dan bagimsiz sayim."""
    satirlar = metin.split("\n"); n = 0
    for i, ham in enumerate(satirlar):
        s = yorum_sil(ham)
        for m in re.finditer(r"sparse-checkout[\"']?[ \t]*:", s):
            deger = re.split(r"[,}]", s[m.end():], maxsplit=1)[0].strip()
            if re.fullmatch(r"[|>][-+0-9]*", deger):
                girinti = len(ham) - len(ham.lstrip()); blok = []
                for t in satirlar[i + 1:]:
                    if t.strip() and len(t) - len(t.lstrip()) <= girinti:
                        break
                    blok.append(t)
                deger = "\n".join(blok)
            n += "motor_gpt" in deger
    return n


_YC = {}


def yukle(metin):
    if metin not in _YC:
        _YC[metin] = yaml.load(metin, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)) or {}
    return _YC[metin]


def motor_mu(sparse):
    """sparse-checkout degerinde motor_gpt ya da altindaki bir yol var mi (motor_gpt, motor_gpt/, /motor_gpt, ./motor_gpt/font ...)."""
    ogeler = sparse if isinstance(sparse, list) else str(sparse or "").split()
    for o in ogeler:
        o = re.sub(r"^(\./|/)+", "", str(o).strip().strip("'\"[],"))
        if re.match(r"motor_gpt(?:$|[/*])", o):
            return True
    return False


def gpt_ref_atama(run):
    """Kabukta GPT_REF atamasi (komut basinda ya da export ile) ya da GPT_REF gecen bir satirin GITHUB_ENV'e yazilmasi; echo metni sayilmaz."""
    for s in yorumsuz(run).split("\n"):
        if re.search(r"(?:^|[;&|(]|\bexport|\bdeclare|\breadonly|\blocal)[ \t]*(?:-[a-z]+[ \t]+)?GPT_REF=", s.strip()) \
                or ("GPT_REF" in s and "GITHUB_ENV" in s):
            return True
    return False


def bindir_cagirir(adim):
    return "bindir.sh" in yorumsuz(str(adim.get("run") or ""))


def isler(metin):
    """YAML: [(is, is_tanimi, adimlar, checkout'lar [(ref, path, motor_mu)], bindir_cagirir)]. Composite action: runs.steps tek is."""
    out = []; y = yukle(metin)
    jobs = y.get("jobs") or {}
    runs = y.get("runs") if isinstance(y.get("runs"), dict) else {}
    if not jobs and str(runs.get("using", "")).lower() == "composite":
        jobs = {"composite": {"steps": runs.get("steps") or []}}
    for ad, j in jobs.items():
        j = j or {}; adimlar = j.get("steps") or []
        co = []
        for s in adimlar:
            if str(s.get("uses", "")).startswith("actions/checkout"):
                w = s.get("with") or {}
                co.append((str(w.get("ref") or ""), posixpath.normpath(str(w.get("path") or ".")), motor_mu(w.get("sparse-checkout"))))
        out.append((ad, j, adimlar, co, any(bindir_cagirir(s) for s in adimlar)))
    return out


def motor_checkoutlar(metin):
    """YAML: [(is, ref, bindir_cagirir)] motor checkout'lari."""
    return [(ad, r, bd) for ad, _, _, co, bd in isler(metin) for r, _, mt in co if mt]


def bag(ref, metinler, tabanlar, bindir):
    """Bulgular listesi (bos = bag tamam)."""
    k = ref[:8] if ref else "YOK"; b = []
    if tabanlar != [f"TABAN_{k}.sha256"]:
        b.append(f"taban {tabanlar}")
    if not (f'sha256sum -c --quiet "$Y/TABAN_{k}.sha256"' in bindir and f"motor tabani {k} degil" in bindir):
        b.append("bindir.sh taban satiri / hata metni")
    bd_dosya = {}
    for ad, m in metinler.items():
        izin = ("${{ env.GPT_REF }}", ref) if ad == "siparis-giris.yml" else (ref,)
        y = yukle(m); js = isler(m); nm = len(motor_checkoutlar(m)); ms = metin_sayim(m)
        if nm != ms:
            b.append(f"{ad}: YAML {nm} motor checkout != metin {ms}")
        ust = (y.get("env") or {}).get("GPT_REF")
        if ad == "siparis-giris.yml" and ust != f"${{{{ vars.SIPARIS_GPT_REF || '{ref}' }}}}":
            b.append(f"{ad}: ust duzey env GPT_REF YAML'da beklenen ifade degil ({str(ust)[:40]})")
        if ad != "siparis-giris.yml" and ust is not None:
            b.append(f"{ad}: ust duzey env GPT_REF (yalniz siparis-giris tanimlar)")
        for is_, j, adimlar, co, bd in js:
            if "GPT_REF" in (j.get("env") or {}) or any("GPT_REF" in (s.get("env") or {}) for s in adimlar):
                b.append(f"{ad}/{is_}: is ya da adim duzeyinde env GPT_REF (ezme)")
            if any(gpt_ref_atama(str(s.get("run") or "")) for s in adimlar):
                b.append(f"{ad}/{is_}: run metninde GPT_REF atamasi / GITHUB_ENV yazimi (ezme)")
            if not bd:
                continue
            motor = [(r, p) for r, p, mt in co if mt]
            if not motor:
                b.append(f"{ad}/{is_}: run metninde bindir.sh geciyor ama bu iste motor checkout'u bulunamadi "
                         "(bindir.sh yalniz echo metninde / URL'de geciyorsa yanlis alarm olabilir; kapi bilerek sikidir)")
            bd_dosya[ad] = bd_dosya.get(ad, 0) + len(motor)
            for r, _ in motor:
                if r not in izin:
                    b.append(f"{ad}/{is_}: motor ref {r[:12] or '(varsayilan)'} != GPT_REF")
            yollar = {p for _, p in motor}
            for r, p, mt in co:
                if not mt and p in yollar and r not in izin:
                    b.append(f"{ad}/{is_}: motor path '{p}' baska ref {r[:12] or '(varsayilan)'} ile eziliyor")
        if "bindir.sh" in yorumsuz(m) and not any(bd for *_, bd in js):
            b.append(f"{ad}: metinde bindir.sh geciyor ama hicbir isin run adiminda cagri olarak taninmadi "
                     "(name: alaninda / eylem girdisinde / URL'de geciyorsa yanlis alarm olabilir; kapi bilerek sikidir)")
    for ad, n in BEKLENEN.items():
        if bd_dosya.get(ad, 0) != n:
            b.append(f"{ad}: bindir isi motor checkout {bd_dosya.get(ad, 0)} != {n}")
    if set(bd_dosya) - set(BEKLENEN):
        b.append(f"yeni bindir.sh kullanicisi: {sorted(set(bd_dosya) - set(BEKLENEN))} (BEKLENEN'e ekle)")
    return b


def is_akisi_metinleri(kok):
    """.github/workflows/*.yml|*.yaml (anahtar: dosya adi) + .github/actions/**/action.yml|yaml (anahtar: actions/<yol>);
    yalniz motor_gpt ya da bindir.sh gecenler (hiz)."""
    wf = kok / ".github/workflows"; ac = kok / ".github/actions"
    dosyalar = [(x.name, x) for x in sorted(list(wf.glob("*.yml")) + list(wf.glob("*.yaml")))]
    if ac.is_dir():
        dosyalar += [("actions/" + x.relative_to(ac).as_posix(), x) for x in sorted(ac.rglob("action.y*ml")) if x.suffix in (".yml", ".yaml")]
    out = {a: x.read_text(encoding="utf-8") for a, x in dosyalar}
    return {a: m for a, m in out.items() if "motor_gpt" in m or "bindir.sh" in m}


METIN = is_akisi_metinleri(KOK)
bindir = (HY / "bindir.sh").read_text(encoding="utf-8")
tabanlar = sorted(p.name for p in HY.glob("TABAN_*.sha256"))
REF = gpt_ref(METIN["siparis-giris.yml"])
kontrol("siparis-giris GPT_REF varsayilani tek ve 40 hex", REF is not None, REF)
b0 = bag(REF, METIN, tabanlar, bindir)
kontrol(f"bag tamam: TABAN_{(REF or 'YOK')[:8]}.sha256 tek, bindir.sh ayni, bindir cagiran islerin motor ref'leri GPT_REF "
        f"({', '.join(f'{a} {n}' for a, n in BEKLENEN.items())}), YAML sayimi = metin sayimi", not b0, b0)
kontrol("siparis-yardimci metin sayimi tam 5", metin_sayim(METIN["siparis-yardimci.yml"]) == 5, metin_sayim(METIN["siparis-yardimci.yml"]))

# 4) bilinen FAIL
GIR = METIN["siparis-giris.yml"]; HO2 = METIN["hat-o2-test.yml"]
GIR_IS = "  yeni:\n    needs: yonlendir\n"
GIR_CO = '      - uses: actions/checkout@v4\n        with: { ref: "${{ env.GPT_REF }}"'
HO2_CO = 'sparse-checkout: "motor_gpt", path: mg }\n'
kontrol("mutasyon onkosulu: siparis-giris yeni isi + motor checkout satiri, hat-o2 motor checkout satiri birer kez",
        (GIR.count(GIR_IS), GIR.count(GIR_CO), HO2.count(HO2_CO)) == (1, 1, 1), (GIR.count(GIR_IS), GIR.count(GIR_CO), HO2.count(HO2_CO)))


def alti(sparse, cagri):
    """siparis-yardimci'ye 6. is: BASKA ref'li motor checkout + bindir cagrisi (bicim degisir)."""
    return YAR + ("  zz_alti:\n    runs-on: ubuntu-24.04\n    steps:\n      - uses: actions/checkout@v4\n      - uses: actions/checkout@v4\n"
                  f'        with: {{ ref: "{BASKA}", fetch-depth: 1, sparse-checkout: "{sparse}", path: mg }}\n'
                  f"      - run: |\n          {cagri}\n")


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
    # 2. tur (#121 incelemesi DUSUK-1..4; 497a11fc'deki test bunlarin hepsini PASS geciriyordu)
    "mut 5: siparis-giris yeni isinde is duzeyi env GPT_REF ezmesi": ({"siparis-giris.yml": GIR.replace(GIR_IS, GIR_IS + f'    env: {{GPT_REF: "{BASKA}"}}\n', 1)}, None),
    "mut 5b: siparis-giris motor checkout adiminda adim duzeyi env GPT_REF": ({"siparis-giris.yml": GIR.replace(
        GIR_CO, f'      - uses: actions/checkout@v4\n        env: {{GPT_REF: "{BASKA}"}}\n        with: {{ ref: "${{{{ env.GPT_REF }}}}"', 1)}, None),
    "mut 5c: siparis-giris yeni isinde GITHUB_ENV'e GPT_REF yazan adim": ({"siparis-giris.yml": GIR.replace(
        GIR_CO, f'      - run: echo "GPT_REF={BASKA}" >> "$GITHUB_ENV"\n' + GIR_CO, 1)}, None),
    "mut 7: siparis-yardimci 6. is, sparse-checkout motor_gpt/ + baska ref + bindir": ({"siparis-yardimci.yml": alti(
        "motor_gpt/", "bash scripts/siparis_onizle/halka_yama/bindir.sh mg/motor_gpt")}, None),
    "mut 8: siparis-yardimci 6. is, cd halka_yama && bash ./bindir.sh + baska ref": ({"siparis-yardimci.yml": alti(
        "motor_gpt", "cd scripts/siparis_onizle/halka_yama && bash ./bindir.sh ../../../mg/motor_gpt")}, None),
    "mut 10: hat-o2 motor checkout'tan sonra ayni path: mg'yi baska ref ile ezen sparse'siz checkout": ({"hat-o2-test.yml": HO2.replace(
        HO2_CO, HO2_CO + f'      - uses: actions/checkout@v4\n        with: {{ ref: "{BASKA}", fetch-depth: 1, path: mg }}\n', 1)}, None),
    "mut 11: siparis-yardimci 6. is, H=...halka_yama; bash $H/bindir.sh + baska ref": ({"siparis-yardimci.yml": alti(
        "motor_gpt", 'H=scripts/siparis_onizle/halka_yama; bash "$H/bindir.sh" mg/motor_gpt')}, None),
    "dosya duzeyi: bindir.sh yalniz run disinda (eylem girdisi) gecen yeni is akisi": ({"zz-girdi.yml": (
        "name: zz\non: {push: {}}\njobs:\n  a:\n    runs-on: ubuntu-24.04\n    steps:\n      - uses: ./.github/yerel-eylem\n"
        "        with: { komut: \"bash scripts/siparis_onizle/halka_yama/bindir.sh mg/motor_gpt\" }\n")}, None),
}
for ad, (deg, tb) in MUT.items():
    mm = dict(METIN, **deg)
    degisti = any(mm[k] != METIN.get(k) for k in deg) or tb is not None
    r = gpt_ref(mm["siparis-giris.yml"]) or "YOK"
    bb = bag(r, mm, tb if tb is not None else tabanlar, bindir)
    kontrol(f"bilinen FAIL: {ad} -> bag FAIL ({bb[0][:70] if bb else 'bulgu yok'})", degisti and bool(bb), bb)
# bilinen FAIL: dosya toplama .yaml uzantili is akisini ve composite action'i gorur (gecici kok; gercek dosyalar degismez)
with tempfile.TemporaryDirectory() as t:
    tk = Path(t); (tk / ".github/workflows").mkdir(parents=True); (tk / ".github/actions/zz").mkdir(parents=True)
    for ad, m in METIN.items():
        if "/" not in ad:
            (tk / ".github/workflows" / ad).write_text(m, encoding="utf-8")
    kontrol("dosya toplama onkosulu: gecici kokte gercek is akislariyla bag tamam", not bag(REF, is_akisi_metinleri(tk), tabanlar, bindir))
    (tk / ".github/workflows/zz-yeni.yaml").write_text(
        "name: zz\non: {push: {}}\njobs:\n  a:\n    runs-on: ubuntu-24.04\n    steps:\n      - uses: actions/checkout@v4\n"
        f'        with: {{ ref: "{BASKA}", fetch-depth: 1, sparse-checkout: "motor_gpt", path: mg }}\n'
        "      - run: bash scripts/siparis_onizle/halka_yama/bindir.sh mg/motor_gpt\n", encoding="utf-8")
    by = bag(REF, is_akisi_metinleri(tk), tabanlar, bindir)
    kontrol(f"bilinen FAIL: .yaml uzantili yeni is akisi bindir.sh + baska ref -> bag FAIL ({by[0][:70] if by else 'bulgu yok'})", bool(by), by)
    (tk / ".github/workflows/zz-yeni.yaml").unlink()
    (tk / ".github/actions/zz/action.yml").write_text(
        "name: zz\nruns:\n  using: composite\n  steps:\n    - shell: bash\n"
        "      run: bash scripts/siparis_onizle/halka_yama/bindir.sh mg/motor_gpt\n", encoding="utf-8")
    bc = bag(REF, is_akisi_metinleri(tk), tabanlar, bindir)
    kontrol(f"bilinen FAIL: composite action icinde bindir.sh -> bag FAIL ({bc[0][:70] if bc else 'bulgu yok'})", bool(bc), bc)

# bilinen PASS: bindir.sh yalniz YAML / kabuk yorumunda gecen yeni dosya kullanici sayilmaz (yorum ayiklama yanlis FAIL vermez)
YORUM = ("name: zz\non: {push: {}}\njobs:\n  a:\n    runs-on: ubuntu-24.04\n    steps:\n      # bindir.sh burada cagrilmaz\n"
         "      - run: |\n          echo tamam   # bindir.sh ile ilgisi yok\n")
bp = bag(REF, dict(METIN, **{"zz-yorum.yml": YORUM}), tabanlar, bindir)
kontrol("bilinen PASS: bindir.sh yalniz yorumda gecen yeni is akisi bag'i bozmaz", not bp, bp)
print("taban ref bagi testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
