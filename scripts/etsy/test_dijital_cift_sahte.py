"""Dijital cift ilani testlerinin ortak sahte Etsy'si (ag yok; kendisi test kosmaz). Canli okumadaki gibi davranir: metinler HTML kodlu doner, soru kimlikleri her yazimda degisir, okuma bir sure bayat
gelebilir. Kullanan: test_dijital_cift_ilan.py, test_dijital_cift_toplu.py"""
import copy
import html
import re

import dijital_cift_ilan as M

E = M.E
ACIKLAMA = "DIGITAL \u2014 Taurus & Virgo's file.  \n\n\u2b50 One JPG.\n\nARTWORK NOTE\n" + E.ARTWORK_NOTE["en"] + "\n"
CEVIRI = {x: dict(title=f"{x} &amp; T", description=f"Metin &amp; {x}.  \n\nNOT\n" + E.ARTWORK_NOTE[x], tags=["a b", "c&#39;d"]) for x in M.DILLER}
ESKI_SORU = [dict(question_type="dropdown", question_text="Color", required=True, options=[dict(label=x) for x in ("Midnight Blue", "Champagne Ivory")]),
             *[dict(question_type="text_input", question_text=x, required=True, instructions="Up to 11 letters &amp; capitals.", max_allowed_characters=11) for x in ("Left name", "Right name")]]


class Yanit:
    def __init__(self, j, kota, kod=200, icerik=b""):
        self._j, self.status_code, self.text, self.content = copy.deepcopy(j), kod, "" if kod < 400 else "hata", icerik
        self.headers = {"x-remaining-today": str(kota)}

    def json(self):
        return self._j

    def raise_for_status(self):
        assert self.status_code < 400


class Token:
    access_token, api_key_header = "t", "k:s"

    def __init__(self, *a):
        pass

    def needs_refresh(self, *a):
        return False


class Sahte:
    """kes: n. yazim islenmeden hata (kes_kod); kayip: n. yazim islenir ama cevap gelmez."""
    def __init__(self, n_gorsel=12, kota=5000, kes=None, kayip=None, film=True, lid=4633975933, aciklama=ACIKLAMA, ceviri=CEVIRI, soru=ESKI_SORU):
        self.lid, self.kes_kod = lid, 500
        self.kota, self.kes, self.kayip, self.yazim, self.sayac, self.bayat, self._eski = kota, kes, kayip, [], 9000, 0, None
        self.L = dict(listing_id=lid, state="active", title="Taurus &amp; Virgo", description=html.escape(aciklama), tags=["taurus gifts"], materials=[], quantity=998,
                      shop_section_id=5, taxonomy_id=1027, shipping_profile_id=None, return_policy_id=None, who_made="i_did", when_made="made_to_order", is_supply=False,
                      should_auto_renew=True, is_customizable=False, is_personalizable=True, listing_type="download", language="en-US", price=dict(amount=1249, divisor=100), views=1)
        self.inv = dict(products=[dict(sku="", property_values=[], offerings=[dict(price=dict(amount=1249, divisor=100), quantity=998, is_enabled=True)])])
        self.dosya = {100 + i: b"eski%d" % i for i in range(1, n_gorsel + 1)}
        self.R = [self._gorsel(100 + i, f"Old card {i}", 1500) for i in range(1, n_gorsel + 1)]
        self.cev = copy.deepcopy(ceviri)
        self.film, self.film_bayt = [self._film(7)] if film else [], {7: b"film"}
        self.istek, self.tek_boz = 0, None                  # tek_boz(kayit, sahte): tek istekli okumanin cevabini bozar (bayat okuma)
        self.soru, self.film_gec = self._soru(soru), 0      # film_gec: yuklenen film bu kadar okumada listede gorunmez

    def _soru(self, qs):
        self.sayac += 1
        return [dict(question_id=self.sayac * 100 + i, max_allowed_files=None, add_on_price=None, **{"instructions": None, "max_allowed_characters": None,
                **q, **({"options": [dict(o, option_id=self.sayac + j) for j, o in enumerate(q["options"])]} if "options" in q else {})}) for i, q in enumerate(qs)]

    def _film(self, i):
        return dict(video_id=i, video_url=f"https://v.etsystatic.com/video/{i}.mp4", width=1, height=1, video_state="active")

    def _gorsel(self, i, alt, en):
        return dict(listing_image_id=i, alt_text=html.escape(alt), full_width=en, full_height=en, url_fullxfull=f"https://i.etsystatic.com/{i}.jpg")

    def galeri(self):
        return [dict(x, rank=i + 1) for i, x in enumerate(self.R)]

    def ekli(self, ek, G=None, Q=None, F=None):
        """getListing / listings/batch + includes: olculen bicim (27 Ara 2026)."""
        assert ek == "Images,Videos,Translations,Personalization"
        return copy.deepcopy(dict(self.L, images=G or self.galeri(), videos=self.film if F is None else F, translations={d: dict(t, language=d) for d, t in self.cev.items()},
                                  personalization=dict(personalization_questions=Q or self.soru)))

    def _yaz(self, m, yol):
        self.yazim.append((m, yol))
        self._eski = [self.bayat, self.galeri(), self.soru, list(self.film)]
        return self.kes == len(self.yazim)

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        self.istek += 1
        yol = url.replace(E.API, "")
        y = lambda j, kod=200: Yanit(j, self.kota, kod)     # noqa: E731
        kisa = yol.replace("/shops/1", "")
        assert kisa.startswith(f"/listings/{self.lid}"), ("baska ilan", yol)
        son = kisa.split(str(self.lid), 1)[1]
        if method == "GET":
            G, Q, F = self.galeri(), self.soru, self.film
            if son == "/videos" and self.film_gec > 0 and [f for f in F if f["video_id"] != 7]:
                self.film_gec -= 1
                F = []
            if self._eski and self._eski[0] > 0 and son in ("", "/personalization", "/videos"):
                self._eski[0] -= 1
                _, G, Q, F = self._eski
            if son == "" and "Translations" in str((params or {}).get("includes")):
                j = self.ekli(params["includes"], G, Q, F)
                if self.tek_boz:
                    self.tek_boz(j, self)
                return y(j)
            if son.startswith("/translations/"):
                t = self.cev.get(son.rsplit("/", 1)[1])
                return y(t) if t else y({}, 404)
            return y({"": dict(self.L, images=G), "/images": dict(results=G), "/inventory": self.inv, "/files": dict(results=[]),
                      "/personalization": dict(personalization_questions=Q), "/properties": dict(results=[dict(property_id=3, value_ids=[4])]), "/videos": dict(results=F)}[son])
        if self._yaz(method, yol):
            return y({}, 400)
        if method == "DELETE" and re.fullmatch(r"/(images|videos)/\d+", son):
            i = int(son.rsplit("/", 1)[1])
            assert i in [x["listing_image_id"] for x in self.R] + [f["video_id"] for f in self.film]
            self.R = [x for x in self.R if x["listing_image_id"] != i]
            self.film = [f for f in self.film if f["video_id"] != i]
        elif method == "POST" and son == "/personalization?supports_multiple_personalization_questions=true":
            for q in json["personalization_questions"]:
                assert set(q) == ({"question_type", "question_text", "required", "options"} if q["question_type"] == "dropdown" else
                                  {"question_type", "question_text", "required", "instructions", "max_allowed_characters"}), q
            self.soru = self._soru(json["personalization_questions"])
        elif method == "PATCH" and son == "":
            assert set(data) == {"description"} and self.L["state"] == "active"
            self.L["description"] = html.escape(data["description"])
        elif method == "PUT" and son.startswith("/translations/"):
            x = son.rsplit("/", 1)[1]
            assert set(data) == {"title", "description", "tags"} and x in self.cev and "&amp;" not in data["title"]
            self.cev[x] = dict(title=html.escape(data["title"]), description=html.escape(data["description"]), tags=[html.escape(g) for g in data["tags"].split(",")])
        else:
            raise AssertionError((method, yol))
        return y({}, 400) if self.kayip == len(self.yazim) else y(dict(self.L))

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        self.istek += 1
        yol = url.replace(E.API, "")
        assert yol in (f"/shops/1/listings/{self.lid}/images", f"/shops/1/listings/{self.lid}/videos"), url
        if self._yaz("POST", yol):
            return Yanit({}, self.kota, self.kes_kod)
        self.sayac += 1
        if yol.endswith("/videos"):
            self.film_bayt[self.sayac] = files["video"][1].read()
            self.film = [*self.film, self._film(self.sayac)]
            return Yanit({}, self.kota, 502) if self.kayip == len(self.yazim) else Yanit(dict(video_id=self.sayac), self.kota, 201)
        i, g = int(data["rank"]) - 1, self._gorsel(self.sayac, data["alt_text"], 2000)
        self.dosya[self.sayac] = files["image"][1].read()
        if data.get("overwrite") == "true":
            self.R[i] = g
        else:
            assert i == len(self.R), "araya ekleme"
            self.R.append(g)
        return Yanit({}, self.kota, 502) if self.kayip == len(self.yazim) else Yanit(dict(listing_image_id=self.sayac), self.kota, 201)

    def get(self, url, timeout=None):
        m = re.fullmatch(r"https://[iv]\.etsystatic\.com/(?:video/)?(\d+)\.(jpg|mp4)", url)
        return Yanit({}, 0, 200, self.film_bayt[int(m[1])] if m[2] == "mp4" else self.dosya[int(m[1])])
