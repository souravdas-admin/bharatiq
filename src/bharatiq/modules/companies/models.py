import enum
import uuid

from sqlalchemy import Boolean, Enum, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bharatiq.core.database import Base, TimestampMixin


class AccountingDomain(enum.StrEnum):
    """Controls which financial metrics and comparisons are valid for a sector."""

    GENERAL = "general"
    BANKING = "banking"
    NBFC = "nbfc"
    INSURANCE = "insurance"


class Exchange(enum.StrEnum):
    """Supported Indian stock exchanges."""

    NSE = "NSE"
    BSE = "BSE"


class Sector(TimestampMixin, Base):
    __tablename__ = "sectors"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    accounting_domain: Mapped[AccountingDomain] = mapped_column(
        Enum(AccountingDomain, name="accounting_domain_enum", native_enum=True),
        nullable=False,
        default=AccountingDomain.GENERAL,
    )

    companies: Mapped[list["Company"]] = relationship(back_populates="sector")


class Company(TimestampMixin, Base):
    __tablename__ = "companies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sector_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sectors.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    legal_name: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    cin: Mapped[str] = mapped_column(String(21), unique=True, nullable=False)
    industry: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    website_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    sector: Mapped["Sector"] = relationship(back_populates="companies")
    securities: Mapped[list["Security"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )


class Security(TimestampMixin, Base):
    __tablename__ = "securities"
    __table_args__ = (
        UniqueConstraint("exchange", "ticker", name="uq_securities_exchange_ticker"),
        Index("ix_securities_isin", "isin"),
        Index("ix_securities_ticker", "ticker"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    isin: Mapped[str] = mapped_column(String(12), nullable=False)
    exchange: Mapped[Exchange] = mapped_column(
        Enum(Exchange, name="exchange_enum", native_enum=True), nullable=False
    )
    ticker: Mapped[str] = mapped_column(String(32), nullable=False)
    security_type: Mapped[str] = mapped_column(String(32), default="EQUITY", nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    company: Mapped["Company"] = relationship(back_populates="securities")
