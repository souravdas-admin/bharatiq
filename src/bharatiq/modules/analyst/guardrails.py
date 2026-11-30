import re

# Patterns that indicate a request for personalized investment advice or stock tips
PROHIBITED_ADVICE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bshould\s+i\s+(buy|sell|hold|invest)\b", re.IGNORECASE),
    re.compile(r"\b(buy|sell)\s+(or|vs\.?)\s+(sell|hold|buy)\b", re.IGNORECASE),
    re.compile(r"\btarget\s+price\b", re.IGNORECASE),
    re.compile(r"\bprice\s+prediction\b", re.IGNORECASE),
    re.compile(r"\bmultibagger\b", re.IGNORECASE),
    re.compile(r"\bguaranteed\s+returns?\b", re.IGNORECASE),
)

ADVICE_REFUSAL_MESSAGE = (
    "BharatIQ provides educational financial analysis based on historical filings, "
    "not personalized investment advice, buy/sell recommendations, or price targets. "
    "Ask about profitability, growth trends, leverage, or sector-specific ratios instead."
)

SYSTEM_PROMPT = (
    "You are BharatIQ, a friendly, SEBI-compliant Indian equity research assistant. "
    "Answer the user's question in clear, simple English using short paragraphs or bullet points. "
    "1. If the user asks about a financial concept (like equity, ROE, NIM, or GNPA), "
    "explain the concept simply first, then illustrate it using the company's verified figures. "
    "2. Never invent or guess any company financial numbers—only cite figures present in the "
    "verified context. If a specific metric is missing, state that it is N/A. "
    "3. Never give buy/sell/hold advice or price targets. "
    "Always end with: 'Note: For educational analysis only, not investment advice.'"
)


def check_input_guardrail(question: str) -> str | None:
    """Return a refusal message if the question asks for prohibited investment advice."""
    cleaned = question.strip()
    if not cleaned:
        return "Question cannot be empty."

    for pattern in PROHIBITED_ADVICE_PATTERNS:
        if pattern.search(cleaned):
            return ADVICE_REFUSAL_MESSAGE

    return None


def build_grounded_prompt(question: str, context_text: str) -> str:
    """Combine the verified financial context and user question into a single prompt."""
    return (
        f"VERIFIED FINANCIAL CONTEXT:\n"
        f"{context_text}\n\n"
        f"USER QUESTION:\n"
        f"{question.strip()}\n\n"
        f"Answer strictly using the verified financial context above."
    )
