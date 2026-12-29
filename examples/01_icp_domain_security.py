#!/usr/bin/env python3
"""
01_icp_domain_security.py — Domain Compliance & Corporate Email Anti-Spoofing Audit
Checks:
  1. MIIT ICP Filing status (/v1/enterprise/icp-beian)
  2. CNNIC/RDAP WHOIS registration expiry, TLS 1.3 certificate & SPF/DMARC grade (/v1/enterprise/domain-intel)
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from zerois_toolkit import ZeroisClient


def audit_domain(client: ZeroisClient, domain: str) -> None:
    print(f"=== Auditing Domain: {domain} ===")
    icp = client.call_api("/v1/enterprise/icp-beian", {"keyword": domain, "serviceType": "website"})["data"]
    print(
        f"[MIIT ICP] Registered={icp.get('registered')} | Entity={icp.get('unitName')} "
        f"| License={icp.get('serviceLicence')}"
    )

    intel = client.call_api("/v1/enterprise/domain-intel", {"domain": domain})["data"]
    reg = intel.get("registration") or {}
    mail = intel.get("emailSecurity") or {}
    ssl = intel.get("sslInspection") or {}
    print(
        f"[WHOIS/TLS] Registrar={reg.get('registrar')} | DaysToExpiry={reg.get('daysUntilExpiry')} "
        f"| TLS={ssl.get('tlsVersion')} ({ssl.get('daysRemaining')}d remaining)"
    )
    print(
        f"[Email Sec] Provider={mail.get('emailProvider')} | Grade={mail.get('securityGrade')} "
        f"| SPF={mail.get('spfPolicy')} | DMARC={mail.get('dmarcPolicy')}"
    )


if __name__ == "__main__":
    audit_domain(ZeroisClient(), "zerois.cn")
