import httpx
import pytest


@pytest.mark.asyncio
async def test_health_check(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"


@pytest.mark.asyncio
async def test_list_all_mvp_companies(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/companies")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 5
    names = {item["display_name"] for item in data["items"]}
    assert {"TCS", "Infosys", "Reliance Industries", "HDFC Bank", "ICICI Bank"}.issubset(names)


@pytest.mark.asyncio
async def test_filter_companies_by_banking_sector(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/companies", params={"sector": "BANKING"})
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    for company in data["items"]:
        assert company["sector"]["accounting_domain"] == "banking"


@pytest.mark.asyncio
async def test_search_companies_by_ticker(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/companies", params={"q": "INFY"})
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["display_name"] == "Infosys"


@pytest.mark.asyncio
async def test_get_company_by_ticker_and_isin(client: httpx.AsyncClient) -> None:
    by_ticker = await client.get("/api/v1/companies/TCS")
    assert by_ticker.status_code == 200
    tcs = by_ticker.json()
    assert tcs["legal_name"] == "Tata Consultancy Services Limited"

    by_isin = await client.get("/api/v1/companies/INE467B01029")
    assert by_isin.status_code == 200
    assert by_isin.json()["id"] == tcs["id"]


@pytest.mark.asyncio
async def test_get_unknown_company_returns_404(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/companies/NONEXISTENT")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()
