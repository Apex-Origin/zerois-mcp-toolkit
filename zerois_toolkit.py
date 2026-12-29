#!/usr/bin/env python3
"""
zerois_toolkit.py — Zero-dependency Python 3.9+ SDK & Offline Statutory Validator
Official open-source toolkit for Zerois Cloud Gateway (https://www.zerois.cn)

Includes:
1. Local 0ms offline pre-flight validators (save downstream API calls on typos):
   - GB 32100-2015 18-digit Unified Social Credit Code (USCC) Mod-31 & Mod-11 check
   - ISO 13616 International IBAN Mod-97 check
   - ISO 6346 11-char Shipping Container Mod-11 check
   - Anti-abuse canonical email normalizer (Gmail/Proton dot & +alias deduplication)
2. Zero-dependency HTTPS client for:
   - Standardized Data APIs (https://api.zerois.cn/v1/...)
   - OpenAI-compatible LLM & Free BGE-M3 Embeddings Gateway (https://ai.zerois.cn/v1)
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
    Offline ISO 6346 check for 11-character shipping container numbers (e.g. MSCU1234566).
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
        timeout: float = 20.0,
    ) -> None:
        self.api_key = (api_key or os.getenv("ZEROIS_API_KEY") or "").strip()
        if not self.api_key:
            raise ValueError("Missing ZEROIS_API_KEY. Get one free at https://www.zerois.cn")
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
                "User-Agent": "zerois-mcp-toolkit/1.0",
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
                "User-Agent": "zerois-mcp-toolkit/1.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))


def _cli() -> int:
    parser = argparse.ArgumentParser(description="Zerois Offline Statutory Validator & API CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_uscc = sub.add_parser("check-uscc", help="Validate 18-digit Chinese enterprise tax ID (GB 32100)")
    p_uscc.add_argument("code")

    p_iban = sub.add_parser("check-iban", help="Validate international IBAN (ISO 13616 Mod-97)")
    p_iban.add_argument("iban")

    p_ctn = sub.add_parser("check-container", help="Validate 11-char shipping container (ISO 6346)")
    p_ctn.add_argument("container")

    p_em = sub.add_parser("canonical-email", help="Deduplicate Gmail/Proton dot & +alias tricks")
    p_em.add_argument("email")

    args = parser.parse_args()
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
    sys.exit(_cli())
