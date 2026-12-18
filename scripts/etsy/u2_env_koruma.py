#!/usr/bin/env python3
"""U2 yayin job'u Serdar onay korumasi (inceleme #192 tur 2 Y2). stdin: GitHub REST GET /repos/{owner}/{repo}/environments/serdar-yayin
yaniti (JSON). PASS yalniz: name == serdar-yayin VE protection_rules icinde type == required_reviewers kuralinda reviewer.type == User ve
reviewer.login == --sahip (depo sahibi = Serdar). Okunamayan / bos / bozuk yanit, kural yok, baska onaylayici -> FAIL (cikis 1), guvenli taraf.
Ag yok, token yok (yaniti is akisi adimi okur: GITHUB_TOKEN `actions: read` ile, olmazsa public depo icin kimliksiz).
Belge (18 Ara 2026 okundu): "Get an environment" -> "Anyone with read access to the repository can use this endpoint"; ince ayarli izin
tablosunda bu uc "Repository permissions for Actions" (read) altinda. Kullanim: ... | python3 u2_env_koruma.py --sahip <login>"""
import argparse
import json
import sys

ENV_AD = "serdar-yayin"


def dogrula(metin, sahip):
    """-> (ok, neden)."""
    if not str(sahip or "").strip():
        return False, "sahip (depo sahibi login) bos"
    try:
        d = json.loads(metin)
    except (TypeError, ValueError):
        return False, "environment yaniti JSON degil / bos"
    if not isinstance(d, dict) or d.get("name") != ENV_AD:
        return False, f"environment adi {ENV_AD} degil ({(d or {}).get('name') if isinstance(d, dict) else type(d).__name__})"
    kurallar = d.get("protection_rules")
    if not isinstance(kurallar, list):
        return False, "protection_rules yok"
    rr = [k for k in kurallar if isinstance(k, dict) and k.get("type") == "required_reviewers"]
    if not rr:
        return False, "required_reviewers koruma kurali yok"
    for k in rr:
        for x in k.get("reviewers") or []:
            if isinstance(x, dict) and x.get("type") == "User" and \
                    str(((x.get("reviewer") or {}).get("login")) or "").lower() == str(sahip).strip().lower():
                return True, f"required_reviewers: {sahip}"
    return False, f"required_reviewers kuralinda {sahip} (kullanici) yok"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sahip", required=True)
    a = ap.parse_args(argv)
    ok, neden = dogrula(sys.stdin.read(), a.sahip)
    if not ok:
        print(f"::error::{ENV_AD} environment korumasi yok ({neden}); yayin yok, token / Etsy istegi yok", flush=True)
        return 1
    print(f"environment korumasi PASS ({neden})", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
