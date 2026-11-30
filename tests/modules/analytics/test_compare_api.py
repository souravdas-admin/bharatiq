import httpx
import pytest


@pytest.mark.asyncio
async def test_compare_it_peers_tcs_vs_infy(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/analytics/compare", params={"tickers": "TCS,INFY"})
    assert response.status_code == 200
    data = response.json()

    assert data["accounting_domain"] == "general"
    assert data["fiscal_year"] == 2025
    assert len(data["peers"]) == 2
    assert data["leaders"]["roe_pct"]["display_name"] == "TCS"
    assert data["leaders"]["operating_margin_pct"]["display_name"] == "TCS"


@pytest.mark.asyncio
async def test_compare_banking_peers_hdfc_vs_icici(client: httpx.AsyncClient) -> None:
    response = await client.get(
        "/api/v1/analytics/compare",
        params={"tickers": "HDFCBANK,ICICIBANK", "fiscal_year": 2025},
    )
    assert response.status_code == 200
    data = response.json()

    assert data["accounting_domain"] == "banking"
    assert data["leaders"]["nim_pct"]["display_name"] == "ICICI Bank"
    # Lower GNPA is better -> HDFC Bank (1.33%) beats ICICI Bank (1.67%)
    assert data["leaders"]["gnpa_pct"]["display_name"] == "HDFC Bank"


@pytest.mark.asyncio
async def test_compare_cross_domain_rejected_with_422(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/analytics/compare", params={"tickers": "TCS,HDFCBANK"})
    assert response.status_code == 422
    assert "accounting domains" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_compare_single_company_rejected_with_422(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/analytics/compare", params={"tickers": "TCS"})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_compare_unknown_company_returns_404(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/analytics/compare", params={"tickers": "TCS,FAKECO"})
    assert response.status_code == 404
