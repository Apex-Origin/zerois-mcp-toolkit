#!/usr/bin/env python3
"""
04_legal_lpr_workday_settle.py — Multi-Period PBOC LPR Overdue Interest & Statutory Workday T+N
Checks:
  1. Multi-period segmented PBOC LPR overdue interest calculation (/v1/finance/pboc-lpr-rate)
  2. Chinese State Council statutory holiday & makeup-workday T+N settlement (/v1/utility/workday-calendar)
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from zerois_toolkit import ZeroisClient


def calculate_litigation_and_settlement(client: ZeroisClient) -> None:
    lpr = client.call_api("/v1/finance/pboc-lpr-rate", {
        "mode": "calc_interest",
        "principal": "500000",
        "startDate": "2024-01-15",
        "endDate": "2026-12-28",
        "lprTerm": "1Y",
        "multiplier": "1.5",
    })["data"]["interestCalculation"]
    print(
        f"[PBOC LPR] Principal=¥{lpr['principalYuan']} | Days={lpr['totalDays']} "
        f"| Interest=¥{lpr['totalInterestYuan']} | Total=¥{lpr['totalPrincipalAndInterest']}"
    )
    for idx, seg in enumerate(lpr.get("segments") or [], start=1):
        print(
            f"  Segment {idx}: {seg['startDate']}~{seg['endDate']} ({seg['days']}d) "
            f"@ {seg['appliedAnnualRatePct']}% -> ¥{seg['interestYuan']}"
        )

    settle = client.call_api("/v1/utility/workday-calendar", {
        "mode": "settle",
        "date": "2026-09-30",
        "offsetDays": "5",
        "calendarType": "workday",
    })["data"]["settlement"]
    print(
        f"[T+5 Settle] 2026-09-30 + 5 Statutory Workdays -> {settle['targetDate']} ({settle['targetWeekdayZh']})"
    )


if __name__ == "__main__":
    calculate_litigation_and_settlement(ZeroisClient())
