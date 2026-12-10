#!/usr/bin/env python3
"""SALT OKUMA (Etsy'ye yazma YOK; yalniz GET): cam odul + standee KARAR taslagi v3 icin olcum (Merkez 10 Ara).
1) Kategori nitelikleri: /seller-taxonomy/nodes/{74,69}/properties TAM (kesme yok). Material degerlerinde "Glass" value_id;
   karar v2 deger id'leri (cam: Clear 1219, Anniversary 12; standee: Acrylic 53, Blue 2, Gold 1214, Anniversary 12) hangi
   nitelikte ve hangi adla var.
2) Bilgi: /listings/active ilan sayisi taxonomy 69 ve 1799 (toplam + "acrylic standee" anahtar kelimesiyle; ilk 25 baslik ornegi).
3) Uretim ortagi OLUSTURMA ucu var mi: Etsy OpenAPI belgesinde (statik dosya, API kotasi harcamaz) production-partner
   yollarinin yontemleri ve operationId'leri; magazanin kayitli ortaklari (GET).
Kota tabani 10; kesik okuma DUR. Cikti: <out>/CAMSTD_OLCUM.json + OZET.md. Sir/kimlik yazilmaz; loga yalniz ozet.
Kullanim: camstd_etsy_olcum.py --out OUT"""
import argparse
import json
import os
import pathlib
import sys
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

KOTA_TABAN = 10
OAS = "https://www.etsy.com/openapi/generated/oas/3.0.0.json"
TAKSONOMI = {"cam": 74, "standee": 69}
BILGI_TAKSONOMI = (69, 1799)
ANAHTAR = "acrylic standee"
# Merkez karari (KARAR_CAMSTD taslak v2, madde 2): urun -> [(beklenen deger adi, value_id)]
KARAR_DEGER = {"cam": [("Clear", 1219), ("Anniversary", 12)],
               "standee": [("Acrylic", 53), ("Blue", 2), ("Gold", 1214), ("Anniversary", 12)]}
ARANAN_MALZEME = {"cam": "glass", "standee": "acrylic"}


def kota(api):
    if api.remaining is not None and int(api.remaining) < KOTA_TABAN:
        raise SystemExit(f"DUR: kota {api.remaining} < {KOTA_TABAN}")


def get(api, yol, params=None, ok404=False):
    """Her istekten SONRA kota kontrolu (kalan < 10 DUR). ok404=True ve 404: None doner (bos liste ile karismaz)."""
    d = api.get(yol, params=params, ok404=ok404)
    kota(api)
    if d is None and ok404:
        return None
    return d or {}


def tam_sonuc(d, yol):
    """Sayfalamasiz uc: count ile sonuc sayisi farkliysa DUR (kesik okuma)."""
    r = d.get("results") or []
    if not isinstance(d.get("count"), int):                 # count yoksa kesiklik olculemez: "YOK" denmez, DUR (inceleme DUSUK 6)
        raise SystemExit(f"DUR: {yol} yanitinda count yok (kesik okuma denetlenemez)")
    if d["count"] != len(r):
        raise SystemExit(f"DUR: {yol} kesik okuma: {len(r)} / {d['count']}")
    return r


def agac_duz(dugumler, yol=(), out=None):
    out = [] if out is None else out
    for n in dugumler or []:
        p = yol + (n.get("name"),)
        out.append((n.get("id"), p, bool(n.get("children"))))
        agac_duz(n.get("children"), p, out)
    return out


def nitelik_ozet(props):
    return [dict(property_id=p.get("property_id"), ad=p.get("name"), zorunlu=p.get("is_required"),
                 coklu=p.get("supports_variations"), olcek=[s.get("scale_id") for s in p.get("scales") or []],
                 degerler=[(v.get("value_id"), v.get("name")) for v in p.get("possible_values") or []]) for p in props]


def deger_bul(props, value_id):
    """value_id hangi nitelik(ler)de hangi adla geciyor -> [(property_id, nitelik adi, deger adi)]."""
    return [(p.get("property_id"), p.get("name"), v.get("name")) for p in props for v in p.get("possible_values") or []
            if v.get("value_id") == value_id]


def malzeme_bul(props, ad):
    """Adi 'material' iceren niteliklerde adi tam `ad` (buyuk/kucuk harf duyarsiz) olan degerler."""
    return [(p.get("property_id"), p.get("name"), v.get("value_id"), v.get("name")) for p in props
            if "material" in str(p.get("name") or "").lower()
            for v in p.get("possible_values") or [] if str(v.get("name") or "").strip().lower() == ad]


def oas_oku():
    with urllib.request.urlopen(OAS, timeout=120) as r:      # statik belge, GET; Etsy API kotasi harcamaz
        return json.loads(r.read().decode("utf-8"))


def oas_ortak(oas):
    """production-partner yollari ve yontemleri; operationId'de ProductionPartner gecen her islem."""
    uc = []
    for p, ops in (oas.get("paths") or {}).items():
        for m, op in (ops or {}).items():
            if not isinstance(op, dict):
                continue
            oid = str(op.get("operationId") or "")
            if "production-partner" in p.lower() or "productionpartner" in oid.lower():
                uc.append(dict(yontem=m.upper(), yol=p, op=oid))
    olustur = [u for u in uc if u["yontem"] in ("POST", "PUT", "PATCH")]
    return dict(uclar=uc, olusturma_ucu=olustur, olusturma_var=bool(olustur), yol_sayisi=len(oas.get("paths") or {}))


def calis(api, shop, out, oas_yukle=None):
    oas_yukle = oas_yukle or oas_oku                        # cagri aninda cozulur (test main() yolunda oas_oku'yu taklit eder)
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    S = dict(kota_bas=None)
    # 1) agac: 74/69/1799 yolu ve yaprak mi
    duz = agac_duz(get(api, "/seller-taxonomy/nodes").get("results"))
    S["kota_bas"] = api.remaining
    D = {i: (" > ".join(p), c) for i, p, c in duz}
    S["dugum"] = {str(t): dict(yol=D.get(t, (None,))[0], yaprak=(t in D and not D[t][1])) for t in sorted({*TAKSONOMI.values(), *BILGI_TAKSONOMI})}
    for t, v in S["dugum"].items():
        if v["yol"] is None:
            raise SystemExit(f"DUR: taxonomy {t} agacta yok")
    # 2) nitelikler TAM
    S["nitelik"], S["karar_deger"], S["malzeme"] = {}, {}, {}
    for u, t in TAKSONOMI.items():
        yol = f"/seller-taxonomy/nodes/{t}/properties"
        props = tam_sonuc(get(api, yol), yol)
        S["nitelik"][u] = nitelik_ozet(props)
        S["karar_deger"][u] = [dict(beklenen=ad, value_id=i, bulunan=deger_bul(props, i),
                                    ad_uyar=any(x[2] == ad for x in deger_bul(props, i))) for ad, i in KARAR_DEGER[u]]
        S["malzeme"][u] = dict(aranan=ARANAN_MALZEME[u], bulunan=malzeme_bul(props, ARANAN_MALZEME[u]),
                               material_niteligi=[(p.get("property_id"), p.get("name"), len(p.get("possible_values") or []))
                                                  for p in props if "material" in str(p.get("name") or "").lower()])
    # 3) bilgi: ilan sayilari
    S["ilan_sayisi"] = {}
    for t in BILGI_TAKSONOMI:
        d0 = get(api, "/listings/active", params={"taxonomy_id": t, "limit": 1})
        d1 = get(api, "/listings/active", params={"taxonomy_id": t, "keywords": ANAHTAR, "limit": 25})
        for d in (d0, d1):
            if not isinstance(d.get("count"), int):
                raise SystemExit(f"DUR: /listings/active taxonomy {t} yanitinda count yok")
        S["ilan_sayisi"][str(t)] = dict(toplam=d0.get("count"), anahtar=ANAHTAR, anahtar_sayi=d1.get("count"),
                                        ornek_baslik=[str(x.get("title") or "")[:140] for x in d1.get("results") or []])
    # 4) uretim ortagi
    yol = f"/shops/{shop}/production-partners"
    S["magaza_ortak_neden"] = None
    try:
        d = get(api, yol, ok404=True)
        if d is None:                                       # 404: bilinmiyor; bos liste DENMEZ (inceleme ORTA 3); cikti yazilir, sonra DUR
            S["magaza_ortak"], S["magaza_ortak_neden"] = None, "production-partners 404"
        else:
            S["magaza_ortak"] = [dict(production_partner_id=o.get("production_partner_id"), partner_name=str(o.get("partner_name") or ""),
                                      location=str(o.get("location") or "")) for o in tam_sonuc(d, yol)]
    except SystemExit as e:                                 # 403 / kesik okuma / kota (2. tur DUSUK-4): o ana kadar olculenler yazilir, sonra DUR
        S["magaza_ortak"], S["magaza_ortak_neden"] = None, f"production-partners: {str(e)[:200]}"
    try:
        S["oas"] = dict(oas_ortak(oas_yukle()), kaynak=OAS, okundu=True)
    except SystemExit:
        raise
    except Exception as e:                                  # okunamazsa "yok" DENMEZ: bilinmiyor + DUR
        S["oas"] = dict(kaynak=OAS, okundu=False, hata=type(e).__name__)
    if S["oas"]["okundu"] and S["oas"]["yol_sayisi"] < 50:
        S["oas"]["okundu"] = False; S["oas"]["olusturma_var"] = None; S["oas"]["hata"] = f"yol sayisi {S['oas']['yol_sayisi']} < 50 (eksik belge)"
    S["kota"] = dict(bas=S.pop("kota_bas"), son=api.remaining, istek=api.calls)
    (out / "CAMSTD_OLCUM.json").write_text(json.dumps(S, ensure_ascii=False, indent=1), encoding="utf-8")
    md = ["# Cam / standee olcum (salt okuma, yalniz GET)", ""]
    for t, v in S["dugum"].items():
        md.append(f"- taxonomy {t}: {v['yol']} (yaprak: {v['yaprak']})")
    for u in TAKSONOMI:
        m = S["malzeme"][u]
        md.append(f"- {u} ({TAKSONOMI[u]}) Material niteligi {m['material_niteligi']}; '{m['aranan']}' -> {m['bulunan'] or 'YOK'}")
        for k in S["karar_deger"][u]:
            md.append(f"  - karar {k['beklenen']} {k['value_id']}: {k['bulunan'] or 'YOK'} (ad uyar: {k['ad_uyar']})")
    for t, v in S["ilan_sayisi"].items():
        md.append(f"- ilan sayisi taxonomy {t}: toplam {v['toplam']}; '{ANAHTAR}' {v['anahtar_sayi']}")
    o = S["oas"]
    md.append(f"- OAS okundu: {o['okundu']}; production-partner uclari: {o.get('uclar')}; olusturma ucu: "
              + (str(o.get('olusturma_ucu')) if o["okundu"] else "BILINMIYOR (" + str(o.get("hata")) + ")"))
    mo = S["magaza_ortak"]
    md.append("- magaza ortaklari: " + (f"BILINMIYOR ({S['magaza_ortak_neden']})" if mo is None
                                        else str([(x['production_partner_id'], x['partner_name']) for x in mo])))
    md.append(f"- kota: {S['kota']}")
    (out / "OZET.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("OZET", json.dumps(dict(glass=S["malzeme"]["cam"]["bulunan"], acrylic=S["malzeme"]["standee"]["bulunan"],
                                  karar_ad_uyar={u: [k["ad_uyar"] for k in S["karar_deger"][u]] for u in TAKSONOMI},
                                  ilan={t: (v["toplam"], v["anahtar_sayi"]) for t, v in S["ilan_sayisi"].items()},
                                  oas_okundu=o["okundu"], olusturma_var=o.get("olusturma_var"),
                                  magaza_ortak="BILINMIYOR" if mo is None else len(mo), kota=S["kota"]), ensure_ascii=False))
    if not o["okundu"]:
        raise SystemExit("DUR: OpenAPI belgesi okunamadi; uretim ortagi olusturma ucu BILINMIYOR (cikti yazildi)")
    if mo is None:
        raise SystemExit(f"DUR: magaza ortaklari BILINMIYOR ({S['magaza_ortak_neden']}) (cikti yazildi)")
    return S


def main():
    import etsy_common as ec
    from salt_okur_bekci import salt_okur_kur
    SaltOkur = salt_okur_kur(ec)                            # GET disi her yol DUR: _call, post_file ve requests katmani (inceleme ORTA 1)
    TokenStore, mask = ec.TokenStore, ec.mask
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="_out")
    a = ap.parse_args()
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    mask(k); mask(s)
    store = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    calis(SaltOkur(store), os.environ["ETSY_SHOP_ID"], a.out)


if __name__ == "__main__":
    main()
