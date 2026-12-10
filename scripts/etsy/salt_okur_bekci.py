#!/usr/bin/env python3
"""Salt okuma bekcisi (#122 inceleme ORTA 1, 10 Ara): Etsy istemcisinde GET disi HER yol DUR verir. Iki katman:
1) salt_okur_sinif(Etsy): _call yalniz GET; post_file (multipart, _call'dan gecmez) her durumda DUR.
2) SaltOkurIstek: etsy_common.requests yerine konur; Etsy API'ye yalniz GET gider. Tek izinli POST token yenilemesidir (TOKEN_URL;
   OAuth, Etsy verisine yazmaz). put / patch / delete / head / options / Session dogrudan DUR.
Kullanim: SaltOkur = salt_okur_kur(etsy_common); api = SaltOkur(store). (yd_envanter_oku.salt_okur nesne duzeyindedir, requests katmani yoktur.)"""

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


def salt_okur_kur(ec):
    """etsy_common modulune bekciyi takar (iki katman) ve salt okur Etsy sinifini dondurur."""
    if not isinstance(ec.requests, SaltOkurIstek):
        ec.requests = SaltOkurIstek(ec.requests, ec.TOKEN_URL)
    return salt_okur_sinif(ec.Etsy)
