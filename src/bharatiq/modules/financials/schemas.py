import datetime
import uuid
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from bharatiq.modules.companies.models import AccountingDomain
from bharatiq.modules.financials.models import PeriodType, StatementType


class FinancialLineItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    statement_type: StatementType
    metric_code: str
    metric_label: str
    value: Decimal


class FinancialPeriodRead(BaseModel):
    fiscal_year: int
    period_type: PeriodType
    quarter: int | None
    period_end_date: datetime.date
    is_consolidated: bool
    currency: str
    unit: str
    line_items: list[FinancialLineItemRead]
    ratios: dict[str, Decimal | None]
    yoy_growth: dict[str, Decimal | None]


class CompanyFinancialsResponse(BaseModel):
    company_id: uuid.UUID
    display_name: str
    accounting_domain: AccountingDomain
    periods: list[FinancialPeriodRead]
