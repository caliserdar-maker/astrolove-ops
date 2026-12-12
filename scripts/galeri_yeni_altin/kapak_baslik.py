#!/usr/bin/env python3
"""Teshis 3 (salt okuma): zone<N>.i.etsystatic.com sabitlemesi (SNI + Host i.etsystatic.com) hangi CDN'i veriyor? Sabitleme ve varsayilan, tur tur."""
import hashlib, http.client, json, os, socket, ssl, sys, time, urllib.request
out = sys.argv[1]; U = os.environ["URLLER"].split()[0]; TUR = int(os.environ.get("TUR", "8")); ARALIK = float(os.environ.get("ARALIK", "30"))
def al(pin):
    if pin is None:
        with urllib.request.urlopen(urllib.request.Request(U, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
            return r.read(), {k.lower(): v for k, v in r.headers.items()}
    class P(http.client.HTTPSConnection):
        def connect(self):
            s = socket.create_connection((pin, 443), timeout=60); self.sock = self._context.wrap_socket(s, server_hostname=self.host)
    c = P("i.etsystatic.com", 443, timeout=60, context=ssl.create_default_context())
    c.request("GET", U.split("etsystatic.com", 1)[1], headers={"User-Agent": "Mozilla/5.0", "Host": "i.etsystatic.com"}); r = c.getresponse(); b = r.read()
    return b, {k.lower(): v for k, v in r.getheaders()}
log = []
for t in range(TUR):
    for pin in (None, "zone1.i.etsystatic.com", "zone2.i.etsystatic.com", "zone3.i.etsystatic.com", "zone4.i.etsystatic.com"):
        try:
            ip = sorted({x[4][0] for x in socket.getaddrinfo(pin or "i.etsystatic.com", 443)})[:2]
            b, h = al(pin)
            k = dict(tur=t, pin=pin, ip=ip, sha12=hashlib.sha256(b).hexdigest()[:12], server=h.get("server"), koken=bool(h.get("etag") and h.get("last-modified")), via=h.get("via"))
        except Exception as e:  # noqa: BLE001
            k = dict(tur=t, pin=pin, hata=str(e)[:80])
        log.append(k); print(json.dumps(k), flush=True)
    time.sleep(ARALIK)
open(f"{out}/BASLIK.json", "w").write(json.dumps(log, indent=1))
