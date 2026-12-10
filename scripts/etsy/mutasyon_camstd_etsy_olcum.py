#!/usr/bin/env python3
"""camstd_etsy_olcum mutasyon denemesi: her mutasyonda bir dosya (betik, salt_okur.py ya da is akisi) gecici bozulur,
test_camstd_etsy_olcum.py TEK BASINA kosar (cikis != 0 = YAKALANDI), dosya geri yuklenir (sha256 dogrulanir).
10 Ara inceleme ORTA 1-4 + DUSUK 5-8 mutasyonlari dahil (M14-M34); 2. tur YUKSEK-1 + DUSUK 2-5 (R01-R09): M35-M49.
Calistir: python3 scripts/etsy/mutasyon_camstd_etsy_olcum.py [ad onekleri, virgulle; or. "M14,M20"]  (cikis 0 = hepsi yakalandi)"""
import hashlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KOK = HERE.parents[1]
SUZ = sys.argv[1] if len(sys.argv) > 1 else ""
B = "scripts/etsy/camstd_etsy_olcum.py"
SO = "scripts/etsy/salt_okur_bekci.py"
Y = ".github/workflows/camstd-etsy-olcum.yml"
TEST = HERE / "test_camstd_etsy_olcum.py"
MUT = [
    ("M01 tam_sonuc kesik okuma kontrolu yok", B, 'if d["count"] != len(r):', "if False:"),
    ("M02 malzeme tam ad yerine onek", B, 'str(v.get("name") or "").strip().lower() == ad', 'str(v.get("name") or "").strip().lower().startswith(ad)'),
    ("M03 malzeme 'material' suzgeci yok", B, 'if "material" in str(p.get("name") or "").lower()\n            for v', "for v"),
    ("M04 OAS okunamadi DUR yok", B, 'if not o["okundu"]:', "if False:"),
    ("M05 olusturma yontemi POST sayilmaz", B, 'if u["yontem"] in ("POST", "PUT", "PATCH")', 'if u["yontem"] in ("PUT", "PATCH")'),
    ("M06 eksik OAS (yol < 50) kontrolu yok", B, 'S["oas"]["yol_sayisi"] < 50', 'S["oas"]["yol_sayisi"] < 0'),
    ("M07 get sonrasi kota kontrolu yok", B, "    d = api.get(yol, params=params, ok404=ok404)\n    kota(api)", "    d = api.get(yol, params=params, ok404=ok404)"),
    ("M08 listings/active taxonomy filtresi yok", B, '{"taxonomy_id": t, "limit": 1}', '{"limit": 1}'),
    ("M09 karar ad uyar her zaman dogru", B, "ad_uyar=any(x[2] == ad for x in deger_bul(props, i))", "ad_uyar=True"),
    ("M10 operationId ProductionPartner bakilmaz", B, 'or "productionpartner" in oid.lower()', ""),
    ("M11 agacta yok DUR yok", B, 'raise SystemExit(f"DUR: taxonomy {t} agacta yok")', "pass"),
    ("M12 OAS hatasi yutulur ve okundu sayilir", B, 'S["oas"] = dict(kaynak=OAS, okundu=False, hata=type(e).__name__)',
     'S["oas"] = dict(kaynak=OAS, okundu=True, uclar=[], olusturma_ucu=[], olusturma_var=False, yol_sayisi=99)'),
    ("M13 nitelik degerleri 60 ile kesilir", B, '[(v.get("value_id"), v.get("name")) for v in p.get("possible_values") or []]) for p in props]',
     '[(v.get("value_id"), v.get("name")) for v in p.get("possible_values") or []][:60]) for p in props]'),
    # --- ORTA 1-2: salt okur bekcisi
    ("M14 SaltOkur _call bekcisi yok (ad bozuk)", SO, "        def _call(self, method, path, *a, **kw):", "        def _call_eski(self, method, path, *a, **kw):"),
    ("M15 SaltOkur post_file bekcisi yok", SO, "        def post_file(self, path, *a, **kw):", "        def post_file_eski(self, path, *a, **kw):"),
    ("M16 requests bekcisi GET disi request gecirir", SO, 'raise SystemExit(f"{YASAK}: {method} {url}")', "pass"),
    ("M17 requests bekcisi her POST'u gecirir", SO, "if url != self._token_url:", "if False:"),
    ("M18 requests bekcisi put/patch/delete/Session gecirir", SO, "if ad.lower() in _ENGELLI:", "if False:"),
    ("M19 main bekci takmaz (duz Etsy)", B, "SaltOkur = salt_okur_kur(ec)", "SaltOkur = ec.Etsy"),
    ("M20 salt_okur_kur requests katmanini takmaz", SO, "        ec.requests = SaltOkurIstek(ec.requests, ec.TOKEN_URL)", "        pass"),
    # --- ORTA 3: 404
    ("M21 404 bos sozluge doner (eski d or {})", B, "    if d is None and ok404:\n        return None\n", ""),
    ("M22 404 -> magaza_ortak bos liste (eski davranis)", B, 'S["magaza_ortak"], S["magaza_ortak_neden"] = None, "production-partners 404"',
     'S["magaza_ortak"], S["magaza_ortak_neden"] = [], "production-partners 404"'),
    ("M23 BILINMIYOR DUR yok", B, '    if mo is None:\n        raise SystemExit(f"DUR: magaza ortaklari', '    if False:\n        raise SystemExit(f"DUR: magaza ortaklari'),
    # --- ORTA 4: value_id
    ("M24 deger_bul value_id karsilastirmasi yok", B, "\n            if v.get(\"value_id\") == value_id]", "]"),
    # --- DUSUK 6: count yok
    ("M25 nitelik count yoksa DUR yok (eski kosul)", B,
     '    if not isinstance(d.get("count"), int):                 # count yoksa kesiklik olculemez: "YOK" denmez, DUR (inceleme DUSUK 6)\n'
     '        raise SystemExit(f"DUR: {yol} yanitinda count yok (kesik okuma denetlenemez)")\n    if d["count"] != len(r):',
     '    if d.get("count") is not None and d["count"] != len(r):'),
    ("M26 ilan count yoksa DUR yok", B, '            if not isinstance(d.get("count"), int):\n                raise SystemExit(f"DUR: /listings/active',
     '            if False:\n                raise SystemExit(f"DUR: /listings/active'),
    # --- DUSUK 7: kota
    ("M27 kota tabani 6", B, "KOTA_TABAN = 10", "KOTA_TABAN = 6"),
    ("M28 kota '<=' (10'da durur)", B, "int(api.remaining) < KOTA_TABAN", "int(api.remaining) <= KOTA_TABAN"),
    ("M29 kota yalniz ilk istekte", B, "    kota(api)\n    if d is None and ok404:", "    if api.calls == 1:\n        kota(api)\n    if d is None and ok404:"),
    # --- DUSUK 5: is akisi kilit + rclone_kur.sh
    ("M30 kilit adimi silinir", Y, "      - name: Etsy kilidi (sira bekle, iptal yok)\n        env:\n          GH_TOKEN: ${{ github.token }}\n"
     "        run: python3 scripts/etsy/kilit_bekle.py\n", ""),
    ("M31 rclone surumsuz install.sh", Y, "bash scripts/rclone_kur.sh", "curl -fsSL https://rclone.org/install.sh | sudo bash"),
    ("M32 kilit GH_TOKEN yok", Y, "          GH_TOKEN: ${{ github.token }}\n        run: python3 scripts/etsy/kilit_bekle.py",
     '          GH_TOKEN: ""\n        run: python3 scripts/etsy/kilit_bekle.py'),
    # --- DUSUK 8: deneme no'lu Drive klasoru
    ("M33 Drive klasorunde deneme no yok", Y, 'A="ETSY_OLCUM_${GITHUB_RUN_ID}_${GITHUB_RUN_ATTEMPT}"', 'A="ETSY_OLCUM_${GITHUB_RUN_ID}"'),
    ("M34 bos RUN_ATTEMPT kontrolu yok", Y,
     '[ -n "${GITHUB_RUN_ID:-}" ] && [ -n "${GITHUB_RUN_ATTEMPT:-}" ] || { echo "::error::GITHUB_RUN_ID / GITHUB_RUN_ATTEMPT bos"; exit 1; }', "true"),
    # --- 2. tur DUSUK-2: katman 3 (HTTPAdapter.send)
    ("M35 adaptor bekcisi her istegi gecirir", SO, 'if m == "GET" or (m == "POST" and request.url == token_url):', "if True:"),
    ("M36 adaptor token adresi onek eslesmesi (R08)", SO, "request.url == token_url", "request.url.startswith(token_url)"),
    ("M37 requests bekcisi token adresi onek eslesmesi (R08)", SO, "if url != self._token_url:", "if not url.startswith(self._token_url):"),
    ("M38 salt_okur_kur adaptor bekcisini takmaz", SO, "    adaptor_bekci_kur(ec.TOKEN_URL)\n", ""),
    ("M39 adaptor ust uste sarilir (tek kurulum korumasi yok)", SO, '    if getattr(ra.HTTPAdapter.send, "_salt_okur", False):\n        return\n', ""),
    # --- 2. tur DUSUK-4 (R05): production-partners kesik / 403
    ("M40 partners 403/kesik yakalanmaz (cikti yazilmadan DUR)", B, "    except SystemExit as e:", "    except KeyError as e:"),
    ("M41 partners kesik okuma kontrolu yok (tam_sonuc yerine results)", B,
     'location=str(o.get("location") or "")) for o in tam_sonuc(d, yol)]', 'location=str(o.get("location") or "")) for o in d.get("results") or []]'),
    # --- 2. tur DUSUK-3: is akisi son adim (R01-R04, R09) + YUKSEK-1
    ("M42 token geri yazma yapilmaz (R01)", Y, 'rclone copyto _work/ETSY_TOKEN.json "gdrive:ASTROLOVE/TEMP/ETSY_TOKEN.json" && echo', "true && echo"),
    ("M43 token geri yazma hatasi yutulur (R01)", Y, "|| { echo \"::error::yenilenen token Drive'a geri yazilamadi\"; exit 1; }", "|| true"),
    ("M44 son adim always() yok (R02)", Y, "        if: ${{ always() }}\n", ""),
    ("M45 sir taramasi sonucu yutulur (R03)", Y, '_out || { echo "::error::ciktida sir"; exit 1; }', "_out || true"),
    ("M46 rclone check yok (R04)", Y, ' && rclone check _out "$H" --one-way -q', ""),
    ("M47 contents: write (R09)", Y, "  contents: read\n", "  contents: write\n"),
    ("M48 kurulumda pyyaml yok (YUKSEK-1)", Y, "pip install -q requests==2.34.2 pyyaml==6.0.2", "pip install -q requests==2.34.2"),
    ("M49 temizlik adimi always() degil", Y, "      - if: always()\n        run: rm -rf", "      - run: rm -rf"),
]


def main():
    sec = [m for m in MUT if not SUZ or any(m[0].startswith(x + " ") for x in SUZ.split(","))]
    kacan = 0
    for ad, dosya, eski, yeni in sec:
        F = KOK / dosya
        ham = F.read_bytes(); h0 = hashlib.sha256(ham).hexdigest(); kod = ham.decode("utf-8")
        if kod.count(eski) != 1:
            print(f"HATA desen {kod.count(eski)} kez: {ad}"); kacan += 1; continue
        F.write_bytes(kod.replace(eski, yeni).encode("utf-8"))
        try:
            r = subprocess.run([sys.executable, str(TEST)], cwd=str(KOK), capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=300)
        finally:
            F.write_bytes(ham)
        assert hashlib.sha256(F.read_bytes()).hexdigest() == h0, "GERI YUKLEME HATASI"
        ok = r.returncode != 0
        kacan += not ok
        fl = [x for x in r.stdout.splitlines() if x.startswith("FAIL")][:2]
        cok = "" if fl else (" | COKME: " + ((r.stderr.strip().splitlines() or [""])[-1])[:100])
        print(("YAKALANDI " if ok else "KACTI     ") + ad + " | " + (r.stdout.strip().splitlines() or [""])[-1] + " | "
              + " / ".join(x[:100] for x in fl) + cok, flush=True)
    print(f"\n{len(sec) - kacan}/{len(sec)} yakalandi"); sys.exit(1 if kacan else 0)


main()
