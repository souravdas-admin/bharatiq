from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.core.database import get_db
from bharatiq.modules.financials.schemas import CompanyFinancialsResponse
from bharatiq.modules.financials.service import FinancialService

router = APIRouter(prefix="/api/v1/companies", tags=["Financials"])


@router.get("/{identifier}/financials", response_model=CompanyFinancialsResponse)
async def get_company_financials(
    identifier: str,
    years: int = Query(default=5, ge=1, le=10, description="Number of fiscal years to return"),
    db: AsyncSession = Depends(get_db),
) -> CompanyFinancialsResponse:
    service = FinancialService(db)
    result = await service.get_company_financials(identifier=identifier, years=years)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company '{identifier}' not found",
        )
    return result
