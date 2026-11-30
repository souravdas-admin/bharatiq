import uuid

from pydantic import BaseModel, ConfigDict

from bharatiq.modules.companies.models import AccountingDomain, Exchange


class SectorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    code: str
    accounting_domain: AccountingDomain


class SecurityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    exchange: Exchange
    ticker: str
    isin: str
    security_type: str
    is_primary: bool


class CompanyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    legal_name: str
    display_name: str
    cin: str
    industry: str
    description: str | None
    website_url: str | None
    is_active: bool
    sector: SectorRead
    securities: list[SecurityRead]


class CompanyListResponse(BaseModel):
    total: int
    items: list[CompanyRead]
