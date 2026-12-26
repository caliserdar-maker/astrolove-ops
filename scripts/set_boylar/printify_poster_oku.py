"""Printify poster katalogu SALT OKUMA (yalniz GET). Anahtar dosyadan okunur, hicbir yere yazilmaz/basilmaz.
Kullanim: python printify_poster_oku.py ANAHTAR_DOSYASI CIKTI_DIR"""
import json, os, re, sys, time
import requests
API = "https://api.printify.com"
IZIN = [r"/v1/catalog/blueprints\.json", r"/v1/catalog/blueprints/\d+/print_providers\.json",
        r"/v1/catalog/blueprints/\d+/print_providers/\d+/(variants|shipping)\.json",
        r"/v2/catalog/blueprints/\d+/print_providers/\d+/shipping(/\w+)?\.json", r"/v1/catalog/print_providers\.json"]
metin = open(sys.argv[1], encoding="utf-8-sig", errors="ignore").read()
m = re.search(r"eyJ[\w-]+\.[\w-]+\.[\w-]+", metin)
assert m, "anahtar bulunamadi"
out = sys.argv[2]; os.makedirs(out, exist_ok=True)
S = requests.Session(); S.headers.update({"Authorization": "Bearer " + m.group(0), "User-Agent": "katalog-oku"})
del metin, m
def get(yol):
    assert any(re.fullmatch(p, yol) for p in IZIN), yol
    for d in range(5):
        time.sleep(0.5)
        r = S.get(API + yol, timeout=60)
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(10 * (d + 1)); continue
        if r.status_code >= 400:
            return {"_hata": r.status_code, "_metin": r.text[:200]}
        return r.json()
    return {"_hata": "tekrar"}
def kaydet(ad, v):
    json.dump(v, open(os.path.join(out, ad), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
bps = get("/v1/catalog/blueprints.json"); kaydet("blueprints.json", bps)
pps_all = get("/v1/catalog/print_providers.json"); kaydet("print_providers.json", pps_all)
sec = [b for b in bps if re.search(r"poster|art print|unframed prints", b["title"], re.I) and not re.search(r"fram|canvas|acrylic|card", b["title"], re.I)]
print("secilen", [(b["id"], b["title"]) for b in sec])
for b in sec:
    bp = b["id"]
    pps = get(f"/v1/catalog/blueprints/{bp}/print_providers.json"); kaydet(f"bp{bp}_providers.json", pps)
    if not isinstance(pps, list): continue
    for p in pps:
        pid = p["id"]
        v = get(f"/v1/catalog/blueprints/{bp}/print_providers/{pid}/variants.json"); kaydet(f"bp{bp}_pp{pid}_variants.json", v)
        sh = get(f"/v1/catalog/blueprints/{bp}/print_providers/{pid}/shipping.json"); kaydet(f"bp{bp}_pp{pid}_shipping.json", sh)
        print(bp, pid, p.get("title"), "varyant", len(v.get("variants", [])) if isinstance(v, dict) else v, flush=True)
