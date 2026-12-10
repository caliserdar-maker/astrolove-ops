#!/usr/bin/env python3
"""camstd-taslak-yaz pilot modu: GORSEL_LISTE.csv'den YALNIZ iki pilot ilanin (camstd_taslak.PILOTLAR) dosya yollarini yazar
(rclone copy --files-from girdisi; yollar gorsel_kok'e gore). Mutlak yol, '..' ya da pilot satiri yoksa cikis 1 (indirme yok).
Kullanim: python3 -I scripts/etsy/camstd_pilot_gorsel.py <GORSEL_LISTE.csv>"""
import csv
import sys
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
from camstd_taslak import PILOTLAR  # noqa: E402


def pilot_yollar(yol):
    yollar = []
    with open(yol, encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if (r.get("sku") or "").strip() not in PILOTLAR:
                continue
            y = (r.get("yol") or "").strip().replace("\\", "/")
            p = PurePosixPath(y)
            if not y or p.is_absolute() or ".." in p.parts or ":" in y:
                raise SystemExit(f"DUR: pilot gorsel yolu gecersiz: {y!r}")
            yollar.append(y)
    if not yollar:
        raise SystemExit("DUR: GORSEL_LISTE'de pilot satiri yok")
    return sorted(set(yollar))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("kullanim: camstd_pilot_gorsel.py <GORSEL_LISTE.csv>")
    sys.stdout.buffer.write(("\n".join(pilot_yollar(sys.argv[1])) + "\n").encode("utf-8"))   # LF (rclone --files-from; CRLF yok)
