from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.modules.analyst.context_builder import format_financial_context
from bharatiq.modules.analyst.guardrails import (
    SYSTEM_PROMPT,
    build_grounded_prompt,
    check_input_guardrail,
)
from bharatiq.modules.analyst.llm_client import LLMProvider, get_llm_provider
from bharatiq.modules.analyst.schemas import AnalystAnswerResponse, AnalystQuestionRequest
from bharatiq.modules.financials.service import FinancialService


class AnalystNotFoundError(Exception):
    """Raised when the requested company cannot be found."""


class AnalystService:
    """Grounded RAG pipeline: Guardrail -> Verified Financials -> LLM Explanation."""

    def __init__(self, db: AsyncSession, provider: LLMProvider | None = None) -> None:
        self.financial_service = FinancialService(db)
        self.provider = provider or get_llm_provider()

    async def answer_question(self, payload: AnalystQuestionRequest) -> AnalystAnswerResponse:
        # 1. Input guardrail check (blocks investment advice before touching DB or LLM)
        refusal = check_input_guardrail(payload.question)
        if refusal is not None:
            return AnalystAnswerResponse(
                question=payload.question,
                answer=refusal,
                provider="guardrail",
                guardrail_triggered=True,
            )

        # 2. Retrieve verified financial statements & deterministic ratios
        financials = await self.financial_service.get_company_financials(
            identifier=payload.identifier,
            years=payload.years,
        )
        if financials is None:
            raise AnalystNotFoundError(f"Company '{payload.identifier}' not found.")

        # 3. Build grounded fact sheet & prompt
        context_text = format_financial_context(financials)
        grounded_prompt = build_grounded_prompt(payload.question, context_text)

        # 4. Generate grounded explanation via configured LLM provider
        answer = await self.provider.generate(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=grounded_prompt,
        )

        return AnalystAnswerResponse(
            company_id=financials.company_id,
            display_name=financials.display_name,
            accounting_domain=financials.accounting_domain,
            question=payload.question,
            answer=answer,
            provider=self.provider.name,
            guardrail_triggered=False,
            context_years=[p.fiscal_year for p in financials.periods],
        )
