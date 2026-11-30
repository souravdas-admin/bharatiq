import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.modules.companies.models import Company
from bharatiq.modules.companies.repository import CompanyRepository


class CompanyService:
    """Business logic for company search and profile resolution."""

    def __init__(self, db: AsyncSession) -> None:
        self.repo = CompanyRepository(db)

    async def search_companies(
        self,
        q: str | None = None,
        sector: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Company], int]:
        return await self.repo.list_companies(q=q, sector_code=sector, limit=limit, offset=offset)

    async def resolve_company(self, identifier: str) -> Company | None:
        try:
            company_uuid = uuid.UUID(identifier)
        except ValueError:
            return await self.repo.get_by_ticker_or_isin(identifier)
        return await self.repo.get_by_id(company_uuid)
