#!/usr/bin/env python3
"""Kendi paylasim sistemi: ana yurutucu (plan 4.1-4.7).

Modlar:
  yayin  [--kuru]                      zamani gelmis + ONAY'li + DURUM'u bos satirlari paylasir (kuru: hicbir sey yazmaz)
  onayla --satirlar 3,4 --onay SERDAR_YYYYMMDD --asama hazirla|yaz [--plan F] [--kuru]
                                       Serdar onayindan sonra Merkez kosar. hazirla: dogrula, medya indir, IG/Threads
                                       medyasini --medya-kok altina koy, plan yaz. yaz: (medya push'undan sonra) ONAY + ONAY_OZET
  kontrol                              acik platformlarin kimligini salt okuma ile dogrular (yazim yok); YouTube izin ekraninin
                                       "In production" oldugu (Testing'de refresh token 7 gunde biter: token 7 gunden eski ve
                                       calisiyorsa PASS), icerik kapilari ve video onayi durumu
  yt_tani --satirlar 9                  TANI (17 Ara): YouTube videos.insert baslangic istegi alan alan (PUT yok, video olusmaz, takvime yazim yok)
  ilk_yorum --satirlar 4 [--kuru]     TEK SEFERLIK (Serdar 17 Ara, KARARLAR_20261217_26): yayinlanmis (DURUM TAMAM) FB satirinin
                                       Etsy linkini gonderinin ilk yorumu olarak yazar; yalniz notunda "UYARI ilk yorum" ve izin hatasi
                                       ("HTTP 403" ya da "(#200)") olup
                                       "ILK_YORUM_TAMAM" olmayan satir. Basarida nota ILK_YORUM_TAMAM <yorum no> eklenir (tekrar yok).
  temizle --medya-kok M [--kuru]       yayinlanmis (tum satirlari TAMAM/HATA/KACTI) onay medyasini astrolove-media yayin/'dan siler
                                       (Pages butcesi; kayit Drive YAYIN_MEDYA.json)
Anahtarlar: SOSYAL_YAYIN_ACIK=true ve YAYIN_IG / YAYIN_FB / YAYIN_THREADS / YAYIN_YT = true (yoksa o platform KAPALI).
Hata ya da KACTI: Drive <SOSYAL_UYARI_KLASOR>/SOSYAL_HATA_<YYYYMMDD>.md (token yok). Cikis 1 = en az bir HATA/KACTI."""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import Hata, Http, drive_indir, drive_oku, drive_yaz, log, rclone, temizle, RCLONE_REMOTE  # noqa: E402
import icerik  # noqa: E402
import kimlik  # noqa: E402
import medya as M  # noqa: E402
import secim  # noqa: E402
import takvim as T  # noqa: E402
from kanal import facebook, instagram, threads, youtube  # noqa: E402

MODUL = {"instagram": instagram, "facebook": facebook, "threads": threads, "youtube": youtube}
ANAHTAR = {"instagram": "YAYIN_IG", "facebook": "YAYIN_FB", "threads": "YAYIN_THREADS", "youtube": "YAYIN_YT"}
UYARI_KLASOR = os.environ.get("SOSYAL_UYARI_KLASOR", "OFIS")
MEDYA_KAYIT = os.environ.get("SOSYAL_MEDYA_KAYIT", "ASTROLOVE/SOSYAL/YAYIN_MEDYA.json")
SAHIPSIZ_RX = re.compile(r"^yayin/[0-9a-f]{32}\.(?:jpg|jpeg|mp4)$")
YT_TESTING_GUN = 7   # Google: Testing durumundaki dis kullanici izin ekraninda refresh token 7 gunde biter (resmi OAuth belgesi)


class KapakSeti:
    """K7 icin onayli kapak seti (Drive kapak_klasor) kosu basina BIR KEZ indirilir: {CIFT: yerel yol}."""

    def __init__(self, dizin):
        self.dizin, self._d = Path(dizin), None

    def al(self):
        if self._d is None:
            import video_kaynak
            kl = (video_kaynak.ayar().get("kapak_klasor") or "").rstrip("/")
            self._d = {}
            if kl:
                self.dizin.mkdir(parents=True, exist_ok=True)
                try:
                    rclone("copy", f"{RCLONE_REMOTE}:{kl}", str(self.dizin), "--include", "*.jpg", "--max-depth", "1")
                except Hata as e:
                    log(f"K7 kapak seti indirilemedi: {e}")
                for f in sorted(self.dizin.glob("*.jpg")):
                    c = video_kaynak.kapak_cifti(f"{kl}/{f.name}")
                    if c:
                        self._d["_".join(c).upper()] = f
        return self._d


class LinkDurum:
    """K5 icin LINK_DURUM.json (sosyal-link-kontrol yazar) bir kez, gerektiginde okunur."""

    def __init__(self):
        self._d, self._okundu = None, False

    def al(self):
        if not self._okundu:
            self._okundu = True
            try:
                self._d = json.loads(drive_oku(icerik.ayar().get("link_durum_yolu") or "-"))
            except (Hata, ValueError):
                self._d = None
        return self._d


def set78_hatasi(s):
    """78 plan satiri (not "PLAN78 <CIFT> <k|v>") onayli metin setiyle bayt bayt ayni degilse hata metni; degilse ''.
    plan78.satir_kapi78 = plan78.kapi78_set ile ayni karsilastirma. 78 plan satiri olmayan, poster78 linksiz satir (eski test) etkilenmez; poster78 linkli her satir notlu olmali (D1)."""
    import plan78
    try:
        h = plan78.satir_kapi78(s)
    except Exception as e:   # set/ayar okunamazsa fail closed: satir reddedilir
        return f"K8 onayli set kontrolu yapilamadi ({type(e).__name__} {temizle(e)})"
    return ("K8 onayli setten farkli: " + "; ".join(h)) if h else ""


def acik_platformlar():
    if os.environ.get("SOSYAL_YAYIN_ACIK") != "true":
        return set()
    return {p for p, a in ANAHTAR.items() if os.environ.get(a) == "true"}


def ts(simdi):
    return simdi.strftime("%Y-%m-%dT%H:%M%z")


def uyari_yaz(satirlar, simdi):
    if not satirlar:
        return
    yol = f"{UYARI_KLASOR}/SOSYAL_HATA_{simdi.strftime('%Y%m%d')}.md"
    try:
        eski = drive_oku(yol)
    except Hata:
        eski = f"# SOSYAL_HATA {simdi.strftime('%Y-%m-%d')} (sosyal-yayin; token yok)\n"
    drive_yaz(yol, eski + "".join(f"- {ts(simdi)} {temizle(s)}\n" for s in satirlar))


def _bekliyor_eski(s, simdi):
    """BEKLIYOR 1 saatten eskiyse ve daha once uyarilmadiysa True (yarim kalmis kosu; tek uyari, isaret `not` hucresinde)."""
    p = (s.get("DURUM") or "").split()
    if not p or p[0] != "BEKLIYOR" or len(p) < 2:
        return False
    try:
        t = datetime.strptime(p[1], "%Y-%m-%dT%H:%M%z")
    except ValueError:
        return False
    return simdi - t >= timedelta(hours=1) and "UYARILDI" not in (s.get("not") or "")


GIZLI = {"youtube": "private", "facebook": "taslak"}


def yayin(http, tk, simdi, kuru, uyku=None, gizli_test=""):
    acik = acik_platformlar()
    satirlar = tk.oku()
    if gizli_test:
        # Gizli test (Merkez 25 Kas): yalniz bu satir; yalniz YouTube private / Facebook taslak. Ana anahtar ACILMAZ;
        # bu kosuda yalniz satirin platformu acik sayilir. Onay kapisi (ONAY + ONAY_OZET) aynen gecerli.
        sec = [s for s in satirlar if (s.get("satir_no") or "").strip() == gizli_test]
        if len(sec) != 1:
            raise Hata(f"gizli test: satir {gizli_test} takvimde tek degil ({len(sec)})")
        s0 = sec[0]
        p0 = (s0.get("platform") or "").strip()
        if GIZLI.get(p0) != (s0.get("gorunurluk") or "").strip():
            raise Hata(f"gizli test: yalniz youtube+private ya da facebook+taslak satiri (satir {gizli_test}: {p0}/{s0.get('gorunurluk')})")
        satirlar, acik = sec, {p0}
        log(f"GIZLI TEST satir {gizli_test} {p0}/{GIZLI[p0]}")
    uyari, ozet_say = [], {}
    kimlikler = {}
    ld = LinkDurum()
    with tempfile.TemporaryDirectory() as td:
        for s in satirlar:
            etiket = f"satir {s.get('satir_no')} {s.get('platform')}/{s.get('tur')}"
            kod, neden = secim.karar(s, simdi, acik if not kuru else set(MODUL))
            if kod == "ATLA" and _bekliyor_eski(s, simdi):
                uyari.append(f"{etiket}: BEKLIYOR 1 saatten eski (kosu yarim kalmis olabilir; platformda elle bakin, satiri elle duzeltin)")
                if not kuru:
                    try:
                        tk.tazele(s)
                        tk.yaz(s, **{"not": ((s.get("not") or "") + " UYARILDI").strip()})
                    except Exception as e:
                        uyari.append(f"DUR {etiket}: {temizle(e)}")
                        break
            if kod == "YAYINLA":
                try:
                    md = M.indir(s, Path(td) / s["satir_no"], http)
                    kod, neden = secim.karar(s, simdi, acik if not kuru else set(MODUL), [m["md5"] for m in md])
                    if kod == "YAYINLA":
                        M.genel_dogrula(http, md)
                except Hata as e:
                    kod, neden = "MEDYA", str(e)
            if kod == "YAYINLA":   # K8: 78 plan satiri yayin aninda da onayli setle bayt bayt (onaydan sonra set/satir degistiyse yayin yok)
                sh = set78_hatasi(s)
                if sh:
                    kod, neden = "GECERSIZ", sh
            if kod == "YAYINLA":
                lh = icerik.link_durum_kapisi(s, ld.al(), simdi)   # K5: ilan aktif mi (DURUM yazilmaz; sonraki kosu yeniden dener)
                if lh:
                    kod, neden = "LINK", lh
            ozet_say[kod] = ozet_say.get(kod, 0) + 1
            if gizli_test and kod not in ("YAYINLA",):
                uyari.append(f"GIZLI TEST {etiket}: yayinlanmadi ({kod} {neden})")
                log(f"GIZLI TEST {etiket}: yayinlanmadi ({kod} {neden})")
                if kod != "KACTI":
                    continue
            if kod in ("BEKLE", "ATLA", "ONAYSIZ", "KAPALI"):
                continue
            if kod in ("GECERSIZ", "OZET_FARKLI", "MEDYA", "LINK"):
                log(f"{etiket}: {kod} {neden}")
                uyari.append(f"{etiket}: {kod} {neden}")
                continue
            if kod == "KACTI":
                log(f"{etiket}: KACTI")
                uyari.append(f"{etiket}: KACTI ({neden})")
                if not kuru:
                    try:
                        tk.tazele(s)
                        tk.yaz(s, DURUM=f"KACTI {ts(simdi)}")
                    except Exception as e:
                        uyari.append(f"DUR {etiket}: {temizle(e)}")
                        break
                continue
            # YAYINLA
            if kuru:
                log(f"{etiket}: KURU yayinlanirdi ({len(md)} medya)")
                continue
            try:
                taze = tk.tazele(s)  # satir kaymasi: satir_no + ONAY_OZET ayni yerde mi
            except Hata as e:
                uyari.append(f"DUR {etiket}: {e}")
                log(f"DUR {etiket}: {e}")
                break
            if (taze.get("DURUM") or "").strip():
                log(f"{etiket}: ATLA (DURUM baska kosuca yazilmis)")
                continue
            tk.yaz(s, DURUM=f"BEKLIYOR {ts(simdi)}")
            try:
                if s["platform"] not in kimlikler:
                    kimlikler[s["platform"]] = kimlik.oku(s["platform"])
                arg = {} if uyku is None else {"uyku": uyku}
                md_p, kapak_notu = platform_kapak(s, md, Path(td) / s["satir_no"], uyari, etiket)   # FB reel / YT short: lacivert kapak
                no = MODUL[s["platform"]].yayinla(http, kimlikler[s["platform"]], s, md_p, **arg)
            except Hata as e:
                _hata_yaz(tk, s, simdi, ("BELIRSIZ " if e.belirsiz else "") + str(e)[:200], uyari)
                uyari.append(f"{etiket}: HATA {'(belirsiz: platformda elle bak) ' if e.belirsiz else ''}{e}")
                log(f"{etiket}: HATA {e}")
                continue
            except Exception as e:  # beklenmeyen: metin temizlenir, satir HATA kalir (yeniden deneme yok)
                _hata_yaz(tk, s, simdi, f"BELIRSIZ {type(e).__name__}", uyari)
                uyari.append(f"{etiket}: HATA (belirsiz) {type(e).__name__} {temizle(e)}")
                continue
            # YAYINLANDI: bundan sonraki her hata "yayinlandi" diye raporlanir, HATA yazilmaz (yeniden paylasim riski)
            ek = ""
            if isinstance(no, tuple):  # (gonderi no, ek uyari) ornek: Facebook ilk yorum yazilamadi
                no, ek = no
                uyari.append(f"{etiket}: YAYINLANDI no={no}; {ek}")
            try:
                tk.tazele(s)
                notu = " ".join(x for x in ((s.get("not") or "").strip(), f"UYARI {ek}" if ek else "", kapak_notu) if x)
                tk.yaz(s, DURUM=f"TAMAM {ts(simdi)}", sonuc_no=str(no), **({"not": notu[:300]} if (ek or kapak_notu) else {}))
                log(f"{etiket}: TAMAM {no}")
            except Exception as e:
                uyari.append(f"{etiket}: YAYINLANDI no={no} ama takvime TAMAM yazilamadi ({temizle(e)}); satiri elle TAMAM {no} yapin")
                log(f"DUR {etiket}: YAYINLANDI no={no}, TAMAM yazilamadi")
                break
    log("OZET " + " ".join(f"{k}={v}" for k, v in sorted(ozet_say.items())) + f" | acik={','.join(sorted(acik)) or '-'} | kuru={kuru}")
    if not kuru:
        uyari_yaz(uyari, simdi)
    return 1 if uyari else 0


PLATFORM_KAPAK = ("facebook", "youtube")   # Serdar 17 Ara 2026; Instagram degismez (cover_url genel onayli kapak)


def platform_kapak(s, md, dizin, uyari, etiket):
    """Platforma giden kapak dosyasini ayni ciftin lacivert 9:16 kapagiyla degistirir (yalniz yerel dosya; kaynak, md5, takvim,
    ONAY_OZET ve kapilar degismez). Donus (medya listesi, not): not "kapak: lacivert" / "kapak: onayli (yedek)" / "" (kapaksiz ya
    da baska platform). Lacivert dosya yalniz Merkez onayli sha256 manifestiyle (config platform_kapak_manifest) bayt bayt
    ayniysa gider. Manifest / ayar yoksa sessizce onayli kapak (uyari yok). Manifest varken indirilemeyen, olcusu ya da sha'si
    tutmayan dosyada onayli kapak + uyari. Hicbir hata yayini durdurmaz."""
    try:
        if s.get("platform") not in PLATFORM_KAPAK:
            return md, ""
        kp = M.kapak(md)
        if not kp:
            return md, ""
        import video_kaynak
        yol = video_kaynak.platform_kapak_yol(kp["kaynak"])
        beklenen = video_kaynak.platform_kapak_sha(yol) if yol else None
        if not yol or not beklenen:
            return md, "kapak: onayli (yedek)"
        hedef = Path(dizin) / "platform_kapak.jpg"
        drive_indir(yol, hedef, timeout=120)
        olcu = M.jpeg_boyut(hedef)
        if olcu != M.KAPAK_BOYUT:
            raise Hata(f"lacivert kapak {M.KAPAK_BOYUT[0]}x{M.KAPAK_BOYUT[1]} JPEG degil ({olcu})")
        sha = hashlib.sha256(hedef.read_bytes()).hexdigest()
        if sha != beklenen:
            raise Hata(f"lacivert kapak sha256 onayli manifestle ayni degil ({sha[:12]} != {beklenen[:12]})")
        log(f"{etiket}: lacivert kapak {yol.rsplit('/', 1)[-1]} sha256 {sha}")
        return [dict(m, yerel=hedef) if m is kp else m for m in md], "kapak: lacivert"
    except Exception as e:
        uyari.append(f"{etiket}: lacivert kapak kullanilamadi ({temizle(e)}); onayli kapak gonderildi")
        log(f"{etiket}: lacivert kapak kullanilamadi ({temizle(e)}); onayli kapak")
        return md, "kapak: onayli (yedek)"


def _hata_yaz(tk, s, simdi, notu, uyari):
    try:
        # not ezilmez: PLAN78 izi (K8 kimligi) korunur, hata notu sona eklenir
        tk.yaz(s, DURUM=f"HATA {ts(simdi)}", **{"not": f"{(s.get('not') or '').strip()} {notu}".strip()[:300]})
    except Exception as e:
        uyari.append(f"satir {s.get('satir_no')}: HATA takvime yazilamadi ({temizle(e)}); DURUM BEKLIYOR kaldi")


def _kayit_oku(var_mi=False):
    """Drive YAYIN_MEDYA.json {genel yol: [satir_no]}. Dosya YOKSA bos; baska her okuma hatasi DUR (gecici hatada kayit ezilmez)."""
    try:
        d = json.loads(drive_oku(MEDYA_KAYIT))
    except Hata as e:
        if re.search(r"(?i)not found|doesn't exist|does not exist", str(e)):
            return ({}, False) if var_mi else {}
        raise Hata(f"YAYIN_MEDYA.json okunamadi; DUR ({e})")
    except ValueError:
        raise Hata("YAYIN_MEDYA.json bozuk; elle bakin")
    if not isinstance(d, dict):
        raise Hata("YAYIN_MEDYA.json bozuk; elle bakin")
    return (d, True) if var_mi else d


def _zaten_islenmis(s, onay):
    """Ayni onayla daha once ONAY'lanmis ve yayin kosusunca paylasilmis / paylasiliyor (DURUM TAMAM ya da BEKLIYOR) satir.
    Hazirla'da TUM kapilardan gecer ve icerik ozeti kayitli ONAY_OZET ile ayniysa atlanir (hata degil, hicbir sey yazilmaz;
    plan "atlanan"); kapi hatasi ya da ozet farki -> ONAYLANMADI. HATA / KACTI satiri eskisi gibi ONAYLANMADI (elle bakilir)."""
    return s.get("ONAY") == onay and (s.get("DURUM") or "").strip().split(" ")[0] in ("TAMAM", "BEKLIYOR")


def _atlandi_log(n, s, onay):
    if (s.get("DURUM") or "").strip().startswith("BEKLIYOR"):
        log(f"satir {n}: UYARI zaten ONAY {onay}, DURUM BEKLIYOR: yarim kosu, elle bak (paylasildigi bilinmiyor); yeniden onaylanmadi")
    else:
        log(f"satir {n}: zaten ONAY {onay} ve paylasilmis (DURUM TAMAM); kapilar ve ozet ayni, atlandi")


def _onay_toplu_yaz(tk, plan, gecen, onay):
    """ONAY + ONAY_OZET toplu yazim (429 olayi 16 Ara: satir basina istek dakikalik yazim kotasini asti).
    - Hucresi zaten AYNI deger olan satir (yarim kalan onceki kosu) yeniden yazilmaz; geri okumada yine dogrulanir.
    - Partiler (takvim.YAZ_PARTI satir) tek values:batchUpdate; her denemeden once sayfa tazeden okunur: satir_no konumu,
      icerik ozeti (plan md5) ve bos DURUM ayni degilse DUR (hicbir parti yazilmaz / kalan partiler yazilmaz).
    - Yazimdan sonra sayfa yeniden okunur; ONAY ve ONAY_OZET hucreleri amaclanan metinle BAYT BAYT ayni olmali, degilse FARK -> 1."""
    isler = []
    for n, s, oz in gecen:
        if s.get("ONAY") == onay and s.get("ONAY_OZET") == oz:
            log(f"satir {n}: zaten ONAY {onay} ozet={oz} (onceki kosu); yeniden yazilmaz")
            continue
        if (s.get("ONAY") or "").strip():
            log(f"satir {n}: onceki ONAY {(s.get('ONAY') or '').strip()} bu onayla degisir")
        isler.append((s, {"ONAY": onay, "ONAY_OZET": oz}))

    def kapi(rows, grup):
        for s, al in grup:
            d = tk.konumda(rows, s)
            n = s["satir_no"].strip()
            if str(d.get("satir_no") or "").strip() != n:
                raise Hata(f"takvim satiri kaydi (Sheet satir {s['_sheet_satir']}: satir_no {n} degil); yazim durdu")
            p = plan["satirlar"][n]
            if secim.ozet(d, p["md5"]) != p["ozet"] or str(d.get("DURUM") or "").strip():
                raise Hata(f"satir {n}: yazimdan hemen once takvimde degisti (icerik ya da DURUM); yazim durdu")

    istek = tk.toplu_yaz(isler, kapi=kapi) if isler else 0
    for s, al in isler:
        log(f"satir {s['satir_no'].strip()}: ONAY {al['ONAY']} ozet={al['ONAY_OZET']}")
    rows = tk.ham("UNFORMATTED_VALUE")
    fark = []
    for n, s, oz in gecen:
        d = tk.konumda(rows, s)
        if str(d.get("satir_no") or "").strip() != n:
            fark.append(f"satir {n}: Sheet satir {s['_sheet_satir']} satir_no {str(d.get('satir_no'))[:20]!r}")
            continue
        for k, v in (("ONAY", onay), ("ONAY_OZET", oz)):
            if d.get(k) != v:
                fark.append(f"satir {n}: {k} beklenen {v!r} okunan {str(d.get(k))[:40]!r}")
    for f in fark:
        log(f"FARK {f}")
    log(f"ONAY toplu yazim: {len(isler)} satir yazildi ({istek} istek), {len(gecen) - len(isler)} satir zaten ayniydi; "
        f"geri okuma {len(gecen)} satir, FARK {len(fark)}")
    return 1 if fark else 0


def onayla(http, tk, nolar, onay, medya_kok, kuru, plan_yolu, asama, simdi=None):
    """Iki asama (inceleme bulgusu: ONAY, medya yayina girmeden yazilmaz).
    hazirla: satir dogrulanir, medya indirilir, IG/Threads medyasi --medya-kok altina konur, plan JSON yazilir (takvime yazim yok).
    yaz:     (is akisi medyayi push ettikten sonra) plan okunur; satir hala ayniysa (ozet, kayitli md5 ile) ONAY + ONAY_OZET yazilir."""
    if not secim.ONAY_RX.match(onay):
        raise Hata("onay bicimi SERDAR_YYYYMMDD degil")
    satirlar = {s["satir_no"].strip(): s for s in tk.oku()}
    eksik = [n for n in nolar if n not in satirlar]
    if eksik:
        raise Hata(f"takvimde yok: {','.join(eksik)}")
    hata = 0
    if asama == "yaz":
        plan = json.loads(Path(plan_yolu).read_text())
        if plan.get("onay") != onay:
            raise Hata("plan onayi girdiyle ayni degil")
        kayit = _kayit_oku()
        gecen = []
        for n in nolar:
            if n in plan.get("atlanan", {}):
                s, a = satirlar[n], plan["atlanan"][n]
                if not (isinstance(a, dict) and isinstance(a.get("ozet"), str) and isinstance(a.get("md5"), list)):
                    log(f"satir {n}: ONAYLANMADI (plan 'atlanan' kaydi eski/bozuk bicim; hazirla yeniden kosulmali)")
                    hata = 1
                    continue
                if not (_zaten_islenmis(s, onay) and s.get("ONAY_OZET") == a["ozet"]):
                    log(f"satir {n}: ONAYLANMADI (hazirlikta atlanan satir sonradan degisti)")
                    hata = 1
                    continue
                # DUSUK-3: kayitli ONAY_OZET'e guvenilmez; ozet tazeden okunan satirdan (hazirla md5'leriyle) yeniden hesaplanir
                yeni = secim.ozet(s, a["md5"])
                if yeni != a["ozet"]:
                    log(f"satir {n}: ONAYLANMADI (hazirlikta atlanan satirin icerigi degisti: yeniden hesaplanan ozet {yeni} "
                        f"kayitli ONAY_OZET {a['ozet']} ile ayni degil); elle bakin")
                    hata = 1
                    continue
                _atlandi_log(n, s, onay)
                continue
            if n not in plan["satirlar"]:
                log(f"satir {n}: ONAYLANMADI (hazirla asamasinda gecmedi)")
                hata = 1
                continue
            s, p = satirlar[n], plan["satirlar"][n]
            oz = secim.ozet(s, p["md5"])
            if oz != p["ozet"] or (s.get("DURUM") or "").strip():
                log(f"satir {n}: ONAYLANMADI (hazirliktan sonra satir degisti)")
                hata = 1
                continue
            gecen.append((n, s, oz))
            for g in p.get("genel", []):
                kayit.setdefault(g, [])
                if n not in kayit[g]:
                    kayit[g].append(n)
        # kayit ONAY'dan ONCE yazilir: temizle onayli bir satirin medyasini hicbir an kayitsiz gormez
        if any(plan["satirlar"][n].get("genel") for n, _, _ in gecen):
            drive_yaz(MEDYA_KAYIT, json.dumps(kayit, ensure_ascii=False, sort_keys=True))
        return max(hata, _onay_toplu_yaz(tk, plan, gecen, onay))
    plan = {"onay": onay, "satirlar": {}}
    simdi = simdi or datetime.now(secim.TZ)
    ld = LinkDurum()
    ks = None
    sinir = int(float(icerik.ayar().get("pages_toplam_sinir_mb") or 0) * 1_000_000)
    with tempfile.TemporaryDirectory() as td:
        ks = KapakSeti(Path(td) / "_kapak_seti")
        for n in nolar:
            s = satirlar[n]
            h = secim.dogrula(s)
            sh = set78_hatasi(s)   # K8: 78 plan satiri onayli setle bayt bayt degilse ONAY yok
            if sh:
                h.append(sh)
            islenmis = _zaten_islenmis(s, onay)
            if (s.get("DURUM") or "").strip() and not islenmis:
                h.append("DURUM bos degil")
            if h:
                log(f"satir {n}: ONAYLANMADI {'; '.join(h)}")
                hata = 1
                continue
            try:
                md = M.indir(s, Path(td) / n, http)
            except Hata as e:
                log(f"satir {n}: ONAYLANMADI {e}")
                hata = 1
                continue
            ek = [icerik.link_durum_kapisi(s, ld.al(), simdi)]
            kp = M.kapak(md)
            if kp and icerik.acik():
                ek.append(icerik.kare_kapisi(M.ana(md)[0]["yerel"], kp["yerel"]))
                _, cift = icerik.link_cifti(s.get("link"))
                ek.append(icerik.kimlik_kapisi(M.ana(md)[0]["yerel"], cift or "-", ks.al()) if cift else "K7 link cifti yok")
            if icerik.acik():
                try:
                    if sinir <= 0:
                        raise Hata("pages_toplam_sinir_mb ayarda yok")
                    top = M.pages_toplam(medya_kok, md)
                    if top > sinir:
                        ek.append(f"Pages butcesi asilir ({top / 1e6:.0f} MB > {sinir // 1_000_000} MB); once temizle ya da daha az satir")
                except Hata as e:
                    ek.append(f"Pages butcesi: {e}")
            ek = [x for x in ek if x]
            if ek:
                log(f"satir {n}: ONAYLANMADI {'; '.join(ek)}")
                hata = 1
                continue
            oz = secim.ozet(s, [m["md5"] for m in md])
            if islenmis:
                if oz != s.get("ONAY_OZET"):
                    log(f"satir {n}: ONAYLANMADI ayni onayla ONAY'li ve DURUM {(s.get('DURUM') or '').split(' ')[0]}, "
                        f"ama icerik ozeti kayitli ONAY_OZET'ten farkli (icerik sonradan degisti); elle bakin")
                    hata = 1
                    continue
                _atlandi_log(n, s, onay)
                plan.setdefault("atlanan", {})[n] = {"ozet": oz, "md5": [m["md5"] for m in md]}
                continue
            if kuru:
                log(f"satir {n}: KURU onaylanirdi ozet={oz}")
                continue
            M.genele_koy(md, medya_kok)
            plan["satirlar"][n] = {"ozet": oz, "md5": [m["md5"] for m in md],
                                   "genel": sorted({m["genel"] for m in md if m["genel"] and not m.get("hazir")})}
            log(f"satir {n}: hazir ozet={oz} (ONAY medya push'undan sonra yazilir)")
    if not kuru:
        Path(plan_yolu).write_text(json.dumps(plan))
    return hata


def kontrol(http, simdi=None):
    simdi = simdi or datetime.now(secim.TZ)
    acik = acik_platformlar() or set(MODUL)
    hata = 0
    for p in sorted(acik):
        try:
            k = kimlik.oku(p)
            ad = MODUL[p].kimlik_dogrula(http, k)
            log(f"{p}: kimlik PASS ({ad})")
        except Hata as e:
            log(f"{p}: kimlik FAIL {e}")
            hata = 1
            continue
        if p == "youtube":
            try:
                t0 = datetime.fromisoformat(str(k.get("olusturma") or ""))
                if t0.tzinfo is None:
                    raise ValueError
                gun = (simdi - t0).total_seconds() / 86400
            except ValueError:
                gun = None
            if gun is None:
                log("youtube: In production FAIL (token dosyasinda olusturma zamani yok; olculemedi)")
                hata = 1
            elif gun >= YT_TESTING_GUN:
                log(f"youtube: In production PASS (refresh token {gun:.0f} gunluk ve calisiyor; Testing'de {YT_TESTING_GUN} gunde biterdi)")
            else:
                log(f"youtube: In production BELIRSIZ FAIL (refresh token {gun:.1f} gunluk; {YT_TESTING_GUN} gun dolmadan kanitlanamaz)")
                hata = 1
    d = icerik.ayar()
    log(f"icerik kapilari: {'ACIK' if icerik.acik(d) and not d.get('_bozuk') else 'KAPALI/BOZUK'}; yz_beyani={d.get('yz_beyani')}")
    if not icerik.acik(d) or d.get("_bozuk"):
        hata = 1
    import video_kaynak
    v = video_kaynak.ayar()
    log(f"video seti: klasor={v.get('klasor') or '-'} onay={v.get('onay') or 'YOK (video satiri onaylanmaz)'} (bilgi)")
    return hata


ILK_YORUM_IZ = "ILK_YORUM_TAMAM"
IZIN_HATASI_RX = re.compile(r"HTTP 403|\(#200\)")


def _ilk_yorum_neden(s):
    """Ilk yorum kapilari; gecerse None, gecmezse neden."""
    if s is None:
        return "takvimde yok"
    if (s.get("platform") or "").strip() != "facebook":
        return "platform facebook degil"
    if not (s.get("DURUM") or "").strip().startswith("TAMAM"):
        return "DURUM TAMAM degil"
    if not (s.get("sonuc_no") or "").strip() or not (s.get("link") or "").strip():
        return "sonuc_no ya da link bos"
    if ILK_YORUM_IZ in (s.get("not") or ""):
        return "ilk yorum zaten yazilmis"
    if "UYARI ilk yorum" not in (s.get("not") or ""):
        return "notta ilk yorum uyarisi yok (yayinda yorum yazilmis olabilir)"
    if not IZIN_HATASI_RX.search(s.get("not") or ""):
        return "notta izin hatasi (403 / (#200)) yok; yalniz izin eksikligiyle yazilamamis yorum tamamlanir"
    return None


def ilk_yorum_notu(guncel, yid):
    """Not 300 karakterle sinirli: iz (ILK_YORUM_TAMAM <yorum no>) her zaman sonda ve tam kalir; kesilen eski nottur (17 Ara takip b)."""
    iz = f"{ILK_YORUM_IZ} {yid}"
    guncel = (guncel or "").strip()
    return f"{guncel[:300 - len(iz) - 1].rstrip()} {iz}" if guncel else iz


def ilk_yorum(http, tk, nolar, kuru):
    """Tek seferlik: ilk yorumu yazilamamis (izin eksikligi, 17 Ara) yayindaki FB satirina Etsy linkini ilk yorum yazar.
    Kapilar: platform facebook, DURUM TAMAM, sonuc_no ve link dolu, notta 'UYARI ilk yorum' var, ILK_YORUM_TAMAM yok.
    Yorumdan hemen once satir tazeden okunur ve kapilar yeniden denetlenir (17 Ara takip c). Gecmeyen satir yazilmaz (cikis 1).
    Kuru: yalniz rapor."""
    satirlar = {(s.get("satir_no") or "").strip(): s for s in tk.oku()}
    k = None
    hata = 0
    for n in nolar:
        s = satirlar.get(n)
        neden = _ilk_yorum_neden(s)
        if neden:
            log(f"satir {n}: ilk yorum ATLA ({neden})")
            hata = 1
            continue
        if kuru:
            log(f"satir {n}: KURU ilk yorum yazilirdi (gonderi {s['sonuc_no'].strip()})")
            continue
        try:
            taze = tk.tazele(s)   # okuma ile yorum arasinda baska kosu satiri degistirdiyse (yorum yazildi, DURUM degisti) yazilmaz
        except Exception as e:
            log(f"satir {n}: ilk yorum ATLA (tazeden okunamadi: {temizle(e)})")
            hata = 1
            continue
        neden = _ilk_yorum_neden(taze)
        if neden:
            log(f"satir {n}: ilk yorum ATLA (tazeden okumada: {neden})")
            hata = 1
            continue
        no, link = taze["sonuc_no"].strip(), taze["link"].strip()
        try:
            if k is None:
                k = kimlik.oku("facebook")
            yid = facebook.yorum_yaz(http, k, no, link)
        except Hata as e:
            log(f"satir {n}: ilk yorum HATA {e}")
            hata = 1
            continue
        log(f"satir {n}: ilk yorum TAMAM {yid}")
        try:
            # not yaziminden once satir tazeden okunur: arada baska kosu notu degistirdiyse uzerine eski not yazilmaz
            guncel = tk.tazele(s).get("not") or ""
            tk.yaz(s, **{"not": ilk_yorum_notu(guncel, yid)})
        except Exception as e:
            log(f"satir {n}: yorum yazildi ama not yazilamadi ({temizle(e)}); TEKRAR KOSMAYIN")
            hata = 1
    return hata


def medya_temizle(tk, medya_kok, kuru):
    """Kayittaki her genel yol: bagli tum satirlar son durumda (TAMAM/HATA/KACTI) ya da takvimde yoksa checkout'tan silinir.
    Kayit (Drive) push'tan once DEGISTIRILMEZ: bir yol kayittan ancak dosya artik checkout'ta yoksa (onceki silme push edilmis)
    dusulur. Kayitta olmayan yayin/ dosyasi (yarim kalmis onay) sahipsizdir ve silinir; yalniz kayit dosyasi varsa (ilk kurulumda
    kayit yokken hicbir sey silinmez). HATA satirinin medyasi da silinir: elle yeniden denemek icin satir yeniden onaylanir."""
    kayit, var = _kayit_oku(var_mi=True)
    durum = {s["satir_no"].strip(): (s.get("DURUM") or "").split(" ")[0] for s in tk.oku()}
    kok = Path(medya_kok)
    sil, dus = [], []
    for g, nolar in sorted(kayit.items()):
        if not (isinstance(g, str) and g.startswith("yayin/") and M.GENEL_YOL_RX.match(g) and ".." not in g):
            log(f"kayit: gecersiz yol atlandi: {g!r}")
            continue
        if all(durum.get(n, "TAMAM") in secim.SON_DURUMLAR for n in nolar):
            (sil if (kok / g).exists() else dus).append(g)
    sahipsiz = []
    if var and (kok / "yayin").exists():
        for f in sorted((kok / "yayin").rglob("*")):
            g = str(f.relative_to(kok))
            if not f.is_file() or g in kayit:
                continue
            if SAHIPSIZ_RX.match(g):
                sahipsiz.append(g)
            else:   # yalniz bu sistemin adlandirdigi dosyalar silinir; desen disi dosyaya dokunulmaz (push deseni de reddederdi)
                log(f"desen disi, dokunulmadi: {g}")
    for g in sil + sahipsiz:
        log(f"{'KURU ' if kuru else ''}sil {g}{' (sahipsiz)' if g in sahipsiz else ''}")
        if not kuru:
            (kok / g).unlink()
    if not kuru and dus:
        drive_yaz(MEDYA_KAYIT, json.dumps({g: v for g, v in kayit.items() if g not in dus}, ensure_ascii=False, sort_keys=True))
    log(f"temizle: {len(sil)} silinir, {len(sahipsiz)} sahipsiz, {len(dus)} kayittan duser, {len(kayit) - len(sil) - len(dus)} kalir")
    return 0


def yt_tani(http, tk, no):
    """TANI (17 Ara: satir 9 videos.insert HTTP 400). Takvime yazmaz, video yuklemez (youtube.tani: yalniz baslangic istegi)."""
    s = next((x for x in tk.oku() if (x.get("satir_no") or "").strip() == no), None)
    if s is None or (s.get("platform") or "").strip() != "youtube":
        raise Hata(f"yt_tani: satir {no} takvimde youtube satiri degil")
    with tempfile.TemporaryDirectory() as td:
        md = M.ana(M.indir(s, Path(td), http))
        boyut = md[0]["yerel"].stat().st_size
    for ad, sonuc in youtube.tani(http, kimlik.oku("youtube"), s, boyut):
        log(f"YT_TANI satir {no} {ad}: {temizle(sonuc)}")
    return 0


def main(argv=None, http=None, simdi=None, uyku=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mod", choices=["yayin", "onayla", "kontrol", "temizle", "ilk_yorum", "yt_tani"])
    ap.add_argument("--kuru", action="store_true")
    ap.add_argument("--satirlar", default="")
    ap.add_argument("--onay", default="")
    ap.add_argument("--medya-kok", default="media")
    ap.add_argument("--asama", choices=["hazirla", "yaz"], default="hazirla")
    ap.add_argument("--plan", default="_onay_plan.json")
    ap.add_argument("--gizli-test", default="", help="yalniz bu satir_no; youtube private / facebook taslak")
    a = ap.parse_args(argv)
    http = http or Http()
    simdi = simdi or datetime.now(secim.TZ)
    try:
        if a.mod == "kontrol":
            return kontrol(http, simdi)
        tk = T.Takvim(http, T.google_token(http))
        if a.mod == "temizle":
            return medya_temizle(tk, a.medya_kok, a.kuru)
        if a.mod == "ilk_yorum":
            nolar = [x.strip() for x in a.satirlar.split(",") if x.strip()]
            if not nolar or not all(x.isdigit() for x in nolar):
                raise Hata("--satirlar bos ya da sayi degil")
            return ilk_yorum(http, tk, nolar, a.kuru)
        if a.mod == "yt_tani":
            nolar = [x.strip() for x in a.satirlar.split(",") if x.strip()]
            if len(nolar) != 1 or not nolar[0].isdigit():
                raise Hata("yt_tani: --satirlar tek satir_no olmali")
            return yt_tani(http, tk, nolar[0])
        if a.mod == "yayin":
            if a.gizli_test and not a.gizli_test.isdigit():
                raise Hata("--gizli-test sayi olmali")
            return yayin(http, tk, simdi, a.kuru, uyku, a.gizli_test)
        nolar = [x.strip() for x in a.satirlar.split(",") if x.strip()]
        if not nolar:
            raise Hata("--satirlar bos")
        return onayla(http, tk, nolar, a.onay.strip(), a.medya_kok, a.kuru, a.plan, a.asama, simdi)
    except Hata as e:
        log(f"DUR: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
