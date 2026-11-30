import uuid
from decimal import Decimal

from pydantic import BaseModel

from bharatiq.modules.companies.models import AccountingDomain


class PeerCompanyMetrics(BaseModel):
    company_id: uuid.UUID
    display_name: str
    sector_name: str
    fiscal_year: int
    ratios: dict[str, Decimal | None]
    yoy_growth: dict[str, Decimal | None]


class MetricLeader(BaseModel):
    display_name: str
    value: Decimal


class PeerComparisonResponse(BaseModel):
    accounting_domain: AccountingDomain
    fiscal_year: int
    peers: list[PeerCompanyMetrics]
    leaders: dict[str, MetricLeader]


class ScreenerItem(BaseModel):
    company_id: uuid.UUID
    display_name: str
    sector_name: str
    accounting_domain: AccountingDomain
    fiscal_year: int
    ratios: dict[str, Decimal | None]
    yoy_growth: dict[str, Decimal | None]


class ScreenerResponse(BaseModel):
    total: int
    fiscal_year: int
    items: list[ScreenerItem]
