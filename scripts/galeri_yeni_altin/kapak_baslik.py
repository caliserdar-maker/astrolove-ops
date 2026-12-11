#!/usr/bin/env python3
"""Teshis (salt okuma, halka acik URL): kapak CDN yanitlarinin koken / turev ayrimi (basliklar). Her tur: varsayilan, Cache-Control: no-cache,
Accept-Encoding: identity, sorgu parametreli (?t=) istek; tum basliklar loglanir."""
import hashlib, json, os, sys, time, urllib.request
out = sys.argv[1]
U = os.environ["URLLER"].split(); TUR = int(os.environ.get("TUR", "10")); ARALIK = float(os.environ.get("ARALIK", "30"))
U += [u.replace("il_fullxfull", "il_570xN") for u in U]
MODLAR = {"varsayilan": {}, "no_cache": {"Cache-Control": "no-cache", "Pragma": "no-cache"}, "identity": {"Accept-Encoding": "identity"}, "sorgu": {}}
log = []
for t in range(TUR):
    for u in U:
        for m, hd in MODLAR.items():
            uu = u + (f"?t={int(time.time())}" if m == "sorgu" else "")
            try:
                with urllib.request.urlopen(urllib.request.Request(uu, headers={"User-Agent": "Mozilla/5.0", **hd}), timeout=60) as r:
                    b, h = r.read(), {k.lower(): v for k, v in r.headers.items()}
            except Exception as e:  # noqa: BLE001
                log.append(dict(tur=t, url=u[-40:], mod=m, hata=str(e)[:80])); continue
            k = dict(tur=t, url=u[-40:], mod=m, sha12=hashlib.sha256(b).hexdigest()[:12], boyut=len(b), koken=bool(h.get("etag") and h.get("last-modified")),
                     baslik={x: h[x] for x in h if x in ("etag", "last-modified", "age", "cache-control", "expires", "vary", "via", "x-cache", "server-timing", "content-type", "x-served-by", "x-etsy-request-uuid", "content-encoding", "date")})
            log.append(k)
            print(f"t{t} {u[-34:-4]:30s} {m:10s} {k['sha12']} {len(b):7d} koken={k['koken']} {h.get('server-timing','')[:90]}", flush=True)
    time.sleep(ARALIK)
open(f"{out}/BASLIK.json", "w").write(json.dumps(log, indent=1))
