#!/usr/bin/env python3
"""Kapi siniflamasi (6 Ara 2026, Serdar: "kucuk sorunlar gecsin ben zaten kontrol ediyorum gondermeden once"; KARARLAR_20261206_93).
OLCUM KODU VE ESIKLER DEGISMEZ: bu betik olcmez, yalniz mevcut kapi JSON'larini okuyup KARARI iki sinifa ayirir:
  ENGEL (bugunku FAIL davranisi aynen: musteri dosyasi yazilmaz): girdi (Etsy okumasi == uretim girdisi), kapi c (burclar ve yerleri),
        kapi d (yazilar), kapi h (cerceve / piksel tam), kapi g'nin dosya kismi (var, piksel / olcu, dpi, 4:4:4, bayt siniri), teslim
        (KESIT_OZET teslim), 1:1 kesit (isim ve mesaj kapsamasi), kosu / dosya kimligi (kapi_bu_dosyanin, kosu_ayni), uretim / olcum cokmesi
        (JSON yok, bozuk, 'hata' alani, cikis kodu JSON ile celisiyor), onizleme dosyasi yok / boyu / orani yanlis.
        Siniflamaya uymayan her kapi (or. f & kapisi, PW L leke, PW K kesik uc, bilinmeyen anahtar) ve olculemeyen UYARI kapisi
        (kapi a / j 'sebep', g halka olcusu yok, halka JSON 'hata') temkinli tarafta ENGEL.
        Kapi j 'engel' alani (yerel leke, DOKU_ESLE=1; 18 Ara Merkez) ENGEL.
  UYARI (dosya normal yazilir, klasore Turkce UYARI.txt): kirmizi_nokta, kapi a, kapi b, kapi e, kapi i, kapi j, kapi g'nin halka kismi,
        halka_kapi (baski / onizleme; HALKA_KAPI_ATLA=1 ise hic sayilmaz, bugunku istisna), onizleme icerik farki.
Kullanim:
  kapi_sinif.py --kapi KAPI.json [--bicim siparis|dbpw --renk R --olcu O] [--kesit KESIT_OZET.json] [--halka H.json ...] [--halka-bekle]
                [--halka-atla] [--rc kapi=N] [--rc kesit=N] [--rc halka=N] [--uyari-txt YOL] [--json YOL]
Cikis: 0 TEMIZ, 10 UYARI (UYARI.txt yazilir), 1 ENGEL (UYARI.txt yazilmaz; varsa silinir). Baska her cikis kodu (cokme) cagiran icin ENGEL.
Logda yalniz kapi adlari (musteri verisi yok)."""
import json
import sys
from pathlib import Path

ENGEL_KAPI = ("c", "d", "h")                      # tamamen ENGEL
UYARI_KAPI = ("a", "b", "e", "i", "j")            # FAIL -> UYARI (olculemiyorsa ENGEL); j doku (19 Ara, DOKU_ESLE=1)
ZORUNLU_KAPI = ("c", "d", "g", "h")               # yoksa ENGEL
KESIT_ENGEL = ("girdi", "teslim", "kesit")
UK_KIMLIK = ("kapi_bu_dosyanin", "kosu_ayni")

METIN = {
    "a": "Ana cizim bolgesi standart posterden biraz farkli olabilir. Ortadaki buyuk sembollere yakindan bak.",
    "b": "Ogeler arasinda hafif renk farki olabilir. Altin tonlarini birbirine gore kontrol et.",
    "e": "Ana bolgenin kenarlarinda hafif gecis izi olabilir. Ortadaki cizimin kenarlarina bak.",
    "j": "Altin ogelerin parlama ve golgesi buyuk sembolden biraz farkli olabilir. Kucuk isaretlere ve yazilara yakindan bak.",
    "i": "Posterin yan serit birlesim cizgisinde hafif iz olabilir. Sol ve sag kenarlara yakindan bak.",
    "halka": "Arka planda hafif halka (dalga) deseni olabilir. Koyu zemine yakindan bak.",
    "onizleme": "Onizleme dosyasi asil dosyadan biraz farkli olabilir. Onizlemeyi ac, asil dosyayla karsilastir.",
}


def _oku(p):
    try:
        x = json.load(open(p, encoding="utf-8"))
        return x if isinstance(x, dict) else None
    except Exception:
        return None


def _yer(kutu, boyut):
    """[x0, y0, x1, y1] kutusunun merkezi -> 'ust sag' gibi Turkce konum."""
    try:
        W, H = float(boyut[0]), float(boyut[1])
        cx, cy = (kutu[0] + kutu[2]) / 2 / W, (kutu[1] + kutu[3]) / 2 / H
    except Exception:
        return ""
    d = "ust" if cy < 1 / 3 else ("alt" if cy > 2 / 3 else "orta")
    y = "sol" if cx < 1 / 3 else ("sag" if cx > 2 / 3 else "orta")
    if d == y == "orta":
        return "orta"
    return y if d == "orta" else (d if y == "orta" else f"{d} {y}")


def dbpw_duzle(k, renk, olcu):
    """kapi_db_pw.py ciktisi -> siparis_kapi bicimi (pw_duzenle.py ile ayni secim: olcunun harf kapilari + L + K; N not, kapi degil)."""
    kr = k.get(renk) if isinstance(k.get(renk), dict) else None
    ko = kr.get(olcu) if kr and isinstance(kr.get(olcu), dict) else None
    if ko is None:
        return {"hata": ["kapi_db_pw renk / olcu sonucu yok"], "PASS": False}
    d = {a: v for a, v in ko.items() if isinstance(v, dict)}
    for a in ("L", "K"):
        d[a] = kr.get(a) if isinstance(kr.get(a), dict) else {"PASS": False, "hata": f"{a} sonucu yok"}
    d["PASS"] = bool(k.get("PASS") is True and kr.get("PASS") is True and ko.get("PASS") is True
                     and all(v.get("PASS") is True for v in d.values() if isinstance(v, dict)))
    return d


def g_bol(g):
    """kapi g -> (dosya_kismi_ok, halka_durum) ; halka_durum: 'ok' | 'fail' | 'yok'. Esikler g'nin kendi alanlarindan (siparis_kapi.py)."""
    if "hata" in g:
        return False, "yok"
    try:
        sinir = int(g.get("sinir_bayt", 20_000_000))
        dosya = bool(int(g["bayt"]) < sinir and g["boyut"] == g["hedef"] and g["ornekleme_444"] is True
                     and list(g["dpi_teslim"]) == [300, 300] and list(g["dpi_ana"]) == [300, 300])
    except (KeyError, TypeError, ValueError):
        return False, "yok"
    h, e = g.get("halka"), g.get("halka_esik")
    if h is None or e is None:
        return dosya, "yok"
    try:
        return dosya, ("ok" if float(h) <= float(e) else "fail")
    except (TypeError, ValueError):
        return dosya, "yok"


def sinifla(kapi, kesit=None, halkalar=None, halka_bekle=False, halka_atla=False, rc=None):
    """-> (engel[list], uyari[list], metin[list]). engel bos degilse ENGEL."""
    rc = rc or {}
    engel, uyari, metin = [], [], []
    if not isinstance(kapi, dict):
        return ["KAPI.json yok / okunamadi"], [], []
    if kapi.get("hata"):
        engel.append("KAPI hata alani (uretim / duzen)")
    kp = kapi.get("PASS")
    if rc.get("kapi") not in (None, 0, 1):
        engel.append(f"kapi cikis kodu {rc.get('kapi')} (cokme)")
    if rc.get("kapi") == 0 and kp is not True:
        engel.append("kapi cikis 0 ama KAPI PASS degil")
    if rc.get("kapi") == 1 and kp is True:
        engel.append("kapi cikis 1 ama KAPI PASS (cokme)")
    for ad in ZORUNLU_KAPI:
        if not isinstance(kapi.get(ad), dict):
            engel.append(f"kapi {ad} yok")
    tum_gecti = True
    for ad, v in kapi.items():
        if not isinstance(v, dict):
            continue
        if v.get("PASS") is True:
            continue
        tum_gecti = False
        if ad == "g":                                                  # FAIL: dosya kismi ENGEL, yalniz halka kismi UYARI
            dosya, hd = g_bol(v)
            if not dosya:
                engel.append("kapi g dosya (var / piksel / dpi / 4:4:4 / bayt)")
            if hd == "yok":
                engel.append("kapi g halka olculemedi")
            elif hd == "fail":
                uyari.append("kapi g halka"); metin.append(METIN["halka"])
            elif dosya:
                engel.append("kapi g PASS false, neden bulunamadi")
            continue
        if ad in UYARI_KAPI:
            if ad in ("a", "j") and v.get("sebep") is not None:      # j: doku olculemedi (19 Ara, inceleme D1) -> a gibi ENGEL
                engel.append(f"kapi {ad} olculemedi (sebep)")
            elif ad == "j" and v.get("engel"):                       # j yerel leke (18 Ara, Merkez: ENGEL duzeyi; PR #200 inceleme 1-3)
                engel.append("kapi j yerel leke")
            else:
                uyari.append(f"kapi {ad}"); metin.append(METIN[ad])
        elif ad in ENGEL_KAPI:
            engel.append(f"kapi {ad}")
        else:
            engel.append(f"kapi {ad} (siniflanmamis, temkinli ENGEL)")
    if kp is not True and tum_gecti and not kapi.get("hata"):
        engel.append("KAPI PASS false, neden bulunamadi")
    if kesit is not None or rc.get("kesit") is not None:
        _kesit(kesit, rc, kapi, engel, uyari, metin)
    if halka_bekle and not halka_atla:
        hl = halkalar or []
        if sorted(str(x.get("tur")) for x in hl) != ["baski", "onizleme"]:
            engel.append("halka kapisi turleri eksik (cokme)")
        hf = []
        for x in hl:
            if x.get("hata") is not None:
                engel.append(f"halka {x.get('tur')} olculemedi (hata)")
            elif x.get("PASS") is not True:
                hf.append(str(x.get("tur")))
        if hf:
            uyari.append("halka_kapi " + "+".join(sorted(hf)))
            if METIN["halka"] not in metin:
                metin.append(METIN["halka"])
        if rc.get("halka") not in (None, 0) and not hf and not engel:
            engel.append(f"halka cikis kodu {rc.get('halka')} ama JSON PASS (cokme)")
    return engel, uyari, metin


def _kesit(kesit, rc, kapi, engel, uyari, metin):
    if not isinstance(kesit, dict):
        engel.append("KESIT_OZET yok / okunamadi"); return
    if rc.get("kesit") not in (None, 0, 1):
        engel.append(f"kesit cikis kodu {rc.get('kesit')} (cokme)")
    if rc.get("kesit") == 0 and kesit.get("PASS") is not True:
        engel.append("kesit cikis 0 ama PASS degil")
    if rc.get("kesit") == 1 and kesit.get("PASS") is True:
        engel.append("kesit cikis 1 ama PASS (cokme)")
    bulgu = False
    for ad in KESIT_ENGEL:
        if not (isinstance(kesit.get(ad), dict) and kesit[ad].get("PASS") is True):
            engel.append(f"kesit {ad}"); bulgu = True
    kn = kesit.get("kirmizi_nokta")
    if not isinstance(kn, dict) or kn.get("hata") is not None:
        engel.append("kirmizi_nokta olculemedi"); bulgu = True
    elif kn.get("PASS") is not True:
        bulgu = True
        uyari.append("kirmizi_nokta")
        boyut = (kesit.get("teslim") or {}).get("boyut")
        yerler = [s for s in ("ust", "alt", "sol", "sag") if isinstance(kn.get(s), dict) and kn[s].get("piksel")]
        if yerler:
            konum = ", ".join(f"{s} kenarda" for s in yerler)
        else:
            y = _yer(kn.get("tum_goruntu_ton_kutu"), boyut) if kn.get("tum_goruntu_ton_kutu") else ""
            konum = f"{y} bolgede" if y else "goruntude"
        metin.append(f"{konum[0].upper() + konum[1:]} cok kucuk kirmizimsi leke olabilir. Gondermeden once yakindan bak.")
    on = kesit.get("onizleme")
    if not isinstance(on, dict):
        engel.append("onizleme olcumu yok"); bulgu = True
    elif on.get("PASS") is not True:
        bulgu = True
        if not (on.get("var") is True and on.get("musteri_oran_ayni") is True and on.get("musteri_uzun_kenar") == 2000
                and on.get("musteri_icerik_fark") is not None):
            engel.append("onizleme dosyasi / boyu / orani")
        else:
            uyari.append("onizleme icerik farki"); metin.append(METIN["onizleme"])
    uk = kesit.get("uretim_kapilari")
    if not isinstance(uk, dict):
        engel.append("kesit uretim_kapilari yok"); bulgu = True
    else:
        if uk.get("kapi_bu_dosyanin") is not True:
            engel.append("kapi bu dosyanin degil"); bulgu = True
        if uk.get("kosu_ayni") is False:
            engel.append("kosu ayni degil"); bulgu = True
        for ad, x in uk.items():
            if ad in UK_KIMLIK or ad == "PASS":
                continue
            if not isinstance(kapi.get(ad), dict):
                engel.append(f"kesit uretim_kapilari {ad} KAPI'da yok"); bulgu = True
            elif x is not True:
                bulgu = True                                    # KAPI.json uzerinden siniflandi
        if uk.get("PASS") is not True:
            bulgu = True
    bilinen = set(KESIT_ENGEL) | {"kirmizi_nokta", "onizleme", "uretim_kapilari"}
    for ad, x in kesit.items():
        if ad not in bilinen and isinstance(x, dict) and x.get("PASS") is not True and "PASS" in x:
            engel.append(f"kesit {ad} (siniflanmamis, temkinli ENGEL)"); bulgu = True
    if kesit.get("PASS") is not True and not bulgu:
        engel.append("KESIT PASS false, neden bulunamadi")


def main(a):
    def al(ad, cok=False):
        if cok:
            return [a[i + 1] for i, x in enumerate(a) if x == ad and i + 1 < len(a)]
        return a[a.index(ad) + 1] if ad in a and a.index(ad) + 1 < len(a) else None
    rc = {}
    for x in al("--rc", True):
        k, _, v = x.partition("=")
        try:
            rc[k] = int(v)
        except ValueError:
            rc[k] = v
    kapi = _oku(al("--kapi")) if al("--kapi") else None
    if (al("--bicim") or "siparis") == "dbpw" and isinstance(kapi, dict):
        kapi = dbpw_duzle(kapi, al("--renk") or "", al("--olcu") or "")
    kesit = _oku(al("--kesit")) if al("--kesit") else None
    if al("--kesit") and kesit is None:
        kesit = "okunamadi"
    halkalar = [h for h in (_oku(p) for p in al("--halka", True) if Path(p).is_file()) if h is not None]
    engel, uyari, metin = sinifla(kapi, kesit if al("--kesit") else None, halkalar, "--halka-bekle" in a, "--halka-atla" in a, rc)
    sinif = "ENGEL" if engel else ("UYARI" if uyari else "TEMIZ")
    ut = al("--uyari-txt")
    if ut:
        p = Path(ut)
        if sinif == "UYARI":
            p.write_text("AstroLoveArt siparis dosyasi: KUCUK UYARI (dosya yazildi)\n\n"
                         + "\n".join(f"- {m}" for m in dict.fromkeys(metin))
                         + "\n\nKontrol: " + ", ".join(uyari) + "\n", encoding="utf-8")
        elif p.exists():
            p.unlink()
    if al("--json"):
        json.dump(dict(sinif=sinif, engel=engel, uyari=uyari), open(al("--json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("KAPI_SINIF", sinif, "engel", engel, "uyari", uyari)
    return {"TEMIZ": 0, "UYARI": 10, "ENGEL": 1}[sinif]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
