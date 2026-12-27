"""Sahte Etsy, ag kapali: bilinen AYNI ve bilinen FARKLI ornek."""
import socket
import tempfile


def _yok(*a, **k):
    raise RuntimeError("ag kapali")


socket.socket.connect = _yok
import toplu_okuma_olc as T  # noqa: E402


def kos(boz=None, hak=400, env400=False):
    IL = {i: dict(listing_id=int(i), title="t" + i, state="active") for i in ("1", "2")}
    IMG = [dict(rank=1, listing_image_id=5, alt_text="a")]
    TR = {d: dict(language=d, title="T", description="D", tags=["x"]) for d in T.DILLER}
    INV = dict(products=[dict(sku="s")], price_on_property=[1])

    class A:
        remaining = hak

        def get(self, y, params=None, ok404=False):
            A.remaining -= 1
            p = y.split("/")
            if y == "/listings/batch":
                R = [dict(IL[i], images=IMG, videos=[dict(video_id=1)], translations=list(TR.values()), personalization=dict(personalization_questions=[1])) for i in IL]
                if boz:
                    boz(R)
                return dict(results=R)
            if y == "/listings/batch/inventory":
                if env400:
                    raise SystemExit("HATA 400")
                return dict(results=[dict(listing_id=int(i), inventory=INV) for i in IL])
            if y.startswith("/shops/S/listings"):
                return dict(TR[p[-1]])
            return dict(IL[p[2]]) if len(p) == 3 and p[1] == "listings" else {"inventory": INV, "images": dict(results=IMG), "videos": dict(results=[dict(video_id=1)]),
                                                                              "personalization": dict(personalization_questions=[1])}.get(p[-1], {})
    a, L = A(), []
    f = T.olc(T.Okur(a), a, "S", ["1"], ["2"], tempfile.mkdtemp(), L.append)
    return f, L


f, L = kos()
assert f == {"poster": [], "dijital": []}, f
assert L[-1].startswith("istek 31 "), L[-1]
f, L = kos(lambda R: (R[0]["translations"].pop(), R[1]["images"].clear()) and None)
assert {x.split(":")[0] for x in f["poster"]} >= {"ceviri"}, f
f, L = kos(env400=True)
assert any(x.startswith("envanter:") for x in f["poster"]) and any("OLMADI" in x for x in L)
try:
    kos(hak=100)
    raise AssertionError("dusuk hakta durmadi")
except SystemExit:
    pass
print("test 4/4 PASS")
