#!/usr/bin/env python3
"""YAYINDAKI dijital cift ilanlari, grup grup. Boga-Basak dijitalde (4633975933) denenen degisikligi oteki 77 ilana tasir: 12 yeni gorsel, 6 renkli siparis kutulari,
EN aciklama + 9 ceviri, eski film kalkar. Baslik, etiket, fiyat, adet, dosya, durum degistirilmez.
Serdar 24 Ara 2026 13:11, Soru 157 "1": once 5 ilan (grup 1), kontrol temizse kalan 72. Yazim yalniz plandaki grupta VE yedegi sabitlenmis ilana yapilir.

  --mod girdi   : Drive'dan gorseller + sabitlenen yedekler (Etsy'ye istek yok; kilitten once).
  --mod yedek   : SALT OKUMA. Gruptaki her ilanin tamami + gorsel ve film dosyalari.
  --mod prova   : SALT OKUMA. Yazimin on kosullari ve degisecek alanlar.
  --mod yaz     : --confirm DIJITAL_TOPLU_CANLI (serdar-yayin onayi). Once butun dosyalar ve hedefler dogrulanir, sonra ilanlar SIRAYLA yazilir ve geri okunur; ilk hatada durur.
                  Yarida kalirsa yeniden kosulur: biten ilan atlanir. Kota yetmezse sonraki ilana baslanmaz.
  --mod geri    : --confirm DIJITAL_TOPLU_GERI (serdar-yayin onayi). Yazilmis (ya da yarim) ilanlar yedege doner; --cift ile tek ilan.
  --mod kontrol : SALT OKUMA. Canli hal hedefle karsilastirilir (--hedef yeni | eski).
Yazan kod dijital_cift_ilan.py'dedir (ayni kapilar); bu betik ilan basina plani kurar. Ceviriler sabitlenen yedekteki ceviriden parca degistirilerek kurulur
(dijital_cift_ceviri.py) ve incelenen metnin ozetiyle (ceviri_sha256) karsilastirilir. Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import json
import os
import subprocess
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dijital_cift_ceviri as C  # noqa: E402
import dijital_cift_ilan as M  # noqa: E402
import ilan_kapisi as K  # noqa: E402
import toplu_okuma as TO  # noqa: E402

E, dur, kaydet, oku_json, sha = M.E, M.dur, M.kaydet, M.oku_json, M.sha
TOPLU = json.loads(Path(__file__).with_name("dijital_cift_toplu.json").read_text(encoding="utf-8"))
ILANLAR = {c: lid for lid, c in (s.split(",") for s in Path(__file__).resolve().parents[2].joinpath("data", "pod", "dijital78_ids.csv").read_text(encoding="utf-8").split()[1:])}
ONAY = {"yaz": "DIJITAL_TOPLU_CANLI", "geri": "DIJITAL_TOPLU_GERI"}
DISARDA = "TAURUS_VIRGO"          # kendi araciyla yazildi


def burclar(cift):
    a, b = cift.split("_")
    return a.capitalize(), b.capitalize()


def plan_kur(cift):
    """Cift -> dijital_cift_ilan'in bekledigi plan (metin ozetleri ve ceviriler yedek okununca: hazirla)."""
    p = TOPLU["ilanlar"].get(cift)
    if not p or cift == DISARDA or cift not in ILANLAR:
        dur(f"taninmayan cift {cift!r}")
    a, b = burclar(cift)
    kutu = [f"Name Under {a} (Left)", f"Name Under {a} (Right)"] if a == b else [f"Name Under {a}", f"Name Under {b}"]
    isim = [dict(question_type="text_input", question_text=k, required=True, max_allowed_characters=11, instructions=TOPLU["isim_yonerge"].format(x)) for k, x in zip(kutu, (a, b))]
    return dict(ilan=ILANLAR[cift], cift=cift, yedek_kosu=p.get("yedek_kosu", ""), yedek_sha256=p.get("yedek_sha256", ""), ceviri_sha256=p.get("ceviri_sha256", ""),
                aciklama=p["aciklama"], sorular=[*TOPLU["liste_kutulari"], *isim, TOPLU["mesaj_kutusu"]],
                gorseller=[dict(dosya=g["dosya"], sha256=s, alt=(TOPLU["ornek_kapak"]["alt"] if g["dosya"] == "01_KAPAK_DIJITAL.jpg" and cift in TOPLU["ornek_kapak"]["cift"] else g.get("alt_ayni") if a == b and g.get("alt_ayni") else g["alt"]).format(a=a, b=b))
                           for g, s in zip(TOPLU["gorseller"], p["gorsel_sha"], strict=True)],
                **({"ceviri_surum": p["ceviri_surum"]} if p.get("ceviri_surum") else {}),
                **({"yalniz_ceviri": True} if p.get("yalniz_ceviri") else {}))      # daha once yenilenmis ilan: yedek = yenilenmis hal, yalniz 9 ceviri degisir


def grup(ad, cift=""):
    c = (TOPLU["gruplar"].get(ad) or dur(f"planda {ad!r} grubu yok"))["ciftler"]
    if len(set(c)) != len(c):
        dur("grupta ayni ilan iki kez")
    P = [plan_kur(x) for x in c if cift in ("", x)]
    return P or dur(f"{cift} bu grupta degil")


def sec(P):
    """Yazan modulu bu ilana baglar: izin listesi yalniz bu numarayi yazar."""
    M.PLAN = dict(ilanlar={P["ilan"]: P})


def imza(P):
    return sha(json.dumps(P, ensure_ascii=False, sort_keys=True).encode())


def metin_sha(t):
    return sha(json.dumps(t, ensure_ascii=False, sort_keys=True).encode())


def duz_metin(x):
    return M.duz(x["alan"]["description"] if "alan" in x else x["aciklama"])


def ceviri_kur(P, eski):
    """Yedekteki ceviriler -> yazilacak 9 ceviri. "ceviri_surum": 2 yalniz 30 Ara 2026'da eklenen 42 ilanda (dil duzeltmesi + linkler); oncekilerin ozeti degismez."""
    ab = burclar(P["cift"])
    if P.get("yalniz_ceviri"):
        return {d: C.yengec(d, t) for d, t in eski.items()}
    if P.get("ceviri_surum") == 2:
        return {d: C.yeni2(d, t, *ab, P["aciklama"]) for d, t in eski.items()}
    return {d: C.yeni(d, t, *ab) for d, t in eski.items()}


def hazirla(P, a):
    """Yedek + iki hedef; eksik ya da bozuk dosyada DUR. Etsy'ye istek yok."""
    sec(P)
    y = Path(a.yedek, P["ilan"])
    Y = M.yedek_oku(P["ilan"], y)                          # yedek planda sabit: metin ozetleri ve ceviriler ondan kurulur
    if set(Y["ceviri"]) != set(M.DILLER):
        dur(f"{P['cift']}: yedekte ceviri eksik {sorted(set(M.DILLER) - set(Y['ceviri']))}")
    P["eski_metin_sha256"] = {d: sha(t.encode()) for d, t in M.metinler(Y).items()}
    P["ceviri"] = ceviri_kur(P, {d: Y["ceviri"][d]["description"] for d in M.DILLER})
    if metin_sha(P["ceviri"]) != P["ceviri_sha256"]:
        dur(f"{P['cift']}: kurulan ceviriler incelenen ceviriler degil ({metin_sha(P['ceviri'])})")
    yeni, eski = M.hedef_yeni(Y, P["ilan"], Path(a.medya, P["cift"]), y), M.hedef_eski(Y, y)
    if P.get("yalniz_ceviri"):
        if Y["film"] or duz_metin(Y) != duz_metin(P) or Y["soru"] != yeni["soru"] or [g["alt"] for g in Y["gorsel"]] != [g["alt"] for g in yeni["galeri"]]:
            dur(f"{P['cift']}: yedek yenilenmis hal degil; yalniz ceviri yazilamaz")
        eski = dict(yeni, ad="eski", metin=eski["metin"])      # geri donuste de galeriye dokunulmaz (yayindaki gorseller zaten bu dosyalar)
    return Y, yeni, eski


# ---------------------------------------------------------------- girdi (Drive)
def ac(parca, medya, izin, fazla=False):
    """Parcalari birlestirir, yalniz izinli adlari acar. fazla: poster paketi (icinde bu ise gerekmeyen dosyalar da var, atlanir)."""
    p = sorted(Path(parca).glob("PAKET.parca*"))
    if not p or [x.name for x in p] != [f"PAKET.parca{i:03d}" for i in range(len(p))]:
        dur(f"gorsel paketi eksik: {len(p)} parca")
    tar = Path(parca, "PAKET.tar")
    with tar.open("wb") as f:
        for x in p:
            f.write(x.read_bytes())
            x.unlink()
    with tarfile.open(tar) as t:
        for m in t:
            if not m.isfile() or m.name not in izin:
                if fazla:
                    continue
                dur(f"pakette beklenmeyen dosya {m.name!r}")
            h = Path(medya, m.name)
            h.parent.mkdir(parents=True, exist_ok=True)
            h.write_bytes(t.extractfile(m).read())
    tar.unlink()


def kopya(a, b):
    subprocess.run(["rclone", "copy", a, str(b), "-q"], check=True)


def girdi(P, a):
    if any(not p["yedek_kosu"] or not p["yedek_sha256"] for p in P):
        dur("planda yedegi sabitlenmemis ilan var: " + ", ".join(p["cift"] for p in P if not p["yedek_sha256"]))
    ad = lambda poster: {f"{p['cift']}/{g['dosya']}" for p in P for g in TOPLU["gorseller"] if bool(g.get("poster")) == poster}     # noqa: E731
    kopya(f"{a.uzak}/GORSEL_{a.grup}", "_paket")
    ac("_paket", a.medya, ad(False), fazla=bool(a.cift))
    if TOPLU["gruplar"][a.grup].get("kapak_paketi"):       # 1 Ocak 2027 kapagi: eski paketteki 01'in yerine gecer (eksikse ozet tutmaz, DUR)
        kopya(f"{a.uzak}/{TOPLU['gruplar'][a.grup]['kapak_paketi']}", "_paket_kapak")
        ac("_paket_kapak", a.medya, {x for x in ad(False) if x.endswith("/01_KAPAK_DIJITAL.jpg")}, fazla=True)
    kopya(f"{a.uzak_poster}/GORSEL_{TOPLU['gruplar'][a.grup]['poster_paketi']}", "_paket_poster")      # 09-14: poster setindeki ayni dosyalar
    ac("_paket_poster", a.medya, ad(True), fazla=True)
    for p in P:
        kopya(f"{a.uzak}/{p['yedek_kosu']}/{p['ilan']}/YEDEK", Path(a.yedek, p["ilan"]))
        hazirla(p, a)                                      # eksik / bozuk dosya kilitten ONCE yakalanir
    print(f"girdi: {len(P)} ilan tamam")
    return 0


# ---------------------------------------------------------------- yazim, okuma
def galeri_bizim(P, h, d):
    """yalniz_ceviri: yayindaki gorselleri taniyan durum kaydi yoksa galeri_yaz 12 gorseli yeniden yuklerdi; o halde ILK yazimdan once DUR."""
    if P.get("yalniz_ceviri") and [(d.get("bizim") or {}).get(str(g["id"])) for g in h[0]["gorsel"]] != [g["sha"] for g in h[1]["galeri"]]:
        dur(f"{P['cift']}: durum kaydi yayindaki gorselleri tanimiyor; yalniz ceviri yazilamaz")


def kapak_tani(P, Y, d, a, geri):
    """1 Ocak 2027 kapagi zaten canlida: magaza-kapak kaydindaki numara + dosya ozeti tanitilir, 1. gorsel YENIDEN YUKLENMEZ (numarasi degisseydi o aracin kontrolu ve geri donusu
    bu ilanda bozulurdu). Kayit, yedekteki kapak ve plandaki dosya uyusmazsa DUR. Geri donuste yedekteki gorseller yedek sayilir: kapak yine yerinde kalir."""
    if not TOPLU["gruplar"][a.grup].get("kapak_paketi"):
        return
    no = str(Y["gorsel"][0]["id"])
    if geri:
        (d.get("bizim") or {}).pop(no, None)
        return
    k, g = (oku_json(a.kapak_kayit).get("ilan") or {}).get(P["ilan"]) or {}, P["gorseller"][0]
    y = k.get("yeni") or {}
    if k.get("suren") or (str(y.get("no")), y.get("sha256")) != (no, g["sha256"]) or M.duz(Y["gorsel"][0]["alt"]) != g["alt"]:
        dur(f"{P['cift']}: yedekteki kapak, magaza-kapak kaydi ve plandaki 1 Ocak kapagi ayni degil; hicbir sey yazilmadi")
    d.setdefault("bizim", {})[no] = g["sha256"]


def yaz(api, shop, isler, a, geri):
    rapor, rc = [], 0
    uzak = lambda P: f"{a.durum_uzak}/{P['ilan']}.json" if a.durum_uzak else None     # noqa: E731
    for P, (Y, _, _) in isler:                             # kapak kaydi tutmayan ilan varsa ILK yazimdan once DUR
        kapak_tani(P, Y, {}, a, geri)
    for P, (Y, yeni, eski) in isler:
        sec(P)
        api.lid = P["ilan"]
        durum, out, ad = Path(a.durum, P["ilan"] + ".json"), Path(a.out, P["ilan"]), f"{P['cift']} {P['ilan']}"
        d = oku_json(durum)
        if geri and not d.get("basladi"):
            k = M.farklar(M.canli_oku(api, shop), Y, eski, d)      # durum kaydi yoksa canli hale bakilir: kayip kayit "tamam" sayilmaz
            rapor.append([ad, f"DURUM KAYDI YOK, ILAN ESKI HALDE DEGIL {k}" if k else "HIC YAZILMAMIS"])
            rc = 1 if k else rc
            continue
        if not geri and d.get("bitti") == imza(P):
            rapor.append([ad, "ZATEN TAMAM"])
            continue
        galeri_bizim(P, (Y, yeni), d)
        kapak_tani(P, Y, d, a, geri)
        if api.remaining is None:
            api.get(f"/listings/{P['ilan']}")             # kalan kota basligi
        if int(api.remaining or 0) < M.ISTEK + E.KOTA_SINIRI:
            rapor.append([ad, f"KOTA YETMEDI ({api.remaining})"])
            rc = 1
            break
        d.pop("bitti", None)
        d["basladi"] = imza(P)
        M.durum_kaydet(d, durum, uzak(P), sart=True)
        try:
            r = M.uygula(api, shop, Y, eski if geri else yeni, durum, out, uzak(P))
        except BaseException as e:
            rapor.append([ad, f"DURDU: {str(e)[:200]}"])
            kaydet(Path(a.out, "RAPOR.json"), rapor)
            raise
        d = oku_json(durum)
        if not r:
            d.update({} if geri else {"bitti": imza(P)})
            if geri:
                d.pop("basladi", None)
        M.durum_kaydet(d, durum, uzak(P))
        rapor.append([ad, "FAIL" if r else "PASS"])
        kaydet(Path(a.out, "RAPOR.json"), rapor)
        if r:
            rc = 1
            break
    kaydet(Path(a.out, "RAPOR.json"), rapor)
    tamam = len([x for x in rapor if x[1] in ("PASS", "ZATEN TAMAM", "HIC YAZILMAMIS")])
    for x in rapor:
        E.log(f"  {x[0]}: {x[1]}")
    E.log(f"TOPLU {'geri' if geri else 'yaz'}: {tamam}/{len(isler)} tamam | kota {api.remaining}")
    return rc


def iki_yol(is_, hazir, api):
    """is_(okuyucu) -> 0 | 1. Toplu okumayla FAIL ya da DUR olursa her parca kendi ucundan bir kez daha okunur; son soz onun. Kota yetersizligi okumayla ilgisizdir, yeniden okunmaz."""
    if hazir:
        try:
            if not is_(hazir):
                return 0
        except (SystemExit, Exception) as e:
            if M.okuma_disi(e):
                raise
            E.log(f"  toplu okuma: {str(e)[:160]}; tekil okunuyor")
    return is_(api)


def oku(api, shop, isler, a):
    """yedek / prova / kontrol: yalniz GET. Grup toplu okunur (toplu_okuma; bkz. iki_yol). Bir ilandaki sorun digerlerinin okunmasini durdurmaz; sonuc toplanir."""
    ozet, rc = {}, 0
    try:                                                   # yedekte film (geri onu yukler), ayri okumada film ve kutular kendi ucundan
        hz = TO.toplu(api, [P["ilan"] for P, _ in isler], haric=dict(yedek=("videos",), kontrol=("videos", "personalization")).get(a.mod, ()))
    except SystemExit as e:
        if M.okuma_disi(e):
            raise
        E.log(f"  {e}; butun ilanlar tekil okunuyor")
        hz = {}
    for P, h in isler:
        sec(P)
        api.lid = P["ilan"]
        out, durum = Path(a.out, P["ilan"]), oku_json(Path(a.durum, P["ilan"] + ".json"))
        try:
            if h:
                kapak_tani(P, h[0], durum, a, a.mod == "kontrol" and a.hedef == "eski")
            if a.mod == "yedek":
                r = iki_yol(lambda y: M.yedek(y, shop, out) or int(set(oku_json(out / "OZET.json")["ceviri"]) != set(M.DILLER)), hz.get(P["ilan"]), api)
                x = oku_json(out / "OZET.json")
            elif a.mod == "prova":
                galeri_bizim(P, h, durum)
                r = iki_yol(lambda y: M.prova(y, shop, h[0], h[1], durum, out), hz.get(P["ilan"]), api)
                x = oku_json(out / "PROVA.json")
            else:
                r = iki_yol(lambda y: M.kontrol(y, shop, h[0], h[2] if a.hedef == "eski" else h[1], durum, out), hz.get(P["ilan"]), api)
                x = dict(kotu=oku_json(out / "KONTROL.json")["kotu"])
        except SystemExit as e:
            if not str(e).startswith("DUR"):              # Etsy / token hatasi: devam edilmez
                raise
            r, x = 1, dict(dur=str(e))
        ozet[P["ilan"]] = dict(cift=P["cift"], sonuc="FAIL" if r else "PASS", **x)
        rc |= r
    kaydet(Path(a.out, "TOPLU.json"), dict(mod=a.mod, ilanlar=ozet, kota=api.remaining))
    E.log(f"TOPLU {a.mod}: {len(ozet)} ilan, {'FAIL' if rc else 'PASS'} | kota {api.remaining}")
    return rc


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mod", required=True, choices=("girdi", "yedek", "prova", "kontrol", "yaz", "geri"))
    ap.add_argument("--grup", required=True)
    ap.add_argument("--cift", default="")
    ap.add_argument("--hedef", choices=("yeni", "eski"), default="yeni")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", default="_medya")
    ap.add_argument("--yedek", default="_yedek")
    ap.add_argument("--durum", default="_work/DURUM")
    ap.add_argument("--durum-uzak", default="")
    ap.add_argument("--kapak-kayit", default="_work/KAYIT.json", help="magaza-kapak aracinin kaydi (kapak_paketi olan gruplar)")
    ap.add_argument("--uzak", default="")
    ap.add_argument("--uzak-poster", default="")
    ap.add_argument("--out", default="_out")
    a = ap.parse_args(argv)
    if a.mod in ONAY and a.confirm != ONAY[a.mod]:
        dur(f"--confirm {ONAY[a.mod]} gerekli")
    P = grup(a.grup, a.cift)
    if a.mod == "girdi":
        return girdi(P, a)
    isler = [(p, None if a.mod == "yedek" else hazirla(p, a)) for p in P]      # butun dosyalar ve hedefler ILK istekten once
    if a.mod in ("prova", "yaz"):
        K.toplu_kapi(isler)                                # Serdar 25 Ara 2026 "Evet, bağla": celiskili ilan yazilmaz
    shop = os.environ["ETSY_SHOP_ID"]
    store = E.TokenStore(os.environ["TOKEN_FILE"], os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", ""))
    if store.needs_refresh():
        store.refresh()
    api = M.Istemci(store)
    return yaz(api, shop, isler, a, a.mod == "geri") if a.mod in ONAY else oku(api, shop, isler, a)


if __name__ == "__main__":
    sys.exit(main())
