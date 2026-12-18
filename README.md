# Autonomous Lead Enrichment Agent

Takes company domains → opens them in a headless browser → cleans the text → a small local LLM (Ollama) returns structured JSON.

## Project structure
```
lead-enrichment-agent/
├── main.py            # entry point (runs all domains, never crashes on one failure)
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── output/
│   └── output.json    # sample output (generated)
└── src/
    ├── config.py      # settings
    ├── schemas.py     # Pydantic models (structured output)
    ├── scraper.py     # Playwright: homepage + /about /team /contact ...
    ├── cleaner.py     # HTML -> small clean text, regex for emails/LinkedIn
    ├── extractor.py   # Ollama call, validation, confidence, token/cost
    └── utils.py       # logging, save json
```

## Setup
1. Install Ollama: https://ollama.com/download
2. Pull a small model (~2 GB):
   ```
   ollama pull llama3.2:3b
   ```
   Even smaller: `ollama pull qwen2.5:1.5b` (then set `OLLAMA_MODEL=qwen2.5:1.5b` in `.env`)
3. Python env:
   ```
   python -m venv .venv
   .venv\Scripts\activate        # Windows  (Mac/Linux: source .venv/bin/activate)
   pip install -r requirements.txt
   playwright install chromium
   ```
4. Environment variables:
   ```
   copy .env.example .env        # Mac/Linux: cp .env.example .env
   ```

## Run
```
python main.py                       # postman.com, supabase.com, vapi.ai
python main.py stripe.com notion.so  # your own domains
```
Result: `output/output.json`

## How it works
1. **Scrape** – Playwright loads homepage, finds `/about`, `/team`, `/contact`, `/pricing` links.
2. **Clean** – removes scripts/styles/svg/nav/footer; trims text (saves tokens). Emails & LinkedIn links found by regex.
3. **Extract** – Ollama gets a JSON schema (Pydantic) and must follow it; one retry on bad output.
4. **Validate** – emails/LinkedIn URLs not found on the site are dropped (no hallucinations).
5. **Resilience** – 404, timeout, bot blocker, LLM failure are caught per domain/page.
6. **Cost tracking** – prompt/completion tokens per domain (local model = $0; set `COST_PER_1K_TOKENS` to simulate).

## Output fields
`domain, company_overview, target_audience, contact_emails, leadership[name, role, linkedin_url], confidence_score, pages_visited, prompt_tokens, completion_tokens, estimated_cost_usd, error`

`confidence_score` is computed from how many fields were filled (0.0–1.0).
