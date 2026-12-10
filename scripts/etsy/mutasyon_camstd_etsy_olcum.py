#!/usr/bin/env python3
"""camstd_etsy_olcum.py mutasyon denemesi: her mutasyon gecici kopyada uygulanir, test_camstd_etsy_olcum.py FAIL vermeli.
Calistir: python3 scripts/etsy/mutasyon_camstd_etsy_olcum.py  (cikis 0 = tum mutasyonlar yakalandi)"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MUT = [
    ("tam_sonuc kesik okuma kontrolu yok", 'if d.get("count") is not None and d["count"] != len(r):', "if False:"),
    ("malzeme tam ad yerine onek", 'str(v.get("name") or "").strip().lower() == ad', 'str(v.get("name") or "").strip().lower().startswith(ad)'),
    ("malzeme 'material' suzgeci yok", 'if "material" in str(p.get("name") or "").lower()\n            for v', "for v"),
    ("OAS okunamadi DUR yok", 'if not o["okundu"]:', "if False:"),
    ("olusturma yontemi POST sayilmaz", 'if u["yontem"] in ("POST", "PUT", "PATCH")', 'if u["yontem"] in ("PUT", "PATCH")'),
    ("eksik OAS (yol < 50) kontrolu yok", 'S["oas"]["yol_sayisi"] < 50', 'S["oas"]["yol_sayisi"] < 0'),
    ("get sonrasi kota kontrolu yok", "    d = api.get(yol, params=params, ok404=ok404)\n    kota(api)", "    d = api.get(yol, params=params, ok404=ok404)"),
    ("listings/active taxonomy filtresi yok", '{"taxonomy_id": t, "limit": 1}', '{"limit": 1}'),
    ("karar ad uyar her zaman dogru", "ad_uyar=any(x[2] == ad for x in deger_bul(props, i))", "ad_uyar=True"),
    ("operationId ProductionPartner bakilmaz", 'or "productionpartner" in oid.lower()', ""),
    ("agacta yok DUR yok", 'raise SystemExit(f"DUR: taxonomy {t} agacta yok")', "pass"),
    ("OAS hatasi yutulur ve okundu sayilir", 'S["oas"] = dict(kaynak=OAS, okundu=False, hata=type(e).__name__)',
     'S["oas"] = dict(kaynak=OAS, okundu=True, uclar=[], olusturma_ucu=[], olusturma_var=False, yol_sayisi=99)'),
    ("nitelik degerleri 60 ile kesilir", '[(v.get("value_id"), v.get("name")) for v in p.get("possible_values") or []]) for p in props]',
     '[(v.get("value_id"), v.get("name")) for v in p.get("possible_values") or []][:60]) for p in props]'),
]
kod = (HERE / "camstd_etsy_olcum.py").read_text(encoding="utf-8")
kacan = 0
for ad, eski, yeni in MUT:
    if kod.count(eski) != 1:
        print(f"HATA desen {kod.count(eski)} kez: {ad}"); kacan += 1; continue
    with tempfile.TemporaryDirectory() as d:
        for f in ("camstd_etsy_olcum.py", "test_camstd_etsy_olcum.py"):
            shutil.copy(HERE / f, Path(d) / f)
        (Path(d) / "camstd_etsy_olcum.py").write_text(kod.replace(eski, yeni), encoding="utf-8", newline="\n")
        r = subprocess.run([sys.executable, str(Path(d) / "test_camstd_etsy_olcum.py")], capture_output=True, text=True, timeout=120)
    ok = r.returncode != 0
    kacan += not ok
    print(("YAKALANDI " if ok else "KACTI     ") + ad + " | " + (r.stdout.strip().splitlines() or [""])[-1])
print(f"\n{len(MUT) - kacan}/{len(MUT)} yakalandi"); sys.exit(1 if kacan else 0)
