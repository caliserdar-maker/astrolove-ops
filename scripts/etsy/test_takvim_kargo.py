#!/usr/bin/env python3
"""takvim_kargo testi: ag KAPALI, gercek istemci, sahte magaza. Kullanim: python3 scripts/etsy/test_takvim_kargo.py"""
from pathlib import Path

BURASI = Path(__file__).resolve().parent
_kaynak, _ayrac, _ = (BURASI / "test_ana_ilan_ac.py").read_text(encoding="utf-8").partition("\nclass Sahte:")
assert _ayrac, "test_ana_ilan_ac.py bicimi degismis"
exec(compile(_kaynak, "test_ana_ilan_ac.py", "exec"))          # noqa: S102  ag kapatma, Yanit, Token, kontrol
import takvim_kargo as K  # noqa: E402

M.time.sleep = K.time.sleep = lambda n: None
para = lambda n: None if n is None else dict(amount=round(n * 100), divisor=100)     # noqa: E731


def profil(no, ad, ulkeler, cikis="US", gun=(2, 5)):
    return dict(shipping_profile_id=no, title=ad, origin_country_iso=cikis, origin_postal_code="10001", shipping_profile_destinations=[
        dict(destination_country_iso=u, primary_cost=para(a), secondary_cost=para(b), min_delivery_days=gun[0], max_delivery_days=gun[1]) for u, a, b in ulkeler])


class Magaza:
    def __init__(self, ek=(), cikis="US", kota=500, kod=201, kaydet=True, sayi=None, boz=False, durum="active", gec=0, cevap=None):
        self.P = [profil(9, "POD Prints", [("US", 0, 0), ("CA", 9.9, 4.9)], cikis), *ek]
        self.kota, self.kod, self.kaydet, self.sayi, self.boz, self.yazim, self.durum, self.gec, self.cevap = kota, kod, kaydet, sayi, boz, [], durum, gec, cevap

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        if method == "GET" and yol == "/shops/1/shipping-profiles":
            P = self.P
            if self.yazim and self.gec:          # Etsy yeni profili once hedefsiz gosteriyor
                self.gec -= 1
                P = [dict(p, shipping_profile_destinations=[]) if p["shipping_profile_id"] == 70 else p for p in P]
            return Yanit(dict(count=self.sayi or len(P), results=P), self.kota)
        if method == "GET" and yol == "/listings/4570143387":
            return Yanit(dict(state=self.durum, shipping_profile_id=9), self.kota)
        assert (method, yol) == ("POST", "/shops/1/shipping-profiles"), (method, yol)
        self.yazim.append(data)
        if self.kaydet:
            self.P = self.P + [profil(70, data["title"], [(data["destination_country_iso"], data["primary_cost"], data["secondary_cost"])], gun=(data["min_delivery_days"], data["max_delivery_days"]))]
        if self.boz:
            self.P = [profil(9, "POD Prints", [("US", 1, 0)])] + self.P[1:]
        return Yanit(dict(self.P[-1], **(self.cevap or {})) if self.kod == 201 else {}, self.kota, self.kod)


def kos(s, mod, confirm=K.CONFIRM):
    d = tempfile.mkdtemp()
    E.requests.request, E.TokenStore = s.request, Token
    try:
        r = K.main(["--mod", mod, "--confirm", confirm, "--out", d])
    except SystemExit as e:
        r = str(e.code)
    return r, {p.name: json.loads(p.read_text()) for p in Path(d).iterdir()}


s = Magaza(); r, c = kos(s, "kuru", "")
kontrol("kuru: yazim yok, istek planda; yalniz ABD, ucretsiz, 5-10 gun", r == 0 and not s.yazim and c["PLAN.json"]["istek"] == dict(title="US Free Wall Calendar", origin_country_iso="US", origin_postal_code="10001", primary_cost=0, secondary_cost=0,
        min_processing_time=5, max_processing_time=10, processing_time_unit="business_days", destination_country_iso="US", min_delivery_days=2, max_delivery_days=5))
s = Magaza(); r, c = kos(s, "yaz")
kontrol("yaz: tek istek, geri okuma PASS", r == 0 and len(s.yazim) == 1 and c["SONUC.json"] == dict(sonuc="ACILDI", no=70, islem=[None, None]))
r, c = kos(s, "yaz")
kontrol("yaz: ikinci kosu yazmaz, var olani bildirir", r == 0 and len(s.yazim) == 1 and c["SONUC.json"] == dict(sonuc="VAR", no=70, islem=[None, None]))
s = Magaza()
kontrol("yaz: confirm yanlis -> DUR", "confirm" in str(kos(s, "yaz", "x")[0]) and not s.yazim)
for ad, s in {"ayni adla CA'li profil": Magaza(ek=[profil(8, K.AD, [("US", 0, 0), ("CA", 0, 0)])]), "ayni adla ucretli profil": Magaza(ek=[profil(8, K.AD, [("US", 1, 0)])]), "ayni adla iki profil": Magaza(ek=[profil(8, K.AD, [("US", 0, 0)]), profil(7, K.AD, [("US", 0, 0)])]),
              "ayni adla teslim gunu farkli": Magaza(ek=[profil(8, K.AD, [("US", 0, 0)], gun=(7, 21))]), "ayni adla cikisi farkli": Magaza(ek=[profil(8, K.AD, [("US", 0, 0)], "LV")]), "buyuk harfli ayni ad, ucretli": Magaza(ek=[profil(8, K.AD.upper(), [("US", 1, 0)])]),
              "ayni adla ucreti bos": Magaza(ek=[profil(8, K.AD, [("US", 0, None)])]), "referans yayinda degil": Magaza(durum="inactive"), "referans cikisi ABD degil": Magaza(cikis="LV"), "kesik liste": Magaza(sayi=3), "kota az": Magaza(kota=15)}.items():
    kontrol(f"yaz: {ad} -> DUR, yazim yok", str(kos(s, "yaz")[0]).startswith("DUR") and not s.yazim)
s = Magaza(ek=[profil(8, "Ucreti bos", [("CA", None, None)])])
kontrol("yaz: baska profilde ucret bos olsa da calisir", kos(s, "yaz")[0] == 0 and len(s.yazim) == 1)
s = Magaza(gec=3)
kontrol("yaz: yeni profil gec hazir olursa beklenir, tek istek", kos(s, "yaz")[0] == 0 and len(s.yazim) == 1)
s = Magaza(gec=99)
kontrol("yaz: yeni profil hic hazir olmazsa DUR", "beklenen gibi degil" in str(kos(s, "yaz")[0]) and len(s.yazim) == 1)
s = Magaza(kod=500)
kontrol("yaz: Etsy 500 -> hata, tek istek; sonraki kosu listede bulur", kos(s, "yaz")[0] != 0 and len(s.yazim) == 1 and kos(s, "yaz")[1]["SONUC.json"]["sonuc"] == "VAR" and len(s.yazim) == 1)
s = Magaza(kaydet=False)
kontrol("yaz: profil listede gorunmezse DUR", "geri okunmadi" in str(kos(s, "yaz")[0]) and len(s.yazim) == 1)
s = Magaza(cevap=dict(shipping_profile_id=71))
kontrol("yaz: cevaptaki numara listedekinden farkliysa DUR", "geri okunmadi" in str(kos(s, "yaz")[0]) and len(s.yazim) == 1)
s = Magaza(boz=True)
kontrol("yaz: baska profil degismisse DUR", "geri okunmadi" in str(kos(s, "yaz")[0]))
api = K.Istemci(Token())
api.profil_izni = K.govde("US", "10001")
api._izin("POST", "/shops/1/shipping-profiles", dict(api.profil_izni))
for ad, y_, v_ in (("baska govde", "/shops/1/shipping-profiles", dict(api.profil_izni, primary_cost=5)), ("baska yol", "/shops/1/shipping-profiles/9", api.profil_izni)):
    try:
        api._izin("POST", y_, v_); ok = False
    except SystemExit as e:
        ok = str(e.code).startswith("YASAK")
    kontrol(f"izin aniyken {ad} YASAK", ok)
api.profil_izni = None
for m_, y_ in (("POST", "/shops/1/shipping-profiles"), ("PATCH", "/shops/1/listings/5"), ("DELETE", "/shops/1/shipping-profiles/9"), ("PUT", "/listings/5/inventory")):
    try:
        api._call(m_, y_, data={}); ok = False
    except SystemExit as e:
        ok = str(e.code).startswith("YASAK")
    kontrol(f"izin: {m_} {y_} YASAK", ok)
print(f"\n{'FAIL ' + str(HATA) if HATA else 'HEPSI PASS'}")
sys.exit(1 if HATA else 0)
