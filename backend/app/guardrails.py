import re

PATTERNS = {
    "SIN": r"\b\d{3}[-\s]?\d{3}[-\s]?\d{3}\b",
    "CREDIT_CARD": r"\b(?:\d{4}[-\s]?){3}\d{4}\b",
    "ACCOUNT_NUMBER": r"\b\d{7,12}\b",
}

def sanitize_prompt(text: str) -> tuple[str, list[str]]:
    """
    Masks sensitive financial identifiers and returns (sanitized_text, list_of_redacted_types).
    """
    redacted_types = []
    sanitized = text

    for label, pattern in PATTERNS.items():
        if re.search(pattern, sanitized):
            sanitized = re.sub(pattern, f"[REDACTED_{label}]", sanitized)
            redacted_types.append(label)

    return sanitized, redacted_types
    