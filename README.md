# Zerois MCP Server & Python Compliance Toolkit (`zerois-mcp-toolkit`)

[![Release](https://img.shields.io/badge/Release-v0.2.0-164bff.svg)](https://github.com/Apex-Origin/zerois-mcp-toolkit/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B%20(Zero%20Deps)-0ea5e9.svg)](./zerois_toolkit.py)
[![MCP Dual Transport](https://img.shields.io/badge/MCP-Streamable%20HTTP%20%7C%20SSE%20%7C%20Stdio-00b894.svg)](https://www.zerois.cn/docs)

**Official Model Context Protocol (MCP) Server & zero-dependency Python 3.9+ SDK for [Zerois (零序 · https://www.zerois.cn)](https://www.zerois.cn).**

Connect AI Agents (**Cursor, Claude Desktop, Windsurf, Cline, Cherry Studio, Dify**) and backend services to **77+ standardized business verification APIs** (China MIIT ICP filing, Enterprise KYB & 25% UBO ownership, Judicial dishonest/high-consumption/litigation screening, Tax credit & general taxpayer status, CNAPS 12-digit bank clearing codes, PBOC segmented LPR legal interest, EU VIES VAT, US OFAC/UN sanctions, ISO 6346 maritime containers, 10-digit Customs HS tariffs, OSS SBOM license audit, KEV vulnerabilities) and **14 OpenAI-compatible foundation models** (including **7 permanently free `¥0` models** such as `DeepSeek-R1-0528`, `Qwen3-8B`, `BAAI/bge-m3` 1024-dim embeddings, and `PaddleOCR-VL-1.5`).

---

## Quick Start: Connect via MCP (3 Transport Modes)

### Mode A: Hosted Remote Streamable HTTP (Recommended — Zero Local Install)

Add directly to `.cursor/mcp.json`, Windsurf, or Claude MCP settings (see [`mcp.example.json`](./mcp.example.json)):

```json
{
  "mcpServers": {
    "zerois": {
      "url": "https://api.zerois.cn/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_ZEROIS_API_KEY"
      }
    }
  }
}
```

- **Context-Saving Category Filter**: Expose only specific domain tools to save LLM context tokens:
  `https://api.zerois.cn/mcp?category=enterprise,finance,logistics`
- **Legacy HTTP+SSE Endpoint** (for Cline / Cherry Studio): `https://api.zerois.cn/mcp/sse`

### Mode B: Local `stdio` MCP Server (`pip install` — Includes 4 Offline Zero-Key Tools)

```bash
pip install git+https://github.com/Apex-Origin/zerois-mcp-toolkit.git
```

Configure in `claude_desktop_config.json` (works offline without a key for the 4 built-in statutory validators, and federates all 77+ cloud tools when `ZEROIS_API_KEY` is provided):

```json
{
  "mcpServers": {
    "zerois-local": {
      "command": "zerois-mcp",
      "env": {
        "ZEROIS_API_KEY": "YOUR_ZEROIS_API_KEY"
      }
    }
  }
}
```

---

## Offline 0ms Pre-Flight Statutory Validators (Zero Dependencies)

Validate dirty inputs locally in `0ms` before spending downstream API quota:

```bash
# 1. GB 32100-2015 18-digit China Unified Social Credit Code (企业统一社会信用代码模31校验)
python zerois_toolkit.py check-uscc 91440300708461136T

# 2. ISO 13616 International Bank Account Number (国际电汇 IBAN 模97校验)
python zerois_toolkit.py check-iban DE89370400440532013000

# 3. ISO 6346 11-char Shipping Container Number (国际海运集装箱号模11校验)
python zerois_toolkit.py check-container MSCU5285725

# 4. Canonical Email Alias Deduplicator (Gmail/Proton 点号与 +别名唯一主号还原)
python zerois_toolkit.py canonical-email "a.l.e.x+trial99@googlemail.com"
```

---

## Runnable Production Playbooks ([`examples/`](./examples))

All 8 playbooks run on **Python 3.9+ standard library only** (`export ZEROIS_API_KEY="zs_live_..."`):

| Script | Real-World Engineering Scenario | Endpoints Covered |
| :--- | :--- | :--- |
| [`examples/01_icp_domain_security.py`](./examples/01_icp_domain_security.py) | **Domain & Email Security Audit**: MIIT ICP filing check + CNNIC/RDAP WHOIS expiry + SPF/DMARC anti-spoofing grade | `/v1/enterprise/icp-beian`<br>`/v1/enterprise/domain-intel` |
| [`examples/02_supplier_kyb_ubo_cnaps.py`](./examples/02_supplier_kyb_ubo_cnaps.py) | **SRM Supplier Onboarding & KYB**: Offline Mod-31 check + Business registry + General taxpayer status + 25% UBO penetration + 12-digit CNAPS bank branch | `/v1/enterprise/enterprise-registry`<br>`/v1/finance/taxpayer-status`<br>`/v1/enterprise/enterprise-ubo-beneficiary`<br>`/v1/finance/cnaps-bank-code` |
| [`examples/03_cross_border_tro_vat_hs.py`](./examples/03_cross_border_tro_vat_hs.py) | **Cross-Border E-Commerce & Trade**: US/EU TRO trademark infringement audit + EU VIES 27-state VAT check + 10-digit Customs HS export tax rebate + OFAC SDN screening | `/v1/enterprise/crossborder-tro-audit`<br>`/v1/finance/eu-vat-verify`<br>`/v1/logistics/customs-hs-code`<br>`/v1/enterprise/global-sanctions-screen` |
| [`examples/04_legal_lpr_workday_settle.py`](./examples/04_legal_lpr_workday_settle.py) | **Litigation Finance & Settlement**: Multi-period PBOC LPR overdue interest calculation + Chinese statutory makeup-workday `T+N` settlement deferral | `/v1/finance/pboc-lpr-rate`<br>`/v1/utility/workday-calendar` |
| [`examples/05_agent_safe_reader_rag.py`](./examples/05_agent_safe_reader_rag.py) | **AI Agent Safe Web Reader & Free RAG**: Punycode IDN homograph phishing gatekeeper + HTML-to-Markdown noise stripping + `¥0` free `BAAI/bge-m3` embeddings & `DeepSeek-R1` | `/v1/enterprise/phishing-url-detect`<br>`/v1/nlp/web-markdown-extract`<br>`https://ai.zerois.cn/v1` |
| [`examples/06_judicial_three_dim_audit.py`](./examples/06_judicial_three_dim_audit.py) | **3-Dim Judicial Risk Gatekeeper** *(New in v0.2.0)*: Concurrent check of dishonest debtors, high-consumption restriction orders & active enforcement cases | `/v1/enterprise/enterprise-dishonest`<br>`/v1/enterprise/enterprise-high-consumption`<br>`/v1/enterprise/enterprise-judicial-litigation` |
| [`examples/07_sbom_spdx_cve_gatekeeper.py`](./examples/07_sbom_spdx_cve_gatekeeper.py) | **CI/CD SBOM License & KEV Gatekeeper** *(New in v0.2.0)*: Zero-dep `package.json` / `requirements.txt` / `go.mod` parser + AGPL/GPL copyleft & known-exploited CVE blocker | `/v1/enterprise/oss-license-audit`<br>`/v1/enterprise/cve-vuln-intel` |
| [`examples/08_foreign_trade_iso6346_sanctions.py`](./examples/08_foreign_trade_iso6346_sanctions.py) | **Foreign Trade Shipping & Sanctions Preflight** *(New in v0.2.0)*: Offline ISO 6346 Mod-11 container check + UN/LOCODE voyage days + HS tax rebate + OFAC suffix-stripped screening | `/v1/logistics/shipping-container`<br>`/v1/logistics/customs-hs-code`<br>`/v1/enterprise/global-sanctions-screen` |

---

## 50+ Interactive Web Workbenches (No Login Required for Trial)

Try any capability visually in the browser at **[https://www.zerois.cn/tools](https://www.zerois.cn/tools)** (or browse all 24 CSV batch scripts):

- **Enterprise & Domain**: [MIIT ICP Filing Workbench](https://www.zerois.cn/tools/icp-beian) · [WHOIS & SPF/DMARC Generator](https://www.zerois.cn/tools/domain-intel) · [25% UBO Ownership Graph](https://www.zerois.cn/tools/enterprise-ubo-beneficiary) · [Judicial Litigation & Enforcement](https://www.zerois.cn/tools/enterprise-judicial-litigation) · [Punycode Phishing Microscope](https://www.zerois.cn/tools/phishing-url-detect) · [OSS SBOM AGPL/GPL Auditor](https://www.zerois.cn/tools/oss-license-audit)
- **Tax, Finance & Legal**: [General Taxpayer & VAT Deduction](https://www.zerois.cn/tools/taxpayer-status) · [EU VIES VAT & Reverse-Charge Clause](https://www.zerois.cn/tools/eu-vat-verify) · [12-Digit CNAPS Bank Lookup](https://www.zerois.cn/tools/cnaps-bank-code) · [PBOC Segmented LPR Calculator](https://www.zerois.cn/tools/pboc-lpr-rate)
- **Cross-Border & Logistics**: [Amazon/TikTok TRO Listing Auditor](https://www.zerois.cn/tools/crossborder-tro-audit) · [OFAC/UN Sanctions 12-Party Screen](https://www.zerois.cn/tools/global-sanctions-screen) · [10-Digit Customs HS Duty & Rebate](https://www.zerois.cn/tools/customs-hs-code) · [ISO 6346 Container & Voyage Estimator](https://www.zerois.cn/tools/shipping-container)

---

## Machine-Readable Discovery Endpoints

- **Portal & Console**: [https://www.zerois.cn](https://www.zerois.cn)
- **API Catalog (77+ APIs)**: [https://www.zerois.cn/apis](https://www.zerois.cn/apis)
- **OpenAI-Compatible LLM Plaza**: [https://www.zerois.cn/models](https://www.zerois.cn/models)
- **OpenAPI 3.1 Specification**: `https://www.zerois.cn/openapi.json`
- **MCP Auto-Discovery Manifest**: `https://www.zerois.cn/.well-known/mcp.json`
- **LLM Documentation Index**: [`https://www.zerois.cn/llms.txt`](https://www.zerois.cn/llms.txt) / [`llms-full.txt`](https://www.zerois.cn/llms-full.txt)

## License

MIT © [Apex-Origin Technology (Fuzhou) Co., Ltd. · Zerois 零序](https://www.zerois.cn)
