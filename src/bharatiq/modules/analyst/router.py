from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.core.database import get_db
from bharatiq.modules.analyst.schemas import AnalystAnswerResponse, AnalystQuestionRequest
from bharatiq.modules.analyst.service import AnalystNotFoundError, AnalystService

router = APIRouter(prefix="/api/v1/analyst", tags=["AI Analyst"])


@router.post("/ask", response_model=AnalystAnswerResponse)
async def ask_analyst(
    payload: AnalystQuestionRequest,
    db: AsyncSession = Depends(get_db),
) -> AnalystAnswerResponse:
    service = AnalystService(db)
    try:
        return await service.answer_question(payload)
    except AnalystNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
