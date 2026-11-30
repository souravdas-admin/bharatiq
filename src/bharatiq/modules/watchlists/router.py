from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.core.database import get_db
from bharatiq.modules.auth.dependencies import get_current_user
from bharatiq.modules.auth.models import User
from bharatiq.modules.watchlists.schemas import (
    WatchlistAddRequest,
    WatchlistItemRead,
    WatchlistResponse,
)
from bharatiq.modules.watchlists.service import (
    WatchlistCompanyNotFoundError,
    WatchlistDuplicateError,
    WatchlistItemNotFoundError,
    WatchlistService,
)

router = APIRouter(prefix="/api/v1/watchlists", tags=["Watchlists"])


@router.get("", response_model=WatchlistResponse)
async def get_my_watchlist(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WatchlistResponse:
    return await WatchlistService(db).list_items(current_user.id)


@router.post("", response_model=WatchlistItemRead, status_code=status.HTTP_201_CREATED)
async def add_to_watchlist(
    payload: WatchlistAddRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WatchlistItemRead:
    try:
        return await WatchlistService(db).add_item(current_user.id, payload)
    except WatchlistCompanyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except WatchlistDuplicateError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.delete("/{identifier}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_from_watchlist(
    identifier: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    try:
        await WatchlistService(db).remove_item(current_user.id, identifier)
    except (WatchlistCompanyNotFoundError, WatchlistItemNotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
