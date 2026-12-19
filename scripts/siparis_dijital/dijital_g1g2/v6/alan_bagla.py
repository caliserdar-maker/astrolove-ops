# -*- coding: utf-8 -*-
"""Bagli isim alanlari (G1-3 / G2-17): reportlab ayni adla AYRI alan sozlukleri yazar. PDF 1.7 (12.7.3.1) geregi ayni tam
nitelikli ad tek alandir; Acrobat icin dogru yapi: tek ebeveyn alan (/T, /FT, /V, /DA) + /Kids = tum widget'lar.
Bu modul to_name / from_name alanlarini bu yapiya cevirir (deterministik; ayni girdi ayni bayt)."""
import io

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject, TextStringObject

BAGLI = ("to_name", "from_name")


def bagla(veri, adlar=BAGLI):
    r = PdfReader(io.BytesIO(veri))
    if "/AcroForm" not in r.trailer["/Root"]:
        return veri
    w = PdfWriter(clone_from=r)
    af = w._root_object["/AcroForm"]
    grup, kalan = {}, ArrayObject()
    for ref in af["/Fields"]:
        o = ref.get_object()
        t = o.get("/T")
        (grup.setdefault(str(t), []).append(ref) if t in adlar else kalan.append(ref))
    for ad in adlar:
        refs = grup.get(ad)
        if not refs:
            continue
        ilk = refs[0].get_object()
        eb = DictionaryObject({NameObject("/FT"): NameObject("/Tx"), NameObject("/T"): TextStringObject(ad),
                               NameObject("/V"): TextStringObject(""), NameObject("/DA"): ilk["/DA"],
                               NameObject("/Kids"): ArrayObject()})
        if "/TU" in ilk:
            eb[NameObject("/TU")] = ilk["/TU"]
        eref = w._add_object(eb)
        for ref in refs:
            o = ref.get_object()
            for k in ("/T", "/FT", "/V", "/TU", "/Ff"):
                if k in o:
                    del o[k]
            o[NameObject("/Parent")] = eref
            eb["/Kids"].append(ref)
        kalan.append(eref)
    af[NameObject("/Fields")] = kalan
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()
