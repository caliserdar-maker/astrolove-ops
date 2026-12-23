#!/usr/bin/env python3
"""
AstroLoveArt — 12 adet Tek Burc Fiziksel Poster (Single Zodiac Posters) ilani
toplu TASLAK (draft) acici (Etsy Open API v3).

Kurallar:
- Kesinlikle YALNIZ state=draft olusturur; otomatik Publish / PATCH state=active YOK.
- 12 tek burc: ARIES, TAURUS, GEMINI, CANCER, LEO, VIRGO, LIBRA, SCORPIO,
  SAGITTARIUS, CAPRICORN, AQUARIUS, PISCES.
- Medya: 13 fotograf (1 burc kapagi + 6 ortak galeri karti + 6 tam sayfa renk karti)
  + 1 kalibreli 6 sn video (<= 5.90 MiB) + Alt-Text (<= 250 kar).
- Fiziksel ilan ayarlari:
  * type="physical", state="draft"
  * who_made="i_did", when_made="made_to_order", is_supply="false"
  * Shop Section: "Single Zodiac Posters"
  * Canli modda mevcut aktif "Couple Wall Posters" ilanindan (veya /shipping-profiles,
    /production-partners, /policies/return uclarindan) shipping_profile_id,
    return_policy_id, production_partner_ids ve taxonomy_id otomatik cozulur.
- Envanter (14 boyut x fiyat matrisi):
  * createDraftListing sonrasi PUT /application/listings/{listing_id}/inventory
  * 5x7 in ($37.49) .. 24x36 in ($124.99), her biri quantity=999, Size varyasyonu.
- Personalization (3 soru):
  * Background Color (dropdown, 6 renk), Name (Optional) (text_input + max_allowed_characters),
    Optional Birth Date or Short Note (text_input + max_allowed_characters).
  * POST /shops/{shop_id}/listings/{listing_id}/personalization?supports_multiple_personalization_questions=true
- Cift ilan korumasi: durum JSON + canli magaza baslik eslesmesi +
  Single Zodiac Posters bolumu icinde burc adi cakisma kontrolu.
- Kota guvenligi: etsy_common.KOTA_SINIRI = 10 (sert taban).

Ornek kullanim:
  python3 tek_burc_poster_12_taslak_ac.py --dry-run --limit 0
  python3 tek_burc_poster_12_taslak_ac.py --dry-run --sign SCORPIO
  python3 tek_burc_poster_12_taslak_ac.py --limit 1 --confirm TEKBURC_POSTER12_TASLAK
  python3 tek_burc_poster_12_taslak_ac.py --sign SCORPIO --confirm TEKBURC_POSTER12_TASLAK
  python3 tek_burc_poster_12_taslak_ac.py --limit 12 --confirm TEKBURC_POSTER12_TASLAK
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

CONFIRM_TOKEN = "TEKBURC_POSTER12_TASLAK"
SHOP_SECTION_TITLE = "Single Zodiac Posters"
REFERENCE_SECTION_TITLE = "Couple Wall Posters"

EXPECTED_PRICE_MIN_USD = 37.49
EXPECTED_PRICE_MAX_USD = 124.99
EXPECTED_SIZE_COUNT = 14
EXPECTED_QUANTITY = 999
EXPECTED_MANIFEST_CUSTOM_OPTIONS = 4
EXPECTED_PERSONALIZATION_QUESTIONS = 3
EXPECTED_IMAGES = 13
DEFAULT_SIZE_PROPERTY_ID = 513  # Etsy Custom property 1 ("Size")
KOTA_SINIRI_TABAN = 10

DEFAULT_MANIFEST = "/working_dir/c_202c28dd5f431618/ETSY_12_TEK_BURC_POSTER_FINAL_20261220.json"
DEFAULT_MEDIA_DIR = "/working_dir/c_e92c6cc681beef3f/cikti_12_tek_burc_poster"
DEFAULT_SHARED_DIR = "/working_dir/c_8c672396e18df276/cikti_t2_poster_kalin"

MAX_VIDEO_MIB = 5.90
MAX_VIDEO_BYTES = int(MAX_VIDEO_MIB * 1024 * 1024)  # 6,186,598 bytes
MAX_TITLE_LEN = 140
MAX_TAG_LEN = 20
EXPECTED_TAGS = 13
MAX_ALT_LEN = 250
MAX_OPTION_NAME_LEN = 45
MAX_INSTRUCTIONS_LEN = 120
ESTIMATED_CALLS_PER_LISTING = 22  # 1 draft + 1 inv + 1 pers + 13 img + 1 video + 1 prop + 1 get + marj

MAX_ALLOWED_CHARS_MIN = 1
MAX_ALLOWED_CHARS_MAX = 1024
DEFAULT_TEXT_NAME_MAX_CHARS = 50
DEFAULT_TEXT_OPTIONAL_MAX_CHARS = 500
DEFAULT_TEXT_GENERAL_MAX_CHARS = 256

# 6 ortak galeri karti (Slot 2..7) — cikti_t2_poster_kalin
DEFAULT_SHARED_GALLERY_CARDS: list[tuple[str, str]] = [
    (
        "T2_POSTER_02_TASARIM_HIKAYESI.png",
        "The story behind the design showing your zodiac sign at the center surrounded by 12 original hand-drawn couple symbols",
    ),
    (
        "T2_POSTER_02_KISISEL_ORNEK.png",
        "Personalized single zodiac sign unframed matte poster preview featuring custom name in printed gold effect",
    ),
    (
        "T2_POSTER_03_ISIM_VE_TARIH.png",
        "Optional personalization comparison showing classic zodiac sign title or custom name and birth date edition",
    ),
    (
        "T2_POSTER_04_6_RENK.png",
        "Six background color theme options: Midnight Blue, Deep Black, Pure White, Burgundy Night, Emerald Night, Light Cream",
    ),
    (
        "T2_POSTER_05_14_POSTER_BOYUTU.png",
        "Poster size guide showing all 14 unframed print sizes from 5x7 in to 24x36 in including A4, A3, and A2",
    ),
    (
        "T2_POSTER_06_NASIL_CALISIR.png",
        "How to order: choose poster size and background color, add optional name and date, printed to order and shipped",
    ),
]

# 6 tam sayfa renk karti (Slot 8..13) — cikti_t2_poster_kalin
DEFAULT_COLOR_CARDS: list[tuple[str, str]] = [
    (
        "T2_POSTER_07_MIDNIGHT_BLUE.png",
        "Full-page single zodiac sign unframed matte poster preview in Midnight Blue background theme",
    ),
    (
        "T2_POSTER_08_DEEP_BLACK.png",
        "Full-page single zodiac sign unframed matte poster preview in Deep Black background theme",
    ),
    (
        "T2_POSTER_09_PURE_WHITE.png",
        "Full-page single zodiac sign unframed matte poster preview in Pure White background theme",
    ),
    (
        "T2_POSTER_10_BURGUNDY_NIGHT.png",
        "Full-page single zodiac sign unframed matte poster preview in Burgundy Night background theme",
    ),
    (
        "T2_POSTER_11_EMERALD_NIGHT.png",
        "Full-page single zodiac sign unframed matte poster preview in Emerald Night background theme",
    ),
    (
        "T2_POSTER_12_LIGHT_CREAM.png",
        "Full-page single zodiac sign unframed matte poster preview in Light Cream background theme",
    ),
]

# etsy_common.py AI_BEYAN / ARTWORK_NOTE kontrolu icin kabul edilen metinler
TEK_BURC_POSTER_ARTWORK_NOTES: tuple[str, ...] = (
    "Every symbol is an original hand-drawn AstroLoveArt design.",
    "Every zodiac pair symbol is an original hand-drawn AstroLoveArt design",
    "Every couple symbol is an original hand-drawn AstroLoveArt design.",
    "Every couple symbol is an original AstroLoveArt design, drawn by hand.",
    "Every fusion symbol is an original AstroLoveArt design, drawn by hand.",
)

# Etsy v3 disi / Shop Manager'da tek seferlik dokunus gerektiren alanlar
API_DESTEKSIZ_ALANLAR = (
    "etsy_ads='ON' / 'Greater visibility' (Etsy Ads icin public Open API v3 ucu yok)",
    "sale_discount_pct (14 boyut fiyatlari API ile yazilir; kampanya indirimi Shop Manager'da)",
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


def get_settings(item: dict[str, Any]) -> dict[str, Any]:
    return item.get("listing_settings") or item.get("settings") or {}


def get_materials_list(ls: dict[str, Any]) -> list[str]:
    raw = ls.get("materials")
    if isinstance(raw, list):
        return [str(x).strip() for x in raw if str(x).strip()]
    if isinstance(raw, str) and raw.strip():
        return [part.strip() for part in raw.split(",") if part.strip()]
    return []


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
    for entry in item.get("alt_texts") or []:
        if int(entry.get("slot", 0)) == 1 and entry.get("alt_text"):
            return str(entry["alt_text"]).strip()[:MAX_ALT_LEN]
    sign_display = str(item.get("sign") or get_sign_id(item).title())
    text = (
        f"Unframed wall poster cover for {sign_display} single zodiac sign art showing printed gold effect emblem, "
        f"eclipse arc, 12 zodiac pair symbols ring, and {sign_display} title on radial Midnight Blue background."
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


def is_size_option(opt: dict[str, Any]) -> bool:
    name_l = str(opt.get("name", "")).strip().lower()
    return name_l in ("poster size", "size")


def build_personalization_payload(custom_options: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Poster Size varyasyon olarak inventory'ye yazildigi icin,
    kalan 3 secenek (Background Color + Name (Optional) + Optional Birth Date or Short Note)
    -> Etsy v3 updateListingPersonalization govdesine cevrilir.
    """
    questions: list[dict[str, Any]] = []
    for opt in custom_options:
        if is_size_option(opt):
            continue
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


def build_inventory_payload(
    item: dict[str, Any],
    size_property_id: int = DEFAULT_SIZE_PROPERTY_ID,
    readiness_state_id: int | None = None,
) -> dict[str, Any]:
    """
    Etsy Open API v3 PUT /application/listings/{listing_id}/inventory govdesi.
    14 boyut ve fiyat matrisi (5x7 in $37.49 .. 24x36 in $124.99), her biri quantity=999.
    """
    ls = get_settings(item)
    size_table = ls.get("size_price_table") or []
    qty = int(ls.get("quantity", EXPECTED_QUANTITY))
    products: list[dict[str, Any]] = []
    for row in size_table:
        size_label = str(row["size"]).strip()
        price_usd = round(float(row["price_usd"]), 2)
        products.append(
            {
                "property_values": [
                    {
                        "property_id": int(size_property_id),
                        "property_name": "Size",
                        "values": [size_label],
                    }
                ],
                "offerings": [
                    {
                        "price": price_usd,
                        "quantity": qty,
                        "is_enabled": True,
                        **({"readiness_state_id": int(readiness_state_id)} if readiness_state_id is not None else {}),
                    }
                ],
            }
        )
    return {
        "products": products,
        "price_on_property": [int(size_property_id)],
        "quantity_on_property": [],
        "sku_on_property": [],
    }


def build_draft_payload(
    item: dict[str, Any],
    taxonomy_id: int | None,
    shop_section_id: int | None,
    shipping_profile_id: int | None = None,
    return_policy_id: int | None = None,
    readiness_state_id: int | None = None,
    production_partner_ids: list[int] | None = None,
) -> dict[str, Any]:
    """Etsy v3 createDraftListing form-encoded govdesi. type='physical', state HER ZAMAN draft."""
    ls = get_settings(item)
    size_table = ls.get("size_price_table") or []
    if size_table:
        base_price = min(float(r["price_usd"]) for r in size_table)
    else:
        base_price = float(ls.get("price_usd", EXPECTED_PRICE_MIN_USD))

    renewal_raw = str(ls.get("renewal_option") or ls.get("renewal") or "Automatic").strip().lower()
    payload: dict[str, Any] = {
        "quantity": int(ls.get("quantity", EXPECTED_QUANTITY)),
        "title": item["title"],
        "description": item["description"],
        "price": round(base_price, 2),
        "who_made": "i_did",
        "when_made": "made_to_order",
        "is_supply": "false",
        "type": "physical",
        "should_auto_renew": "true" if renewal_raw == "automatic" else "false",
        "tags": taslak_etiket.etiket_alani(item["tags"]),   # liste gonderilirse Etsy yalniz SON etiketi tutar (23 Ara)
    }
    materials = get_materials_list(ls)
    if materials:
        payload["materials"] = taslak_etiket.malzeme_alani(materials)
    if taxonomy_id is not None:
        payload["taxonomy_id"] = int(taxonomy_id)
    if shop_section_id is not None:
        payload["shop_section_id"] = int(shop_section_id)
    if shipping_profile_id is not None:
        payload["shipping_profile_id"] = int(shipping_profile_id)
    if return_policy_id is not None:
        payload["return_policy_id"] = int(return_policy_id)
    if readiness_state_id is not None:
        payload["readiness_state_id"] = int(readiness_state_id)
    if production_partner_ids:
        payload["production_partner_ids"] = taslak_etiket.kimlik_alani(production_partner_ids)
    return payload


def validate_item(
    item: dict[str, Any],
    media_dirs: list[Path],
    shared_dir: Path,
    manifest_shared_cards: list[tuple[str, str]],
    manifest_color_cards: list[tuple[str, str]],
) -> tuple[list[dict[str, Any]], Path, list[str], list[str]]:
    """Ilan verilerini, 14 boyut matrisini, 3+1 secenegi ve 13+1 medyayi yerel dogrular."""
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
        if any(note in desc for note in TEK_BURC_POSTER_ARTWORK_NOTES):
            warnings.append(
                f"{sign_id}: aciklamada AI_BEYAN yok, ARTWORK NOTE var -> "
                "canli kosuda etsy_common.py icinde uygun artwork_kabul baglami gerekir"
            )
        else:
            errors.append(f"{sign_id}: aciklamada ne AI_BEYAN ne de tanimli ARTWORK NOTE bulundu")

    # 14 boyut ve fiyat matrisi kontrolleri
    ls = get_settings(item)
    size_table = ls.get("size_price_table") or []
    if len(size_table) != EXPECTED_SIZE_COUNT:
        errors.append(f"{sign_id}: size_price_table sayisi {len(size_table)} != {EXPECTED_SIZE_COUNT}")
    else:
        seen_sizes: set[str] = set()
        prices: list[float] = []
        for row in size_table:
            sz = str(row.get("size", "")).strip()
            pr = float(row.get("price_usd", 0))
            if not sz:
                errors.append(f"{sign_id}: bos boyut etiketi")
            elif sz in seen_sizes:
                errors.append(f"{sign_id}: tekrarlanan boyut: {sz!r}")
            seen_sizes.add(sz)
            if pr <= 0:
                errors.append(f"{sign_id}: gecersiz fiyat ({sz}: {pr})")
            prices.append(pr)
        if prices:
            if round(min(prices), 2) != EXPECTED_PRICE_MIN_USD:
                errors.append(
                    f"{sign_id}: min fiyat {min(prices):.2f} != {EXPECTED_PRICE_MIN_USD:.2f}"
                )
            if round(max(prices), 2) != EXPECTED_PRICE_MAX_USD:
                errors.append(
                    f"{sign_id}: max fiyat {max(prices):.2f} != {EXPECTED_PRICE_MAX_USD:.2f}"
                )

    # Stok, renewal ve urun turu kontrolleri
    if int(ls.get("quantity", 0)) != EXPECTED_QUANTITY:
        errors.append(f"{sign_id}: stok {EXPECTED_QUANTITY} degil ({ls.get('quantity')})")
    renewal = str(ls.get("renewal_option") or ls.get("renewal") or "Automatic").strip().lower()
    if renewal != "automatic":
        errors.append(f"{sign_id}: renewal 'Automatic' olmali ({renewal})")
    ptype = str(ls.get("product_type", "")).strip().lower()
    if "physical" not in ptype:
        errors.append(f"{sign_id}: product_type 'Physical' olmali ({ls.get('product_type')})")

    # Manifest custom_options (4) & personalization (3) kontrolleri
    opts = item.get("custom_options") or []
    if len(opts) != EXPECTED_MANIFEST_CUSTOM_OPTIONS:
        errors.append(
            f"{sign_id}: manifest custom_options sayisi {len(opts)} != {EXPECTED_MANIFEST_CUSTOM_OPTIONS}"
        )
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
            if is_size_option(opt) and len(opt.get("options") or []) != EXPECTED_SIZE_COUNT:
                errors.append(
                    f"{sign_id}: Poster Size secenek sayisi {len(opt.get('options') or [])} != {EXPECTED_SIZE_COUNT}"
                )
        elif otype in ("text", "text_input"):
            try:
                _ = resolve_max_allowed_characters(opt)
            except ValueError as exc:
                errors.append(f"{sign_id}: {exc}")
        else:
            errors.append(f"{sign_id}: desteklenmeyen custom option turu: {otype!r}")

    pers_payload = build_personalization_payload(opts)
    pers_qs = pers_payload.get("personalization_questions") or []
    if len(pers_qs) != EXPECTED_PERSONALIZATION_QUESTIONS:
        errors.append(
            f"{sign_id}: personalization soru sayisi {len(pers_qs)} != {EXPECTED_PERSONALIZATION_QUESTIONS}"
        )
    for q in pers_qs:
        if q.get("question_type") == "text_input" and "max_allowed_characters" not in q:
            errors.append(f"{sign_id}: text_input sorusunda max_allowed_characters eksik: {q.get('question_text')!r}")

    # Medya: 13 gorsel (1 kapak + 6 ortak kart + 6 renk karti)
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
                "alt_text": (alt or f"{sign_id.title()} zodiac poster gallery detail")[:MAX_ALT_LEN],
            }
        )
        rank += 1
    for fname, alt in item_colors:
        images.append(
            {
                "rank": rank,
                "kind": "color",
                "path": _sign_card_path(fname),
                "alt_text": (alt or f"{sign_id.title()} zodiac poster color theme preview")[:MAX_ALT_LEN],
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

    # KOTA SINIRI 10 sert tabanini garanti et
    if getattr(etsy_common, "KOTA_SINIRI", 10) < KOTA_SINIRI_TABAN:
        etsy_common.KOTA_SINIRI = KOTA_SINIRI_TABAN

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


def fetch_shop_sections(api: Any, shop_id: str) -> dict[str, int]:
    """Magaza bolumlerini {lowercase_title: shop_section_id} olarak dondurur."""
    resp = api.get(f"/shops/{shop_id}/sections")
    out: dict[str, int] = {}
    for sec in resp.get("results") or []:
        title = str(sec.get("title", "")).strip().lower()
        if title and sec.get("shop_section_id") is not None:
            out[title] = int(sec["shop_section_id"])
    return out


def resolve_physical_poster_profile(
    api: Any,
    shop_id: str,
    sections: dict[str, int],
    pilot_id: str = "",
) -> dict[str, Any]:
    """
    Canli modda mevcut aktif bir 'Couple Wall Posters' ilanindan (veya pilot_id'den)
    shipping_profile_id, return_policy_id, production_partner_ids, taxonomy_id ve
    Size varyasyon property_id degerlerini otomatik cozer.
    Eksik alanlar icin /shipping-profiles, /production-partners ve /policies/return
    uclarina duser.
    """
    profile: dict[str, Any] = {
        "source": None,
        "reference_listing_id": None,
        "shipping_profile_id": None,
        "return_policy_id": None,
        "readiness_state_id": None,
        "production_partner_ids": [],
        "taxonomy_id": None,
        "size_property_id": DEFAULT_SIZE_PROPERTY_ID,
    }

    def _extract_from_listing(row: dict[str, Any], source_label: str) -> None:
        profile["source"] = source_label
        profile["reference_listing_id"] = int(row["listing_id"])
        if row.get("shipping_profile_id") is not None:
            profile["shipping_profile_id"] = int(row["shipping_profile_id"])
        if row.get("return_policy_id") is not None:
            profile["return_policy_id"] = int(row["return_policy_id"])
        if row.get("readiness_state_id") is not None:
            profile["readiness_state_id"] = int(row["readiness_state_id"])
        if row.get("taxonomy_id") is not None:
            profile["taxonomy_id"] = int(row["taxonomy_id"])
        partners = row.get("production_partners") or []
        pids = [
            int(p["production_partner_id"])
            for p in partners
            if isinstance(p, dict) and p.get("production_partner_id") is not None
        ]
        if pids:
            profile["production_partner_ids"] = pids
        elif row.get("production_partner_ids"):
            profile["production_partner_ids"] = [int(x) for x in row["production_partner_ids"]]

    # 1) Acikca pilot_id verildiyse oncelikli
    if pilot_id:
        ref = api.get(f"/listings/{pilot_id}")
        if ref.get("listing_id"):
            _extract_from_listing(ref, f"pilot_id={pilot_id}")
    else:
        # 2) Couple Wall Posters bolumundeki aktif fiziksel poster ilanini bul
        ref_section_id = sections.get(REFERENCE_SECTION_TITLE.strip().lower())
        resp = api.get(
            f"/shops/{shop_id}/listings",
            params={"state": "active", "limit": 100},
        )
        results = resp.get("results") or []
        cand = None
        if ref_section_id is not None:
            for r in results:
                if (
                    r.get("shop_section_id") == ref_section_id
                    and str(r.get("listing_type", "")).lower() == "physical"
                ):
                    cand = r
                    break
        if cand is None:
            for r in results:
                t = str(r.get("title", "")).lower()
                if str(r.get("listing_type", "")).lower() == "physical" and "poster" in t:
                    cand = r
                    break
        if cand is not None:
            full_ref = api.get(f"/listings/{cand['listing_id']}")
            _extract_from_listing(full_ref, f"active_poster_section:{REFERENCE_SECTION_TITLE}")

    # Referans ilanin envanterinden Size property_id'sini ogren (varsa)
    if profile["reference_listing_id"] is not None:
        try:
            inv = api.get(f"/listings/{profile['reference_listing_id']}/inventory")
            for prod in inv.get("products") or []:
                for pv in prod.get("property_values") or []:
                    pname = str(pv.get("property_name", "")).strip().lower()
                    if pname in ("size", "poster size", "dimensions") and pv.get("property_id"):
                        profile["size_property_id"] = int(pv["property_id"])
                        break
                if profile["size_property_id"] != DEFAULT_SIZE_PROPERTY_ID:
                    break
        except Exception as exc:
            log(f"  [UYARI] Referans inventory okunamadi (varsayilan property_id={DEFAULT_SIZE_PROPERTY_ID}): {exc}")

    # 3) Eksik alanlar icin dogrudan shop uclarina fallback
    if profile["shipping_profile_id"] is None:
        sp_resp = api.get(f"/shops/{shop_id}/shipping-profiles")
        sp_list = sp_resp.get("results") or []
        if sp_list:
            # Once printify / poster iceren profili sec, yoksa ilkini al
            chosen = next(
                (
                    s
                    for s in sp_list
                    if any(k in str(s.get("title", "")).lower() for k in ("poster", "printify"))
                ),
                sp_list[0],
            )
            profile["shipping_profile_id"] = int(chosen["shipping_profile_id"])
            log(f"  [FALLBACK] shipping_profile_id={profile['shipping_profile_id']} ({chosen.get('title')})")

    if profile["return_policy_id"] is None:
        rp_resp = api.get(f"/shops/{shop_id}/policies/return")
        rp_list = rp_resp.get("results") or []
        if rp_list:
            profile["return_policy_id"] = int(rp_list[0]["return_policy_id"])
            log(f"  [FALLBACK] return_policy_id={profile['return_policy_id']}")
    if profile["readiness_state_id"] is None:
        rs_resp = api.get(f"/shops/{shop_id}/readiness-state-definitions")
        rs_list = rs_resp.get("results") or []
        if rs_list:
            chosen_rs = next((r for r in rs_list if str(r.get("readiness_state", "")).lower() == "made_to_order"), rs_list[0])
            profile["readiness_state_id"] = int(chosen_rs["readiness_state_id"])
            log(f"  [FALLBACK] readiness_state_id={profile['readiness_state_id']}")

    if not profile["production_partner_ids"]:
        pp_resp = api.get(f"/shops/{shop_id}/production-partners")
        pp_list = pp_resp.get("results") or []
        if pp_list:
            chosen = next(
                (p for p in pp_list if "printify" in str(p.get("partner_name", "")).lower()),
                pp_list[0],
            )
            profile["production_partner_ids"] = [int(chosen["production_partner_id"])]
            log(
                f"  [FALLBACK] production_partner_ids={profile['production_partner_ids']} "
                f"({chosen.get('partner_name')})"
            )

    return profile


def resolve_occasion_property(api: Any, taxonomy_id: int, value_name: str) -> tuple[int, int] | None:
    resp = api.get(f"/seller-taxonomy/nodes/{taxonomy_id}/properties")
    for prop in resp.get("results") or []:
        if str(prop.get("name", "")).strip().lower() == "occasion":
            for val in prop.get("possible_values") or []:
                if str(val.get("name", "")).strip().lower() == value_name.strip().lower():
                    return int(prop["property_id"]), int(val["value_id"])
    return None


def fetch_existing_listings(
    api: Any,
    shop_id: str,
    target_section_id: int | None,
) -> tuple[dict[str, int], dict[str, int]]:
    """
    Cift ilan korumasi:
    - existing_titles: {normalized_title: listing_id}
    - existing_section_signs: {SIGN_ID: listing_id} (yalniz hedef Single Zodiac Posters bolumundekiler)
    """
    existing_titles: dict[str, int] = {}
    existing_section_signs: dict[str, int] = {}
    for st in ("active", "draft"):
        offset = 0
        while True:
            resp = api.get(
                f"/shops/{shop_id}/listings",
                params={"state": st, "limit": 100, "offset": offset},
            )
            results = resp.get("results") or []
            for row in results:
                lid = row.get("listing_id")
                t = str(row.get("title", "")).strip().lower()
                if t and lid:
                    existing_titles[t] = int(lid)
                if (
                    target_section_id is not None
                    and row.get("shop_section_id") == target_section_id
                    and lid
                ):
                    for sign_id in ZODIAC_SIGNS:
                        if re.search(rf"\b{sign_id.lower()}\b", t):
                            existing_section_signs[sign_id] = int(lid)
            if len(results) < 100:
                break
            offset += 100
    return existing_titles, existing_section_signs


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
    physical_profile: dict[str, Any],
    occasion_pair: tuple[int, int] | None,
    skip_video: bool,
) -> dict[str, Any]:
    # Kesinlikle taslak modu: bu fonksiyon icinde hicbir PATCH state=active yoktur.
    sign_id = get_sign_id(item)
    payload = build_draft_payload(
        item,
        taxonomy_id=taxonomy_id,
        shop_section_id=shop_section_id,
        shipping_profile_id=physical_profile.get("shipping_profile_id"),
        return_policy_id=physical_profile.get("return_policy_id"),
        readiness_state_id=physical_profile.get("readiness_state_id"),
        production_partner_ids=physical_profile.get("production_partner_ids") or None,
    )
    api.kota_kapisi(f"{sign_id} poster taslak")

    ctx_factory = pick_artwork_context(etsy_common, item["description"])
    if ctx_factory is not None:
        with ctx_factory():
            created = api._call("POST", f"/shops/{shop_id}/listings", data=payload, tek=True)
    else:
        created = api._call("POST", f"/shops/{shop_id}/listings", data=payload, tek=True)

    listing_id = int(created["listing_id"])
    log(f"  [OK] Fiziksel draft olusturuldu: {sign_id} -> listing_id={listing_id} (state={created.get('state')})")

    # 14 boyut ve fiyat matrisi (Size varyasyonu, qty=999)
    size_prop_id = int(physical_profile.get("size_property_id") or DEFAULT_SIZE_PROPERTY_ID)
    inv_body = build_inventory_payload(item, size_property_id=size_prop_id, readiness_state_id=physical_profile.get("readiness_state_id"))
    api.put_json(f"/listings/{listing_id}/inventory", inv_body)
    log(f"  [OK] 14 boyutlu inventory yazildi (property_id={size_prop_id}): {listing_id}")

    # 3'lu Personalization (Background Color + Name (Optional) + Optional Birth Date or Short Note)
    pers_body = build_personalization_payload(item["custom_options"])
    api.post_json(
        f"/shops/{shop_id}/listings/{listing_id}/personalization?supports_multiple_personalization_questions=true",
        pers_body,
    )
    log(f"  [OK] 3 Personalization sorusu yazildi: {listing_id}")

    # Occasion (opsiyonel; manifestte belirtilmisse)
    if occasion_pair is not None:
        prop_id, val_id = occasion_pair
        occ_name = str(get_settings(item).get("occasion", "Birthday"))
        api.put_json(
            f"/shops/{shop_id}/listings/{listing_id}/properties/{prop_id}",
            {"value_ids": [val_id], "values": [occ_name]},
        )
        log(f"  [OK] Occasion: {occ_name} yazildi: {listing_id}")

    # 13 gorsel + 1 video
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
        "type": "physical",
        "size_variants_count": len(inv_body["products"]),
        "size_property_id": size_prop_id,
        "personalization_count": len(pers_body["personalization_questions"]),
        "images_uploaded": len(media_res["image_ids"]),
        "video_id": media_res["video_id"],
        "shipping_profile_id": physical_profile.get("shipping_profile_id"),
        "return_policy_id": physical_profile.get("return_policy_id"),
        "production_partner_ids": physical_profile.get("production_partner_ids"),
        "created_at": utc_now_iso(),
    }


# ----------------------------- CLI -----------------------------
def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="AstroLoveArt 12 adet Tek Burc Fiziksel Poster (Single Zodiac Posters) toplu TASLAK acici"
    )
    ap.add_argument("--manifest", default=DEFAULT_MANIFEST, help="12 Tek Burc Poster final manifest JSON yolu")
    ap.add_argument(
        "--media-dir",
        action="append",
        default=[],
        help=f"Burc kapak ve video arama klasoru (varsayilan: {DEFAULT_MEDIA_DIR})",
    )
    ap.add_argument("--shared-dir", default=DEFAULT_SHARED_DIR, help="Ortak 12 onayli kalin galeri karti klasoru")
    ap.add_argument(
        "--state-file",
        default="tek_burc_poster_12_durum.json",
        help="Idempotent durum JSON dosyasi",
    )
    ap.add_argument(
        "--report-file",
        default="tek_burc_poster_12_rapor.json",
        help="Kuru/canli kosu rapor JSON dosyasi",
    )
    ap.add_argument("--repo-ops", default="", help="repo_ops kok dizini (etsy_common.py icin)")
    ap.add_argument("--dry-run", action="store_true", help="Etsy'ye hicbir istek atmadan yerel dogrulama yap")
    ap.add_argument("--limit", type=int, default=0, help="En fazla kac ilan islensin (0 = hepsi; ilk test: 1)")
    ap.add_argument("--sign", default="", help="Yalniz tek burc isle (or. SCORPIO)")
    ap.add_argument("--skip-video", action="store_true", help="Video yuklemesini atla")
    ap.add_argument(
        "--pilot-id",
        default="",
        help="Referans fiziksel poster listing_id (opsiyonel; bos ise Couple Wall Posters aktif ilandan cozulur)",
    )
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
    media_dirs = [Path(d) for d in args.media_dir] if args.media_dir else [Path(DEFAULT_MEDIA_DIR), shared_dir]
    manifest_shared_cards = _normalize_card_entries(
        manifest.get("shared_cards"), DEFAULT_SHARED_GALLERY_CARDS
    )
    manifest_color_cards = _normalize_card_entries(
        manifest.get("color_cards"), DEFAULT_COLOR_CARDS
    )

    log(f"Manifest: {manifest_path.name} (version={manifest.get('version')}, toplam={len(all_listings)})")
    log(f"Secilen burc: {len(remaining)} | onceki tamam: {len(already_done)} | bu kosu: {len(todo)}")
    log(
        f"Mod: {'DRY-RUN (Etsy yazimi YOK)' if args.dry_run else 'CANLI FIZIKSEL TASLAK (state=draft, Publish YOK)'}"
    )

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
            inv_preview = build_inventory_payload(item)
            pers_preview = build_personalization_payload(item["custom_options"])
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
                        for k, v in build_draft_payload(
                            item, taxonomy_id=None, shop_section_id=None
                        ).items()
                        if k != "description"
                    },
                    "inventory_variants_count": len(inv_preview["products"]),
                    "inventory_payload_preview": inv_preview,
                    "personalization_payload": pers_preview,
                }
            )
            log(
                f"  [DRY-RUN OK] {sign_id:11s} | title={len(item['title']):3d}ch | "
                f"tags={len(item['tags'])}/13 | sizes={len(inv_preview['products'])} | "
                f"imgs={len(images)} | video={vbytes / (1024 * 1024):.3f} MiB | "
                f"pers={len(pers_preview['personalization_questions'])}"
            )
        report = {
            "mode": "dry-run",
            "generated_at": utc_now_iso(),
            "manifest_version": manifest.get("version"),
            "shop_section": SHOP_SECTION_TITLE,
            "listing_type": "physical",
            "price_range_usd": [EXPECTED_PRICE_MIN_USD, EXPECTED_PRICE_MAX_USD],
            "size_variants_count": EXPECTED_SIZE_COUNT,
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
        log(f"Dry-run tamamlandi: {len(plans)}/{len(todo)} OK, 0 hata. Rapor: {args.report_file}")
        return 0

    # 3) Canli taslak modu (Yalniz --confirm TEKBURC_POSTER12_TASLAK ile calisir)
    repo_ops = Path(args.repo_ops) if args.repo_ops else None
    etsy_common, api, shop_id = load_etsy_client(repo_ops)

    sections = fetch_shop_sections(api, shop_id)
    shop_section_id = sections.get(SHOP_SECTION_TITLE.strip().lower())
    if shop_section_id is None:
        log(f"[UYARI] Shop Section '{SHOP_SECTION_TITLE}' bulunamadi; section_id bos birakilacak.")

    physical_profile = resolve_physical_poster_profile(
        api=api,
        shop_id=shop_id,
        sections=sections,
        pilot_id=args.pilot_id,
    )
    log(
        f"Fiziksel poster profili: source={physical_profile['source']} | "
        f"shipping_profile_id={physical_profile['shipping_profile_id']} | "
        f"return_policy_id={physical_profile['return_policy_id']} | "
        f"production_partner_ids={physical_profile['production_partner_ids']} | "
        f"taxonomy_id={physical_profile['taxonomy_id']} | "
        f"size_property_id={physical_profile['size_property_id']}"
    )
    if physical_profile["shipping_profile_id"] is None:
        raise SystemExit("DUR: Fiziksel poster icin shipping_profile_id cozulemedi!")

    taxonomy_id: int | None = None
    if manifest.get("taxonomy_id") is not None:
        taxonomy_id = int(manifest["taxonomy_id"])
    elif physical_profile.get("taxonomy_id") is not None:
        taxonomy_id = int(physical_profile["taxonomy_id"])
    else:
        log("[UYARI] taxonomy_id ne manifestte ne referans ilanda bulunabildi.")

    occasion_pair = None
    if taxonomy_id is not None:
        occ_name = str(manifest.get("occasion") or "Birthday")
        occasion_pair = resolve_occasion_property(api, taxonomy_id, occ_name)
        if occasion_pair is None:
            log(f"[UYARI] Taxonomy 'Occasion: {occ_name}' property/value bulunamadi.")

    existing_titles, existing_section_signs = fetch_existing_listings(
        api, shop_id, target_section_id=shop_section_id
    )
    results = []
    for item, images, video_path, _ in plans:
        sign_id = get_sign_id(item)
        norm_title = item["title"].strip().lower()
        if norm_title in existing_titles:
            log(
                f"  [ATLANDI] Cift ilan korumasi (baslik): {sign_id} zaten var "
                f"(listing_id={existing_titles[norm_title]})"
            )
            continue
        if sign_id in existing_section_signs:
            log(
                f"  [ATLANDI] Cift ilan korumasi ({SHOP_SECTION_TITLE}): {sign_id} zaten var "
                f"(listing_id={existing_section_signs[sign_id]})"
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
            physical_profile=physical_profile,
            occasion_pair=occasion_pair,
            skip_video=args.skip_video,
        )
        state["created"][sign_id] = res
        state["updated_at"] = utc_now_iso()
        save_json_atomic(state_path, state)
        taslak_etiket.sonuc_kapisi(res)
        existing_titles[norm_title] = res["listing_id"]
        existing_section_signs[sign_id] = res["listing_id"]
        results.append(res)
        time.sleep(0.5)

    report = {
        "mode": "live-draft-only",
        "generated_at": utc_now_iso(),
        "shop_section": SHOP_SECTION_TITLE,
        "listing_type": "physical",
        "physical_profile": physical_profile,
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
