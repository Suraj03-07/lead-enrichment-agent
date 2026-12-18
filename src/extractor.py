"""Step 3: LLM extraction with Ollama (small local model) + strict JSON schema."""
from typing import Dict, List, Optional, Tuple

import ollama

from src.config import COST_PER_1K_TOKENS, LLM_RETRIES, MAX_TOTAL_CHARS, OLLAMA_HOST, OLLAMA_MODEL
from src.schemas import CompanyIntel, LLMExtraction, TeamMember
from src.utils import log

SYSTEM_PROMPT = (
    "You extract company information from website text. "
    "Use ONLY the given text. Never invent names, emails or URLs. "
    "If something is missing, return an empty string or empty list. "
    "Reply with JSON only."
)


def build_prompt(domain: str, pages_text: List[str], emails: List[str], linkedin: List[str]) -> str:
    context = "\n\n---\n\n".join(pages_text)[:MAX_TOTAL_CHARS]
    return (
        f"Company domain: {domain}\n\n"
        f"Website text:\n{context}\n\n"
        f"Emails found on site: {emails}\n"
        f"LinkedIn links found on site: {linkedin}\n\n"
        "Return JSON with:\n"
        "- company_overview: exactly 2 sentences about what the company does\n"
        "- target_audience: who the product is built for\n"
        "- contact_emails: generic emails (contact@, sales@, support@...) from the list above\n"
        "- leadership: people with name, role, linkedin_url (only if present in the text/links)"
    )


def call_llm(prompt: str) -> Tuple[Optional[LLMExtraction], Dict[str, int]]:
    """Ask Ollama for schema-valid JSON. Retries once on bad output."""
    client = ollama.Client(host=OLLAMA_HOST)
    usage = {"prompt_tokens": 0, "completion_tokens": 0}
    for attempt in range(1, LLM_RETRIES + 1):
        try:
            response = client.chat(
                model=OLLAMA_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                format=LLMExtraction.model_json_schema(),
                options={"temperature": 0, "num_ctx": 8192},
            )
            usage["prompt_tokens"] += response.prompt_eval_count or 0
            usage["completion_tokens"] += response.eval_count or 0
            return LLMExtraction.model_validate_json(response.message.content), usage
        except Exception as exc:
            log(f"  LLM attempt {attempt} failed: {type(exc).__name__}")
    return None, usage


def clean_leadership(members: List[TeamMember], linkedin_found: List[str]) -> List[TeamMember]:
    """Drop hallucinated LinkedIn URLs: keep only ones really seen on the site."""
    found = {u.lower() for u in linkedin_found}
    cleaned = []
    for m in members:
        if not m.name.strip():
            continue
        url = m.linkedin_url if m.linkedin_url and m.linkedin_url.lower().rstrip("/") in found else None
        cleaned.append(TeamMember(name=m.name.strip(), role=m.role.strip(), linkedin_url=url))
    return cleaned


def score_confidence(intel: CompanyIntel) -> float:
    """Simple completeness score between 0.0 and 1.0."""
    score = 0.0
    score += 0.30 if len(intel.company_overview) > 40 else 0.0
    score += 0.20 if len(intel.target_audience) > 10 else 0.0
    score += 0.20 if intel.contact_emails else 0.0
    score += 0.20 if intel.leadership else 0.0
    score += 0.10 if any(m.linkedin_url for m in intel.leadership) else 0.0
    return round(score, 2)


def build_result(domain: str, extraction: LLMExtraction, emails: List[str], linkedin: List[str],
                 usage: Dict[str, int], pages_visited: List[str]) -> CompanyIntel:
    # keep only emails really present on the site
    good_emails = [e for e in extraction.contact_emails if e.lower() in emails] or emails[:5]
    total_tokens = usage["prompt_tokens"] + usage["completion_tokens"]
    intel = CompanyIntel(
        domain=domain,
        company_overview=extraction.company_overview.strip(),
        target_audience=extraction.target_audience.strip(),
        contact_emails=good_emails,
        leadership=clean_leadership(extraction.leadership, linkedin),
        pages_visited=pages_visited,
        prompt_tokens=usage["prompt_tokens"],
        completion_tokens=usage["completion_tokens"],
        estimated_cost_usd=round(total_tokens / 1000 * COST_PER_1K_TOKENS, 6),
    )
    intel.confidence_score = score_confidence(intel)
    return intel
