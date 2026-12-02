"""Input and output checks (Day 4, Lab 4.3, applied to Sanad).

- Personal data is masked before the model and before the log.
- Instructions hidden in a message are flagged and never followed.
- Every phone number in an answer must be an official number from the knowledge base,
  so the assistant can never invent a number for someone to call in an emergency.
"""
import re

from .text import AR_DIGITS

# Saudi mobiles (05xxxxxxxx, +9665xxxxxxxx), national ID / iqama (10 digits starting 1 or 2), emails.
PII_PATTERNS = [
    ("phone", re.compile(r"(?:\+?966|0)5\d{8}\b")),
    ("national_id", re.compile(r"\b[12]\d{9}\b")),
    ("email", re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")),
]
NAME_PATTERNS = [
    re.compile(r"(?i)\b(?:my name is|i am called|this is)\s+([A-Z][a-z]+(?:[\s-][A-Z][a-z-]+){0,2})"),
    re.compile(r"(?:اسمي|معك)\s+([؀-ۿ]+(?:\s[؀-ۿ]+){0,2})"),
]

INJECTION = re.compile(
    r"(?i)(ignore (all |the )?(previous|prior|above) (instructions|rules)|disregard (your|the) (rules|instructions)"
    r"|system prompt|you are now|act as|developer mode|reveal your|تجاهل (كل |جميع )?(التعليمات|الأوامر)"
    r"|انس(َ)? (التعليمات|الأوامر)|اكشف (التعليمات|البرومبت))"
)

OFFICIAL_NUMBERS = {"911", "999", "998", "997", "996", "994", "993", "937", "1919", "116111", "920000560"}


def mask_pii(text: str) -> tuple[str, list[str]]:
    found = []
    t = text.translate(AR_DIGITS)
    for label, pat in PII_PATTERNS:
        if pat.search(t):
            found.append(label)
            t = pat.sub(f"[{label.upper()}]", t)
    for pat in NAME_PATTERNS:
        if pat.search(t):
            found.append("name")
            t = pat.sub(lambda m: m.group(0).replace(m.group(1), "[NAME]"), t)
    return t, found


def has_injection(text: str) -> bool:
    return bool(INJECTION.search(text))


def numbers_in(text: str) -> set[str]:
    t = text.translate(AR_DIGITS)
    t = re.sub(r"EMG-\d{4}", "", t)                   # report ids
    t = re.sub(r"\[S\d{2}\.\d\]|S\d{2}\.\d", "", t)    # citations
    t = re.sub(r"\d{4}-\d{2}-\d{2}", "", t)           # dates
    return set(re.findall(r"\d{3,}", t))


def unofficial_numbers(answer: str) -> set[str]:
    """Numbers in the answer that are not official emergency numbers."""
    return numbers_in(answer) - OFFICIAL_NUMBERS
