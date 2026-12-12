"""camstd_ceviri testi. AG YOK (sahte istemci). Calistir: python -I test_camstd_ceviri.py"""
import copy, csv, json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camstd_ceviri as T
import etsy_common as E
import ilan_ceviri as IC

DILLER = T.DILLER
OK = []

def k(ad, kosul, ayr=""):
    print(("PASS " if kosul else "FAIL ") + ad + ("" if kosul else f" | {str(ayr)[:200]}"), flush=True); OK.append(bool(kosul))

def yaz_seo(d):
    BURC = ["ARIES", "CANCER", "LIBRA"]
    for dosya, onek, urun in (("CAM_SEO.csv", "CAM", "g"), ("AKR_SEO.csv", "AKR", "a")):
        with open(Path(d, dosya), "w", encoding="utf-8", newline="") as f:
            sut = ["cift", "sku"] + [f"{x}_{y}" for x in ["en"] + DILLER for y in ("baslik", "etiketler", "aciklama")] + ["ru_etiket_LENA_ONAY_BEKLER"]
            w = csv.writer(f); w.writerow(sut)
            for c in ("CANCER_LIBRA", "ARIES_ARIES"):
                row = {"cift": c, "sku": f"{onek}-{c}", "ru_etiket_LENA_ONAY_BEKLER": "gizli ru etiket"}
                for x in ["en"] + DILLER:
                    row[f"{x}_baslik"] = f"Titel {x} {c} {urun}"
                    row[f"{x}_etiketler"] = ";".join(f"tag{i} {x}" for i in range(13)) if x != "ru" else ""
                    row[f"{x}_aciklama"] = f"Text {x} {c}\n" + E.ARTWORK_NOTE_CAM.get(x, E.ARTWORK_NOTE_CAM["en"])
                w.writerow([row.get(c_, "") for c_ in sut])

class Sahte:
    """GET/PUT sahte; ceviriler bellekte; state ve yazma izin kontrolu."""
    def __init__(self, state="draft", bozuk_okuma=None, durum_sonra=None):
        self.ceviri, self.state, self.calls, self.remaining = {}, state, 0, 5000
        self.bozuk, self.sonra, self.puts = bozuk_okuma, durum_sonra, []
    def kota_kapisi(self, ad): pass
    def get(self, yol, ok404=False):
        self.calls += 1
        if yol.startswith("/listings/"):
            return {"state": self.sonra if (self.sonra and self.puts) else self.state}
        r = self.ceviri.get(yol)
        if r and self.bozuk and self.bozuk in yol:
            r = dict(r, title=r["title"] + "x")
        return r
    def put(self, yol, g):
        self.calls += 1
        self.puts.append((yol, g))
        self.ceviri[yol] = {"title": g["title"], "description": g["description"], "tags": g["tags"].split(",") if "tags" in g else []}

def main():
    with tempfile.TemporaryDirectory() as t:
        d = Path(t, "seo"); d.mkdir(); yaz_seo(d)
        V = T.yukle(d)
        k("SKU AKR- -> STD-", {"CAM-CANCER_LIBRA", "STD-CANCER_LIBRA", "CAM-ARIES_ARIES", "STD-ARIES_ARIES"} == set(V), set(V))
        k("RU etiket yok, LENA kolonu okunmaz", V["CAM-CANCER_LIBRA"]["ceviri"]["ru"]["tags"] is None
          and "gizli" not in json.dumps(V, ensure_ascii=False))
        k("ceviri PASS (9 dil)", all(not T.kapi(x, V["CAM-CANCER_LIBRA"]["ceviri"][x]) for x in DILLER), [T.kapi(x, V["CAM-CANCER_LIBRA"]["ceviri"][x]) for x in DILLER])
        h = V["CAM-CANCER_LIBRA"]["ceviri"]
        def f(ad, dil, **ek):
            x = dict(h[dil], **ek); r = T.kapi(dil, x); k(f"FAIL {ad}", bool(r), r)
        f("award", "de", title="Award Titel"); f("Aufsteller", "de", description=h["de"]["description"] + " Aufsteller")
        f("trofeo", "es", title="Trofeo"); f("ru nagrada", "ru", title="награда"); f("ja awado", "ja", title="アワード")
        f("baslik 141", "fr", title="x" * 141); f("uzun tire", "it", description=h["it"]["description"] + " —")
        f("12 etiket", "nl", tags=h["nl"]["tags"][:12]); f("tekrar etiket", "sv", tags=h["sv"]["tags"][:12] + [h["sv"]["tags"][0]])
        f("21 karakter etiket", "pl", tags=h["pl"]["tags"][:12] + ["x" * 21]); f("beyan yok", "ja", description="Text only")
        f("trophy", "es", title="Trophy"); f("trofeu pt", "it", title="Troféu"); f("ru nagradnoy", "ru", title="наградной"); f("cam gedruckt", "de", title="gedruckt")
        f("cam imprime fr", "fr", description=h["fr"]["description"] + " imprimé"); f("cam insatsu ja", "ja", title="印刷"); f("cam napechatano ru", "ru", title="напечатано")
        k("akrilikte gravur sozcugu FAIL", any("gravur" in e for e in T.kapi("fr", dict(h["fr"], title="gravé"), "standee")) and any("gravur" in e for e in T.kapi("ru", dict(h["ru"], title="гравировка"), "standee")))
        k("akrilikte baski sozcugu serbest, camda gravur serbest", not [e for e in T.kapi("de", dict(h["de"], title="gedruckt"), "standee") if "baski" in e or "gravur" in e]
          and not [e for e in T.kapi("de", dict(h["de"], title="graviert"), "cam") if "gravur" in e])
        f("RU etiket verilmis", "ru", tags=["a"] * 13); f("AI", "es", description=h["es"]["description"] + " AI")
        k("beyan 10 dil kayitli", set(E.ARTWORK_NOTE_CAM) == {"en"} | set(DILLER), set(E.ARTWORK_NOTE_CAM))
        # sahte API: PASS yolu
        a = Sahte()
        S, Y = [], {}
        T.ilan_yaz(a, 1, "CAM-CANCER_LIBRA", "111", V["CAM-CANCER_LIBRA"], 0, Y, S, Path(t, "y.json"))
        k("9 dil PUT, RU govdesinde tags yok", len(a.puts) == 9 and all(("tags" not in g) == p.endswith("/ru") for p, g in a.puts), a.puts[-1])
        k("yalniz translations yolu", all("/translations/" in p for p, _ in a.puts))
        k("tum satirlar PASS", all(x["durum"] == "PASS" for x in S) and len(S) == 9, S)
        S2 = []
        T.ilan_yaz(a, 1, "CAM-CANCER_LIBRA", "111", V["CAM-CANCER_LIBRA"], 0, Y, S2, None)
        k("ikinci kosu ATLA (zaten ayni), yeni PUT yok", all("ATLA" in x["durum"] for x in S2) and len(a.puts) == 9, S2)
        # FAIL yollari
        for ad, sa, bek in [("state active", Sahte(state="active"), "state active"), ("state sonra active", Sahte(durum_sonra="active"), "state active"),
                            ("geri okuma farki", Sahte(bozuk_okuma="/de"), "geri okuma")]:
            try:
                T.ilan_yaz(sa, 1, "CAM-CANCER_LIBRA", "111", V["CAM-CANCER_LIBRA"], 0, {}, [], None); k(f"DUR {ad}", False, "durmadi")
            except SystemExit as e:
                k(f"DUR {ad}", bek in str(e), e)
            if ad == "state active":
                k("active iken hic PUT yok", not sa.puts)
        # hepsi pilotsuz DUR; onay yok DUR
        try:
            T.yaz(Sahte(), 1, Path(t, "o"), V, {"CAM-CANCER_LIBRA": 1, "STD-CANCER_LIBRA": 2}, "hepsi", None); k("hepsi pilotsuz DUR", False)
        except SystemExit as e:
            k("hepsi pilotsuz DUR", "pilot" in str(e), e)
        pa = Sahte(); r = T.yaz(pa, 1, Path(t, "o2"), V, {"CAM-CANCER_LIBRA": 1, "STD-CANCER_LIBRA": 2}, "pilot", None)
        k("pilot yalniz iki ilan (18 satir)", len(r) == 18 and len(pa.puts) == 18, len(r))
        os.environ.pop("CAMSTD_CEVIRI_ONAY", None)
        try:
            T.main(["--yaz", "pilot", "--seo", str(d), "--durum-ilan", "x"]); k("onay yoksa DUR", False)
        except SystemExit as e:
            k("onay yoksa DUR", "onay" in str(e), e)
        # izin listesi: kilitli istemci PUT disi yazmayi reddeder
        class Cek:
            def __init__(s, *a): pass
        import types
        S_ = types.SimpleNamespace()
        try:
            IC.kilitli_istemci(S_, True)._call("PATCH", "/shops/1/listings/2"); k("PATCH engellenir", False)
        except SystemExit as e:
            k("PATCH engellenir", "izin listesi" in str(e), e)
        except Exception as e:  # istemci kurulumu sahte store ile baska hata verirse
            k("PATCH engellenir", False, repr(e))
    print(f"{sum(OK)}/{len(OK)}")
    return 0 if all(OK) else 1

if __name__ == "__main__":
    sys.exit(main())
