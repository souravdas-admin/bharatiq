import httpx
import pytest


@pytest.mark.asyncio
async def test_tcs_financials_general_domain(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/companies/TCS/financials")
    assert response.status_code == 200
    data = response.json()

    assert data["display_name"] == "TCS"
    assert data["accounting_domain"] == "general"
    assert len(data["periods"]) == 5

    # Newest year first (FY2025), oldest last (FY2021)
    fy2025 = data["periods"][0]
    fy2021 = data["periods"][-1]
    assert fy2025["fiscal_year"] == 2025
    assert fy2021["fiscal_year"] == 2021

    # General ratios & YoY growth exist for FY2025
    assert "roe_pct" in fy2025["ratios"]
    assert "operating_margin_pct" in fy2025["ratios"]
    assert "nim_pct" not in fy2025["ratios"]
    assert fy2025["yoy_growth"]["revenue_yoy_pct"] is not None
    assert fy2021["yoy_growth"]["revenue_yoy_pct"] is None


@pytest.mark.asyncio
async def test_hdfc_financials_banking_domain(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/companies/HDFCBANK/financials", params={"years": 3})
    assert response.status_code == 200
    data = response.json()

    assert data["display_name"] == "HDFC Bank"
    assert data["accounting_domain"] == "banking"
    assert len(data["periods"]) == 3

    fy2025 = data["periods"][0]
    assert "nim_pct" in fy2025["ratios"]
    assert "gnpa_pct" in fy2025["ratios"]
    assert "debt_to_equity" not in fy2025["ratios"]
    assert fy2025["yoy_growth"]["net_interest_income_yoy_pct"] is not None


@pytest.mark.asyncio
async def test_financials_unknown_company_returns_404(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/companies/UNKNOWNCO/financials")
    assert response.status_code == 404
