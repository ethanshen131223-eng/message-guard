import re
from urllib.parse import urlparse


URL_PATTERN = re.compile(
    r"""
    (?:
        https?://[^\s<>"']+
        |
        (?:www\.)[^\s<>"']+
        |
        (?:(?:bit\.ly|t\.co|tinyurl\.com|goo\.gl|ow\.ly|is\.gd|buff\.ly|cutt\.ly|shorturl\.at)/[^\s<>"']+)
        |
        (?:(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,})(?:/[^\s<>"']*)?
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

TRAILING_PUNCTUATION = ".,;:!?)]}'\""


def _normalize_url(raw_url: str) -> str:
    url = raw_url.strip().rstrip(TRAILING_PUNCTUATION)
    parsed = urlparse(url if re.match(r"^https?://", url, re.I) else f"https://{url}")
    hostname = (parsed.hostname or "").lower()
    path = parsed.path or ""
    query = f"?{parsed.query}" if parsed.query else ""
    scheme = parsed.scheme or "https"

    if parsed.port:
        hostname = f"{hostname}:{parsed.port}"

    return f"{scheme}://{hostname}{path}{query}"


def extract_urls(text: str) -> list[str]:
    """Extract and deduplicate URLs while preserving first-seen order."""
    if not text:
        return []

    urls: list[str] = []
    seen: set[str] = set()

    for match in URL_PATTERN.finditer(text):
        normalized = _normalize_url(match.group(0))
        if normalized not in seen:
            seen.add(normalized)
            urls.append(normalized)

    return urls
