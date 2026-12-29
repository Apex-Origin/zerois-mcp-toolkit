#!/usr/bin/env python3
"""
05_agent_safe_reader_rag.py — Safe AI Agent Web Reader + Free BGE-M3 Embeddings & DeepSeek-R1
Pipeline:
  1. Punycode IDN Homograph & Phishing URL Gatekeeper (/v1/enterprise/phishing-url-detect)
  2. Adaptive UTF-8/GB18030 HTML-to-GFM-Markdown Extractor (/v1/nlp/web-markdown-extract)
  3. Permanently Free (¥0) 1024-dim BAAI/bge-m3 Vectorization (https://ai.zerois.cn/v1/embeddings)
  4. Permanently Free (¥0) DeepSeek-R1-0528 Reasoning Summary (https://ai.zerois.cn/v1/chat/completions)
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from zerois_toolkit import ZeroisClient


def safe_ingest_and_summarize(client: ZeroisClient, target_url: str) -> None:
    audit = client.call_api("/v1/enterprise/phishing-url-detect", {
        "url": target_url,
        "probeLive": "true",
    })["data"]
    if not audit.get("isSafe") or audit.get("recommendedAction") == "BLOCK_ACCESS":
        raise PermissionError(
            f"[BLOCKED] {audit.get('asciiPunycodeHost')} (renders as {audit.get('unicodeHost')}) "
            f"risk={audit.get('riskScore')}/100"
        )

    doc = client.call_api("/v1/nlp/web-markdown-extract", {
        "url": audit["normalizedUrl"],
        "includeLinks": "false",
        "includeImages": "false",
        "maxChars": "6000",
    })["data"]
    md_text = doc["markdown"]
    print(
        f"[Markdown] {doc.get('title')} | Tokens: {doc.get('rawHtmlTokens')} -> "
        f"{doc.get('markdownTokens')} (saved {doc.get('tokenSavedPercent')}%)"
    )

    emb = client.embed_texts([md_text[:1500]], model="BAAI/bge-m3")
    print(f"[Free BGE-M3] Vector dimension = {len(emb['data'][0]['embedding'])}")

    chat = client.chat_completion(
        messages=[
            {"role": "user", "content": f"用两句话总结以下网页核心服务能力：\n\n{md_text[:2500]}"}
        ],
        model="deepseek-ai/DeepSeek-R1-0528-Qwen3-8B",
    )
    print("[Free DeepSeek-R1]", chat["choices"][0]["message"]["content"].strip())


if __name__ == "__main__":
    safe_ingest_and_summarize(ZeroisClient(), "https://www.zerois.cn/about")
