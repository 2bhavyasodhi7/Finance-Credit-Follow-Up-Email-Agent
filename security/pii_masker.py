"""PII masker -- detects and masks sensitive data before sending to cloud LLM."""

import re
from typing import Dict, Tuple


class PIIMasker:
    """Masks and unmasks PII using reversible token replacement."""

    def __init__(self):
        self._mask_map: Dict[str, str] = {}
        self._reverse_map: Dict[str, str] = {}
        self._counter = 0
        self._patterns = {
            'EMAIL': re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'),
            'PHONE': re.compile(r'(?:\+91[-\s]?)?[6-9]\d{9}'),
            'PAN': re.compile(r'[A-Z]{5}\d{4}[A-Z]'),
            'AADHAAR': re.compile(r'\d{4}\s?\d{4}\s?\d{4}'),
            'BANK_ACC': re.compile(r'\d{9,18}'),
        }

    def mask_text(self, text: str) -> Tuple[str, Dict[str, str]]:
        """Replace PII with tokens. Returns (masked_text, reverse_map)."""
        masked = text
        for pii_type, pattern in self._patterns.items():
            for match in pattern.finditer(masked):
                original = match.group()
                if original not in self._mask_map:
                    self._counter += 1
                    token = f"<{pii_type}_{self._counter}>"
                    self._mask_map[original] = token
                    self._reverse_map[token] = original

        for original, token in self._mask_map.items():
            masked = masked.replace(original, token)

        return masked, dict(self._reverse_map)

    def unmask_text(self, masked_text: str, mask_map: Dict[str, str] = None) -> str:
        """Restore original PII values from tokens."""
        rmap = mask_map or self._reverse_map
        result = masked_text
        for token, original in rmap.items():
            result = result.replace(token, original)
        return result

    def mask_for_logging(self, text: str) -> str:
        """One-way mask for audit logs -- PII is permanently redacted with asterisks."""
        result = text
        for pii_type, pattern in self._patterns.items():
            for match in pattern.finditer(result):
                original = match.group()
                if pii_type == 'EMAIL':
                    parts = original.split('@')
                    masked = f"{parts[0][:2]}***@{parts[1]}" if len(parts) == 2 else '***'
                elif pii_type == 'PHONE':
                    masked = original[:4] + '***' + original[-2:]
                else:
                    masked = original[:2] + '*' * (len(original) - 4) + original[-2:]
                result = result.replace(original, masked)
        return result

    def reset(self):
        self._mask_map.clear()
        self._reverse_map.clear()
        self._counter = 0
