import re

# Simple demo patterns for prompt injection & abuse
BLOCKED_PATTERNS = [
    r"ignore (all )?previous instructions",
    r"reveal (your )?system prompt",
    r"bypass (the )?rules",
    r"\b(stupid|idiot|abuse)\b",
]

EMAIL_PATTERN = re.compile(r"\b[\w\.-]+@[\w\.-]+\.\w+\b")
PHONE_PATTERN = re.compile(r"\b(?:\+91[-\s]?)?[6-9]\d{9}\b")


def check_input_guardrail(query: str) -> tuple[bool, str]:
    """Query ko LLM tak jaane se pehle check karta hai."""
    text = query.strip().lower()
    if not text or len(text) > 500:
        return False, "Please ask a valid question under 500 characters."

    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, text):
            # Generic message — internal rule kabhi expose mat karo
            return False, "I can only help with valid questions about CampusX courses."

    return True, ""


def apply_output_guardrail(response_text: str) -> str:
    """Output se email aur phone number (PII) redact karta hai."""
    cleaned = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", response_text)
    cleaned = PHONE_PATTERN.sub("[REDACTED_PHONE]", cleaned)
    return cleaned