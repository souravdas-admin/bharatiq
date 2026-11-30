import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.core.database import AsyncSessionLocal, engine
from bharatiq.core.logging import setup_logging
from bharatiq.modules.companies.models import AccountingDomain, Company, Exchange, Sector, Security

setup_logging("INFO")
logger = logging.getLogger(__name__)

SECTORS_DATA = [
    {
        "name": "Information Technology",
        "code": "IT",
        "accounting_domain": AccountingDomain.GENERAL,
    },
    {
        "name": "Energy & Conglomerate",
        "code": "ENERGY",
        "accounting_domain": AccountingDomain.GENERAL,
    },
    {
        "name": "Banking",
        "code": "BANKING",
        "accounting_domain": AccountingDomain.BANKING,
    },
]

COMPANIES_DATA = [
    {
        "sector_code": "IT",
        "legal_name": "Tata Consultancy Services Limited",
        "display_name": "TCS",
        "cin": "L22210MH1995PLC084781",
        "industry": "IT Services & Consulting",
        "description": "Global IT services, consulting, and business solutions company.",
        "website_url": "https://www.tcs.com",
        "securities": [
            {"exchange": Exchange.NSE, "ticker": "TCS", "isin": "INE467B01029", "is_primary": True},
            {
                "exchange": Exchange.BSE,
                "ticker": "532540",
                "isin": "INE467B01029",
                "is_primary": False,
            },
        ],
    },
    {
        "sector_code": "IT",
        "legal_name": "Infosys Limited",
        "display_name": "Infosys",
        "cin": "L85110KA1981PLC013115",
        "industry": "IT Services & Consulting",
        "description": "Next-generation digital services and consulting company.",
        "website_url": "https://www.infosys.com",
        "securities": [
            {
                "exchange": Exchange.NSE,
                "ticker": "INFY",
                "isin": "INE009A01021",
                "is_primary": True,
            },
            {
                "exchange": Exchange.BSE,
                "ticker": "500209",
                "isin": "INE009A01021",
                "is_primary": False,
            },
        ],
    },
    {
        "sector_code": "ENERGY",
        "legal_name": "Reliance Industries Limited",
        "display_name": "Reliance Industries",
        "cin": "L17110MH1973PLC019786",
        "industry": "Oil to Chemicals, Retail & Digital Services",
        "description": (
            "India's largest private sector conglomerate across energy, retail, and telecom."
        ),
        "website_url": "https://www.ril.com",
        "securities": [
            {
                "exchange": Exchange.NSE,
                "ticker": "RELIANCE",
                "isin": "INE002A01018",
                "is_primary": True,
            },
            {
                "exchange": Exchange.BSE,
                "ticker": "500325",
                "isin": "INE002A01018",
                "is_primary": False,
            },
        ],
    },
    {
        "sector_code": "BANKING",
        "legal_name": "HDFC Bank Limited",
        "display_name": "HDFC Bank",
        "cin": "L65920MH1994PLC080618",
        "industry": "Private Sector Bank",
        "description": (
            "India's largest private sector conglomerate across energy, retail, and telecom."
        ),
        "website_url": "https://www.hdfcbank.com",
        "securities": [
            {
                "exchange": Exchange.NSE,
                "ticker": "HDFCBANK",
                "isin": "INE040A01034",
                "is_primary": True,
            },
            {
                "exchange": Exchange.BSE,
                "ticker": "500180",
                "isin": "INE040A01034",
                "is_primary": False,
            },
        ],
    },
    {
        "sector_code": "BANKING",
        "legal_name": "ICICI Bank Limited",
        "display_name": "ICICI Bank",
        "cin": "L65190GJ1994PLC021012",
        "industry": "Private Sector Bank",
        "description": "Leading Indian private sector bank offering retail and corporate banking.",
        "website_url": "https://www.icicibank.com",
        "securities": [
            {
                "exchange": Exchange.NSE,
                "ticker": "ICICIBANK",
                "isin": "INE090A01021",
                "is_primary": True,
            },
            {
                "exchange": Exchange.BSE,
                "ticker": "532174",
                "isin": "INE090A01021",
                "is_primary": False,
            },
        ],
    },
]


async def seed_data(session: AsyncSession) -> None:
    sector_map: dict[str, Sector] = {}

    # 1. Insert or fetch sectors
    for s_data in SECTORS_DATA:
        result = await session.execute(select(Sector).where(Sector.code == s_data["code"]))
        sector = result.scalar_one_or_none()
        if sector is None:
            sector = Sector(**s_data)
            session.add(sector)
            await session.flush()
            logger.info("Inserted sector: %s (%s)", sector.name, sector.accounting_domain.value)
        sector_map[sector.code] = sector

    # 2. Insert or fetch companies and their NSE/BSE securities
    for c_data in COMPANIES_DATA:
        result = await session.execute(select(Company).where(Company.cin == c_data["cin"]))
        company = result.scalar_one_or_none()
        if company is None:
            company = Company(
                sector_id=sector_map[c_data["sector_code"]].id,
                legal_name=c_data["legal_name"],
                display_name=c_data["display_name"],
                cin=c_data["cin"],
                industry=c_data["industry"],
                description=c_data["description"],
                website_url=c_data["website_url"],
            )
            session.add(company)
            await session.flush()
            logger.info("Inserted company: %s", company.display_name)

        for sec_data in c_data["securities"]:
            sec_result = await session.execute(
                select(Security).where(
                    Security.exchange == sec_data["exchange"],
                    Security.ticker == sec_data["ticker"],
                )
            )
            if sec_result.scalar_one_or_none() is None:
                session.add(Security(company_id=company.id, **sec_data))
                logger.info(
                    "  Inserted security: %s:%s (%s)",
                    sec_data["exchange"].value,
                    sec_data["ticker"],
                    sec_data["isin"],
                )

    await session.commit()
    logger.info("MVP seed complete.")


async def main() -> None:
    try:
        async with AsyncSessionLocal() as session:
            await seed_data(session)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
