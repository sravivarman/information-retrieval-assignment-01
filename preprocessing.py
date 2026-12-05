import re
import unicodedata


def normalize_unicode(text):
    """Normalize Unicode characters and ligatures."""
    return unicodedata.normalize("NFKC", text)


def tokenize(text):
    """Extract words, numbers and hyphenated terms."""
    text = normalize_unicode(text)

    pattern = r"\w+(?:[-‐‑–]\w+)*"

    return re.findall(pattern, text)
