import uuid

from pydantic import BaseModel, Field

from bharatiq.modules.companies.models import AccountingDomain


class AnalystQuestionRequest(BaseModel):
    identifier: str = Field(..., description="Company ticker, ISIN, or UUID (e.g. TCS, HDFCBANK)")
    question: str = Field(..., min_length=3, max_length=500)
    years: int = Field(default=5, ge=1, le=10)


class AnalystAnswerResponse(BaseModel):
    company_id: uuid.UUID | None = None
    display_name: str | None = None
    accounting_domain: AccountingDomain | None = None
    question: str
    answer: str
    provider: str
    guardrail_triggered: bool
    context_years: list[int] = Field(default_factory=list)
