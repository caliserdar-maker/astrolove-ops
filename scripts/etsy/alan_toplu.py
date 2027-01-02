#!/usr/bin/env python3
"""YAYINDAKI ilanlarda kucuk alan duzeltmeleri, ilan ilan plandan (alan_toplu.json). Plan disinda hicbir alana yazma yolu YOKTUR; baslik ve fiyat hic gonderilmez.
  takvim    : 78 cift takvimi: Primary color Blue, Secondary color Gold, aciklamaya "The pages are in English." satiri, "18 PAGES INCLUDED" gorselinin duzeltilmisi
              (ayni sira, ayni alt metin); 4644625392'de son kutunun siniri 256 -> 500. Serdar 2 Oca 2027 18:54 TR (kart "Evet, 78'i de degissin").
  dijital36 : 36 cift dijital: Holiday Christmas kalkar, Primary color Blue, Secondary color Gold, 3 ilanda 13. etiket. Serdar 2 Oca 2027 18:56 TR ("evet").
  dijital42 : kalan 42 cift dijital, ayni is. KAPALI ("acik": false): once 42'nin gorsel + metin paketi canlida onaylanir, sonra Serdar'a sorulur.

  --mod kuru    : SALT OKUMA. OUT/YEDEK.json + OUT/PLAN.json. Her parca plandaki eski ya da yeni halinde degilse (ikisi de degilse) hepsini yazar ve FAIL verir.
  --mod yaz     : --confirm ALAN_YAZ + ayni kosuda alinmis OUT/YEDEK.json. TEK ONAY (Serdar 1 Oca 22:25 kurali): once plandaki deneme ilani yazilir, tamami geri
                  okunur; temizse kalanlar sirayla. Ilk farkta durur ve bu kayda gecer:
                  sonraki yazim ancak --bakildi <o ilan> ile baslar. Yarida kalirsa ayni komut yeniden kosulur: biten ilan canli halinden anlasilir, atlanir.
  --mod geri    : --confirm ALAN_GERI. Ayni yol, eski hale. Gorsel paketindeki eski gorsel geri yuklenir.
  --mod kontrol : SALT OKUMA. Hepsi --hedef yeni | eski halinde mi.
Gorsel icerikten degil NUMARADAN taninir: plandaki numara = eski; bu aracin yazdigi numara DURUM.json'dadir (Drive, her yuklemeden ONCE ve sonra yazilir). Baska numara: DUR.
Istek: kuru ve yaz basi N + N/25; yaz ilan basina okuma 4 + yazim (takvim 4, dijital 3-4). Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import hashlib
import html
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ilan_metin_toplu as X  # noqa: E402  (denenmis okuma ve karsilastirma)
import kapak_film_yaz as F  # noqa: E402  (denenmis tek yazimlik istemci ve Drive kaydi)

E, dur, kaydet = F.E, F.dur, F.kaydet
PLAN = json.loads(Path(__file__).with_name("alan_toplu.json").read_text(encoding="utf-8"))
CONFIRM = {"yaz": "ALAN_YAZ", "geri": "ALAN_GERI"}
PAY = 30                          # bir ilana baslamak icin kalmasi gereken istek: en kotu 4 okuma + 7 yazim + 6 tur geri okuma (2 x 2 + 4 x 4) = 31, son tur haric
TUR, BEKLE_SN, TAZE_SN, YEDEK_SN = 6, 5, 20, 3600


def oteki(taraf):
    return "eski" if taraf == "yeni" else "yeni"


# ---------------------------------------------------------------- okuma
def ozellik_oku(api, shop, lid):
    """-> {ozellik no: [deger nolari, adlar, olcek]}; bos kayit sayilmaz."""
    r = api.get(f"/shops/{shop}/listings/{lid}/properties")
    if not isinstance(r, dict) or not isinstance(r.get("results"), list):
        dur(f"{lid} ozellik yaniti beklenen bicimde degil")
    return {str(p["property_id"]): [sorted(int(v) for v in p.get("value_ids") or []), sorted(html.unescape(str(v)) for v in p.get("values") or []), p.get("scale_id")]
            for p in r["results"] if p.get("value_ids") or p.get("values")}


def deger(v):
    """Plandaki [no, ad] -> okuma bicimi; None: alan bos."""
    return v and [[v[0]], [v[1]], None]


# ---------------------------------------------------------------- her parcanin iki hali
def metin(P, a):
    """-> {"eski": metin, "yeni": metin} ya da None (ikisi de degil)."""
    bul, yaz = P["metin"]
    if a.count(yaz) == 1 and a.count(bul) == 1:
        return dict(eski=a.replace(yaz, bul), yeni=a, simdi="yeni")
    if a.count(bul) == 1 and yaz[len(bul):].strip() not in a:
        return dict(eski=a, yeni=a.replace(bul, yaz), simdi="eski")
    return None


def kutu(P, S, taraf):
    return [{**q, "max_allowed_characters": P["kutu"][taraf]} if q["question_text"] == P["kutu"]["ad"] else q for q in S]


def gorsel_hali(lid, P, C, d):
    """-> eski | yeni | yarim (yukleme baslamis, sonucu kayda gecmemis: ustune yeniden yazilir) | None (taninmiyor)."""
    g = [x for x in C["gorsel"] if x[0] == P["gorsel"]["sira"]]
    if len(g) != 1 or g[0][2] != P["gorsel"]["alt"]:
        return None
    k = d.get(lid) or {}
    if k.get("suren"):
        return "yarim"
    return k["taraf"] if k.get("no") == g[0][1] else "eski" if g[0][1] == P["gorsel"]["no"] else None


def haller(lid, P, C, O, d):
    """-> {parca: eski | yeni | yarim | None}. None: canlidaki hal plandakilerden biri degil."""
    out = {}
    for pid, v in P["ozellik"].items():
        out["ozellik." + pid] = next((t for t in ("eski", "yeni") if O.get(pid) == deger(v[t])), None)
    if "etiket" in P:
        out["etiket"] = next((t for t in ("eski", "yeni") if C["alan"]["tags"] == P["etiket"][t]), None)
    if "metin" in P:
        out["metin"] = (metin(P, C["aciklama"]) or {}).get("simdi")
    if "kutu" in P:
        s = [q["max_allowed_characters"] for q in C["soru"] if q["question_text"] == P["kutu"]["ad"]]
        out["kutu"] = next((t for t in ("eski", "yeni") if s == [P["kutu"][t]]), None)
    if "gorsel" in P:
        out["gorsel"] = gorsel_hali(lid, P, C, d)
    return out


def ilan_denetle(lid, P, C):
    """Bu gercekten o ilan mi ve yayinda mi; degilse DUR."""
    if C["listing_id"] != lid or C["alan"]["state"] != "active" or C["alan"]["taxonomy_id"] != P["kategori"] or C["alan"]["listing_type"] != "download":
        dur(f"{lid} {P['ad']}: beklenen yayindaki dijital ilan degil ({C['alan']['state']}, {C['alan']['taxonomy_id']}, {C['alan']['listing_type']})")
    if "metin" in P:
        X.ilan_mi(X.PLAN["ilanlar"][lid], C)
        if C["ceviri"]:
            dur(f"{lid} {P['ad']}: ilanda ceviri var ({C['ceviri']}); yeni cumle yalniz Ingilizcede kalirdi")


def hedef(P, C, O, taraf):
    """Yazimdan sonra beklenen tam hal: C + O, yalniz plandaki parcalar hedefte. Gorselin yeni numarasi burada bilinmez (None)."""
    H, N = json.loads(json.dumps(C)), dict(O)
    for pid, v in P["ozellik"].items():
        N.pop(pid, None)
        if v[taraf]:
            N[pid] = deger(v[taraf])
    if "etiket" in P:
        H["alan"]["tags"] = P["etiket"][taraf]
    if "metin" in P:
        H["aciklama"] = metin(P, C["aciklama"])[taraf]
    if "kutu" in P:
        H["soru"] = kutu(P, C["soru"], taraf)
    return H, N


def farklar(H, N, S, O):
    """Beklenen hal (H, N) ile okunan (S, O) arasinda farkli alanlar."""
    k = [f"alan.{a}" for a in H["alan"] if H["alan"][a] != S["alan"].get(a)] + [a for a in ("malzeme", "ceviri", "film", "gorsel") if H[a] != S[a]]
    k += ["aciklama"] * (X.duz(H["aciklama"]) != X.duz(S["aciklama"])) + ["kutu"] * (not X.soru_ayni(S["soru"], H["soru"]))
    return k + [f"ozellik.{p}" for p in sorted({*N, *O}) if N.get(p) != O.get(p)]


# ---------------------------------------------------------------- yazim
def dur_yaz(k, lid, v, sart=False):
    """"Farkta durur" kaydi: ilk yazimdan ONCE acilir (SURUYOR), ilan PASS olunca silinir; kosu ortada olurse de sonraki yazim once bu ilana bakilmasini ister."""
    d = dict(k.d.get("dur") or {})
    if d.get(lid) != v:
        d.pop(lid, None)
        k.yaz(sart=sart, dur={**d, **({lid: v} if v else {})})


def gorsel_yaz(api, shop, lid, P, C, k, taraf, dosya):
    """Ayni siranin USTUNE yazar: ilan hicbir an eksik gorselle kalmaz. -> yeni gorsel numarasi (cevap kaybolduysa None)."""
    g, yol = P["gorsel"], f"/shops/{shop}/listings/{lid}/images"
    veri = {"rank": str(g["sira"]), "overwrite": "true", "alt_text": g["alt"]}
    onceki = k.d.get(lid) or {}
    k.yaz(**{lid: {**onceki, "suren": taraf}})            # Drive'a yazilamazsa DUR: yukleme baslamaz
    try:
        with dosya.open("rb") as f:
            y = api.bir("POST", yol, veri, lambda: api.post_file(yol, files={"image": (f"{lid}_{g['sira']}.png", f, "image/png")}, data=veri, tekrar=1))
        return int((y or {}).get("listing_image_id") or 0) or None
    except SystemExit as e:
        if F.kesin(e) and not onceki.get("suren"):        # istek islenmedi: kayit eski haline
            k.yaz(sart=False, **{lid: onceki})
            raise
        E.log(f"::warning::{lid} gorsel cevabi: {str(e.code)[:200]}")
    except Exception as e:  # noqa: BLE001
        E.log(f"::warning::{lid} gorsel cevabi: {type(e).__name__}: {str(e)[:200]}")
    return None


def ilan_yaz(api, shop, lid, P, Y, k, taraf, D):
    """Bir ilan: taze okuma yedekle ayniysa farkli parcalar yazilir, sonra tamami geri okunur. -> (sonuc, ayrinti)"""
    C = X.tek_oku(_lid(api, lid), Y["ilan"])
    if C["alan"]["state"] != "active":                    # updateListing taslagi yayina alir: durum yazimdan hemen once okunur
        raise SystemExit(f"DUR: {lid} yayinda degil; yazilmadi")
    O = ozellik_oku(api, shop, lid)                       # yedekten sonra baskasi degistirdiyse ustune yazilmaz
    if "kutu" in P:
        C["soru"] = X.kutu_oku(api)
    f = farklar(Y["ilan"], Y["ozellik"], C, O)
    if f:
        return "DURDU", f"yedekten sonra degismis: {f}; yazilmadi"
    hal = haller(lid, P, C, O, k.d)
    if None in hal.values():
        return "DURDU", f"beklenmeyen hal: {hal}; yazilmadi"
    isler = [p for p, h in hal.items() if h != taraf]
    if not isler:
        return "ZATEN_TAMAM", None
    H, N = hedef(P, C, O, taraf)
    yol, no, hata = f"/shops/{shop}/listings/{lid}", None, None
    if taraf == "yeni":
        dur_yaz(k, lid, dict(sonuc="SURUYOR", ayrinti="kosu bu ilanin yaziminda kesildi"), sart=True)
    if time.time() - C["saat"] > TAZE_SN and (api.get(f"/listings/{lid}") or {}).get("state") != "active":
        raise SystemExit(f"DUR: {lid} yayinda degil; yazilmadi")
    v = {**({"description": H["aciklama"]} if "metin" in isler else {}), **({"tags": ",".join(H["alan"]["tags"])} if "etiket" in isler else {})}
    try:
        if v:
            if "description" in v:
                with E.artwork_kabul():
                    api.bir("PATCH", yol, v, lambda: api.patch(yol, v))
            else:
                api.bir("PATCH", yol, v, lambda: api.patch(yol, v))
        if "kutu" in isler:
            u, b = yol + "/personalization?supports_multiple_personalization_questions=true", {"personalization_questions": H["soru"]}
            api.bir("POST", u, b, lambda: api.post_json(u, b))
        for pid in P["ozellik"]:
            if "ozellik." + pid in isler:
                u, d = f"{yol}/properties/{pid}", P["ozellik"][pid][taraf]
                if d:
                    b = {"value_ids": str(d[0]), "values": d[1]}
                    api.bir("PUT", u, b, lambda: api.put(u, b))
                else:
                    api.bir("DELETE", u, None, lambda: api.delete(u, ok404=True))
        if "gorsel" in isler:
            no = gorsel_yaz(api, shop, lid, P, C, k, taraf, D[lid])
    except (SystemExit, E.requests.RequestException, ValueError) as x:      # istek islenmis olabilir: sonuc canlidan okunur
        hata = str(x)[:300]
        E.log(f"::warning::{lid} yazim cevabi: {hata}")
    i_g = next((i for i, x in enumerate(C["gorsel"]) if "gorsel" in P and x[0] == P["gorsel"]["sira"]), None)
    fark = ["okunamadi"]
    for i in range(TUR):                                  # Etsy okumasi yazimdan sonra kisa sure bayat gelebilir
        i and time.sleep(BEKLE_SN)
        try:
            S = X.oku(api, [lid])[lid]
            if i >= 2:                                    # toplu okuma bayat kalirsa ilanin kendi uclari
                S = {**X.tek_oku(api, S), "soru": X.kutu_oku(api)}
            T = ozellik_oku(api, shop, lid)
        except (SystemExit, E.requests.RequestException, ValueError) as x:
            fark, hata = ["okunamadi"], hata or str(x)[:300]
            if str(x).startswith("DUR: kota"):
                break
            continue
        if "gorsel" in isler:                             # yeni numara: eskisinden farkli, cevap geldiyse cevaptaki; gerisi aynen
            n = S["gorsel"][i_g][1] if len(S["gorsel"]) > i_g else None
            if n and n != C["gorsel"][i_g][1] and no in (None, n):
                H["gorsel"][i_g] = [C["gorsel"][i_g][0], n, P["gorsel"]["alt"]]
                if S["gorsel"] == H["gorsel"] and k.d[lid].get("no") != n:
                    k.yaz(sart=False, **{lid: dict(no=n, taraf=taraf)})
            else:
                H["gorsel"][i_g] = ["yeni gorsel gorunmuyor"]
        fark = farklar(H, N, S, T)
        if not fark:
            return "PASS", hata
    return ("BELIRSIZ" if fark == ["okunamadi"] else "FAIL"), f"{hata or ''} fark {fark}".strip()


def _lid(api, lid):
    api.lid = lid                                         # ilan_metin_toplu okuyuculari ilani buradan alir
    return api


# ---------------------------------------------------------------- modlar
def kuru(api, shop, isler, k, out):
    C = X.oku(api, list(isler))
    Y = {i: dict(ilan=C[i], ozellik=ozellik_oku(api, shop, i)) for i in isler}
    kaydet(out, "YEDEK.json", dict(saat=time.time(), ilanlar=Y))
    R, kotu = {}, {}
    for i, P in isler.items():
        try:
            ilan_denetle(i, P, C[i])
            R[i] = dict(ad=P["ad"], **haller(i, P, C[i], Y[i]["ozellik"], k.d))
            if None in R[i].values():
                kotu[i] = R[i]
        except SystemExit as e:
            R[i] = kotu[i] = dict(ad=P["ad"], sorun=str(e.code))
    kaydet(out, "PLAN.json", R)
    say = {t: sum(v == t for r in R.values() for a, v in r.items() if a != "ad") for t in ("eski", "yeni", "yarim")}
    E.log(f"KURU {len(isler)} ilan | parca: {say} | sorunlu ilan {len(kotu)} | istek {api.calls} | kota {api.remaining}")
    for i, r in kotu.items():
        E.log(f"::error::{i} {r}")
    return Y, R, 1 if kotu else 0


def yaz(api, shop, isler, k, taraf, D, out, bakildi=""):
    acik = {i: v for i, v in (k.d.get("dur") or {}).items() if i in isler and i != bakildi}
    if acik and taraf == "yeni":                          # "farkta durur" yeniden kosuda da surer; geri donus engellenmez ama kaydi da silmez
        i, v = next(iter(acik.items()))
        dur(f"onceki kosu {i} ilaninda {v['sonuc']} ile durdu ({v['ayrinti']}); once o ilana bakilir, sonra bakildi={i} ile kosulur")
    p = Path(out, "YEDEK.json")
    y = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    Y = y.get("ilanlar") or {}
    if set(Y) != set(isler) or time.time() - y["saat"] > YEDEK_SN:
        dur("yedek bu kosunun yedegi degil ya da 1 saatten eski")
    for i, P in isler.items():                            # ilk yazimdan ONCE hepsi
        ilan_denetle(i, P, Y[i]["ilan"])
        if None in (h := haller(i, P, Y[i]["ilan"], Y[i]["ozellik"], k.d)).values():
            dur(f"{i} {P['ad']} beklenmeyen hal: {h}; hicbir sey yazilmadi")
    R = {i: dict(ad=P["ad"], sonuc="YAZILMADI") for i, P in isler.items()}
    durdu = False
    for i, P in isler.items():
        if api.remaining is not None and int(api.remaining) < PAY + E.KOTA_SINIRI:
            E.log(f"KOTA YETMEDI: kalan {api.remaining} < {PAY + E.KOTA_SINIRI}; kalan ilanlar sonraki kosuda")
            break
        once = (k.d.get("dur") or {}).get(i)
        try:
            s, a = ilan_yaz(api, shop, i, P, Y[i], k, taraf, D)
        except (SystemExit, E.requests.RequestException, ValueError) as x:
            s, a = "DURDU", str(x)[:300]
        R[i].update(sonuc=s, ayrinti=a)
        kaydet(out, "RAPOR.json", R)
        E.log(f"{i} {P['ad']}: {s}{' | ' + str(a) if a else ''} | kota {api.remaining}")
        if taraf == "yeni":                               # DURDU: bu ilana hicbir sey gonderilmedi, onceki kayit neyse o kalir
            dur_yaz(k, i, None if s in ("PASS", "ZATEN_TAMAM") else once if s == "DURDU" else dict(sonuc=s, ayrinti=str(a)[:300]))
        if s not in ("PASS", "ZATEN_TAMAM"):
            durdu = True
            break
    kaydet(out, "RAPOR.json", R)
    n = [r["sonuc"] for r in R.values()]
    tamam = n.count("PASS") + n.count("ZATEN_TAMAM") == len(n)
    E.log(f"{'PASS' if tamam else 'FAIL' if durdu else 'YARIM (kota)'} {taraf} | " + ", ".join(f"{x} {n.count(x)}" for x in sorted(set(n))) + f" | istek {api.calls} | kota {api.remaining}")
    return 0 if tamam else 1


def medya_bul(klasor, isler, taraf):
    """Paketteki her dosyayi sha256 ile tanir -> {ilan: yol}; biri eksikse DUR (ilk istekten once)."""
    var = {hashlib.sha256(p.read_bytes()).hexdigest(): p for p in Path(klasor).rglob("*.png")} if klasor else {}
    ist = {i: P["gorsel"][taraf] for i, P in isler.items() if "gorsel" in P}
    eksik = [i for i, s in ist.items() if s not in var]
    if eksik:
        dur(f"gorsel paketinde {len(eksik)} ilanin {taraf} gorseli yok: {eksik[:5]}")
    return {i: var[s] for i, s in ist.items()}


def sec(grup, ilan, mod):
    """-> {ilan: plan}; deneme ilani basta."""
    G = PLAN[grup]
    if not G["acik"] and mod not in ("kuru", "kontrol"):
        dur(f"{grup} kapali: {G['not']}")
    L = {i: {**G["ortak"], **v} for i, v in sorted(G["ilanlar"].items(), key=lambda x: x[0] != G["deneme"])}
    if ilan and ilan not in L:
        dur(f"{ilan} {grup} grubunda degil")
    return {ilan: L[ilan]} if ilan else L


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz", "geri", "kontrol"])
    ap.add_argument("--grup", required=True, choices=list(PLAN))
    ap.add_argument("--ilan", default="", help="yalniz bu ilan (geri icin); bos = grubun hepsi")
    ap.add_argument("--hedef", choices=["yeni", "eski"], default="yeni", help="kontrol icin")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--bakildi", default="", help="yaz: onceki kosunun FAIL verdigi ilan; canli sayfasina bakildiktan sonra")
    ap.add_argument("--medya", default="", help="gorsel paketi klasoru (takvim: yaz ve geri icin sart; kuruda verilirse paket denetlenir)")
    ap.add_argument("--durum", required=True, help="DURUM.json")
    ap.add_argument("--uzak", default="", help="DURUM.json'in Drive yolu")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.mod in CONFIRM and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    isler, k, taraf = sec(a.grup, a.ilan, a.mod), F.Kayit(a.durum, a.uzak), "eski" if a.mod == "geri" else "yeni"
    D = {t: medya_bul(a.medya, isler, t) for t in ("eski", "yeni")}[taraf] if a.mod in CONFIRM or a.medya else {}      # iki taraf da: geri donus dosyasi olmadan yazim yok
    key, secr, shop = (os.environ[x] for x in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(secr)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, secr)
    if store.needs_refresh():
        store.refresh()
    api = F.Istemci(store)
    if a.mod in CONFIRM:
        return yaz(api, shop, isler, k, taraf, D, a.out, a.bakildi)
    Y, R, kod = kuru(api, shop, isler, k, a.out)
    if a.mod == "kontrol":
        f = {i: r for i, r in R.items() if any(v != a.hedef for x, v in r.items() if x != "ad")}
        E.log(f"KONTROL {'PASS' if not f else 'FAIL'}: {len(R) - len(f)} / {len(R)} ilan {a.hedef} halinde; degil: {list(f)[:10]}")
        return 1 if f else 0
    return kod


if __name__ == "__main__":
    sys.exit(main())
