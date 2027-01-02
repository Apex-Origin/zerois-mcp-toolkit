#!/usr/bin/env python3
"""
zerois_toolkit.py — Official MCP Server (Stdio + Remote Bridge) & Zero-Dependency Python 3.9+ SDK
for Zerois Cloud Gateway (https://www.zerois.cn)

Features:
1. Local 0ms offline pre-flight statutory validators (zero API key required):
   - GB 32100-2015 18-digit Chinese Unified Social Credit Code (USCC) Mod-31 check
   - ISO 13616 International Bank Account Number (IBAN) Mod-97 check
   - ISO 6346 11-character Shipping Container Number Mod-11 check
   - Anti-abuse canonical email normalizer (Gmail/Proton dot & +alias deduplication)
2. Native Local MCP Stdio JSON-RPC 2.0 Server (`zerois-mcp` or `python zerois_toolkit.py mcp-stdio`):
   - Exposes the 4 offline statutory validators locally with zero network latency
   - Transparently federates & proxies all 77+ cloud tools from `https://api.zerois.cn/mcp`
     whenever `ZEROIS_API_KEY` is set in environment variables
3. Zero-dependency HTTPS client (`ZeroisClient`) for:
   - Standardized Enterprise Data APIs (`https://api.zerois.cn/v1/...`)
   - OpenAI-compatible LLM & Free BGE-M3 Embeddings Gateway (`https://ai.zerois.cn/v1`)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

__version__ = "0.2.0"

USCC_ALPHABET = "0123456789ABCDEFGHJKLMNPQRTUWXY"
USCC_WEIGHTS = (1, 3, 9, 27, 19, 26, 16, 17, 20, 29, 25, 13, 8, 24, 10, 30, 28)

ISO6346_CHAR_VALUES: Dict[str, int] = {
    "0": 0, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9,
    "A": 10, "B": 12, "C": 13, "D": 14, "E": 15, "F": 16, "G": 17, "H": 18, "I": 19,
    "J": 20, "K": 21, "L": 23, "M": 24, "N": 25, "O": 26, "P": 27, "Q": 28, "R": 29,
    "S": 30, "T": 31, "U": 32, "V": 34, "W": 35, "X": 36, "Y": 37, "Z": 38,
}


def verify_uscc_mod31(code: str) -> Tuple[bool, Optional[str]]:
    """
    Offline GB 32100-2015 check for 18-digit Chinese Unified Social Credit Code (统一社会信用代码).
    Returns (is_valid, expected_check_char).
    """
    clean = re.sub(r"[\s-]+", "", code).upper()
    if len(clean) != 18:
        return False, None
    total = 0
    for idx in range(17):
        ch = clean[idx]
        pos = USCC_ALPHABET.find(ch)
        if pos < 0:
            return False, None
        total += pos * USCC_WEIGHTS[idx]
    rem = (31 - (total % 31)) % 31
    expected = USCC_ALPHABET[rem]
    return clean[17] == expected, expected


def verify_iban_mod97(iban: str) -> bool:
    """Offline ISO 13616 Mod-97 verification for international bank account numbers (IBAN)."""
    clean = re.sub(r"[\s-]+", "", iban).upper()
    if not re.match(r"^[A-Z]{2}\d{2}[A-Z0-9]{10,30}$", clean):
        return False
    rearranged = clean[4:] + clean[:4]
    digits = "".join(str(ord(c) - 55) if "A" <= c <= "Z" else c for c in rearranged)
    return int(digits) % 97 == 1


def verify_container_iso6346(container_no: str) -> Tuple[bool, Optional[int]]:
    """
    Offline ISO 6346 check for 11-character shipping container numbers (e.g. MSCU6639870).
    Returns (is_valid, expected_check_digit).
    """
    clean = re.sub(r"[\s-]+", "", container_no).upper()
    if not re.match(r"^[A-Z]{3}[UJZ]\d{7}$", clean):
        return False, None
    weighted = sum(ISO6346_CHAR_VALUES[clean[i]] * (1 << i) for i in range(10))
    expected = (weighted % 11) % 10
    return int(clean[10]) == expected, expected


def canonicalize_email(email: str) -> str:
    """Normalize Gmail/Googlemail/Proton dot-ignoring & +tag alias variants into a unique account key."""
    clean = email.strip().lower()
    if "@" not in clean:
        return clean
    local, domain = clean.rsplit("@", 1)
    if domain == "googlemail.com":
        domain = "gmail.com"
    if "+" in local:
        local = local.split("+", 1)[0]
    if domain in ("gmail.com", "proton.me", "protonmail.com"):
        local = local.replace(".", "")
    return f"{local}@{domain}"


class ZeroisClient:
    """Lightweight stdlib-only client for Zerois Data API & OpenAI-compatible AI Gateway."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_origin: str = "https://api.zerois.cn",
        ai_origin: str = "https://ai.zerois.cn",
        timeout: float = 25.0,
    ) -> None:
        self.api_key = (api_key or os.getenv("ZEROIS_API_KEY") or os.getenv("ZEROIS_KEY") or "").strip()
        if not self.api_key:
            raise ValueError("Missing ZEROIS_API_KEY (or ZEROIS_KEY). Get one free at https://www.zerois.cn")
        self.api_origin = api_origin.rstrip("/")
        self.ai_origin = ai_origin.rstrip("/")
        self.timeout = timeout

    def call_api(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        path = endpoint if endpoint.startswith("/") else f"/{endpoint}"
        req = urllib.request.Request(
            f"{self.api_origin}{path}",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "User-Agent": f"zerois-mcp-toolkit/{__version__}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def embed_texts(self, texts: List[str], model: str = "BAAI/bge-m3") -> Dict[str, Any]:
        """Generate 1024-dim dense vectors using free BAAI/bge-m3 on https://ai.zerois.cn/v1/embeddings."""
        req = urllib.request.Request(
            f"{self.ai_origin}/v1/embeddings",
            data=json.dumps({"model": model, "input": texts}, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "User-Agent": f"zerois-mcp-toolkit/{__version__}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: str = "deepseek-ai/DeepSeek-R1-0528-Qwen3-8B",
        temperature: float = 0.3,
    ) -> Dict[str, Any]:
        """Call OpenAI-compatible chat/reasoning models (including ¥0 free DeepSeek-R1-0528 & Qwen3-8B)."""
        req = urllib.request.Request(
            f"{self.ai_origin}/v1/chat/completions",
            data=json.dumps(
                {"model": model, "messages": messages, "temperature": temperature, "stream": False},
                ensure_ascii=False,
            ).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "User-Agent": f"zerois-mcp-toolkit/{__version__}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=max(self.timeout, 60.0)) as resp:
            return json.loads(resp.read().decode("utf-8"))


# ---------------------------------------------------------------------------
# Local Stdio MCP JSON-RPC 2.0 Server (Offline Tools + Remote MCP Federation)
# ---------------------------------------------------------------------------

OFFLINE_MCP_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "zerois_offline_verify_uscc",
        "description": "Offline 0ms GB 32100-2015 Mod-31 check for 18-digit Chinese Unified Social Credit Code (统一社会信用代码).",
        "inputSchema": {
            "type": "object",
            "properties": {"code": {"type": "string", "description": "18-digit Chinese Unified Social Credit Code"}},
            "required": ["code"],
        },
    },
    {
        "name": "zerois_offline_verify_iban",
        "description": "Offline 0ms ISO 13616 Mod-97 verification for international bank account numbers (IBAN).",
        "inputSchema": {
            "type": "object",
            "properties": {"iban": {"type": "string", "description": "International Bank Account Number (IBAN)"}},
            "required": ["iban"],
        },
    },
    {
        "name": "zerois_offline_verify_container",
        "description": "Offline 0ms ISO 6346 Mod-11 check digit verification for 11-char shipping containers (e.g. MSCU6639870).",
        "inputSchema": {
            "type": "object",
            "properties": {"container_no": {"type": "string", "description": "11-character ISO 6346 container number"}},
            "required": ["container_no"],
        },
    },
    {
        "name": "zerois_offline_canonical_email",
        "description": "Offline email alias deduplicator (strips Gmail/Proton dots and +alias tags to expose canonical account identity).",
        "inputSchema": {
            "type": "object",
            "properties": {"email": {"type": "string", "description": "Raw email address"}},
            "required": ["email"],
        },
    },
]


def _forward_remote_mcp(method: str, params: Dict[str, Any], api_key: str, category: str = "") -> Optional[Dict[str, Any]]:
    mcp_url = os.getenv("ZEROIS_MCP_URL", "https://api.zerois.cn/mcp").rstrip("/")
    if category:
        sep = "&" if "?" in mcp_url else "?"
        mcp_url = f"{mcp_url}{sep}category={category}"
    payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    req = urllib.request.Request(
        mcp_url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": f"zerois-mcp-stdio/{__version__}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return {"error": {"code": -32000, "message": f"Remote Zerois MCP error: {exc}"}}


def main_mcp_stdio() -> int:
    """Run local MCP JSON-RPC 2.0 server over stdin/stdout."""
    api_key = (os.getenv("ZEROIS_API_KEY") or os.getenv("ZEROIS_KEY") or "").strip()
    category = (os.getenv("ZEROIS_MCP_CATEGORY") or "").strip()

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue

        req_id = msg.get("id")
        method = msg.get("method", "")
        params = msg.get("params") or {}

        if req_id is None:
            # JSON-RPC notification (e.g. notifications/initialized)
            continue

        if method == "initialize":
            proto = params.get("protocolVersion") or "2024-11-05"
            mode_note = (
                "Connected in hybrid mode: 4 local offline validators + remote Zerois cloud tools."
                if api_key
                else "Running in offline-only mode (4 local zero-dependency validators loaded). Set ZEROIS_API_KEY or ZEROIS_KEY to mount 77+ remote Zerois cloud tools."
            )
            res: Dict[str, Any] = {
                "protocolVersion": proto,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "zerois-mcp-toolkit", "version": __version__},
                "instructions": mode_note,
            }
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, "result": res}, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue

        if method == "ping":
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, "result": {}}) + "\n")
            sys.stdout.flush()
            continue

        if method == "tools/list":
            tools = list(OFFLINE_MCP_TOOLS)
            if api_key:
                remote = _forward_remote_mcp("tools/list", {}, api_key, category)
                if remote and "result" in remote and isinstance(remote["result"].get("tools"), list):
                    tools.extend(remote["result"]["tools"])
            sys.stdout.write(
                json.dumps({"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}, ensure_ascii=False) + "\n"
            )
            sys.stdout.flush()
            continue

        if method == "tools/call":
            t_name = params.get("name", "")
            t_args = params.get("arguments") or {}
            if t_name == "zerois_offline_verify_uscc":
                ok, exp = verify_uscc_mod31(str(t_args.get("code", "")))
                txt = json.dumps({"valid": ok, "expectedCheckChar": exp}, ensure_ascii=False)
                out = {"content": [{"type": "text", "text": txt}], "isError": False}
            elif t_name == "zerois_offline_verify_iban":
                ok = verify_iban_mod97(str(t_args.get("iban", "")))
                out = {"content": [{"type": "text", "text": json.dumps({"valid": ok})}], "isError": False}
            elif t_name == "zerois_offline_verify_container":
                ok, exp = verify_container_iso6346(str(t_args.get("container_no", "")))
                txt = json.dumps({"valid": ok, "expectedCheckDigit": exp}, ensure_ascii=False)
                out = {"content": [{"type": "text", "text": txt}], "isError": False}
            elif t_name == "zerois_offline_canonical_email":
                canon = canonicalize_email(str(t_args.get("email", "")))
                out = {"content": [{"type": "text", "text": json.dumps({"canonicalEmail": canon})}], "isError": False}
            elif api_key:
                remote = _forward_remote_mcp("tools/call", params, api_key, category)
                if remote and "result" in remote:
                    out = remote["result"]
                else:
                    err_msg = (remote or {}).get("error", {}).get("message", "Remote call failed")
                    out = {"content": [{"type": "text", "text": err_msg}], "isError": True}
            else:
                out = {
                    "content": [
                        {
                            "type": "text",
                            "text": f"Tool '{t_name}' requires ZEROIS_API_KEY (register free at https://www.zerois.cn).",
                        }
                    ],
                    "isError": True,
                }
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, "result": out}, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue

        sys.stdout.write(
            json.dumps(
                {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}
            )
            + "\n"
        )
        sys.stdout.flush()
    return 0


def main_cli() -> int:
    parser = argparse.ArgumentParser(description="Zerois Offline Statutory Validator & MCP Server CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("mcp-stdio", help="Start local MCP JSON-RPC 2.0 server over stdio")

    p_uscc = sub.add_parser("check-uscc", help="Validate 18-digit Chinese enterprise tax ID (GB 32100)")
    p_uscc.add_argument("code")

    p_iban = sub.add_parser("check-iban", help="Validate international IBAN (ISO 13616 Mod-97)")
    p_iban.add_argument("iban")

    p_ctn = sub.add_parser("check-container", help="Validate 11-char shipping container (ISO 6346)")
    p_ctn.add_argument("container")

    p_em = sub.add_parser("canonical-email", help="Deduplicate Gmail/Proton dot & +alias tricks")
    p_em.add_argument("email")

    args = parser.parse_args()
    if args.cmd == "mcp-stdio":
        return main_mcp_stdio()
    if args.cmd == "check-uscc":
        ok, exp = verify_uscc_mod31(args.code)
        print(json.dumps({"input": args.code, "valid": ok, "expectedCheckChar": exp}, ensure_ascii=False))
        return 0 if ok else 1
    if args.cmd == "check-iban":
        ok = verify_iban_mod97(args.iban)
        print(json.dumps({"input": args.iban, "valid": ok}, ensure_ascii=False))
        return 0 if ok else 1
    if args.cmd == "check-container":
        ok, exp = verify_container_iso6346(args.container)
        print(json.dumps({"input": args.container, "valid": ok, "expectedCheckDigit": exp}, ensure_ascii=False))
        return 0 if ok else 1
    if args.cmd == "canonical-email":
        print(json.dumps({"input": args.email, "canonicalEmail": canonicalize_email(args.email)}, ensure_ascii=False))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main_cli())
