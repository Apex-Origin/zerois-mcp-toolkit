# Zerois MCP & Python Compliance Toolkit (`zerois-mcp-toolkit`)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B%20(Zero%20Deps)-164bff.svg)](./zerois_toolkit.py)
[![MCP Streamable HTTP](https://img.shields.io/badge/MCP-Streamable%20HTTP%20%26%20SSE-00b894.svg)](https://www.zerois.cn/docs)

**零序（Zerois · [https://www.zerois.cn](https://www.zerois.cn)）** 官方开源的零依赖 Python 预检工具包与 **MCP（Model Context Protocol）** 接入配置库。

单账号单密钥统一打通：
- **标准化数据接口网关**（`https://api.zerois.cn/v1/...`，覆盖工商财税、司法风控、跨境合规、物流海关、金融清算、气象预警等 **77 款企业级 API** -> [查看接口目录](https://www.zerois.cn/apis)）
- **官方远程 MCP 服务端点**（`https://api.zerois.cn/mcp` 与 `/mcp/sse`，零本地 Node/Python 进程开销，一键挂载至 Cursor、Claude Desktop、Windsurf、Trae、Dify）
- **OpenAI SDK 兼容大模型网关**（`https://ai.zerois.cn/v1`，含 `DeepSeek-R1-0528`、`Qwen3-8B`、`BAAI/bge-m3` 1024 维向量、`PaddleOCR-VL-1.5` 等 **7 款 `¥0` 永久免费模型** -> [查看模型广场](https://www.zerois.cn/models)）
- **50 款免登录专业交互式在线工具箱**（[https://www.zerois.cn/tools](https://www.zerois.cn/tools)）

---

## 一、30 秒挂载远程 MCP Server（Cursor / Claude / Windsurf / Trae）

无需在本地安装任何虚拟环境，直接在 `.cursor/mcp.json` 或客户端配置中填入（参考 [`mcp.example.json`](./mcp.example.json)）：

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

> **按业务域裁剪工具上下文（节省 Agent Token）**：支持通过 URL Query 按需挂载指定行业工具，例如仅暴露企服与财税工具：
> `https://api.zerois.cn/mcp?category=enterprise,finance`

---

## 二、零依赖本地离线国标/国际校验（节省无效下游调用）

[`zerois_toolkit.py`](./zerois_toolkit.py) 仅使用 Python 标准库实现了四项高频前置离线校验算法，可在发起网络请求前毫秒级拦截手误脏数据：

```bash
# 1. GB 32100-2015 18位统一社会信用代码（企业税号）模 31 校验
python zerois_toolkit.py check-uscc 91440300708461136T

# 2. ISO 13616 国际银行电汇 IBAN 账号模 97 校验
python zerois_toolkit.py check-iban DE89370400440532013000

# 3. ISO 6346 国际海运 11 位集装箱号模 11 校验位核对
python zerois_toolkit.py check-container MSCU1234566

# 4. Gmail / Proton 点号与 +别名裂变唯一主号指纹还原
python zerois_toolkit.py canonical-email "a.l.e.x+trial99@googlemail.com"
```

---

## 三、Python 标准库直连数据接口与 `¥0` 免费向量模型

```python
from zerois_toolkit import ZeroisClient, verify_uscc_mod31

client = ZeroisClient(api_key="YOUR_ZEROIS_API_KEY")

# 1. 先本地 0ms 校验 18 位税号，通过后再查一般纳税人资格与历年 A 级纳税信用
tax_id = "91440300708461136T"
ok, expected = verify_uscc_mod31(tax_id)
if ok:
    tax_report = client.call_api("/v1/finance/taxpayer-status", {"keyword": tax_id})
    print(tax_report["data"]["enterpriseName"], tax_report["data"]["isGeneralTaxpayer"])

# 2. 民商事诉讼逾期付款 LPR 逐期分段利息自动精算
lpr_res = client.call_api("/v1/finance/pboc-lpr-rate", {
    "mode": "calc_interest",
    "principal": "500000",
    "startDate": "2024-01-15",
    "endDate": "2026-12-28",
    "lprTerm": "1Y",
    "multiplier": "1.5",
})
print("分段累计逾期利息(元):", lpr_res["data"]["interestCalculation"]["totalInterestYuan"])

# 3. 调用 ¥0 免费 BAAI/bge-m3 生成 1024 维多语种 RAG 检索向量
vec = client.embed_texts(["增值税专用发票进项抵扣准入规范"])
print("Embedding 维度:", len(vec["data"][0]["embedding"]))
```

---

## 四、高频免登录在线工具直达（网页即开即用）

| 业务领域 | 精选在线专业工作台（支持 CSV 台账导出） |
| :--- | :--- |
| **企服与域名安全** | [ICP备案四端核验与页脚代码生成](https://www.zerois.cn/tools/icp-beian) · [域名WHOIS与SPF/DMARC加固生成器](https://www.zerois.cn/tools/domain-intel) · [实控人与25%受益所有人(UBO)穿透](https://www.zerois.cn/tools/enterprise-ubo-beneficiary) · [钓鱼同形域名Unicode显微镜](https://www.zerois.cn/tools/phishing-url-detect) · [临时邮箱与主号去重检测](https://www.zerois.cn/tools/email-deliverability-risk) |
| **财税清算与法务** | [一般纳税人资格与专票抵扣测算器](https://www.zerois.cn/tools/taxpayer-status) · [欧盟VIES税号核验与反向征税条款生成](https://www.zerois.cn/tools/eu-vat-verify) · [12位人民银行联行号检索](https://www.zerois.cn/tools/cnaps-bank-code) · [银行卡BIN/国际IBAN/SWIFT解剖](https://www.zerois.cn/tools/bank-card-iban) · [诉讼逾期分段LPR利息计算器](https://www.zerois.cn/tools/pboc-lpr-rate) |
| **跨境外贸与合规** | [跨境电商TRO侵权词分栏审单](https://www.zerois.cn/tools/crossborder-tro-audit) · [OFAC与联合国制裁提单12方联筛](https://www.zerois.cn/tools/global-sanctions-screen) · [10位海关HS编码完税与退税精算](https://www.zerois.cn/tools/customs-hs-code) · [国家标准GB包装印制现行效力巡检](https://www.zerois.cn/tools/national-standard) · [开源组件AGPL/GPL传染SBOM批审](https://www.zerois.cn/tools/oss-license-audit) |
| **物流日历与内容** | [全国快递短信提单与停滞诊断](https://www.zerois.cn/tools/express-track) · [国际集装箱ISO6346与海运船期估算](https://www.zerois.cn/tools/shipping-container) · [网页正文降噪转Markdown与RAG切片](https://www.zerois.cn/tools/web-markdown-extract) · [8大网盘发货死链并发检测](https://www.zerois.cn/tools/netdisk-link-check) · [法定调休与A股交易日T+N推算](https://www.zerois.cn/tools/workday-calendar) |

---

## 五、机器可读规范与 AI 索引端点

- OpenAPI 3.1 规范：`https://www.zerois.cn/openapi.json`
- AI 大模型站点索引：[`https://www.zerois.cn/llms.txt`](https://www.zerois.cn/llms.txt) / [`llms-full.txt`](https://www.zerois.cn/llms-full.txt)
- MCP 服务发现清单：`https://www.zerois.cn/.well-known/mcp.json`

## License

MIT © [极数本源（福州）科技有限公司 · Zerois 零序](https://www.zerois.cn)
