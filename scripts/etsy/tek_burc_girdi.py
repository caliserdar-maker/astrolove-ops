#!/usr/bin/env python3
"""tek-burc-toplu girdileri (Drive -> kosu makinesi; Etsy'ye istek yok, SALT OKUMA). Gorseller burc basina parcalanmis bir zip'tir (GORSEL/<BURC>.parca0...: poster/01..14, dijital/01..08;
dijital 09-14 posterle ayni dosya; yukleme siniri 7 MB oldugu icin parcali). Kapaklar tek ayri paketten gelir (kapak_paketi: <BURC>/<tur>/01_KAPAK.jpg) ve burc paketindeki eski kapagin yerine gecer. Yedekler planda sabitlenen kosudan gelir. Butunluk: tek_burc_toplu.py her dosyayi sha256 ile dogrular."""
import argparse
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tek_burc_toplu as T  # noqa: E402


def paket_adi(burc):
    """Drive'daki paket adi: yeniden cizilen burcta yeni ad (Kova 30 Ara 2026: AQUARIUS_2), eski paket silinmez"""
    return T.TOPLU["gorsel_paketi"].get(burc, burc)


def birlestir(klasor, burc):
    """Parcalari sirayla ekler; ara parca eksikse DUR (sondaki eksik parca zip'i actirmaz)."""
    p = {int(x.name.rsplit("parca", 1)[1]): x for x in Path(klasor).glob(burc + ".parca*")}
    if not p or sorted(p) != list(range(len(p))):
        T.dur(f"{burc} gorsel paketi eksik: parcalar {sorted(p)}")
    z = Path(klasor, burc + ".zip")
    with z.open("wb") as f:
        for i in sorted(p):
            f.write(p[i].read_bytes())
    if not zipfile.is_zipfile(z):
        T.dur(f"{burc} gorsel paketi bozuk ya da son parcasi eksik ({len(p)} parca)")
    return z


def ac(zip_yolu, burc, medya):
    """Yalniz plandaki adlari acar; dijitalde pakette olmayan dosya posterden kopyalanir (ozet esitligi sart)."""
    P = {T.TABLO[n][1]: p["gorseller"] for n, p in T.TOPLU["ilanlar"].items() if T.TABLO[n][0] == burc}
    kl, poster = Path(medya, burc), {g["sha256"]: g["dosya"] for g in P["poster"]}
    izin = {f"{t}/{g['dosya']}" for t, L in P.items() for g in L}
    with zipfile.ZipFile(zip_yolu) as z:
        for m in z.infolist():
            if m.filename not in izin or m.file_size > 20_000_000:
                T.dur(f"{burc} paketinde beklenmeyen dosya {m.filename!r}")
            h = kl / m.filename
            h.parent.mkdir(parents=True, exist_ok=True)
            h.write_bytes(z.read(m))
    for g in P["dijital"]:
        h = kl / "dijital" / g["dosya"]
        if not h.is_file() and g["sha256"] in poster:
            h.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(kl / "poster" / poster[g["sha256"]], h)


def kapak_ac(zip_yolu, burclar, medya):
    """31 Ara 2026 kapaklari: pakette tam olarak plandaki 11 burc x 2 kapak bulunmali; yalniz kosudaki burclarin 01_KAPAK dosyasi degisir."""
    izin = {f"{T.TABLO[n][0]}/{T.TABLO[n][1]}/{p['gorseller'][0]['dosya']}": T.TABLO[n][0] for n, p in T.TOPLU["ilanlar"].items()}
    with zipfile.ZipFile(zip_yolu) as z:
        ad = [m.filename for m in z.infolist() if m.file_size <= 20_000_000]
        if sorted(ad) != sorted(izin) or len(z.infolist()) != len(ad):
            T.dur(f"kapak paketi beklenen {len(izin)} dosya degil: {sorted(set(ad) ^ set(izin))[:4]}")
        for a in ad:
            if izin[a] in burclar:
                Path(medya, a).parent.mkdir(parents=True, exist_ok=True)
                Path(medya, a).write_bytes(z.read(a))


def kopya(a, b, *ek):
    subprocess.run(["rclone", "copy", a, str(b), "-q", *ek], check=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    for x in ("mod", "grup", "uzak"):
        ap.add_argument("--" + x, required=True)
    ap.add_argument("--ilan", default="")
    ap.add_argument("--medya", default="_medya")
    ap.add_argument("--yedek", default="_yedek")
    a = ap.parse_args(argv)
    P = T.grup(a.grup, a.ilan)
    if a.mod == "yedek":
        return 0
    yok = [p["ilan"] for p in P if not p["yedek_kosu"] or not p["yedek_sha256"]]
    if yok:
        T.dur("planda yedegi sabitlenmemis ilan var: " + ", ".join(yok))
    burclar = list(dict.fromkeys(p["burc"] for p in P))
    for b in burclar:
        kopya(f"{a.uzak}/GORSEL", "_paket", "--include", f"/{paket_adi(b)}.parca*")
        ac(birlestir("_paket", paket_adi(b)), b, a.medya)
    kp = T.TOPLU["kapak_paketi"]
    kopya(f"{a.uzak}/GORSEL", "_paket", "--include", f"/{kp}.parca*")
    kapak_ac(birlestir("_paket", kp), burclar, a.medya)
    for p in P:
        kopya(f"{a.uzak}/{p['yedek_kosu']}/{p['ilan']}/YEDEK", Path(a.yedek, p["ilan"]))
    print(f"girdi: {len(P)} ilan")
    return 0


if __name__ == "__main__":
    sys.exit(main())
