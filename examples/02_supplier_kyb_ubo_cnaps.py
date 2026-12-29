#!/usr/bin/env python3
"""
02_supplier_kyb_ubo_cnaps.py — Automated SRM Supplier Onboarding & AML KYB Pipeline
Checks:
  1. Offline 0ms GB 32100-2015 Mod-31 check on 18-digit Unified Social Credit Code
  2. Business Registry & Insured Employees (/v1/enterprise/enterprise-registry)
  3. General Taxpayer Qualification (/v1/finance/taxpayer-status)
  4. 25%+ Ultimate Beneficial Owner (UBO) Penetration (/v1/enterprise/enterprise-ubo-beneficiary)
  5. 12-Digit PBOC CNAPS Bank Clearing Code Lookup (/v1/finance/cnaps-bank-code)
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from zerois_toolkit import ZeroisClient, verify_uscc_mod31


def onboard_supplier(client: ZeroisClient, credit_code: str, cnaps_code: str) -> None:
    valid, expected = verify_uscc_mod31(credit_code)
    if not valid:
        raise ValueError(f"Invalid GB 32100 USCC '{credit_code}' (expected check char: {expected})")

    reg = client.call_api("/v1/enterprise/enterprise-registry", {"keyword": credit_code})["data"]
    prof = reg.get("profile") or {}
    print(
        f"[Registry] {prof.get('companyName')} | Status={prof.get('operatingStatus')} "
        f"| Rep={prof.get('legalRepresentative')} | Insured={prof.get('insuredEmployees')}"
    )

    tax = client.call_api("/v1/finance/taxpayer-status", {"keyword": credit_code})["data"]
    print(
        f"[Taxpayer] GeneralTaxpayer={tax.get('isGeneralTaxpayer')} "
        f"| Status={tax.get('taxpayerStatusZh')}"
    )

    ubo = client.call_api("/v1/enterprise/enterprise-ubo-beneficiary", {"keyword": credit_code})["data"]
    print(
        f"[AML UBO] ActualController={ubo.get('actualController')} | UBOCount={ubo.get('uboCount')}"
    )

    bank = client.call_api("/v1/finance/cnaps-bank-code", {"bankCode": cnaps_code})["data"]
    branch = bank.get("exactBranch") or (bank.get("list") or [{}])[0]
    print(f"[CNAPS 12] {cnaps_code} -> {branch.get('branchName')} ({branch.get('cityName')})")


if __name__ == "__main__":
    onboard_supplier(ZeroisClient(), "91440300708461136T", "308584001028")
