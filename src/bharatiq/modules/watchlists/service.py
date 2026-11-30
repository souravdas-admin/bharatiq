import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.modules.companies.models import Company, Sector
from bharatiq.modules.companies.service import CompanyService
from bharatiq.modules.watchlists.models import WatchlistItem
from bharatiq.modules.watchlists.schemas import (
    WatchlistAddRequest,
    WatchlistItemRead,
    WatchlistResponse,
)


class WatchlistCompanyNotFoundError(Exception):
    """Raised when the requested company does not exist."""


class WatchlistDuplicateError(Exception):
    """Raised when the company is already in the user's watchlist."""


class WatchlistItemNotFoundError(Exception):
    """Raised when removing a company not present in the user's watchlist."""


class WatchlistService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.company_service = CompanyService(db)

    async def list_items(self, user_id: uuid.UUID) -> WatchlistResponse:
        stmt = (
            select(WatchlistItem, Company, Sector)
            .join(Company, WatchlistItem.company_id == Company.id)
            .join(Sector, Company.sector_id == Sector.id)
            .where(WatchlistItem.user_id == user_id)
            .order_by(WatchlistItem.created_at.desc())
        )
        rows = (await self.db.execute(stmt)).all()

        items = [
            WatchlistItemRead(
                id=item.id,
                company_id=company.id,
                display_name=company.display_name,
                sector=sector.name,
                accounting_domain=sector.accounting_domain,
                notes=item.notes,
                created_at=item.created_at,
            )
            for item, company, sector in rows
        ]
        return WatchlistResponse(total=len(items), items=items)

    async def add_item(
        self,
        user_id: uuid.UUID,
        payload: WatchlistAddRequest,
    ) -> WatchlistItemRead:
        company = await self.company_service.resolve_company(payload.identifier)
        if company is None:
            raise WatchlistCompanyNotFoundError(f"Company '{payload.identifier}' not found.")

        existing = await self.db.scalar(
            select(WatchlistItem).where(
                WatchlistItem.user_id == user_id,
                WatchlistItem.company_id == company.id,
            )
        )
        if existing is not None:
            raise WatchlistDuplicateError(f"'{company.display_name}' is already in your watchlist.")

        sector = await self.db.get(Sector, company.sector_id)
        assert sector is not None

        item = WatchlistItem(
            user_id=user_id,
            company_id=company.id,
            notes=payload.notes.strip() if payload.notes else None,
        )
        self.db.add(item)
        await self.db.commit()
        await self.db.refresh(item)

        return WatchlistItemRead(
            id=item.id,
            company_id=company.id,
            display_name=company.display_name,
            sector=sector.name,
            accounting_domain=sector.accounting_domain,
            notes=item.notes,
            created_at=item.created_at,
        )

    async def remove_item(self, user_id: uuid.UUID, identifier: str) -> None:
        company = await self.company_service.resolve_company(identifier)
        if company is None:
            raise WatchlistCompanyNotFoundError(f"Company '{identifier}' not found.")

        result = await self.db.execute(
            delete(WatchlistItem).where(
                WatchlistItem.user_id == user_id,
                WatchlistItem.company_id == company.id,
            )
        )
        await self.db.commit()

        if result.rowcount == 0:
            raise WatchlistItemNotFoundError(f"'{company.display_name}' is not in your watchlist.")
