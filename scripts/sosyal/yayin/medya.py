"""Medya (plan 4.3; Merkez 22 Kas karari a; 9-10 Ara guncellemesi). Iki kaynak bicimi:
  Drive yolu            : onay aninda IG/Threads icin astrolove-media yayin/<md5>.<uzanti> yoluna konur (icerik adresli: ayni dosya
                          IG reel ve Threads videoda tek kopya; yayinlanan medya `temizle` ile silinir, Pages butcesi asilmaz).
  media:<yol>           : astrolove-media'da ZATEN herkese acik dosya (or. IG v6 karusel: media:instagram/v6/<CIFT>/...-ig-1.jpg);
                          kopyalanmaz, herkese acik adresten indirilip md5 alinir.
Kapak (satirin `kapak` sutunu, video satiri): 1080x1920 JPEG; md5'i onay ozetine girer (listenin sonu); Instagram icin (cover_url)
herkese acik kopya konur. Facebook ve YouTube yerel dosyayi yukler (kapak: FB /thumbnails, YT thumbnails.set).
Yayin aninda: kaynak md5 = onay ozetindeki md5 (secim.ozet) ve herkese acik adresten inen dosyanin md5'i ayni olmali.
Musteri verisi asla."""
import hashlib
import json
import os
import sys
import re
from pathlib import Path

from ortak import Hata, drive_indir, md5_dosya

MEDIA_BASE = os.environ.get("MEDIA_BASE", "https://caliserdar-maker.github.io/astrolove-media").rstrip("/")
UZANTI = {".jpg": "gorsel", ".jpeg": "gorsel", ".mp4": "video"}
GENEL_PLATFORM = {"instagram", "threads"}


def tip(yol):
    u = Path(yol).suffix.lower()
    if u not in UZANTI:
        raise Hata(f"desteklenmeyen medya uzantisi: {u or '(yok)'} (yalniz JPEG ve MP4)")
    return UZANTI[u]


GENEL_ONEK = "media:"
GENEL_YOL_RX = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_][A-Za-z0-9_.-]*)*$")


def genel_yol(md5, kaynak):
    """Icerik adresli herkese acik yol (yayin/<md5>.<uzanti>)."""
    if not re.fullmatch(r"[0-9a-f]{32}", md5 or ""):
        raise Hata("genel yol kurulamadi")
    return f"yayin/{md5}{Path(kaynak).suffix.lower()}"


def _getir(http, kaynak, hedef):
    """Kaynagi yerel dosyaya indirir. media: ise herkese acik yolu dondurur (kopya gerekmez), Drive ise None."""
    if kaynak.startswith(GENEL_ONEK):
        yol = kaynak[len(GENEL_ONEK):]
        if not GENEL_YOL_RX.match(yol) or ".." in yol or yol.startswith("yayin/"):
            raise Hata(f"media: yolu gecersiz: {kaynak}")
        if http is None:
            raise Hata("media: kaynagi icin http yok")
        try:
            r = http.o.request("GET", f"{MEDIA_BASE}/{yol}", timeout=120)
        except Exception as e:
            raise Hata(f"media: indirilemedi ({type(e).__name__}): {yol}")
        if r.status_code != 200 or not r.content:
            raise Hata(f"media: HTTP {r.status_code}: {yol}")
        Path(hedef).write_bytes(r.content)
        return yol
    drive_indir(kaynak, hedef)
    return None


GONDERI_BOYUT = {"instagram": (1080, 1350), "facebook": (1080, 1350), "threads": (1080, 1350)}   # Serdar 25 Kas: 4:5
TUR_BOYUT = {("instagram", "hikaye"): (1080, 1920)}   # hikaye 9:16


def _yon(seg):
    """APP1 Exif segmentinden Orientation (0x0112); yoksa 1."""
    if seg[:6] != b"Exif\x00\x00" or len(seg) < 14:
        return 1
    t = seg[6:]
    e = "little" if t[:2] == b"II" else "big"
    ifd = int.from_bytes(t[4:8], e)
    if ifd + 2 > len(t):
        return 0
    for k in range(int.from_bytes(t[ifd:ifd + 2], e)):
        o = ifd + 2 + 12 * k
        if o + 12 > len(t):
            return 0
        if int.from_bytes(t[o:o + 2], e) == 0x0112:
            return int.from_bytes(t[o + 8:o + 10], e)
    return 1


def jpeg_boyut(yol):
    """JPEG piksel boyutu (genislik, yukseklik); SOF isaretinden okunur (kutuphane yok). Okunamazsa ya da EXIF
    yonlendirmesi 1 degilse (dondurulmus gosterim) None."""
    with open(yol, "rb") as f:
        v = f.read()
    if v[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 < len(v):
        if v[i] != 0xFF:
            return None
        while i + 1 < len(v) and v[i + 1] == 0xFF:   # dolgu baytlari
            i += 1
        m = v[i + 1]
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
            i += 2
            continue
        n = int.from_bytes(v[i + 2:i + 4], "big")
        if m == 0xE1 and _yon(v[i + 4:i + 2 + n]) != 1:
            return None
        if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            return int.from_bytes(v[i + 7:i + 9], "big"), int.from_bytes(v[i + 5:i + 7], "big")
        i += 2 + n
    return None


def _boyut_kapisi(hedef, beklenen, pl, kaynak, ek=""):
    olcu = jpeg_boyut(hedef)
    if olcu != beklenen:
        raise Hata(f"{pl} {ek}gorseli {beklenen[0]}x{beklenen[1]} degil: "
                   f"{'okunamadi ya da EXIF dondurmeli' if olcu is None else f'{olcu[0]}x{olcu[1]}'} ({kaynak}); 2:3 pin gonderilmez")


KAPAK_BOYUT = (1080, 1920)


def indir(satir, dizin, http=None):
    """Yerel kopya. Donus: [{"kaynak", "yerel", "md5", "tip", "genel", "url", "rol"}]; rol "medya" ya da (sonda) "kapak"."""
    out = []
    dizin = Path(dizin)
    dizin.mkdir(parents=True, exist_ok=True)
    pl = (satir.get("platform") or "").strip()
    kaynaklar = [(m.strip(), "medya") for m in satir["medya"].split(";") if m.strip()]
    if (satir.get("kapak") or "").strip():
        kaynaklar.append((satir["kapak"].strip(), "kapak"))
    for i, (kaynak, rol) in enumerate(kaynaklar, start=1):
        t = tip(kaynak)
        hedef = dizin / f"{satir['satir_no'].strip()}_{i}{Path(kaynak).suffix.lower()}"
        hazir = _getir(http, kaynak, hedef)
        if not hedef.exists() or hedef.stat().st_size == 0:
            raise Hata(f"medya indirilemedi: {kaynak}")
        if rol == "kapak":
            if t != "gorsel":
                raise Hata(f"kapak JPEG degil: {kaynak}")
            _boyut_kapisi(hedef, KAPAK_BOYUT, pl, kaynak, "video kapagi ")
        else:
            beklenen = TUR_BOYUT.get((pl, (satir.get("tur") or "").strip()), GONDERI_BOYUT.get(pl))
            if t == "gorsel" and beklenen:
                _boyut_kapisi(hedef, beklenen, pl, kaynak)
        md5 = md5_dosya(hedef)
        genel_gerek = pl in GENEL_PLATFORM and (rol == "medya" or pl == "instagram")   # kapak: yalniz IG cover_url
        g = hazir if hazir else (genel_yol(md5, kaynak) if genel_gerek else None)
        out.append({"kaynak": kaynak, "yerel": hedef, "md5": md5, "tip": t, "rol": rol, "hazir": bool(hazir),
                    "genel": g, "url": f"{MEDIA_BASE}/{g}" if g else None})
    return out


def alt_metin(satir, i, n):
    """i. gorselin alt metni: ' || ' ile n parca ise gorsel basina, tek metinse hepsine (secim.alt_parcalari ile ayni)."""
    a = (satir.get("alt_metin") or "").strip()
    if not a:
        return ""
    p = [x.strip() for x in a.split("||")]
    return p[i] if len(p) == n else (a if len(p) == 1 else "")


def ana(medya):
    return [m for m in medya if m.get("rol", "medya") == "medya"]


def kapak(medya):
    return next((m for m in medya if m.get("rol") == "kapak"), None)


def genele_koy(medya, kok):
    """Onay aninda: herkese acik kopya astrolove-media checkout'una (is akisi commit + push eder)."""
    kok = Path(kok)
    yeni = []
    for m in medya:
        if m["genel"] and not m.get("hazir"):
            h = kok / m["genel"]
            h.parent.mkdir(parents=True, exist_ok=True)
            if not h.exists():
                h.write_bytes(m["yerel"].read_bytes())
                yeni.append(m["genel"])
    return yeni


def agac_boyut(agac_json):
    """GitHub API GET /repos/{o}/{r}/git/trees/<sha>?recursive=1 yaniti -> yayin/ DISI blob toplam bayti.
    truncated ya da bicim disi yanit: Hata (olculemedi; fail closed). Sparse/blobless checkout'ta blob indirmez."""
    try:
        j = json.loads(agac_json)
    except ValueError:
        raise Hata("agac yaniti JSON degil")
    if not isinstance(j, dict) or j.get("truncated") is not False or not isinstance(j.get("tree"), list):
        raise Hata("agac yaniti kesik ya da bicim disi (truncated)")
    top = 0
    for x in j["tree"]:
        if x.get("type") == "blob" and not str(x.get("path", "")).startswith("yayin/"):
            if not isinstance(x.get("size"), int):
                raise Hata("agac yanitinda boyutsuz blob")
            top += x["size"]
    return top


def pages_toplam(kok, medya=()):
    """astrolove-media Pages yayininin TOPLAM boyutu (bayt): MEDIA_AGAC_BAYT (is akisi koşu basinda GitHub API'den BIR KEZ olcer,
    yayin/ disi) + yerel yayin/ (temizle silmeleri ve bu kosunun eklemeleri dahil) + bu medyanin henuz olmayan kopyalari.
    Olcum yoksa Hata (fail closed)."""
    kok = Path(kok)
    agac = os.environ.get("MEDIA_AGAC_BAYT", "").strip()
    if not agac.isdigit():
        raise Hata("Pages boyutu olculemedi (MEDIA_AGAC_BAYT yok)")
    y = kok / "yayin"
    var = sum(f.stat().st_size for f in y.rglob("*") if f.is_file()) if y.exists() else 0
    ek = {m["genel"]: m["yerel"].stat().st_size for m in medya
          if m["genel"] and not m.get("hazir") and not (kok / m["genel"]).exists()}
    return int(agac) + var + sum(ek.values())


def genel_dogrula(http, medya):
    """Yayin aninda: herkese acik adresteki dosya Drive kopyasiyla ayni mi (md5)."""
    for m in medya:
        if not m["url"]:
            continue
        try:
            r = http.o.request("GET", m["url"], timeout=120)
        except Exception as e:
            raise Hata(f"medya adresi okunamadi: {type(e).__name__}")
        if r.status_code != 200:
            raise Hata(f"medya adresi HTTP {r.status_code}: {m['genel']}")
        if hashlib.md5(r.content).hexdigest() != m["md5"]:
            raise Hata(f"herkese acik medya Drive kopyasindan farkli: {m['genel']}")


if __name__ == "__main__":   # medya.py agac <trees.json> -> yayin/ disi bayt (is akisi, bir kez)
    if len(sys.argv) == 3 and sys.argv[1] == "agac":
        try:
            print(agac_boyut(Path(sys.argv[2]).read_text()))
        except (Hata, OSError) as e:
            print(f"DUR: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print("kullanim: medya.py agac <trees.json>", file=sys.stderr)
        sys.exit(2)
