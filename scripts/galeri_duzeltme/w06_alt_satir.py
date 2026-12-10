"""W06 "Choose Your Color" karti: alt satiri fiziksel metinle degistirir (Merkez 11 Ara, ASKIDA_1A madde 7 ve 9).

Canli / kaynak W06 karti (3000x2250) aynen korunur; yalniz alt not bandi (y 2000-2140, kart_sablon NOT_Y = 0.905 * H) zemin
rengiyle kapatilip yeni satir ayni stille (Manrope 400, 58 px, #2B2220, ortali, ust kenar NOT_Y) yazilir. Etsy YOK.

Kapilar (biri tutmazsa DUR, cikti yazilmaz):
  k1 boyut 3000x2250;
  k2 bant kapisi: bandin disinda bant komsulugunda (y 1925-2000 ve 2140-2250) murekkep yok (baska oge banda tasmiyor);
     bant icinde eski satir var (murekkep satirlari 2030-2100 arasinda);
  k3 yeni metin yasak kelime icermez (digital, download, printable, file, pdf, instant);
  k4 bant disi pikseller giristekiyle birebir ayni (JPEG kaydindan once);
  k5 yeni satir murekkep kutusu yatayda ortali (|merkez - 1500| <= 3 px) ve dikeyde eski satir kutusuyla +-6 px;
  k6 JPEG kaydindan sonra bant disi fark p99.9 <= 12 ve max <= 45 (CLAUDE.md GALERI kurali, eski78_gorsel_uret.py esigi).
Pillow 11.0.0 + numpy 2.1.3 (wa-kart-v11 ortami); metinde rakam yok, raqm gerekmez.
Cikti: <out>/<ad>.jpg (q95, 4:4:4) + <out>/W06_ALT_SATIR_OZET.csv (ad, giris_sha256, cikti_sha256, kapilar).
"""
import argparse, csv, hashlib, io, re, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT = HERE.parent / "kapak78" / "yd_kart" / "fonts" / "Manrope.ttf"
W, H = 3000, 2250
NOT_Y = 0.905 * H            # kart_sablon / yd_kart_ornek NOT_Y
BOY, AGIRLIK, MUREKKEP = 58, 400, (0x2B, 0x22, 0x20)
BANT = (2000, 2140)
KOMSU = ((1925, 2000), (2140, 2250))
ESKI_SATIR = (2030, 2100)
ESIK = 40                    # zeminden fark (murekkep)
YASAK = re.compile(r"digital|download|printable|\bfile\b|\bpdf\b|instant", re.I)
VARSAYILAN = "Every color printed to order and shipped unframed"


def murekkep(a, zemin):
    return np.abs(a.astype(int) - zemin).max(axis=2) > ESIK


def satir_kutusu(m):
    ys, xs = np.nonzero(m)
    return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(ys) else None


def isle(giris, metin):
    im = Image.open(giris).convert("RGB")
    if im.size != (W, H):
        raise SystemExit(f"DUR k1: {giris.name} {im.size}")
    a = np.asarray(im)
    zemin = np.median(a[KOMSU[1][0]:KOMSU[1][1], 100:W - 100].reshape(-1, 3), axis=0)
    for y0, y1 in KOMSU:
        if murekkep(a[y0:y1, 40:W - 40], zemin).any():
            raise SystemExit(f"DUR k2: {giris.name} bant komsulugunda murekkep (y {y0}-{y1})")
    eski = satir_kutusu(murekkep(a[BANT[0]:BANT[1]], zemin))
    if not eski or not (ESKI_SATIR[0] <= eski[1] + BANT[0] and eski[3] + BANT[0] <= ESKI_SATIR[1]):
        raise SystemExit(f"DUR k2: {giris.name} eski satir beklenen yerde degil ({eski})")
    if YASAK.search(metin):
        raise SystemExit(f"DUR k3: yasak kelime: {metin!r}")
    yeni = im.copy(); d = ImageDraw.Draw(yeni)
    d.rectangle([0, BANT[0], W - 1, BANT[1] - 1], fill=tuple(int(round(v)) for v in zemin))
    f = ImageFont.truetype(str(FONT), BOY); f.set_variation_by_axes([AGIRLIK])
    tw = f.getlength(metin)
    if tw > W - 2 * 0.07 * W:
        raise SystemExit(f"DUR: metin sigmiyor ({tw:.0f} px)")
    ink = f.getbbox("Hg")
    yy = NOT_Y + (BOY - (ink[3] - ink[1])) / 2 - ink[1]
    d.text((W / 2 - tw / 2, yy), metin, font=f, fill=MUREKKEP)
    b = np.asarray(yeni)
    dis = np.ones(H, bool); dis[BANT[0]:BANT[1]] = False
    if not np.array_equal(a[dis], b[dis]):
        raise SystemExit(f"DUR k4: {giris.name} bant disi degisti")
    k = satir_kutusu(murekkep(b[BANT[0]:BANT[1]], zemin))
    merkez = (k[0] + k[2]) / 2
    dy = abs((k[1] + k[3]) / 2 - (eski[1] + eski[3]) / 2)
    if abs(merkez - W / 2) > 3 or dy > 6:
        raise SystemExit(f"DUR k5: {giris.name} merkez {merkez:.1f}, dikey fark {dy:.1f}")
    out = io.BytesIO(); yeni.save(out, "JPEG", quality=95, subsampling=0)
    c = np.asarray(Image.open(io.BytesIO(out.getvalue())).convert("RGB")).astype(int)
    fark = np.abs(c[dis] - a[dis].astype(int)).max(axis=-1)
    p999, mx = float(np.percentile(fark, 99.9)), int(fark.max())
    if p999 > 12 or mx > 45:
        raise SystemExit(f"DUR k6: {giris.name} bant disi JPEG farki p99.9 {p999:.1f} max {mx} (esik 12 / 45)")
    return out.getvalue(), dict(dis_p999=round(p999, 1), dis_max=mx,eski_kutu=[eski[0], eski[1] + BANT[0], eski[2], eski[3] + BANT[0]],
                                yeni_kutu=[k[0], k[1] + BANT[0], k[2], k[3] + BANT[0]], merkez=round(merkez, 1), dy=round(dy, 1),
                                zemin=[int(round(v)) for v in zemin])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("girdiler", nargs="+", help="W06 jpg dosyalari (ad = cikti adi)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--metin", default=VARSAYILAN)
    a = ap.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    sat = []
    for g in map(Path, a.girdiler):
        b, r = isle(g, a.metin)
        (out / g.name).write_bytes(b)
        sat.append(dict(ad=g.name, giris_sha256=hashlib.sha256(g.read_bytes()).hexdigest(), cikti_sha256=hashlib.sha256(b).hexdigest(),
                        metin=a.metin, **{k: str(v) for k, v in r.items()}))
        print(f"PASS {g.name} merkez {r['merkez']} dy {r['dy']}")
    with open(out / "W06_ALT_SATIR_OZET.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(sat[0])); w.writeheader(); w.writerows(sat)
    return 0


if __name__ == "__main__":
    sys.exit(main())
