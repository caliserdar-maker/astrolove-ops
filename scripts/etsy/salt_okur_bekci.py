#!/usr/bin/env python3
"""Salt okuma bekcisi (#122 inceleme ORTA 1 + 2. tur DUSUK-2, 10 Ara). Kapsam: etsy_common'un kullandigi yollar ve requests'in
kendi gonderim katmani. Uc katman:
1) salt_okur_sinif(Etsy): _call yalniz GET; post_file (multipart, _call'dan gecmez) her durumda DUR.
2) SaltOkurIstek: etsy_common.requests yerine konur; request yalniz GET; post yalniz token yenileme adresine (TOKEN_URL, tam esitlik;
   OAuth, Etsy verisine yazmaz); put / patch / delete / head / options / Session dogrudan DUR.
3) adaptor_bekci_kur: requests.adapters.HTTPAdapter.send (requests'in her gonderimi buradan gecer: requests.api, Session, baska
   moduldeki requests kullanimi): yalniz GET ve TOKEN_URL'ye (tam esitlik) POST gecer; gerisi DUR.
BILINEN SINIR: requests disi HTTP yollari kapsam disidir: urllib.request (betigin OAS GET'i bunu kullanir), http.client, urllib3'un
dogrudan kullanimi, alt surec (curl, gh). Bu yollar betikte yalniz urlopen(OAS) olarak var (test S3).
(yd_envanter_oku.salt_okur nesne duzeyindedir, requests katmani yoktur.)
Kullanim: SaltOkur = salt_okur_kur(etsy_common); api = SaltOkur(store)"""

YASAK = "YASAK (salt okuma)"
_ENGELLI = {"put", "patch", "delete", "head", "options", "session"}


def salt_okur_sinif(Etsy):
    class SaltOkur(Etsy):
        """GET disi her cagri programi durdurur (salt okuma)."""
        def _call(self, method, path, *a, **kw):
            if str(method).upper() != "GET":
                raise SystemExit(f"{YASAK}: {method} {path}")
            return super()._call(method, path, *a, **kw)

        def post_file(self, path, *a, **kw):
            raise SystemExit(f"{YASAK}: POST(file) {path}")
    return SaltOkur


class SaltOkurIstek:
    """requests modulu yerine: request yalniz GET; post yalniz token yenileme adresine; gerisi DUR."""
    def __init__(self, asil, token_url):
        self._asil, self._token_url = asil, token_url

    def request(self, method, url, *a, **kw):
        if str(method).upper() != "GET":
            raise SystemExit(f"{YASAK}: {method} {url}")
        return self._asil.request(method, url, *a, **kw)

    def get(self, url, *a, **kw):
        return self._asil.get(url, *a, **kw)

    def post(self, url, *a, **kw):
        if url != self._token_url:
            raise SystemExit(f"{YASAK}: POST {url}")
        return self._asil.post(url, *a, **kw)

    def __getattr__(self, ad):
        if ad.lower() in _ENGELLI:
            raise SystemExit(f"{YASAK}: requests.{ad}")
        return getattr(self._asil, ad)


def adaptor_bekci_kur(token_url):
    """requests.adapters.HTTPAdapter.send'i sarar (bir kez): GET ve TOKEN_URL'ye POST gecer, gerisi DUR."""
    import requests.adapters as ra
    if getattr(ra.HTTPAdapter.send, "_salt_okur", False):
        return
    asil = ra.HTTPAdapter.send

    def send(self, request, *a, **kw):
        m = str(request.method).upper()
        if m == "GET" or (m == "POST" and request.url == token_url):
            return asil(self, request, *a, **kw)
        raise SystemExit(f"{YASAK}: {m} {request.url} (HTTPAdapter)")
    send._salt_okur = True
    ra.HTTPAdapter.send = send


def salt_okur_kur(ec):
    """etsy_common modulune bekciyi takar (uc katman) ve salt okur Etsy sinifini dondurur."""
    if not isinstance(ec.requests, SaltOkurIstek):
        ec.requests = SaltOkurIstek(ec.requests, ec.TOKEN_URL)
    adaptor_bekci_kur(ec.TOKEN_URL)
    return salt_okur_sinif(ec.Etsy)
