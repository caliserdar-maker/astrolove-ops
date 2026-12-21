#!/usr/bin/env python3
"""
AstroLoveArt — Mevcut aktif 78 Couple Wall Art + 78 Couple Printable Art (156 ilan)
yeni kilitli v7 ("Two Signs, One Bond") 11'li galeri kartlarini (rank 2..12) gunceller.

Kesin Kurallar:
- Slot 1 kapak fotografi ve 6 sn video ASLA silinmez/degistirilmez.
- Once 11 yeni v7 galeri karti yuklenir, GET ile dogrulandiktan SONRA eski rank 2..N
  fotograflar silinir (sifir bos galeri riski).
- Kota guvenligi: etsy_common.KOTA_SINIRI >= 10 (sert taban).
- Canli yazim icin --confirm MEVCUT156_GALERI_V7 zorunludur.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONFIRM_TOKEN = "MEVCUT156_GALERI_V7"

ZODIAC_SIGNS: tuple[str, ...] = (
    "AQUARIUS", "ARIES", "CANCER", "CAPRICORN", "GEMINI", "LEO",
    "LIBRA", "PISCES", "SAGITTARIUS", "SCORPIO", "TAURUS", "VIRGO",
)
ALL_78_PAIRS: list[str] = [
    f"{ZODIAC_SIGNS[i]}_{ZODIAC_SIGNS[j]}"
    for i in range(len(ZODIAC_SIGNS))
    for j in range(i, len(ZODIAC_SIGNS))
]

POSTER_CARDS: list[tuple[str, str]] = [
    ("02_TASARIM_HIKAYESI.png", "The story behind the combined zodiac couple emblem design"),
    ("03_KISISELLESTIRME.png",  "Optional personalization preview comparing classic edition and custom names"),
    ("04_6_RENK.png",           "Six background color options: Midnight Blue, Deep Black, Pure White, Burgundy Night, Emerald Night, Light Cream"),
    ("05_14_POSTER_BOYUTU.png", "14 archival matte unframed poster sizes from 5x7 in to 24x36 in plus A4, A3, A2"),
    ("06_NASIL_CALISIR.png",    "How it works: choose size and color, add optional names and note, printed and shipped"),
    ("07_MIDNIGHT_BLUE.png",    "Full-page couple zodiac wall art preview in Midnight Blue"),
    ("08_DEEP_BLACK.png",       "Full-page couple zodiac wall art preview in Deep Black"),
    ("09_PURE_WHITE.png",       "Full-page couple zodiac wall art preview in Pure White"),
    ("10_BURGUNDY_NIGHT.png",   "Full-page couple zodiac wall art preview in Burgundy Night"),
    ("11_EMERALD_NIGHT.png",    "Full-page couple zodiac wall art preview in Emerald Night"),
    ("12_LIGHT_CREAM.png",      "Full-page couple zodiac wall art preview in Light Cream"),
]

DIGITAL_CARDS: list[tuple[str, str]] = [
    ("02_TASARIM_HIKAYESI.png", "The story behind the combined zodiac couple emblem design"),
    ("03_KISISELLESTIRME.png",  "Optional personalization preview comparing classic edition and custom names"),
    ("04_6_RENK.png",           "Six background color options: Midnight Blue, Deep Black, Pure White, Burgundy Night, Emerald Night, Light Cream"),
    ("05_5_BASKI_ORANI.png",    "5 high-resolution 300 DPI print-ready digital download aspect ratios"),
    ("06_NASIL_CALISIR.png",    "How it works: choose color, add optional names and note, digital files delivered in 12h"),
    ("07_MIDNIGHT_BLUE.png",    "Full-page couple zodiac printable art preview in Midnight Blue"),
    ("08_DEEP_BLACK.png",       "Full-page couple zodiac printable art preview in Deep Black"),
    ("09_PURE_WHITE.png",       "Full-page couple zodiac printable art preview in Pure White"),
    ("10_BURGUNDY_NIGHT.png",   "Full-page couple zodiac printable art preview in Burgundy Night"),
    ("11_EMERALD_NIGHT.png",    "Full-page couple zodiac printable art preview in Emerald Night"),
    ("12_LIGHT_CREAM.png",      "Full-page couple zodiac printable art preview in Light Cream"),
]

SECTION_TITLES = {
    "poster": ("couple wall art", "couple wall posters"),
    "digital": ("couple printable art", "couple digital prints"),
}


def log(msg: str) -> None:
    print(msg, flush=True)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_json(path: Path, default: Any = None) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def save_json_atomic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def unpack_dedup_zips(zips_dir: Path, unpack_dir: Path) -> None:
    unpack_dir.mkdir(parents=True, exist_ok=True)
    zfiles = sorted(zips_dir.glob("*.zip"))
    if not zfiles:
        raise SystemExit(f"HATA: {zips_dir} icinde ZIP bulunamadi.")
    for zp in zfiles:
        with zipfile.ZipFile(zp, "r") as zf:
            zf.extractall(unpack_dir)
    log(f"Acilan ZIP sayisi: {len(zfiles)} -> {unpack_dir}")


def resolve_card_path(unpack_dir: Path, mode: str, pair_id: str, fname: str) -> Path:
    if fname == "06_NASIL_CALISIR.png":
        p = unpack_dir / "global" / f"{mode}_06_NASIL_CALISIR.png"
        if p.is_file():
            return p
    for sub in (mode, "shared"):
        p = unpack_dir / sub / pair_id / fname
        if p.is_file():
            return p
    raise FileNotFoundError(f"Kart bulunamadi: mode={mode} pair={pair_id} file={fname}")


def parse_manifest_ids(manifest_path: Path) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {"poster": {}, "digital": {}}
    if not manifest_path.is_file():
        return out
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    for m in ("poster", "digital"):
        if isinstance(data.get(m), dict):
            for k, v in data[m].items():
                if v:
                    out[m][k.upper()] = int(v)
    return out


def load_etsy_client(repo_ops: Path | None):
    candidates = []
    if repo_ops:
        candidates.append(repo_ops / "scripts" / "etsy")
    candidates.append(Path(__file__).resolve().parent)
    candidates.append(Path.cwd() / "scripts" / "etsy")
    for c in candidates:
        if (c / "etsy_common.py").is_file() and str(c) not in sys.path:
            sys.path.insert(0, str(c))
            break
    import etsy_common  # type: ignore

    etsy_common.KOTA_SINIRI = max(int(getattr(etsy_common, "KOTA_SINIRI", 10)), 10)
    token_file = os.environ.get("TOKEN_FILE") or "_work/ETSY_TOKEN.json"
    keystring = os.environ.get("ETSY_API_KEY", "")
    shared_secret = os.environ.get("ETSY_SHARED_SECRET", "")
    shop_id = os.environ.get("ETSY_SHOP_ID", "")
    if not shop_id:
        raise SystemExit("HATA: ETSY_SHOP_ID ortam degiskeni eksik.")

    store = etsy_common.TokenStore(token_file, keystring, shared_secret)
    if store.needs_refresh():
        store.refresh()
    api = etsy_common.Etsy(store)
    return etsy_common, api, shop_id


def update_listing_gallery(api: Any, shop_id: str, listing_id: int, mode: str,
                           pair_id: str, unpack_dir: Path) -> dict[str, Any]:
    s1, s2 = [p.title() for p in pair_id.split("_", 1)]
    cards = POSTER_CARDS if mode == "poster" else DIGITAL_CARDS

    before = api.get(f"/listings/{listing_id}", params={"includes": "images"})
    old_imgs = before.get("images") or []
    old_rank2_plus = [int(im["listing_image_id"]) for im in old_imgs if int(im.get("rank", 99)) >= 2 and im.get("listing_image_id")]
    cover_ids = [int(im["listing_image_id"]) for im in old_imgs if int(im.get("rank", 99)) == 1 and im.get("listing_image_id")]
    if not cover_ids:
        raise RuntimeError(f"Listing {listing_id} ({pair_id}) rank=1 kapak bulunamadi!")

    new_ids: list[int] = []
    for idx, (fname, alt_base) in enumerate(cards, start=2):
        fpath = resolve_card_path(unpack_dir, mode, pair_id, fname)
        alt_text = f"{s1} and {s2} {alt_base}"[:250]
        with fpath.open("rb") as fh:
            resp = api.post_file(
                f"/shops/{shop_id}/listings/{listing_id}/images",
                files={"image": (fpath.name, fh, "image/png")},
                data={"rank": str(idx), "alt_text": alt_text},
                tekrar=1,
            )
        new_ids.append(int(resp["listing_image_id"]))

    # Verify all 11 uploaded before deleting old ones
    mid = api.get(f"/listings/{listing_id}", params={"includes": "images"})
    mid_ids = {int(im["listing_image_id"]) for im in (mid.get("images") or []) if im.get("listing_image_id")}
    if not set(new_ids).issubset(mid_ids):
        raise RuntimeError(f"Yeni kartlar dogrulanamadi ({listing_id}); eski fotograflar korundu.")

    deleted = 0
    for old_id in old_rank2_plus:
        if old_id in new_ids or old_id in cover_ids:
            continue
        api.delete(f"/shops/{shop_id}/listings/{listing_id}/images/{old_id}", ok404=True)
        deleted += 1

    return {
        "mode": mode,
        "pair_id": pair_id,
        "listing_id": listing_id,
        "uploaded": len(new_ids),
        "deleted": deleted,
        "color_image_ids": {
            "Midnight Blue":  new_ids[5],
            "Deep Black":     new_ids[6],
            "Pure White":     new_ids[7],
            "Burgundy Night": new_ids[8],
            "Emerald Night":  new_ids[9],
            "Light Cream":    new_ids[10],
        },
        "updated_at": utc_now_iso(),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("poster", "digital", "both"), default="both")
    ap.add_argument("--zips-dir", required=True)
    ap.add_argument("--unpack-dir", default="_work/unpacked_v7")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--state-file", default="_out/mevcut_156_galeri_v7_durum.json")
    ap.add_argument("--report-file", default="_out/mevcut_156_galeri_v7_rapor.json")
    ap.add_argument("--repo-ops", default=".")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--pair", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--confirm", default="")
    args = ap.parse_args()

    unpack_dir = Path(args.unpack_dir)
    unpack_dedup_zips(Path(args.zips_dir), unpack_dir)

    manifest_ids = parse_manifest_ids(Path(args.manifest))
    modes = ["poster", "digital"] if args.mode == "both" else [args.mode]
    pairs = [args.pair.upper()] if args.pair else list(ALL_78_PAIRS)

    state_path = Path(args.state_file)
    state = load_json(state_path, default={"updated": {}, "updated_at": None})
    done = set((state.get("updated") or {}).keys())

    todo = [(m, p) for m in modes for p in pairs if f"{m}:{p}" not in done]
    if args.limit and args.limit > 0:
        todo = todo[: args.limit]

    log(f"Mod={args.mode} | dry_run={args.dry_run} | kalan={len(todo)}")

    # Pre-flight verify all files exist
    for m, p in todo:
        cards = POSTER_CARDS if m == "poster" else DIGITAL_CARDS
        for fname, _ in cards:
            resolve_card_path(unpack_dir, m, p, fname)

    if args.dry_run:
        log(f"[DRY-RUN OK] {len(todo)} ilan x 11 kart dogrulandi.")
        save_json_atomic(Path(args.report_file), {"dry_run": True, "checked": len(todo), "at": utc_now_iso()})
        return 0

    if args.confirm != CONFIRM_TOKEN:
        raise SystemExit(f"DUR: --confirm {CONFIRM_TOKEN} zorunlu.")

    _, api, shop_id = load_etsy_client(Path(args.repo_ops))
    ok_cnt, err_cnt = 0, 0
    errors = []
    for i, (m, p) in enumerate(todo, 1):
        lid = manifest_ids.get(m, {}).get(p)
        if not lid:
            err_cnt += 1
            errors.append(f"{m}:{p} listing_id yok")
            continue
        try:
            res = update_listing_gallery(api, shop_id, lid, m, p, unpack_dir)
            state.setdefault("updated", {})[f"{m}:{p}"] = res
            state["updated_at"] = utc_now_iso()
            save_json_atomic(state_path, state)
            ok_cnt += 1
            log(f"[OK {i}/{len(todo)}] {m.upper():7s} {p} -> {lid} | +{res['uploaded']} -{res['deleted']}")
        except Exception as exc:
            err_cnt += 1
            errors.append(f"{m}:{p} ({lid}): {exc}")
            log(f"[HATA {i}/{len(todo)}] {m.upper():7s} {p} -> {exc}")
            if "kota" in str(exc).lower() or "429" in str(exc):
                break

    save_json_atomic(Path(args.report_file), {"ok": ok_cnt, "err": err_cnt, "errors": errors, "at": utc_now_iso()})
    log(f"Tamamlandi: guncellenen={ok_cnt}, hata={err_cnt}")
    return 0 if err_cnt == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
