from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.modules.companies.models import AccountingDomain
from bharatiq.modules.companies.service import CompanyService
from bharatiq.modules.financials.calculator import compute_ratios, compute_yoy_growth
from bharatiq.modules.financials.repository import FinancialRepository
from bharatiq.modules.financials.schemas import (
    CompanyFinancialsResponse,
    FinancialLineItemRead,
    FinancialPeriodRead,
)


class FinancialService:
    """Combines stored financial statements with deterministic ratio & growth math."""

    def __init__(self, db: AsyncSession) -> None:
        self.company_service = CompanyService(db)
        self.repo = FinancialRepository(db)

    async def get_company_financials(
        self,
        identifier: str,
        years: int = 5,
    ) -> CompanyFinancialsResponse | None:
        company = await self.company_service.resolve_company(identifier)
        if company is None:
            return None

        domain = company.sector.accounting_domain
        periods = await self.repo.get_annual_periods(company.id)

        # Pick the primary top-line metric based on sector domain
        top_line_key = "net_interest_income" if domain == AccountingDomain.BANKING else "revenue"

        enriched: list[FinancialPeriodRead] = []
        prev_metrics: dict[str, Decimal] | None = None

        for period in periods:
            metrics_map = {item.metric_code: item.value for item in period.line_items}
            ratios = compute_ratios(metrics_map, domain)

            yoy_growth: dict[str, Decimal | None] = {
                f"{top_line_key}_yoy_pct": compute_yoy_growth(
                    metrics_map.get(top_line_key),
                    prev_metrics.get(top_line_key) if prev_metrics else None,
                ),
                "net_profit_yoy_pct": compute_yoy_growth(
                    metrics_map.get("net_profit"),
                    prev_metrics.get("net_profit") if prev_metrics else None,
                ),
            }

            enriched.append(
                FinancialPeriodRead(
                    fiscal_year=period.fiscal_year,
                    period_type=period.period_type,
                    quarter=period.quarter,
                    period_end_date=period.period_end_date,
                    is_consolidated=period.is_consolidated,
                    currency=period.currency,
                    unit=period.unit,
                    line_items=[
                        FinancialLineItemRead.model_validate(item) for item in period.line_items
                    ],
                    ratios=ratios,
                    yoy_growth=yoy_growth,
                )
            )
            prev_metrics = metrics_map

        # Return newest fiscal year first, limited to requested number of years
        latest_first = list(reversed(enriched))[:years]

        return CompanyFinancialsResponse(
            company_id=company.id,
            display_name=company.display_name,
            accounting_domain=domain,
            periods=latest_first,
        )
