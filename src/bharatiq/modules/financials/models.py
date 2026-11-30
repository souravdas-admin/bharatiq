import datetime
import enum
import uuid
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bharatiq.core.database import Base, TimestampMixin


class PeriodType(enum.StrEnum):
    """Reporting frequency for Indian financial filings."""

    ANNUAL = "annual"
    QUARTERLY = "quarterly"


class StatementType(enum.StrEnum):
    """Which financial statement a line item belongs to."""

    INCOME_STATEMENT = "income_statement"
    BALANCE_SHEET = "balance_sheet"
    CASH_FLOW = "cash_flow"
    BANKING_METRICS = "banking_metrics"


class FinancialPeriod(TimestampMixin, Base):
    __tablename__ = "financial_periods"
    __table_args__ = (
        UniqueConstraint(
            "company_id",
            "fiscal_year",
            "period_type",
            "quarter",
            "is_consolidated",
            name="uq_financial_period_company_fy",
            postgresql_nulls_not_distinct=True,
        ),
        Index("ix_financial_periods_company_fy", "company_id", "fiscal_year"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    fiscal_year: Mapped[int] = mapped_column(Integer, nullable=False)
    period_type: Mapped[PeriodType] = mapped_column(
        Enum(PeriodType, name="period_type_enum", native_enum=True),
        nullable=False,
    )
    quarter: Mapped[int | None] = mapped_column(Integer, nullable=True)
    period_end_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    is_consolidated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    unit: Mapped[str] = mapped_column(String(16), default="CRORE", nullable=False)

    line_items: Mapped[list["FinancialLineItem"]] = relationship(
        back_populates="period",
        cascade="all, delete-orphan",
    )


class FinancialLineItem(TimestampMixin, Base):
    __tablename__ = "financial_line_items"
    __table_args__ = (
        UniqueConstraint("period_id", "metric_code", name="uq_line_item_period_metric"),
        Index("ix_financial_line_items_metric_code", "metric_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    period_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("financial_periods.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    statement_type: Mapped[StatementType] = mapped_column(
        Enum(StatementType, name="statement_type_enum", native_enum=True),
        nullable=False,
    )
    metric_code: Mapped[str] = mapped_column(String(64), nullable=False)
    metric_label: Mapped[str] = mapped_column(String(120), nullable=False)
    value: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)

    period: Mapped["FinancialPeriod"] = relationship(back_populates="line_items")
