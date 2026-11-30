import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bharatiq.modules.companies.models import Company, Sector, Security


class CompanyRepository:
    """Data-access layer for Company master data."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_companies(
        self,
        q: str | None = None,
        sector_code: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Company], int]:
        stmt = (
            select(Company)
            .join(Company.sector)
            .options(selectinload(Company.sector), selectinload(Company.securities))
            .where(Company.is_active.is_(True))
        )

        if sector_code:
            stmt = stmt.where(func.upper(Sector.code) == sector_code.upper())

        if q:
            pattern = f"%{q.strip()}%"
            stmt = stmt.outerjoin(Company.securities).where(
                or_(
                    Company.display_name.ilike(pattern),
                    Company.legal_name.ilike(pattern),
                    Security.ticker.ilike(pattern),
                    Security.isin.ilike(pattern),
                )
            )

        # Deduplicate when outerjoin matches multiple securities (NSE + BSE)
        stmt = stmt.distinct()

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.db.execute(count_stmt)).scalar_one()

        paginated_stmt = stmt.order_by(Company.display_name).limit(limit).offset(offset)
        result = await self.db.execute(paginated_stmt)
        return list(result.scalars().all()), total

    async def get_by_id(self, company_id: uuid.UUID) -> Company | None:
        stmt = (
            select(Company)
            .options(selectinload(Company.sector), selectinload(Company.securities))
            .where(Company.id == company_id)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_by_ticker_or_isin(self, identifier: str) -> Company | None:
        normalized = identifier.strip().upper()
        stmt = (
            select(Company)
            .join(Company.securities)
            .options(selectinload(Company.sector), selectinload(Company.securities))
            .where(
                or_(
                    func.upper(Security.ticker) == normalized,
                    func.upper(Security.isin) == normalized,
                )
            )
            .distinct()
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()
