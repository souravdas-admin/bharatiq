import httpx
import pytest


@pytest.mark.asyncio
async def test_screener_high_roe_low_debt_general_companies(client: httpx.AsyncClient) -> None:
    response = await client.get(
        "/api/v1/analytics/screener",
        params={"domain": "general", "min_roe": "20", "max_debt_to_equity": "0.5"},
    )
    assert response.status_code == 200
    data = response.json()

    assert data["total"] == 2
    names = [item["display_name"] for item in data["items"]]
    # TCS (ROE ~51.2%) should rank ahead of Infosys (ROE ~27.9%)
    assert names == ["TCS", "Infosys"]


@pytest.mark.asyncio
async def test_screener_banking_low_gnpa(client: httpx.AsyncClient) -> None:
    response = await client.get(
        "/api/v1/analytics/screener",
        params={"domain": "banking", "max_gnpa": "1.5"},
    )
    assert response.status_code == 200
    data = response.json()

    assert data["total"] == 1
    assert data["items"][0]["display_name"] == "HDFC Bank"


@pytest.mark.asyncio
async def test_screener_sort_ascending(client: httpx.AsyncClient) -> None:
    response = await client.get(
        "/api/v1/analytics/screener",
        params={"domain": "general", "sort_by": "roe_pct", "sort_order": "asc"},
    )
    assert response.status_code == 200
    names = [item["display_name"] for item in response.json()["items"]]
    assert names == ["Reliance Industries", "Infosys", "TCS"]


@pytest.mark.asyncio
async def test_screener_strict_filter_returns_empty(client: httpx.AsyncClient) -> None:
    response = await client.get(
        "/api/v1/analytics/screener",
        params={"min_roe": "99"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []
