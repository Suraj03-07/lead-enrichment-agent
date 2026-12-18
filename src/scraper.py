"""Step 1: headless browser fetch + subpage discovery."""
from typing import List, Optional, Tuple
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from playwright.sync_api import TimeoutError as PlaywrightTimeout

from src.config import BLOCK_HINTS, MAX_SUBPAGES, PAGE_TIMEOUT_MS, SUBPAGE_KEYWORDS
from src.utils import log


def normalize_url(domain: str) -> str:
    domain = domain.strip().rstrip("/")
    return domain if domain.startswith("http") else f"https://{domain}"


def looks_blocked(html: str) -> bool:
    """Tiny pages that mention captcha / access denied = bot blocker."""
    text = html.lower()
    return len(text) < 6000 and any(hint in text for hint in BLOCK_HINTS)


def fetch_html(browser, url: str) -> Tuple[Optional[str], Optional[str]]:
    """Return (html, error). Never raises."""
    page = browser.new_page()
    try:
        response = page.goto(url, timeout=PAGE_TIMEOUT_MS, wait_until="domcontentloaded")
        page.wait_for_timeout(1500)  # let JS render
        if response is not None and response.status >= 400:
            return None, f"HTTP {response.status} for {url}"
        html = page.content()
        if looks_blocked(html):
            return None, f"Bot blocker detected at {url}"
        return html, None
    except PlaywrightTimeout:
        return None, f"Timeout loading {url}"
    except Exception as exc:  # network errors, DNS, SSL, etc.
        return None, f"{type(exc).__name__} loading {url}"
    finally:
        page.close()


def same_site(url_a: str, url_b: str) -> bool:
    strip = lambda u: urlparse(u).netloc.replace("www.", "")
    return strip(url_a) == strip(url_b)


def find_subpage_links(html: str, base_url: str) -> List[str]:
    """Pick links like /about, /team, /contact (same site only)."""
    soup = BeautifulSoup(html, "html.parser")
    found = {}
    for a in soup.find_all("a", href=True):
        full = urljoin(base_url, a["href"]).split("#")[0].split("?")[0].rstrip("/")
        if not same_site(full, base_url) or full == base_url.rstrip("/"):
            continue
        path = urlparse(full).path.lower()
        for rank, keyword in enumerate(SUBPAGE_KEYWORDS):
            if keyword in path and path.count("/") <= 2:
                found.setdefault(full, rank)
                break
    ordered = sorted(found, key=lambda link: found[link])
    return ordered[:MAX_SUBPAGES]


def scrape_domain(browser, domain: str) -> Tuple[List[Tuple[str, str]], List[str]]:
    """Return ([(url, html), ...], [errors])."""
    pages, errors = [], []
    base_url = normalize_url(domain)

    html, err = fetch_html(browser, base_url)
    if err:
        errors.append(err)
        return pages, errors
    pages.append((base_url, html))

    for link in find_subpage_links(html, base_url):
        sub_html, sub_err = fetch_html(browser, link)
        if sub_err:
            errors.append(sub_err)
            log(f"  skipped: {sub_err}")
            continue
        pages.append((link, sub_html))
    return pages, errors
