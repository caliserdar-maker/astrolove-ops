#!/usr/bin/env python3
"""U2 yayin job'u Serdar onay korumasi (inceleme #192 tur 2 Y2). stdin: GitHub REST GET /repos/{owner}/{repo}/environments/serdar-yayin
yaniti (JSON). PASS yalniz: name == serdar-yayin VE protection_rules icinde type == required_reviewers kuralinda reviewer.type == User ve
reviewer.login == --sahip (depo sahibi = Serdar). Okunamayan / bos / bozuk yanit, kural yok, baska onaylayici -> FAIL (cikis 1), guvenli taraf.
Ag yok, token yok (yaniti is akisi adimi okur: GITHUB_TOKEN `actions: read` ile, olmazsa public depo icin kimliksiz).
Belge (18 Ara 2026 okundu): "Get an environment" -> "Anyone with read access to the repository can use this endpoint"; ince ayarli izin
tablosunda bu uc "Repository permissions for Actions" (read) altinda. Kullanim: ... | python3 u2_env_koruma.py --sahip <login>

YAYIN KILIDI IS AKISI DENETIMI (Merkez KARARLAR_20261218_75; Serdar onayi KARARLAR_20261218_72): `--is-akisi-kok <depo koku>` statik denetim.
Ilani yayina alan (Etsy PATCH {"state": "active"}) betikler depodan bulunur (yayina_alan_betikler); bu betikleri kosan HER job serdar-yayin
korumasinda olmali, yoksa FAIL. Korumali sayilan uc bicim (baska bicim yok):
  (a) job'un kendisi `environment: serdar-yayin` + "Serdar onay korumasi" adimi (u2_env_koruma.py) ilk Etsy sirrindan ONCE;
  (b) kapi job'u `serdar-onay` (environment serdar-yayin, `if: ${{ W }}`, korumasi adimi, sir yok) + yazan job `needs: serdar-onay`,
      `if:` tam olarak KAPILI_IF(W) ve ilk adimi ONAY_SONUC_AD (yazim modunda kapi sonucu success degilse DUR); W = yazim modu ifadesi;
  (c) ISTISNA sozlugu: job yayin modunu girdi kapisinda reddeder (u2-ilan-yazici ilan job'u), `if:` birebir sabit.
Yayina alan betigi yalniz sabit (BUYUK HARF) adlar icin ithal eden betik (pod_audit: pod_publish'ten bolum/kargo/iade id) yayina alan sayilmaz;
fonksiyon ya da modul ithal eden betik yayina alan sayilir. Ag yok; pyyaml yalniz bu modda yuklenir (kapi job'u pyyaml kurmaz)."""
import argparse
import json
import os
import re
import sys

ENV_AD = "serdar-yayin"


def dogrula(metin, sahip):
    """-> (ok, neden)."""
    if not str(sahip or "").strip():
        return False, "sahip (depo sahibi login) bos"
    try:
        d = json.loads(metin)
    except (TypeError, ValueError):
        return False, "environment yaniti JSON degil / bos"
    if not isinstance(d, dict) or d.get("name") != ENV_AD:
        return False, f"environment adi {ENV_AD} degil ({(d or {}).get('name') if isinstance(d, dict) else type(d).__name__})"
    kurallar = d.get("protection_rules")
    if not isinstance(kurallar, list):
        return False, "protection_rules yok"
    rr = [k for k in kurallar if isinstance(k, dict) and k.get("type") == "required_reviewers"]
    if not rr:
        return False, "required_reviewers koruma kurali yok"
    for k in rr:
        for x in k.get("reviewers") or []:
            if isinstance(x, dict) and x.get("type") == "User" and \
                    str(((x.get("reviewer") or {}).get("login")) or "").lower() == str(sahip).strip().lower():
                return True, f"required_reviewers: {sahip}"
    return False, f"required_reviewers kuralinda {sahip} (kullanici) yok"


# ------------------------------------------------------------------ yayin kilidi: is akisi statik denetimi
KAPI_JOB = "serdar-onay"
ENV_ADIM_ANAHTAR = "Serdar onay korumasi"
ONAY_SONUC_AD = "Serdar onay sonucu (yazim modunda zorunlu)"
# (c) bilinen istisna: (dosya, job) -> job `if` birebir. u2 ilan job'u yalniz kuru / taslak; girdi kapisi "ilan:yayin"i reddeder
# (test_u2_ilan_yazici.test_workflow_sozlesmesi); yayin yalniz environment'li yayin job'unda.
ISTISNA = {("u2-ilan-yazici.yml", "ilan"): "${{ inputs.mod != 'yayin' }}"}
_AKTIF_YAZIM = re.compile(r"""\b(?:patch|put|post|_call|request)\(.*["']state["']\s*:\s*["']active["']""")
_SABIT_ITHAL = re.compile(r"^\s*from\s+(\w+)\s+import\s+\(?([\w\s,]+?)\)?\s*(?:#.*)?$")
_MODUL_ITHAL = re.compile(r"^\s*(?:import\s+([\w\s,.]+)|from\s+(\w+)\s+import\s+(.+))$")


def kapili_if(w):
    return "${{ !cancelled() && (needs." + KAPI_JOB + ".result == 'success' || (!(" + w + ") && needs." + KAPI_JOB + \
        ".result == 'skipped')) }}"


def _betik_mi(yol):
    ad = os.path.basename(yol)
    return ad.endswith(".py") and not ad.startswith("test_") and "selftest" not in ad


def yayina_alan_betikler(kok):
    """Depodaki betiklerden ilani yayina alanlar (dogrudan PATCH state=active) + onlari fonksiyon / modul olarak ithal edenler (kapanis)."""
    metin = {}
    for d, _, fs in os.walk(os.path.join(kok, "scripts")):
        for f in fs:
            if _betik_mi(f):
                try:
                    metin[f[:-3]] = open(os.path.join(d, f), encoding="utf-8", errors="replace").read()
                except OSError:
                    pass
    aktif = {m for m, t in metin.items() if any(_AKTIF_YAZIM.search(s) for s in t.splitlines())}
    while True:
        yeni = set()
        for m, t in metin.items():
            if m in aktif:
                continue
            for s in t.splitlines():
                g = _MODUL_ITHAL.match(s)
                if not g:
                    continue
                if g.group(1):
                    adlar = {x.strip().split(".")[0].split(" ")[0] for x in g.group(1).split(",")}
                    if adlar & aktif:
                        yeni.add(m)
                elif g.group(2) in aktif:
                    sg = _SABIT_ITHAL.match(s)
                    isimler = [x.strip() for x in sg.group(2).split(",") if x.strip()] if sg else []
                    if not isimler or not all(re.fullmatch(r"[A-Z][A-Z0-9_]*", x) for x in isimler):
                        yeni.add(m)
        if not yeni:
            return aktif
        aktif |= yeni


def _adimlar(job):
    return [a for a in (job.get("steps") or []) if isinstance(a, dict)]


def _metin(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True)


def _env_adi(job):
    e = job.get("environment")
    return e.get("name") if isinstance(e, dict) else e


def _koruma_adimi_sirada(job):
    """korumasi adimi var ve ilk sir (secrets.) kullanan adimdan once; adim u2_env_koruma.py'yi --sahip ile kosar."""
    A = _adimlar(job)
    k = [i for i, a in enumerate(A) if ENV_ADIM_ANAHTAR in str(a.get("name") or "")
         and "u2_env_koruma.py --sahip" in str(a.get("run") or "")]
    s = [i for i, a in enumerate(A) if "secrets." in _metin(a)]
    return bool(k) and (not s or k[0] < s[0])


def is_akisi_denetle(ad, yml_metni, aktifler):
    """-> hata listesi (bos = PASS). ad: dosya adi (orn. pod-night.yml)."""
    import yaml
    try:
        d = yaml.safe_load(yml_metni)
    except yaml.YAMLError as e:
        return [f"{ad}: YAML okunamadi ({e})"]
    if not isinstance(d, dict):
        return [f"{ad}: YAML sozluk degil"]
    jobs = d.get("jobs") or {}
    desen = re.compile(r"(?<![\w.-])(?:[\w./-]*/)?(" + "|".join(sorted(map(re.escape, aktifler)) or ["(?!)"]) + r")\.py\b")
    aktif_satir = re.compile(r"""["']state["']\s*:\s*["']active["']|state=active""")
    hatalar = []
    for jad, job in jobs.items():
        if not isinstance(job, dict):
            continue
        calisan = sorted({m.group(1) for a in _adimlar(job) for m in desen.finditer(str(a.get("run") or ""))})
        satir = [a.get("name") for a in _adimlar(job) if aktif_satir.search(str(a.get("run") or ""))
                 and re.search(r"PATCH|patch|PUT|put", str(a.get("run") or ""))]
        if not calisan and not satir:
            continue
        neden = ", ".join(calisan + [f"satir ici state=active ({x})" for x in satir])
        if (ad, jad) in ISTISNA:
            if job.get("if") == ISTISNA[(ad, jad)] and _env_adi(job) is None:
                continue
            hatalar.append(f"{ad}:{jad}: istisna kosulu bozuk (if {job.get('if')!r}); {neden}")
            continue
        if _env_adi(job) == ENV_AD:
            if _koruma_adimi_sirada(job):
                continue
            hatalar.append(f"{ad}:{jad}: environment {ENV_AD} var ama '{ENV_ADIM_ANAHTAR}' adimi yok ya da ilk sirdan sonra; {neden}")
            continue
        kapi = jobs.get(KAPI_JOB) if isinstance(jobs.get(KAPI_JOB), dict) else None
        needs = job.get("needs")
        needs = [needs] if isinstance(needs, str) else list(needs or [])
        if kapi is None or KAPI_JOB not in needs:
            hatalar.append(f"{ad}:{jad}: ilani yayina alan betik ({neden}) {ENV_AD} korumasi OLMADAN kosuyor "
                           f"(environment yok, '{KAPI_JOB}' kapi job'una bagli degil)")
            continue
        kif = str(kapi.get("if") or "")
        m = re.fullmatch(r"\$\{\{ (.+) \}\}", kif)
        if not m:
            hatalar.append(f"{ad}:{KAPI_JOB}: if '${{{{ W }}}}' biciminde degil ({kif!r})")
            continue
        w = m.group(1)
        if _env_adi(kapi) != ENV_AD or not _koruma_adimi_sirada(kapi) or "secrets." in _metin(kapi):
            hatalar.append(f"{ad}:{KAPI_JOB}: environment {ENV_AD} + korumasi adimi sart, sir kullanmaz")
        if job.get("if") != kapili_if(w):
            hatalar.append(f"{ad}:{jad}: if kapi sonucuna bagli degil (beklenen {kapili_if(w)!r}, gelen {job.get('if')!r})")
        A = _adimlar(job)
        ilk = A[0] if A else {}
        env = ilk.get("env") or {}
        if ilk.get("name") != ONAY_SONUC_AD or env.get("YAZIM") != "${{ " + w + " }}" \
                or env.get("ONAY") != "${{ needs." + KAPI_JOB + ".result }}" or '[ "$ONAY" = "success" ]' not in str(ilk.get("run") or ""):
            hatalar.append(f"{ad}:{jad}: ilk adim '{ONAY_SONUC_AD}' (YAZIM = W, ONAY = kapi sonucu, success kontrolu) degil")
    return hatalar


def depo_denetle(kok):
    aktifler = yayina_alan_betikler(kok)
    hatalar, bakilan = [], 0
    wd = os.path.join(kok, ".github", "workflows")
    for f in sorted(os.listdir(wd)):
        if f.endswith((".yml", ".yaml")):
            bakilan += 1
            hatalar += is_akisi_denetle(f, open(os.path.join(wd, f), encoding="utf-8", errors="replace").read(), aktifler)
    return aktifler, bakilan, hatalar


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--sahip")
    g.add_argument("--is-akisi-kok", help="statik yayin kilidi denetimi: depo koku")
    a = ap.parse_args(argv)
    if a.is_akisi_kok:
        aktifler, n, hatalar = depo_denetle(a.is_akisi_kok)
        if not aktifler:
            print("::error::yayina alan betik bulunamadi (desen bozuk?); denetim FAIL", flush=True)
            return 1
        for h in hatalar:
            print(f"::error::YAYIN KILIDI: {h}", flush=True)
        print(f"yayin kilidi denetimi: {n} is akisi, yayina alan betikler {sorted(aktifler)}, hata {len(hatalar)} -> "
              f"{'FAIL' if hatalar else 'PASS'}", flush=True)
        return 1 if hatalar else 0
    ok, neden = dogrula(sys.stdin.read(), a.sahip)
    if not ok:
        print(f"::error::{ENV_AD} environment korumasi yok ({neden}); yayin yok, token / Etsy istegi yok", flush=True)
        return 1
    print(f"environment korumasi PASS ({neden})", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
