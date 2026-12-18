"""All settings in one place."""
import os
from dotenv import load_dotenv

load_dotenv()

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")  # small model (~2 GB)
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
PAGE_TIMEOUT_MS = int(os.getenv("PAGE_TIMEOUT_MS", "20000"))
COST_PER_1K_TOKENS = float(os.getenv("COST_PER_1K_TOKENS", "0.0"))

MAX_SUBPAGES = 4            # how many extra pages to visit per domain
MAX_CHARS_PER_PAGE = 2500   # trim each page's text (saves tokens)
MAX_TOTAL_CHARS = 8000      # total text sent to the LLM
LLM_RETRIES = 2

SUBPAGE_KEYWORDS = ["about", "team", "company", "leadership", "contact", "pricing", "people"]

DEFAULT_DOMAINS = ["postman.com", "supabase.com", "vapi.ai"]
OUTPUT_PATH = "output/output.json"

BLOCK_HINTS = [
    "verify you are human", "captcha", "access denied",
    "unusual traffic", "just a moment", "attention required",
]
