#!/usr/bin/env python3
"""
AstroLoveArt — 258 Aktif Ilan Standart Guncelleyici (KARARLAR_20261220_155):
1) task=variations_78:
   - 78 Couple Wall Art ilaninin tamaminda:
     * Size varyasyonunu kesin sade 14 boyut formatina cevirir (parantez ve cm YOK):
       5×7", 8×10", 11×14", 12×16", 12×18", 16×20", 16×24", 18×24", 20×30", 24×30", 24×36", A4, A3, A2
     * Ikinci varyasyon olarak Primary color (6 renk) ekler; fiyatlar yalniz Size'a gore degisir, stok 999.
     * Her rengi ilaninin ilgili tam sayfa renk fotografina baglar (variation_images).
     * Aquarius & Taurus posterindeki eski '-DIGITAL' SKU ekini temizler.
2) task=crosslinks_258:
   - 5 bolumdeki 258 aktif ilanin tamaminda:
     * Eski '?section_id=...' / 'EXPLORE MORE FROM ASTROLOVEART' / 'MORE FOR ...' bloklarini temizler.
     * Her ilanin en sonuna kendi eslesen burc/cift urunlerinin dogrudan Etsy urun linklerini
       (https://www.etsy.com/listing/{id}/{slug}) kisa ve net etiketlerle ekler.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONFIRM_TOKEN = "MAGAZA_258_STANDART"

ZODIAC_SIGNS: tuple[str, ...] = (
    "AQUARIUS", "ARIES", "CANCER", "CAPRICORN", "GEMINI", "LEO",
    "LIBRA", "PISCES", "SAGITTARIUS", "SCORPIO", "TAURUS", "VIRGO",
)

# Locked 14 clean sizes (NO parentheses, NO cm) and list prices before 20% sale
LOCKED_SIZES: list[tuple[str, float]] = [
    ('5×7"',   37.49),
    ('8×10"',  49.99),
    ('11×14"', 54.99),
    ('12×16"', 62.49),
    ('12×18"', 68.74),
    ('16×20"', 74.99),
    ('16×24"', 81.24),
    ('18×24"', 87.49),
    ('20×30"', 99.99),
    ('24×30"', 112.49),
    ('24×36"', 124.99),
    ("A4",     49.99),
    ("A3",     62.49),
    ("A2",     81.24),
]

LOCKED_COLORS: list[str] = [
    "Midnight Blue",
    "Deep Black",
    "Pure White",
    "Burgundy Night",
    "Emerald Night",
    "Light Cream",
]

SECTION_IDS = {
    "couple_wall":      60204164,
    "couple_printable": 59765723,
    "single_wall":      62121264,
    "single_printable": 62121262,
    "calendars_2027":   62117850,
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


def load_etsy_client(repo_ops: Path | None):
    if repo_ops:
        sdir = repo_ops / "scripts" / "etsy"
        if sdir.is_dir() and str(sdir) not in sys.path:
            sys.path.insert(0, str(sdir))
    import etsy_common  # type: ignore

    token_file = os.environ.get("TOKEN_FILE", "_work/ETSY_TOKEN.json")
    shop_id = os.environ["ETSY_SHOP_ID"]
    keystring = os.environ.get("ETSY_API_KEY", "")
    shared_secret = os.environ.get("ETSY_SHARED_SECRET", "")
    store = etsy_common.TokenStore(token_file, keystring, shared_secret)
    if store.needs_refresh():
        store.refresh()
    api = etsy_common.Etsy(store)
    return etsy_common, api, shop_id


def clean_listing_url(raw_url: str, listing_id: int) -> str:
    if not raw_url:
        return f"https://www.etsy.com/listing/{listing_id}"
    return raw_url.split("?", 1)[0].rstrip("/")


def detect_signs_from_title(title: str) -> list[str]:
    up = title.upper()
    found = []
    for sg in ZODIAC_SIGNS:
        for m in re.finditer(rf"\b{sg}\b", up):
            found.append((m.start(), sg))
    found.sort(key=lambda x: x[0])
    # Deduplicate adjacent same sign only when single; keep 2 for same-sign couples like "Virgo Virgo"
    return [sg for _, sg in found]


def extract_pair_key(title: str) -> str | None:
    signs = detect_signs_from_title(title)
    if len(signs) >= 2:
        a, b = signs[0], signs[1]
        return "_".join(sorted([a, b]))
    if len(signs) == 1:
        return f"{signs[0]}_{signs[0]}"
    return None


def extract_single_key(title: str) -> str | None:
    signs = detect_signs_from_title(title)
    return signs[0] if signs else None


def fetch_all_active_listings(api: Any, shop_id: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    offset = 0
    limit = 100
    while True:
        resp = api.get(f"/shops/{shop_id}/listings/active", params={"limit": limit, "offset": offset})
        batch = resp.get("results") or []
        out.extend(batch)
        if len(batch) < limit:
            break
        offset += limit
    log(f"Toplam canli aktif ilan cekildi: {len(out)}")
    return out


def strip_old_crosslink_block(desc: str) -> str:
    text = desc or ""
    markers = [
        "\n\nEXPLORE MORE FROM ASTROLOVEART",
        "\nEXPLORE MORE FROM ASTROLOVEART",
        "\n\nMORE FOR ",
        "\nMORE FOR ",
        "\n\nMATCHING ITEMS IN OUR SHOP",
        "\n\nCOMPANION LISTINGS",
    ]
    cut_pos = len(text)
    for mk in markers:
        idx = text.find(mk)
        if idx != -1 and idx < cut_pos:
            cut_pos = idx
    return text[:cut_pos].rstrip()


def build_crosslink_block(section_key: str, key: str, catalog: dict[str, dict[str, str]]) -> str:
    lines: list[str] = []
    if section_key in ("couple_wall", "couple_printable", "calendars_2027"):
        s1, s2 = key.split("_", 1)
        p1, p2 = s1.title(), s2.title()
        lines.append(f"MORE FOR {s1} & {s2}")
        if section_key != "couple_wall" and key in catalog["couple_wall"]:
            lines.append(f"✦ Wall Poster Version:\n{catalog['couple_wall'][key]}")
        if section_key != "couple_printable" and key in catalog["couple_printable"]:
            lines.append(f"✦ Printable Version:\n{catalog['couple_printable'][key]}")
        if section_key != "calendars_2027" and key in catalog["calendars_2027"]:
            lines.append(f"✦ 2027 Couple Calendar:\n{catalog['calendars_2027'][key]}")
        # Matching single zodiac listings
        unique_signs = [s1] if s1 == s2 else [s1, s2]
        for sg in unique_signs:
            if sg in catalog["single_wall"]:
                lines.append(f"✦ {sg.title()} Wall Poster:\n{catalog['single_wall'][sg]}")
        for sg in unique_signs:
            if sg in catalog["single_printable"]:
                lines.append(f"✦ {sg.title()} Printable:\n{catalog['single_printable'][sg]}")
    elif section_key in ("single_wall", "single_printable"):
        sg = key
        pt = sg.title()
        pair_same = f"{sg}_{sg}"
        lines.append(f"MORE FOR {sg}")
        if section_key != "single_wall" and sg in catalog["single_wall"]:
            lines.append(f"✦ {pt} Wall Poster:\n{catalog['single_wall'][sg]}")
        if section_key != "single_printable" and sg in catalog["single_printable"]:
            lines.append(f"✦ {pt} Printable Version:\n{catalog['single_printable'][sg]}")
        if pair_same in catalog["couple_wall"]:
            lines.append(f"✦ {pt} & {pt} Wall Poster:\n{catalog['couple_wall'][pair_same]}")
        if pair_same in catalog["couple_printable"]:
            lines.append(f"✦ {pt} & {pt} Printable:\n{catalog['couple_printable'][pair_same]}")
        if pair_same in catalog["calendars_2027"]:
            lines.append(f"✦ {pt} & {pt} 2027 Calendar:\n{catalog['calendars_2027'][pair_same]}")
    return "\n".join(lines)


def run_crosslinks_258(api: Any, shop_id: str, listings: list[dict[str, Any]],
                       state: dict[str, Any], state_path: Path, limit: int, dry_run: bool) -> tuple[int, int]:
    # Build direct URL catalog for all 5 sections
    catalog: dict[str, dict[str, str]] = {k: {} for k in SECTION_IDS}
    items: list[tuple[str, str, dict[str, Any]]] = []
    sec_rev = {v: k for k, v in SECTION_IDS.items()}

    for r in listings:
        sid = r.get("shop_section_id")
        if sid not in sec_rev:
            continue
        skey = sec_rev[int(sid)]
        lid = int(r["listing_id"])
        url = clean_listing_url(str(r.get("url") or ""), lid)
        title = str(r.get("title") or "")
        key = extract_single_key(title) if skey.startswith("single_") else extract_pair_key(title)
        if not key:
            continue
        catalog[skey][key] = url
        items.append((skey, key, r))

    log(
        "Katalog boyutlari: "
        + ", ".join(f"{k}={len(v)}" for k, v in catalog.items())
    )

    done = set((state.get("crosslinks_done") or {}).keys())
    todo = [(sk, k, r) for sk, k, r in items if str(r["listing_id"]) not in done]
    if limit and limit > 0:
        todo = todo[:limit]

    ok_cnt, err_cnt = 0, 0
    for idx, (skey, key, r) in enumerate(todo, 1):
        lid = int(r["listing_id"])
        old_desc = str(r.get("description") or "")
        base_desc = strip_old_crosslink_block(old_desc)
        block = build_crosslink_block(skey, key, catalog)
        new_desc = f"{base_desc}\n\n{block}"
        if skey in ("couple_wall", "couple_printable") and "original hand-drawn AstroLoveArt" not in new_desc:
            base_desc = base_desc.rstrip() + "\n\nEvery symbol is an original hand-drawn AstroLoveArt design."
            new_desc = f"{base_desc}\n\n{block}"
        if dry_run:
            ok_cnt += 1
            if idx <= 3:
                log(f"[DRY {idx}] {skey} {key} ({lid}) ->\n{block}\n")
            continue

        try:
            import etsy_common  # type: ignore
            ctx_map = {
                "calendars_2027": "artwork_kabul_dijital",
                "couple_printable": "artwork_kabul_dijital",
                "couple_wall": "artwork_kabul",
                "single_wall": "artwork_kabul_tek_burc",
                "single_printable": "artwork_kabul_tek_burc",
            }
            ctx_cls = getattr(etsy_common, "artwork_kabul_tek_burc" if "Every symbol is an original hand-drawn AstroLoveArt design" in new_desc else ctx_map.get(skey, ""), None)
            def _do_patch():
                return (api.patch_form(f"/shops/{shop_id}/listings/{lid}", {"description": new_desc}) if hasattr(api, "patch_form") else api.patch(f"/shops/{shop_id}/listings/{lid}", {"description": new_desc}))
            if ctx_cls is not None:
                with ctx_cls():
                    _do_patch()
            else:
                _do_patch()
            state.setdefault("crosslinks_done", {})[str(lid)] = {
                "section": skey, "key": key, "at": utc_now_iso()
            }
            state["updated_at"] = utc_now_iso()
            save_json_atomic(state_path, state)
            ok_cnt += 1
            log(f"[OK {idx}/{len(todo)}] crosslink {skey} {key} ({lid})")
        except Exception as exc:
            err_cnt += 1
            log(f"[HATA {idx}/{len(todo)}] crosslink {lid}: {exc}")
            if "kota" in str(exc).lower() or "429" in str(exc):
                break
    return ok_cnt, err_cnt


def run_variations_78(api: Any, shop_id: str, listings: list[dict[str, Any]],
                      state: dict[str, Any], state_path: Path, limit: int, dry_run: bool) -> tuple[int, int]:
    # bolumde artik set ve "iki burc secmeli" ilanlar da var (24 Ara 2026, 15 bolum): yalniz 78 cift posteri
    pod78 = {s.split(",")[0] for s in (Path(__file__).resolve().parents[2] / "data" / "pod" / "pod78_ids.csv").read_text(encoding="utf-8").splitlines()[1:]}
    wall_listings = [r for r in listings if r.get("shop_section_id") == SECTION_IDS["couple_wall"] and str(r["listing_id"]) in pod78]
    done = set((state.get("variations_done") or {}).keys())
    todo = [r for r in wall_listings if str(r["listing_id"]) not in done]
    if limit and limit > 0:
        todo = todo[:limit]

    log(f"Couple Wall Art varyasyon hedefi: {len(todo)} / {len(wall_listings)}")
    ok_cnt, err_cnt = 0, 0

    for idx, r in enumerate(todo, 1):
        lid = int(r["listing_id"])
        title = str(r.get("title") or "")
        if dry_run:
            ok_cnt += 1
            continue

        try:
            # Fetch existing readiness_state_id and images (rank 7..12 = 6 colors)
            inv_cur = api.get(f"/listings/{lid}/inventory")
            log(f"  [PROPS {lid}] {(inv_cur.get('products') or [{}])[0].get('property_values')}")
            existing_pids = {int(pv["property_id"]) for pv in ((inv_cur.get("products") or [{}])[0].get("property_values") or []) if pv.get("property_id")}
            if 514 in existing_pids:
                api.delete(f"/shops/{shop_id}/listings/{lid}/properties/514", ok404=True)
            readiness_id = None
            for prod in (inv_cur.get("products") or []):
                for off in (prod.get("offerings") or []):
                    if off.get("readiness_state_id"):
                        readiness_id = int(off["readiness_state_id"])
                        break
                if readiness_id:
                    break

            size_pid = 513
            _cur_prods = inv_cur.get("products") or []
            if _cur_prods:
                _pvs = _cur_prods[0].get("property_values") or []
                for _pv in _pvs:
                    if str(_pv.get("property_name") or "").lower() == "size" and _pv.get("property_id"):
                        size_pid = int(_pv["property_id"])
                        break
                else:
                    if _pvs and _pvs[0].get("property_id"):
                        size_pid = int(_pvs[0]["property_id"])
            products = []
            for sz_label, price_usd in LOCKED_SIZES:
                for col_label in LOCKED_COLORS:
                    offering = {
                        "price": price_usd,
                        "quantity": 999,
                        "is_enabled": True,
                    }
                    if readiness_id is not None:
                        offering["readiness_state_id"] = readiness_id
                    products.append({
                        "sku": "",
                        "property_values": [
                            {"property_id": size_pid, "property_name": "Size", "values": [sz_label]},
                            {"property_id": 200, "property_name": "Primary color", "values": [col_label]},
                        ],
                        "offerings": [offering],
                    })

            payload = {
                "products": products,
                "price_on_property": [size_pid],
                "quantity_on_property": [],
                "sku_on_property": [],
            }
            inv_resp = api.put_json(f"/listings/{lid}/inventory", payload)

            # Link the 6 Primary color value_ids to rank 7..12 images (v7 color cards)
            img_resp = api.get(f"/listings/{lid}", params={"includes": "images"})
            imgs = sorted(img_resp.get("images") or [], key=lambda x: int(x.get("rank", 99)))
            if len(imgs) >= 12:
                color_val_ids: dict[str, int] = {}
                for prod in (inv_resp.get("products") or []):
                    for pv in (prod.get("property_values") or []):
                        if int(pv.get("property_id", 0)) == 200:
                            vals = pv.get("values") or []
                            vids = pv.get("value_ids") or []
                            if vals and vids:
                                color_val_ids[str(vals[0])] = int(vids[0])
                var_imgs = []
                for c_idx, col_name in enumerate(LOCKED_COLORS):
                    if col_name in color_val_ids:
                        var_imgs.append({
                            "property_id": 200,
                            "value_id": color_val_ids[col_name],
                            "image_id": int(imgs[6 + c_idx]["listing_image_id"]),
                        })
                if len(var_imgs) == 6:
                    api.post_json(f"/shops/{shop_id}/listings/{lid}/variation-images", {"variation_images": var_imgs})

            state.setdefault("variations_done", {})[str(lid)] = {
                "title": title[:60], "at": utc_now_iso()
            }
            state["updated_at"] = utc_now_iso()
            save_json_atomic(state_path, state)
            ok_cnt += 1
            log(f"[OK {idx}/{len(todo)}] variations+photos {lid} ({title[:40]})")
        except Exception as exc:
            err_cnt += 1
            log(f"[HATA {idx}/{len(todo)}] variations {lid}: {exc}")
            if "kota" in str(exc).lower() or "429" in str(exc):
                break
    return ok_cnt, err_cnt


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", choices=("variations_78", "crosslinks_258", "both"), default="both")
    ap.add_argument("--state-file", default="_out/magaza_258_standart_durum.json")
    ap.add_argument("--report-file", default="_out/magaza_258_standart_rapor.json")
    ap.add_argument("--repo-ops", default=".")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--confirm", default="")
    args = ap.parse_args()

    if not args.dry_run and args.confirm != CONFIRM_TOKEN:
        raise SystemExit(f"DUR: --confirm {CONFIRM_TOKEN} zorunlu.")

    _, api, shop_id = load_etsy_client(Path(args.repo_ops))
    listings = fetch_all_active_listings(api, shop_id)

    state_path = Path(args.state_file)
    state = load_json(state_path, default={"variations_done": {}, "crosslinks_done": {}, "updated_at": None})

    tot_ok, tot_err = 0, 0
    if args.task in ("variations_78", "both"):
        ok1, err1 = run_variations_78(api, shop_id, listings, state, state_path, args.limit, args.dry_run)
        tot_ok += ok1
        tot_err += err1
    if args.task in ("crosslinks_258", "both"):
        ok2, err2 = run_crosslinks_258(api, shop_id, listings, state, state_path, args.limit, args.dry_run)
        tot_ok += ok2
        tot_err += err2

    save_json_atomic(Path(args.report_file), {"ok": tot_ok, "err": tot_err, "at": utc_now_iso()})
    log(f"Tamamlandi: ok={tot_ok}, err={tot_err}")
    return 0 if tot_err == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
