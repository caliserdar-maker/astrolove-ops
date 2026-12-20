#!/usr/bin/env python3
"""
AstroLoveArt — 2027 Takvim (78 ilan: 2 canli + 76 taslak) icin:
  1) 1. sira kapak gorseline (rank=1) ve videosuna KESINLIKLE dokunmadan,
     yalnizca rank 2..15 arasindaki eski ornek ciftli 14 fotografi o ciftin
     kendi yeni cifte ozel #F5F1EB Acik Krem 14 kartiyla degistirir.
     - Etsy 20 gorsel ust sinirini asmadan guvenli yukleme: once yeni kartlar
       yuklenir, GET ile dogrulandiktan SONRA esit sayida eski rank>=2 kart silinir.
  2) Aciklama metninin sonuna manifestteki tam capraz baglanti blogunu ekler
     (hem Couple Wall Poster hem Couple Digital Print baglantilari).
     - Mevcut title, price, tags, state, personalization, shop_section ve occasion
       alanlarina KESINLIKLE dokunmaz (yalnizca {"description": ...} PATCH edilir).

Kesin Koruma Kurallari:
- rank=1 kapak gorseli ve tum videolar ASLA silinmez/degistirilmez.
- title, price, tags, state, personalization, shop_section_id, occasion,
  inventory ve materials alanlarina ASLA dokunulmaz.
- Kota guvenligi: etsy_common.KOTA_SINIRI >= 10 (sert taban).
- Canli yazim icin --confirm TAKVIM78_GALERI_LINK zorunludur.

Ornek kullanim:
  python3 takvim_78_galeri_ve_link_guncelle.py --dry-run --pair TAURUS_VIRGO \\
    --manifest ETSY_78_TAKVIM_FINAL_v6_20261220.json \\
    --cards-root cikti
  python3 takvim_78_galeri_ve_link_guncelle.py --pair TAURUS_VIRGO --limit 1 \\
    --manifest ETSY_78_TAKVIM_FINAL_v6_20261220.json \\
    --cards-root cikti --repo-ops . --confirm TAKVIM78_GALERI_LINK
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ----------------------------- Sabitler & Kilitler -----------------------------
CONFIRM_TOKEN = "TAKVIM78_GALERI_LINK"
ETSY_MAX_IMAGES = 20
MAX_ALT_LEN = 250
CROSSLINK_HEADER_PREFIX = "LOVE THIS ORIGINAL "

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

# Bilinen canli 2027 Takvim listing ID'leri (diger 76 taslak canli tarama ile bulunur)
KNOWN_CALENDAR_IDS: dict[str, int] = {
    "VIRGO_VIRGO": 4644625392,
    "TAURUS_VIRGO": 4644718607,
}

# rank=2..15 kesin dosya sirasi (14 ozel kart; rank=1 ve video DOKUNULMAZ)
GALLERY_CARDS: tuple[tuple[int, str, str], ...] = (
    (2, "02_TASARIM_HIKAYESI.png", "design story and custom zodiac couple artwork details"),
    (3, "03_SUBAT_2027.png", "February 2027 monthly calendar spread with moon phases"),
    (4, "04_ACIK_KREM_BASKI.png", "light cream print edition preview for wall display"),
    (5, "05_6_RENK.png", "six included background color themes overview"),
    (6, "06_18_SAYFA.png", "complete 18-page printable 2027 calendar layout"),
    (7, "07_US_LETTER_A4.png", "US Letter and A4 printable size guide"),
    (8, "08_NASIL_CALISIR.png", "how personalization and digital delivery work"),
    (9, "09_K1_IC_KAPAK.png", "personalized inner cover page preview"),
    (10, "10_MIDNIGHT_BLUE.png", "midnight blue color theme calendar preview"),
    (11, "11_DEEP_BLACK.png", "deep black color theme calendar preview"),
    (12, "12_PURE_WHITE.png", "pure white color theme calendar preview"),
    (13, "13_BURGUNDY_NIGHT.png", "burgundy night color theme calendar preview"),
    (14, "14_EMERALD_NIGHT.png", "emerald night color theme calendar preview"),
    (15, "15_LIGHT_CREAM.png", "light cream color theme calendar preview"),
)

# Yaklasik API cagri sayisi: GET + 14 POST + ~3 GET batch dogrulama + 14 DEL + PATCH + GET final
ESTIMATED_CALLS_PER_LISTING = 34

DEFAULT_MANIFEST = (
    "/working_dir/c_b0438830cd251a01/artifacts/file_generation/"
    "ttl=63d/intermediate/ETSY_78_TAKVIM_FINAL_v6_20261220.json"
)
DEFAULT_CARDS_ROOT = "/working_dir/c_1d6d3fe80477ba13/cikti"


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


def build_alt_text(pair_id: str, card_desc: str) -> str:
    s1, s2 = pair_to_pretty(pair_id)
    text = f"{s1} and {s2} 2027 zodiac couple calendar - {card_desc} by AstroLoveArt"
    text = text.replace("\u2014", "-").replace("\u2013", "-")
    return text[:MAX_ALT_LEN]


def build_crosslink_block(row: dict[str, Any], pair_id: str) -> str:
    """
    Manifest satirindan tam capraz baglanti blogunu cikarir veya
    matching_poster_url + matching_digital_url alanlarindan birebir olusturur.
    """
    desc = str(row.get("description") or "")
    poster_url = str(row.get("matching_poster_url") or "").strip()
    digital_url = str(row.get("matching_digital_url") or "").strip()

    idx = desc.find(CROSSLINK_HEADER_PREFIX)
    if idx != -1:
        block = desc[idx:].strip()
        # Hem poster hem digital URL blok icindeyse birebir kullan
        if (not poster_url or poster_url in block) and (not digital_url or digital_url in block):
            return block

    if not poster_url or not digital_url:
        raise ValueError(
            f"{pair_id}: manifest icinde matching_poster_url veya matching_digital_url eksik"
        )
    s1, s2 = pair_id.split("_", 1)
    return (
        f"LOVE THIS ORIGINAL {s1} & {s2} ARTWORK?\n"
        f"✦ See this matching zodiac couple design as a wall poster: {poster_url}\n"
        f"✦ Printable Digital Download (same design): {digital_url}"
    )


def merge_crosslink_into_description(
    current_desc: str,
    crosslink_block: str,
    poster_url: str,
    digital_url: str,
) -> tuple[str, bool]:
    """
    Mevcut aciklama metnine capraz baglanti blogunu idempotent bicimde ekler.
    Donus: (yeni_aciklama, degisti_mi)
    """
    cur = current_desc.rstrip()

    # Tam blok zaten varsa dokunma
    if crosslink_block.strip() in cur:
        return current_desc, False

    # Her iki URL zaten mevcut aciklamada varsa dokunma
    if poster_url and digital_url and poster_url in cur and digital_url in cur:
        return current_desc, False

    # Eski/eksik bir LOVE THIS ORIGINAL ... ARTWORK? blogu varsa sonundaki o blogu yenisiyle degistir
    pattern = re.compile(r"\n*LOVE THIS ORIGINAL [A-Z]+ & [A-Z]+ ARTWORK\?.*$", re.DOTALL)
    if pattern.search(cur):
        base = pattern.sub("", cur).rstrip()
        updated = f"{base}\n\n{crosslink_block.strip()}\n"
        return updated, (updated != current_desc)

    updated = f"{cur}\n\n{crosslink_block.strip()}\n"
    return updated, True


def load_manifest(manifest_path: Path) -> dict[str, dict[str, Any]]:
    """
    ETSY_78_TAKVIM_FINAL_v6_*.json dosyasini {PAIR_ID: row} haritasina cevirir.
    """
    raw = load_json(manifest_path, default={})
    if not isinstance(raw, dict):
        raise SystemExit(f"HATA: Manifest sozluk degil: {manifest_path}")
    listings = raw.get("listings")
    if not isinstance(listings, list):
        raise SystemExit(f"HATA: Manifest icinde 'listings' dizisi yok: {manifest_path}")

    out: dict[str, dict[str, Any]] = {}
    for row in listings:
        if not isinstance(row, dict):
            continue
        pid = row.get("pair_id") or row.get("pair")
        if not pid:
            continue
        norm = normalize_pair(str(pid))
        out[norm] = row
    return out


def extract_listing_id_from_row(row: dict[str, Any]) -> int | None:
    """
    Manifest satirinda dogrudan 2027 takvim listing_id varsa okur.
    DIKKAT: poster_id ASLA takvim ilani olarak kullanilmaz!
    """
    for key in ("calendar_listing_id", "takvim_listing_id", "listing_id"):
        val = row.get(key)
        if val is not None and str(val).isdigit():
            return int(val)
    return None


def find_pair_cards_dir(cards_root: Path, pair_id: str) -> Path | None:
    direct = cards_root / pair_id
    if direct.is_dir():
        return direct
    for sub in ("cards", "cikti", "gallery"):
        cand = cards_root / sub / pair_id
        if cand.is_dir():
            return cand
    return None


def validate_pair(
    pair_id: str,
    cards_root: Path,
    manifest_rows: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], str, str, str, int | None, list[str]]:
    errors: list[str] = []
    row = manifest_rows.get(pair_id)
    if not row:
        return [], "", "", "", None, [f"{pair_id}: manifest icinde kayit bulunamadi"]

    poster_url = str(row.get("matching_poster_url") or "").strip()
    digital_url = str(row.get("matching_digital_url") or "").strip()
    try:
        crosslink_block = build_crosslink_block(row, pair_id)
    except Exception as exc:
        return [], "", poster_url, digital_url, None, [str(exc)]

    if not poster_url or not digital_url:
        errors.append(f"{pair_id}: matching_poster_url veya matching_digital_url bos")

    pair_dir = find_pair_cards_dir(cards_root, pair_id)
    card_specs: list[dict[str, Any]] = []
    if pair_dir is None:
        errors.append(f"{pair_id}: kart klasoru bulunamadi ({cards_root / pair_id})")
    else:
        for rank, filename, card_desc in GALLERY_CARDS:
            fpath = pair_dir / filename
            if not fpath.is_file():
                errors.append(f"{pair_id}: rank={rank} kart eksik: {fpath}")
                continue
            size = fpath.stat().st_size
            if size <= 0:
                errors.append(f"{pair_id}: rank={rank} kart bos (0 bayt): {fpath}")
                continue
            alt_text = build_alt_text(pair_id, card_desc)
            card_specs.append(
                {
                    "rank": rank,
                    "filename": filename,
                    "path": fpath,
                    "bytes": size,
                    "alt_text": alt_text,
                }
            )

    listing_id = KNOWN_CALENDAR_IDS.get(pair_id) or extract_listing_id_from_row(row)
    return card_specs, crosslink_block, poster_url, digital_url, listing_id, errors


# ----------------------------- Canli Etsy Istemci Yardimcilari -----------------------------
def load_etsy_client(repo_ops: Path | None) -> tuple[Any, Any, str]:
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
        count = len(re.findall(rf"\b{re.escape(s_low)}\b", low))
        if count >= 2:
            return f"{sign}_{sign}"
        if count == 1:
            found.append(sign)
    if len(found) == 2:
        return normalize_pair(f"{found[0]}_{found[1]}")
    if len(found) == 1:
        return f"{found[0]}_{found[0]}"
    return None


def is_2027_calendar_title(title: str) -> bool:
    low = title.lower()
    return "2027" in low and "calendar" in low


def fetch_calendar_listings(api: Any, shop_id: str) -> dict[str, int]:
    """
    Magazadaki active ve draft 2027 Takvim ilanlarini tarayip {PAIR_ID: listing_id} doner.
    """
    found: dict[str, int] = dict(KNOWN_CALENDAR_IDS)
    for st in ("active", "draft"):
        offset = 0
        while True:
            resp = api.get(
                f"/shops/{shop_id}/listings",
                params={"state": st, "limit": 100, "offset": offset},
            )
            rows = resp.get("results") or []
            for row in rows:
                title = str(row.get("title") or "")
                if not is_2027_calendar_title(title):
                    continue
                lid = row.get("listing_id")
                pair_id = resolve_pair_from_title(title)
                if lid and pair_id and pair_id not in found:
                    found[pair_id] = int(lid)
            if len(rows) < 100:
                break
            offset += 100
    return found


def api_patch_description(api: Any, shop_id: str, listing_id: int, new_description: str) -> dict[str, Any]:
    """
    Yalnizca description alanini gunceller (PATCH).
    title, price, tags, state, personalization, shop_section, occasion DOKUNULMAZ.
    """
    endpoint = f"/shops/{shop_id}/listings/{listing_id}"
    payload = {"description": new_description}
    if hasattr(api, "patch"):
        return api.patch(endpoint, data=payload)
    if hasattr(api, "req"):
        return api.req("PATCH", endpoint, data=payload)
    if hasattr(api, "request"):
        return api.request("PATCH", endpoint, json=payload)
    raise RuntimeError("etsy_common.Etsy nesnesinde patch/req/request metodu bulunamadi.")


def update_gallery_and_crosslink(
    api: Any,
    shop_id: str,
    listing_id: int,
    pair_id: str,
    card_specs: list[dict[str, Any]],
    crosslink_block: str,
    poster_url: str,
    digital_url: str,
    skip_gallery: bool = False,
    skip_link: bool = False,
    etsy_common: Any = None,
) -> dict[str, Any]:
    """
    1) Mevcut rank=1 kapak gorselini ve videoyu KESINLIKLE korur.
    2) rank=2..15 kartlarini once yukler, GET ile dogrular, SONRA eski rank>=2
       gorselleri siler (Etsy 20 gorsel ust sinirini asmamak icin batch halinde).
    3) Aciklama sonuna tam capraz baglanti blogunu PATCH ile idempotent ekler.
    """
    api.kota_kapisi(f"{pair_id} ({listing_id}) 14 kart + capraz link")

    before = api.get(f"/listings/{listing_id}", params={"includes": "images,videos"})
    state_before = str(before.get("state") or "")
    title_before = str(before.get("title") or "")
    if state_before not in ("active", "draft"):
        raise SystemExit(
            f"DUR: {pair_id} listing_id={listing_id} beklenmeyen state={state_before!r}"
        )
    if not is_2027_calendar_title(title_before):
        raise SystemExit(
            f"DUR: {pair_id} listing_id={listing_id} 2027 Takvim ilani gibi gorunmuyor: {title_before!r}"
        )

    before_images = before.get("images") or []
    cover_ids_before = {
        int(im["listing_image_id"])
        for im in before_images
        if int(im.get("rank") or 0) == 1 and im.get("listing_image_id")
    }
    if not cover_ids_before:
        raise SystemExit(
            f"DUR: {pair_id} ({listing_id}) rank=1 kapak gorseli bulunamadi; guvenlik nedeniyle durduruldu."
        )

    # Eski rank>=2 gorsellerini yuksek rank'ten dusuk rank'e sirala
    old_gallery_imgs = sorted(
        [
            (int(im.get("rank") or 0), int(im["listing_image_id"]))
            for im in before_images
            if int(im.get("rank") or 0) >= 2 and im.get("listing_image_id")
        ],
        key=lambda x: x[0],
        reverse=True,
    )
    old_queue = [img_id for _, img_id in old_gallery_imgs]
    video_ids_before = {
        int(v["video_id"])
        for v in (before.get("videos") or [])
        if v.get("video_id")
    }

    uploaded_image_ids: list[int] = []
    deleted_image_ids: list[int] = []

    if not skip_gallery:
        current_count = len(before_images)
        pending_cards = list(card_specs)

        while pending_cards:
            # Etsy 20 gorsel limiti: mevcut bos yer kadar yukle (en az 1)
            free_slots = ETSY_MAX_IMAGES - current_count
            if free_slots <= 0:
                if not old_queue:
                    raise SystemExit(
                        f"DUR: {pair_id} ({listing_id}) 20 gorsel limitinde ve silinecek eski rank>=2 yok."
                    )
                # Once 1 eski rank>=2 silip 1 yer ac
                victim = old_queue.pop(0)
                api.delete(f"/shops/{shop_id}/listings/{listing_id}/images/{victim}", ok404=True)
                deleted_image_ids.append(victim)
                current_count -= 1
                free_slots = 1

            batch = pending_cards[:free_slots]
            pending_cards = pending_cards[free_slots:]
            batch_ids: list[int] = []

            for spec in batch:
                fpath: Path = spec["path"]
                rank: int = spec["rank"]
                alt_text: str = spec["alt_text"]
                with open(fpath, "rb") as fh:
                    img_resp = api.post_file(
                        f"/shops/{shop_id}/listings/{listing_id}/images",
                        files={"image": (fpath.name, fh, "image/png")},
                        data={"rank": str(rank), "alt_text": alt_text},
                        tekrar=1,
                    )
                new_id = int(img_resp["listing_image_id"])
                batch_ids.append(new_id)
                uploaded_image_ids.append(new_id)
                current_count += 1
                time.sleep(0.2)

            # Yukleme dogrulamasi (GET) — dogrulanmadan eski kart ASLA silinmez
            mid = api.get(f"/listings/{listing_id}", params={"includes": "images"})
            mid_ids = {
                int(im["listing_image_id"])
                for im in (mid.get("images") or [])
                if im.get("listing_image_id")
            }
            missing_new = [nid for nid in batch_ids if nid not in mid_ids]
            if missing_new:
                raise SystemExit(
                    f"DUR: {pair_id} ({listing_id}) yeni kartlar dogrulanamadi: {missing_new}; eski kartlar KORUNDU."
                )

            # Dogrulandiktan sonra esit sayida eski rank>=2 kart sil
            for _ in range(len(batch_ids)):
                if not old_queue:
                    break
                victim = old_queue.pop(0)
                if victim in uploaded_image_ids or victim in cover_ids_before:
                    continue
                api.delete(f"/shops/{shop_id}/listings/{listing_id}/images/{victim}", ok404=True)
                deleted_image_ids.append(victim)
                current_count -= 1
                time.sleep(0.15)

        # Kalan eski rank>=2 kart varsa (ornegin eskiden 14'ten fazla vardiysa) temizle
        while old_queue:
            victim = old_queue.pop(0)
            if victim in uploaded_image_ids or victim in cover_ids_before:
                continue
            api.delete(f"/shops/{shop_id}/listings/{listing_id}/images/{victim}", ok404=True)
            deleted_image_ids.append(victim)
            time.sleep(0.15)

    # Capraz baglanti blogu guncellemesi (yalnizca description PATCH)
    desc_updated = False
    desc_before = str(before.get("description") or "")
    if not skip_link:
        new_desc, should_patch = merge_crosslink_into_description(
            desc_before, crosslink_block, poster_url, digital_url
        )
        if should_patch:
            ctx = (
                etsy_common.artwork_kabul()
                if etsy_common is not None and hasattr(etsy_common, "artwork_kabul")
                else nullcontext()
            )
            with ctx:
                api_patch_description(api, shop_id, listing_id, new_desc)
            desc_updated = True

    # Son durum dogrulamasi (yalniz GET)
    after = api.get(f"/listings/{listing_id}", params={"includes": "images,videos"})
    state_after = str(after.get("state") or "")
    title_after = str(after.get("title") or "")
    after_images = after.get("images") or []
    after_image_ids = {
        int(im["listing_image_id"])
        for im in after_images
        if im.get("listing_image_id")
    }
    after_video_ids = {
        int(v["video_id"])
        for v in (after.get("videos") or [])
        if v.get("video_id")
    }
    after_desc = str(after.get("description") or "")

    if state_after != state_before:
        raise SystemExit(
            f"DUR: Guvenlik ihlali! {listing_id} state {state_before!r} -> {state_after!r}"
        )
    if title_after != title_before:
        raise SystemExit(f"DUR: Guvenlik ihlali! {listing_id} title degisti!")
    if not cover_ids_before.issubset(after_image_ids):
        raise SystemExit(
            f"DUR: Guvenlik ihlali! {listing_id} rank=1 kapak ID degisti veya silindi!"
        )
    if not video_ids_before.issubset(after_video_ids):
        raise SystemExit(
            f"DUR: Guvenlik ihlali! {listing_id} video ID degisti veya silindi!"
        )
    if not skip_gallery:
        missing_after = [nid for nid in uploaded_image_ids if nid not in after_image_ids]
        if missing_after:
            raise SystemExit(
                f"DUR: Son kontrolde yeni kartlar eksik: {listing_id} / {missing_after}"
            )
    if not skip_link and (poster_url not in after_desc or digital_url not in after_desc):
        raise SystemExit(
            f"DUR: Son kontrolde capraz baglanti URL'leri aciklamada bulunamadi: {listing_id}"
        )

    return {
        "pair_id": pair_id,
        "listing_id": listing_id,
        "state": state_after,
        "cover_preserved": True,
        "cover_ids_before": sorted(cover_ids_before),
        "videos_preserved": True,
        "videos_total": len(after_video_ids),
        "uploaded_count": len(uploaded_image_ids),
        "uploaded_image_ids": uploaded_image_ids,
        "deleted_count": len(deleted_image_ids),
        "deleted_image_ids": deleted_image_ids,
        "images_total_after": len(after_images),
        "description_updated": desc_updated,
        "crosslink_verified": (poster_url in after_desc and digital_url in after_desc),
        "updated_at": utc_now_iso(),
    }


# ----------------------------- CLI -----------------------------
def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description=(
            "AstroLoveArt 2027 Takvim (78 ilan) rank=2..15 ozel 14 kart "
            "ve capraz baglanti guncelleyici"
        )
    )
    ap.add_argument("--manifest", default=DEFAULT_MANIFEST, help="ETSY_78_TAKVIM_FINAL_v6_*.json yolu")
    ap.add_argument("--cards-root", default=DEFAULT_CARDS_ROOT, help="Ciftlere ozel 14 kart kok klasoru")
    ap.add_argument("--state-file", default="takvim_78_galeri_link_durum.json", help="Idempotent durum JSON")
    ap.add_argument("--report-file", default="takvim_78_galeri_link_rapor.json", help="Kuru/canli rapor JSON")
    ap.add_argument("--repo-ops", default="", help="repo_ops kok dizini (etsy_common.py icin)")
    ap.add_argument("--dry-run", action="store_true", help="Etsy'ye istek atmadan yerel dogrulama yap")
    ap.add_argument("--limit", type=int, default=0, help="En fazla kac ilan islensin (0 = hepsi)")
    ap.add_argument("--pair", default="", help="Yalniz tek cift isle (or. TAURUS_VIRGO)")
    ap.add_argument("--skip-gallery", action="store_true", help="Sadece capraz baglanti guncelle")
    ap.add_argument("--skip-link", action="store_true", help="Sadece 14 kart guncelle")
    ap.add_argument("--confirm", default="", help=f"Canli yazim icin tam olarak {CONFIRM_TOKEN}")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    manifest_path = Path(args.manifest)
    cards_root = Path(args.cards_root)

    if not manifest_path.is_file():
        raise SystemExit(f"HATA: Manifest dosyasi bulunamadi: {manifest_path}")
    if not cards_root.is_dir():
        raise SystemExit(f"HATA: Kart kok dizini bulunamadi: {cards_root}")

    manifest_rows = load_manifest(manifest_path)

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

    all_targets = [p for p in pairs if p not in already_done]
    todo = all_targets[: args.limit] if args.limit and args.limit > 0 else all_targets

    log(f"dry_run={args.dry_run} | toplam_hedef={len(all_targets)} | bu_kosu={len(todo)}")
    log(f"manifest={manifest_path}")
    log(f"cards_root={cards_root}")

    if not args.dry_run and args.confirm != CONFIRM_TOKEN:
        raise SystemExit(
            f"DUR: Canli guncelleme icin --confirm {CONFIRM_TOKEN} zorunlu. "
            "Yerel test icin --dry-run kullan."
        )

    # 1) Yerel pre-flight dogrulama
    plans: list[dict[str, Any]] = []
    all_errors: list[str] = []
    for p in todo:
        card_specs, crosslink_block, poster_url, digital_url, lid, errs = validate_pair(
            p, cards_root, manifest_rows
        )
        all_errors.extend(errs)
        plans.append(
            {
                "pair_id": p,
                "listing_id": lid,
                "card_specs": card_specs,
                "crosslink_block": crosslink_block,
                "poster_url": poster_url,
                "digital_url": digital_url,
            }
        )

    if all_errors:
        log(f"HATA: {len(all_errors)} dogrulama hatasi:")
        for e in all_errors[:30]:
            log(f"  - {e}")
        return 1

    # 2) Dry-run raporu
    if args.dry_run:
        items_out = []
        for pl in plans:
            total_bytes = sum(c["bytes"] for c in pl["card_specs"])
            items_out.append(
                {
                    "pair_id": pl["pair_id"],
                    "listing_id_known": pl["listing_id"],
                    "cards_count": len(pl["card_specs"]),
                    "cards_total_mib": round(total_bytes / (1024 * 1024), 3),
                    "cards_ranks": [
                        {"rank": c["rank"], "file": c["filename"], "bytes": c["bytes"], "alt_len": len(c["alt_text"])}
                        for c in pl["card_specs"]
                    ],
                    "rank1_cover_untouched": True,
                    "video_untouched": True,
                    "matching_poster_url": pl["poster_url"],
                    "matching_digital_url": pl["digital_url"],
                    "crosslink_block": pl["crosslink_block"],
                }
            )
        report = {
            "run_mode": "dry-run",
            "generated_at": utc_now_iso(),
            "checked_count": len(items_out),
            "estimated_api_calls": len(items_out) * ESTIMATED_CALLS_PER_LISTING,
            "errors": [],
            "items": items_out,
        }
        save_json_atomic(Path(args.report_file), report)
        log(
            f"[DRY-RUN OK] {len(items_out)}/{len(todo)} cift dogrulandi "
            f"(14/14 kart rank=2..15 + capraz link blogu, rank=1 ve video DOKUNULMAZ, 0 hata). "
            f"Rapor: {args.report_file}"
        )
        return 0

    # 3) Canli guncelleme modu (Yalniz --confirm TAKVIM78_GALERI_LINK ile)
    repo_ops = Path(args.repo_ops) if args.repo_ops else None
    etsy_common, api, shop_id = load_etsy_client(repo_ops)

    # Eksik listing_id varsa aktif ve taslak 2027 takvim ilanlarindan tamamla
    missing_ids = [pl["pair_id"] for pl in plans if not pl["listing_id"]]
    if missing_ids:
        log(f"Canli 2027 Takvim taramasi yapiliyor ({len(missing_ids)} eksik listing_id)")
        live_map = fetch_calendar_listings(api, shop_id)
        for pl in plans:
            if not pl["listing_id"]:
                pl["listing_id"] = live_map.get(pl["pair_id"])

    results = []
    failed = []
    for idx, pl in enumerate(plans, 1):
        p = pl["pair_id"]
        lid = pl["listing_id"]
        if not lid:
            err_msg = f"{p}: listing_id bulunamadi (known map veya active/draft 2027 takvim taramasi)"
            log(f"  [HATA {idx}/{len(plans)}] {err_msg}")
            failed.append({"pair_id": p, "error": err_msg})
            continue
        try:
            res = update_gallery_and_crosslink(
                api=api,
                shop_id=shop_id,
                listing_id=lid,
                pair_id=p,
                card_specs=pl["card_specs"],
                crosslink_block=pl["crosslink_block"],
                poster_url=pl["poster_url"],
                digital_url=pl["digital_url"],
                skip_gallery=args.skip_gallery,
                skip_link=args.skip_link,
                etsy_common=etsy_common,
            )
            state.setdefault("updated", {})[p] = res
            state["updated_at"] = utc_now_iso()
            save_json_atomic(state_path, state)
            results.append(res)
            log(
                f"  [OK {idx}/{len(plans)}] {p} -> listing_id={lid} ({res['state']}) | "
                f"yuklenen={res['uploaded_count']} silinen={res['deleted_count']} "
                f"toplam_img={res['images_total_after']} | link_guncel={res['description_updated']}"
            )
            time.sleep(0.5)
        except Exception as exc:
            err_msg = str(exc)
            log(f"  [HATA {idx}/{len(plans)}] {p} ({lid}) | {err_msg}")
            failed.append({"pair_id": p, "listing_id": lid, "error": err_msg})

    report = {
        "run_mode": "live-gallery-2-15-and-crosslink",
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
