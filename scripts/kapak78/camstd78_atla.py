#!/usr/bin/env python3
"""Atlama karari: <drive_KAPI.json> <kapak> <tasarim>  -> cikis 0 = ATLA (gecti=true, girdi sha256 ve kod commit sha ayni), 1 = yeniden uret."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camstd78_video as V  # noqa: E402


def atla_mi(kj, kapak, tasarim, kod):
    if not (isinstance(kj, dict) and kj.get('gecti') is True and kod):
        return False
    if not (os.path.isfile(kapak) and os.path.isfile(tasarim)):
        return False
    return kj.get('sha_kapak') == V.sha256(kapak) and kj.get('sha_tasarim') == V.sha256(tasarim) and kj.get('kod') == kod


if __name__ == '__main__':
    try:
        kj = json.load(open(sys.argv[1]))
    except Exception:
        sys.exit(1)
    sys.exit(0 if atla_mi(kj, sys.argv[2], sys.argv[3], os.environ.get('GITHUB_SHA', '')) else 1)
