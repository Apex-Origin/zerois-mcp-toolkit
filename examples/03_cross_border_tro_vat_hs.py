#!/usr/bin/env python3
"""
03_cross_border_tro_vat_hs.py — Cross-Border E-Commerce & International Trade Compliance
Checks:
  1. Amazon/TikTok US/EU Listing TRO Trademark Infringement Audit (/v1/enterprise/crossborder-tro-audit)
  2. EU Commission VIES 27-Member-State VAT Number Verification (/v1/finance/eu-vat-verify)
  3. 10-Digit Customs HS Tariff & Export Tax Rebate Simulation (/v1/logistics/customs-hs-code)
  4. US OFAC SDN / UN / EU Sanctions Screening (/v1/enterprise/global-sanctions-screen)
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from zerois_toolkit import ZeroisClient


def run_crossborder_checks(client: ZeroisClient) -> None:
    tro = client.call_api("/v1/enterprise/crossborder-tro-audit", {
        "text": "Magnetic Wireless Charger Compatible with MagSafe iPhone Stand",
        "marketplace": "US",
        "platform": "amazon",
    })["data"]
    print(f"[TRO Listing] Passed={tro.get('passed')} | RiskScore={tro.get('riskScore')} | Hits={tro.get('hitCount')}")

    vat = client.call_api("/v1/finance/eu-vat-verify", {"vatNumber": "IE6388047V"})["data"]
    print(f"[EU VIES VAT] {vat.get('fullVatNumber')} -> Valid={vat.get('valid')} | Entity={vat.get('companyName')}")

    hs = client.call_api("/v1/logistics/customs-hs-code", {
        "keyword": "8471301000",
        "goodsValueCny": "100000",
    })["data"]
    detail = hs.get("primaryDetail") or {}
    sim = hs.get("taxSimulation") or {}
    print(
        f"[Customs HS] {detail.get('hsCode')} ({detail.get('productName')}) "
        f"| ExportRebateRate={detail.get('exportRebateRate')} -> EstRebate=¥{sim.get('exportTaxRebateCny')}"
    )

    sanc = client.call_api("/v1/enterprise/global-sanctions-screen", {
        "name": "Acme Global Logistics Ltd",
        "entityType": "company",
    })["data"]
    print(f"[OFAC/UN/EU] Hit={sanc.get('hit')} | Risk={sanc.get('riskLevelZh')} | Ref={sanc.get('screeningRef')}")


if __name__ == "__main__":
    run_crossborder_checks(ZeroisClient())
