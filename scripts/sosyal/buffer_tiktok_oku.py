#!/usr/bin/env python3
"""TikTok kanalinin Buffer'daki durumu (SALT OKUMA; yazma cagrisi yok): kanal, baglanti, izinler, kuyruk ve son gonderiler.
Anahtar: ortam BUFFER_API_KEY (yazdirilmaz). Kullanim: buffer_tiktok_oku.py"""
import json
import os
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinterest_buffer as pb  # noqa: E402

KANAL_Q = ("query($o:OrganizationId!){channels(input:{organizationId:$o}){id service name displayName type isDisconnected "
           "isLocked isQueuePaused scopes timezone createdAt metadata{__typename}}}")
GONDERI_Q = ("query($i:PostsInput!,$a:String){posts(first:100,after:$a,input:$i){edges{node{id status via dueAt sentAt "
             "createdAt text externalLink schedulingType assets{type} error{message} metricsUpdatedAt metrics{%s}}}pageInfo{hasNextPage endCursor}}}")
TURLER = ("TikTokPostMetadataInput", "VideoMetadataInput", "VideoAssetInput", "TiktokPostMetadata", "TiktokMetadata", "PostVia", "PostMetric")


def oku(b):
    org = b.org()
    kanallar = b.gql(KANAL_Q, {"o": org})["channels"]
    tt = [k for k in kanallar if k["service"] == "tiktok"]
    out = {"kanal_sayisi": {s: sum(k["service"] == s for k in kanallar) for s in {k["service"] for k in kanallar}},
           "sinirlar": b.sinirlar(), "tiktok": tt, "gonderiler": [],
           "sema": {t: b.tur(t) and {"alan": [f["name"] for f in (b.tur(t).get("fields") or []) + (b.tur(t).get("inputFields") or [])],
                                     "deger": [e["name"] for e in b.tur(t).get("enumValues") or []]} for t in TURLER}}
    if len(tt) != 1:
        raise pb.Hata(f"{len(tt)} TikTok kanali (tam 1 bekleniyor)")
    olcu = " ".join(f["name"] for f in b.tur("PostMetric")["fields"])   # duz (skaler) alanlar; degisirse Buffer hatasi -> DUR
    imlec = None
    for _ in range(10):
        d = b.gql(GONDERI_Q % olcu, {"i": {"organizationId": org, "filter": {"channelIds": [tt[0]["id"]], "status": b._durumlar()}},
                              "a": imlec})["posts"]
        for e in d["edges"]:
            n = e["node"]
            n["text"] = (n["text"] or "")[:90]
            out["gonderiler"].append(n)
        if not d["pageInfo"]["hasNextPage"]:
            return out
        imlec = d["pageInfo"]["endCursor"]
    raise pb.Hata("1000'den fazla gonderi")


if __name__ == "__main__":
    a = pb.anahtar_temizle(os.environ.get("BUFFER_API_KEY", ""))
    if not a:
        sys.exit("BUFFER_API_KEY yok")
    try:
        s = json.dumps(oku(pb.Buffer(requests.Session(), a)), ensure_ascii=False, indent=1)
    except pb.Hata as e:
        sys.exit(f"DUR: {e}")
    if a in s:
        sys.exit("sonucta sir")
    print(s)
