#!/usr/bin/env python3
"""
AstroLoveArt — 77 adet 2027 Takvim ilani toplu TASLAK (draft) acici (Etsy Open API v3).

Kurallar (KARARLAR_20261220_124..130):
- Kesinlikle YALNIZ state=draft olusturur; otomatik Publish / PATCH state=active YOK.
- VIRGO_VIRGO (pilot canli 4644625392) otomatik olarak disarida birakilir -> kalan 77 cift.
- Medya: 14 fotograf (1 cift kapagi + 7 ortak galeri karti [TK2b_SADE_04_6_RENK_v4.png dahil]
  + 6 tam sayfa renk karti) + 1 kalibreli 6 sn video (<= 5.90 MiB) + Alt-Text (<= 250 kar).
- Ayarlar: Digital (Made to order), Created by me (API notu asagida), I did / A finished
  product, Production partners BOS (Printify yok), Wall Calendars, $24.99 USD, Qty 999,
  Automatic renewal, 8.5 x 11 in, Occasion: Anniversary, Shop Section: 2027 Couple Calendars.
- 4 Custom Options: yeni coklu-soru endpoint'i
  POST /shops/{shop_id}/listings/{listing_id}/personalization?supports_multiple_personalization_questions=true
- Cift ilan korumasi: durum JSON + canli magaza baslik eslesmesi.
- Kota guvenligi: etsy_common.KOTA_SINIRI = 10 (sert taban).

Ornek kullanim:
  python3 takvim_77_taslak_ac.py --dry-run --limit 3
  python3 takvim_77_taslak_ac.py --limit 1 --confirm TAKVIM77_TASLAK
  python3 takvim_77_taslak_ac.py --limit 77 --confirm TAKVIM77_TASLAK
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import taslak_etiket  # noqa: E402

# ----------------------------- Sabitler & Kilitler -----------------------------
PILOT_PAIR_ID = "VIRGO_VIRGO"
PILOT_LISTING_ID = "4644625392"
CONFIRM_TOKEN = "TAKVIM77_TASLAK"

DEFAULT_MANIFEST = (
    "/working_dir/c_b0438830cd251a01/artifacts/file_generation/ttl=63d/"
    "intermediate/ETSY_78_TAKVIM_FINAL_v5_20261220.json"
)
DEFAULT_SHARED_DIR = (
    "/working_dir/c_b0438830cd251a01/artifacts/file_generation/ttl=63d/output"
)

MAX_VIDEO_MIB = 5.90
MAX_VIDEO_BYTES = int(MAX_VIDEO_MIB * 1024 * 1024)  # 6,186,598 bytes
MAX_TITLE_LEN = 140
MAX_TAG_LEN = 20
EXPECTED_TAGS = 13
MAX_ALT_LEN = 250
MAX_INSTRUCTIONS_LEN = 120
ESTIMATED_CALLS_PER_LISTING = 23  # 1 draft + 14 img + 1 video + 1 pers + 1 prop + 1 get + marj

# 8 ortak galeri karti (Slot 2..9) — 2. sira sonsuzluk hikaye karti + v4 dahil
SHARED_GALLERY_CARDS: list[tuple[str, str]] = [
    (
        "TK2b_SADE_02_TASARIM_HIKAYESI_v2.png",
        "The story behind the design showing two zodiac signs uniting into one original AstroLoveArt emblem",
    ),
    (
        "TK2b_SADE_02_SUBAT_2027.png",
        "Sample February 2027 monthly calendar grid showing moon phases, eclipse icon, and custom birthdays",
    ),
    (
        "TK2b_SADE_03_ACIK_KREM_BASKI_v2.png",
        "Ink-friendly light cream printable calendar page included free with dark color theme orders",
    ),
    (
        "TK2b_SADE_04_6_RENK_v4.png",
        "Six background color theme options: Midnight Blue, Deep Black, Pure White, Burgundy Night, Emerald Night, Light Cream",
    ),
    (
        "TK2b_SADE_05_18_SAYFA.png",
        "Overview of all 18 printable pages in the 2027 zodiac couple calendar PDF set",
    ),
    (
        "TK2b_SADE_06_US_LETTER_A4_v2.png",
        "Two included 300 dpi PDF sizes: US Letter 8.5 x 11 inches and A4 210 x 297 mm",
    ),
    (
        "TK2b_SADE_07_NASIL_CALISIR_78ILAN.png",
        "How it works: customize names, dates, and color; digital PDF delivered in Etsy Purchases within 12 hours",
    ),
    (
        "TK2b_SADE_08_K1_IC_KAPAK_78ILAN.png",
        "Interior symbol meaning page highlighting the original hand-drawn zodiac couple emblem",
    ),
]

# 6 tam sayfa renk karti (Slot 9..14)
COLOR_CARDS: list[tuple[str, str]] = [
    (
        "TK2b_RENK_09_MIDNIGHT_BLUE.png",
        "Full-page 2027 zodiac couple calendar preview in Midnight Blue background theme",
    ),
    (
        "TK2b_RENK_10_DEEP_BLACK.png",
        "Full-page 2027 zodiac couple calendar preview in Deep Black background theme",
    ),
    (
        "TK2b_RENK_11_PURE_WHITE.png",
        "Full-page 2027 zodiac couple calendar preview in Pure White background theme",
    ),
    (
        "TK2b_RENK_12_BURGUNDY_NIGHT.png",
        "Full-page 2027 zodiac couple calendar preview in Burgundy Night background theme",
    ),
    (
        "TK2b_RENK_13_EMERALD_NIGHT.png",
        "Full-page 2027 zodiac couple calendar preview in Emerald Night background theme",
    ),
    (
        "TK2b_RENK_14_LIGHT_CREAM.png",
        "Full-page 2027 zodiac couple calendar preview in Light Cream background theme",
    ),
]

# etsy_common.py AI_BEYAN / ARTWORK_NOTE kontrolu icin beklenen takvim metni
TAKVIM_ARTWORK_NOTE = (
    "Every couple symbol is an original hand-drawn AstroLoveArt design."
)

# Etsy v3 disi / Shop Manager'da tek seferlik dokunus gerektiren alanlar
API_DESTEKSIZ_ALANLAR = (
    "digital_content_creation='Created by me' (Etsy v3 OpenAPI'de dogrudan alan yok; panelden teyit)",
    "etsy_ads='ON' / 'Greater visibility' (Etsy Ads icin public Open API v3 ucu yok)",
    "sale_discount_pct=20 / $19.99 (baz fiyat $24.99 API ile yazilir; kampanya indirimi Shop Manager'da)",
)


# ----------------------------- Yardimcilar -----------------------------
def log(msg: str) -> None:
    print(msg, flush=True)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json_atomic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def resolve_media_path(raw_path: str, filename: str, search_dirs: list[Path]) -> Path:
    """Manifestteki yolu veya verilen klasorlerdeki dosya adini cozer."""
    for d in search_dirs:
        cand = d / filename
        if cand.is_file():
            return cand
    p = Path(raw_path)
    if p.is_file():
        return p
    return search_dirs[0] / filename if search_dirs else p


def build_alt_text_cover(item: dict[str, Any]) -> str:
    s1, s2 = item["sign1"], item["sign2"]
    text = (
        f"{s1} and {s2} 2027 zodiac couple calendar cover with original hand-drawn "
        "celestial symbol, custom names, and moon phases, digital PDF"
    )
    return text[:MAX_ALT_LEN]


MAX_ALLOWED_CHARS_MIN = 1
MAX_ALLOWED_CHARS_MAX = 1024
DEFAULT_TEXT_NAME_MAX_CHARS = 50
DEFAULT_TEXT_OPTIONAL_MAX_CHARS = 500
DEFAULT_TEXT_GENERAL_MAX_CHARS = 256


def resolve_max_allowed_characters(opt: dict[str, Any]) -> int:
    """Etsy v3 text_input sorulari icin zorunlu max_allowed_characters (1..1024)."""
    raw = opt.get("max_allowed_characters")
    if raw is None:
        raw = opt.get("max_chars")
    if raw is not None:
        val = int(raw)
    else:
        name_l = str(opt.get("name", "")).lower()
        required = bool(opt.get("required", False))
        if not required or "optional" in name_l:
            val = DEFAULT_TEXT_OPTIONAL_MAX_CHARS
        elif "name" in name_l:
            val = DEFAULT_TEXT_NAME_MAX_CHARS
        else:
            val = DEFAULT_TEXT_GENERAL_MAX_CHARS
    if not (MAX_ALLOWED_CHARS_MIN <= val <= MAX_ALLOWED_CHARS_MAX):
        raise ValueError(
            f"max_allowed_characters aralik disi ({val}); "
            f"{MAX_ALLOWED_CHARS_MIN}..{MAX_ALLOWED_CHARS_MAX} olmali: {opt.get('name')!r}"
        )
    return val


def build_personalization_payload(custom_options: list[dict[str, Any]]) -> dict[str, Any]:
    """Manifestteki 4 custom_options -> Etsy v3 updateListingPersonalization govdesi."""
    questions: list[dict[str, Any]] = []
    for opt in custom_options:
        otype = str(opt["type"]).strip().lower()
        if otype == "dropdown":
            q: dict[str, Any] = {
                "question_text": opt["name"],
                "question_type": "dropdown",
                "required": bool(opt.get("required", True)),
                "options": [{"label": str(lbl)} for lbl in opt["options"]],
            }
        elif otype in ("text", "text_input"):
            q = {
                "question_text": opt["name"],
                "question_type": "text_input",
                "required": bool(opt.get("required", False)),
                "max_allowed_characters": resolve_max_allowed_characters(opt),
            }
            if opt.get("instructions"):
                instr = str(opt["instructions"]).strip()
                q["instructions"] = instr
        else:
            raise ValueError(f"Desteklenmeyen custom_options turu: {otype!r}")
        questions.append(q)
    return {"personalization_questions": questions}


def build_draft_payload(
    item: dict[str, Any],
    taxonomy_id: int | None,
    shop_section_id: int | None,
) -> dict[str, Any]:
    """Etsy v3 createDraftListing form-encoded govdesi. state HER ZAMAN draft'tir."""
    ls = item["listing_settings"]
    payload: dict[str, Any] = {
        "quantity": int(ls.get("quantity", 999)),
        "title": item["title"],
        "description": item["description"],
        "price": float(ls.get("price_usd", 24.99)),
        "who_made": "i_did",
        "when_made": "made_to_order",
        "is_supply": "false",
        "type": "download",
        "should_auto_renew": "true" if str(ls.get("renewal", "Automatic")).lower() == "automatic" else "false",
        "item_width": float(ls.get("width_in", 8.5)),
        "item_length": float(ls.get("length_in", 11)),
        "item_dimensions_unit": "in",
        "tags": taslak_etiket.etiket_alani(item["tags"]),   # liste gonderilirse Etsy yalniz SON etiketi tutar (23 Ara)
        # production_partner_ids bilincli olarak BOS birakilir (Printify yok)
    }
    if taxonomy_id is not None:
        payload["taxonomy_id"] = int(taxonomy_id)
    if shop_section_id is not None:
        payload["shop_section_id"] = int(shop_section_id)
    if ls.get("materials"):
        payload["materials"] = taslak_etiket.malzeme_alani(ls["materials"])
    return payload


def validate_item(
    item: dict[str, Any],
    media_dirs: list[Path],
    shared_dir: Path,
) -> tuple[list[dict[str, Any]], Path, list[str], list[str]]:
    """Ilan verilerini ve 14+1 medyayi yerel olarak dogrular. -> (images, video_path, errors, warnings)"""
    errors: list[str] = []
    warnings: list[str] = []
    pair_id = item["pair_id"]

    # Baslik kontrolleri (Etsy Open API v3 kurallari)
    title = item.get("title", "")
    if not title or len(title) > MAX_TITLE_LEN:
        errors.append(f"{pair_id}: baslik uzunlugu gecersiz ({len(title)} > {MAX_TITLE_LEN})")
    for ch in "%:&+":
        if title.count(ch) > 1:
            errors.append(f"{pair_id}: baslikta '{ch}' birden fazla geciyor (Etsy kurali)")

    # Etiket kontrolleri
    tags = item.get("tags") or []
    if len(tags) != EXPECTED_TAGS:
        errors.append(f"{pair_id}: etiket sayisi {len(tags)} != {EXPECTED_TAGS}")
    for tg in tags:
        if len(tg) > MAX_TAG_LEN:
            errors.append(f"{pair_id}: etiket 20 karakteri asiyor: {tg!r} ({len(tg)})")

    # Aciklama & etsy_common.py AI beyan kapisi uyari kontrolu
    desc = item.get("description", "")
    if not desc:
        errors.append(f"{pair_id}: aciklama bos")
    if item.get("poster_url") and item["poster_url"] not in desc:
        errors.append(f"{pair_id}: aciklamada eslesen poster_url yok ({item['poster_url']})")
    if "We use AI tools to help create the artwork" not in desc:
        if TAKVIM_ARTWORK_NOTE in desc:
            warnings.append(
                f"{pair_id}: aciklamada AI_BEYAN yok, takvim ARTWORK NOTE var -> "
                "canli kosuda etsy_common.py icinde artwork_kabul_takvim() baglami gerekir"
            )
        else:
            errors.append(f"{pair_id}: aciklamada ne AI_BEYAN ne ARTWORK NOTE bulundu")

    # 4 Custom Options kontrolleri
    opts = item.get("custom_options") or []
    if len(opts) != 4:
        errors.append(f"{pair_id}: custom_options sayisi {len(opts)} != 4")
    for opt in opts:
        name = str(opt.get("name", ""))
        if not name or len(name) > 45:
            errors.append(f"{pair_id}: custom option adi gecersiz: {name!r}")
        instr = str(opt.get("instructions") or "")
        if instr and len(instr) > MAX_INSTRUCTIONS_LEN:
            errors.append(f"{pair_id}: option instructions > {MAX_INSTRUCTIONS_LEN}: {len(instr)}")
        if opt.get("type") == "dropdown":
            if not opt.get("options"):
                errors.append(f"{pair_id}: dropdown secenekleri bos: {name!r}")
            for lbl in opt.get("options") or []:
                if not (1 <= len(str(lbl)) <= 20):
                    errors.append(f"{pair_id}: dropdown secenek etiketi 1..20 disi: {lbl!r}")
        elif str(opt.get("type", "")).strip().lower() in ("text", "text_input"):
            try:
                _ = resolve_max_allowed_characters(opt)
            except ValueError as exc:
                errors.append(f"{pair_id}: {exc}")

    # Fiyat & stok kontrolleri
    ls = item.get("listing_settings") or {}
    if float(ls.get("price_usd", 0)) != 24.99:
        errors.append(f"{pair_id}: fiyat 24.99 degil ({ls.get('price_usd')})")
    if int(ls.get("quantity", 0)) != 999:
        errors.append(f"{pair_id}: stok 999 degil ({ls.get('quantity')})")
    if "NONE" not in str(ls.get("production_partners", "")).upper():
        errors.append(f"{pair_id}: production_partners bos olmali ({ls.get('production_partners')})")

    # Medya: 14 gorsel
    m = item.get("media") or {}
    cover_path = resolve_media_path(m.get("cover_path", ""), m.get("cover_filename", ""), media_dirs)
    images: list[dict[str, Any]] = [
        {"rank": 1, "kind": "cover", "path": cover_path, "alt_text": build_alt_text_cover(item)}
    ]
    rank = 2
    for fname, alt in SHARED_GALLERY_CARDS:
        images.append({"rank": rank, "kind": "shared", "path": shared_dir / fname, "alt_text": alt[:MAX_ALT_LEN]})
        rank += 1
    for fname, alt in COLOR_CARDS:
        images.append({"rank": rank, "kind": "color", "path": shared_dir / fname, "alt_text": alt[:MAX_ALT_LEN]})
        rank += 1

    if len(images) != 15:
        errors.append(f"{pair_id}: gorsel sayisi {len(images)} != 15")
    for img in images:
        if not img["path"].is_file():
            errors.append(f"{pair_id}: gorsel eksik (rank {img['rank']}): {img['path']}")

    # Medya: 1 kalibreli 6 sn video (<= 5.90 MiB)
    video_path = resolve_media_path(m.get("video_path", ""), m.get("video_filename", ""), media_dirs)
    if not video_path.is_file():
        errors.append(f"{pair_id}: video eksik: {video_path}")
    else:
        vsize = video_path.stat().st_size
        if vsize > MAX_VIDEO_BYTES:
            errors.append(
                f"{pair_id}: video boyutu {vsize / (1024 * 1024):.3f} MiB > {MAX_VIDEO_MIB} MiB"
            )

    return images, video_path, errors, warnings


# ----------------------------- Canli Etsy Istemci Yardimcilari -----------------------------
def load_etsy_client(repo_ops: Path | None) -> tuple[Any, Any, str]:
    """Repo'daki mevcut etsy_common.py istemcisini yukler (yalniz canli modda)."""
    candidates = []
    if repo_ops:
        candidates.append(repo_ops / "scripts" / "etsy")
    candidates.append(Path(__file__).resolve().parent)
    candidates.append(Path.cwd() / "scripts" / "etsy")
    for c in candidates:
        if (c / "etsy_common.py").is_file():
            sys.path.insert(0, str(c))
            break
    import etsy_common  # type: ignore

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


def resolve_shop_section_id(api: Any, shop_id: str, section_title: str) -> int | None:
    resp = api.get(f"/shops/{shop_id}/sections")
    for sec in resp.get("results") or []:
        if str(sec.get("title", "")).strip().lower() == section_title.strip().lower():
            return int(sec["shop_section_id"])
    return None


def resolve_occasion_property(api: Any, taxonomy_id: int, value_name: str) -> tuple[int, int] | None:
    resp = api.get(f"/seller-taxonomy/nodes/{taxonomy_id}/properties")
    for prop in resp.get("results") or []:
        if str(prop.get("name", "")).strip().lower() == "occasion":
            for val in prop.get("possible_values") or []:
                if str(val.get("name", "")).strip().lower() == value_name.strip().lower():
                    return int(prop["property_id"]), int(val["value_id"])
    return None


def fetch_existing_titles(api: Any, shop_id: str) -> dict[str, int]:
    """Cift taslak korumasi: active + draft basliklarini tarar."""
    found: dict[str, int] = {}
    for st in ("active", "draft"):
        offset = 0
        while True:
            resp = api.get(
                f"/shops/{shop_id}/listings",
                params={"state": st, "limit": 100, "offset": offset},
            )
            results = resp.get("results") or []
            for row in results:
                t = str(row.get("title", "")).strip().lower()
                if t and row.get("listing_id"):
                    found[t] = int(row["listing_id"])
            if len(results) < 100:
                break
            offset += 100
    return found


def upload_listing_media(
    api: Any,
    shop_id: str,
    listing_id: int,
    images: list[dict[str, Any]],
    video_path: Path,
    skip_video: bool = False,
    existing_image_ranks: set[int] | None = None,
    has_existing_video: bool = False,
) -> dict[str, Any]:
    existing_ranks = existing_image_ranks or set()
    uploaded_images = []
    skipped_images = 0
    for img in images:
        if int(img["rank"]) in existing_ranks:
            skipped_images += 1
            continue
        with open(img["path"], "rb") as fh:
            resp = api.post_file(
                f"/shops/{shop_id}/listings/{listing_id}/images",
                files={"image": (img["path"].name, fh, "image/png")},
                data={"rank": str(img["rank"]), "alt_text": img["alt_text"]},
                tekrar=1,
            )
        uploaded_images.append(resp.get("listing_image_id"))

    video_id = None
    if not skip_video and not has_existing_video:
        with open(video_path, "rb") as fh:
            resp = api.post_file(
                f"/shops/{shop_id}/listings/{listing_id}/videos",
                files={"video": (video_path.name, fh, "video/mp4")},
                data={"name": video_path.name},
                tekrar=1,
            )
        video_id = resp.get("video_id")
    return {
        "image_ids": uploaded_images,
        "skipped_images": skipped_images,
        "video_id": video_id,
        "skipped_video": has_existing_video,
    }


def run_live_listing(
    etsy_common: Any,
    api: Any,
    shop_id: str,
    item: dict[str, Any],
    images: list[dict[str, Any]],
    video_path: Path,
    taxonomy_id: int,
    shop_section_id: int | None,
    occasion_pair: tuple[int, int] | None,
    skip_video: bool,
    resume_listing_id: int | None = None,
) -> dict[str, Any]:
    # Kesinlikle taslak modu: bu fonksiyon icinde hicbir PATCH state=active yoktur.
    api.kota_kapisi(f"{item['pair_id']} taslak")
    existing_image_ranks: set[int] = set()
    has_existing_video = False
    resumed = False

    if resume_listing_id is not None:
        listing_id = int(resume_listing_id)
        existing = api.get(f"/listings/{listing_id}", params={"includes": "images,videos,personalization"})
        state_before = existing.get("state")
        if state_before != "draft":
            raise SystemExit(
                f"DUR: --resume-listing-id={listing_id} state={state_before!r} != 'draft' "
                "(yalniz draft taslakta devam edilebilir)."
            )
        if not taslak_etiket.etiket_tamam(item["tags"], existing.get("tags")):
            raise SystemExit(f"DUR: --resume-listing-id={listing_id} etiketleri eksik; medya yuklenmeden once elle cozulmeli.")
        existing_image_ranks = {
            int(im["rank"])
            for im in (existing.get("images") or [])
            if im.get("rank") is not None
        }
        has_existing_video = bool(existing.get("videos"))
        resumed = True
        log(
            f"  [RESUME] Mevcut draft devam ediyor: {item['pair_id']} -> listing_id={listing_id} "
            f"(state={state_before}, mevcut_gorsel={len(existing_image_ranks)}, mevcut_video={has_existing_video})"
        )
    else:
        payload = build_draft_payload(item, taxonomy_id=taxonomy_id, shop_section_id=shop_section_id)
        # Not: etsy_common.py'de artwork_kabul_takvim() eklendiyse onunla acilir;
        # aksi halde createDraftListing oncesi ai_beyan_kapisi durdurur.
        ctx_factory = getattr(etsy_common, "artwork_kabul_takvim", None)
        if ctx_factory is not None:
            with ctx_factory():
                created = api._call("POST", f"/shops/{shop_id}/listings", data=payload, tek=True)
        else:
            created = api._call("POST", f"/shops/{shop_id}/listings", data=payload, tek=True)

        listing_id = int(created["listing_id"])
        log(f"  [OK] Draft olusturuldu: {item['pair_id']} -> listing_id={listing_id} (state={created.get('state')})")

    # 4 Custom Options (yeni coklu-soru endpoint'i — POST mevcut sorulari tam degistirir, idempotent)
    pers_body = build_personalization_payload(item["custom_options"])
    api.post_json(
        f"/shops/{shop_id}/listings/{listing_id}/personalization?supports_multiple_personalization_questions=true",
        pers_body,
    )
    log(f"  [OK] 4 Custom Options yazildi: {listing_id}")

    # Occasion: Anniversary (PUT idempotent)
    if occasion_pair is not None:
        prop_id, val_id = occasion_pair
        api.put_json(
            f"/shops/{shop_id}/listings/{listing_id}/properties/{prop_id}",
            {"value_ids": [val_id], "values": ["Anniversary"]},
        )
        log(f"  [OK] Occasion: Anniversary yazildi: {listing_id}")

    # 14 gorsel + 1 video (resume modunda yalniz eksikler yuklenir)
    media_res = upload_listing_media(
        api,
        shop_id,
        listing_id,
        images,
        video_path,
        skip_video=skip_video,
        existing_image_ranks=existing_image_ranks,
        has_existing_video=has_existing_video,
    )
    log(
        f"  [OK] Medya: {len(media_res['image_ids'])} yeni gorsel "
        f"({media_res['skipped_images']} atlandi), "
        f"video_id={media_res['video_id']} (atlandi={media_res['skipped_video']})"
    )

    # Geri okuma dogrulamasi (salt GET)
    check = api.get(f"/listings/{listing_id}", params={"includes": "images,videos,personalization"})
    state_actual = check.get("state")
    if state_actual != "draft":
        raise SystemExit(f"DUR: Guvenlik ihlali! {listing_id} state={state_actual!r} != 'draft'")

    return {
        "pair_id": item["pair_id"],
        "listing_id": listing_id,
        "state": state_actual,
        "etiket_ok": taslak_etiket.etiket_tamam(item["tags"], check.get("tags")),
        "resumed": resumed,
        "images_uploaded": len(media_res["image_ids"]),
        "images_total": len(check.get("images") or []),
        "video_id": media_res["video_id"],
        "created_at": utc_now_iso(),
    }


# ----------------------------- CLI -----------------------------
def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="AstroLoveArt 77 adet 2027 Takvim toplu TASLAK acici")
    ap.add_argument("--manifest", default=DEFAULT_MANIFEST, help="v5 final manifest JSON yolu")
    ap.add_argument(
        "--media-dir",
        action="append",
        default=[],
        help="Cift kapak ve video arama klasoru (birden fazla verilebilir)",
    )
    ap.add_argument("--shared-dir", default=DEFAULT_SHARED_DIR, help="Ortak 7 kart + 6 renk karti klasoru")
    ap.add_argument("--state-file", default="takvim_77_durum.json", help="Idempotent durum JSON dosyasi")
    ap.add_argument("--report-file", default="takvim_77_rapor.json", help="Kuru/canli kosu rapor JSON dosyasi")
    ap.add_argument("--repo-ops", default="", help="repo_ops kok dizini (etsy_common.py icin)")
    ap.add_argument("--dry-run", action="store_true", help="Etsy'ye hicbir istek atmadan yerel dogrulama yap")
    ap.add_argument("--limit", type=int, default=0, help="En fazla kac ilan islensin (0 = hepsi; ilk test: 1)")
    ap.add_argument("--pair", default="", help="Yalniz tek cift isle (or. AQUARIUS_ARIES)")
    ap.add_argument(
        "--resume-listing-id",
        type=int,
        default=0,
        help="Mevcut draft listing_id uzerinde kaldigi yerden idempotent devam et (yalniz tek --pair ile)",
    )
    ap.add_argument("--skip-video", action="store_true", help="Video yuklemesini atla")
    ap.add_argument("--pilot-id", default=PILOT_LISTING_ID, help="Taxonomy referans pilot listing_id")
    ap.add_argument("--confirm", default="", help=f"Canli yazim icin tam olarak {CONFIRM_TOKEN}")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    manifest_path = Path(args.manifest)
    if not manifest_path.is_file():
        raise SystemExit(f"HATA: manifest bulunamadi: {manifest_path}")

    manifest = load_json(manifest_path)
    all_listings: list[dict[str, Any]] = manifest.get("listings") or []
    remaining = [x for x in all_listings if x.get("pair_id") != PILOT_PAIR_ID]

    if args.pair:
        target_pair = args.pair.strip().upper()
        if target_pair == PILOT_PAIR_ID:
            raise SystemExit(f"DUR: {PILOT_PAIR_ID} zaten canli ({PILOT_LISTING_ID}), islenemez.")
        remaining = [x for x in remaining if x.get("pair_id") == target_pair]
        if not remaining:
            raise SystemExit(f"HATA: cift manifestte bulunamadi: {target_pair}")

    state_path = Path(args.state_file)
    state: dict[str, Any] = load_json(state_path, default={"created": {}, "updated_at": None})
    taslak_etiket.durum_kapisi(state.get("created"))
    already_done = set((state.get("created") or {}).keys())

    todo = [x for x in remaining if x["pair_id"] not in already_done]
    if args.limit and args.limit > 0:
        todo = todo[: args.limit]

    shared_dir = Path(args.shared_dir)
    media_dirs = [Path(d) for d in args.media_dir] if args.media_dir else [
        Path("/working_dir/c_095a639a54692b29/parti1_out"),
        shared_dir,
    ]

    log(f"Manifest: {manifest_path.name} (version={manifest.get('version')}, toplam={len(all_listings)})")
    log(f"Pilot haric kalan cift: {len(remaining)} | onceki tamam: {len(already_done)} | bu kosu: {len(todo)}")
    log(f"Mod: {'DRY-RUN (Etsy yazimi YOK)' if args.dry_run else 'CANLI TASLAK (state=draft, Publish YOK)'}")

    if not args.dry_run and args.confirm != CONFIRM_TOKEN:
        raise SystemExit(
            f"DUR: Canli taslak yazimi icin --confirm {CONFIRM_TOKEN} zorunlu. "
            "Yerel test icin --dry-run kullan."
        )

    # 1) Yerel pre-flight dogrulama
    plans = []
    all_errors: list[str] = []
    all_warnings: list[str] = []
    for item in todo:
        images, video_path, errs, warns = validate_item(item, media_dirs=media_dirs, shared_dir=shared_dir)
        all_errors.extend(errs)
        all_warnings.extend(warns)
        plans.append((item, images, video_path, errs))

    for w in sorted(set(all_warnings))[:5]:
        log(f"  [UYARI] {w}")
    if len(set(all_warnings)) > 5:
        log(f"  [UYARI] ... (+{len(set(all_warnings)) - 5} benzer uyari)")

    if all_errors:
        log(f"HATA: {len(all_errors)} dogrulama hatasi:")
        for e in all_errors[:25]:
            log(f"  - {e}")
        return 1

    # 2) Dry-run raporu
    if args.dry_run:
        sample_records = []
        for item, images, video_path, _ in plans:
            vbytes = video_path.stat().st_size
            sample_records.append(
                {
                    "pair_id": item["pair_id"],
                    "title": item["title"],
                    "title_len": len(item["title"]),
                    "tags_count": len(item["tags"]),
                    "poster_url": item["poster_url"],
                    "images_count": len(images),
                    "image_files": [img["path"].name for img in images],
                    "video_file": video_path.name,
                    "video_mib": round(vbytes / (1024 * 1024), 4),
                    "draft_payload_preview": {
                        k: v
                        for k, v in build_draft_payload(item, taxonomy_id=None, shop_section_id=None).items()
                        if k != "description"
                    },
                    "personalization_payload": build_personalization_payload(item["custom_options"]),
                }
            )
            log(
                f"  [DRY-RUN OK] {item['pair_id']} | title={len(item['title'])}ch | "
                f"tags={len(item['tags'])}/13 | imgs={len(images)} | "
                f"video={vbytes / (1024 * 1024):.3f} MiB | 4 custom options"
            )
        report = {
            "mode": "dry-run",
            "generated_at": utc_now_iso(),
            "manifest_version": manifest.get("version"),
            "pilot_excluded": PILOT_PAIR_ID,
            "remaining_total": len(remaining),
            "checked_count": len(plans),
            "estimated_api_calls_for_batch": len(plans) * ESTIMATED_CALLS_PER_LISTING,
            "estimated_api_calls_for_77": 77 * ESTIMATED_CALLS_PER_LISTING,
            "errors": [],
            "warnings_unique_count": len(set(all_warnings)),
            "warnings_sample": sorted(set(all_warnings))[:5],
            "api_unsupported_manual_fields": list(API_DESTEKSIZ_ALANLAR),
            "items": sample_records,
        }
        save_json_atomic(Path(args.report_file), report)
        log(f"Dry-run tamamlandi. Rapor: {args.report_file}")
        return 0

    # 3) Canli taslak modu (Yalniz --confirm TAKVIM77_TASLAK ile calisir)
    repo_ops = Path(args.repo_ops) if args.repo_ops else None
    etsy_common, api, shop_id = load_etsy_client(repo_ops)

    # Pilot ilandan taxonomy_id oku
    pilot = api.get(f"/listings/{args.pilot_id}")
    taxonomy_id = int(pilot["taxonomy_id"])
    section_title = "2027 Couple Calendars"
    shop_section_id = resolve_shop_section_id(api, shop_id, section_title)
    if shop_section_id is None:
        log(f"[UYARI] Shop Section '{section_title}' bulunamadi; section_id bos birakilacak.")
    occasion_pair = resolve_occasion_property(api, taxonomy_id, "Anniversary")
    if occasion_pair is None:
        log("[UYARI] Taxonomy 'Occasion: Anniversary' property/value bulunamadi.")

    resume_id: int | None = int(args.resume_listing_id) if args.resume_listing_id else None
    if resume_id is not None and len(plans) != 1:
        raise SystemExit(
            f"DUR: --resume-listing-id yalniz tek bir cift (--pair) ile kullanilabilir "
            f"(secilen={len(plans)})."
        )

    existing_titles = fetch_existing_titles(api, shop_id) if resume_id is None else {}
    results = []
    for item, images, video_path, _ in plans:
        norm_title = item["title"].strip().lower()
        if resume_id is None and norm_title in existing_titles:
            log(
                f"  [ATLANDI] Cift ilan korumasi: {item['pair_id']} zaten var "
                f"(listing_id={existing_titles[norm_title]})"
            )
            continue
        res = run_live_listing(
            etsy_common=etsy_common,
            api=api,
            shop_id=shop_id,
            item=item,
            images=images,
            video_path=video_path,
            taxonomy_id=taxonomy_id,
            shop_section_id=shop_section_id,
            occasion_pair=occasion_pair,
            skip_video=args.skip_video,
            resume_listing_id=resume_id,
        )
        state["created"][item["pair_id"]] = res
        state["updated_at"] = utc_now_iso()
        save_json_atomic(state_path, state)
        taslak_etiket.sonuc_kapisi(res)
        existing_titles[norm_title] = res["listing_id"]
        results.append(res)
        time.sleep(0.5)

    report = {
        "mode": "live-draft-only",
        "generated_at": utc_now_iso(),
        "created_count": len(results),
        "api_calls": getattr(api, "calls", None),
        "quota_remaining": getattr(api, "remaining", None),
        "api_unsupported_manual_fields": list(API_DESTEKSIZ_ALANLAR),
        "results": results,
    }
    save_json_atomic(Path(args.report_file), report)
    log(f"Canli taslak kosusu bitti: {len(results)} yeni draft. Rapor: {args.report_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
