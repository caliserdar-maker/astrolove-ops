"""Etsy sirlari environment denetimi (KARARLAR_20261219_13, Serdar "tasinsin"; docs/SECRETS.md "Etsy sirlari environment'ta").

Etsy sirlari (ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID) repo duzeyinden environment duzeyine tasinir:
  - `etsy`         : gerekli onaylayici YOK, dal politikasi yalniz main. Okuyan ve yazan her Etsy job'u buradan okur; siparis ve
                     okuma hatti onaysiz, kesintisiz kosar. Yayin onayi degismez (serdar-onay kapi job'u, docs/YAYIN_KILIDI.md).
  - `serdar-yayin` : u2-ilan-yazici `yayin` job'u bu environment'ta kosar (bir job'un tek environment'i olur); ayni sirlar burada da.

Kural (bu dosya denetler): bir job Etsy sirlarindan birine (job ya da is akisi duzeyi `env:` dahil, `secrets.X` metni) erisiyorsa
job'un environment'i `etsy` ya da `serdar-yayin` olur. Tek istisna ISTISNA (etsy-secret-gecis: repo duzeyi sirri YAZAR; tasima
sonrasi env'e uyarlanana kadar kosulmaz, uyarlanmadan kosulursa sir okuyamaz ve kapilarinda DUR verir). Dinamik sir erisimi
(`secrets[...]`, `toJSON(secrets)`), yeniden kullanilan is akisi (`uses:` + `secrets:`) ve tanimsiz environment FAIL verir.

Kullanim: python3 scripts/etsy/etsy_ortam.py --kok .            (denetim; FAIL -> cikis 1)
          python3 scripts/etsy/etsy_ortam.py --kok . --ekle    (eksik job'lara `environment: etsy` satirini ekler; ayni denetim sonra)
"""
import argparse
import json
import os
import re
import sys

SIRLAR = ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID")
ORTAM = "etsy"
IZINLI = {ORTAM, "serdar-yayin"}
ISTISNA = {("etsy-secret-gecis.yml", "gecis")}
_SIR = re.compile(r"\bsecrets\.(" + "|".join(SIRLAR) + r")\b", re.I)   # GitHub sir adlari buyuk / kucuk harf duyarsiz
_DINAMIK = re.compile(r"\bsecrets\s*\[|toJSON\(\s*secrets\s*\)", re.I)


def _env_adi(job):
    e = job.get("environment")
    return e.get("name") if isinstance(e, dict) else e


def is_akisi_denetle(ad, metin):
    """-> (hatalar, etsy_joblari). metin: yml. etsy_joblari: [(job, env)]."""
    import yaml
    try:
        d = yaml.safe_load(metin)
    except yaml.YAMLError as e:
        return [f"{ad}: YAML okunamadi ({e})"], []
    if not isinstance(d, dict):
        return ([f"{ad}: YAML sozluk degil"] if _SIR.search(metin) else []), []
    hatalar, joblar = [], []
    if _DINAMIK.search(metin):
        hatalar.append(f"{ad}: dinamik sir erisimi (secrets[...] / toJSON(secrets)) denetlenemez; adla eris")
    ust = json.dumps(d.get("env") or {}, ensure_ascii=False)
    for jad, job in (d.get("jobs") or {}).items():
        if not isinstance(job, dict):
            continue
        if "uses" in job and job.get("secrets") == "inherit":
            hatalar.append(f"{ad}:{jad}: yeniden kullanilan is akisina `secrets: inherit` (Etsy sirlari dahil tum sirlar gecer)")
            continue
        jm = json.dumps(job, ensure_ascii=False)
        if not (_SIR.search(jm) or _SIR.search(ust)):
            continue
        env = _env_adi(job)
        joblar.append((jad, env))
        if (ad, jad) in ISTISNA:
            if env is not None:
                hatalar.append(f"{ad}:{jad}: istisna job'u environment'siz olmali (repo duzeyi sirri yazar; uyarlama ayri PR)")
            continue
        if "uses" in job:
            hatalar.append(f"{ad}:{jad}: yeniden kullanilan is akisina Etsy sirri geciyor (environment verilemez)")
        elif env not in IZINLI:
            hatalar.append(f"{ad}:{jad}: Etsy sirrina erisiyor ama environment {env!r} ({' / '.join(sorted(IZINLI))} olmali)")
    if _SIR.search(ust) and not (d.get("jobs") or {}):
        hatalar.append(f"{ad}: is akisi duzeyi env'de Etsy sirri var, job yok")
    return hatalar, joblar


def ekle(ad, metin):
    """Eksik job'lara `environment: etsy` ekler (runs-on satirindan hemen sonra, ayni girinti). -> (yeni_metin, eklenen_joblar).
    Bicim korunur: yalniz satir eklenir. runs-on bulunamazsa ya da job zaten environment'liyse dokunulmaz (denetim FAIL'i kalir)."""
    import yaml
    d = yaml.safe_load(metin)
    hatalar, joblar = is_akisi_denetle(ad, metin)
    hedef = [j for j, e in joblar if e is None and (ad, j) not in ISTISNA and "uses" not in d["jobs"][j]]
    if not hedef:
        return metin, []
    satirlar = metin.split("\n")
    cr = "\r" if "\r\n" in metin else ""          # CRLF dosyada eklenen satir da CRLF
    jobs_i = next(i for i, s in enumerate(satirlar) if re.match(r"jobs:\s*(#.*)?\r?$", s))
    job_girinti = next(len(s) - len(s.lstrip(" ")) for s in satirlar[jobs_i + 1:] if s.strip() and not s.lstrip().startswith("#"))
    eklenen = []
    for j in hedef:
        bas = None
        for i in range(jobs_i + 1, len(satirlar)):   # yalniz job anahtari girintisinde (ic anahtar ayni adi tasisa da eslesmez)
            m = re.match(r"( {%d})(['\"]?)" % job_girinti + re.escape(j) + r"\2:\s*(#.*)?$", satirlar[i])
            if m:
                bas, girinti = i, len(m.group(1))
                break
        if bas is None:
            continue
        son = len(satirlar)
        for i in range(bas + 1, len(satirlar)):
            s = satirlar[i]
            if s.strip() and not s.lstrip().startswith("#") and len(s) - len(s.lstrip(" ")) <= girinti:
                son = i
                break
        for i in range(bas + 1, son):
            m = re.match(r"( +)runs-on:", satirlar[i])
            if m and len(m.group(1)) > girinti:
                k = i + 1   # runs-on cok satirli olabilir (liste / sozluk): daha derin girintili satirlari atla
                while k < son and (not satirlar[k].strip() or len(satirlar[k]) - len(satirlar[k].lstrip(" ")) > len(m.group(1))):
                    k += 1
                satirlar.insert(k, f"{m.group(1)}environment: {ORTAM}   # Etsy sirlari environment'ta (KARARLAR_20261219_13){cr}")
                eklenen.append(j)
                break
    yeni = "\n".join(satirlar)
    d2 = yaml.safe_load(yeni)
    for j in d["jobs"]:   # yalniz environment eklendi, baska hicbir sey degismedi
        a, b = dict(d["jobs"][j]), dict(d2["jobs"][j])
        if j in eklenen:
            if b.pop("environment", None) != ORTAM:
                raise SystemExit(f"{ad}:{j}: ekleme dogrulanamadi")
        if a != b:
            raise SystemExit(f"{ad}:{j}: ekleme job'u degistirdi")
    if {k: v for k, v in d.items() if k != "jobs"} != {k: v for k, v in d2.items() if k != "jobs"}:
        raise SystemExit(f"{ad}: ekleme ust duzeyi degistirdi")
    return yeni, eklenen


def depo_denetle(kok, yaz=False):
    wd = os.path.join(kok, ".github", "workflows")
    hatalar, sayac, eklenen = [], {}, []
    for f in sorted(os.listdir(wd)):
        if not f.endswith((".yml", ".yaml")):
            continue
        yol = os.path.join(wd, f)
        with open(yol, encoding="utf-8", newline="") as fh:
            metin = fh.read()
        if yaz:
            yeni, e = ekle(f, metin)
            if e:
                with open(yol, "w", encoding="utf-8", newline="") as fh:
                    fh.write(yeni)
                eklenen += [(f, j) for j in e]
                metin = yeni
        h, joblar = is_akisi_denetle(f, metin)
        hatalar += h
        for _, e in joblar:
            sayac[str(e)] = sayac.get(str(e), 0) + 1
    return hatalar, sayac, eklenen


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--kok", required=True)
    ap.add_argument("--ekle", action="store_true")
    a = ap.parse_args(argv)
    hatalar, sayac, eklenen = depo_denetle(a.kok, a.ekle)
    if eklenen:
        print(f"eklenen environment satiri: {len(eklenen)} job, {len({f for f, _ in eklenen})} dosya")
    print("Etsy sirrina erisen job'lar (environment -> sayi):", json.dumps(sayac, sort_keys=True))
    for h in hatalar:
        print("FAIL", h)
    print("hata", len(hatalar), "PASS" if not hatalar else "FAIL")
    return 1 if hatalar else 0


if __name__ == "__main__":
    sys.exit(main())
