#!/usr/bin/env python3
"""
Playbook 08: Foreign Trade Logistics & Export Preflight
  1. Offline 0ms ISO 6346 Mod-11 11-char container check digit verifier
  2. BIC carrier lookup & UN/LOCODE maritime voyage estimator (/v1/logistics/shipping-container)
  3. 10-digit China Customs HS export rebate & declaration elements (/v1/logistics/customs-hs-code)
  4. Global OFAC SDN & UNSC corporate-suffix-normalized screening (/v1/enterprise/global-sanctions-screen)
"""

import json
import os
import re
import urllib.request
from typing import Any, Dict, Tuple

API_ORIGIN = os.getenv("ZEROIS_API_ORIGIN", "https://api.zerois.cn")
API_KEY = os.getenv("ZEROIS_API_KEY", "")

ISO6346_MAP = {
    "A": 10, "B": 12, "C": 13, "D": 14, "E": 15, "F": 16, "G": 17,
    "H": 18, "I": 19, "J": 20, "K": 21, "L": 23, "M": 24, "N": 25,
    "O": 26, "P": 27, "Q": 28, "R": 29, "S": 30, "T": 31, "U": 32,
    "V": 34, "W": 35, "X": 36, "Y": 37, "Z": 38,
}


def verify_iso6346_container(raw_no: str) -> Tuple[bool, str]:
    clean = re.sub(r"[\s\-]+", "", (raw_no or "")).upper()
    if not re.match(r"^[A-Z]{3}[UJZ][0-9]{7}$", clean):
        return False, "Must match 3 owner letters + U/J/Z + 6 serial digits + 1 check digit"
    total = sum((ISO6346_MAP[clean[i]] if clean[i].isalpha() else int(clean[i])) * (1 << i) for i in range(10))
    expected = (total % 11) % 10
    return (int(clean[10]) == expected), (clean if int(clean[10]) == expected else f"Expected check digit {expected}")


def post_zerois(path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    req = urllib.request.Request(
        url=f"{API_ORIGIN}{path}",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        if body.get("code") != 200:
            raise RuntimeError(body.get("message", "API error"))
        return body["data"]


if __name__ == "__main__":
    ok, norm = verify_iso6346_container("MSCU5285725")
    print("[Offline ISO 6346 Self-Test]", ok, norm)
    if API_KEY and ok:
        ship = post_zerois("/v1/logistics/shipping-container", {"mode": "all", "containerNo": norm, "fromLocode": "CNSHA", "toLocode": "USLAX", "speedKnots": "18"})
        hs = post_zerois("/v1/logistics/customs-hs-code", {"keyword": "8471301000", "tradeValueCny": "500000"})
        sanc = post_zerois("/v1/enterprise/global-sanctions-screen", {"entityName": "SBERBANK OF RUSSIA PJSC", "entityType": "company"})
        print(json.dumps({"carrier": ship["containerCheck"]["carrierOrLeaser"], "hsRebate": hs["candidates"][0]["exportRebateRate"], "sanctionsHit": sanc["hit"]}, ensure_ascii=False))
