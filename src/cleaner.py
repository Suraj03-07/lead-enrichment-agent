"""Step 2: shrink HTML to clean text; pull emails / LinkedIn links with regex."""
import re
from typing import List

from bs4 import BeautifulSoup

from src.config import MAX_CHARS_PER_PAGE

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
LINKEDIN_RE = re.compile(r"https?://(?:[a-z]{2,3}\.)?linkedin\.com/(?:in|company)/[A-Za-z0-9_%\-]+", re.I)
BAD_EMAIL_PARTS = (".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp", "sentry", "example.com", "wixpress")
REMOVE_TAGS = ["script", "style", "svg", "noscript", "iframe", "nav", "header", "footer", "form", "img"]


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(REMOVE_TAGS):
        tag.decompose()
    lines, seen = [], set()
    for line in soup.get_text("\n", strip=True).splitlines():
        line = line.strip()
        if len(line) < 3 or line in seen:
            continue
        seen.add(line)
        lines.append(line)
    return "\n".join(lines)[:MAX_CHARS_PER_PAGE]


def extract_emails(html: str) -> List[str]:
    emails = {e.lower().strip(".") for e in EMAIL_RE.findall(html)}
    return sorted(e for e in emails if not any(bad in e for bad in BAD_EMAIL_PARTS))


def extract_linkedin_urls(html: str) -> List[str]:
    return sorted({u.rstrip("/") for u in LINKEDIN_RE.findall(html)})
