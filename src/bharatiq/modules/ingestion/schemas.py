import datetime
import uuid
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from bharatiq.modules.financials.models import PeriodType, StatementType


class LineItemIngest(BaseModel):
    statement_type: StatementType
    metric_code: str = Field(..., min_length=1, max_length=64)
    metric_label: str = Field(..., min_length=1, max_length=120)
    value: Decimal


class FinancialPeriodIngest(BaseModel):
    identifier: str = Field(..., description="Company ticker, ISIN, or UUID (e.g. TCS)")
    fiscal_year: int = Field(..., ge=2000, le=2100)
    period_type: PeriodType = PeriodType.ANNUAL
    quarter: int | None = Field(default=None, ge=1, le=4)
    period_end_date: datetime.date
    is_consolidated: bool = True
    currency: str = Field(default="INR", min_length=3, max_length=3)
    unit: str = Field(default="CRORE", min_length=1, max_length=16)
    line_items: list[LineItemIngest] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_quarter_matches_period_type(self) -> "FinancialPeriodIngest":
        if self.period_type == PeriodType.ANNUAL and self.quarter is not None:
            raise ValueError("Annual filings must not specify a quarter.")
        if self.period_type == PeriodType.QUARTERLY and self.quarter is None:
            raise ValueError("Quarterly filings must specify a quarter (1 to 4).")
        return self


class FinancialIngestResponse(BaseModel):
    company_id: uuid.UUID
    display_name: str
    period_id: uuid.UUID
    fiscal_year: int
    period_type: PeriodType
    items_upserted: int
