#!/usr/bin/env python3
"""Kisiye ozel PDF urunlerinin son kontrolunde ortak olcumler (24 Ara 2026; ozel_kapi.py kullanir). PDF bagimsiz bir okuyucuyla (PDFium) acilir; uretim kodu cagrilmaz."""
import re
import unicodedata

import numpy as np
import pikepdf
import pypdfium2

ORNEK = re.compile(r"\b(undefined|None|NaN|nan|null|TODO|XXX|Lorem)\b|\{[A-Za-z_]+\}|/tmp/|/mnt/|file://")
ORNEK_AD = {"liam", "olivia"}                             # tasarimin ornek siparisi; bu siparisin adi degilse dosyada bulunamaz
YAZI = {"Cinzel", "CormorantGaramond"}                    # magazanin iki yazi ailesi; baska aile = yazi tipi bulunamamis demektir
YASAK = ("premium", "museum", "300 dpi", "long-lasting", "long lasting", "archival", "giclee", "hahnem", "\u2014", "\u2013")


def duz(t):
    return " ".join(unicodedata.normalize("NFC", t).replace("\u00a0", " ").replace("\u2019", "'").replace("\u00ad", "").replace("\ufffe", "-").split())


class Pdf:
    def __init__(self, yol):
        self.yol, self.d = yol, pypdfium2.PdfDocument(str(yol))
        self.boy = [tuple(round(v, 1) for v in self.d[n].get_size()) for n in range(len(self.d))]
        self.sayfa = [duz(p.get_textpage().get_text_range()) for p in self.d]
        self.metin = " ".join(self.sayfa)

    def resim(self, n, en, kutu=None):
        """n. sayfa (0'dan), sayfa genisligi `en` piksel olacak boyda; kutu: (sol, ust, sag, alt) sayfanin orani"""
        s = self.d[n]
        W, H = s.get_size()
        l, u, r, a = kutu or (0, 0, 1, 1)
        return np.asarray(s.render(scale=en / W, crop=(l * W, (1 - a) * H, (1 - r) * W, u * H)).to_pil().convert("RGB"))


def aileler(pdf):
    """[(yazi ailesi, dosyaya gomulu mu)]"""
    o = set()
    for n in pdf.objects:
        if isinstance(n, pikepdf.Dictionary) and n.get("/Type") == "/Font" and n.get("/Subtype") != "/Type0":
            d = n.get("/FontDescriptor", {})                # Type3: harflerin cizimi yazi tipinin kendi icinde (CharProcs)
            ad = str(d.get("/FontName", n.get("/BaseFont", "/?")))[1:]
            o.add((re.sub(r"^[A-Z]{6}\+", "", ad).split("-")[0], any(k in d for k in ("/FontFile", "/FontFile2", "/FontFile3")) or (n.get("/Subtype") == "/Type3" and len(n.get("/CharProcs", {})) > 0)))
    return o


def ortak(ad, yol, sayfa, boy, baslik, muaf=()):
    """(kontroller, Pdf): her PDF'de aranan seyler. boy: izinli sayfa olculeri (nokta), muaf: musterinin kendi sozleri
    boy None: cagiran sayfa sayfa olcer"""
    p, o = Pdf(yol), {}
    with pikepdf.open(yol) as k:
        o[f"{ad}: acilir, sifre yok, baslik dogru, ek dosya ve calisan kod yok"] = (
            not k.is_encrypted and duz(str(k.docinfo.get("/Title", ""))) == duz(baslik) and not {"/OpenAction", "/AA"} & set(k.Root.keys()) and not {"/JavaScript", "/EmbeddedFiles"} & set(k.Root.get("/Names", {}).keys()), str(k.docinfo.keys()))
        dis = [1 for s in k.pages for a in s.get("/Annots", []) if a.get("/A") is not None and a["/A"].get("/S") not in ("/GoTo",)]
        f = aileler(k)
    o[f"{ad}: yazi tipleri gomulu ve magazanin iki ailesinden"] = (bool(f) and all(a in YAZI and g for a, g in f), sorted(f))
    o[f"{ad}: disari giden baglanti yok"] = (not dis, len(dis))
    o[f"{ad}: sayfa sayisi ve boyu"] = (len(p.boy) == sayfa and all(boy is None or max(abs(a - b) for a, b in zip(x, boy)) <= 1.5 for x in p.boy), (len(p.boy), sorted(set(p.boy))))
    t = p.metin
    for m in muaf:
        t = re.sub(re.escape(duz(m)), " ", t, flags=re.I)
    kalan = {m.group(0) for m in ORNEK.finditer(t)} | {y for y in YASAK if y in t.casefold()} | (ORNEK_AD & set(re.findall(r"[^\W\d_]+", t.casefold())))
    o[f"{ad}: bos kalan yer, ornek ad, yasak soz yok"] = (not kalan, sorted(kalan))
    bos = [n + 1 for n, s in enumerate(p.boy) if not (np.ptp(p.resim(n, 60).reshape(-1, 3).astype(int), 0) > 40).any()]
    o[f"{ad}: bos sayfa yok"] = (not bos, bos)
    return o, p


def buyuk_resim(yol, n):
    """n. sayfanin (0'dan) en buyuk resmi, gomulu oldugu haliyle"""
    from PIL import Image
    import io
    with pikepdf.open(yol) as k:
        r = max((v for v in k.pages[n].Resources.XObject.values() if v.get("/Subtype") == "/Image"), key=lambda v: int(v.Width) * int(v.Height))
        b = io.BytesIO()
        pikepdf.PdfImage(r).extract_to(stream=b)
    return Image.open(b)
