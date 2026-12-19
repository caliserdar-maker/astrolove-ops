# -*- coding: utf-8 -*-
"""v6 icerik derleyici: bir cift icin G1 ve G2'nin TUM ogelerini veriden kurar (tek kaynak; K2 sayilari buradan).
Sablon doldurma (K1): {a} {b} {sezon} {ek} {fixed_sign} {mutable_sign} {sayim}; tanim edati (a / an) koddan.
Eksik metin MetinEksik verir (sessizce bos gecmez)."""
import os
import sys
from dataclasses import dataclass, field

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
sys.path.insert(0, os.path.dirname(KOK))

import zengin_mektup as ZM          # noqa: E402  onayli 24 klasik + 8 gokyuzu + 6 burc mektubu + MEVSIM
import zengin_g1 as ZG1             # noqa: E402  KLASIK an listesi
import zengin_g2 as ZG2             # noqa: E402  18 klasik kupon
import zengin_ortak as Z            # noqa: E402  BURC (tarih, ozellik, sever)
import di_duzelt as DD             # noqa: E402  (DI onayli metin duzeltmeleri)
import metin_g1 as T1               # noqa: E402
import metin_g2 as T2               # noqa: E402
import metin_burc as TB             # noqa: E402
import metin_ek as MEK              # noqa: E402

AD = {k: v["ad"] for k, v in Z.BURC.items()}
SAYI = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}


def edat(ad):
    return ("an " if ad[0].upper() in "AEIOU" else "a ") + ad


@dataclass
class Mektup:
    no: int
    bolum: str
    bas: str            # "OPEN WHEN" / "OPEN IN"
    etiket: str         # an (etiket metni)
    govde: str
    tam: bool           # tam sayfa mi
    icine: str
    soru: list
    kaynak: str         # mevcut / yeni


@dataclass
class Kupon:
    no: int
    grup: str           # classic / sign / you two / occasion / style
    ust: str            # ust baslik
    metin: str
    isaret: tuple = ()  # kupon ustundeki burc isaretleri (anahtar)
    dosya: str = "ana"  # ana / bonus


# ---------------------------------------------------------------- sablon
def sayim(a, b):
    d, _ = TB.mesafe(a, b)
    i, j = TB.SIRA.index(a), TB.SIRA.index(b)
    bas, son = (a, b) if (j - i) % 12 == d else (b, a)
    return f"Start at {AD[bas]}, count {SAYI[d]} signs around the zodiac wheel and you land on {AD[son]}.", bas, son, d


def roller(a, b):
    na, nb = TB.TEMEL[a][1], TB.TEMEL[b][1]
    r = {}
    for k, n in ((a, na), (b, nb)):
        r[n.lower() + "_sign"] = AD[k]
    return r


def doldur(s, a, b, **ek):
    alan = dict(a=AD[a], b=AD[b], sayim=sayim(a, b)[0], mesafe_n=SAYI.get(TB.mesafe(a, b)[0], "zero"), **roller(a, b))
    alan.update(ek)
    out = s.format(**alan)
    if "{" in out or "}" in out:
        raise ValueError(f"cozulmemis sablon: {out[:60]}")
    return out


def sezon_cumle(ay_no):
    """Ayin burc gecisi: o ay baslayan sezon ve onceki burc (tarih yila gore 1 gun kayabilir)."""
    bas = [k for k, (m, d) in TB.SEZON_BAS.items() if m == ay_no][0]
    onceki = TB.SIRA[(TB.SIRA.index(bas) - 1) % 12]
    gun = TB.SEZON_BAS[bas][1]
    ay = T1.AYLAR[ay_no - 1]
    return f"Around {ay} {gun}, the sun moves from {AD[onceki]} into {AD[bas]}.", (onceki, bas)


# ---------------------------------------------------------------- G1
BOLUMLER = ["Classic moments I", "Classic moments II", "The {A} chapter", "The {B} chapter", "You two", "Under the sky",
            "Through the year", "Long distance", "Milestones", "Just for fun", "Tough days", "Love and us"]
TAM_BOLUM = {"You two", "Milestones", "Love and us"}


def g1_mektuplar(cift):
    a, b = cift.split("_")
    if a == b:
        raise TB.MetinEksik("ayni burc cifti ('two of a kind') pilotta yazilmadi")
    out = []

    def ekle(bolum, et, govde, icine, soru, kaynak, bas="OPEN WHEN"):
        if kaynak == "yeni" and bas == "OPEN WHEN":
            govde = MEK.ekle(et, govde)
        out.append(Mektup(len(out) + 1, bolum, bas, et, govde, bolum in TAM_BOLUM, icine, list(soru), kaynak))

    for bolum, liste in (("Classic moments I", ZG1.KLASIK[:12]), ("Classic moments II", ZG1.KLASIK[12:24])):
        for et in liste:
            ekle(bolum, et, DD.duzelt(ZM.KLASIK[et]), T1.ICINE[et], T1.SORU[et], "mevcut")
    for j, k in enumerate((a, b)):
        s = TB.burc(k)
        bolum = f"The {AD[k]} chapter"
        et = f"it's {AD[k]} season"
        d = Z.BURC[k]
        # K5: iki sezon mektubu ayni sablonu paylasmasin; ikinci burc 'mevsim2' (onayli MEVSIM'in esdeger cesitlemesi)
        sablon, kay = (ZM.MEVSIM, "mevcut") if j == 0 else (s["mevsim2"], "mevcut (cesitleme)")
        ekle(bolum, et, sablon.format(ad=d["ad"], ozellik=d["ozellik"], sever=d["sever"][0]), s["icine"][et], s["soru"][et], kay)
        for et in s["etiket_eski"]:
            g_ = DD.duzelt(ZM.BURC[k][et])
            kay_ = "mevcut"
            for eski, yeni in s.get("hitap_duzelt", {}).get(et, []):    # v6 hitap yonu (inceleme bulgusu 3)
                if eski not in g_:
                    raise ValueError(f"hitap duzeltmesi uygulanamadi: {et}")
                g_, kay_ = g_.replace(eski, yeni), "mevcut (hitap duzeltildi)"
            ekle(bolum, et, g_, s["icine"][et], s["soru"][et], kay_)
        for et, g in s["mektup_yeni"].items():
            ekle(bolum, et, g, s["icine"][et], s["soru"][et], "yeni")
    el, ni, (d, me), pr = TB.element(a, b), TB.nitelik(a, b), TB.mesafe(a, b), TB.cift(cift)
    for kay in (el, ni, me):
        for et, g in kay["mektup"].items():
            ekle("You two", doldur(et, a, b), doldur(g, a, b), kay["icine"][et], kay["soru"][et], "yeni")
    ekle("You two", pr["etiket"], pr["mektup"], pr["icine"], pr["soru"], "yeni")
    for et, g in ZM.ASTRO.items():
        metin = DD.duzelt(ZM.ASTRO_AYNI.get(et, g) if a == b else g)
        kay_ = "mevcut"
        if "the stars are on your side today, and so am I" in metin:        # K6 kehanet kalibi (inceleme bulgusu 12)
            metin, kay_ = metin.replace("the stars are on your side today, and so am I",
                                        "I'm on your side today, and so is every lucky star I can think of"), "mevcut (K6 duzeltildi)"
        ekle("Under the sky", et, metin.format(a=AD[a], b=AD[b]), T1.ICINE[et], T1.SORU[et], kay_)
    for et, g in T1.GOKYUZU_YENI.items():
        ekle("Under the sky", et, g, T1.ICINE[et], T1.SORU[et], "yeni")
    for i, ay in enumerate(T1.AYLAR, 1):
        cumle, (p, s_) = sezon_cumle(i)
        ekler = []
        for k in (a, b):
            m0, _ = TB.SEZON_BAS[k]
            m1 = TB.SEZON_BAS[TB.SIRA[(TB.SIRA.index(k) + 1) % 12]][0]
            if i == m0:
                ekler.append(TB.burc(k)["sezon_ek"])
            elif i == m1:
                ekler.append(TB.burc(k)["sezon_son"])
        govde = MEK.ekle(ay, T1.AY_MEKTUP[ay].replace("{sezon} ", ""))      # DI-66: gecis cumlesi akistan cikar
        if ekler:
            govde += " " + " ".join(ekler)
        govde += f" Sky note: around {ay} {TB.SEZON_BAS[s_][1]}, the sun moves into {AD[s_]}."
        ekle("Through the year", ay, govde, T1.ICINE[ay], T1.SORU[ay], "yeni", bas="OPEN IN")
    for bolum, d_ in (("Long distance", T1.UZAK), ("Milestones", T1.DONUM), ("Just for fun", T1.EGLENCE),
                      ("Tough days", T1.ZOR), ("Love and us", T1.BIZ)):
        for et, g in d_.items():
            ekle(bolum, et, g, T1.ICINE[et], T1.SORU[et], "yeni")
    return out


def bolum_adlari(cift):
    a, b = cift.split("_")
    return [x.replace("{A}", AD[a]).replace("{B}", AD[b]) for x in BOLUMLER]


def haftalik(cift):
    """52 not: 48 genel + 4 burc (her burctan 2). Burc notlari 13, 26, 39, 52'den once yerlestirilir (her ceyrekte 1)."""
    a, b = cift.split("_")
    burc_not = [TB.burc(a)["hafta"][0], TB.burc(b)["hafta"][0], TB.burc(a)["hafta"][1], TB.burc(b)["hafta"][1]]
    genel = list(T1.HAFTA)
    out = []
    for q in range(4):
        out += genel[q * 12:(q + 1) * 12]
        out.append(burc_not[q])
    return out


def ozel_gun(cift, mektuplar):
    a, b = cift.split("_")
    no = {m.etiket: m.no for m in mektuplar}
    pr = TB.cift(cift)
    yer = {"{A}": f"it's {AD[a]} season", "{B}": f"it's {AD[b]} season", "{ESLESME}": pr["etiket"]}
    out = []
    for ad, liste, fikir in T1.OZEL_GUN:
        nos = [no[yer.get(x, x)] for x in liste]
        if len(set(nos)) != 12:
            raise ValueError(f"ozel gun seti {ad}: 12 farkli mektup degil")
        out.append((ad, sorted(nos), fikir))
    return out


def hazine(cift):
    a, b = cift.split("_")
    g, sa, sb = list(T1.HAZINE), TB.burc(a)["hazine"], TB.burc(b)["hazine"]
    # sira: genel ipuclari arasina burc ipuclari; son kart odul (inceleme bulgusu 14)
    ip = [g[0], g[1], sa[0], g[2], sb[0], g[4], g[3], g[5], sa[1], g[6], sb[1], g[7]]   # 6. kart "Halfway there"
    return T1.HAZINE_BASLANGIC, ip


# ---------------------------------------------------------------- G2
def g2_kuponlar(cift):
    a, b = cift.split("_")
    out = []

    def ekle(grup, ust, metin, isaret=(), dosya="ana"):
        out.append(Kupon(len(out) + 1, grup, ust, metin, tuple(isaret), dosya))

    for m in list(ZG2.KLASIK) + T2.KLASIK_YENI:
        ekle("classic", "LOVE COUPON", DD.duzelt(m), (a, b))
    for k in (a, b):
        for m in TB.burc(k)["kupon"]:
            ekle("sign", f"{AD[k].upper()} COUPON", m, (k,))
    el, ni, (d, me) = TB.element(a, b), TB.nitelik(a, b), TB.mesafe(a, b)
    for kay in (el, ni, me):
        for m in kay["kupon"]:
            ekle("you two", "YOU TWO", doldur(m, a, b), (a, b))
    for ad, liste in T2.OZEL_GUN.items():
        for m in liste:
            ekle("occasion", ad.upper(), m, (a, b))
    for st in T2.STIL:
        for m in T2.LOVE_STYLES[st]:
            ekle("style", st.upper(), m, (a, b), dosya="bonus")
    return out


def date_night(cift):
    a, b = cift.split("_")
    el = TB.element(a, b)
    out = [(x, "classic") for x in T2.DATE_ESKI_TUT] + [(x, "new") for x in T2.DATE_YENI]
    out += [(x, "element") for x in el["randevu"]]
    for k in (a, b):
        out += [(x, k) for x in TB.burc(k)["randevu"]]
    return out


def soru_kartlari(cift):
    a, b = cift.split("_")
    return {d: [q.format(a=AD[a], b=AD[b]) for q in qs] for d, qs in T2.SORU_DESTE.items()}


def kapaklar(cift):
    a, b = cift.split("_")
    return list(T2.KAPAK) + [f"Happy {AD[a]} Season", f"Happy {AD[b]} Season"]


def burc_testi(k):
    return list(T2.TEST_GENEL) + list(TB.burc(k)["test"])


# ---------------------------------------------------------------- sayilar (K2 tek kaynak)
def sayilar(cift):
    m = g1_mektuplar(cift)
    k = g2_kuponlar(cift)
    ready = len(k)
    blank = 36
    ozel = len(T2.OZEL_KART)
    return dict(
        g1_mektup=len(m), g1_bolum=len(BOLUMLER), g1_etiket_esli=len(m), g1_etiket_bos=48,
        g1_etiket=len(m) + 48, g1_hafta=len(haftalik(cift)), g1_ozel_gun=len(T1.OZEL_GUN),
        g1_soru=sum(len(x.soru) for x in m), g1_icine=len(m), g1_kagit=12, g1_bos_mektup=24,
        g1_takip=len(m), g1_hazine=len(hazine(cift)[1]), g1_zaman=len(T1.ZAMAN_CIZELGESI),
        g2_hazir=ready, g2_klasik=sum(x.grup == "classic" for x in k), g2_burc=sum(x.grup == "sign" for x in k),
        g2_ikiniz=sum(x.grup == "you two" for x in k), g2_ozel_gun=sum(x.grup == "occasion" for x in k),
        g2_stil=sum(x.grup == "style" for x in k), g2_bos=blank, g2_ozel_kart=ozel,
        g2_takip=ready + blank + ozel, g2_date=len(date_night(cift)), g2_soru_kart=sum(len(v) for v in soru_kartlari(cift).values()),
        g2_kapak=len(kapaklar(cift)), g2_oyun=4, g2_stil_test=len(T2.STIL_TEST),
    )


# v6 plan sayilari (ONERI v6 bolum 3 / 4): rapor karsilastirmasi icin; uretim bunlari KULLANMAZ (sayilar() veriden gelir).
PLAN = dict(g1_mektup=144, g1_bolum=12, g1_etiket_esli=144, g1_etiket_bos=48, g1_etiket=192, g1_hafta=52, g1_ozel_gun=6,
            g1_soru=432, g1_icine=144, g1_kagit=12, g1_bos_mektup=24, g1_takip=144, g1_hazine=12, g1_zaman=12,
            g2_hazir=170, g2_klasik=30, g2_burc=24, g2_ikiniz=12, g2_ozel_gun=24, g2_stil=80, g2_bos=36, g2_ozel_kart=9,
            g2_takip=215, g2_date=52, g2_soru_kart=48, g2_kapak=12, g2_oyun=4, g2_stil_test=12)
PLAN_SAYFA = dict(g1_ana=120, g1_bonus=76, g2_ana=39, g2_bonus=49)
