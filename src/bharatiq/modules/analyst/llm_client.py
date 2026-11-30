from typing import Protocol

import httpx

from bharatiq.core.config import get_settings


class LLMProvider(Protocol):
    """Interface for any LLM backend plugged into BharatIQ."""

    name: str

    async def generate(self, system_prompt: str, user_prompt: str) -> str: ...


class DeterministicFallbackProvider:
    """Offline fallback that summarizes verified context without external API calls."""

    name = "deterministic_fallback"

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        # Extract the verified context block from the grounded prompt
        context_block = user_prompt.split("USER QUESTION:")[0]
        context_block = context_block.replace("VERIFIED FINANCIAL CONTEXT:", "").strip()

        lines = [line.strip() for line in context_block.splitlines() if line.strip()]
        company_line = next((ln for ln in lines if ln.startswith("Company:")), "Company: Unknown")
        latest_fy = next((ln for ln in lines if ln.startswith("--- FY")), "Latest period")
        latest_ratios = next((ln for ln in lines if ln.startswith("Ratios:")), "Ratios: N/A")
        latest_growth = next(
            (ln for ln in lines if ln.startswith("YoY Growth:")), "YoY Growth: N/A"
        )

        return (
            f"Based on verified filings for {company_line.replace('Company:', '').strip()} "
            f"({latest_fy.strip('- ').strip()}):\n"
            f"- {latest_ratios}\n"
            f"- {latest_growth}\n\n"
            f"Note: For educational analysis only, not investment advice."
        )


class GeminiProvider:
    """Calls the Gemini REST API using httpx with strict system instructions."""

    name = "gemini"

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash") -> None:
        self.api_key = api_key
        self.model = model

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.1},
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                url,
                params={"key": self.api_key},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    if settings.gemini_api_key:
        return GeminiProvider(api_key=settings.gemini_api_key, model=settings.gemini_model)
    return DeterministicFallbackProvider()
