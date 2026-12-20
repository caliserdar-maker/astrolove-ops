#!/usr/bin/env python3
"""
AstroLoveArt — Mevcut aktif Couple Wall Posters (78) + Couple Digital Prints (78)
ilanlarinin YALNIZCA 1. sira kapak gorselini (rank=1) ve 6 sn videosunu yeniler.

Kesin Koruma Kurallari:
- state, title, description, price, tags, inventory, personalization ve 2..N arasi
  diger fotograflara ASLA dokunmaz (hicbir PATCH / PUT / inventory / pers cagrisi YOK).
- Kapaksiz kalma onlemi: ONCE yeni kapak gorseli rank=1 olarak yuklenir, GET ile
  yuklendigi dogrulandiktan SONRA eski rank=1 gorsel(ler)i silinir.
- Videosuz kalma onlemi: ONCE yeni 6 sn video yuklenir, GET ile yuklendigi
  dogrulandiktan SONRA eski video(lar) silinir.
- Kota guvenligi: etsy_common.KOTA_SINIRI >= 10 (sert taban).
- Canli yazim icin --confirm MEVCUT156_GUNCELLE zorunludur.

Ornek kullanim:
  python3 mevcut_156_kapak_video_guncelle.py --dry-run --mode both --limit 0
  python3 mevcut_156_kapak_video_guncelle.py --mode poster --pair VIRGO_VIRGO --limit 1 --confirm MEVCUT156_GUNCELLE
  python3 mevcut_156_kapak_video_guncelle.py --mode both --limit 0 --confirm MEVCUT156_GUNCELLE
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ----------------------------- Sabitler & Kilitler -----------------------------
CONFIRM_TOKEN = "MEVCUT156_GUNCELLE"
MAX_VIDEO_MIB = 5.90
MAX_VIDEO_BYTES = int(MAX_VIDEO_MIB * 1024 * 1024)  # 6,186,598 bytes
MAX_ALT_LEN = 250
ESTIMATED_CALLS_PER_LISTING = 7  # 1 GET + 1 POST img + 1 GET + 1 DEL img + 1 POST vid + 1 GET + 1 DEL vid

ZODIAC_SIGNS: tuple[str, ...] = (
    "AQUARIUS",
    "ARIES",
    "CANCER",
    "CAPRICORN",
    "GEMINI",
    "LEO",
    "LIBRA",
    "PISCES",
    "SAGITTARIUS",
    "SCORPIO",
    "TAURUS",
    "VIRGO",
)

ALL_78_PAIRS: list[str] = [
    f"{ZODIAC_SIGNS[i]}_{ZODIAC_SIGNS[j]}"
    for i in range(len(ZODIAC_SIGNS))
    for j in range(i, len(ZODIAC_SIGNS))
]

DEFAULT_MEDIA_DIRS: list[str] = [
    "/working_dir/c_c46856be387f6fa6/cikti_poster_1_39",
    "/working_dir/c_c2c4b7c844d6e117/poster_40_78",
    "/working_dir/c_7e91b01546d15194/cikti_digital_1_39",
    "/working_dir/c_1f9b13c2fbaa5d81/cikti_digital_40_78",
]

DEFAULT_POSTER_IDS_FILE = "/working_dir/c_b0438830cd251a01/poster_78_ids_20261220.json"

MODE_CONFIG: dict[str, dict[str, str]] = {
    "poster": {
        "prefix": "POSTER",
        "section_title": "Couple Wall Posters",
        "label": "Couple Wall Poster",
    },
    "digital": {
        "prefix": "DIGITAL",
        "section_title": "Couple Digital Prints",
        "label": "Couple Digital Print",
    },
}


# ----------------------------- Yardimcilar -----------------------------
def log(msg: str) -> None:
    print(msg, flush=True)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json_atomic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def normalize_pair(pair_id: str) -> str:
    parts = [p.strip().upper() for p in pair_id.strip().split("_") if p.strip()]
    if len(parts) != 2:
        return pair_id.strip().upper()
    return "_".join(sorted(parts))


def pair_to_pretty(pair_id: str) -> tuple[str, str]:
    s1, s2 = pair_id.split("_", 1)
    return s1.title(), s2.title()


def build_alt_text(mode: str, pair_id: str) -> str:
    s1, s2 = pair_to_pretty(pair_id)
    if mode == "poster":
        text = (
            f"{s1} and {s2} zodiac couple compatibility wall poster print with custom names "
            "and original AstroLoveArt celestial symbol"
        )
    else:
        text = (
            f"{s1} and {s2} zodiac couple compatibility printable digital download with custom names "
            "and original AstroLoveArt celestial symbol"
        )
    return text[:MAX_ALT_LEN]


def expected_filenames(mode: str, pair_id: str) -> tuple[str, str]:
    prefix = MODE_CONFIG[mode]["prefix"]
    cover_name = f"{prefix}_KAPAK_{pair_id}_1200x1200.png"
    video_name = f"{prefix}_VIDEO_{pair_id}_1080x1080_6s.mp4"
    return cover_name, video_name


def find_file(filename: str, media_dirs: list[Path]) -> Path | None:
    for d in media_dirs:
        cand = d / filename
        if cand.is_file():
            return cand
        # Alt klasorlerde (or. poster/ ve digital/) varsa tara
        for sub in ("poster", "digital", "media", "kapak", "video"):
            cand_sub = d / sub / filename
            if cand_sub.is_file():
                return cand_sub
    return None


def parse_manifest_ids(manifest_path: Path | None) -> dict[str, dict[str, int]]:
    """
    Esnek manifest JSON okuyucu -> {"poster": {PAIR: listing_id}, "digital": {PAIR: listing_id}}.
    Desteklenen bicimler:
      1) {"poster": {"AQUARIUS_ARIES": "123", ...}, "digital": {...}}
      2) {"listings": [{"mode": "poster", "pair_id": "AQUARIUS_ARIES", "listing_id": 123}, ...]}
      3) {"AQUARIUS_ARIES": "123", ...} (duz poster haritasi — poster_78_ids_20261220.json gibi)
    """
    out: dict[str, dict[str, int]] = {"poster": {}, "digital": {}}
    if manifest_path is None or not manifest_path.is_file():
        return out
    raw = load_json(manifest_path, default={})
    if not isinstance(raw, dict):
        return out

    # Bicim 1: poster / digital anahtarlari
    if "poster" in raw or "digital" in raw:
        for m in ("poster", "digital"):
            block = raw.get(m)
            if isinstance(block, dict):
                for k, v in block.items():
                    if v is not None and str(v).isdigit():
                        out[m][normalize_pair(str(k))] = int(v)
        return out

    # Bicim 2: listings dizisi
    if isinstance(raw.get("listings"), list):
        for row in raw["listings"]:
            if not isinstance(row, dict):
                continue
            m = str(row.get("mode") or row.get("type") or "").strip().lower()
            if m not in ("poster", "digital"):
                continue
            pid = row.get("pair_id") or row.get("pair")
            lid = row.get("listing_id")
            if pid and lid is not None and str(lid).isdigit():
                out[m][normalize_pair(str(pid))] = int(lid)
        return out

    # Bicim 3: duz harita (varsayilan poster)
    if all(isinstance(v, (int, str)) and str(v).isdigit() for v in raw.values() if v is not None):
        target_mode = "digital" if "digital" in manifest_path.name.lower() or "dijital" in manifest_path.name.lower() else "poster"
        for k, v in raw.items():
            if v is not None and str(v).isdigit():
                out[target_mode][normalize_pair(str(k))] = int(v)
    return out


# ----------------------------- Yerel Dogrulama -----------------------------
def validate_item(
    mode: str,
    pair_id: str,
    media_dirs: list[Path],
) -> tuple[Path | None, Path | None, str, list[str]]:
    errors: list[str] = []
    cover_name, video_name = expected_filenames(mode, pair_id)
    cover_path = find_file(cover_name, media_dirs)
    video_path = find_file(video_name, media_dirs)
    alt_text = build_alt_text(mode, pair_id)

    if cover_path is None:
        errors.append(f"[{mode}] {pair_id}: kapak eksik: {cover_name}")
    elif cover_path.stat().st_size <= 0:
        errors.append(f"[{mode}] {pair_id}: kapak bos (0 bayt): {cover_path}")

    if video_path is None:
        errors.append(f"[{mode}] {pair_id}: video eksik: {video_name}")
    else:
        vsize = video_path.stat().st_size
        if vsize <= 0:
            errors.append(f"[{mode}] {pair_id}: video bos (0 bayt): {video_path}")
        elif vsize > MAX_VIDEO_BYTES:
            errors.append(
                f"[{mode}] {pair_id}: video boyutu {vsize / (1024 * 1024):.3f} MiB > {MAX_VIDEO_MIB} MiB"
            )

    if not alt_text or len(alt_text) > MAX_ALT_LEN:
        errors.append(f"[{mode}] {pair_id}: alt_text uzunlugu gecersiz ({len(alt_text)})")

    return cover_path, video_path, alt_text, errors


# ----------------------------- Canli Etsy Istemci Yardimcilari -----------------------------
def load_etsy_client(repo_ops: Path | None) -> tuple[Any, Any, str]:
    """Repo'daki mevcut etsy_common.py istemcisini yukler (yalniz canli modda)."""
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

    # Sert kota tabani: en az 10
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


def resolve_pair_from_title(title: str) -> str | None:
    low = title.lower()
    found: list[str] = []
    for sign in ZODIAC_SIGNS:
        s_low = sign.lower()
        # Tekil burc adi sinirli arama
        count = low.count(s_low)
        if count >= 2:
            return f"{sign}_{sign}"
        if count == 1:
            found.append(sign)
    if len(found) == 2:
        return normalize_pair(f"{found[0]}_{found[1]}")
    if len(found) == 1:
        return f"{found[0]}_{found[0]}"
    return None


def fetch_active_section_listings(api: Any, shop_id: str, mode: str) -> dict[str, int]:
    """Magazadaki aktif ilanlardan ilgili section icin {PAIR_ID: listing_id} haritasi cikarir."""
    section_title = MODE_CONFIG[mode]["section_title"].strip().lower()
    sections_resp = api.get(f"/shops/{shop_id}/sections")
    target_section_id: int | None = None
    for sec in sections_resp.get("results") or []:
        if str(sec.get("title", "")).strip().lower() == section_title:
            target_section_id = int(sec["shop_section_id"])
            break

    if target_section_id is None:
        log(f"  [UYARI] Shop section bulunamadi: '{MODE_CONFIG[mode]['section_title']}'")
        return {}

    found: dict[str, int] = {}
    offset = 0
    while True:
        resp = api.get(
            f"/shops/{shop_id}/listings",
            params={"state": "active", "limit": 100, "offset": offset},
        )
        rows = resp.get("results") or []
        for row in rows:
            if int(row.get("shop_section_id") or 0) != target_section_id:
                continue
            lid = row.get("listing_id")
            pair_id = resolve_pair_from_title(str(row.get("title", "")))
            if lid and pair_id:
                found[pair_id] = int(lid)
        if len(rows) < 100:
            break
        offset += 100
    return found


def replace_cover_and_video(
    api: Any,
    shop_id: str,
    listing_id: int,
    mode: str,
    pair_id: str,
    cover_path: Path,
    video_path: Path,
    alt_text: str,
    skip_video: bool = False,
) -> dict[str, Any]:
    """
    Mevcut aktif ilanin YALNIZCA rank=1 kapak gorselini ve videosunu degistirir.
    Once yeniyi yukler, GET ile varligini dogrular, SONRA eskiyi siler.
    Baska hicbir alana (state, title, description, price, tags, inventory,
    personalization, rank 2..N gorseller) ASLA dokunmaz.
    """
    api.kota_kapisi(f"[{mode}] {pair_id} ({listing_id}) kapak+video")

    before = api.get(f"/listings/{listing_id}", params={"includes": "images,videos"})
    state_before = str(before.get("state", ""))
    if state_before != "active":
        raise SystemExit(
            f"DUR: [{mode}] {pair_id} listing_id={listing_id} state={state_before!r} != 'active'"
        )

    before_images = before.get("images") or []
    old_cover_ids = [
        int(im["listing_image_id"])
        for im in before_images
        if int(im.get("rank") or 0) == 1 and im.get("listing_image_id")
    ]
    old_other_image_ids = {
        int(im["listing_image_id"])
        for im in before_images
        if int(im.get("rank") or 0) != 1 and im.get("listing_image_id")
    }
    old_video_ids = [
        int(v["video_id"])
        for v in (before.get("videos") or [])
        if v.get("video_id")
    ]

    # 1) Yeni kapak gorselini rank=1 olarak yukle
    with open(cover_path, "rb") as fh:
        img_resp = api.post_file(
            f"/shops/{shop_id}/listings/{listing_id}/images",
            files={"image": (cover_path.name, fh, "image/png")},
            data={"rank": "1", "alt_text": alt_text},
            tekrar=1,
        )
    new_image_id = int(img_resp["listing_image_id"])

    # Yukleme dogrulamasi (GET) — dogrulanmadan eski kapak ASLA silinmez
    mid_img = api.get(f"/listings/{listing_id}", params={"includes": "images"})
    mid_image_ids = {
        int(im["listing_image_id"])
        for im in (mid_img.get("images") or [])
        if im.get("listing_image_id")
    }
    if new_image_id not in mid_image_ids:
        raise SystemExit(
            f"DUR: Yeni kapak dogrulanamadi ({listing_id}, image_id={new_image_id}); eski kapak KORUNDU."
        )

    deleted_cover_ids: list[int] = []
    for old_id in old_cover_ids:
        if old_id == new_image_id:
            continue
        api.delete(f"/shops/{shop_id}/listings/{listing_id}/images/{old_id}", ok404=True)
        deleted_cover_ids.append(old_id)

    # 2) Yeni 6 sn videoyu yukle (eski video once korunur)
    new_video_id: int | None = None
    deleted_video_ids: list[int] = []
    if not skip_video:
        with open(video_path, "rb") as fh:
            vid_resp = api.post_file(
                f"/shops/{shop_id}/listings/{listing_id}/videos",
                files={"video": (video_path.name, fh, "video/mp4")},
                data={"name": video_path.name},
                tekrar=1,
            )
        new_video_id = int(vid_resp["video_id"])

        # Yukleme dogrulamasi (GET) — dogrulanmadan eski video ASLA silinmez
        mid_vid = api.get(f"/listings/{listing_id}", params={"includes": "videos"})
        mid_video_ids = {
            int(v["video_id"])
            for v in (mid_vid.get("videos") or [])
            if v.get("video_id")
        }
        if new_video_id not in mid_video_ids:
            raise SystemExit(
                f"DUR: Yeni video dogrulanamadi ({listing_id}, video_id={new_video_id}); eski video KORUNDU."
            )

        for old_vid in old_video_ids:
            if old_vid == new_video_id:
                continue
            api.delete(f"/shops/{shop_id}/listings/{listing_id}/videos/{old_vid}", ok404=True)
            deleted_video_ids.append(old_vid)

    # 3) Son durum dogrulamasi (yalniz GET)
    after = api.get(f"/listings/{listing_id}", params={"includes": "images,videos"})
    state_after = str(after.get("state", ""))
    after_image_ids = {
        int(im["listing_image_id"])
        for im in (after.get("images") or [])
        if im.get("listing_image_id")
    }
    after_video_ids = {
        int(v["video_id"])
        for v in (after.get("videos") or [])
        if v.get("video_id")
    }
    preserved_others = old_other_image_ids.issubset(after_image_ids)
    if state_after != "active":
        raise SystemExit(f"DUR: Guvenlik ihlali! {listing_id} state={state_after!r} != 'active'")
    if new_image_id not in after_image_ids:
        raise SystemExit(f"DUR: Son kontrolde yeni kapak bulunamadi: {listing_id} / {new_image_id}")
    if not preserved_others:
        log(f"  [UYARI] {listing_id}: bazi rank!=1 gorsel ID'leri degismis olabilir, kontrol et.")
    if not skip_video and new_video_id is not None and new_video_id not in after_video_ids:
        raise SystemExit(f"DUR: Son kontrolde yeni video bulunamadi: {listing_id} / {new_video_id}")

    return {
        "mode": mode,
        "pair_id": pair_id,
        "listing_id": listing_id,
        "state": state_after,
        "new_image_id": new_image_id,
        "deleted_cover_ids": deleted_cover_ids,
        "other_images_preserved": preserved_others,
        "images_total": len(after.get("images") or []),
        "new_video_id": new_video_id,
        "deleted_video_ids": deleted_video_ids,
        "videos_total": len(after.get("videos") or []),
        "updated_at": utc_now_iso(),
    }


# ----------------------------- CLI -----------------------------
def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="AstroLoveArt mevcut 78 Poster + 78 Dijital ilan kapak (rank=1) ve video guncelleyici"
    )
    ap.add_argument(
        "--mode",
        choices=("poster", "digital", "both"),
        default="both",
        help="Hedef ilan grubu: poster, digital veya both (varsayilan: both)",
    )
    ap.add_argument(
        "--manifest",
        default="",
        help="Opsiyonel listing_id manifest JSON yolu (yoksa canli section taramasi yapilir)",
    )
    ap.add_argument(
        "--media-dir",
        action="append",
        default=[],
        help="Kapak ve video arama klasoru (birden fazla verilebilir)",
    )
    ap.add_argument("--repo-ops", default="", help="repo_ops kok dizini (etsy_common.py icin)")
    ap.add_argument("--state-file", default="mevcut_156_durum.json", help="Idempotent durum JSON dosyasi")
    ap.add_argument("--report-file", default="mevcut_156_rapor.json", help="Kuru/canli kosu rapor JSON dosyasi")
    ap.add_argument("--dry-run", action="store_true", help="Etsy'ye hicbir istek atmadan yerel dogrulama yap")
    ap.add_argument("--limit", type=int, default=0, help="En fazla kac ilan islensin (0 = hepsi)")
    ap.add_argument("--pair", default="", help="Yalniz tek cift isle (or. VIRGO_VIRGO)")
    ap.add_argument("--skip-video", action="store_true", help="Video guncellemesini atla (yalniz kapak)")
    ap.add_argument("--confirm", default="", help=f"Canli guncelleme icin tam olarak {CONFIRM_TOKEN}")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    modes = ["poster", "digital"] if args.mode == "both" else [args.mode]

    # Medya dizinleri
    media_dirs = [Path(d) for d in args.media_dir] if args.media_dir else [
        Path(d) for d in DEFAULT_MEDIA_DIRS if Path(d).is_dir()
    ]
    if not media_dirs:
        media_dirs = [Path(".")]

    # Manifest & varsayilan poster listing ID'leri
    manifest_ids: dict[str, dict[str, int]] = {"poster": {}, "digital": {}}
    if args.manifest:
        mpath = Path(args.manifest)
        if mpath.is_file():
            manifest_ids = parse_manifest_ids(mpath)
        else:
            log(f"[UYARI] Manifest dosyasi bulunamadi: {mpath} (canli modda section taramasi kullanilacak)")
    if not manifest_ids["poster"] and Path(DEFAULT_POSTER_IDS_FILE).is_file():
        poster_defaults = parse_manifest_ids(Path(DEFAULT_POSTER_IDS_FILE))
        manifest_ids["poster"] = poster_defaults["poster"]

    # Hedef cift listesi
    pairs = list(ALL_78_PAIRS)
    if args.pair:
        target_pair = normalize_pair(args.pair)
        if target_pair not in ALL_78_PAIRS:
            raise SystemExit(f"HATA: Gecersiz cift: {args.pair!r} (normalize: {target_pair!r})")
        pairs = [target_pair]

    state_path = Path(args.state_file)
    state: dict[str, Any] = load_json(state_path, default={"updated": {}, "updated_at": None})
    already_done = set((state.get("updated") or {}).keys())

    # Is plani: [(mode, pair_id), ...]
    all_targets: list[tuple[str, str]] = []
    for m in modes:
        for p in pairs:
            key = f"{m}:{p}"
            if key not in already_done:
                all_targets.append((m, p))

    todo = all_targets[: args.limit] if args.limit and args.limit > 0 else all_targets

    log(f"Mod: {args.mode} | dry_run={args.dry_run} | toplam_hedef={len(all_targets)} | bu_kosu={len(todo)}")
    log(f"Medya dizinleri: {', '.join(str(d) for d in media_dirs)}")

    if not args.dry_run and args.confirm != CONFIRM_TOKEN:
        raise SystemExit(
            f"DUR: Canli guncelleme icin --confirm {CONFIRM_TOKEN} zorunlu. "
            "Yerel test icin --dry-run kullan."
        )

    # 1) Yerel pre-flight dogrulama
    plans: list[tuple[str, str, Path | None, Path | None, str, int | None]] = []
    all_errors: list[str] = []
    max_video_mib_seen = 0.0
    for m, p in todo:
        cover_path, video_path, alt_text, errs = validate_item(m, p, media_dirs)
        all_errors.extend(errs)
        if video_path and video_path.is_file():
            vmib = video_path.stat().st_size / (1024 * 1024)
            if vmib > max_video_mib_seen:
                max_video_mib_seen = vmib
        lid = manifest_ids.get(m, {}).get(p)
        plans.append((m, p, cover_path, video_path, alt_text, lid))

    if all_errors:
        log(f"HATA: {len(all_errors)} dogrulama hatasi:")
        for e in all_errors[:30]:
            log(f"  - {e}")
        return 1

    # 2) Dry-run raporu
    if args.dry_run:
        items_out = []
        poster_ok = 0
        digital_ok = 0
        for m, p, cover_path, video_path, alt_text, lid in plans:
            assert cover_path is not None and video_path is not None
            vmib = video_path.stat().st_size / (1024 * 1024)
            if m == "poster":
                poster_ok += 1
            else:
                digital_ok += 1
            items_out.append(
                {
                    "mode": m,
                    "pair_id": p,
                    "listing_id_from_manifest": lid,
                    "cover_file": cover_path.name,
                    "cover_bytes": cover_path.stat().st_size,
                    "video_file": video_path.name,
                    "video_mib": round(vmib, 4),
                    "alt_text": alt_text,
                }
            )
        report = {
            "run_mode": "dry-run",
            "mode_arg": args.mode,
            "generated_at": utc_now_iso(),
            "checked_count": len(items_out),
            "poster_count": poster_ok,
            "digital_count": digital_ok,
            "max_video_mib": round(max_video_mib_seen, 4),
            "limit_video_mib": MAX_VIDEO_MIB,
            "estimated_api_calls": len(items_out) * ESTIMATED_CALLS_PER_LISTING,
            "errors": [],
            "items": items_out,
        }
        save_json_atomic(Path(args.report_file), report)
        log(
            f"[DRY-RUN OK] {len(items_out)}/{len(todo)} dogrulandi "
            f"(poster={poster_ok}, digital={digital_ok}, max_video={max_video_mib_seen:.3f} MiB <= {MAX_VIDEO_MIB:.2f} MiB, 0 hata). "
            f"Rapor: {args.report_file}"
        )
        return 0

    # 3) Canli guncelleme modu (Yalniz --confirm MEVCUT156_GUNCELLE ile)
    repo_ops = Path(args.repo_ops) if args.repo_ops else None
    _, api, shop_id = load_etsy_client(repo_ops)

    # Eksik listing_id varsa aktif shop section'lardan tamamla
    for m in modes:
        missing = [p for mm, p, *_ in plans if mm == m and not manifest_ids.get(m, {}).get(p)]
        if missing:
            log(f"Canli section taramasi yapiliyor: {MODE_CONFIG[m]['section_title']} ({len(missing)} eksik ID)")
            live_map = fetch_active_section_listings(api, shop_id, m)
            for p, lid in live_map.items():
                manifest_ids[m].setdefault(p, lid)

    results = []
    failed = []
    for idx, (m, p, cover_path, video_path, alt_text, _) in enumerate(plans, 1):
        assert cover_path is not None and video_path is not None
        lid = manifest_ids.get(m, {}).get(p)
        if not lid:
            err_msg = f"[{m}] {p}: listing_id bulunamadi (manifest veya aktif section taramasi)"
            log(f"  [HATA {idx}/{len(plans)}] {err_msg}")
            failed.append({"mode": m, "pair_id": p, "error": err_msg})
            continue
        try:
            res = replace_cover_and_video(
                api=api,
                shop_id=shop_id,
                listing_id=lid,
                mode=m,
                pair_id=p,
                cover_path=cover_path,
                video_path=video_path,
                alt_text=alt_text,
                skip_video=args.skip_video,
            )
            key = f"{m}:{p}"
            state.setdefault("updated", {})[key] = res
            state["updated_at"] = utc_now_iso()
            save_json_atomic(state_path, state)
            results.append(res)
            log(
                f"  [OK {idx}/{len(plans)}] {key} -> listing_id={lid} | "
                f"new_img={res['new_image_id']} (del={res['deleted_cover_ids']}) | "
                f"new_vid={res['new_video_id']} (del={res['deleted_video_ids']})"
            )
            time.sleep(0.4)
        except Exception as exc:
            err_msg = str(exc)
            log(f"  [HATA {idx}/{len(plans)}] {m}:{p} ({lid}) | {err_msg}")
            failed.append({"mode": m, "pair_id": p, "listing_id": lid, "error": err_msg})

    report = {
        "run_mode": "live-cover-video-only",
        "mode_arg": args.mode,
        "generated_at": utc_now_iso(),
        "updated_count": len(results),
        "failed_count": len(failed),
        "api_calls": getattr(api, "calls", None),
        "quota_remaining": getattr(api, "remaining", None),
        "results": results,
        "failed": failed,
    }
    save_json_atomic(Path(args.report_file), report)
    log(f"Tamamlandi: guncellenen={len(results)}, hata={len(failed)}. Rapor: {args.report_file}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
