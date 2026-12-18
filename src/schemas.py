"""Pydantic models = strict structured output."""
from typing import List, Optional
from pydantic import BaseModel, Field


class TeamMember(BaseModel):
    name: str
    role: str = ""
    linkedin_url: Optional[str] = None


class LLMExtraction(BaseModel):
    """What we ask the LLM to return (JSON schema is sent to Ollama)."""
    company_overview: str = Field(description="Exactly 2 sentences: what the company does")
    target_audience: str = Field(description="Who the product is built for")
    contact_emails: List[str] = Field(default_factory=list)
    leadership: List[TeamMember] = Field(default_factory=list)


class CompanyIntel(BaseModel):
    """Final record saved to output.json."""
    domain: str
    company_overview: str = ""
    target_audience: str = ""
    contact_emails: List[str] = Field(default_factory=list)
    leadership: List[TeamMember] = Field(default_factory=list)
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    pages_visited: List[str] = Field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0
    error: Optional[str] = None
