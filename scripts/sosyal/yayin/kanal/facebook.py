"""Facebook Sayfasi (graph.facebook.com). Reel: video_reels start -> rupload -> finish PUBLISHED (plan R4);
gorunurluk=taslak: reel video_state=DRAFT, gorsel/karusel published=false (gizli test; herkese acik degil);
gorsel: /{page}/photos (yerel dosya yuklenir). Metin alani "caption" (16 Ara; resmi Graph API Reference v27.0 Page Photos, Creating >
Parameters: caption "The description of the photo"; message "Deprecated. Please use the caption param instead."). /feed'te "message" surer.
karusel (coklu foto, Serdar 10 Ara: IG'deki 4 gorselin hepsi): her foto /{page}/photos published=false ile yuklenir (resmi Page Photos:
"upload without publishing"), sonra /{page}/feed attached_media[i]={"media_fbid": id} ile TEK gonderi (resmi Pages API Posts).
Reel kapagi: finish'ten sonra /{video}/thumbnails (source, is_preferred=true); hata gonderiyi HATA yapmaz, uyari (videonun ilk
karesi zaten kapak). Kimlik: {"token" (Sayfa token'i), "page_id"}.
AI isareti (16 Ara 2026): resmi Reels Publishing API (developers.facebook.com/documentation/video-api/guides/reels-publishing.md)
finish adiminda boolean is_ai_generated ("disclose that the reel was created or edited using AI", varsayilan false). yz_beyani=evet
ise reel finish'e is_ai_generated=true gider (IG/Threads gibi). Bu alanla finish hata verirse alan atilarak YENIDEN DENENMEZ: satir
HATA (isaretsiz yayin yok). Geri okuma: belgede alani okuyan GET alani yok, bu yuzden yayindan sonra dogrulama yapilmaz.
/photos ve /feed (gorsel, karusel) olusturmada belgelenmis AI alani yok: gonderilmez. (Graph v27: mevcut gonderi POST /{post-id}
is_ai_generated ile duzenlenebilir; burada kullanilmaz.) Serdar 16 Ara (KARARLAR_20261216_56): gorsel/karusel AI isareti
TASIMAZ, yalniz reel. 16 Ara'dan beri metinde AI cumlesi yok (Serdar karari, K3)."""
import json
import os
import time

import medya as M
from ortak import Hata

VER = os.environ.get("FB_API_VERSION", "v27.0")
BASE = os.environ.get("FB_GRAPH_BASE", "https://graph.facebook.com").rstrip("/") + "/" + VER
REEL_YORUM_BEKLE = 15   # sn; reel islenirken yorum reddedilebilir (inceleme, dogrulanmadi)
RUPLOAD = os.environ.get("FB_RUPLOAD_BASE", "https://rupload.facebook.com").rstrip("/") + "/video-upload/" + VER


def kimlik_dogrula(http, k):
    j, _ = http.iste("GET", f"{BASE}/me", token=k["token"], params={"fields": "id,name"})
    if str(j.get("id")) != str(k["page_id"]):
        raise Hata("Facebook token bu Sayfaya ait degil")
    return j.get("name", "")


def _uyari_ekle(sonuc, ek):
    if not ek:
        return sonuc
    if isinstance(sonuc, tuple):
        return sonuc[0], f"{sonuc[1]}; {ek}"
    return sonuc, ek


def _kapak_koy(http, k, vid, kp):
    """Reel kapagi (cift kapagi). Gonderi yayinda oldugu icin hicbir hata yukari cikmaz: uyari metni ya da ''."""
    if not kp:
        return ""
    try:
        with open(kp["yerel"], "rb") as f:
            j, _ = http.iste("POST", f"{BASE}/{vid}/thumbnails", token=k["token"], data={"is_preferred": "true"},
                             dosyalar={"source": f})
        return "" if isinstance(j, dict) and (j.get("success") or j.get("id")) else "reel kapagi yanit vermedi"
    except Hata as e:
        return f"reel kapagi yazilamadi: {e}"
    except Exception as e:
        return f"reel kapagi yazilamadi: {type(e).__name__}"


def yayinla(http, k, satir, medya, uyku=time.sleep):
    tur, metin = satir["tur"], satir.get("metin", "")
    kp, medya = M.kapak(medya), M.ana(medya)
    m = medya[0]
    taslak = (satir.get("gorunurluk") or "").strip() == "taslak"  # gizli test: herkese acik gonderi YOK
    if tur == "reel":
        j, _ = http.iste("POST", f"{BASE}/{k['page_id']}/video_reels", token=k["token"], data={"upload_phase": "start"})
        vid = j.get("video_id")
        if not vid:
            raise Hata("video_id donmedi")
        veri = m["yerel"].read_bytes()
        j, _ = http.iste("POST", f"{RUPLOAD}/{vid}", token=k["token"], sema="OAuth", govde=veri,
                         basliklar={"offset": "0", "file_size": str(len(veri))})
        if not j.get("success"):
            raise Hata("rupload basarisiz")
        bitir = {"upload_phase": "finish", "video_id": vid, "video_state": "DRAFT" if taslak else "PUBLISHED", "description": metin}
        ai = (satir.get("yz_beyani") or "").strip() == "evet"
        if ai:
            bitir["is_ai_generated"] = "true"
        try:
            j, _ = http.iste("POST", f"{BASE}/{k['page_id']}/video_reels", token=k["token"], data=bitir)
        except Hata as e:
            if not ai:
                raise
            # alan atilarak yeniden deneme YOK: AI isaretsiz reel yayinlanmaz
            raise Hata(f"reel finish is_ai_generated=true ile reddedildi (AI isaretsiz yeniden deneme yok): {e}",
                       belirsiz=e.belirsiz, kod=e.kod)
        if not j.get("success"):
            raise Hata("reel finish basarisiz", belirsiz=True)
        if uyku:
            uyku(REEL_YORUM_BEKLE)   # reel islenirken kapak / yorum reddedilebilir (dogrulanmadi)
        ek = _kapak_koy(http, k, vid, kp)
        return _uyari_ekle(_ilk_yorum(http, k, vid, satir, taslak), ek)
    if tur == "gorsel":
        with open(m["yerel"], "rb") as f:
            j, _ = http.iste("POST", f"{BASE}/{k['page_id']}/photos", token=k["token"],
                             data={"caption": metin, "published": "false" if taslak else "true"}, dosyalar={"source": f})
        no = j.get("post_id") or j.get("id")
        if not no:
            raise Hata("photos no donmedi", belirsiz=True)
        return _ilk_yorum(http, k, no, satir, taslak)
    if tur == "karusel":
        ids = []
        for x in medya:   # yayinlanmamis foto: herkese acik degil; hata olursa gonderi YOK (HATA, belirsiz degil)
            with open(x["yerel"], "rb") as f:
                j, _ = http.iste("POST", f"{BASE}/{k['page_id']}/photos", token=k["token"],
                                 data={"published": "false"}, dosyalar={"source": f})
            if not j.get("id"):
                raise Hata("coklu foto: foto no donmedi")
            ids.append(str(j["id"]))
        veri = {"message": metin, "published": "false" if taslak else "true"}
        for i, fid in enumerate(ids):
            veri[f"attached_media[{i}]"] = json.dumps({"media_fbid": fid})
        j, _ = http.iste("POST", f"{BASE}/{k['page_id']}/feed", token=k["token"], data=veri)
        no = j.get("id")
        if not no:
            raise Hata("feed no donmedi", belirsiz=True)
        return _ilk_yorum(http, k, no, satir, taslak)
    raise Hata(f"facebook tur desteklenmiyor: {tur}")


def _ilk_yorum(http, k, no, satir, taslak, uyku=None, bekle=0):
    """ABD denetimi (Serdar 25 Kas): Etsy linki gonderinin ilk yorumu. Gonderi YAYINLANDI; yorum hatasi gonderiyi HATA yapmaz,
    (no, uyari) dondurulur (calis TAMAM yazar + uyari). Taslakta yorum yok."""
    link = (satir.get("link") or "").strip()
    if taslak or not link:
        return no
    if bekle and uyku:
        uyku(bekle)
    try:
        j, _ = http.iste("POST", f"{BASE}/{no}/comments", token=k["token"], data={"message": link})
        if not isinstance(j, dict) or not j.get("id"):
            return no, "ilk yorum no donmedi"
        return no
    except Hata as e:
        return no, f"ilk yorum yazilamadi: {e}"
    except Exception as e:  # gonderi yayinda: hicbir hata satiri HATA yapmamali
        return no, f"ilk yorum yazilamadi: {type(e).__name__}"
