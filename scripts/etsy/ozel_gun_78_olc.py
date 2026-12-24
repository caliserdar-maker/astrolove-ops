"""Gecici salt okuma: 78 posterin canli hali + 1027 kategorisinin Holiday degerleri. Yazim cagrisi yok."""
import collections, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ozel_gun_78 as M
E = M.E
M.PLAN["haric"] = {}
E.mask(os.environ["ETSY_API_KEY"]); E.mask(os.environ["ETSY_SHARED_SECRET"])
s = E.TokenStore(os.environ["TOKEN_FILE"], os.environ["ETSY_API_KEY"], os.environ["ETSY_SHARED_SECRET"])
if s.needs_refresh():
    s.refresh()
api, shop = E.Etsy(s), os.environ["ETSY_SHOP_ID"]
r = api.get("/seller-taxonomy/nodes/1027/properties")["results"]
h = [p for p in r if int(p["property_id"]) == M.OZELLIK]
o = [p for p in r if p.get("name") == "Occasion"]
for p in h + o:
    E.log(json.dumps({k: p.get(k) for k in ("property_id", "name", "is_multivalued", "max_values_allowed", "is_required", "supports_attributes")}) + " | " + str([(v["value_id"], v["name"]) for v in p["possible_values"]]))
M.kaydet("_out", "TAKSONOMI.json", h + o)
n0 = api.calls
idler = M.kapsam("kalan")
M.oku(api, shop, idler, "yaz", "_out")
Y = json.loads(Path("_out/YEDEK.json").read_text())
E.log(f"OLCUM: 78 ilan oku istegi {api.calls - n0}")
E.log("Holiday: " + str(collections.Counter(str(M.sade(y["ozellikler"]).get(M.OZELLIK)) for y in Y.values())))
E.log("Occasion: " + str(collections.Counter(str(M.sade(y["ozellikler"]).get(int(o[0]["property_id"]))) for y in Y.values()) if o else None))
E.log("state: " + str(collections.Counter(y["ilan"]["state"] for y in Y.values())))
P = api.get(f"/shops/{shop}/listings/4647046047/properties")["results"]
E.log("4647046047 Holiday: " + str(M.sade(P).get(M.OZELLIK)))
