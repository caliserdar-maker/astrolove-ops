"""Az istekle okuma: ilanin gorseli, filmi, kutulari ve 9 cevirisi TEK istekte; bir grubun hepsi (100 ilana kadar) 1 istekte, envanterleri 1 istekte. YALNIZ GET.
Olcum 27 Ara 2026 (salt okuma, kosu 52072349050 ve 52072568556): 100 ilanda 9 dil tam; 1 poster ve 1 dijitalde tekil uclarla fark yok. Belge: Etsy "Inventory and Shipping Data Migration".
Kullanim: canli_oku(api, shop) gibi yalniz api.get kullanan okuyucuya api yerine Hazir verilir. Hazir'da olmayan ya da beklenen bicimde gelmeyen her parca kendi tekil ucundan okunur;
gorsel listesi (/images), renk bagi, ozellikler ve dosyalar HER ZAMAN tekil uctan okunur (poster canli_oku'su gorsel listesini iki kaynaktan karsilastirir).
SINIR: yazimdan sonra ne kadar bayat kaldigi olculmedi. Bu yuzden bir metnin USTUNE yazmadan once o metin kendi ucundan okunur; toplu okumayla FAIL veren ilan tekil() ile yeniden okunur."""
import re

EK = "Images,Videos,Translations,Personalization"
AZAMI = 100                      # Etsy siniri: istek basina ilan
YOL = re.compile(r"(?:/shops/\d+)?/listings/(\d+)(?:/(inventory|videos|personalization|translations/([a-z]{2})))?")
EKLI = ("videos", "translations", "personalization", "file_data")      # yalniz images istenince bos gelen alanlar (olculdu): ilan kaydi eski bicimde kalsin


class Hazir:
    """Okunmus kaydi tekil uclarin cevap bicimiyle sunar. Yazma yolu yok."""
    def __init__(self, api, kayit=None, envanter=None, haric=()):
        self._api, self._k, self._env, self._haric = api, kayit or {}, envanter, haric
        self.lid = str(self._k["listing_id"]) if self._k else getattr(api, "lid", None)

    @property
    def remaining(self):
        return self._api.remaining

    def _hazirdan(self, path, params):
        m = YOL.fullmatch(path)
        if not m or not self._k or m[1] != self.lid or m[2] in self._haric:
            return None
        parca, dil, k = m[2], m[3], self._k
        if parca is None:
            return {**k, **{a: None for a in EKLI if a in k}} if (params or {}).get("includes") == "images" and isinstance(k.get("images"), list) else None
        if parca == "inventory":
            return self._env
        if parca == "videos":
            return dict(results=k["videos"]) if isinstance(k.get("videos"), list) else None
        if parca == "personalization":
            p = k.get("personalization")
            return p if isinstance(p, dict) and isinstance(p.get("personalization_questions"), list) else None
        t = k["translations"].get(dil) if isinstance(k.get("translations"), dict) else None
        return t if isinstance(t, dict) and t.get("title") and t.get("description") and isinstance(t.get("tags"), list) and str(t.get("language") or dil).lower()[:2] == dil else None

    def get(self, path, params=None, ok404=False):
        x = self._hazirdan(path, params)
        return x if x is not None else self._api.get(path, params=params, ok404=ok404)


def tekil(api):
    """Her parca kendi ucundan (eski yol): toplu okumanin bayat kalabilecegi yerde son soz."""
    return Hazir(api)


def tek(api, lid, haric=()):
    """Bir ilan, 1 istek (envanter haric). haric: yine de kendi ucundan okunacak parcalar."""
    k = api.get(f"/listings/{lid}", params={"includes": EK})
    if str((k or {}).get("listing_id")) != str(lid):
        raise SystemExit(f"DUR: {lid} okunamadi")
    return Hazir(api, k, haric=haric)


def toplu(api, idler, haric=()):
    """{ilan no: Hazir}; 100 ilan basina 2 istek. Eksik ya da envantersiz ilan varsa DUR."""
    idler = [str(i) for i in idler]
    K, V = {}, {}
    for i in range(0, len(idler), AZAMI):
        p = {"listing_ids": ",".join(idler[i:i + AZAMI])}
        K.update({str(x.get("listing_id")): x for x in (api.get("/listings/batch", params={**p, "includes": EK}) or {}).get("results") or []})
        V.update({str(x.get("listing_id")): x.get("inventory") for x in (api.get("/listings/batch/inventory", params=p) or {}).get("results") or []})
    eksik = [i for i in idler if i not in K or not isinstance(V.get(i), dict) or not V[i].get("products")]
    if eksik:
        raise SystemExit(f"DUR: toplu okumada eksik ilan: {eksik}")
    return {i: Hazir(api, K[i], V[i], haric) for i in idler}
