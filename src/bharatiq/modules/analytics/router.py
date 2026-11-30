from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.core.database import get_db
from bharatiq.modules.analytics.schemas import PeerComparisonResponse, ScreenerResponse
from bharatiq.modules.analytics.service import (
    AnalyticsService,
    CompanyNotFoundError,
    ComparisonError,
    DomainMismatchError,
)
from bharatiq.modules.companies.models import AccountingDomain

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])


@router.get("/compare", response_model=PeerComparisonResponse)
async def compare_peers(
    tickers: str = Query(
        ...,
        description="Comma-separated tickers, ISINs, or UUIDs (2 to 5 companies, e.g. TCS,INFY)",
    ),
    fiscal_year: int | None = Query(
        default=None,
        ge=2000,
        le=2100,
        description="Fiscal year to compare (defaults to latest available)",
    ),
    db: AsyncSession = Depends(get_db),
) -> PeerComparisonResponse:
    service = AnalyticsService(db)
    try:
        return await service.compare_peers(raw_tickers=tickers, fiscal_year=fiscal_year)
    except CompanyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (DomainMismatchError, ComparisonError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc


@router.get("/screener", response_model=ScreenerResponse)
async def screen_companies(
    domain: AccountingDomain | None = Query(
        default=None, description="Filter by accounting domain (e.g. general, banking)"
    ),
    sector: str | None = Query(
        default=None, description="Filter by sector code (e.g. IT, BANKING, ENERGY)"
    ),
    fiscal_year: int = Query(default=2025, ge=2000, le=2100),
    min_roe: Decimal | None = Query(default=None, description="Minimum ROE (%)"),
    max_debt_to_equity: Decimal | None = Query(
        default=None, description="Maximum Debt-to-Equity ratio (general companies)"
    ),
    min_operating_margin: Decimal | None = Query(
        default=None, description="Minimum Operating Margin (%) (general companies)"
    ),
    min_nim: Decimal | None = Query(
        default=None, description="Minimum Net Interest Margin (%) (banks)"
    ),
    max_gnpa: Decimal | None = Query(default=None, description="Maximum Gross NPA (%) (banks)"),
    sort_by: str = Query(default="roe_pct", description="Ratio key to sort by"),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    db: AsyncSession = Depends(get_db),
) -> ScreenerResponse:
    service = AnalyticsService(db)
    return await service.screen_companies(
        domain=domain,
        sector=sector,
        fiscal_year=fiscal_year,
        min_roe=min_roe,
        max_debt_to_equity=max_debt_to_equity,
        min_operating_margin=min_operating_margin,
        min_nim=min_nim,
        max_gnpa=max_gnpa,
        sort_by=sort_by,
        sort_order=sort_order,
    )
