from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.core.database import get_db
from bharatiq.modules.companies.schemas import CompanyListResponse, CompanyRead
from bharatiq.modules.companies.service import CompanyService

router = APIRouter(prefix="/api/v1/companies", tags=["Companies"])


@router.get("", response_model=CompanyListResponse)
async def list_companies(
    q: str | None = Query(default=None, description="Search by name, ticker, or ISIN"),
    sector: str | None = Query(
        default=None, description="Filter by sector code (e.g. IT, BANKING)"
    ),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> CompanyListResponse:
    service = CompanyService(db)
    companies, total = await service.search_companies(
        q=q, sector=sector, limit=limit, offset=offset
    )
    return CompanyListResponse(total=total, items=companies)


@router.get("/{identifier}", response_model=CompanyRead)
async def get_company(
    identifier: str,
    db: AsyncSession = Depends(get_db),
) -> CompanyRead:
    service = CompanyService(db)
    company = await service.resolve_company(identifier)
    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company '{identifier}' not found",
        )
    return company
