"""Run: python main.py            -> 3 test domains
        python main.py a.com b.io -> your own domains"""
import sys
from typing import List

from playwright.sync_api import sync_playwright

from src.cleaner import extract_emails, extract_linkedin_urls, html_to_text
from src.config import DEFAULT_DOMAINS, OLLAMA_MODEL, OUTPUT_PATH
from src.extractor import build_prompt, build_result, call_llm
from src.schemas import CompanyIntel
from src.scraper import scrape_domain
from src.utils import log, save_json


def process_domain(browser, domain: str) -> CompanyIntel:
    log(f"\n[{domain}] scraping...")
    pages, errors = scrape_domain(browser, domain)
    if not pages:
        return CompanyIntel(domain=domain, error="; ".join(errors) or "No pages fetched")

    all_html = "\n".join(html for _, html in pages)
    emails = extract_emails(all_html)
    linkedin = extract_linkedin_urls(all_html)
    texts = [f"URL: {url}\n{html_to_text(html)}" for url, html in pages]

    log(f"[{domain}] {len(pages)} pages, calling {OLLAMA_MODEL}...")
    extraction, usage = call_llm(build_prompt(domain, texts, emails, linkedin))
    if extraction is None:
        return CompanyIntel(domain=domain, pages_visited=[u for u, _ in pages],
                            contact_emails=emails[:5], error="LLM failed to return valid JSON")

    result = build_result(domain, extraction, emails, linkedin, usage, [u for u, _ in pages])
    if errors:
        result.error = "; ".join(errors)  # partial success: some subpages failed
    return result


def main(domains: List[str]) -> None:
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for domain in domains:
            try:
                result = process_domain(browser, domain)
            except Exception as exc:  # one bad site must never stop the run
                result = CompanyIntel(domain=domain, error=f"Unexpected: {type(exc).__name__}: {exc}")
            results.append(result.model_dump())
            log(f"[{domain}] done | confidence={result.confidence_score} | tokens={result.prompt_tokens + result.completion_tokens}")
        browser.close()

    save_json(OUTPUT_PATH, results)
    log(f"\nSaved {len(results)} records to {OUTPUT_PATH}")


if __name__ == "__main__":
    main(sys.argv[1:] or DEFAULT_DOMAINS)
