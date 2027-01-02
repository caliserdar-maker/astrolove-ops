"""yt_oku sahte testi: ag kapali, sahte HTTP, sahte Drive."""
import json
import os
import socket
import sys


def _kapali(*a, **k):
    raise RuntimeError("AG KAPALI")


socket.socket.connect = _kapali
socket.create_connection = _kapali
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yt_oku as Y  # noqa: E402
from ortak import Http  # noqa: E402

ANAHTAR = "SAHTE_ANAHTAR_1234567890"


class R:
    headers = {}

    def __init__(self, j, kod=200):
        self.j, self.status_code, self.text = j, kod, ""

    def json(self):
        return self.j


class Oturum:
    def __init__(self, yorum_hata=None):
        self.c, self.h = [], yorum_hata

    def request(self, m, url, **k):
        self.c.append((m, url, k))
        if url.endswith("/token"):
            return R({"access_token": "SAHTE_ERISIM_123"})
        if url.endswith("/search"):
            return R({"items": [{"id": {"videoId": "a"}}, {"id": {"videoId": "b"}}, {"id": {"videoId": "a"}}]})
        if url.endswith("/videos"):
            return R({"items": [{"id": n, "snippet": {"title": t, "description": ""}, "statistics": {"viewCount": z}}
                                for n, t, z in (("a", "Etsy tips", "5"), ("b", "Kedi", "99"), ("c", "etsy traffic", "70"))]})
        if url.endswith("/commentThreads"):
            if self.h:
                return R({"error": {"message": "x", "errors": [{"reason": self.h}]}}, 403)
            return R({"items": [{"snippet": {"totalReplyCount": 1, "topLevelComment": {"snippet": {
                "textDisplay": "tried it", "authorDisplayName": "GIZLI_AD", "likeCount": 3}}}}]})
        raise AssertionError(url)


def kos(anahtar, aramalar=("etsy",), hata=None):
    d, o, g = {}, Oturum(hata), []
    os.environ["YT_API_KEY"] = anahtar
    os.environ["YT_CLIENT_ID"], os.environ["YT_CLIENT_SECRET"] = "cid", "csecret"
    Y.drive_yaz = lambda yol, m: d.__setitem__(yol.rsplit("/", 1)[1], m)
    Y.kimlik.oku = lambda p: {"refresh_token": "SAHTE_YENILEME", "kanal_id": "k"}
    Y.log = lambda m: g.append(str(m))
    rc = Y.main([json.dumps({"aramalar": list(aramalar), "sonra": "2026-07-02", "kelime": "etsy", "video": 10, "yorumlu": 2})], Http(o, lambda s: 0), "t")
    return rc, d, o, g


rc, d, o, g = kos(ANAHTAR)
v = json.loads(d["VIDEO.txt"])
assert rc == 0 and [x["no"] for x in v] == ["c", "a"], "suzme ve siralama"
assert "tried it" in d["YORUM.txt"] and "GIZLI_AD" not in d["YORUM.txt"], "yorumcu adi yazilmaz"
assert all(m == "GET" for m, u, k in o.c), "anahtarla yalniz GET"
assert all(ANAHTAR not in u + json.dumps(k.get("params")) for m, u, k in o.c), "anahtar adreste gitmez"
assert "tried it" not in " ".join(g), "yorum metni gunlukte yok"
rc, d, o, g = kos("")
assert rc == 0 and "YORUM.txt" not in d and not any("commentThreads" in u for m, u, k in o.c), "anahtarsiz yorum istenmez"
assert [u for m, u, k in o.c if m != "GET"] == [u for m, u, k in o.c if u.endswith("/token")], "tek POST izin yenileme"
rc, d, o, g = kos(ANAHTAR, hata="commentsDisabled")
assert rc == 0 and "okunamayan video: 2" in " ".join(g), "yorumu kapali video atlanir"
rc, d, o, g = kos(ANAHTAR, hata="quotaExceeded")
assert rc == 1 and sum("commentThreads" in u for m, u, k in o.c) == 1, "kota hatasinda durur"
rc, d, o, g = kos(ANAHTAR, aramalar=["x"] * 11)
assert rc == 2 and not o.c, "arama siniri"
print("PASS yt_oku")
