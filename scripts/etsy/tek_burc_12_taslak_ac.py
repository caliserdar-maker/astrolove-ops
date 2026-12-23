#!/usr/bin/env python3
"""
AstroLoveArt — 12 adet Tek Burc (T2 / Single Zodiac Prints) ilani toplu TASLAK (draft)
acici (Etsy Open API v3).

Kurallar:
- Kesinlikle YALNIZ state=draft olusturur; otomatik Publish / PATCH state=active YOK.
- 12 tek burc: ARIES, TAURUS, GEMINI, CANCER, LEO, VIRGO, LIBRA, SCORPIO,
  SAGITTARIUS, CAPRICORN, AQUARIUS, PISCES.
- Medya: 14 fotograf (1 burc kapagi + 7 ortak galeri karti + 6 tam sayfa renk karti)
  + 1 kalibreli 6 sn video (<= 5.90 MiB) + Alt-Text (<= 250 kar).
- Ayarlar: Digital (Made to order), I did / A finished product, Production partners BOS
  (Printify yok), $12.49 USD, Qty 999, Automatic renewal,
  Shop Section: Single Zodiac Prints.
- 3'lu Custom Options: yeni coklu-soru endpoint'i
  POST /shops/{shop_id}/listings/{listing_id}/personalization?supports_multiple_personalization_questions=true
- Cift ilan korumasi: durum JSON + canli magaza baslik eslesmesi.
- Kota guvenligi: etsy_common.KOTA_SINIRI = 10 (sert taban).

Ornek kullanim:
  python3 tek_burc_12_taslak_ac.py --dry-run --limit 3
  python3 tek_burc_12_taslak_ac.py --dry-run --sign SCORPIO
  python3 tek_burc_12_taslak_ac.py --limit 1 --confirm TEKBURC12_TASLAK
  python3 tek_burc_12_taslak_ac.py --sign SCORPIO --confirm TEKBURC12_TASLAK
  python3 tek_burc_12_taslak_ac.py --limit 12 --confirm TEKBURC12_TASLAK
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import taslak_etiket  # noqa: E402

# ----------------------------- Sabitler & Kilitler -----------------------------
ZODIAC_SIGNS: tuple[str, ...] = (
    "ARIES",
    "TAURUS",
    "GEMINI",
    "CANCER",
    "LEO",
    "VIRGO",
    "LIBRA",
    "SCORPIO",
    "SAGITTARIUS",
    "CAPRICORN",
    "AQUARIUS",
    "PISCES",
)

CONFIRM_TOKEN = "TEKBURC12_TASLAK"
SHOP_SECTION_TITLE = "Single Zodiac Digital"
EXPECTED_PRICE_USD = 12.49
EXPECTED_QUANTITY = 999
EXPECTED_CUSTOM_OPTIONS = 3
EXPECTED_IMAGES = 13

DEFAULT_MANIFEST = "ETSY_12_TEK_BURC_FINAL.json"
DEFAULT_SHARED_DIR = "shared"

MAX_VIDEO_MIB = 5.90
MAX_VIDEO_BYTES = int(MAX_VIDEO_MIB * 1024 * 1024)  # 6,186,598 bytes
MAX_TITLE_LEN = 140
MAX_TAG_LEN = 20
EXPECTED_TAGS = 13
MAX_ALT_LEN = 250
MAX_OPTION_NAME_LEN = 45
MAX_INSTRUCTIONS_LEN = 120
ESTIMATED_CALLS_PER_LISTING = 22  # 1 draft + 14 img + 1 video + 1 pers + 1 prop + 1 get + marj

# 7 ortak galeri karti (Slot 2..8) — manifestte media.shared_cards varsa onu kullanir
DEFAULT_SHARED_GALLERY_CARDS: list[tuple[str, str]] = [
    (
        "T2_FINAL_02_TASARIM_HIKAYESI_v3.png",
        "The story behind the design showing your zodiac sign at the center surrounded by 12 original hand-drawn couple symbols",
    ),
    (
        "T2_FINAL_02_KISISEL_ORNEK.png",
        "Personalized single zodiac sign digital print example featuring custom name in warm metallic gold look",
    ),
    (
        "T2_FINAL_03_ISIM_VE_TARIH.png",
        "Optional personalization comparison showing classic zodiac sign title or custom name and date edition",
    ),
    (
        "T2_FINAL_04_6_RENK.png",
        "Six background color theme options: Midnight Blue, Deep Black, Pure White, Burgundy Night, Emerald Night, Light Cream",
    ),
    (
        "T2_FINAL_05_5_BASKI_ORANI.png",
        "Five print-ready high resolution aspect ratios included: 2:3, 3:4, 4:5, 11x14 inches, and ISO A-series",
    ),
    (
        "T2_FINAL_06_NASIL_CALISIR.png",
        "How it works: choose color, add optional name and date, digital files delivered via Etsy Purchases within 12 hours",
    ),
]

# 6 tam sayfa renk karti (Slot 8..13) — manifestte media.color_cards varsa onu kullanir
DEFAULT_COLOR_CARDS: list[tuple[str, str]] = [
    (
        "T2_FINAL_07_MIDNIGHT_BLUE.png",
        "Full-page single zodiac sign digital print preview in Midnight Blue background theme",
    ),
    (
        "T2_FINAL_08_DEEP_BLACK.png",
        "Full-page single zodiac sign digital print preview in Deep Black background theme",
    ),
    (
        "T2_FINAL_09_PURE_WHITE.png",
        "Full-page single zodiac sign digital print preview in Pure White background theme",
    ),
    (
        "T2_FINAL_10_BURGUNDY_NIGHT.png",
        "Full-page single zodiac sign digital print preview in Burgundy Night background theme",
    ),
    (
        "T2_FINAL_11_EMERALD_NIGHT.png",
        "Full-page single zodiac sign digital print preview in Emerald Night background theme",
    ),
    (
        "T2_FINAL_12_LIGHT_CREAM.png",
        "Full-page single zodiac sign digital print preview in Light Cream background theme",
    ),
]

# etsy_common.py AI_BEYAN / ARTWORK_NOTE kontrolu icin kabul edilen metinler
TEK_BURC_ARTWORK_NOTES: tuple[str, ...] = (
    "Every couple symbol is an original hand-drawn AstroLoveArt design.",
    "Every couple symbol is an original AstroLoveArt design, drawn by hand.",
    "Every fusion symbol is an original AstroLoveArt design, drawn by hand.",
)

# Etsy v3 disi / Shop Manager'da tek seferlik dokunus gerektiren alanlar
API_DESTEKSIZ_ALANLAR = (
    "digital_content_creation='Created by me' (Etsy v3 OpenAPI'de dogrudan alan yok; panelden teyit)",
    "etsy_ads='ON' / 'Greater visibility' (Etsy Ads icin public Open API v3 ucu yok)",
    "sale_discount_pct (baz fiyat $12.49 API ile yazilir; kampanya indirimi Shop Manager'da)",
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


def get_sign_id(item: dict[str, Any]) -> str:
    return str(item.get("sign_id") or item.get("sign") or "").strip().upper()


def resolve_media_path(raw_path: str, filename: str, search_dirs: list[Path]) -> Path:
    """Manifestteki yolu veya verilen klasorlerdeki dosya adini cozer."""
    if filename:
        for d in search_dirs:
            cand = d / filename
            if cand.is_file():
                return cand
    if raw_path:
        p = Path(raw_path)
        if p.is_file():
            return p
    if filename and search_dirs:
        return search_dirs[0] / filename
    return Path(raw_path or filename)


def build_alt_text_cover(item: dict[str, Any]) -> str:
    sign_display = str(item.get("sign") or get_sign_id(item).title())
    text = (
        f"{sign_display} single sign zodiac ring print on smooth Midnight Blue background "
        f"showing 11 other signs plus {sign_display}, digital PDF wall art"
    )
    return text[:MAX_ALT_LEN]


def _normalize_card_entries(
    raw_cards: Any,
    fallback: list[tuple[str, str]],
) -> list[tuple[str, str]]:
    """Manifestteki shared_cards / color_cards listesini (filename, alt_text) ikililerine cevirir."""
    if not raw_cards:
        return list(fallback)
    out: list[tuple[str, str]] = []
    for entry in raw_cards:
        if isinstance(entry, dict):
            fname = str(entry.get("filename") or entry.get("file") or "").strip()
            alt = str(entry.get("alt_text") or entry.get("alt") or "").strip()
            if fname:
                out.append((fname, alt[:MAX_ALT_LEN]))
        elif isinstance(entry, (list, tuple)) and len(entry) >= 2:
            out.append((str(entry[0]).strip(), str(entry[1]).strip()[:MAX_ALT_LEN]))
        elif isinstance(entry, str) and entry.strip():
            out.append((entry.strip(), ""))
    return out if out else list(fallback)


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
    """Manifestteki 3 custom_options -> Etsy v3 updateListingPersonalization govdesi."""
    questions: list[dict[str, Any]] = []
    for opt in custom_options:
        otype = str(opt.get("type", "")).strip().lower()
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
                q["instructions"] = str(opt["instructions"]).strip()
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
    ls = item.get("listing_settings") or {}
    payload: dict[str, Any] = {
        "quantity": int(ls.get("quantity", EXPECTED_QUANTITY)),
        "title": item["title"],
        "description": item["description"],
        "price": float(ls.get("price_usd", EXPECTED_PRICE_USD)),
        "who_made": "i_did",
        "when_made": "made_to_order",
        "is_supply": "false",
        "type": "download",
        "should_auto_renew": (
            "true"
            if str(ls.get("renewal", "Automatic")).strip().lower() == "automatic"
            else "false"
        ),
        "tags": taslak_etiket.etiket_alani(item["tags"]),   # liste gonderilirse Etsy yalniz SON etiketi tutar (23 Ara)
        # production_partner_ids bilincli olarak BOS birakilir (Printify yok)
    }
    if ls.get("width_in") is not None and ls.get("length_in") is not None:
        payload["item_width"] = float(ls["width_in"])
        payload["item_length"] = float(ls["length_in"])
        payload["item_dimensions_unit"] = "in"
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
    manifest_shared_cards: list[tuple[str, str]],
    manifest_color_cards: list[tuple[str, str]],
) -> tuple[list[dict[str, Any]], Path, list[str], list[str]]:
    """Ilan verilerini ve 14+1 medyayi yerel olarak dogrular. -> (images, video_path, errors, warnings)"""
    errors: list[str] = []
    warnings: list[str] = []
    sign_id = get_sign_id(item)

    if sign_id not in ZODIAC_SIGNS:
        errors.append(f"{sign_id or 'UNKNOWN'}: gecersiz burc kimligi (12 burctan biri olmali)")

    # Baslik kontrolleri (Etsy Open API v3 kurallari)
    title = str(item.get("title", ""))
    if not title or len(title) > MAX_TITLE_LEN:
        errors.append(f"{sign_id}: baslik uzunlugu gecersiz ({len(title)} > {MAX_TITLE_LEN})")
    for ch in "%:&+":
        if title.count(ch) > 1:
            errors.append(f"{sign_id}: baslikta '{ch}' birden fazla geciyor (Etsy kurali)")

    # Etiket kontrolleri
    tags = item.get("tags") or []
    if len(tags) != EXPECTED_TAGS:
        errors.append(f"{sign_id}: etiket sayisi {len(tags)} != {EXPECTED_TAGS}")
    for tg in tags:
        if len(str(tg)) > MAX_TAG_LEN:
            errors.append(f"{sign_id}: etiket 20 karakteri asiyor: {tg!r} ({len(str(tg))})")

    # Aciklama & etsy_common.py AI beyan kapisi uyari kontrolu
    desc = str(item.get("description", ""))
    if not desc:
        errors.append(f"{sign_id}: aciklama bos")
    elif "We use AI tools to help create the artwork" not in desc:
        if any(note in desc for note in TEK_BURC_ARTWORK_NOTES):
            warnings.append(
                f"{sign_id}: aciklamada AI_BEYAN yok, ARTWORK NOTE var -> "
                "canli kosuda etsy_common.py icinde uygun artwork_kabul baglami gerekir"
            )
        else:
            errors.append(f"{sign_id}: aciklamada ne AI_BEYAN ne de tanimli ARTWORK NOTE bulundu")

    # 3'lu Custom Options kontrolleri
    opts = item.get("custom_options") or []
    if len(opts) != EXPECTED_CUSTOM_OPTIONS:
        errors.append(f"{sign_id}: custom_options sayisi {len(opts)} != {EXPECTED_CUSTOM_OPTIONS}")
    for opt in opts:
        name = str(opt.get("name", ""))
        if not name or len(name) > MAX_OPTION_NAME_LEN:
            errors.append(f"{sign_id}: custom option adi gecersiz: {name!r}")
        instr = str(opt.get("instructions") or "")
        if instr and len(instr) > MAX_INSTRUCTIONS_LEN:
            errors.append(f"{sign_id}: option instructions > {MAX_INSTRUCTIONS_LEN}: {len(instr)}")
        otype = str(opt.get("type", "")).strip().lower()
        if otype == "dropdown":
            if not opt.get("options"):
                errors.append(f"{sign_id}: dropdown secenekleri bos: {name!r}")
            for lbl in opt.get("options") or []:
                if not (1 <= len(str(lbl)) <= 20):
                    errors.append(f"{sign_id}: dropdown secenek etiketi 1..20 disi: {lbl!r}")
        elif otype in ("text", "text_input"):
            try:
                _ = resolve_max_allowed_characters(opt)
            except ValueError as exc:
                errors.append(f"{sign_id}: {exc}")
        else:
            errors.append(f"{sign_id}: desteklenmeyen custom option turu: {otype!r}")

    # Fiyat, stok, renewal ve production partners kontrolleri
    ls = item.get("listing_settings") or {}
    if float(ls.get("price_usd", 0)) != EXPECTED_PRICE_USD:
        errors.append(f"{sign_id}: fiyat {EXPECTED_PRICE_USD:.2f} degil ({ls.get('price_usd')})")
    if int(ls.get("quantity", 0)) != EXPECTED_QUANTITY:
        errors.append(f"{sign_id}: stok {EXPECTED_QUANTITY} degil ({ls.get('quantity')})")
    renewal = str(ls.get("renewal", "Automatic")).strip().lower()
    if renewal != "automatic":
        errors.append(f"{sign_id}: renewal 'Automatic' olmali ({ls.get('renewal')})")
    pp = str(ls.get("production_partners", "NONE")).strip().upper()
    if pp not in ("", "NONE", "BOS", "EMPTY"):
        errors.append(f"{sign_id}: production_partners bos olmali ({ls.get('production_partners')})")

    # Medya: 14 gorsel (1 kapak + 7 ortak kart + 6 renk karti)
    m = item.get("media") or {}
    cover_path = resolve_media_path(
        str(m.get("cover_path", "")),
        str(m.get("cover_filename", "")),
        media_dirs,
    )
    images: list[dict[str, Any]] = [
        {"rank": 1, "kind": "cover", "path": cover_path, "alt_text": build_alt_text_cover(item)}
    ]
    item_shared = _normalize_card_entries(m.get("shared_cards"), manifest_shared_cards)
    item_colors = _normalize_card_entries(m.get("color_cards"), manifest_color_cards)
    rank = 2
    cards_root = Path("_work/cards")
    sign_cards_dir = cards_root / sign_id
    if not sign_cards_dir.is_dir():
        drive_root = os.environ.get("DRIVE_ROOT", "").strip()
        if drive_root:
            import subprocess, zipfile
            zips_dir = Path("_work/cards_zips")
            zips_dir.mkdir(parents=True, exist_ok=True)
            if not list(zips_dir.glob("*.zip")):
                subprocess.run(["rclone", "copy", f"{drive_root}/cards_zips", str(zips_dir), "-q"], check=False)
            cards_root.mkdir(parents=True, exist_ok=True)
            for zf in sorted(zips_dir.glob("*.zip")):
                with zipfile.ZipFile(zf, "r") as z:
                    z.extractall(cards_root)
    def _sign_card_path(fn: str) -> Path:
        base = Path(fn).name
        if base.startswith("T2_") and not base.startswith(f"T2_{sign_id}_"):
            cand = sign_cards_dir / base.replace("T2_", f"T2_{sign_id}_", 1)
            if cand.is_file():
                return cand
        return sign_cards_dir / base
    for fname, alt in item_shared:
        images.append(
            {
                "rank": rank,
                "kind": "shared",
                "path": _sign_card_path(fname),
                "alt_text": (alt or f"{sign_id.title()} zodiac print gallery detail")[:MAX_ALT_LEN],
            }
        )
        rank += 1
    for fname, alt in item_colors:
        images.append(
            {
                "rank": rank,
                "kind": "color",
                "path": _sign_card_path(fname),
                "alt_text": (alt or f"{sign_id.title()} zodiac print color theme preview")[:MAX_ALT_LEN],
            }
        )
        rank += 1

    if len(images) != EXPECTED_IMAGES:
        errors.append(f"{sign_id}: gorsel sayisi {len(images)} != {EXPECTED_IMAGES}")
    for img in images:
        if not img["path"].is_file():
            errors.append(f"{sign_id}: gorsel eksik (rank {img['rank']}): {img['path']}")

    # Medya: 1 kalibreli 6 sn video (<= 5.90 MiB)
    video_path = resolve_media_path(
        str(m.get("video_path", "")),
        str(m.get("video_filename", "")),
        media_dirs,
    )
    if not video_path.is_file():
        errors.append(f"{sign_id}: video eksik: {video_path}")
    else:
        vsize = video_path.stat().st_size
        if vsize > MAX_VIDEO_BYTES:
            errors.append(
                f"{sign_id}: video boyutu {vsize / (1024 * 1024):.3f} MiB > {MAX_VIDEO_MIB} MiB"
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
) -> dict[str, Any]:
    uploaded_images = []
    for img in images:
        mime = "image/jpeg" if img["path"].suffix.lower() in (".jpg", ".jpeg") else "image/png"
        with open(img["path"], "rb") as fh:
            resp = api.post_file(
                f"/shops/{shop_id}/listings/{listing_id}/images",
                files={"image": (img["path"].name, fh, mime)},
                data={"rank": str(img["rank"]), "alt_text": img["alt_text"]},
                tekrar=1,
            )
        uploaded_images.append(resp.get("listing_image_id"))

    video_id = None
    if not skip_video:
        with open(video_path, "rb") as fh:
            resp = api.post_file(
                f"/shops/{shop_id}/listings/{listing_id}/videos",
                files={"video": (video_path.name, fh, "video/mp4")},
                data={"name": video_path.name},
                tekrar=1,
            )
        video_id = resp.get("video_id")
    return {"image_ids": uploaded_images, "video_id": video_id}


def pick_artwork_context(etsy_common: Any, description: str) -> Any:
    """Aciklamadaki ARTWORK_NOTE metnine uygun etsy_common baglam yoneticisini secer."""
    if "We use AI tools to help create the artwork" in description:
        return None
    if (
        "Every symbol is an original hand-drawn AstroLoveArt design." in description
        or "Every zodiac pair symbol is an original hand-drawn AstroLoveArt design" in description
    ):
        for name in ("artwork_kabul_tek_burc", "artwork_kabul", "artwork_kabul_dijital"):
            ctx = getattr(etsy_common, name, None)
            if ctx is not None:
                return ctx
    if "Every couple symbol is an original hand-drawn AstroLoveArt design." in description:
        return getattr(etsy_common, "artwork_kabul_takvim", None)
    if "Every couple symbol is an original AstroLoveArt design, drawn by hand." in description:
        return getattr(etsy_common, "artwork_kabul_dijital", None)
    if "Every fusion symbol is an original AstroLoveArt design, drawn by hand." in description:
        return getattr(etsy_common, "artwork_kabul", None)
    return None


def run_live_listing(
    etsy_common: Any,
    api: Any,
    shop_id: str,
    item: dict[str, Any],
    images: list[dict[str, Any]],
    video_path: Path,
    taxonomy_id: int | None,
    shop_section_id: int | None,
    occasion_pair: tuple[int, int] | None,
    skip_video: bool,
) -> dict[str, Any]:
    # Kesinlikle taslak modu: bu fonksiyon icinde hicbir PATCH state=active yoktur.
    sign_id = get_sign_id(item)
    payload = build_draft_payload(item, taxonomy_id=taxonomy_id, shop_section_id=shop_section_id)
    api.kota_kapisi(f"{sign_id} taslak")

    ctx_factory = pick_artwork_context(etsy_common, item["description"])
    if ctx_factory is not None:
        with ctx_factory():
            created = api._call("POST", f"/shops/{shop_id}/listings", data=payload, tek=True)
    else:
        created = api._call("POST", f"/shops/{shop_id}/listings", data=payload, tek=True)

    listing_id = int(created["listing_id"])
    log(f"  [OK] Draft olusturuldu: {sign_id} -> listing_id={listing_id} (state={created.get('state')})")

    # 3'lu Custom Options (yeni coklu-soru endpoint'i)
    pers_body = build_personalization_payload(item["custom_options"])
    api.post_json(
        f"/shops/{shop_id}/listings/{listing_id}/personalization?supports_multiple_personalization_questions=true",
        pers_body,
    )
    log(f"  [OK] 3 Custom Options yazildi: {listing_id}")

    # Occasion (opsiyonel; manifestte belirtilmisse)
    if occasion_pair is not None:
        prop_id, val_id = occasion_pair
        occ_name = str((item.get("listing_settings") or {}).get("occasion", "Birthday"))
        api.put_json(
            f"/shops/{shop_id}/listings/{listing_id}/properties/{prop_id}",
            {"value_ids": [val_id], "values": [occ_name]},
        )
        log(f"  [OK] Occasion: {occ_name} yazildi: {listing_id}")

    # 14 gorsel + 1 video
    media_res = upload_listing_media(api, shop_id, listing_id, images, video_path, skip_video=skip_video)
    log(
        f"  [OK] Medya yuklendi: {len(media_res['image_ids'])} gorsel, "
        f"video_id={media_res['video_id']}"
    )

    # Geri okuma dogrulamasi (salt GET)
    check = api.get(f"/listings/{listing_id}", params={"includes": "images,videos,personalization"})
    state_actual = check.get("state")
    if state_actual != "draft":
        raise SystemExit(f"DUR: Guvenlik ihlali! {listing_id} state={state_actual!r} != 'draft'")

    return {
        "sign_id": sign_id,
        "listing_id": listing_id,
        "state": state_actual,
        "etiket_ok": taslak_etiket.etiket_tamam(item["tags"], check.get("tags")),
        "images_uploaded": len(media_res["image_ids"]),
        "video_id": media_res["video_id"],
        "created_at": utc_now_iso(),
    }


# ----------------------------- CLI -----------------------------
def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="AstroLoveArt 12 adet Tek Burc (T2) toplu TASLAK acici")
    ap.add_argument("--manifest", default=DEFAULT_MANIFEST, help="12 Tek Burc final manifest JSON yolu")
    ap.add_argument(
        "--media-dir",
        action="append",
        default=[],
        help="Burc kapak ve video arama klasoru (birden fazla verilebilir)",
    )
    ap.add_argument("--shared-dir", default=DEFAULT_SHARED_DIR, help="Ortak 7 kart + 6 renk karti klasoru")
    ap.add_argument("--state-file", default="tek_burc_12_durum.json", help="Idempotent durum JSON dosyasi")
    ap.add_argument("--report-file", default="tek_burc_12_rapor.json", help="Kuru/canli kosu rapor JSON dosyasi")
    ap.add_argument("--repo-ops", default="", help="repo_ops kok dizini (etsy_common.py icin)")
    ap.add_argument("--dry-run", action="store_true", help="Etsy'ye hicbir istek atmadan yerel dogrulama yap")
    ap.add_argument("--limit", type=int, default=0, help="En fazla kac ilan islensin (0 = hepsi; ilk test: 1)")
    ap.add_argument("--sign", default="", help="Yalniz tek burc isle (or. SCORPIO)")
    ap.add_argument("--skip-video", action="store_true", help="Video yuklemesini atla")
    ap.add_argument("--pilot-id", default="", help="Taxonomy referans listing_id (opsiyonel; manifest taxonomy_id oncelikli)")
    ap.add_argument("--confirm", default="", help=f"Canli yazim icin tam olarak {CONFIRM_TOKEN}")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    manifest_path = Path(args.manifest)
    if not manifest_path.is_file():
        raise SystemExit(f"HATA: manifest bulunamadi: {manifest_path}")

    manifest = load_json(manifest_path)
    all_listings: list[dict[str, Any]] = manifest.get("listings") or []
    remaining = list(all_listings)

    if args.sign:
        target_sign = args.sign.strip().upper()
        if target_sign not in ZODIAC_SIGNS:
            raise SystemExit(f"HATA: gecersiz burc: {target_sign!r}. Gecerli: {', '.join(ZODIAC_SIGNS)}")
        remaining = [x for x in remaining if get_sign_id(x) == target_sign]
        if not remaining:
            raise SystemExit(f"HATA: burc manifestte bulunamadi: {target_sign}")

    state_path = Path(args.state_file)
    state: dict[str, Any] = load_json(state_path, default={"created": {}, "updated_at": None})
    taslak_etiket.durum_kapisi(state.get("created"))
    already_done = set((state.get("created") or {}).keys())

    todo = [x for x in remaining if get_sign_id(x) not in already_done]
    if args.limit and args.limit > 0:
        todo = todo[: args.limit]

    shared_dir = Path(args.shared_dir)
    media_dirs = [Path(d) for d in args.media_dir] if args.media_dir else [shared_dir]
    manifest_shared_cards = _normalize_card_entries(
        manifest.get("shared_cards"), DEFAULT_SHARED_GALLERY_CARDS
    )
    manifest_color_cards = _normalize_card_entries(
        manifest.get("color_cards"), DEFAULT_COLOR_CARDS
    )

    log(f"Manifest: {manifest_path.name} (version={manifest.get('version')}, toplam={len(all_listings)})")
    log(f"Secilen burc: {len(remaining)} | onceki tamam: {len(already_done)} | bu kosu: {len(todo)}")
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
        images, video_path, errs, warns = validate_item(
            item,
            media_dirs=media_dirs,
            shared_dir=shared_dir,
            manifest_shared_cards=manifest_shared_cards,
            manifest_color_cards=manifest_color_cards,
        )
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
            sign_id = get_sign_id(item)
            vbytes = video_path.stat().st_size
            sample_records.append(
                {
                    "sign_id": sign_id,
                    "title": item["title"],
                    "title_len": len(item["title"]),
                    "tags_count": len(item["tags"]),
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
                f"  [DRY-RUN OK] {sign_id} | title={len(item['title'])}ch | "
                f"tags={len(item['tags'])}/13 | imgs={len(images)} | "
                f"video={vbytes / (1024 * 1024):.3f} MiB | 3 custom options"
            )
        report = {
            "mode": "dry-run",
            "generated_at": utc_now_iso(),
            "manifest_version": manifest.get("version"),
            "shop_section": SHOP_SECTION_TITLE,
            "price_usd": EXPECTED_PRICE_USD,
            "quantity": EXPECTED_QUANTITY,
            "remaining_total": len(remaining),
            "checked_count": len(plans),
            "estimated_api_calls_for_batch": len(plans) * ESTIMATED_CALLS_PER_LISTING,
            "estimated_api_calls_for_12": 12 * ESTIMATED_CALLS_PER_LISTING,
            "errors": [],
            "warnings_unique_count": len(set(all_warnings)),
            "warnings_sample": sorted(set(all_warnings))[:5],
            "api_unsupported_manual_fields": list(API_DESTEKSIZ_ALANLAR),
            "items": sample_records,
        }
        save_json_atomic(Path(args.report_file), report)
        log(f"Dry-run tamamlandi. Rapor: {args.report_file}")
        return 0

    # 3) Canli taslak modu (Yalniz --confirm TEKBURC12_TASLAK ile calisir)
    repo_ops = Path(args.repo_ops) if args.repo_ops else None
    etsy_common, api, shop_id = load_etsy_client(repo_ops)

    taxonomy_id: int | None = None
    if manifest.get("taxonomy_id") is not None:
        taxonomy_id = int(manifest["taxonomy_id"])
    elif args.pilot_id:
        pilot = api.get(f"/listings/{args.pilot_id}")
        taxonomy_id = int(pilot["taxonomy_id"])
    else:
        log("[UYARI] taxonomy_id manifestte veya --pilot-id ile verilmedi.")

    shop_section_id = resolve_shop_section_id(api, shop_id, SHOP_SECTION_TITLE)
    if shop_section_id is None:
        log(f"[UYARI] Shop Section '{SHOP_SECTION_TITLE}' bulunamadi; section_id bos birakilacak.")

    occasion_pair = None
    if taxonomy_id is not None:
        occ_name = str(manifest.get("occasion") or "Birthday")
        occasion_pair = resolve_occasion_property(api, taxonomy_id, occ_name)
        if occasion_pair is None:
            log(f"[UYARI] Taxonomy 'Occasion: {occ_name}' property/value bulunamadi.")

    existing_titles = fetch_existing_titles(api, shop_id)
    results = []
    for item, images, video_path, _ in plans:
        sign_id = get_sign_id(item)
        norm_title = item["title"].strip().lower()
        if norm_title in existing_titles:
            log(
                f"  [ATLANDI] Cift ilan korumasi: {sign_id} zaten var "
                f"(listing_id={existing_titles[norm_title]})"
            )
            continue
        item_tax = int(item["taxonomy_id"]) if item.get("taxonomy_id") is not None else taxonomy_id
        res = run_live_listing(
            etsy_common=etsy_common,
            api=api,
            shop_id=shop_id,
            item=item,
            images=images,
            video_path=video_path,
            taxonomy_id=item_tax,
            shop_section_id=shop_section_id,
            occasion_pair=occasion_pair,
            skip_video=args.skip_video,
        )
        state["created"][sign_id] = res
        state["updated_at"] = utc_now_iso()
        save_json_atomic(state_path, state)
        taslak_etiket.sonuc_kapisi(res)
        existing_titles[norm_title] = res["listing_id"]
        results.append(res)
        time.sleep(0.5)

    report = {
        "mode": "live-draft-only",
        "generated_at": utc_now_iso(),
        "shop_section": SHOP_SECTION_TITLE,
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
