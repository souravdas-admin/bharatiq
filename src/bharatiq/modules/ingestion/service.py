from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.core.cache import analytics_cache
from bharatiq.modules.companies.service import CompanyService
from bharatiq.modules.financials.models import FinancialLineItem, FinancialPeriod
from bharatiq.modules.ingestion.schemas import (
    FinancialIngestResponse,
    FinancialPeriodIngest,
)


class IngestionNotFoundError(Exception):
    """Raised when the target company for ingestion does not exist."""


class IngestionService:
    """Idempotent upsert pipeline for ingesting financial filings."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.company_service = CompanyService(db)

    async def ingest_financial_period(
        self,
        payload: FinancialPeriodIngest,
    ) -> FinancialIngestResponse:
        company = await self.company_service.resolve_company(payload.identifier)
        if company is None:
            raise IngestionNotFoundError(f"Company '{payload.identifier}' not found.")

        # 1. Upsert the FinancialPeriod row and get its UUID back
        period_stmt = (
            pg_insert(FinancialPeriod)
            .values(
                company_id=company.id,
                fiscal_year=payload.fiscal_year,
                period_type=payload.period_type,
                quarter=payload.quarter,
                period_end_date=payload.period_end_date,
                is_consolidated=payload.is_consolidated,
                currency=payload.currency.upper(),
                unit=payload.unit.upper(),
            )
            .on_conflict_do_update(
                constraint="uq_financial_period_company_fy",
                set_={
                    "period_end_date": payload.period_end_date,
                    "currency": payload.currency.upper(),
                    "unit": payload.unit.upper(),
                },
            )
            .returning(FinancialPeriod.id)
        )
        period_id = (await self.db.execute(period_stmt)).scalar_one()

        # 2. Bulk upsert all line items for this period
        rows = [
            {
                "period_id": period_id,
                "statement_type": item.statement_type,
                "metric_code": item.metric_code.strip().lower(),
                "metric_label": item.metric_label.strip(),
                "value": item.value,
            }
            for item in payload.line_items
        ]

        items_stmt = pg_insert(FinancialLineItem).values(rows)
        items_stmt = items_stmt.on_conflict_do_update(
            constraint="uq_line_item_period_metric",
            set_={
                "statement_type": items_stmt.excluded.statement_type,
                "metric_label": items_stmt.excluded.metric_label,
                "value": items_stmt.excluded.value,
            },
        )
        await self.db.execute(items_stmt)
        await self.db.commit()
        await analytics_cache.clear()
        return FinancialIngestResponse(
            company_id=company.id,
            display_name=company.display_name,
            period_id=period_id,
            fiscal_year=payload.fiscal_year,
            period_type=payload.period_type,
            items_upserted=len(rows),
        )
