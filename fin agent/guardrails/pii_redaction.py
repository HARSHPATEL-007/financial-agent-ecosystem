import re
from typing import Dict, Any

class FinancialPIIRedactor:
    def __init__(self):
        # Optimized financial data regex signatures
        self.patterns = {
            "ABA_ROUTING": r'\b[0-9]{9}\b',
            "BANK_ACCOUNT": r'\b[0-9]{10,17}\b',
            "US_EIN": r'\b[0-9]{2}-[0-9]{7}\b',
            "CREDIT_CARD": r'\b(?:[0-9]{4}[-\s]?){3}[0-9]{4}\b',
        }

    def redact_text(self, text: str) -> str:
        """Masks sensitive financial identifiers within raw strings."""
        if not isinstance(text, str):
            return text
        
        for entity, pattern in self.patterns.items():
            text = re.sub(pattern, f"[REDACTED_{entity}]", text)
        return text

    def sanitize_payload(self, payload: Any) -> Any:
        """Recursively traverses dictionaries/lists to redact PII inline."""
        if isinstance(payload, dict):
            return {k: self.sanitize_payload(v) for k, v in payload.items()}
        elif isinstance(payload, list):
            return [self.sanitize_payload(item) for item in payload]
        elif isinstance(payload, str):
            return self.redact_text(payload)
        return payload

# Initialize global singleton for the mesh
redactor = FinancialPIIRedactor()

def redact_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    return redactor.sanitize_payload(payload)