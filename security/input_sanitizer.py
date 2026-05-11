"""Input sanitizer -- defends against prompt injection by cleaning untrusted data."""

import re
from typing import Dict, Any


INJECTION_PATTERNS = [
    re.compile(r'ignore\s+(all\s+)?previous\s+instructions?', re.IGNORECASE),
    re.compile(r'disregard\s+(all\s+)?prior\s+(instructions?|context)', re.IGNORECASE),
    re.compile(r'you\s+are\s+now\s+a', re.IGNORECASE),
    re.compile(r'system\s*:\s*', re.IGNORECASE),
    re.compile(r'<\s*/?system\s*>', re.IGNORECASE),
    re.compile(r'act\s+as\s+(a|an)\s+', re.IGNORECASE),
    re.compile(r'forget\s+(everything|all)', re.IGNORECASE),
    re.compile(r'override\s+(your|the)\s+(rules?|instructions?)', re.IGNORECASE),
    re.compile(r'new\s+instructions?\s*:', re.IGNORECASE),
    re.compile(r'do\s+not\s+follow', re.IGNORECASE),
]


def sanitize_text(text: str) -> str:
    """Strip known prompt injection patterns from text."""
    if not text:
        return ""
    sanitized = text
    for pattern in INJECTION_PATTERNS:
        sanitized = pattern.sub('[REDACTED]', sanitized)
    sanitized = re.sub(r'</?(invoice_data|client_data|system)', '[BLOCKED]', sanitized)
    return sanitized.strip()


def wrap_in_xml_delimiters(data: Dict[str, Any]) -> str:
    """Wrap data in XML tags to isolate it from system instructions."""
    lines = ["<invoice_data>"]
    for key, value in data.items():
        sanitized_value = sanitize_text(str(value))
        lines.append(f"  <{key}>{sanitized_value}</{key}>")
    lines.append("</invoice_data>")
    return "\n".join(lines)


def validate_invoice_fields(data: Dict[str, Any]) -> list[str]:
    """Basic type/format checks. Returns list of errors."""
    errors = []
    if 'amount' in data:
        try:
            amt = float(data['amount'])
            if amt <= 0:
                errors.append("Amount must be positive")
        except (ValueError, TypeError):
            errors.append(f"Invalid amount format: {data['amount']}")
    if 'client_email' in data:
        email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
        if not email_pattern.match(str(data['client_email'])):
            errors.append(f"Invalid email format: {data['client_email']}")
    if 'invoice_no' in data:
        inv_pattern = re.compile(r'^[A-Za-z0-9\-]+$')
        if not inv_pattern.match(str(data['invoice_no'])):
            errors.append(f"Invalid invoice number format: {data['invoice_no']}")
    return errors
