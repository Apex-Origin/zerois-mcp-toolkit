#!/usr/bin/env python3
"""
Playbook 06: Three-Dimensional Enterprise Judicial Risk Onboarding Gatekeeper
Combines offline GB 32100-2015 Mod-31 USCC verification with concurrent checks across:
  1. Dishonest Judgment Debtors (/v1/enterprise/enterprise-dishonest)
  2. High-Consumption Restriction Orders (/v1/enterprise/enterprise-high-consumption)
  3. Active Enforcement & Court Litigation (/v1/enterprise/enterprise-judicial-litigation)
"""

import json
import os
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, Tuple

API_ORIGIN = os.getenv("ZEROIS_API_ORIGIN", "https://api.zerois.cn")
API_KEY = os.getenv("ZEROIS_API_KEY", "")

USCC_CHARS = "0123456789ABCDEFGHJKLMNPQRTUWXY"
USCC_WEIGHTS = [1, 3, 9, 27, 19, 26, 16, 17, 20, 29, 25, 13, 8, 24, 10, 30, 28]
CHAR_TO_VAL = {ch: idx for idx, ch in enumerate(USCC_CHARS)}


def validate_uscc_18(raw_code: str) -> Tuple[bool, str]:
    code = re.sub(r"\s+", "", (raw_code or "")).upper()
    if len(code) != 18 or any(ch not in CHAR_TO_VAL for ch in code):
        return False, "Invalid 18-character Unified Social Credit Code format"
    weighted = sum(CHAR_TO_VAL[code[i]] * USCC_WEIGHTS[i] for i in range(17))
    expected = USCC_CHARS[(31 - (weighted % 31)) % 31]
    return (code[17] == expected), (code if code[17] == expected else f"Expected check char {expected}")


def post_zerois(path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    if not API_KEY:
        raise RuntimeError("Set ZEROIS_API_KEY environment variable first (https://www.zerois.cn/console/keys)")
    req = urllib.request.Request(
        url=f"{API_ORIGIN}{path}",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        if body.get("code") != 200:
            raise RuntimeError(f"{path} failed: {body.get('message')}")
        return body["data"]


def evaluate_supplier_judicial_gate(company_name: str, credit_code: str = "") -> Dict[str, Any]:
    if credit_code:
        ok, res = validate_uscc_18(credit_code)
        if not ok:
            raise ValueError(f"Offline GB 32100-2015 check failed: {res}")
        credit_code = res

    q = credit_code or company_name
    with ThreadPoolExecutor(max_workers=3) as pool:
        f_dis = pool.submit(post_zerois, "/v1/enterprise/enterprise-dishonest", {"subjectName": company_name, "subjectCode": credit_code})
        f_high = pool.submit(post_zerois, "/v1/enterprise/enterprise-high-consumption", {"keyword": q, "pageSize": "5"})
        f_lit = pool.submit(post_zerois, "/v1/enterprise/enterprise-judicial-litigation", {"keyword": q})
        dis, high, lit = f_dis.result(), f_high.result(), f_lit.result()

    if dis.get("hit") or high.get("hit") or lit.get("executedTotal", 0) > 0:
        verdict = "REJECT_ONBOARDING"
    elif lit.get("riskLevel") == "MEDIUM":
        verdict = "MANUAL_LEGAL_REVIEW"
    else:
        verdict = "PASS"

    return {
        "enterpriseName": lit.get("enterpriseName") or company_name,
        "creditCode": lit.get("creditCode") or credit_code,
        "dishonestHit": dis.get("hit", False),
        "highConsumptionHit": high.get("hit", False),
        "activeExecutedCount": lit.get("executedTotal", 0),
        "courtHearingTotal": lit.get("courtHearingTotal", 0),
        "verdict": verdict,
    }


if __name__ == "__main__":
    ok, msg = validate_uscc_18("911101055825564383")
    print("[Offline Mod-31 Self-Test]", ok, msg)
    if API_KEY:
        print(json.dumps(evaluate_supplier_judicial_gate("乐视控股（北京）有限公司", "911101055825564383"), ensure_ascii=False, indent=2))
