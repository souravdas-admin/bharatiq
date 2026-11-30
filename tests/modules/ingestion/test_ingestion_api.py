import uuid

import httpx
import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from bharatiq.core.config import get_settings
from bharatiq.modules.financials.models import FinancialPeriod


async def _delete_period(period_id: str) -> None:
    settings = get_settings()
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with session_maker() as session:
            await session.execute(
                delete(FinancialPeriod).where(FinancialPeriod.id == uuid.UUID(period_id))
            )
            await session.commit()
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_ingest_and_update_financial_period_idempotently(
    client: httpx.AsyncClient,
) -> None:
    payload = {
        "identifier": "TCS",
        "fiscal_year": 2026,
        "period_type": "annual",
        "period_end_date": "2026-03-31",
        "line_items": [
            {
                "statement_type": "income_statement",
                "metric_code": "revenue",
                "metric_label": "Revenue from Operations",
                "value": "270000",
            },
            {
                "statement_type": "income_statement",
                "metric_code": "net_profit",
                "metric_label": "Net Profit (PAT)",
                "value": "52000",
            },
        ],
    }

    period_id: str | None = None
    try:
        # 1. Initial insert
        res1 = await client.post("/api/v1/ingestion/financials", json=payload)
        assert res1.status_code == 200
        data1 = res1.json()
        period_id = data1["period_id"]
        assert data1["display_name"] == "TCS"
        assert data1["items_upserted"] == 2

        # 2. Re-submit same period with revised revenue -> should update in place
        payload["line_items"][0]["value"] = "275000"
        res2 = await client.post("/api/v1/ingestion/financials", json=payload)
        assert res2.status_code == 200
        assert res2.json()["period_id"] == period_id

        # 3. Verify revised figure is returned by the Financials API
        fin_res = await client.get("/api/v1/companies/TCS/financials", params={"years": 1})
        assert fin_res.status_code == 200
        fy2026 = fin_res.json()["periods"][0]
        assert fy2026["fiscal_year"] == 2026
        rev_item = next(i for i in fy2026["line_items"] if i["metric_code"] == "revenue")
        assert rev_item["value"] == "275000.0000"
    finally:
        if period_id is not None:
            await _delete_period(period_id)


@pytest.mark.asyncio
async def test_ingest_rejects_annual_with_quarter(client: httpx.AsyncClient) -> None:
    bad_payload = {
        "identifier": "TCS",
        "fiscal_year": 2026,
        "period_type": "annual",
        "quarter": 1,
        "period_end_date": "2026-03-31",
        "line_items": [
            {
                "statement_type": "income_statement",
                "metric_code": "revenue",
                "metric_label": "Revenue",
                "value": "100",
            }
        ],
    }
    res = await client.post("/api/v1/ingestion/financials", json=bad_payload)
    assert res.status_code == 422


@pytest.mark.asyncio
async def test_ingest_unknown_company_returns_404(client: httpx.AsyncClient) -> None:
    payload = {
        "identifier": "NONEXISTENT",
        "fiscal_year": 2026,
        "period_type": "annual",
        "period_end_date": "2026-03-31",
        "line_items": [
            {
                "statement_type": "income_statement",
                "metric_code": "revenue",
                "metric_label": "Revenue",
                "value": "100",
            }
        ],
    }
    res = await client.post("/api/v1/ingestion/financials", json=payload)
    assert res.status_code == 404
