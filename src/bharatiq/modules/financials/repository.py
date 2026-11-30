import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bharatiq.modules.financials.models import FinancialPeriod, PeriodType


class FinancialRepository:
    """Data-access layer for financial periods and line items."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_annual_periods(self, company_id: uuid.UUID) -> list[FinancialPeriod]:
        stmt = (
            select(FinancialPeriod)
            .options(selectinload(FinancialPeriod.line_items))
            .where(
                FinancialPeriod.company_id == company_id,
                FinancialPeriod.period_type == PeriodType.ANNUAL,
                FinancialPeriod.is_consolidated.is_(True),
            )
            .order_by(FinancialPeriod.fiscal_year.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
