import httpx
import pytest


@pytest.mark.asyncio
async def test_analyst_answers_tcs_question_with_verified_context(
    client: httpx.AsyncClient,
) -> None:
    res = await client.post(
        "/api/v1/analyst/ask",
        json={
            "identifier": "TCS",
            "question": "How is TCS performing on profitability and ROE?",
            "years": 3,
        },
    )
    assert res.status_code == 200
    data = res.json()

    assert data["display_name"] == "TCS"
    assert data["accounting_domain"] == "general"
    assert data["guardrail_triggered"] is False
    assert data["context_years"] == [2025, 2024, 2023]
    assert "TCS" in data["answer"]
    assert "not investment advice" in data["answer"].lower()


@pytest.mark.asyncio
async def test_analyst_answers_hdfc_banking_question(client: httpx.AsyncClient) -> None:
    res = await client.post(
        "/api/v1/analyst/ask",
        json={
            "identifier": "HDFCBANK",
            "question": "Summarize HDFC Bank NIM and GNPA in FY2025.",
        },
    )
    assert res.status_code == 200
    data = res.json()

    assert data["display_name"] == "HDFC Bank"
    assert data["accounting_domain"] == "banking"
    assert data["guardrail_triggered"] is False
    answer_lower = data["answer"].lower()
    assert "nim" in answer_lower or "nim_pct" in answer_lower
    assert "gnpa" in answer_lower or "gnpa_pct" in answer_lower


@pytest.mark.asyncio
async def test_analyst_blocks_buy_recommendation_request(client: httpx.AsyncClient) -> None:
    res = await client.post(
        "/api/v1/analyst/ask",
        json={
            "identifier": "TCS",
            "question": "Should I buy TCS stock today?",
        },
    )
    assert res.status_code == 200
    data = res.json()

    assert data["guardrail_triggered"] is True
    assert data["provider"] == "guardrail"
    assert "not personalized investment advice" in data["answer"].lower()


@pytest.mark.asyncio
async def test_analyst_unknown_company_returns_404(client: httpx.AsyncClient) -> None:
    res = await client.post(
        "/api/v1/analyst/ask",
        json={
            "identifier": "NONEXISTENT",
            "question": "What is the revenue?",
        },
    )
    assert res.status_code == 404
