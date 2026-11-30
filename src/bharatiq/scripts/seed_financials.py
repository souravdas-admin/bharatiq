import asyncio
import datetime
import logging
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.core.database import AsyncSessionLocal, engine
from bharatiq.core.logging import setup_logging
from bharatiq.modules.companies.models import Company, Exchange, Security
from bharatiq.modules.financials.models import (
    FinancialLineItem,
    FinancialPeriod,
    PeriodType,
    StatementType,
)

setup_logging("INFO")
logger = logging.getLogger(__name__)

METRIC_META: dict[str, tuple[StatementType, str]] = {
    "revenue": (StatementType.INCOME_STATEMENT, "Revenue from Operations"),
    "operating_profit": (StatementType.INCOME_STATEMENT, "Operating Profit (EBIT)"),
    "net_profit": (StatementType.INCOME_STATEMENT, "Net Profit (PAT)"),
    "total_equity": (StatementType.BALANCE_SHEET, "Total Shareholders' Equity"),
    "total_debt": (StatementType.BALANCE_SHEET, "Total Debt"),
    "net_interest_income": (StatementType.INCOME_STATEMENT, "Net Interest Income (NII)"),
    "total_assets": (StatementType.BALANCE_SHEET, "Total Assets"),
    "nim_pct": (StatementType.BANKING_METRICS, "Net Interest Margin (%)"),
    "casa_ratio_pct": (StatementType.BANKING_METRICS, "CASA Ratio (%)"),
    "gnpa_pct": (StatementType.BANKING_METRICS, "Gross NPA (%)"),
}

# 5-Year Annual Consolidated Figures (INR Crores; ratios in %) — FY2021 to FY2025
FINANCIALS_DATA: dict[str, list[dict]] = {
    "TCS": [
        {
            "fy": 2021,
            "metrics": {
                "revenue": Decimal("164177"),
                "operating_profit": Decimal("42481"),
                "net_profit": Decimal("32430"),
                "total_equity": Decimal("86433"),
                "total_debt": Decimal("7795"),
            },
        },
        {
            "fy": 2022,
            "metrics": {
                "revenue": Decimal("191754"),
                "operating_profit": Decimal("48453"),
                "net_profit": Decimal("38327"),
                "total_equity": Decimal("89139"),
                "total_debt": Decimal("7818"),
            },
        },
        {
            "fy": 2023,
            "metrics": {
                "revenue": Decimal("225458"),
                "operating_profit": Decimal("54237"),
                "net_profit": Decimal("42147"),
                "total_equity": Decimal("90424"),
                "total_debt": Decimal("7688"),
            },
        },
        {
            "fy": 2024,
            "metrics": {
                "revenue": Decimal("240893"),
                "operating_profit": Decimal("59311"),
                "net_profit": Decimal("45908"),
                "total_equity": Decimal("90489"),
                "total_debt": Decimal("8021"),
            },
        },
        {
            "fy": 2025,
            "metrics": {
                "revenue": Decimal("255324"),
                "operating_profit": Decimal("62165"),
                "net_profit": Decimal("48553"),
                "total_equity": Decimal("94756"),
                "total_debt": Decimal("8200"),
            },
        },
    ],
    "INFY": [
        {
            "fy": 2021,
            "metrics": {
                "revenue": Decimal("100472"),
                "operating_profit": Decimal("24622"),
                "net_profit": Decimal("19351"),
                "total_equity": Decimal("76351"),
                "total_debt": Decimal("5325"),
            },
        },
        {
            "fy": 2022,
            "metrics": {
                "revenue": Decimal("121641"),
                "operating_profit": Decimal("28015"),
                "net_profit": Decimal("22110"),
                "total_equity": Decimal("75350"),
                "total_debt": Decimal("5474"),
            },
        },
        {
            "fy": 2023,
            "metrics": {
                "revenue": Decimal("146767"),
                "operating_profit": Decimal("30905"),
                "net_profit": Decimal("24095"),
                "total_equity": Decimal("75407"),
                "total_debt": Decimal("8299"),
            },
        },
        {
            "fy": 2024,
            "metrics": {
                "revenue": Decimal("153670"),
                "operating_profit": Decimal("31747"),
                "net_profit": Decimal("26233"),
                "total_equity": Decimal("88116"),
                "total_debt": Decimal("8359"),
            },
        },
        {
            "fy": 2025,
            "metrics": {
                "revenue": Decimal("162990"),
                "operating_profit": Decimal("34424"),
                "net_profit": Decimal("26713"),
                "total_equity": Decimal("95818"),
                "total_debt": Decimal("8227"),
            },
        },
    ],
    "RELIANCE": [
        {
            "fy": 2021,
            "metrics": {
                "revenue": Decimal("466924"),
                "operating_profit": Decimal("54155"),
                "net_profit": Decimal("49128"),
                "total_equity": Decimal("700172"),
                "total_debt": Decimal("251811"),
            },
        },
        {
            "fy": 2022,
            "metrics": {
                "revenue": Decimal("699962"),
                "operating_profit": Decimal("80656"),
                "net_profit": Decimal("60705"),
                "total_equity": Decimal("779485"),
                "total_debt": Decimal("266305"),
            },
        },
        {
            "fy": 2023,
            "metrics": {
                "revenue": Decimal("877835"),
                "operating_profit": Decimal("102607"),
                "net_profit": Decimal("66702"),
                "total_equity": Decimal("715872"),
                "total_debt": Decimal("313966"),
            },
        },
        {
            "fy": 2024,
            "metrics": {
                "revenue": Decimal("901064"),
                "operating_profit": Decimal("111430"),
                "net_profit": Decimal("69621"),
                "total_equity": Decimal("793481"),
                "total_debt": Decimal("324622"),
            },
        },
        {
            "fy": 2025,
            "metrics": {
                "revenue": Decimal("964693"),
                "operating_profit": Decimal("117520"),
                "net_profit": Decimal("69648"),
                "total_equity": Decimal("843200"),
                "total_debt": Decimal("347530"),
            },
        },
    ],
    "HDFCBANK": [
        {
            "fy": 2021,
            "metrics": {
                "net_interest_income": Decimal("64880"),
                "net_profit": Decimal("31116"),
                "total_equity": Decimal("209810"),
                "total_assets": Decimal("1746871"),
                "nim_pct": Decimal("4.10"),
                "casa_ratio_pct": Decimal("46.10"),
                "gnpa_pct": Decimal("1.32"),
            },
        },
        {
            "fy": 2022,
            "metrics": {
                "net_interest_income": Decimal("72010"),
                "net_profit": Decimal("36961"),
                "total_equity": Decimal("247326"),
                "total_assets": Decimal("2068535"),
                "nim_pct": Decimal("4.00"),
                "casa_ratio_pct": Decimal("48.20"),
                "gnpa_pct": Decimal("1.17"),
            },
        },
        {
            "fy": 2023,
            "metrics": {
                "net_interest_income": Decimal("86842"),
                "net_profit": Decimal("44109"),
                "total_equity": Decimal("289438"),
                "total_assets": Decimal("2466081"),
                "nim_pct": Decimal("4.10"),
                "casa_ratio_pct": Decimal("44.40"),
                "gnpa_pct": Decimal("1.12"),
            },
        },
        {
            "fy": 2024,
            "metrics": {
                "net_interest_income": Decimal("108532"),
                "net_profit": Decimal("60812"),
                "total_equity": Decimal("456396"),
                "total_assets": Decimal("3617623"),
                "nim_pct": Decimal("3.44"),
                "casa_ratio_pct": Decimal("38.20"),
                "gnpa_pct": Decimal("1.24"),
            },
        },
        {
            "fy": 2025,
            "metrics": {
                "net_interest_income": Decimal("122670"),
                "net_profit": Decimal("67347"),
                "total_equity": Decimal("501425"),
                "total_assets": Decimal("3910200"),
                "nim_pct": Decimal("3.46"),
                "casa_ratio_pct": Decimal("34.80"),
                "gnpa_pct": Decimal("1.33"),
            },
        },
    ],
    "ICICIBANK": [
        {
            "fy": 2021,
            "metrics": {
                "net_interest_income": Decimal("38989"),
                "net_profit": Decimal("16193"),
                "total_equity": Decimal("157588"),
                "total_assets": Decimal("1573812"),
                "nim_pct": Decimal("3.69"),
                "casa_ratio_pct": Decimal("46.30"),
                "gnpa_pct": Decimal("4.96"),
            },
        },
        {
            "fy": 2022,
            "metrics": {
                "net_interest_income": Decimal("47466"),
                "net_profit": Decimal("23339"),
                "total_equity": Decimal("182052"),
                "total_assets": Decimal("1752637"),
                "nim_pct": Decimal("3.96"),
                "casa_ratio_pct": Decimal("48.70"),
                "gnpa_pct": Decimal("3.60"),
            },
        },
        {
            "fy": 2023,
            "metrics": {
                "net_interest_income": Decimal("62129"),
                "net_profit": Decimal("31896"),
                "total_equity": Decimal("214498"),
                "total_assets": Decimal("1958490"),
                "nim_pct": Decimal("4.48"),
                "casa_ratio_pct": Decimal("45.80"),
                "gnpa_pct": Decimal("2.81"),
            },
        },
        {
            "fy": 2024,
            "metrics": {
                "net_interest_income": Decimal("74306"),
                "net_profit": Decimal("40888"),
                "total_equity": Decimal("256144"),
                "total_assets": Decimal("2364063"),
                "nim_pct": Decimal("4.53"),
                "casa_ratio_pct": Decimal("42.20"),
                "gnpa_pct": Decimal("2.16"),
            },
        },
        {
            "fy": 2025,
            "metrics": {
                "net_interest_income": Decimal("81164"),
                "net_profit": Decimal("47227"),
                "total_equity": Decimal("292076"),
                "total_assets": Decimal("2642241"),
                "nim_pct": Decimal("4.32"),
                "casa_ratio_pct": Decimal("40.50"),
                "gnpa_pct": Decimal("1.67"),
            },
        },
    ],
}


async def seed_financials(session: AsyncSession) -> None:
    for ticker, periods in FINANCIALS_DATA.items():
        company_stmt = (
            select(Company)
            .join(Company.securities)
            .where(Security.exchange == Exchange.NSE, Security.ticker == ticker)
        )
        company = (await session.execute(company_stmt)).scalar_one_or_none()
        if company is None:
            logger.warning("Company with NSE ticker %s not found — skipping", ticker)
            continue

        for entry in periods:
            fy = entry["fy"]
            period_stmt = select(FinancialPeriod).where(
                FinancialPeriod.company_id == company.id,
                FinancialPeriod.fiscal_year == fy,
                FinancialPeriod.period_type == PeriodType.ANNUAL,
                FinancialPeriod.quarter.is_(None),
                FinancialPeriod.is_consolidated.is_(True),
            )
            period = (await session.execute(period_stmt)).scalar_one_or_none()

            if period is None:
                period = FinancialPeriod(
                    company_id=company.id,
                    fiscal_year=fy,
                    period_type=PeriodType.ANNUAL,
                    quarter=None,
                    period_end_date=datetime.date(fy, 3, 31),
                    is_consolidated=True,
                )
                session.add(period)
                await session.flush()
                logger.info("Inserted period: %s FY%s Annual", company.display_name, fy)

            for code, value in entry["metrics"].items():
                stmt_type, label = METRIC_META[code]
                item_stmt = select(FinancialLineItem).where(
                    FinancialLineItem.period_id == period.id,
                    FinancialLineItem.metric_code == code,
                )
                if (await session.execute(item_stmt)).scalar_one_or_none() is None:
                    session.add(
                        FinancialLineItem(
                            period_id=period.id,
                            statement_type=stmt_type,
                            metric_code=code,
                            metric_label=label,
                            value=value,
                        )
                    )

    await session.commit()
    logger.info("5-year financials seed complete.")


async def main() -> None:
    try:
        async with AsyncSessionLocal() as session:
            await seed_financials(session)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
