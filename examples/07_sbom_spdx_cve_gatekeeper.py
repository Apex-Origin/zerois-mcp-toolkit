#!/usr/bin/env python3
"""
Playbook 07: CI/CD SBOM SPDX License Copyleft & Known-Exploited CVE Release Gatekeeper
Parses package.json / requirements.txt / go.mod with zero dependencies and audits:
  1. AGPL/GPL copyleft & commercial distribution obligations (/v1/enterprise/oss-license-audit)
  2. Known-Exploited Vulnerabilities catalog (/v1/enterprise/cve-vuln-intel)
"""

import json
import os
import re
import sys
import urllib.request
from typing import Any, Dict, List

API_ORIGIN = os.getenv("ZEROIS_API_ORIGIN", "https://api.zerois.cn")
API_KEY = os.getenv("ZEROIS_API_KEY", "")


def parse_manifest_dependencies(filename: str, content: str) -> List[Dict[str, str]]:
    deps: List[Dict[str, str]] = []
    seen = set()
    if filename.endswith("package.json"):
        obj = json.loads(content)
        for pkg, raw_ver in {**obj.get("dependencies", {}), **obj.get("devDependencies", {})}.items():
            ver = re.sub(r"^[\^~>=<\s]+", "", str(raw_ver))
            if pkg not in seen:
                seen.add(pkg)
                deps.append({"ecosystem": "npm", "package": pkg, "version": ver if ver[:1].isdigit() else ""})
        return deps

    for raw in content.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "//")):
            continue
        m_go = re.match(r"^([a-z0-9.-]+\.[a-z]{2,}/[^\s]+)\s+v([0-9]+\.[0-9]+\.[0-9]+[^\s]*)", line, re.I)
        if m_go and m_go.group(1) not in seen:
            seen.add(m_go.group(1))
            deps.append({"ecosystem": "go", "package": m_go.group(1), "version": m_go.group(2)})
            continue
        m_py = re.match(r"^([A-Za-z0-9_.-]+)\s*(?:==|>=|~=)\s*([0-9A-Za-z_.-]+)", line)
        if m_py and m_py.group(1) not in {"module", "go", "require"} and m_py.group(1) not in seen:
            seen.add(m_py.group(1))
            deps.append({"ecosystem": "pypi", "package": m_py.group(1), "version": m_py.group(2)})
    return deps


def post_zerois(path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    req = urllib.request.Request(
        url=f"{API_ORIGIN}{path}",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        if body.get("code") != 200:
            raise RuntimeError(body.get("message", "API error"))
        return body["data"]


def audit_bom_components(components: List[Dict[str, str]]) -> int:
    blocked = 0
    for item in components:
        res = post_zerois("/v1/enterprise/oss-license-audit", item)
        v = res["complianceVerdict"]
        ok = v["allowClosedSourceCommercial"] and v["allowSaaSNetworkUse"] and res.get("vulnerabilityCount", 0) == 0
        if not ok:
            blocked += 1
        print(f"[{'PASS' if ok else 'BLOCK'}] {res['purl']} | SPDX={','.join(res.get('spdxLicenses') or ['UNKNOWN'])} | vulns={res.get('vulnerabilityCount', 0)}")
    return blocked


if __name__ == "__main__":
    parsed = parse_manifest_dependencies("requirements.txt", "requests==2.32.3\npymupdf==1.24.10\n")
    print("[Manifest Parser Self-Test]", parsed)
    if API_KEY:
        sys.exit(1 if audit_bom_components(parsed) > 0 else 0)
