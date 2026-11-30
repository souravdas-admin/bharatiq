import datetime
import uuid
from decimal import Decimal

from bharatiq.modules.analyst.context_builder import format_financial_context
from bharatiq.modules.analyst.guardrails import (
    ADVICE_REFUSAL_MESSAGE,
    build_grounded_prompt,
    check_input_guardrail,
)
from bharatiq.modules.companies.models import AccountingDomain
from bharatiq.modules.financials.models import PeriodType, StatementType
from bharatiq.modules.financials.schemas import (
    CompanyFinancialsResponse,
    FinancialLineItemRead,
    FinancialPeriodRead,
)


def test_guardrail_blocks_buy_sell_advice() -> None:
    assert check_input_guardrail("Should I buy TCS right now?") == ADVICE_REFUSAL_MESSAGE
    assert (
        check_input_guardrail("What is the target price for HDFC Bank?") == ADVICE_REFUSAL_MESSAGE
    )
    assert check_input_guardrail("Is Infosys a multibagger?") == ADVICE_REFUSAL_MESSAGE


def test_guardrail_allows_legitimate_analysis_questions() -> None:
    assert check_input_guardrail("How has TCS ROE trended over the last 3 years?") is None
    assert check_input_guardrail("Explain HDFC Bank's GNPA and NIM in FY2025.") is None


def test_context_builder_formats_verified_numbers() -> None:
    sample = CompanyFinancialsResponse(
        company_id=uuid.uuid4(),
        display_name="TCS",
        accounting_domain=AccountingDomain.GENERAL,
        periods=[
            FinancialPeriodRead(
                fiscal_year=2025,
                period_type=PeriodType.ANNUAL,
                quarter=None,
                period_end_date=datetime.date(2025, 3, 31),
                is_consolidated=True,
                currency="INR",
                unit="CRORE",
                line_items=[
                    FinancialLineItemRead(
                        statement_type=StatementType.INCOME_STATEMENT,
                        metric_code="revenue",
                        metric_label="Revenue from Operations",
                        value=Decimal("255324"),
                    )
                ],
                ratios={"roe_pct": Decimal("51.24"), "debt_to_equity": Decimal("0.09")},
                yoy_growth={"revenue_yoy_pct": Decimal("5.99"), "net_profit_yoy_pct": None},
            )
        ],
    )

    context = format_financial_context(sample)
    assert "Company: TCS" in context
    assert "FY2025" in context
    assert "255324" in context
    assert "roe_pct=51.24" in context
    assert "net_profit_yoy_pct=N/A" in context

    prompt = build_grounded_prompt("Summarize FY2025 revenue.", context)
    assert "VERIFIED FINANCIAL CONTEXT:" in prompt
    assert "Summarize FY2025 revenue." in prompt
