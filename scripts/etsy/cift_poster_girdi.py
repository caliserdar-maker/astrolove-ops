#!/usr/bin/env python3
"""cift-poster-toplu girdileri (Drive -> kosu makinesi; Etsy'ye istek yok, SALT OKUMA). Gorseller grup basina tek tar'in parcalaridir (GORSEL_<grup>/PAKET.parca000...),
yedekler planda sabitlenen kosudan gelir. Butunluk: cift_poster_toplu.py her dosyayi sha256 ile dogrular."""
import argparse
import json
import subprocess
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cift_poster_toplu as T  # noqa: E402


def ac(parca, medya):
    """Parcalari birlestirir, yalniz plandaki adlari acar."""
    p = sorted(Path(parca).glob("PAKET.parca*"))
    if not p or [x.name for x in p] != [f"PAKET.parca{i:03d}" for i in range(len(p))]:
        T.dur(f"gorsel paketi eksik: {len(p)} parca")
    tar, izin = Path(parca, "PAKET.tar"), {f"{c}/{g['dosya']}" for c in T.TOPLU["gorsel_sha"] for g in T.TOPLU["gorseller"]}
    with tar.open("wb") as f:
        for x in p:
            f.write(x.read_bytes())
            x.unlink()
    with tarfile.open(tar) as t:
        for m in t:
            if not m.isfile() or m.name not in izin:
                T.dur(f"pakette beklenmeyen dosya {m.name!r}")
            h = Path(medya, m.name)
            h.parent.mkdir(parents=True, exist_ok=True)
            h.write_bytes(t.extractfile(m).read())
    tar.unlink()


def kopya(a, b):
    subprocess.run(["rclone", "copy", a, str(b), "-q"], check=True)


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
    if any(not p["yedek_kosu"] or not p["yedek_sha256"] for p in P):
        T.dur("planda yedegi sabitlenmemis ilan var: " + ", ".join(p["cift"] for p in P if not p["yedek_sha256"]))
    kopya(f"{a.uzak}/GORSEL_{T.TOPLU['gorsel_klasoru'].get(a.grup, a.grup)}", "_paket")
    ac("_paket", a.medya)
    hk = json.loads(Path(__file__).with_name("kapak_hediye.json").read_text(encoding="utf-8"))["yeni_klasor"]
    for p in P:                                          # hediye yazili kapagi canlida olan cift (kapak_hediye.py --mod esitle): paketteki eski kapagin yerine
        if p["cift"] in T.TOPLU["hediye_kapak"]:
            subprocess.run(["rclone", "copyto", f"{a.uzak.rsplit('/', 1)[0]}/KAPAK_HEDIYE/{hk}/{p['cift']}_01_KAPAK_HEDIYE.jpg", str(Path(a.medya, p["cift"], "01_KAPAK.jpg")), "-q"], check=True)
    for p in P:
        kopya(f"{a.uzak}/{p['yedek_kosu']}/{p['ilan']}/YEDEK", Path(a.yedek, p["ilan"]))
    print(f"girdi: {len(P)} ilan")
    return 0


if __name__ == "__main__":
    sys.exit(main())
