import datetime
import uuid

from pydantic import BaseModel, Field

from bharatiq.modules.companies.models import AccountingDomain


class WatchlistAddRequest(BaseModel):
    identifier: str = Field(..., description="Company ticker, ISIN, or UUID (e.g. TCS, HDFCBANK)")
    notes: str | None = Field(default=None, max_length=500)


class WatchlistItemRead(BaseModel):
    id: uuid.UUID
    company_id: uuid.UUID
    display_name: str
    sector: str
    accounting_domain: AccountingDomain
    notes: str | None
    created_at: datetime.datetime


class WatchlistResponse(BaseModel):
    total: int
    items: list[WatchlistItemRead]
