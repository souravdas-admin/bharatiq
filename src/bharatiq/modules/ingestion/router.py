from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.core.database import get_db
from bharatiq.modules.ingestion.schemas import (
    FinancialIngestResponse,
    FinancialPeriodIngest,
)
from bharatiq.modules.ingestion.service import IngestionNotFoundError, IngestionService

router = APIRouter(prefix="/api/v1/ingestion", tags=["Ingestion"])


@router.post("/financials", response_model=FinancialIngestResponse)
async def ingest_financials(
    payload: FinancialPeriodIngest,
    db: AsyncSession = Depends(get_db),
) -> FinancialIngestResponse:
    service = IngestionService(db)
    try:
        return await service.ingest_financial_period(payload)
    except IngestionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
