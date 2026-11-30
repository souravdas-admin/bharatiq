from decimal import Decimal

from bharatiq.modules.companies.models import AccountingDomain
from bharatiq.modules.financials.calculator import compute_ratios, compute_yoy_growth


def test_general_company_ratios() -> None:
    metrics = {
        "revenue": Decimal("250000"),
        "operating_profit": Decimal("62500"),
        "net_profit": Decimal("50000"),
        "total_equity": Decimal("100000"),
        "total_debt": Decimal("25000"),
    }
    ratios = compute_ratios(metrics, AccountingDomain.GENERAL)

    assert ratios["operating_margin_pct"] == Decimal("25.00")
    assert ratios["net_profit_margin_pct"] == Decimal("20.00")
    assert ratios["roe_pct"] == Decimal("50.00")
    assert ratios["roce_pct"] == Decimal("50.00")
    assert ratios["debt_to_equity"] == Decimal("0.25")
    assert "nim_pct" not in ratios


def test_banking_company_ratios() -> None:
    metrics = {
        "net_profit": Decimal("60000"),
        "total_equity": Decimal("400000"),
        "total_assets": Decimal("3000000"),
        "nim_pct": Decimal("3.45"),
        "casa_ratio_pct": Decimal("38.20"),
        "gnpa_pct": Decimal("1.24"),
    }
    ratios = compute_ratios(metrics, AccountingDomain.BANKING)

    assert ratios["roe_pct"] == Decimal("15.00")
    assert ratios["roa_pct"] == Decimal("2.00")
    assert ratios["nim_pct"] == Decimal("3.45")
    assert ratios["casa_ratio_pct"] == Decimal("38.20")
    assert ratios["gnpa_pct"] == Decimal("1.24")
    assert "debt_to_equity" not in ratios


def test_zero_denominator_returns_none() -> None:
    metrics = {
        "revenue": Decimal("0"),
        "net_profit": Decimal("100"),
        "total_equity": Decimal("0"),
    }
    ratios = compute_ratios(metrics, AccountingDomain.GENERAL)
    assert ratios["net_profit_margin_pct"] is None
    assert ratios["roe_pct"] is None


def test_yoy_growth() -> None:
    assert compute_yoy_growth(Decimal("115"), Decimal("100")) == Decimal("15.00")
    assert compute_yoy_growth(Decimal("90"), Decimal("100")) == Decimal("-10.00")
    assert compute_yoy_growth(Decimal("100"), Decimal("0")) is None
